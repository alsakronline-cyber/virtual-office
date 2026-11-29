#!/usr/bin/env python3
"""
Virtual Office Live Operations Dashboard & CRM Server (Stage 4B + 4C).
Pure Python 3.10 stdlib HTTP + SQLite server running on 127.0.0.1:8095 behind Nginx (/office/).
"""
import datetime
import json
import mimetypes
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(BASE_DIR, ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from vo_data import (  # noqa: E402
    VO_WORKFLOW_IDS,
    enrich_agents_with_n8n,
    fetch_github_issues,
    http_json,
    load_agents,
    parse_cases_from_issues,
    read_reports,
)


def load_dotenv(path):
    if not os.path.isfile(path):
        return
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


load_dotenv(os.path.join(BASE_DIR, ".env"))

HOST = os.environ.get("HOST", "127.0.0.1")
PORT = int(os.environ.get("PORT", "8095"))
N8N_API_URL = os.environ.get("N8N_API_URL", "http://127.0.0.1:5678/api/v1").rstrip("/")
N8N_WEBHOOK_BASE = os.environ.get("N8N_WEBHOOK_BASE", "http://127.0.0.1:5678/webhook").rstrip("/")
N8N_API_KEY = os.environ.get("N8N_API_KEY", "").strip()
GITHUB_REPO = os.environ.get("GITHUB_REPO", "alsakronline-cyber/virtual-office")
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()

AGENTS_DIR = os.environ.get("AGENTS_DIR", os.path.join(REPO_ROOT, "agents"))
REPORTS_DIR = os.environ.get("REPORTS_DIR", os.path.join(REPO_ROOT, "docs", "reports"))
STATIC_DIR = os.environ.get("STATIC_DIR", os.path.join(BASE_DIR, "public"))
DB_PATH = os.environ.get("DB_PATH", os.path.join(BASE_DIR, "data", "virtual_office.db"))

_CACHE_LOCK = threading.Lock()
_GITHUB_CACHE = {"ts": 0.0, "issues": []}
_FREETIER_CACHE = {"ts": 0.0, "data": {}}


def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS clients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                client_name TEXT NOT NULL,
                contact TEXT DEFAULT '',
                service_type TEXT DEFAULT 'Marketing + AI Automation',
                budget TEXT DEFAULT 'TBD',
                timeline TEXT DEFAULT 'TBD',
                scope TEXT DEFAULT '',
                tier TEXT DEFAULT 'Standard',
                status TEXT DEFAULT 'Active',
                notes TEXT DEFAULT '',
                media_needed INTEGER DEFAULT 0,
                media_brief TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS office_layout (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                layout_json TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.commit()


def db_get_layout():
    with sqlite3.connect(DB_PATH) as conn:
        row = conn.execute("SELECT layout_json, updated_at FROM office_layout WHERE id=1").fetchone()
        if not row:
            return {"layout": None, "updatedAt": None}
        try:
            return {"layout": json.loads(row[0]), "updatedAt": row[1]}
        except Exception:
            return {"layout": None, "updatedAt": row[1]}


def db_save_layout(layout_obj):
    if not isinstance(layout_obj, dict):
        raise ValueError("layout must be a JSON object")
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()
    raw = json.dumps(layout_obj, ensure_ascii=False)
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            INSERT INTO office_layout (id, layout_json, updated_at)
            VALUES (1, ?, ?)
            ON CONFLICT(id) DO UPDATE SET layout_json=excluded.layout_json, updated_at=excluded.updated_at
            """,
            (raw, now),
        )
        conn.commit()
    return {"layout": layout_obj, "updatedAt": now}


def db_reset_layout():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("DELETE FROM office_layout WHERE id=1")
        conn.commit()
    return {"reset": True, "layout": None, "updatedAt": None}


def db_list_clients():
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute("SELECT * FROM clients ORDER BY updated_at DESC, id DESC").fetchall()
        return [dict(r) for r in rows]


def db_upsert_client(payload):
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()
    cid = payload.get("id")
    name = str(payload.get("clientName") or payload.get("client_name") or "").strip()
    if not name:
        raise ValueError("clientName is required")
    fields = (
        name,
        str(payload.get("contact") or ""),
        str(payload.get("serviceType") or payload.get("service_type") or "Marketing + AI Automation"),
        str(payload.get("budget") or "TBD"),
        str(payload.get("timeline") or "TBD"),
        str(payload.get("scope") or ""),
        str(payload.get("tier") or "Standard"),
        str(payload.get("status") or "Active"),
        str(payload.get("notes") or ""),
        1 if payload.get("mediaNeeded") or payload.get("media_needed") else 0,
        str(payload.get("mediaBrief") or payload.get("media_brief") or ""),
        now,
    )
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        if cid:
            conn.execute(
                """
                UPDATE clients SET client_name=?, contact=?, service_type=?, budget=?, timeline=?,
                  scope=?, tier=?, status=?, notes=?, media_needed=?, media_brief=?, updated_at=?
                WHERE id=?
                """,
                fields + (int(cid),),
            )
            row_id = int(cid)
        else:
            existing = conn.execute("SELECT id FROM clients WHERE lower(client_name)=lower(?)", (name,)).fetchone()
            if existing:
                row_id = existing["id"]
                conn.execute(
                    """
                    UPDATE clients SET client_name=?, contact=?, service_type=?, budget=?, timeline=?,
                      scope=?, tier=?, status=?, notes=?, media_needed=?, media_brief=?, updated_at=?
                    WHERE id=?
                    """,
                    fields + (row_id,),
                )
            else:
                cur = conn.execute(
                    """
                    INSERT INTO clients (client_name, contact, service_type, budget, timeline,
                      scope, tier, status, notes, media_needed, media_brief, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    fields + (now,),
                )
                row_id = cur.lastrowid
        conn.commit()
        row = conn.execute("SELECT * FROM clients WHERE id=?", (row_id,)).fetchone()
        return dict(row) if row else {}


def db_delete_client(cid):
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute("DELETE FROM clients WHERE id=?", (int(cid),))
        conn.commit()
        return cur.rowcount > 0


def get_oci_metrics():
    cores = os.cpu_count() or 1
    load1 = 0.0
    try:
        with open("/proc/loadavg", "r") as f:
            load1 = float(f.read().split()[0])
    except Exception:
        pass
    cpu_pct = min(100.0, round((load1 / max(cores, 1)) * 100.0, 1))

    mem_total_gb = 0.0
    mem_used_gb = 0.0
    mem_pct = 0.0
    try:
        info = {}
        with open("/proc/meminfo", "r") as f:
            for line in f:
                parts = line.split()
                if len(parts) >= 2:
                    info[parts[0].rstrip(":")] = int(parts[1])
        total_kb = info.get("MemTotal", 0)
        avail_kb = info.get("MemAvailable", info.get("MemFree", 0))
        if total_kb:
            used_kb = max(0, total_kb - avail_kb)
            mem_total_gb = round(total_kb / (1024 * 1024), 1)
            mem_used_gb = round(used_kb / (1024 * 1024), 1)
            mem_pct = round((used_kb / total_kb) * 100.0, 1)
    except Exception:
        pass

    disk_total_gb = 0.0
    disk_used_gb = 0.0
    disk_free_gb = 0.0
    disk_pct = 0.0
    try:
        du = shutil.disk_usage("/")
        disk_total_gb = round(du.total / (1024 ** 3), 1)
        disk_used_gb = round(du.used / (1024 ** 3), 1)
        disk_free_gb = round(du.free / (1024 ** 3), 1)
        disk_pct = round((du.used / max(du.total, 1)) * 100.0, 1)
    except Exception:
        pass

    uptime_days = 0.0
    try:
        with open("/proc/uptime", "r") as f:
            uptime_days = round(float(f.read().split()[0]) / 86400.0, 1)
    except Exception:
        pass

    return {
        "cpuCores": cores,
        "load1": load1,
        "cpuPct": cpu_pct,
        "memTotalGb": mem_total_gb,
        "memUsedGb": mem_used_gb,
        "memPct": mem_pct,
        "diskTotalGb": disk_total_gb,
        "diskUsedGb": disk_used_gb,
        "diskFreeGb": disk_free_gb,
        "diskPct": disk_pct,
        "uptimeDays": uptime_days,
    }


def fetch_n8n_data():
    if not N8N_API_KEY:
        return [], [], 0
    headers = {"X-N8N-API-KEY": N8N_API_KEY}
    workflows = []
    executions = []
    execs_today = 0
    today = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    try:
        _, wf_resp = http_json(f"{N8N_API_URL}/workflows?limit=100", headers=headers, timeout=10)
        for w in wf_resp.get("data", []):
            if w.get("id") in VO_WORKFLOW_IDS:
                workflows.append({
                    "id": w.get("id"),
                    "name": w.get("name"),
                    "active": bool(w.get("active")),
                    "updatedAt": w.get("updatedAt"),
                })
        workflows.sort(key=lambda x: x["name"])
    except Exception:
        pass

    try:
        _, ex_resp = http_json(f"{N8N_API_URL}/executions?limit=250", headers=headers, timeout=10)
        wf_names = {w["id"]: w["name"] for w in workflows}
        for e in ex_resp.get("data", []):
            if str(e.get("startedAt") or "").startswith(today):
                execs_today += 1
            if e.get("workflowId") in VO_WORKFLOW_IDS:
                executions.append({
                    "id": e.get("id"),
                    "workflowId": e.get("workflowId"),
                    "workflowName": wf_names.get(e.get("workflowId"), e.get("workflowId")),
                    "status": e.get("status"),
                    "mode": e.get("mode"),
                    "startedAt": e.get("startedAt"),
                    "stoppedAt": e.get("stoppedAt"),
                })
    except Exception:
        pass
    return workflows, executions, execs_today


def get_free_tier_status(n8n_execs_today=0, force=False):
    now = time.time()
    today = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    flow_credits_today = 0
    cached_flow = None
    with _CACHE_LOCK:
        if not force and (now - _FREETIER_CACHE["ts"] < 30) and isinstance(_FREETIER_CACHE["data"], dict):
            if _FREETIER_CACHE["data"].get("date") == today:
                cached_flow = _FREETIER_CACHE["data"].get("flowCreditsToday")

    if cached_flow is None:
        flow_credits_today = 0
        if N8N_API_KEY:
            try:
                _, wf = http_json(
                    f"{N8N_API_URL}/workflows/xM0NGZV634M9H9AQ",
                    headers={"X-N8N-API-KEY": N8N_API_KEY},
                    timeout=8,
                )
                sd = wf.get("staticData") if isinstance(wf, dict) else {}
                by_date = (sd or {}).get("global", {}).get("flowCreditsByDate", {})
                if isinstance(by_date, dict):
                    flow_credits_today = int(by_date.get(today, 0) or 0)
            except Exception:
                flow_credits_today = 0
        with _CACHE_LOCK:
            _FREETIER_CACHE["ts"] = now
            _FREETIER_CACHE["data"] = {"date": today, "flowCreditsToday": flow_credits_today}
    else:
        flow_credits_today = int(cached_flow or 0)

    n8n_limit = 500
    n8n_threshold = 450
    flow_limit = 50
    flow_threshold = 45
    n8n_blocked = n8n_execs_today >= n8n_threshold
    flow_blocked = flow_credits_today >= flow_threshold
    allowed = not (n8n_blocked or flow_blocked)

    warnings = []
    if n8n_blocked:
        warnings.append(f"n8n executions reached {n8n_execs_today}/{n8n_limit} (90% threshold {n8n_threshold})")
    if flow_blocked:
        warnings.append(f"Google Flow credits {flow_credits_today} >= {flow_threshold}/{flow_limit} (90% threshold)")

    return {
        "allowed": allowed,
        "n8nExecutionsToday": n8n_execs_today,
        "n8nLimit": n8n_limit,
        "n8nThreshold": n8n_threshold,
        "flowCreditsToday": flow_credits_today,
        "flowLimit": flow_limit,
        "flowThreshold": flow_threshold,
        "warning": "; ".join(warnings) if warnings else "Within free-tier limits",
    }


def get_cached_github_issues(force=False):
    now = time.time()
    with _CACHE_LOCK:
        if not force and (now - _GITHUB_CACHE["ts"] < 120) and _GITHUB_CACHE["issues"]:
            return _GITHUB_CACHE["issues"]
    try:
        issues = fetch_github_issues(GITHUB_REPO, GITHUB_TOKEN, state="all", per_page=100)
        with _CACHE_LOCK:
            _GITHUB_CACHE["ts"] = now
            _GITHUB_CACHE["issues"] = issues
        return issues
    except Exception:
        with _CACHE_LOCK:
            return _GITHUB_CACHE["issues"]


def merge_clients_and_cases(crm_clients, parsed_cases):
    by_name = {}
    for row in crm_clients:
        key = row["client_name"].strip().lower()
        by_name[key] = {
            "crmId": row["id"],
            "clientName": row["client_name"],
            "contact": row["contact"],
            "serviceType": row["service_type"],
            "budget": row["budget"],
            "timeline": row["timeline"],
            "scope": row["scope"],
            "tier": row["tier"],
            "status": row["status"],
            "notes": row["notes"],
            "mediaNeeded": bool(row["media_needed"]),
            "mediaBrief": row["media_brief"],
            "createdAt": row["created_at"],
            "updatedAt": row["updated_at"],
            "source": "crm",
            "cases": [],
        }

    for c in parsed_cases:
        key = (c.get("clientName") or "Unnamed Client").strip().lower()
        if key not in by_name:
            by_name[key] = {
                "crmId": None,
                "clientName": c.get("clientName") or "Unnamed Client",
                "contact": c.get("contact") or "",
                "serviceType": c.get("serviceType") or "Marketing + AI Automation",
                "budget": c.get("budget") or "TBD",
                "timeline": c.get("timeline") or "TBD",
                "scope": c.get("scope") or "",
                "tier": "Active Case",
                "status": c.get("status") or "Active",
                "notes": "",
                "mediaNeeded": bool(c.get("mediaNeeded")),
                "mediaBrief": c.get("mediaBrief") or "",
                "createdAt": c.get("createdAt"),
                "updatedAt": c.get("updatedAt"),
                "source": "github",
                "cases": [],
            }
        else:
            entry = by_name[key]
            entry["source"] = "crm+github"
            if not entry["contact"] and c.get("contact"):
                entry["contact"] = c["contact"]
            if (not entry["budget"] or entry["budget"] == "TBD") and c.get("budget"):
                entry["budget"] = c["budget"]
            if (not entry["timeline"] or entry["timeline"] == "TBD") and c.get("timeline"):
                entry["timeline"] = c["timeline"]
            if not entry["scope"] and c.get("scope"):
                entry["scope"] = c["scope"]
        by_name[key]["cases"].append(c)

    clients = list(by_name.values())
    clients.sort(key=lambda x: x.get("updatedAt") or "", reverse=True)
    return clients


def _extract_waiting_meta(exec_obj):
    raw_str = json.dumps(exec_obj.get("data") or "", ensure_ascii=False)
    app_m = re.search(r"https://n8n\.alsakronline\.com/webhook-waiting/[^\s\"\\]+decision=approved", raw_str)
    rej_m = re.search(r"https://n8n\.alsakronline\.com/webhook-waiting/[^\s\"\\]+decision=rejected", raw_str)
    if not app_m and exec_obj.get("id"):
        base_m = re.search(r"https://n8n\.alsakronline\.com/webhook-waiting/[^\s\"\\]+", raw_str)
        if base_m:
            base = base_m.group(0)
            sep = "&" if "?" in base else "?"
            app_url = f"{base}{sep}decision=approved"
            rej_url = f"{base}{sep}decision=rejected"
        else:
            app_url, rej_url = "", ""
    else:
        app_url = app_m.group(0) if app_m else ""
        rej_url = rej_m.group(0) if rej_m else (app_url.replace("decision=approved", "decision=rejected") if app_url else "")

    iss_m = re.search(r"https://github\.com/[^/]+/[^/]+/issues/(\d+)", raw_str)
    case_m = re.search(r"Case:\s*(TEST-[A-Z0-9-]+|C-\d{8}-\d{3,4}|[A-Z0-9_-]{3,})", raw_str) or re.search(r'"caseId"\s*:\s*"([^"]+)"', raw_str)
    gate_m = re.search(r"Gate:\s*([^\\n\"]+)", raw_str) or re.search(r'"gateName"\s*:\s*"([^"]+)"', raw_str)
    client_m = re.search(r'"clientName"\s*:\s*"([^"]+)"', raw_str)

    return {
        "executionId": str(exec_obj.get("id") or ""),
        "issueNumber": int(iss_m.group(1)) if iss_m else None,
        "caseId": case_m.group(1).strip() if case_m else "",
        "gate": gate_m.group(1).strip() if gate_m else "CEO Approval Gate",
        "clientName": client_m.group(1).strip() if client_m else "Client",
        "approveUrl": app_url,
        "rejectUrl": rej_url,
        "startedAt": exec_obj.get("startedAt"),
        "htmlUrl": iss_m.group(0) if iss_m else "",
    }


def fetch_live_waiting_approvals():
    if not N8N_API_KEY:
        return []
    waiting_ids = []
    try:
        out = subprocess.check_output(
            [
                "docker",
                "exec",
                "n8n-postgres",
                "psql",
                "-U",
                "n8n",
                "-d",
                "n8n",
                "-tAc",
                "SELECT id FROM execution_entity WHERE \"workflowId\"='approval-queue' AND status='waiting' ORDER BY id DESC LIMIT 25;",
            ],
            stderr=subprocess.DEVNULL,
            timeout=5,
        ).decode("utf-8", errors="ignore")
        waiting_ids = [ln.strip() for ln in out.splitlines() if ln.strip().isdigit()]
    except Exception:
        waiting_ids = []

    items = []
    for eid in waiting_ids:
        try:
            _, ex = http_json(
                f"{N8N_API_URL}/executions/{eid}?includeData=true",
                headers={"X-N8N-API-KEY": N8N_API_KEY},
                timeout=10,
            )
            if ex.get("workflowId") == "approval-queue" and ex.get("status") == "waiting":
                items.append(_extract_waiting_meta(ex))
        except Exception:
            continue
    return items


def decide_waiting_approval(execution_id, decision):
    dec = str(decision or "").strip().lower()
    if dec not in ("approved", "rejected"):
        return 400, {"ok": False, "error": "decision must be 'approved' or 'rejected'"}
    if not N8N_API_KEY:
        return 500, {"ok": False, "error": "N8N_API_KEY not configured"}
    eid = str(execution_id or "").strip()
    if not eid.isdigit():
        return 400, {"ok": False, "error": "Valid numeric executionId is required"}

    try:
        _, ex = http_json(
            f"{N8N_API_URL}/executions/{eid}?includeData=true",
            headers={"X-N8N-API-KEY": N8N_API_KEY},
            timeout=10,
        )
    except urllib.error.HTTPError as e:
        return e.code, {"ok": False, "error": f"Failed to load execution {eid}: HTTP {e.code}"}
    except Exception as e:
        return 502, {"ok": False, "error": str(e)}

    if ex.get("workflowId") != "approval-queue" or ex.get("status") != "waiting":
        return 409, {"ok": False, "error": f"Execution {eid} is not waiting in approval-queue (status={ex.get('status')})"}

    meta = _extract_waiting_meta(ex)
    target_url = meta["approveUrl"] if dec == "approved" else meta["rejectUrl"]
    if not target_url:
        return 422, {"ok": False, "error": f"Could not extract signed resumeUrl for execution {eid}"}

    req = urllib.request.Request(target_url, headers={"User-Agent": "VirtualOfficeDashboard/1.0"}, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            http_status = resp.status
    except urllib.error.HTTPError as e:
        return e.code, {"ok": False, "error": f"n8n resume call failed: HTTP {e.code}"}
    except Exception as e:
        return 502, {"ok": False, "error": str(e)}

    with _CACHE_LOCK:
        _GITHUB_CACHE["ts"] = 0.0
    return 200, {
        "ok": True,
        "executionId": eid,
        "decision": dec,
        "caseId": meta.get("caseId"),
        "issueNumber": meta.get("issueNumber"),
        "httpStatus": http_status,
    }


def chat_with_agent(payload):
    agent_name = str(payload.get("agentName") or "").strip()
    message = str(payload.get("message") or "").strip()
    if not agent_name or not message:
        return 400, {"ok": False, "error": "agentName and message are required"}

    agents = load_agents(AGENTS_DIR)
    ag = next((a for a in agents if a["name"] == agent_name), None)
    if not ag:
        return 404, {"ok": False, "error": f"Unknown agent: {agent_name}"}

    ov = build_overview(force_refresh=False)
    k = ov.get("kpis", {})
    ft = ov.get("freeTier", {})
    oci = ov.get("oci", {})
    active_cases = [c for c in ov.get("cases", []) if c.get("status") != "Closed"][:5]
    case_lines = ", ".join(f"{c['caseId']} ({c['clientName']} - {c['currentStage']})" for c in active_cases) or "None"
    context_summary = (
        f"Workflows active: {k.get('activeWorkflows', 0)}/{k.get('totalWorkflows', 16)}; "
        f"Cases: {k.get('totalCases', 0)} total ({k.get('activeCases', 0)} active, {k.get('pendingApprovals', 0)} gates waiting); "
        f"Active cases: {case_lines}; "
        f"Guardrails: n8n {ft.get('n8nExecutionsToday', 0)}/{ft.get('n8nLimit', 500)} today, "
        f"Flow {ft.get('flowCreditsToday', 0)}/{ft.get('flowLimit', 50)}; "
        f"OCI CPU {oci.get('cpuPct', 0)}%, RAM {oci.get('memPct', 0)}%, Disk {oci.get('diskPct', 0)}%."
    )

    history = payload.get("history")
    if not isinstance(history, list):
        history = []

    try:
        st, resp = http_json(
            f"{N8N_WEBHOOK_BASE}/agent-chat",
            method="POST",
            body={
                "agentName": ag["name"],
                "agentRole": ag["role"],
                "systemPrompt": ag.get("prompt", ""),
                "message": message,
                "contextSummary": context_summary,
                "history": history[-6:],
            },
            timeout=45,
        )
        return st, resp
    except Exception as e:
        return 502, {"ok": False, "error": str(e)}


def build_overview(force_refresh=False):
    workflows, executions, execs_today = fetch_n8n_data()
    agents = enrich_agents_with_n8n(load_agents(AGENTS_DIR), workflows, executions)
    issues = get_cached_github_issues(force=force_refresh)
    parsed = parse_cases_from_issues(issues)
    waiting_live = fetch_live_waiting_approvals()
    live_by_issue = {w["issueNumber"]: w for w in waiting_live if w.get("issueNumber")}
    live_by_case = {w["caseId"]: w for w in waiting_live if w.get("caseId")}

    approvals = []
    seen_exec_ids = set()
    for a in parsed["pendingApprovals"]:
        item = dict(a)
        match = live_by_issue.get(a.get("issueNumber")) or live_by_case.get(a.get("caseId"))
        if match:
            item["executionId"] = match["executionId"]
            item["canDecideLive"] = True
            seen_exec_ids.add(match["executionId"])
        else:
            item["executionId"] = None
            item["canDecideLive"] = False
        approvals.append(item)

    for w in waiting_live:
        if w["executionId"] not in seen_exec_ids:
            approvals.insert(0, {
                "issueNumber": w.get("issueNumber") or 0,
                "caseId": w.get("caseId") or "LIVE",
                "clientName": w.get("clientName") or "Client",
                "gate": w.get("gate") or "CEO Approval Gate",
                "title": f"[APPROVAL] {w.get('gate')}: {w.get('caseId')}",
                "comments": 0,
                "htmlUrl": w.get("htmlUrl") or "",
                "createdAt": w.get("startedAt") or "",
                "executionId": w["executionId"],
                "canDecideLive": True,
            })

    crm_clients = db_list_clients()
    clients = merge_clients_and_cases(crm_clients, parsed["cases"])
    free_tier = get_free_tier_status(n8n_execs_today=execs_today, force=force_refresh)
    oci = get_oci_metrics()
    reports = read_reports(REPORTS_DIR)

    active_wfs = sum(1 for w in workflows if w.get("active"))
    closed_cases = sum(1 for c in parsed["cases"] if c.get("status") == "Closed")
    active_cases = len(parsed["cases"]) - closed_cases

    return {
        "mode": "live",
        "generatedAt": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "repo": GITHUB_REPO,
        "n8nUrl": "https://n8n.alsakronline.com",
        "oci": oci,
        "freeTier": free_tier,
        "kpis": {
            "activeWorkflows": active_wfs,
            "totalWorkflows": len(workflows),
            "totalClients": len(clients),
            "totalCases": len(parsed["cases"]),
            "activeCases": active_cases,
            "closedCases": closed_cases,
            "pendingApprovals": len(approvals),
            "openFlowJobs": sum(1 for j in parsed["flowJobs"] if j.get("state") == "open"),
            "monthlyCostUsd": 0.0,
        },
        "workflows": workflows,
        "agents": agents,
        "clients": clients,
        "cases": parsed["cases"],
        "pendingApprovals": approvals,
        "flowJobs": parsed["flowJobs"],
        "recentExecutions": executions[:40],
        "reports": reports,
    }


class DashboardHandler(BaseHTTPRequestHandler):
    server_version = "VirtualOfficeDashboard/1.0"

    def log_message(self, fmt, *args):
        sys.stderr.write(f"[{datetime.datetime.now().strftime('%H:%M:%S')}] {fmt % args}\n")

    def _send_json(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self):
        length = int(self.headers.get("Content-Length", "0") or "0")
        if length <= 0:
            return {}
        raw = self.rfile.read(min(length, 1024 * 1024)).decode("utf-8")
        return json.loads(raw) if raw else {}

    def _serve_static(self, rel_path):
        clean = rel_path.lstrip("/") or "index.html"
        target = os.path.abspath(os.path.join(STATIC_DIR, clean))
        if not target.startswith(os.path.abspath(STATIC_DIR)):
            self.send_error(403)
            return
        if os.path.isdir(target):
            target = os.path.join(target, "index.html")
        if not os.path.isfile(target):
            self.send_error(404)
            return
        ctype, _ = mimetypes.guess_type(target)
        ctype = ctype or "application/octet-stream"
        with open(target, "rb") as f:
            data = f.read()
        self.send_response(200)
        if ctype.startswith("text/") or ctype in ("application/javascript", "application/json", "image/svg+xml"):
            self.send_header("Content-Type", f"{ctype}; charset=utf-8")
        else:
            self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_OPTIONS(self):
        self._send_json(204, {})

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)
        force = qs.get("refresh", ["0"])[0] == "1"

        if path == "/api/health":
            return self._send_json(200, {"status": "ok", "service": "virtual-office-dashboard"})
        if path == "/api/overview":
            return self._send_json(200, build_overview(force_refresh=force))
        if path == "/api/agents":
            ov = build_overview(force_refresh=force)
            return self._send_json(200, {"agents": ov["agents"]})
        if path == "/api/clients":
            ov = build_overview(force_refresh=force)
            return self._send_json(200, {"clients": ov["clients"], "cases": ov["cases"]})
        if path == "/api/office/layout":
            return self._send_json(200, db_get_layout())
        if path == "/api/approvals/live":
            return self._send_json(200, {"approvals": fetch_live_waiting_approvals()})

        return self._serve_static(path)

    def do_POST(self):
        path = urlparse(self.path).path
        try:
            payload = self._read_json_body()
        except Exception as e:
            return self._send_json(400, {"error": f"Invalid JSON: {e}"})

        if path == "/api/clients":
            try:
                client = db_upsert_client(payload)
            except Exception as e:
                return self._send_json(400, {"error": str(e)})
            launched = None
            if payload.get("launchCase"):
                try:
                    intake_payload = {
                        "caseId": payload.get("caseId") or "",
                        "clientName": client["client_name"],
                        "scope": client["scope"] or payload.get("scope") or "Marketing & AI Automation",
                        "budget": client["budget"] or "TBD",
                        "timeline": client["timeline"] or "TBD",
                        "contact": client["contact"] or "Not provided",
                        "serviceType": client["service_type"],
                        "mediaNeeded": bool(client["media_needed"]),
                        "mediaBrief": client["media_brief"],
                        "source": "dashboard-crm",
                    }
                    _, launched = http_json(f"{N8N_WEBHOOK_BASE}/client-intake", method="POST", body=intake_payload, timeout=15)
                except Exception as e:
                    launched = {"error": str(e)}
            return self._send_json(200, {"client": client, "launchedCase": launched})

        if path == "/api/cases/launch":
            try:
                db_upsert_client(payload)
            except Exception:
                pass
            try:
                st, resp = http_json(f"{N8N_WEBHOOK_BASE}/client-intake", method="POST", body=payload, timeout=15)
                return self._send_json(st, resp)
            except Exception as e:
                return self._send_json(502, {"error": str(e)})

        if path == "/api/emergency-stop":
            try:
                st, resp = http_json(
                    f"{N8N_WEBHOOK_BASE}/emergency-stop",
                    method="POST",
                    body={
                        "caseId": payload.get("caseId", "GLOBAL"),
                        "reason": payload.get("reason", "Triggered from Virtual Office Dashboard"),
                        "initiatedBy": "CEO (Live Dashboard)",
                    },
                    timeout=15,
                )
                return self._send_json(st, resp)
            except Exception as e:
                return self._send_json(502, {"error": str(e)})

        if path == "/api/office/layout":
            try:
                return self._send_json(200, db_save_layout(payload.get("layout", payload)))
            except Exception as e:
                return self._send_json(400, {"error": str(e)})

        if path == "/api/approvals/decide":
            st, resp = decide_waiting_approval(payload.get("executionId"), payload.get("decision"))
            return self._send_json(st, resp)

        if path == "/api/agents/chat":
            st, resp = chat_with_agent(payload)
            return self._send_json(st, resp)

        return self._send_json(404, {"error": "Not found"})

    def do_DELETE(self):
        path = urlparse(self.path).path
        if path == "/api/office/layout":
            return self._send_json(200, db_reset_layout())
        if path.startswith("/api/clients/"):
            cid = path.split("/")[-1]
            if not cid.isdigit():
                return self._send_json(400, {"error": "Invalid client ID"})
            deleted = db_delete_client(int(cid))
            return self._send_json(200 if deleted else 404, {"deleted": deleted, "id": int(cid)})
        return self._send_json(404, {"error": "Not found"})


def main():
    init_db()
    server = ThreadingHTTPServer((HOST, PORT), DashboardHandler)
    print(f"Virtual Office Dashboard listening on http://{HOST}:{PORT} (static={STATIC_DIR})")
    server.serve_forever()


if __name__ == "__main__":
    main()
