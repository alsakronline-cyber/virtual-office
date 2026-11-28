# Virtual Office - Marketing, AI & Automation Services

> Implementation-ready virtual office for coordinated AI agent teams providing marketing, AI, and automation services. Built on **n8n self-hosted on Oracle Cloud Always Free** with **GitHub** for version control and **Google Flow free tier** for media generation.

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                    CEO (Human)                                  │
│              WhatsApp/Telegram: +201023798567                   │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                  n8n on OCI (ARM VM)                            │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐               │
│  │  Marketing  │ │    AI/ML    │ │ Automation  │  Agent Workflows
│  │  Manager    │ │   Manager   │ │  Manager    │  (n8n native agents)
│  └──────┬──────┘ └──────┬──────┘ └──────┬──────┘               │
│         │               │               │                       │
│  ┌──────▼──────┐ ┌──────▼──────┐ ┌──────▼──────┐               │
│  │  Content    │ │  Research   │ │ Analytics   │  Specialist Teams
│  │  Team       │ │  Team       │ │  Team       │  (sub-workflows)
│  └─────────────┘ └─────────────┘ └─────────────┘               │
└─────────────────────────────────────────────────────────────────┘
                              │
              ┌───────────────┼───────────────┐
              ▼               ▼               ▼
        ┌─────────┐    ┌──────────┐    ┌──────────┐
        │ Google  │    │  GitHub  │    │  Client  │
        │  Flow   │    │ (Issues,  │    │ Systems  │
        │ (Free)  │    │ Actions,  │    │ (APIs)   │
        └─────────┘    │  Pages)  │    └──────────┘
                       └──────────┘
```

## Quick Start

### Prerequisites
- Oracle Cloud Free Tier account
- GitHub account
- Google account (for Flow free credits)
- Telegram account (for bot notifications)
- SSH key for OCI VM access

### Phase 1: Foundation (Week 1) ✅

- [x] OCI Ampere VM (`80.225.65.148:2222`) + Docker & Docker Compose
- [x] Self-hosted n8n + PostgreSQL deployed at **https://n8n.alsakronline.com**
- [x] GitHub repo (`alsakronline-cyber/virtual-office`), issue templates & daily report workflow
- [x] Telegram Bot + Evolution API WhatsApp (`alsakr`) notifications

### Phase 2: Core Agents (Week 2) ✅

- [x] Marketing Manager, AI/ML Manager, Automation Manager + 3 Specialist configs (`agents/`)
- [x] OpenRouter AI Agents wired into Research, Strategy, Task Planning, Draft, QA, Analytics, Reporting
- [x] CEO Approval Queue (`approval-queue`) with Telegram inline Approve/Reject buttons + WhatsApp alerts
- [x] Allowlist-safe Emergency Stop (`POST /webhook/emergency-stop`)

### Phase 3: Workflow Chaining & Guardrails (Week 3) ✅

- [x] End-to-end 8-stage orchestration with 3 hard CEO gates (Budget/Scope, Strategy, Final Delivery)
- [x] Free-Tier 90% Guardrail (`POST /webhook/free-tier-check`: 450/500 n8n execs/day, 45/50 Flow credits/day)
- [x] Local Google Flow MCP Bridge (`scripts/flow_mcp_bridge.py`) + CEO Telegram `/newcase` & web intake (`web/intake-form.html`)

### Phase 4: Dashboard & Reporting (Week 4) ✅

- [x] Live OCI Operations Dashboard, SQLite Clients CRM, AI Agents Control Center & 2D Isometric Office at **https://n8n.alsakronline.com/office/**
- [x] GitHub Actions real daily report (`scripts/generate_daily_report.py`) + GitHub Pages site (`docs/`)
- [x] Full GitHub Issues audit logging across all 8 stages & 3 approval gates

### Phase 5: Client Onboarding (Week 5) ✅

- [x] Client onboarding SOP (`docs/procedures/client-onboarding.md`), budget negotiation SOP (`docs/procedures/budget-negotiation.md`), and lessons learned (`docs/procedures/lessons-learned.md`)
- [x] Standardized client case folders (`clients/_template/` + `scripts/init_client_case.py`)
- [x] Full AI end-to-end pilot run (`TEST-AI-002` — Al Sakr Packaging, 100% closed, QA 82/100)

### Phase 6: Optimization (Ongoing) ✅

- [x] Measured n8n execution telemetry & capacity analysis (`docs/phase6-optimization.md`)
- [x] Google Flow 0-credit image default + 45/50 credit cap
- [x] Automated Weekly CEO Review workflow (every Monday 09:00 UTC)

## Free Tier Monitoring Checklist (Daily)

- [ ] n8n executions < 500/day (recommended)
- [ ] Google Flow credits < 45/50 used
- [ ] GitHub Actions < 1,800 min/month
- [ ] OCI CPU < 80% average
- [ ] OCI Storage < 180 GB used
- [ ] Approval queue < 5 pending

## Human Oversight Guarantees (Built-In)

1. **No external actions without CEO approval** - n8n workflows pause at approval steps
2. **All approvals audited** - GitHub Issues with timestamps, rationales, decisions
3. **Emergency stop** - n8n webhook `/emergency-stop` disables all workflows
4. **Free tier enforcement** - n8n counters pause workflows at 90% limits
5. **Weekly reviews** - Automated report to CEO every Monday 09:00
6. **Budget negotiation** - CEO reviews and approves every client budget

## GitHub Repositories for Reference

### Virtual Office / Agent Orchestration Repos
1. [IshanVats-6/virtual-agents-office](https://github.com/IshanVats-6/virtual-agents-office) - Isometric office visualization for AI agents (Claude Code, Codex, Cursor, Copilot + 30 more)
2. [KbWen/agent-virtual-office](https://github.com/KbWen/agent-virtual-office) - Pixel-art office with real-time agent visualization (MIT licensed)
3. [dkyazzentwatwa/agent-office](https://github.com/dkyazzentwatwa/agent-office) - Role-defined AI agents with coordination framework and live dashboard
4. [harishkotra/agent-office](https://github.com/harishkotra/agent-office) - Self-growing AI teams in pixel office with persistent memory
5. [eliautobot/my-virtual-office](https://github.com/eliautobot/my-virtual-office) - Self-hosted 2D AI workspace (AGPL-3.0)

### n8n Multi-Agent Resources
- [n8n Blog: Multi-agent Systems](https://blog.n8n.io/multi-agent-systems) - Architecture guide
- [n8n Workflow: Multi-agent with Qdrant/Gmail/OpenAI](https://n8n.io/workflows/11525) - Template
- [n8n Docs: Build and Manage Agents](https://docs.n8n.io/build/build-and-manage-agents) - Official agent docs (v2.32.3+)
- [n8n Workflow: Multi-Agent RAG with Contextual AI/Gemini](https://n8n.io/workflows/11619) - Template

### OCI n8n Deployment Guides
- [Self-Host n8n Free on Oracle Cloud (2026)](https://n8nchatui.com/blog/self-host-n8n-free-oracle-cloud) - Most current 2026 guide
- [Dionisio: Install n8n Free on Oracle Cloud 24/7](https://dionisio.dev/en/artigos-tecnicos/n8n-gratis-oracle-cloud) - Practical walkthrough
- [Dalenguyen: Mastering Automation on OCI Free Tier](https://dalenguyen.me/blog/2025-07-02-mastering-automation-deploy-n8n-oracle-cloud-free-tier) - Production-focused

## Contact

**CEO**: WhatsApp/Telegram **+201023798567**

---

*Live Instance: **https://n8n.alsakronline.com** | Live 2D Office & CRM: **https://n8n.alsakronline.com/office/***