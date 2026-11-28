#!/usr/bin/env python3
"""
Idempotent deployer for Virtual Office n8n workflows.
Reads N8N_API_KEY and optional N8N_BASE_URL from environment variables.
- Updates existing workflows in-place via PUT /api/v1/workflows/{id}
- Creates missing workflows via POST /api/v1/workflows
- Updates emergency-stop-workflow allowlist with created workflow IDs
- Activates all Virtual Office workflows without touching unrelated workflows
"""
import glob
import json
import os
import sys
import urllib.error
import urllib.request

BASE_URL = os.environ.get("N8N_BASE_URL", "http://127.0.0.1:5678/api/v1").rstrip("/")
API_KEY = os.environ.get("N8N_API_KEY", "").strip()
WORKFLOWS_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "n8n-workflows")
)

ALLOWED_PAYLOAD_KEYS = {"name", "nodes", "connections", "settings"}


def api_call(method, path, body=None):
    if not API_KEY:
        raise RuntimeError("N8N_API_KEY environment variable is required")
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(
        f"{BASE_URL}{path}",
        data=data,
        headers={
            "X-N8N-API-KEY": API_KEY,
            "Content-Type": "application/json",
            "User-Agent": "VirtualOfficeDeployer/1.0",
        },
        method=method,
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read().decode("utf-8")
            return resp.status, (json.loads(raw) if raw else {})
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8")


def list_existing_workflows():
    by_id = {}
    by_name = {}
    cursor = None
    while True:
        q = f"/workflows?limit=100" + (f"&cursor={cursor}" if cursor else "")
        st, resp = api_call("GET", q)
        if st != 200:
            raise RuntimeError(f"Failed to list workflows ({st}): {resp}")
        for wf in resp.get("data", []):
            by_id[wf["id"]] = wf
            by_name[wf["name"]] = wf
        cursor = resp.get("nextCursor")
        if not cursor:
            break
    return by_id, by_name


def sanitize_payload(wf):
    payload = {k: v for k, v in wf.items() if k in ALLOWED_PAYLOAD_KEYS}
    payload.setdefault("settings", {"executionOrder": "v1"})
    return payload


def discover_workflow_files():
    files = []
    files.extend(sorted(glob.glob(os.path.join(WORKFLOWS_ROOT, "*.json"))))
    files.extend(sorted(glob.glob(os.path.join(WORKFLOWS_ROOT, "*", "*.json"))))
    return files


def upsert_workflow(wf, by_id, by_name):
    target_id = None
    if wf.get("id") and wf["id"] in by_id:
        target_id = wf["id"]
    elif wf.get("name") in by_name:
        target_id = by_name[wf["name"]]["id"]

    payload = sanitize_payload(wf)
    if target_id:
        st, resp = api_call("PUT", f"/workflows/{target_id}", payload)
        action = "UPDATED"
    else:
        st, resp = api_call("POST", "/workflows", payload)
        action = "CREATED"

    if not (200 <= st < 300):
        raise RuntimeError(f"{action} failed for {wf.get('name')} ({st}): {resp}")
    return action, resp["id"], resp.get("name", wf.get("name"))


def main():
    if not API_KEY:
        print("ERROR: Set N8N_API_KEY in environment before running.", file=sys.stderr)
        sys.exit(1)

    files = discover_workflow_files()
    if not files:
        print(f"ERROR: No workflow JSONs found in {WORKFLOWS_ROOT}", file=sys.stderr)
        sys.exit(1)

    by_id, by_name = list_existing_workflows()
    deployed = []
    emergency_file = None

    for fpath in files:
        with open(fpath, "r", encoding="utf-8") as f:
            wf = json.load(f)
        if wf.get("id") == "emergency-stop-workflow":
            emergency_file = (fpath, wf)
            continue
        action, wf_id, wf_name = upsert_workflow(wf, by_id, by_name)
        deployed.append((wf_id, wf_name))
        print(f"[{action}] {wf_name} -> {wf_id}")

    # Inject all deployed Virtual Office IDs (excluding emergency-stop-workflow itself) into emergency-stop-workflow
    if emergency_file:
        fpath, wf = emergency_file
        allow_ids = [wid for wid, _ in deployed if wid != "emergency-stop-workflow"]
        for node in wf.get("nodes", []):
            if node.get("id") == "build-allowlist":
                node["parameters"]["jsCode"] = (
                    f"const ids = {json.dumps(allow_ids)};\n"
                    "return ids.map(id => ({ json: { workflowId: id } }));"
                )
        action, wf_id, wf_name = upsert_workflow(wf, by_id, by_name)
        deployed.append((wf_id, wf_name))
        print(f"[{action}] {wf_name} -> {wf_id} (allowlist={len(allow_ids)} workflows)")

    # Activate all deployed Virtual Office workflows
    ok_act = 0
    for wf_id, wf_name in deployed:
        st, resp = api_call("POST", f"/workflows/{wf_id}/activate", {})
        if 200 <= st < 300:
            ok_act += 1
            print(f"[ACTIVE]  {wf_name} ({wf_id})")
        else:
            print(f"[ACT-ERR] {wf_name} ({wf_id}) ({st}): {resp}", file=sys.stderr)

    print(f"\nDone: {len(deployed)} deployed, {ok_act}/{len(deployed)} activated.")
    if ok_act != len(deployed):
        sys.exit(2)


if __name__ == "__main__":
    main()
