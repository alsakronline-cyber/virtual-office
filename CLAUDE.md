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
  - **Emergency Stop** must ONLY deactivate an explicit allowlist of Virtual Office workflow IDs (excluding itself and all unrelated workflows). **16/16** Virtual Office workflows active (including `Agent Live Chat` `iEMo9RIl1TrsDpdw`).

---

## 3. Canonical n8n Credentials
All Virtual Office workflows must reference these exact credential names/IDs in n8n:
- **GitHub:** `GitHub Account` (`id: HPYMZ6KD6CjTlrs9`, type `githubApi`)
- **Telegram:** `Telegram Account` (`id: a21vnWLYtxzhrvzW`, type `telegramApi`)
- **OpenRouter (Stage 3 AI Agents):** `OpenRouter account` (`id: nP6xMOBjUa0Ijbzn`, type `openRouterApi`)
- **Evolution API (WhatsApp):** `Evolution API` (`id: lcwcNIUzl6Bw1cwY`, type `httpHeaderAuth`, header `apikey`)
- **n8n Local REST API (Emergency Stop):** `n8n Local API` (`id: 93WQxDJB8IKZx4UX`, type `httpHeaderAuth`, header `X-N8N-API-KEY`)
- **Live Dashboard Basic Auth:** `Virtual Office Dashboard` (`id: tOnXvzzerkAyxFVB`, type `httpBasicAuth`, user `ceo`)

---

## 4. 8-Stage Pipeline & 3 Hard CEO Approval Gates
1. **Intake** (`intake-workflow`, `POST /webhook/client-intake`) → Creates GitHub Case Issue
   - **⛔ GATE 1 — CEO Budget & Scope Approval** (`approval-queue`) → pauses up to 48h for Telegram Approve/Reject button
2. **Research** (`research-workflow`, `POST /webhook/research-request`) → GitHub Issue + CEO Telegram & WhatsApp
3. **Strategy** (`strategy-workflow`, `POST /webhook/strategy-request`) → GitHub Strategy Issue
   - **⛔ GATE 2 — CEO Strategy Approval** (`approval-queue`) → pauses up to 48h for Telegram Approve/Reject button
4. **Task Planning** (`task-planning-workflow`, `POST /webhook/task-planning-request`) → GitHub Task Plan Issue + CEO Telegram & WhatsApp
5. **Draft Creation** (`draft-creation-workflow`, `POST /webhook/draft-request`) → GitHub Draft Issue (includes optional Google Flow media brief/handoff)
6. **Quality Assurance** (`qa-workflow`, `POST /webhook/qa-request`) → GitHub QA Report (`approved` continues to Analytics; `needs-revision` auto-revises via Draft Creation up to 2x before halting & escalating to CEO)
7. **Analytics** (`analytics-workflow`, `POST /webhook/analytics-request`) → GitHub Analytics Issue + CEO Telegram & WhatsApp
8. **Reporting** (`reporting-workflow`, `POST /webhook/report-request`) → GitHub Final Report Issue
   - **⛔ GATE 3 — CEO Final Delivery & Publishing Approval** (`approval-queue`) → pauses up to 48h for Telegram Approve/Reject button (all `[APPROVAL]` issues auto-close on decision)
9. **Case Closure** (`master-orchestrator-workflow`, `POST /webhook/case-close`) → GitHub Closure Summary (`closed` label) + CEO Telegram & WhatsApp confirmation (+ optional client WhatsApp summary when `deliverToClient: true`).

### Entrypoints & Safety Controls
- **Telegram CEO Bot** (`telegram-ceo-intake`): `/newcase Client | Scope | Budget | Timeline`, `/stop [reason]`, `/help`
- **Web Intake Form & Smart Client Landing Page:** `https://n8n.alsakronline.com/start/` (and `https://alsakronline-cyber.github.io/virtual-office/start.html`) — bilingual EN/AR, Light/Dark adaptive 4-step brief wizard + live AI Solutions Consultant (`/start/api/intake`, `/start/api/consult`), plus legacy `web/intake-form.html`.
- **Orchestrator Entrypoints:** `/webhook/case-start` (`orchestrator-workflow`) and `/webhook/master-start` (`master-orchestrator-workflow`)
- **Emergency Stop:** `POST /webhook/emergency-stop` (`emergency-stop-workflow`)

---

## 5. Agent Roster (`agents/*/agent-config.json`)
- **Managers (report to CEO):** `marketing-manager`, `ai-ml-manager`, `automation-manager`
- **Specialists:** `content-specialist` (→ Marketing), `research-analyst` (→ AI/ML), `analytics-specialist` (→ Automation)

---

## 6. Master Roadmap
- **Stage 1 & 2 (Completed):** Repo sync + `CLAUDE.md`, `WEBHOOK_URL=https://n8n.alsakronline.com/`, Evolution API + n8n Local API credentials, all 13 deterministic workflows repaired with dual Telegram+WhatsApp notifications and 3 Telegram-button approval gates, verified end-to-end (`TEST-E2E-002` + Emergency Stop).
- **Stage 3 (Completed):** Wired OpenRouter AI Agents (`nvidia/nemotron-3-ultra-550b-a55b:free` via `OpenRouter account`) into Research, Strategy, Task Planning, Draft Creation, QA, Analytics, and Reporting; added `free-tier-guardrail` (`POST /webhook/free-tier-check` enforcing 90% caps: 450/500 n8n execs/day & 45/50 Google Flow credits/day); added `scripts/build_workflows.py` and `scripts/flow_mcp_bridge.py` for local `flow-mcp` (`http://127.0.0.1:8787`) `[FLOW-JOB]` execution.
- **Stage 4 (Completed & Upgraded to Virtual Office 2.0):**
  - Full-screen Dual-Mode Interactive 2D Virtual Office (**Isometric 2.5D Illustrated Studio** + **Top-Down 16-Bit Pixel Art**) running at **`https://n8n.alsakronline.com/office/`** (`virtual-office-dashboard.service` on `127.0.0.1:8095` behind Nginx Basic Auth) and mirrored at **`https://alsakronline-cyber.github.io/virtual-office/`**.
  - Features walkable CEO avatar (WASD + Touch D-Pad + A* click-to-walk), autonomous AI agents with typing/monitor animations, reception client visitor avatars, live wall clocks/bookshelves/pets, Day/Night lighting, procedural Web Audio soundscape, SQLite-persisted Furniture/Layout Editor (`/api/office/layout`), direct in-office Gate 1/2/3 approvals (`/api/approvals/decide`), Action-capable OpenRouter Agent Chat (`/api/agents/chat` -> `Agent Live Chat` `iEMo9RIl1TrsDpdw`), printable Case Reports (`/api/cases/<caseId>/report.html`), HMAC-gated Client Status Portal (`/portal/<caseId>?t=<token>`), and nightly OCI SQLite backups (`scripts/oci_backup.sh`).
  - Real daily reports & GitHub Pages snapshot generated by `scripts/generate_daily_report.py` (`docs/reports/daily-*.md`, `docs/data/dashboard.json`, `docs/*`, `.github/workflows/deploy-pages.yml`).
- **Stage 5 (Completed — Client Onboarding & Optimization):**
  - Client onboarding SOP (`docs/procedures/client-onboarding.md`), budget negotiation SOP (`docs/procedures/budget-negotiation.md`), and lessons learned (`docs/procedures/lessons-learned.md`).
  - Client case folder template & sync CLI (`clients/_template/`, `scripts/init_client_case.py`), populated for reference case `TEST-AI-002`.
  - Automated `Weekly CEO Review Workflow` (runs Monday 09:00 UTC + `POST /webhook/weekly-review`) and measured telemetry report (`docs/phase6-optimization.md`). **15/15** Virtual Office workflows active.

---

## 7. Security & Hardening Checklist
- [x] Remove hardcoded JWT API keys from `n8n-workflows/import_all.py` (reads `N8N_API_KEY` from env).
- [x] Delete untracked `cookies.txt` files locally (`.gitignore` already excludes `cookies.txt` and `.env`).
- [x] Protect live OCI dashboard (`https://n8n.alsakronline.com/office/`) behind Nginx HTTP Basic Auth (`/etc/nginx/.htpasswd_office`) and wire `Virtual Office Dashboard` (`httpBasicAuth`) into `Weekly CEO Review Workflow`.
- [x] Bind n8n to `127.0.0.1:5678` in compose, remove raw `iptables` ACCEPT rules on `5678`/`8088`, remove stopped `n8n-caddy`, and remove ~2.0 GB legacy `n8n-db-backup-*.sqlite` files (disk reduced 85% → 83%).
- [ ] **Manual CEO Action:** Rotate the exposed n8n `agency` API key (`SXnJ5g5mSZivW5Il`) in n8n UI (Settings → n8n API), then update `n8n Local API` (`93WQxDJB8IKZx4UX`) and `/home/ubuntu/virtual-office-dashboard/.env`.
- [ ] **Optional Visibility Choice:** GitHub Free disables GitHub Pages if a repo becomes private — keep public for GitHub Pages + scrubbed secrets, or upgrade/switch to Cloudflare Pages if making the repo private.
