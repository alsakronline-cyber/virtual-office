#!/usr/bin/env python3
"""
Virtual Office Live Operations Dashboard & CRM Server (Stage 4B + 4C).
Pure Python 3.10 stdlib HTTP + SQLite server running on 127.0.0.1:8095 behind Nginx (/office/).
"""
import datetime
import json
import mimetypes
import os
import shutil
import sqlite3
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
        conn.commit()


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


def build_overview(force_refresh=False):
    workflows, executions, execs_today = fetch_n8n_data()
    agents = enrich_agents_with_n8n(load_agents(AGENTS_DIR), workflows, executions)
    issues = get_cached_github_issues(force=force_refresh)
    parsed = parse_cases_from_issues(issues)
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
            "pendingApprovals": len(parsed["pendingApprovals"]),
            "openFlowJobs": sum(1 for j in parsed["flowJobs"] if j.get("state") == "open"),
            "monthlyCostUsd": 0.0,
        },
        "workflows": workflows,
        "agents": agents,
        "clients": clients,
        "cases": parsed["cases"],
        "pendingApprovals": parsed["pendingApprovals"],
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
        with open(target, "rb") as f:
            data = f.read()
        self.send_response(200)
        self.send_header("Content-Type", f"{ctype or 'application/octet-stream'}; charset=utf-8")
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

        return self._send_json(404, {"error": "Not found"})

    def do_DELETE(self):
        path = urlparse(self.path).path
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
