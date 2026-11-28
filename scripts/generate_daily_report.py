#!/usr/bin/env python3
"""
Virtual Office Daily Report & GitHub Pages Snapshot Generator.
Pulls REAL data from GitHub Issues, n8n Free-Tier Guardrail, and Live OCI Dashboard API.

Usage:
    python scripts/generate_daily_report.py
    python scripts/generate_daily_report.py --snapshot-only
"""
import argparse
import base64
import datetime
import json
import os
import sys

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
DASHBOARD_DIR = os.path.join(REPO_ROOT, "dashboard")
if DASHBOARD_DIR not in sys.path:
    sys.path.insert(0, DASHBOARD_DIR)

from vo_data import (  # noqa: E402
    VO_WORKFLOW_IDS,
    fetch_github_issues,
    http_json,
    load_agents,
    parse_cases_from_issues,
    read_reports,
)

GITHUB_REPO = os.environ.get("GITHUB_REPO", "alsakronline-cyber/virtual-office")
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
CEO_PHONE = os.environ.get("CEO_PHONE", "+201023798567")
OCI_OVERVIEW_URL = os.environ.get("OCI_OVERVIEW_URL", "https://n8n.alsakronline.com/office/api/overview")
OFFICE_AUTH_USER = os.environ.get("OFFICE_AUTH_USER", "").strip()
OFFICE_AUTH_PASS = os.environ.get("OFFICE_AUTH_PASS", "").strip()
GUARDRAIL_URL = os.environ.get("GUARDRAIL_URL", "https://n8n.alsakronline.com/webhook/free-tier-check")


def fetch_live_oci_snapshot():
    headers = {}
    if OFFICE_AUTH_USER and OFFICE_AUTH_PASS:
        token = base64.b64encode(f"{OFFICE_AUTH_USER}:{OFFICE_AUTH_PASS}".encode("utf-8")).decode("ascii")
        headers["Authorization"] = f"Basic {token}"
    try:
        status, data = http_json(OCI_OVERVIEW_URL, headers=headers, timeout=10)
        if 200 <= status < 300 and isinstance(data, dict) and "agents" in data:
            return data
    except Exception:
        pass
    return None


def fetch_guardrail_status():
    try:
        _, data = http_json(
            GUARDRAIL_URL,
            method="POST",
            body={"action": "status", "resource": "all", "caseId": "DAILY-REPORT"},
            timeout=10,
        )
        if isinstance(data, dict) and "n8nLimit" in data:
            return data
    except Exception:
        pass
    return {
        "allowed": True,
        "n8nExecutionsToday": 0,
        "n8nLimit": 500,
        "n8nThreshold": 450,
        "flowCreditsToday": 0,
        "flowLimit": 50,
        "flowThreshold": 45,
        "warning": "Live guardrail unreachable during snapshot",
    }


def build_snapshot_and_report(send_telegram=True):
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    today = now_utc.strftime("%Y-%m-%d")

    live = fetch_live_oci_snapshot()
    issues = fetch_github_issues(GITHUB_REPO, GITHUB_TOKEN, state="all", per_page=100)
    parsed = parse_cases_from_issues(issues)

    free_tier = (live or {}).get("freeTier") or fetch_guardrail_status()
    oci = (live or {}).get("oci") or {
        "cpuCores": 4,
        "load1": 0,
        "cpuPct": 0,
        "memTotalGb": 23.0,
        "memUsedGb": 0,
        "memPct": 0,
        "diskTotalGb": 97.0,
        "diskUsedGb": 0,
        "diskFreeGb": 0,
        "diskPct": 0,
        "uptimeDays": 0,
    }

    cases = parsed["cases"]
    active_cases = [c for c in cases if c.get("status") != "Closed"]
    closed_cases = [c for c in cases if c.get("status") == "Closed"]
    approvals = parsed["pendingApprovals"]
    flow_jobs = parsed["flowJobs"]
    errors = parsed["errors"]

    agents = (live or {}).get("agents") or load_agents(os.path.join(REPO_ROOT, "agents"))
    workflows = (live or {}).get("workflows") or [
        {"id": wid, "name": wid, "active": True} for wid in sorted(VO_WORKFLOW_IDS)
    ]

    reports_dir = os.path.join(REPO_ROOT, "docs", "reports")
    os.makedirs(reports_dir, exist_ok=True)
    report_path = os.path.join(reports_dir, f"daily-{today}.md")

    lines = [
        f"# Virtual Office Daily Report — {today}",
        "",
        f"Generated: `{now_utc.isoformat()}` | CEO: `{CEO_PHONE}` | Repo: `{GITHUB_REPO}`",
        "",
        "## Executive Summary",
        f"- **Total Cases Tracked:** {len(cases)} ({len(active_cases)} active, {len(closed_cases)} closed)",
        f"- **Pending CEO Approval Gates:** {len(approvals)}",
        f"- **Open Google Flow Media Jobs:** {sum(1 for j in flow_jobs if j.get('state') == 'open')}",
        f"- **Error Reports:** {len(errors)}",
        f"- **Monthly Infrastructure Cost:** $0.00 (Always Free tiers)",
        "",
        "## Active Cases",
    ]
    if active_cases:
        for c in active_cases[:15]:
            lines.append(f"- **{c['caseId']}** ({c['clientName']}) — {c['currentStage']} ({c['progressPct']}%) | Status: {c['status']}")
    else:
        lines.append("- No active cases open.")

    lines.extend(["", "## Pending CEO Approvals"])
    if approvals:
        for a in approvals[:15]:
            lines.append(f"- #{a['issueNumber']} **{a['caseId']}** ({a['gate']}): {a['clientName']} — {a['htmlUrl']}")
    else:
        lines.append("- 0 approvals pending.")

    lines.extend([
        "",
        "## Free-Tier & OCI Resource Usage",
        f"- **n8n Executions Today:** {free_tier.get('n8nExecutionsToday', 0)}/{free_tier.get('n8nLimit', 500)} (90% guardrail @ {free_tier.get('n8nThreshold', 450)})",
        f"- **Google Flow Credits Today:** {free_tier.get('flowCreditsToday', 0)}/{free_tier.get('flowLimit', 50)} (90% guardrail @ {free_tier.get('flowThreshold', 45)})",
        f"- **OCI VM CPU / RAM / Disk:** {oci.get('cpuPct', 0)}% CPU · {oci.get('memPct', 0)}% RAM · {oci.get('diskPct', 0)}% Disk ({oci.get('diskFreeGb', 0)} GB free)",
        f"- **Active Workflows:** {sum(1 for w in workflows if w.get('active'))}/{len(workflows)}",
        "",
    ])
    report_text = "\n".join(lines)

    if send_telegram:
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(report_text)

    # Refresh static GitHub Pages snapshot (docs/data/dashboard.json)
    reports = read_reports(reports_dir)
    clients = (live or {}).get("clients")
    if not clients:
        clients = [
            {
                "crmId": None,
                "clientName": c["clientName"],
                "contact": c["contact"],
                "serviceType": c["serviceType"],
                "budget": c["budget"],
                "timeline": c["timeline"],
                "scope": c["scope"],
                "tier": "GitHub Case",
                "status": c["status"],
                "mediaNeeded": c["mediaNeeded"],
                "mediaBrief": c["mediaBrief"],
                "createdAt": c["createdAt"],
                "updatedAt": c["updatedAt"],
                "source": "github",
                "cases": [c],
            }
            for c in cases
        ]

    snapshot = {
        "mode": "snapshot",
        "generatedAt": now_utc.isoformat(),
        "repo": GITHUB_REPO,
        "n8nUrl": "https://n8n.alsakronline.com",
        "oci": oci,
        "freeTier": free_tier,
        "kpis": {
            "activeWorkflows": sum(1 for w in workflows if w.get("active")),
            "totalWorkflows": len(workflows),
            "totalClients": len(clients),
            "totalCases": len(cases),
            "activeCases": len(active_cases),
            "closedCases": len(closed_cases),
            "pendingApprovals": len(approvals),
            "openFlowJobs": sum(1 for j in flow_jobs if j.get("state") == "open"),
            "monthlyCostUsd": 0.0,
        },
        "workflows": workflows,
        "agents": agents,
        "clients": clients,
        "cases": cases,
        "pendingApprovals": approvals,
        "flowJobs": flow_jobs,
        "recentExecutions": (live or {}).get("recentExecutions", [])[:25],
        "reports": reports,
    }

    data_dir = os.path.join(REPO_ROOT, "docs", "data")
    os.makedirs(data_dir, exist_ok=True)
    snapshot_path = os.path.join(data_dir, "dashboard.json")
    with open(snapshot_path, "w", encoding="utf-8") as f:
        json.dump(snapshot, f, indent=2, ensure_ascii=False)

    if send_telegram and TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID:
        tg_text = (
            f"VIRTUAL OFFICE DAILY REPORT - {today}\n\n"
            f"Cases: {len(cases)} total ({len(active_cases)} active, {len(closed_cases)} closed)\n"
            f"Pending CEO Approvals: {len(approvals)}\n"
            f"n8n Today: {free_tier.get('n8nExecutionsToday', 0)}/{free_tier.get('n8nLimit', 500)}\n"
            f"Flow Credits Today: {free_tier.get('flowCreditsToday', 0)}/{free_tier.get('flowLimit', 50)}\n"
            f"OCI Disk Used: {oci.get('diskPct', 0)}%\n"
            f"Live Dashboard: https://n8n.alsakronline.com/office/"
        )
        try:
            http_json(
                f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage",
                method="POST",
                body={"chat_id": TELEGRAM_CHAT_ID, "text": tg_text},
                timeout=15,
            )
            print("Report sent via Telegram successfully")
        except Exception as e:
            print(f"Telegram send failed: {e}", file=sys.stderr)

    return report_path, snapshot_path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--snapshot-only", action="store_true", help="Refresh docs/data/dashboard.json without writing daily report or sending Telegram")
    args = parser.parse_args()
    report_path, snapshot_path = build_snapshot_and_report(send_telegram=not args.snapshot_only)
    print(f"Snapshot written: {snapshot_path}")
    if not args.snapshot_only:
        print(f"Report written: {report_path}")


if __name__ == "__main__":
    main()
