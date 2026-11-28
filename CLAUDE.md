# Virtual Office — Project Context & Master Plan (`CLAUDE.md`)

## 1. Purpose & Architecture
Virtual Office is an automated, human-gated multi-agent operations system providing **Marketing, AI/ML, and Automation** services on a **\$0/month free-tier infrastructure**.

- **Orchestrator:** Self-hosted **n8n (v2.26.9)** on OCI ARM64 VM (`wordpress-vcn`, `ubuntu@80.225.65.148:2222`), exposed via Nginx + Cloudflare HTTPS at **`https://n8n.alsakronline.com`**.
- **Case Ledger & Audit Trail:** **GitHub Issues** in `alsakronline-cyber/virtual-office` (`docs/procedures/case-management.md`).
- **CEO Interface (Human-in-the-Loop):**
  - **Telegram** (`chatId: 1896671921`, bot via `Telegram Account` credential) — notifications + **inline Approve/Reject buttons** + `/newcase` & `/stop` CEO commands.
  - **WhatsApp** (`+201023798567` / `201023798567`) — notifications via **Evolution API** at `https://api.alsakronline.com` (instance: `alsakr`, credential: `Evolution API`).
- **Media Generation (Stage 3):** Google Flow free tier (50 credits/day, tracked in Draft Creation).

---

## 2. Live OCI Infrastructure Notes (CRITICAL)
- **Actual live n8n Docker Compose location:** `/home/ubuntu/walaa3d-autopost/repo/automation/n8n/docker-compose.yml` (NOT `/home/ubuntu/n8n-deployment/`, which is stale).
- **Shared server & shared n8n instance:** This OCI VM hosts WordPress (`alsakronline.com`), Qualifay, Postiz, Temporal, Evolution API, Qdrant, Receipt Breakdown (`rb-renderer`), `alsakr-seo`, and `walaa3d-autopost`.
  - **NEVER** modify or deactivate non-Virtual-Office workflows in n8n:
    - `TopgroupBlogDraft1` (`topgroupco.com - weekly blog draft (review before publishing)`)
    - `rbMediaServer001` (`Receipt Breakdown - media server`)
    - `rbAutoPublish001` (`Receipt Breakdown - daily drafts`)
  - **Emergency Stop** must ONLY deactivate an explicit allowlist of Virtual Office workflow IDs (excluding itself and all unrelated workflows).

---

## 3. Canonical n8n Credentials
All Virtual Office workflows must reference these exact credential names/IDs in n8n:
- **GitHub:** `GitHub Account` (`id: HPYMZ6KD6CjTlrs9`, type `githubApi`)
- **Telegram:** `Telegram Account` (`id: a21vnWLYtxzhrvzW`, type `telegramApi`)
- **OpenRouter (Stage 3 AI Agents):** `OpenRouter account` (`id: nP6xMOBjUa0Ijbzn`, type `openRouterApi`)
- **Evolution API (WhatsApp):** `Evolution API` (`id: lcwcNIUzl6Bw1cwY`, type `httpHeaderAuth`, header `apikey`)
- **n8n Local REST API (Emergency Stop):** `n8n Local API` (`id: 93WQxDJB8IKZx4UX`, type `httpHeaderAuth`, header `X-N8N-API-KEY`)

---

## 4. 8-Stage Pipeline & 3 Hard CEO Approval Gates
1. **Intake** (`intake-workflow`, `POST /webhook/client-intake`) → Creates GitHub Case Issue
   - **⛔ GATE 1 — CEO Budget & Scope Approval** (`approval-queue`) → pauses up to 48h for Telegram Approve/Reject button
2. **Research** (`research-workflow`, `POST /webhook/research-request`) → GitHub Issue + CEO Telegram & WhatsApp
3. **Strategy** (`strategy-workflow`, `POST /webhook/strategy-request`) → GitHub Strategy Issue
   - **⛔ GATE 2 — CEO Strategy Approval** (`approval-queue`) → pauses up to 48h for Telegram Approve/Reject button
4. **Task Planning** (`task-planning-workflow`, `POST /webhook/task-planning-request`) → GitHub Task Plan Issue + CEO Telegram & WhatsApp
5. **Draft Creation** (`draft-creation-workflow`, `POST /webhook/draft-request`) → GitHub Draft Issue (includes optional Google Flow media brief/handoff)
6. **Quality Assurance** (`qa-workflow`, `POST /webhook/qa-request`) → GitHub QA Report (`approved` continues to Analytics; `needs-revision` halts & alerts CEO)
7. **Analytics** (`analytics-workflow`, `POST /webhook/analytics-request`) → GitHub Analytics Issue + CEO Telegram & WhatsApp
8. **Reporting** (`reporting-workflow`, `POST /webhook/report-request`) → GitHub Final Report Issue
   - **⛔ GATE 3 — CEO Final Delivery & Publishing Approval** (`approval-queue`) → pauses up to 48h for Telegram Approve/Reject button
9. **Case Closure** (`master-orchestrator-workflow`, `POST /webhook/case-close`) → GitHub Closure Summary (`closed` label) + CEO Telegram & WhatsApp confirmation.

### Entrypoints & Safety Controls
- **Telegram CEO Bot** (`telegram-ceo-intake`): `/newcase Client | Scope | Budget | Timeline`, `/stop [reason]`, `/help`
- **Web Intake Form:** `web/intake-form.html` → posts to `https://n8n.alsakronline.com/webhook/client-intake`
- **Orchestrator Entrypoints:** `/webhook/case-start` (`orchestrator-workflow`) and `/webhook/master-start` (`master-orchestrator-workflow`)
- **Emergency Stop:** `POST /webhook/emergency-stop` (`emergency-stop-workflow`)

---

## 5. Agent Roster (`agents/*/agent-config.json`)
- **Managers (report to CEO):** `marketing-manager`, `ai-ml-manager`, `automation-manager`
- **Specialists:** `content-specialist` (→ Marketing), `research-analyst` (→ AI/ML), `analytics-specialist` (→ Automation)

---

## 6. Master Roadmap
- **Stage 1 & 2 (Current):** Repo sync + `CLAUDE.md`, fix `WEBHOOK_URL=https://n8n.alsakronline.com/`, wire Evolution API + n8n Local API credentials, repair/upgrade all deterministic workflows with dual Telegram+WhatsApp notifications and 3 Telegram-button approval gates, deploy & verify end-to-end.
- **Stage 3 (Next):** Wire AI Agent/LLM nodes (`OpenRouter account`) using `agents/*/agent-config.json` prompts, integrate Google Flow media generation + 50/day credit cap, add daily execution limit guardrails.
- **Stage 4 (Dashboards & Reports):** Fix `scripts/generate_daily_report.py` real metrics; build (4A) GitHub Pages ops dashboard, (4B) Live OCI status dashboard behind Nginx, (4C) 2D/isometric visual Virtual Office UI.
- **Stage 5 (Pilot & Optimization):** Run real client pilot end-to-end and populate `docs/phase6-optimization.md`.

---

## 7. Deferred Security Checklist (To Execute When Requested)
- [ ] Revoke & rotate the exposed n8n `agency` API key (`SXnJ5g5mSZivW5Il`) and remove hardcoded JWTs from `import_all.py` / `import-workflows.py`.
- [ ] Make `alsakronline-cyber/virtual-office` private on GitHub (or scrub secrets from git history).
- [ ] Delete untracked `cookies.txt` files locally (already added to `.gitignore`).
- [ ] Bind n8n to `127.0.0.1:5678` in compose, remove raw `iptables` ACCEPT rules on `5678`/`8088`, remove stopped `n8n-caddy`, and review/archive ~2.1 GB old `n8n-db-backup-*.sqlite` files (disk at 85%).
