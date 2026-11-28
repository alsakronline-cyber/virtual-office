#!/usr/bin/env python3
"""
Scaffold a standardized client case folder under clients/<client-slug>/<case-id>/
and optionally sync all stage deliverables directly from the Live OCI Dashboard API.
"""
import argparse
import datetime
import json
import os
import re
import sys
import urllib.request

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
CLIENTS_DIR = os.path.join(REPO_ROOT, "clients")
TEMPLATE_DIR = os.path.join(CLIENTS_DIR, "_template")
OVERVIEW_URL = os.environ.get("OCI_OVERVIEW_URL", "https://n8n.alsakronline.com/office/api/overview")

STAGE_FILE_MAP = {
    "intake": ("deliverables", "01-intake.md"),
    "gate1": ("reports", "gate1-approval.md"),
    "research": ("deliverables", "02-research.md"),
    "strategy": ("deliverables", "03-strategy.md"),
    "gate2": ("reports", "gate2-approval.md"),
    "task-plan": ("deliverables", "04-task-plan.md"),
    "draft": ("deliverables", "05-draft.md"),
    "flow-job": ("assets", "flow-job-spec.md"),
    "qa": ("reports", "06-qa-report.md"),
    "analytics": ("reports", "07-analytics.md"),
    "report": ("reports", "08-final-report.md"),
    "gate3": ("reports", "gate3-approval.md"),
    "closed": ("reports", "09-case-closure.md"),
}


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", (text or "client").lower()).strip("-") or "client"


def fetch_case_from_live(case_id):
    req = urllib.request.Request(OVERVIEW_URL, headers={"User-Agent": "VirtualOfficeCaseInit/1.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    for c in data.get("cases", []):
        if c.get("caseId") == case_id:
            return c
    return None


def render_template(src_path, dst_path, replacements):
    with open(src_path, "r", encoding="utf-8") as f:
        txt = f.read()
    for k, v in replacements.items():
        txt = txt.replace(f"{{{{{k}}}}}", str(v or "TBD"))
    with open(dst_path, "w", encoding="utf-8") as f:
        f.write(txt)


def main():
    parser = argparse.ArgumentParser(description="Initialize Virtual Office client case folder")
    parser.add_argument("--client", required=True, help="Client name")
    parser.add_argument("--case", required=True, help="Case ID (e.g., C-20261128-101)")
    parser.add_argument("--service-type", default="Marketing + AI Automation")
    parser.add_argument("--contact", default="Not provided")
    parser.add_argument("--budget", default="TBD")
    parser.add_argument("--timeline", default="TBD")
    parser.add_argument("--scope", default="Scope TBD")
    parser.add_argument("--media-brief", default="None")
    parser.add_argument("--sync-from-live", action="store_true", help="Pull stage artifacts from live OCI dashboard")
    args = parser.parse_args()

    live_case = None
    if args.sync_from_live:
        try:
            live_case = fetch_case_from_live(args.case)
        except Exception as e:
            print(f"Warning: could not fetch live overview: {e}", file=sys.stderr)

    client_name = (live_case or {}).get("clientName") or args.client
    slug = slugify(client_name)
    case_dir = os.path.join(CLIENTS_DIR, slug, args.case)
    for sub in ("deliverables", "assets", "reports"):
        os.makedirs(os.path.join(case_dir, sub), exist_ok=True)

    replacements = {
        "CASE_ID": args.case,
        "CLIENT_NAME": client_name,
        "SERVICE_TYPE": (live_case or {}).get("serviceType") or args.service_type,
        "CONTACT": (live_case or {}).get("contact") or args.contact,
        "BUDGET": (live_case or {}).get("budget") or args.budget,
        "TIMELINE": (live_case or {}).get("timeline") or args.timeline,
        "SCOPE": (live_case or {}).get("scope") or args.scope,
        "MEDIA_BRIEF": (live_case or {}).get("mediaBrief") or args.media_brief,
        "CREATED_AT": (live_case or {}).get("createdAt") or datetime.datetime.now(datetime.timezone.utc).isoformat(),
    }

    render_template(os.path.join(TEMPLATE_DIR, "case-brief.md"), os.path.join(case_dir, "case-brief.md"), replacements)
    render_template(os.path.join(TEMPLATE_DIR, "budget-agreement.md"), os.path.join(case_dir, "budget-agreement.md"), replacements)

    synced = 0
    if live_case:
        for st in live_case.get("stageList", []):
            key = st.get("stage", "")
            sub, fname = STAGE_FILE_MAP.get(key, ("deliverables", f"{key or 'stage'}-{st.get('issueNumber')}.md"))
            out_path = os.path.join(case_dir, sub, fname)
            content = (
                f"# {st.get('title', fname)}\n\n"
                f"- **GitHub Issue:** #{st.get('issueNumber')} ({st.get('htmlUrl')})\n"
                f"- **Stage:** {st.get('stageLabel')}\n"
                f"- **Created:** {st.get('createdAt')}\n\n"
                f"---\n\n{st.get('body', '')}\n"
            )
            with open(out_path, "w", encoding="utf-8") as f:
                f.write(content)
            synced += 1

    print(f"Case folder ready: {case_dir} (synced {synced} live stage artifact(s))")


if __name__ == "__main__":
    main()
