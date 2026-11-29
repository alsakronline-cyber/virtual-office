#!/usr/bin/env python3
"""
Virtual Office Live Operations Dashboard & CRM Server (Stage 4B + 4C).
Pure Python 3.10 stdlib HTTP + SQLite server running on 127.0.0.1:8095 behind Nginx (/office/).
"""
import datetime
import glob
import gzip
import hashlib
import hmac
import html
import ipaddress
import json
import mimetypes
import os
import random
import re
import shutil
import socket
import sqlite3
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, quote, urlparse

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(BASE_DIR, ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from vo_data import (  # noqa: E402
    VO_WORKFLOW_IDS,
    enrich_agents_with_n8n,
    fetch_github_issues_cached,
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
BACKUP_DIR = os.environ.get("BACKUP_DIR", "/home/ubuntu/backups/virtual-office")

_CACHE_LOCK = threading.Lock()
_GITHUB_CACHE = {"ts": 0.0, "issues": [], "etag": ""}
_FREETIER_CACHE = {"ts": 0.0, "data": {}}
_RATE_LIMITS = {}


def _check_rate_limit(ip, bucket, max_hits=10, window_sec=3600):
    now = time.time()
    key = f"{bucket}:{ip or 'unknown'}"
    with _CACHE_LOCK:
        hits = [t for t in _RATE_LIMITS.get(key, []) if now - t < window_sec]
        if len(hits) >= max_hits:
            _RATE_LIMITS[key] = hits
            return False
        hits.append(now)
        _RATE_LIMITS[key] = hits
        return True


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
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS portal_cases (
                case_id TEXT PRIMARY KEY,
                client_name TEXT NOT NULL,
                contact TEXT DEFAULT '',
                service_type TEXT DEFAULT 'Marketing + AI Automation',
                budget TEXT DEFAULT 'TBD',
                timeline TEXT DEFAULT 'TBD',
                scope TEXT DEFAULT '',
                status TEXT DEFAULT 'Awaiting CEO Approval',
                created_at TEXT NOT NULL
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


def _portal_row_to_case(row):
    cid = row["case_id"]
    tok = portal_token(cid)
    return {
        "caseId": cid,
        "clientName": row["client_name"],
        "contact": row["contact"],
        "serviceType": row["service_type"],
        "budget": row["budget"],
        "timeline": row["timeline"],
        "scope": row["scope"],
        "status": row["status"] or "Awaiting CEO Approval",
        "currentStage": "1. Intake (Awaiting Gate 1)",
        "progressPct": 12,
        "completedStages": ["intake"],
        "stageList": [
            {
                "stage": "intake",
                "stageLabel": "1. Intake",
                "issueNumber": "Pending Sync",
                "title": f"New Client Case: {cid} - {row['client_name']}",
                "state": "open",
                "labels": ["client-intake"],
                "comments": 0,
                "htmlUrl": "",
                "createdAt": row["created_at"],
                "body": f"Service Track: {row['service_type']}\nBudget: {row['budget']}\nTimeline: {row['timeline']}\nScope: {row['scope']}",
            }
        ],
        "portalPath": f"/portal/{cid}?t={tok}",
        "portalUrl": f"https://n8n.alsakronline.com/portal/{cid}?t={tok}",
        "createdAt": row["created_at"],
        "updatedAt": row["created_at"],
        "syncing": True,
    }


def db_upsert_portal_case(case_id, client_name, contact="", service_type="Marketing + AI Automation", budget="TBD", timeline="TBD", scope="", status="Awaiting CEO Approval"):
    cid = str(case_id or "").strip()
    if not cid:
        return None
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        conn.execute(
            """
            INSERT INTO portal_cases (case_id, client_name, contact, service_type, budget, timeline, scope, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(case_id) DO UPDATE SET
                client_name=excluded.client_name,
                contact=excluded.contact,
                service_type=excluded.service_type,
                budget=excluded.budget,
                timeline=excluded.timeline,
                scope=excluded.scope,
                status=excluded.status
            """,
            (
                cid,
                str(client_name or "Client").strip(),
                str(contact or ""),
                str(service_type or "Marketing + AI Automation"),
                str(budget or "TBD"),
                str(timeline or "TBD"),
                str(scope or ""),
                str(status or "Awaiting CEO Approval"),
                now,
            ),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM portal_cases WHERE case_id=?", (cid,)).fetchone()
        return _portal_row_to_case(row) if row else None


def db_get_portal_case(case_id):
    cid = str(case_id or "").strip()
    if not cid:
        return None
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute("SELECT * FROM portal_cases WHERE case_id=?", (cid,)).fetchone()
        return _portal_row_to_case(row) if row else None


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
        cached_issues = _GITHUB_CACHE["issues"]
        cached_etag = _GITHUB_CACHE.get("etag", "")
        if not force and (now - _GITHUB_CACHE["ts"] < 120) and cached_issues:
            return cached_issues
    try:
        issues, new_etag, not_modified = fetch_github_issues_cached(
            GITHUB_REPO, GITHUB_TOKEN, state="all", per_page=100, etag=cached_etag
        )
        with _CACHE_LOCK:
            _GITHUB_CACHE["ts"] = now
            if not not_modified and issues is not None:
                _GITHUB_CACHE["issues"] = issues
            if new_etag:
                _GITHUB_CACHE["etag"] = new_etag
            return _GITHUB_CACHE["issues"]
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

    approval_num = None
    approval_url = ""
    try:
        run_data = (exec_obj.get("data") or {}).get("resultData", {}).get("runData", {})
        c_runs = run_data.get("Create Approval GitHub Issue") or []
        if c_runs:
            j = (((c_runs[-1].get("data") or {}).get("main") or [[{}]])[0] or [{}])[0].get("json") or {}
            if j.get("number"):
                approval_num = int(j["number"])
            if j.get("html_url"):
                approval_url = str(j["html_url"])
    except Exception:
        pass
    if not approval_num:
        iss_m = (
            re.search(r"GitHub Issue:\s*(https://github\.com/[^/]+/[^/]+/issues/(\d+))", raw_str)
            or re.search(r"GitHub:\s*(https://github\.com/[^/]+/[^/]+/issues/(\d+))", raw_str)
            or re.search(r"https://github\.com/[^/]+/[^/]+/issues/(\d+)", raw_str)
        )
        if iss_m:
            approval_url = iss_m.group(1) if iss_m.lastindex and iss_m.lastindex >= 2 else iss_m.group(0)
            approval_num = int(iss_m.group(2) if iss_m.lastindex and iss_m.lastindex >= 2 else iss_m.group(1))

    case_m = re.search(r"Case:\s*(TEST-[A-Z0-9-]+|C-\d{8}-\d{3,4}|[A-Z0-9_-]{3,})", raw_str) or re.search(r'"caseId"\s*:\s*"([^"]+)"', raw_str)
    gate_m = re.search(r"Gate:\s*([^\\n\"]+)", raw_str) or re.search(r'"gateName"\s*:\s*"([^"]+)"', raw_str)
    client_m = re.search(r'"clientName"\s*:\s*"([^"]+)"', raw_str)

    return {
        "executionId": str(exec_obj.get("id") or ""),
        "issueNumber": approval_num,
        "caseId": case_m.group(1).strip() if case_m else "",
        "gate": gate_m.group(1).strip() if gate_m else "CEO Approval Gate",
        "clientName": client_m.group(1).strip() if client_m else "Client",
        "approveUrl": app_url,
        "rejectUrl": rej_url,
        "startedAt": exec_obj.get("startedAt"),
        "htmlUrl": approval_url,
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


def portal_token(case_id):
    secret = (N8N_API_KEY or "virtual-office-portal-secret").encode("utf-8")
    return hmac.new(secret, str(case_id).encode("utf-8"), hashlib.sha256).hexdigest()[:16]


def get_backup_status():
    if not os.path.isdir(BACKUP_DIR):
        return {"count": 0, "latestFile": None, "latestSizeKb": 0, "latestModifiedAt": None}
    files = sorted(glob.glob(os.path.join(BACKUP_DIR, "vo_backup_*.tar.gz")), reverse=True)
    if not files:
        return {"count": 0, "latestFile": None, "latestSizeKb": 0, "latestModifiedAt": None}
    latest = files[0]
    st = os.stat(latest)
    return {
        "count": len(files),
        "latestFile": os.path.basename(latest),
        "latestSizeKb": round(st.st_size / 1024.0, 1),
        "latestModifiedAt": datetime.datetime.fromtimestamp(st.st_mtime, datetime.timezone.utc).isoformat(),
    }


def _normalize_pdf_text(val):
    s = str(val or "")
    for ch in ("\u2010", "\u2011", "\u2012", "\u2013", "\u2014", "\u2212"):
        s = s.replace(ch, "-")
    for ch in ("\u202f", "\u00a0", "\u2009", "\u2007"):
        s = s.replace(ch, " ")
    return s


def _is_public_url(target_url):
    p = urlparse(target_url)
    if p.scheme not in ("http", "https") or not p.hostname:
        return False
    host = p.hostname.strip().lower()
    if host in ("localhost", "127.0.0.1", "::1") or host.endswith(".local") or host.endswith(".internal"):
        return False
    try:
        infos = socket.getaddrinfo(host, p.port or (443 if p.scheme == "https" else 80), type=socket.SOCK_STREAM)
    except Exception:
        return False
    if not infos:
        return False
    for info in infos:
        ip_str = info[4][0].split("%")[0]
        try:
            ip_obj = ipaddress.ip_address(ip_str)
            if not ip_obj.is_global:
                return False
        except Exception:
            return False
    return True


def _decode_http_body(resp):
    raw = resp.read(512 * 1024)
    enc = (resp.headers.get("Content-Encoding") or "").lower()
    if "gzip" in enc:
        raw = gzip.decompress(raw)
    elif "deflate" in enc:
        try:
            raw = zlib.decompress(raw)
        except Exception:
            raw = zlib.decompress(raw, -zlib.MAX_WBITS)
    return raw.decode("utf-8", errors="replace")


def _extract_candidate_url(url="", scope=""):
    for candidate in (url, scope):
        s = str(candidate or "").strip()
        if not s:
            continue
        m = re.search(r"https?://[^\s<>'\"|,;)\]]+", s, re.IGNORECASE)
        if m:
            return m.group(0).rstrip(".,;:")
        m2 = re.search(r"\b(?:www\.)?[a-z0-9][a-z0-9-]+\.(?:com|net|org|io|ai|co|eg|sa|ae|uk|de|shop|store|tech)(?:/[^\s<>'\"|,]*)?", s, re.IGNORECASE)
        if m2:
            val = m2.group(0).rstrip(".,;:")
            return val if val.startswith("http") else f"https://{val}"
    return ""


def inspect_client_website(url="", client_name="", scope=""):
    target_url = _extract_candidate_url(url, scope)
    browser_hdrs = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9,ar;q=0.8",
        "Accept-Encoding": "gzip, deflate",
    }
    fetched_url = ""
    title = ""
    description = ""
    headings = []
    text_snippet = ""
    fetch_error = ""

    if target_url:
        if not _is_public_url(target_url):
            fetch_error = "Blocked non-public URL"
        else:
            try:
                req = urllib.request.Request(target_url, headers=browser_hdrs, method="GET")
                with urllib.request.urlopen(req, timeout=12) as resp:
                    fetched_url = resp.geturl() or target_url
                    html_doc = _decode_http_body(resp)
                t_m = re.search(r"<title[^>]*>([\s\S]*?)</title>", html_doc, re.IGNORECASE)
                if t_m:
                    title = html.unescape(re.sub(r"\s+", " ", t_m.group(1))).strip()
                d_m = (
                    re.search(r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([\s\S]*?)["\']', html_doc, re.IGNORECASE)
                    or re.search(r'<meta[^>]+content=["\']([\s\S]*?)["\'][^>]+name=["\']description["\']', html_doc, re.IGNORECASE)
                    or re.search(r'<meta[^>]+property=["\']og:description["\'][^>]+content=["\']([\s\S]*?)["\']', html_doc, re.IGNORECASE)
                )
                if d_m:
                    description = html.unescape(re.sub(r"\s+", " ", d_m.group(1))).strip()
                for hm in re.finditer(r"<h[12][^>]*>([\s\S]*?)</h[12]>", html_doc, re.IGNORECASE):
                    htxt = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", hm.group(1)))).strip()
                    if htxt and htxt not in headings:
                        headings.append(htxt[:140])
                    if len(headings) >= 12:
                        break
                cleaned = re.sub(r"<(script|style|noscript|svg)[^>]*>[\s\S]*?</\1>", " ", html_doc, flags=re.IGNORECASE)
                cleaned = re.sub(r"<[^>]+>", " ", cleaned)
                cleaned = html.unescape(re.sub(r"\s+", " ", cleaned)).strip()
                text_snippet = cleaned[:4500]
            except Exception as e:
                fetch_error = str(e)

    domain_or_brand = ""
    if target_url:
        domain_or_brand = urlparse(target_url).hostname or ""
    if not domain_or_brand:
        domain_or_brand = str(client_name or "").strip()

    search_snippets = []
    if domain_or_brand:
        try:
            q_url = f"https://html.duckduckgo.com/html/?q={quote(domain_or_brand)}"
            req = urllib.request.Request(q_url, headers=browser_hdrs, method="GET")
            with urllib.request.urlopen(req, timeout=8) as resp:
                s_html = _decode_http_body(resp)
            titles = re.findall(r'class="result__a"[^>]*>([\s\S]*?)</a>', s_html, re.IGNORECASE)
            snips = re.findall(r'class="result__snippet"[^>]*>([\s\S]*?)</a>', s_html, re.IGNORECASE)
            for idx, rt in enumerate(titles[:5]):
                t_clean = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", rt))).strip()
                s_clean = ""
                if idx < len(snips):
                    s_clean = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", snips[idx]))).strip()
                if t_clean or s_clean:
                    search_snippets.append(f"{t_clean} — {s_clean}".strip(" —"))
        except Exception:
            pass

    ctx_parts = []
    if fetched_url or title or description or text_snippet:
        ctx_parts.append(f"LIVE WEBSITE VERIFIED ({fetched_url or target_url}):")
        if title:
            ctx_parts.append(f"Page Title: {title}")
        if description:
            ctx_parts.append(f"Meta Description: {description}")
        if headings:
            ctx_parts.append(f"Key Headings: {' | '.join(headings[:10])}")
        if text_snippet:
            ctx_parts.append(f"Website Content Excerpt:\n{text_snippet[:3500]}")
    elif target_url and fetch_error:
        ctx_parts.append(f"Attempted Website ({target_url}): unavailable ({fetch_error})")

    if search_snippets:
        ctx_parts.append("WEB SEARCH SNIPPETS:\n" + "\n".join(f"- {s}" for s in search_snippets))

    site_context = "\n\n".join(ctx_parts) if ctx_parts else "No external website URL was provided or fetched."
    return {
        "ok": True,
        "requestedUrl": target_url,
        "fetchedUrl": fetched_url,
        "title": title,
        "description": description,
        "headings": headings,
        "textSnippet": text_snippet,
        "searchSnippets": search_snippets,
        "siteContext": site_context,
        "fetchError": fetch_error,
    }


def render_case_report_html(cs):
    stages = cs.get("stageList") or []
    sections = []
    for st in stages:
        sections.append(
            f"<section class='stage-card'><h3>#{html.escape(_normalize_pdf_text(st.get('issueNumber', '')))} - {html.escape(_normalize_pdf_text(st.get('stageLabel', '')))}: "
            f"{html.escape(_normalize_pdf_text(st.get('title', '')))}</h3>"
            f"<pre>{html.escape(_normalize_pdf_text(st.get('body', '')))}</pre></section>"
        )
    sections_html = "\n".join(sections) or "<p>No stage artifacts logged yet.</p>"
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"/>
<title>Al Sakr Virtual Office - Case Report {html.escape(_normalize_pdf_text(cs.get('caseId', '')))}</title>
<style>
  body {{ font-family: Inter, system-ui, sans-serif; color: #0f172a; max-width: 920px; margin: 28px auto; padding: 0 20px; line-height: 1.55; }}
  header {{ display: flex; justify-content: space-between; align-items: center; border-bottom: 2px solid #1e3a8a; padding-bottom: 14px; margin-bottom: 20px; }}
  .brand {{ font-size: 1.3rem; font-weight: 800; color: #1e3a8a; }}
  .meta-grid {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 10px; padding: 14px; margin-bottom: 22px; }}
  .meta-item small {{ display: block; color: #64748b; font-size: 0.72rem; text-transform: uppercase; }}
  .stage-card {{ border: 1px solid #e2e8f0; border-radius: 10px; padding: 14px; margin-bottom: 14px; page-break-inside: avoid; }}
  .stage-card h3 {{ margin: 0 0 8px; font-size: 0.98rem; color: #0f172a; }}
  pre {{ white-space: pre-wrap; word-break: break-word; font-family: Inter, system-ui, sans-serif; font-size: 0.84rem; line-height: 1.55; background: #f1f5f9; padding: 12px; border-radius: 8px; margin: 0; }}
  .print-btn {{ background: #2563eb; color: #fff; border: none; padding: 9px 16px; border-radius: 8px; font-weight: 600; cursor: pointer; }}
  @media print {{ .no-print {{ display: none; }} body {{ margin: 0; }} }}
</style></head><body>
<header>
  <div><div class="brand">Al Sakr Virtual Office</div><small>Official Case Delivery Dossier &amp; Audit Report</small></div>
  <button class="print-btn no-print" onclick="window.print()">🖨️ Print / Save PDF</button>
</header>
<div class="meta-grid">
  <div class="meta-item"><small>Case ID</small><strong>{html.escape(cs.get('caseId', ''))}</strong></div>
  <div class="meta-item"><small>Client</small><strong>{html.escape(cs.get('clientName', ''))}</strong></div>
  <div class="meta-item"><small>Status / Progress</small><strong>{html.escape(cs.get('status', ''))} ({cs.get('progressPct', 0)}%)</strong></div>
  <div class="meta-item"><small>Service Track</small><strong>{html.escape(cs.get('serviceType') or 'Marketing + AI Automation')}</strong></div>
  <div class="meta-item"><small>Budget / Timeline</small><strong>{html.escape(cs.get('budget') or 'TBD')} · {html.escape(cs.get('timeline') or 'TBD')}</strong></div>
  <div class="meta-item"><small>QA Score / Flow</small><strong>{html.escape(str(cs.get('qaScore') if cs.get('qaScore') is not None else 'N/A'))}/100 · {html.escape(cs.get('mediaStatus') or 'N/A')}</strong></div>
</div>
<h2>Stage Deliverables</h2>
{sections_html}
</body></html>"""


def render_client_portal_html(cs):
    milestones = [
        ("intake", "1. Brief Received"),
        ("research", "2. Market & AI Research"),
        ("strategy", "3. Growth Strategy"),
        ("task-plan", "4. Execution Plan"),
        ("draft", "5. Creative & Automation Draft"),
        ("qa", "6. Quality & Compliance Check"),
        ("analytics", "7. KPI Instrumentation"),
        ("closed", "8. Final Delivery"),
    ]
    done_set = set(cs.get("completedStages") or [])
    steps_html = "".join(
        f"<div class='step {'done' if k in done_set else ''}'><span>{'✓' if k in done_set else '•'}</span>{html.escape(lbl)}</div>"
        for k, lbl in milestones
    )
    pct = int(cs.get("progressPct") or 0)
    cid = cs.get("caseId", "")
    tok = portal_token(cid)
    refresh_url = f"/portal/{quote(str(cid))}?t={quote(tok)}&refresh=1"
    is_syncing = bool(cs.get("syncing"))
    meta_refresh = '<meta http-equiv="refresh" content="8"/>' if is_syncing else ""
    sync_badge = (
        '<span class="sync-badge">● Syncing live pipeline status…</span>'
        if is_syncing else ""
    )
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"/><meta name="viewport" content="width=device-width,initial-scale=1"/>{meta_refresh}
<title>{html.escape(cs.get('clientName', 'Client'))} — Project Portal | Al Sakr Virtual Office</title>
<style>
  body {{ margin: 0; font-family: Inter, system-ui, sans-serif; background: #070b14; color: #eef2ff; padding: 28px 16px; }}
  .wrap {{ max-width: 720px; margin: 0 auto; background: #121b30; border: 1px solid #243356; border-radius: 16px; padding: 24px; box-shadow: 0 20px 50px rgba(0,0,0,0.45); }}
  .top-row {{ display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap; }}
  .brand {{ color: #60a5fa; font-weight: 700; font-size: 0.85rem; letter-spacing: 0.04em; text-transform: uppercase; }}
  .refresh-btn {{ background: rgba(59,130,246,0.16); color: #93c5fd; border: 1px solid rgba(59,130,246,0.45); border-radius: 8px; padding: 6px 12px; font-size: 0.8rem; font-weight: 600; text-decoration: none; cursor: pointer; }}
  .refresh-btn:hover {{ background: rgba(59,130,246,0.28); color: #fff; }}
  .sync-badge {{ display: inline-block; margin-top: 8px; padding: 4px 10px; border-radius: 999px; font-size: 0.78rem; font-weight: 600; background: rgba(245,158,11,0.14); color: #fcd34d; border: 1px solid rgba(245,158,11,0.4); }}
  h1 {{ margin: 8px 0 4px; font-size: 1.45rem; }}
  .muted {{ color: #94a3b8; font-size: 0.88rem; }}
  .bar {{ height: 10px; background: #090e1a; border-radius: 999px; overflow: hidden; margin: 16px 0; border: 1px solid #243356; }}
  .fill {{ height: 100%; width: {pct}%; background: linear-gradient(90deg, #3b82f6, #10b981); }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 10px; margin-top: 16px; }}
  .step {{ padding: 10px 12px; border-radius: 10px; border: 1px solid #243356; background: #0b1120; display: flex; gap: 8px; align-items: center; color: #94a3b8; font-size: 0.85rem; }}
  .step.done {{ border-color: rgba(16,185,129,0.5); background: rgba(16,185,129,0.12); color: #6ee7b7; font-weight: 600; }}
  .summary {{ margin-top: 18px; padding: 14px; border-radius: 10px; background: #0b1120; border: 1px solid #243356; }}
</style></head><body>
<div class="wrap">
  <div class="top-row">
    <div class="brand">Al Sakr Virtual Office · Live Client Status Portal</div>
    <a class="refresh-btn" href="{html.escape(refresh_url)}">↻ Refresh Status</a>
  </div>
  {sync_badge}
  <h1>{html.escape(cs.get('clientName', 'Client Project'))}</h1>
  <div class="muted">Case ID: <strong>{html.escape(cid)}</strong> · Current Stage: <strong>{html.escape(cs.get('currentStage', ''))}</strong> ({pct}%)</div>
  <div class="bar"><div class="fill"></div></div>
  <div class="summary">
    <div><strong>Service Track:</strong> {html.escape(cs.get('serviceType') or 'Marketing + AI Automation')}</div>
    <div style="margin-top:4px;"><strong>Timeline:</strong> {html.escape(cs.get('timeline') or 'TBD')} · <strong>Status:</strong> {html.escape(cs.get('status') or 'Active')}</div>
  </div>
  <div class="grid">{steps_html}</div>
  <p class="muted" style="margin-top:18px; text-align:center;">Questions? Reply directly on WhatsApp and your account lead will assist.</p>
</div>
</body></html>"""


def handle_public_intake(payload, client_ip=""):
    if str(payload.get("_website") or "").strip():
        return 400, {"ok": False, "error": "Spam validation rejected."}
    if not _check_rate_limit(client_ip, "public-intake", max_hits=8, window_sec=3600):
        return 429, {"ok": False, "error": "Too many requests from this IP. Please try again shortly."}

    client_name = str(payload.get("clientName") or payload.get("name") or "").strip()
    company = str(payload.get("company") or "").strip()
    contact = str(payload.get("contact") or payload.get("whatsapp") or payload.get("email") or "").strip()
    scope = str(payload.get("scope") or "").strip()
    if not client_name or not contact or not scope:
        return 400, {"ok": False, "error": "clientName, contact, and project goals/scope are required."}

    display_name = f"{client_name} ({company})" if company and company.lower() not in client_name.lower() else client_name
    ts = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d")
    case_id = f"C-{ts}-{random.randint(100, 999)}"
    service_type = str(payload.get("serviceType") or "Marketing + AI Automation")
    budget = str(payload.get("budget") or "TBD")
    timeline = str(payload.get("timeline") or "2-4 weeks")
    tier = str(payload.get("tier") or "Custom")
    media_needed = bool(payload.get("mediaNeeded"))
    media_brief = str(payload.get("mediaBrief") or "")
    whatsapp_raw = str(payload.get("whatsapp") or contact)
    whatsapp_digits = re.sub(r"\D", "", whatsapp_raw)
    deliver_to_client = bool(payload.get("deliverToClient")) and len(whatsapp_digits) >= 10
    lang = str(payload.get("lang") or "en")

    crm_row = {
        "clientName": display_name,
        "contact": contact,
        "serviceType": service_type,
        "budget": budget,
        "timeline": timeline,
        "scope": scope,
        "tier": tier,
        "status": "New Lead",
        "notes": f"Lang: {lang} | Needs: {', '.join(payload.get('selectedNeeds') or [])}",
        "mediaNeeded": media_needed,
        "mediaBrief": media_brief,
    }
    try:
        db_upsert_client(crm_row)
        db_upsert_portal_case(
            case_id=case_id,
            client_name=display_name,
            contact=contact,
            service_type=service_type,
            budget=budget,
            timeline=timeline,
            scope=scope,
            status="Awaiting CEO Approval",
        )
    except Exception as e:
        return 500, {"ok": False, "error": f"Failed to save client: {e}"}

    intake_payload = {
        "caseId": case_id,
        "clientName": display_name,
        "contact": contact,
        "serviceType": service_type,
        "budget": budget,
        "timeline": timeline,
        "scope": scope,
        "mediaNeeded": media_needed,
        "mediaBrief": media_brief,
        "deliverToClient": deliver_to_client,
        "clientWhatsApp": whatsapp_digits,
        "source": "smart-landing-page",
    }
    pipeline_ok = False
    try:
        st, _ = http_json(f"{N8N_WEBHOOK_BASE}/client-intake", method="POST", body=intake_payload, timeout=15)
        pipeline_ok = 200 <= st < 300
    except Exception:
        pipeline_ok = False

    with _CACHE_LOCK:
        _GITHUB_CACHE["ts"] = 0.0

    tok = portal_token(case_id)
    portal_url = f"https://n8n.alsakronline.com/portal/{case_id}?t={tok}"
    wa_msg = quote(f"Hello Al Sakr Virtual Office, I just submitted Case {case_id} ({display_name}) for {service_type}.")
    return 200, {
        "ok": True,
        "caseId": case_id,
        "clientName": display_name,
        "serviceType": service_type,
        "budget": budget,
        "timeline": timeline,
        "portalUrl": portal_url,
        "whatsappUrl": f"https://wa.me/201023798567?text={wa_msg}",
        "savedToCrm": True,
        "pipelineTriggered": pipeline_ok,
    }


def handle_public_consult(payload, client_ip=""):
    if str(payload.get("_website") or "").strip():
        return 400, {"ok": False, "error": "Invalid request."}
    if not _check_rate_limit(client_ip, "public-consult", max_hits=18, window_sec=3600):
        return 429, {"ok": False, "error": "Rate limit reached. Please continue with the Smart Brief form or WhatsApp."}

    msg = str(payload.get("message") or "").strip()[:600]
    if not msg:
        return 400, {"ok": False, "error": "message is required"}

    lang = str(payload.get("lang") or "en").lower()
    has_arabic = bool(re.search(r"[\u0600-\u06FF]", msg))
    reply_lang = "Arabic" if (lang == "ar" or has_arabic) else "English"
    needs = payload.get("selectedNeeds") or []
    history = payload.get("history")
    if not isinstance(history, list):
        history = []

    system_prompt = (
        "You are the friendly, expert Solutions Consultant for Al Sakr Virtual Office, an AI-first agency "
        "offering Digital Marketing & Growth, Custom AI Agents & Chatbots, n8n/CRM/ERP Workflow Automation, and AI Visual/Video Media. "
        f"ALWAYS reply in {reply_lang} in under 110 words. Never invent prices if unsure; share realistic timelines (1-4 weeks) "
        "and invite the visitor to complete the 4-step Smart Brief Wizard on the page so the CEO reviews and approves scope within hours. "
        "Do NOT output ACTION_JSON tags and never mention internal server hosts, tokens, or other clients."
    )
    context_summary = (
        f"Visitor selected service interests: {', '.join(str(x) for x in needs) if needs else 'Exploring options'}. "
        "Available packages: Starter Sprint (1-2 weeks), Growth & Automation Engine (2-4 weeks), Full Managed Retainer."
    )

    try:
        st, resp = http_json(
            f"{N8N_WEBHOOK_BASE}/agent-chat",
            method="POST",
            body={
                "agentName": "marketing-manager",
                "agentRole": "Al Sakr Solutions Consultant",
                "systemPrompt": system_prompt,
                "message": msg,
                "contextSummary": context_summary,
                "history": history[-4:],
            },
            timeout=35,
        )
        return st, {
            "ok": bool(resp.get("ok", True)),
            "reply": resp.get("reply", ""),
            "aiStatus": resp.get("aiStatus", "ok"),
        }
    except Exception as e:
        return 502, {"ok": False, "error": f"Consultant unavailable: {e}"}


def build_overview(force_refresh=False):
    workflows, executions, execs_today = fetch_n8n_data()
    agents = enrich_agents_with_n8n(load_agents(AGENTS_DIR), workflows, executions)
    issues = get_cached_github_issues(force=force_refresh)
    parsed = parse_cases_from_issues(issues)
    waiting_live = fetch_live_waiting_approvals()
    live_by_issue = {}
    live_by_case = {}
    for w in waiting_live:
        if w.get("issueNumber"):
            live_by_issue.setdefault(w["issueNumber"], w)
        if w.get("caseId"):
            live_by_case.setdefault(w["caseId"], w)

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
    cases = parsed["cases"]
    for c in cases:
        tok = portal_token(c.get("caseId", ""))
        c["portalPath"] = f"/portal/{c.get('caseId', '')}?t={tok}"
        c["portalUrl"] = f"https://n8n.alsakronline.com/portal/{c.get('caseId', '')}?t={tok}"

    clients = merge_clients_and_cases(crm_clients, cases)
    free_tier = get_free_tier_status(n8n_execs_today=execs_today, force=force_refresh)
    oci = get_oci_metrics()
    reports = read_reports(REPORTS_DIR)
    backups = get_backup_status()

    active_wfs = sum(1 for w in workflows if w.get("active"))
    closed_cases = sum(1 for c in cases if c.get("status") == "Closed")
    active_cases = len(cases) - closed_cases

    return {
        "mode": "live",
        "generatedAt": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "repo": GITHUB_REPO,
        "n8nUrl": "https://n8n.alsakronline.com",
        "oci": oci,
        "freeTier": free_tier,
        "backups": backups,
        "kpis": {
            "activeWorkflows": active_wfs,
            "totalWorkflows": len(workflows),
            "totalClients": len(clients),
            "totalCases": len(cases),
            "activeCases": active_cases,
            "closedCases": closed_cases,
            "pendingApprovals": len(approvals),
            "openFlowJobs": sum(1 for j in parsed["flowJobs"] if j.get("state") == "open"),
            "monthlyCostUsd": 0.0,
        },
        "workflows": workflows,
        "agents": agents,
        "clients": clients,
        "cases": cases,
        "pendingApprovals": approvals,
        "flowJobs": parsed["flowJobs"],
        "recentExecutions": executions[:40],
        "reports": reports,
    }


def _find_case_with_fallback(case_id, force=False):
    ov = build_overview(force_refresh=force)
    cs = next((c for c in ov["cases"] if c.get("caseId") == case_id), None)
    if not cs and not force:
        ov = build_overview(force_refresh=True)
        cs = next((c for c in ov["cases"] if c.get("caseId") == case_id), None)
    if not cs:
        cs = db_get_portal_case(case_id)
    return cs


class DashboardHandler(BaseHTTPRequestHandler):
    server_version = "VirtualOfficeDashboard/1.0"

    def log_message(self, fmt, *args):
        sys.stderr.write(f"[{datetime.datetime.now().strftime('%H:%M:%S')}] {fmt % args}\n")

    def _send_html(self, code, html_str):
        body = html_str.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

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

    def _client_ip(self):
        fwd = self.headers.get("X-Forwarded-For", "").split(",")[0].strip()
        return fwd or self.client_address[0]

    def do_OPTIONS(self):
        self._send_json(204, {})

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)
        force = qs.get("refresh", ["0"])[0] == "1"

        if path == "/start":
            self.send_response(301)
            self.send_header("Location", "/start/")
            self.end_headers()
            return
        if path in ("/start/", "/start/index.html"):
            return self._serve_static("start.html")
        if path in ("/start/start.css", "/start/start.js"):
            return self._serve_static(path.split("/")[-1])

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
        if path.startswith("/api/cases/") and path.endswith("/report.html"):
            case_id = path[len("/api/cases/"):-len("/report.html")].strip("/")
            cs = _find_case_with_fallback(case_id, force=force)
            if not cs:
                return self._send_html(404, "<h1>Case not found</h1>")
            return self._send_html(200, render_case_report_html(cs))
        if path.startswith("/portal/"):
            case_id = path[len("/portal/"):].strip("/")
            tok = (qs.get("t", [""])[0] or "").strip()
            expected = portal_token(case_id)
            if not case_id or not tok or not hmac.compare_digest(tok, expected):
                return self._send_html(403, "<h2>Access Denied</h2><p>Valid client portal token required.</p>")
            cs = _find_case_with_fallback(case_id, force=force)
            if not cs:
                return self._send_html(404, "<h2>Project not found</h2>")
            return self._send_html(200, render_client_portal_html(cs))

        return self._serve_static(path)

    def do_POST(self):
        path = urlparse(self.path).path
        try:
            payload = self._read_json_body()
        except Exception as e:
            return self._send_json(400, {"error": f"Invalid JSON: {e}"})

        if path == "/start/api/intake":
            st, resp = handle_public_intake(payload, client_ip=self._client_ip())
            return self._send_json(st, resp)

        if path == "/start/api/consult":
            st, resp = handle_public_consult(payload, client_ip=self._client_ip())
            return self._send_json(st, resp)

        if path == "/api/clients":
            try:
                client = db_upsert_client(payload)
            except Exception as e:
                return self._send_json(400, {"error": str(e)})
            launched = None
            if payload.get("launchCase"):
                try:
                    cid_hint = str(payload.get("caseId") or "").strip()
                    if cid_hint:
                        db_upsert_portal_case(
                            case_id=cid_hint,
                            client_name=client["client_name"],
                            contact=client["contact"],
                            service_type=client["service_type"],
                            budget=client["budget"],
                            timeline=client["timeline"],
                            scope=client["scope"] or payload.get("scope") or "",
                        )
                    intake_payload = {
                        "caseId": cid_hint,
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
                if payload.get("caseId"):
                    db_upsert_portal_case(
                        case_id=payload.get("caseId"),
                        client_name=payload.get("clientName") or payload.get("client_name") or "Client",
                        contact=payload.get("contact") or "",
                        service_type=payload.get("serviceType") or "Marketing + AI Automation",
                        budget=payload.get("budget") or "TBD",
                        timeline=payload.get("timeline") or "TBD",
                        scope=payload.get("scope") or "",
                    )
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

        if path == "/api/research/inspect-site":
            resp = inspect_client_website(
                url=payload.get("url", ""),
                client_name=payload.get("clientName", ""),
                scope=payload.get("scope", ""),
            )
            return self._send_json(200, resp)

        if path == "/api/ops/weekly-review":
            try:
                st, resp = http_json(f"{N8N_WEBHOOK_BASE}/weekly-review", method="POST", body={}, timeout=15)
                return self._send_json(st, resp)
            except Exception as e:
                return self._send_json(502, {"error": str(e)})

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
