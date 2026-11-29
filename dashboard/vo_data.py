#!/usr/bin/env python3
"""
Shared data loader & GitHub Issue case parser for Virtual Office Dashboard
and Daily Report generator. Pure Python stdlib (no third-party deps).
"""
import datetime
import glob
import json
import os
import re
import urllib.error
import urllib.request

VO_WORKFLOW_IDS = {
    "intake-workflow",
    "research-workflow",
    "strategy-workflow",
    "task-planning-workflow",
    "draft-creation-workflow",
    "qa-workflow",
    "analytics-workflow",
    "reporting-workflow",
    "orchestrator-workflow",
    "approval-queue",
    "emergency-stop-workflow",
    "iQsv9f1VWtG4azYD",  # Master Orchestrator Workflow
    "gSbaZfzzzjoQGvlc",  # Telegram CEO Intake
    "xM0NGZV634M9H9AQ",  # Free Tier Guardrail
    "Mg05HCGSeLZUnyoJ",  # Weekly CEO Review Workflow
    "iEMo9RIl1TrsDpdw",  # Agent Live Chat
}

AGENT_META = {
    "marketing-manager": {
        "shortName": "Marketing Mgr",
        "room": "Marketing Wing",
        "dept": "Marketing",
        "color": "#ec4899",
        "linkedWorkflowIds": ["strategy-workflow"],
        "model": "nvidia/nemotron-3-ultra-550b-a55b:free",
        "gridPos": {"col": 0, "row": 0},
    },
    "ai-ml-manager": {
        "shortName": "AI/ML Mgr",
        "room": "AI/ML & QA Lab",
        "dept": "AI / ML",
        "color": "#8b5cf6",
        "linkedWorkflowIds": ["qa-workflow", "research-workflow"],
        "model": "nvidia/nemotron-3-ultra-550b-a55b:free",
        "gridPos": {"col": 1, "row": 0},
    },
    "automation-manager": {
        "shortName": "Automation Mgr",
        "room": "Automation Control",
        "dept": "Automation",
        "color": "#3b82f6",
        "linkedWorkflowIds": [
            "task-planning-workflow",
            "xM0NGZV634M9H9AQ",
            "orchestrator-workflow",
            "iQsv9f1VWtG4azYD",
        ],
        "model": "nvidia/nemotron-3-ultra-550b-a55b:free",
        "gridPos": {"col": 2, "row": 0},
    },
    "content-specialist": {
        "shortName": "Content Spec",
        "room": "Content & Flow Studio",
        "dept": "Marketing",
        "color": "#f59e0b",
        "linkedWorkflowIds": ["draft-creation-workflow"],
        "model": "nvidia/nemotron-3-ultra-550b-a55b:free",
        "gridPos": {"col": 0, "row": 1},
    },
    "research-analyst": {
        "shortName": "Research Analyst",
        "room": "Research Hub",
        "dept": "AI / ML",
        "color": "#10b981",
        "linkedWorkflowIds": ["research-workflow"],
        "model": "nvidia/nemotron-3-ultra-550b-a55b:free",
        "gridPos": {"col": 1, "row": 1},
    },
    "analytics-specialist": {
        "shortName": "Analytics Spec",
        "room": "Analytics & Reports",
        "dept": "Automation",
        "color": "#06b6d4",
        "linkedWorkflowIds": ["analytics-workflow", "reporting-workflow", "Mg05HCGSeLZUnyoJ"],
        "model": "nvidia/nemotron-3-ultra-550b-a55b:free",
        "gridPos": {"col": 2, "row": 1},
    },
}

STAGE_ORDER = [
    "intake",
    "gate1",
    "research",
    "strategy",
    "gate2",
    "task-plan",
    "draft",
    "qa",
    "analytics",
    "report",
    "gate3",
    "closed",
]

STAGE_LABELS = {
    "intake": "1. Intake",
    "gate1": "Gate 1 (Budget)",
    "research": "2. Research",
    "strategy": "3. Strategy",
    "gate2": "Gate 2 (Strategy)",
    "task-plan": "4. Task Plan",
    "draft": "5. Draft",
    "flow-job": "Flow Media",
    "qa": "6. QA",
    "analytics": "7. Analytics",
    "report": "8. Report",
    "gate3": "Gate 3 (Delivery)",
    "closed": "Closed",
    "emergency": "Emergency Stop",
}


def http_json(url, method="GET", body=None, headers=None, timeout=15):
    hdrs = {
        "User-Agent": "VirtualOfficeDashboard/1.0",
        "Accept": "application/json",
    }
    if headers:
        hdrs.update(headers)
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8")
        return resp.status, (json.loads(raw) if raw else {})


def load_agents(agents_dir):
    agents = []
    if not os.path.isdir(agents_dir):
        return agents
    for cfg_path in sorted(glob.glob(os.path.join(agents_dir, "*", "agent-config.json"))):
        try:
            with open(cfg_path, "r", encoding="utf-8") as f:
                cfg = json.load(f)
        except Exception:
            continue
        name = cfg.get("name") or os.path.basename(os.path.dirname(cfg_path))
        meta = AGENT_META.get(name, {})
        agents.append({
            "name": name,
            "shortName": meta.get("shortName", name),
            "role": cfg.get("role", name),
            "description": cfg.get("description", ""),
            "reportsTo": cfg.get("reportsTo", "ceo"),
            "directs": cfg.get("directs", []),
            "authority": cfg.get("authority", {}),
            "tools": cfg.get("tools", []),
            "dailyLimits": cfg.get("dailyLimits", {}),
            "approvalRequired": cfg.get("approvalRequired", []),
            "prompt": cfg.get("prompt", ""),
            "notificationChannels": cfg.get("notificationChannels", []),
            "room": meta.get("room", "Operations"),
            "dept": meta.get("dept", "General"),
            "color": meta.get("color", "#60a5fa"),
            "model": meta.get("model", "nvidia/nemotron-3-ultra-550b-a55b:free"),
            "linkedWorkflowIds": meta.get("linkedWorkflowIds", []),
            "gridPos": meta.get("gridPos", {"col": 0, "row": 0}),
        })
    order = list(AGENT_META.keys())
    agents.sort(key=lambda a: order.index(a["name"]) if a["name"] in order else 99)
    return agents


def enrich_agents_with_n8n(agents, workflows, executions):
    wf_by_id = {w.get("id"): w for w in workflows}
    today = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    enriched = []
    for ag in agents:
        linked_ids = ag.get("linkedWorkflowIds", [])
        linked_wfs = [
            {
                "id": wid,
                "name": wf_by_id[wid]["name"],
                "active": bool(wf_by_id[wid].get("active")),
            }
            for wid in linked_ids
            if wid in wf_by_id
        ]
        ag_execs = [e for e in executions if e.get("workflowId") in linked_ids]
        runs_today = sum(1 for e in ag_execs if str(e.get("startedAt", "")).startswith(today))
        total_runs = len(ag_execs)
        ok_runs = sum(1 for e in ag_execs if e.get("status") == "success")
        success_rate = round((ok_runs / total_runs) * 100) if total_runs else 100

        latest = ag_execs[0] if ag_execs else None
        live_state = "ACTIVE_IDLE"
        if linked_wfs and not any(w["active"] for w in linked_wfs):
            live_state = "PAUSED"
        elif latest:
            st = latest.get("status", "")
            started = str(latest.get("startedAt", ""))
            if st == "running":
                live_state = "WORKING"
            elif st == "waiting":
                live_state = "WAITING_APPROVAL"
            elif st == "error":
                live_state = "ERROR"
            elif st == "success" and started.startswith(today):
                # Recent activity today stays ACTIVE_IDLE with last task info
                live_state = "ACTIVE_IDLE"

        item = dict(ag)
        item.update({
            "liveState": live_state,
            "runsToday": runs_today,
            "totalRuns": total_runs,
            "successRate": success_rate,
            "lastRunAt": latest.get("startedAt") if latest else None,
            "lastStatus": latest.get("status") if latest else "none",
            "linkedWorkflows": linked_wfs,
        })
        enriched.append(item)
    return enriched


def fetch_github_issues(repo, token="", state="all", per_page=100):
    url = f"https://api.github.com/repos/{repo}/issues?state={state}&per_page={per_page}&sort=created&direction=desc"
    headers = {"Accept": "application/vnd.github.v3+json"}
    if token:
        headers["Authorization"] = f"token {token}"
    _, issues = http_json(url, headers=headers, timeout=15)
    if not isinstance(issues, list):
        return []
    return [i for i in issues if "pull_request" not in i]


def fetch_github_issues_cached(repo, token="", state="all", per_page=100, etag=""):
    """Fetch GitHub issues with optional ETag conditional check (304 costs 0 rate-limit quota)."""
    url = f"https://api.github.com/repos/{repo}/issues?state={state}&per_page={per_page}&sort=created&direction=desc"
    headers = {
        "User-Agent": "VirtualOfficeDashboard/1.0",
        "Accept": "application/vnd.github.v3+json",
    }
    if token:
        headers["Authorization"] = f"token {token}"
    if etag:
        headers["If-None-Match"] = etag
    req = urllib.request.Request(url, headers=headers, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read().decode("utf-8")
            issues = json.loads(raw) if raw else []
            new_etag = resp.headers.get("ETag", "")
            filtered = [i for i in issues if "pull_request" not in i] if isinstance(issues, list) else []
            return filtered, new_etag, False
    except urllib.error.HTTPError as e:
        if e.code == 304:
            return None, etag, True
        raise


def _extract_field(body, label):
    m = re.search(rf"^{re.escape(label)}:\s*(.+)$", body or "", re.MULTILINE | re.IGNORECASE)
    return m.group(1).strip() if m else ""


def _classify_issue_stage(issue):
    title = issue.get("title") or ""
    labels = {l.get("name", "").lower() for l in issue.get("labels", [])}
    tl = title.lower()
    if "emergency" in labels or "[emergency stop]" in tl:
        return "emergency"
    if "google-flow-job" in labels or "[flow-job]" in tl:
        return "flow-job"
    if "closed" in labels or tl.startswith("[closed]"):
        return "closed"
    if "approval" in labels or tl.startswith("[approval]"):
        if "gate 1" in tl:
            return "gate1"
        if "gate 2" in tl:
            return "gate2"
        if "gate 3" in tl:
            return "gate3"
        return "gate1"
    if "client-intake" in labels or tl.startswith("new client case:"):
        return "intake"
    if "research" in labels or tl.startswith("research:"):
        return "research"
    if "strategy" in labels or tl.startswith("strategy:"):
        return "strategy"
    if "task-plan" in labels or tl.startswith("task plan:"):
        return "task-plan"
    if "draft" in labels or tl.startswith("draft:"):
        return "draft"
    if "qa" in labels or tl.startswith("qa report:"):
        return "qa"
    if "analytics" in labels or tl.startswith("analytics report:"):
        return "analytics"
    if "report" in labels or tl.startswith("final report:"):
        return "report"
    if "free-tier-limit" in labels:
        return "guardrail"
    return "other"


def _extract_case_id_and_client(issue):
    title = issue.get("title") or ""
    body = issue.get("body") or ""
    case_id = _extract_field(body, "Case ID")
    if not case_id:
        m = re.search(r"\b(TEST-[A-Z0-9-]+|C-\d{8}-\d{3,4}|C\d{3,})\b", title)
        if m:
            case_id = m.group(1)
        else:
            m2 = re.search(r"(?:Case|R|S|TP|D|QA|A|REP)-(TEST-[A-Z0-9-]+|C-\d{8}-\d{3,4})", title)
            if m2:
                case_id = m2.group(1)
    # Strip trailing " | ..." on Research/TaskPlan/etc lines
    if "|" in case_id:
        case_id = case_id.split("|", 1)[0].strip()

    client_name = _extract_field(body, "Client")
    if "|" in client_name:
        client_name = client_name.split("|", 1)[0].strip()
    if not client_name:
        m = re.search(r"\(([^)]+)\)", title)
        if m and m.group(1) not in ("AI Status: OK",):
            client_name = m.group(1).strip()
    if not client_name and " - " in title:
        client_name = title.split(" - ")[-1].replace("Pending CEO Approval", "").replace("Needs QA Review", "").replace("Awaiting CEO Approval", "").strip(" -")

    return case_id, client_name


def _is_test_case(case_id, client_name):
    cid = str(case_id or "").strip().upper()
    cn = str(client_name or "").strip().lower()
    if cid.startswith("TEST-") or cid in ("", "C-UNKNOWN"):
        if cid.startswith("TEST-"):
            return True
    if cn in {"smoke test", "e2e smoke test", "virtual office 2.0", "al sakr packaging"}:
        return True
    return False


def parse_cases_from_issues(issues, include_tests=False):
    cases = {}
    flow_jobs = []
    pending_approvals = []
    errors = []

    for iss in issues:
        stage = _classify_issue_stage(iss)
        body = iss.get("body") or ""
        title = iss.get("title") or ""
        labels = [l.get("name", "") for l in iss.get("labels", [])]
        label_set = {l.lower() for l in labels}
        if "superseded" in label_set:
            continue
        case_id, client_name = _extract_case_id_and_client(iss)
        if not include_tests and _is_test_case(case_id, client_name):
            continue

        if "error-report" in labels or "error" in labels:
            errors.append({
                "issueNumber": iss["number"],
                "title": title,
                "htmlUrl": iss["html_url"],
                "createdAt": iss["created_at"],
            })

        if stage == "flow-job":
            m = re.search(r"```json\s*([\s\S]*?)\s*```", body)
            spec = {}
            if m:
                try:
                    spec = json.loads(m.group(1))
                except Exception:
                    spec = {}
            flow_jobs.append({
                "issueNumber": iss["number"],
                "caseId": case_id or spec.get("caseId", ""),
                "clientName": client_name or spec.get("clientName", ""),
                "title": title,
                "state": iss.get("state", "open"),
                "estimatedCredits": spec.get("estimatedCredits", 0),
                "sceneCount": len(spec.get("scenes", [])),
                "scenes": spec.get("scenes", []),
                "htmlUrl": iss["html_url"],
                "createdAt": iss["created_at"],
            })

        if stage in ("gate1", "gate2", "gate3") and iss.get("state") == "open" and iss.get("comments", 0) == 0:
            pending_approvals.append({
                "issueNumber": iss["number"],
                "caseId": case_id,
                "clientName": client_name,
                "gate": STAGE_LABELS.get(stage, stage),
                "title": title,
                "comments": iss.get("comments", 0),
                "htmlUrl": iss["html_url"],
                "createdAt": iss["created_at"],
            })

        if not case_id or stage in ("emergency", "guardrail", "other"):
            continue

        if case_id not in cases:
            cases[case_id] = {
                "caseId": case_id,
                "clientName": client_name or "Unnamed Client",
                "serviceType": "",
                "budget": "",
                "timeline": "",
                "contact": "",
                "scope": "",
                "mediaNeeded": False,
                "mediaBrief": "",
                "mediaStatus": "",
                "qaScore": None,
                "aiStatus": "",
                "createdAt": iss.get("created_at"),
                "updatedAt": iss.get("updated_at"),
                "stages": {},
                "stageList": [],
            }

        c = cases[case_id]
        if client_name and (c["clientName"] == "Unnamed Client" or not c["clientName"]):
            c["clientName"] = client_name
        if iss.get("created_at") and (not c["createdAt"] or iss["created_at"] < c["createdAt"]):
            c["createdAt"] = iss["created_at"]
        if iss.get("updated_at") and (not c["updatedAt"] or iss["updated_at"] > c["updatedAt"]):
            c["updatedAt"] = iss["updated_at"]

        existing_stage = c["stages"].get(stage)
        if existing_stage and iss["number"] <= existing_stage["issueNumber"]:
            continue

        if stage == "intake":
            c["serviceType"] = _extract_field(body, "Service Track") or c["serviceType"]
            c["budget"] = _extract_field(body, "Budget") or c["budget"]
            c["timeline"] = _extract_field(body, "Timeline") or c["timeline"]
            c["contact"] = _extract_field(body, "Contact") or c["contact"]
            c["scope"] = _extract_field(body, "Scope") or c["scope"]
            media_line = _extract_field(body, "Media Needed (Google Flow)")
            if media_line.lower().startswith("yes"):
                c["mediaNeeded"] = True
                if "—" in media_line:
                    c["mediaBrief"] = media_line.split("—", 1)[1].strip()
        if stage == "draft":
            ms = re.search(r"Media Status:\s*\*\*([A-Z0-9_]+)\*\*", body)
            if ms:
                c["mediaStatus"] = ms.group(1)
        if stage == "qa":
            qs = re.search(r"Quality Score:\*\*\s*(\d+)/100", body) or re.search(r"(\d+)/100", title)
            if qs:
                c["qaScore"] = int(qs.group(1))
        ai_m = re.search(r"AI Status:\s*(OK|FALLBACK)", body, re.IGNORECASE)
        if ai_m:
            c["aiStatus"] = ai_m.group(1).upper()

        stage_entry = {
            "stage": stage,
            "stageLabel": STAGE_LABELS.get(stage, stage),
            "issueNumber": iss["number"],
            "title": title,
            "state": iss.get("state", "open"),
            "labels": labels,
            "comments": iss.get("comments", 0),
            "htmlUrl": iss["html_url"],
            "createdAt": iss.get("created_at"),
            "body": body,
        }
        c["stages"][stage] = stage_entry

    # Compute progress, currentStage, and status for every case
    result_cases = []
    for c in cases.values():
        c["stageList"] = sorted(c["stages"].values(), key=lambda x: x["issueNumber"])
        completed_stages = [s for s in STAGE_ORDER if s in c["stages"]]
        highest_idx = max((STAGE_ORDER.index(s) for s in completed_stages), default=0)
        if "closed" in c["stages"]:
            status = "Closed"
            progress = 100
            current_stage = "Closed"
        else:
            progress = round(((highest_idx + 1) / len(STAGE_ORDER)) * 100)
            latest_key = STAGE_ORDER[highest_idx]
            current_stage = STAGE_LABELS.get(latest_key, latest_key)
            if latest_key in ("gate1", "gate2", "gate3") and c["stages"][latest_key].get("comments", 0) == 0:
                status = "Awaiting CEO Approval"
            else:
                status = "In Progress"

        c["completedStages"] = completed_stages
        c["progressPct"] = progress
        c["currentStage"] = current_stage
        c["status"] = status
        result_cases.append(c)

    result_cases.sort(key=lambda x: x.get("updatedAt") or "", reverse=True)
    return {
        "cases": result_cases,
        "flowJobs": flow_jobs,
        "pendingApprovals": pending_approvals,
        "errors": errors,
    }


def read_reports(reports_dir):
    reports = []
    if not os.path.isdir(reports_dir):
        return reports
    for fpath in sorted(glob.glob(os.path.join(reports_dir, "daily-*.md")), reverse=True):
        try:
            with open(fpath, "r", encoding="utf-8") as f:
                content = f.read()
            fname = os.path.basename(fpath)
            reports.append({
                "filename": fname,
                "date": fname.replace("daily-", "").replace(".md", ""),
                "content": content,
            })
        except Exception:
            continue
    return reports
