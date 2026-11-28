# Client Onboarding Procedure (Phase 5)

## Version: 1.0
## Owner: CEO Office / Client Services

## 1. Intake Channels (All Feed `/webhook/client-intake`)
Every new client case enters through one of three CEO-controlled entrypoints:
1. **Live OCI Dashboard CRM:** `https://n8n.alsakronline.com/office/` → **+ New Client / Launch Case** (saves client profile to SQLite CRM and optionally triggers the n8n pipeline immediately).
2. **Telegram CEO Command:** Message the Virtual Office bot from CEO chat (`1896671921`):
   `/newcase Client Name | Scope & Deliverables | Budget | Timeline | Contact`
3. **Web Intake Form:** [web/intake-form.html](../../web/intake-form.html) → submits JSON directly to `https://n8n.alsakronline.com/webhook/client-intake`.

## 2. Onboarding Checklist
- [ ] **Step 1 — CRM & Case Intake:** Record client name, contact, service track (`Marketing + AI Automation`, `Marketing Campaign`, `AI/ML Implementation`, or `Workflow Automation`), budget, timeline, and optional Google Flow media brief.
- [ ] **Step 2 — Gate 1 (Budget & Scope Approval):** `intake-workflow` checks the 450/500 daily n8n free-tier guardrail, creates the GitHub Case Issue (`client-intake`, `needs-ceo-approval`), and dispatches `approval-queue`. CEO taps **✅ Approve** or **❌ Reject** in Telegram (also alerted via WhatsApp).
- [ ] **Step 3 — Local Case Folder Scaffolding:** Initialize the structured local folder:
  ```bash
  python scripts/init_client_case.py --client "Client Name" --case C-YYYYMMDD-NNN --sync-from-live
  ```
- [ ] **Step 4 — AI Research & Strategy (Gate 2):** After Gate 1 approval, `research-workflow` and `strategy-workflow` run OpenRouter AI agents and pause at **Gate 2 (Strategy Approval)** for CEO review.
- [ ] **Step 5 — Execution, Media & QA:** After Gate 2 approval, `task-planning-workflow`, `draft-creation-workflow`, `qa-workflow`, `analytics-workflow`, and `reporting-workflow` execute automatically.
  - If Google Flow assets were requested (`[FLOW-JOB]` GitHub Issue), preview and generate locally using:
    ```bash
    python scripts/flow_mcp_bridge.py --dry-run
    python scripts/flow_mcp_bridge.py --images-only --project <CaseID>
    ```
- [ ] **Step 6 — Gate 3 (Final Delivery & Closure):** CEO reviews the QA score and final report, taps **✅ Approve** on Gate 3 in Telegram, and `master-orchestrator-workflow` (`/webhook/case-close`) closes the case.
- [ ] **Step 7 — Archive Deliverables:** Re-run `python scripts/init_client_case.py --client "Client Name" --case <CaseID> --sync-from-live` to sync all GitHub stage artifacts into `clients/<slug>/<caseId>/`.
