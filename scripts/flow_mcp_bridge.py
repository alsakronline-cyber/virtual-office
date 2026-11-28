#!/usr/bin/env python3
"""
Virtual Office -> Local Google Flow MCP Bridge.

Reads open GitHub Issues labeled `google-flow-job` from `alsakronline-cyber/virtual-office`,
parses the fenced JSON flowMediaSpec block, enforces the local credit safety cap (45/50/day),
and optionally drives the local flow-mcp HTTP API at http://127.0.0.1:8787.

Usage:
  python scripts/flow_mcp_bridge.py --dry-run
  python scripts/flow_mcp_bridge.py --images-only --project MyCase
  python scripts/flow_mcp_bridge.py --execute --project MyCase --max-credits 45
"""
import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request

GITHUB_REPO = "alsakronline-cyber/virtual-office"
FLOW_API_URL = os.environ.get("FLOW_MCP_URL", "http://127.0.0.1:8787").rstrip("/")
TOKEN_PATH = os.path.join(os.path.expanduser("~"), ".flow-mcp", "token")


def http_json(url, method="GET", body=None, headers=None):
    hdrs = {"User-Agent": "VirtualOfficeFlowBridge/1.0", "Accept": "application/json"}
    if headers:
        hdrs.update(headers)
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    with urllib.request.urlopen(req, timeout=30) as resp:
        raw = resp.read().decode("utf-8")
        return resp.status, (json.loads(raw) if raw else {})


def fetch_flow_job_issues(github_token=None):
    url = f"https://api.github.com/repos/{GITHUB_REPO}/issues?labels=google-flow-job&state=open&per_page=20"
    headers = {}
    if github_token:
        headers["Authorization"] = f"token {github_token}"
    _, issues = http_json(url, headers=headers)
    jobs = []
    for issue in issues:
        body = issue.get("body") or ""
        m = re.search(r"```json\s*([\s\S]*?)\s*```", body)
        if not m:
            continue
        try:
            spec = json.loads(m.group(1))
        except json.JSONDecodeError:
            continue
        jobs.append({
            "issueNumber": issue["number"],
            "title": issue["title"],
            "htmlUrl": issue["html_url"],
            "spec": spec,
        })
    return jobs


def normalize_scene(scene):
    kind = str(scene.get("type") or scene.get("kind") or "image").lower()
    if kind not in ("image", "video"):
        kind = "image"
    out = {
        "prompt": str(scene.get("prompt") or "").strip(),
        "type": kind,
        "max_credits": int(scene.get("max_credits", 0 if kind == "image" else 20)),
    }
    if scene.get("model"):
        out["model"] = str(scene["model"])
    if scene.get("aspect_ratio") or scene.get("aspect"):
        out["aspect_ratio"] = str(scene.get("aspect_ratio") or scene.get("aspect"))
    if kind == "video":
        if scene.get("duration") or scene.get("duration_s"):
            out["duration"] = int(scene.get("duration") or scene.get("duration_s"))
        if scene.get("resolution"):
            out["resolution"] = str(scene["resolution"])
    return out


def read_flow_token():
    if os.environ.get("FLOW_MCP_TOKEN"):
        return os.environ["FLOW_MCP_TOKEN"].strip()
    if os.path.isfile(TOKEN_PATH):
        with open(TOKEN_PATH, "r", encoding="utf-8") as f:
            return f.read().strip()
    return ""


def check_flow_server(token):
    try:
        _, health = http_json(f"{FLOW_API_URL}/api/health")
    except Exception as e:
        return False, f"flow-mcp unreachable at {FLOW_API_URL}: {e}", None

    if not token:
        return True, f"flow-mcp healthy ({health.get('name')}), but token missing at {TOKEN_PATH}", None

    try:
        _, status = http_json(
            f"{FLOW_API_URL}/api/status",
            method="POST",
            body={"detailed": False},
            headers={"x-flow-token": token},
        )
        return True, "flow-mcp healthy & authenticated", status
    except Exception as e:
        return True, f"flow-mcp healthy, status call failed: {e}", None


def post_github_comment(issue_number, comment_body, github_token):
    if not github_token:
        return
    url = f"https://api.github.com/repos/{GITHUB_REPO}/issues/{issue_number}/comments"
    http_json(
        url,
        method="POST",
        body={"body": comment_body},
        headers={"Authorization": f"token {github_token}"},
    )


def main():
    parser = argparse.ArgumentParser(description="Virtual Office Google Flow MCP Bridge")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="Inspect jobs and Flow status without spending credits (default)")
    mode.add_argument("--images-only", action="store_true", help="Run only 0-credit image scenes via flow-mcp")
    mode.add_argument("--execute", action="store_true", help="Submit all scenes in the selected job to flow-mcp")
    parser.add_argument("--issue", type=int, help="Specific GitHub issue number to process (default: newest)")
    parser.add_argument("--project", help="Override flow-mcp project folder name")
    parser.add_argument("--max-credits", type=int, default=45, help="Hard per-job credit safety cap (default: 45)")
    parser.add_argument("--github-token", default=os.environ.get("GITHUB_TOKEN", ""), help="GitHub token for posting asset comments")
    args = parser.parse_args()

    if not (args.images_only or args.execute):
        args.dry_run = True

    jobs = fetch_flow_job_issues(args.github_token or None)
    if not jobs:
        print("No open [FLOW-JOB] issues labeled 'google-flow-job' found.")
        return

    selected = jobs[0]
    if args.issue:
        matches = [j for j in jobs if j["issueNumber"] == args.issue]
        if not matches:
            print(f"Issue #{args.issue} not found in open google-flow-job issues.", file=sys.stderr)
            sys.exit(1)
        selected = matches[0]

    spec = selected["spec"]
    scenes = [normalize_scene(s) for s in spec.get("scenes", []) if s.get("prompt")]
    if args.images_only:
        scenes = [s for s in scenes if s["type"] == "image"]

    est_credits = int(spec.get("estimatedCredits", 0))
    project = args.project or spec.get("project") or spec.get("caseId") or f"VO-Issue-{selected['issueNumber']}"

    print(f"Found {len(jobs)} open google-flow-job issue(s). Selected #{selected['issueNumber']}: {selected['title']}")
    print(f"Project: {project} | Estimated Credits: {est_credits} | Scenes ({len(scenes)}):")
    for idx, sc in enumerate(scenes, 1):
        print(f"  {idx}. [{sc['type']}] model={sc.get('model', 'default')} aspect={sc.get('aspect_ratio', 'default')} max_credits={sc['max_credits']} | {sc['prompt'][:90]}")

    token = read_flow_token()
    ok_srv, msg_srv, status = check_flow_server(token)
    print(f"Local flow-mcp: {msg_srv}")
    if status:
        print(f"Flow status: {json.dumps(status)[:300]}")

    if args.dry_run:
        print("DRY-RUN complete. 0 credits spent.")
        return

    if not ok_srv or not token:
        print("Cannot execute: local flow-mcp server/token unavailable.", file=sys.stderr)
        sys.exit(2)

    if not scenes:
        print("No matching scenes to execute.")
        return

    if est_credits > args.max_credits:
        print(f"ABORT: Estimated credits ({est_credits}) exceeds --max-credits ({args.max_credits}).", file=sys.stderr)
        sys.exit(3)

    _, gen_resp = http_json(
        f"{FLOW_API_URL}/api/generate",
        method="POST",
        body={"project": project, "scenes": scenes},
        headers={"x-flow-token": token},
    )
    print("Queued generation:", json.dumps(gen_resp))
    job_ids = gen_resp.get("job_ids") or []
    _, wait_resp = http_json(
        f"{FLOW_API_URL}/api/wait",
        method="POST",
        body={"job_ids": job_ids, "timeout_seconds": 120},
        headers={"x-flow-token": token},
    )
    print("Wait result:", json.dumps(wait_resp, indent=2))

    if args.github_token:
        post_github_comment(
            selected["issueNumber"],
            f"Google Flow MCP Bridge finished (`project={project}`):\n```json\n{json.dumps(wait_resp, indent=2)}\n```",
            args.github_token,
        )
        print(f"Posted asset comment to GitHub Issue #{selected['issueNumber']}.")


if __name__ == "__main__":
    main()
