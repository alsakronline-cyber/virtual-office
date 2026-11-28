# Phase 6: Free-Tier Performance & Optimization Report

> **Last Updated:** 2026-11-28 | **Infrastructure Cost:** **\$0.00/month** (OCI Always Free + GitHub Free + OpenRouter `:free` + Telegram/Evolution API + local `flow-mcp`)

## 1. Measured n8n Execution Telemetry (Live OCI Postgres)

Telemetry collected from `execution_entity` across Virtual Office Stage 2 & Stage 3 runs:

| Workflow | Runs | Success | Errors | Avg Duration | Notes |
|---|---:|---:|---:|---:|---|
| Free Tier Guardrail (`xM0NGZV634M9H9AQ`) | 14 | 14 | 0 | **0.09s** | Fast webhook-synced `n8n` + static Flow counter check |
| Client Intake Workflow (`intake-workflow`) | 5 | 4 | 1* | **1.03s** | *1 pre-fix HTTP 422 before structured labels fix; 4/4 since |
| CEO Approval Queue (`approval-queue`) | 9 | 8 | 0 | **6.45s** | Active execution time (excludes human Wait pause) |
| Research Workflow (`research-workflow`) | 3 | 3 | 0 | **15.72s** | OpenRouter `nemotron-3-ultra-550b-a55b:free` |
| Strategy Workflow (`strategy-workflow`) | 3 | 3 | 0 | **15.05s** | OpenRouter AI Marketing Manager |
| Task Planning Workflow (`task-planning-workflow`) | 3 | 3 | 0 | **36.47s** | Longest AI prompt/JSON output stage |
| Draft Creation Workflow (`draft-creation-workflow`) | 3 | 2 | 1* | **23.60s** | *1 pre-fix newline escape; 2/2 since |
| Quality Assurance Workflow (`qa-workflow`) | 2 | 2 | 0 | **17.49s** | AI/ML Manager compliance & scoring |
| Analytics Workflow (`analytics-workflow`) | 2 | 2 | 0 | **14.02s** | AI Analytics KPI framework |
| Reporting Workflow (`reporting-workflow`) | 2 | 2 | 0 | **7.71s** | Final executive report synthesis |
| Master Orchestrator (`iQsv9f1VWtG4azYD`) | 2 | 2 | 0 | **4.32s** | Case closure & dual notification |
| Emergency Stop (`emergency-stop-workflow`) | 1 | 1 | 0 | **4.75s** | Verified allowlist-only deactivation |

- **Total automated pipeline execution time (excluding human CEO gate pauses):** ~**140 seconds** end-to-end across all 8 stages.
- **Executions per full client case:** **14 executions** (Intake + Guardrail×2 + Approval×3 + Research + Strategy + Task Plan + Draft + QA + Analytics + Reporting + Case Close).

---

## 2. Free-Tier Capacity Model & Guardrails

| Resource | Free Cap | 90% Guardrail | Current Usage | Headroom |
|---|---:|---:|---:|---|
| **n8n Executions / day** | 500 | **450** | ~40 (E2E test day) | Supports **~32 full client cases/day** |
| **Google Flow Credits / day** | 50 | **45** | 0 (0-credit images) | `Nano Banana Pro` images = 0 credits; `Omni 1.1 Flash` 4s video = 7 credits (~6 videos/day) |
| **GitHub Actions / month** | 2,000 min | 1,800 min | <5 min/month | Daily report (~30s/day) + Pages deploy (~45s) ≈ **38 min/month (<2%)** |
| **OpenRouter AI Models** | Free tier | Fallback on 429 | `AI Status: OK` 7/7 | `onError: continueRegularOutput` + deterministic fallback |
| **OCI Ampere VM** | 4 OCPU / 23 GiB RAM | 80% CPU / 85% Disk | 48.2% CPU · 48.8% RAM · **84.9% Disk** | Dashboard uses **11.6 MB RAM** & **368 KB disk** |

---

## 3. Concrete Optimization Recommendations

1. **OCI Root Disk Relief (Priority):**
   - Root disk is at **84.9%** (`14.6 GB` free of `97 GB`). Three legacy SQLite backups in `/home/ubuntu/` (`n8n-db-backup-2026-09-07.sqlite`, `20261004.sqlite`, `20261101.sqlite`) consume **~2.0 GB** (`934M + 934M + 117M`) even though n8n now runs on Postgres 16. Archiving/removing those (in the deferred security/cleanup batch) immediately frees ~2% disk headroom.
2. **Google Flow Credit Efficiency:**
   - Keep `draft-creation-workflow` defaulting to **`Nano Banana Pro` (`type: "image"`, `max_credits: 0`)** for carousels, thumbnails, and static social posts, reserving `Omni 1.1 Flash` (`7` credits for 4s `720p` or `4` credits for 4s `360p`) strictly for explicit video briefs.
3. **n8n Execution Budget:**
   - Each full case consumes 14 executions. Avoid polling loops inside n8n; rely on event-driven webhooks (`responseMode: "onReceived"`) and `Wait` (`resume: "webhook"`) nodes so idle waiting costs **0** executions and **0** CPU.
4. **Automated Weekly Continuous Improvement:**
   - `Weekly CEO Review Workflow` runs every **Monday at 09:00 UTC** (and on-demand via `POST /webhook/weekly-review`), pulls live telemetry from `https://n8n.alsakronline.com/office/api/overview?refresh=1`, logs a `[WEEKLY REVIEW]` GitHub Issue, and notifies the CEO on Telegram & WhatsApp.
