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

### Phase 1: Foundation (Week 1)

```bash
# 1. SSH to your OCI VM
ssh -i "ssh-key-2026-03-05.key" -p 2222 ubuntu@80.225.65.148

# 2. Install Docker & Docker Compose
sudo apt update && sudo apt install -y docker.io docker-compose-plugin
sudo usermod -aG docker $USER

# 3. Clone this repository
git clone https://github.com/YOUR_USERNAME/virtual-office.git
cd virtual-office

# 4. Create n8n docker-compose.yml
# Copy from n8n-deployment/docker-compose.yml (see deployment guide)

# 5. Start n8n
docker compose up -d
```

### Phase 2: Core Agents (Week 2)

- [ ] Create Marketing Manager agent in n8n
- [ ] Create AI/ML Manager agent in n8n
- [ ] Create Automation Manager agent in n8n
- [ ] Set up Telegram bot via @BotFather
- [ ] Configure approval queue workflow

### Phase 4: Dashboard & Reporting (Week 4)
- [ ] Build n8n dashboard with metrics
- [ ] Create GitHub Actions for daily report generation
- [] Deploy GitHub Pages dashboard site
- [ ] Implement CEO approval interface (Telegram/WA)
- [] Add audit logging to GitHub Issues
- [] Create case summary templates
- [] Test daily report delivery

### Phase 5: Client Onboarding (Week 5)
- [ ] Create client intake process
- [ ] Document budget negotiation workflow
- [ ] Set up client-specific case folder structure
- [ ] Run pilot case with real client
- [ ] Gather feedback, iterate
- [ ] Document lessons learned

### Phase 6: Optimization (Ongoing)
- [ ] Analyze n8n execution patterns
- [ ] Optimize Flow credit usage
- [ ] Add new free tools as discovered
- [ ] Implement continuous improvement workflows
- [ ] Scale to more concurrent cases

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

*Blueprint Version: 1.0 | Created: 2026-11-23 | All free tiers verified November 2026*
*No software installed or configured - this is a planning document only*