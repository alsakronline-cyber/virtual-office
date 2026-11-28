# Phase 1 Deployment Checklist

## ✅ Ready (Prepared in this repository)

| Item | Status | Location |
|------|--------|----------|
| Git repository initialized | ✅ | Local |
| n8n docker-compose.yml | ✅ | `n8n-deployment/docker-compose.yml` |
| Caddy HTTPS config | ✅ | `n8n-deployment/Caddyfile` |
| Environment template | ✅ | `n8n-deployment/.env.example` |
| .gitignore | ✅ | `n8n-deployment/.gitignore` |
| All n8n workflows | ✅ | `n8n-workflows/` |
| All agent configs | ✅ | `agents/` |
| Daily report script | ✅ | `scripts/generate_daily_report.py` |
| GitHub Actions workflow | ✅ | `.github/workflows/daily-report.yml` |
| Issue templates | ✅ | `.github/issue_templates/` |
| Documentation | ✅ | `docs/` |

---

## ✅ Completed (Already Done)

### 1. OCI Free Tier Account & VM ✅
- Ampere A1 VM (2 OCPU, 12 GB) already running at `80.225.65.148:2222`
- SSH key `ssh-key-2026-03-05.key` already configured

### 2. n8n Deployed on VM ✅
- Docker & Docker Compose installed
- n8n + PostgreSQL running via Docker Compose (behind Nginx + Cloudflare HTTPS)
- Accessible at: **https://n8n.alsakronline.com**

### 3. GitHub Repository ✅
- Repo created: https://github.com/alsakronline-cyber/virtual-office
- All code pushed (main branch)

### 4. Telegram Bot & GitHub Secrets ⏳ (You need to do this)

### 6. Set Up Telegram Bot
1. Message [@BotFather](https://t.me/BotFather) on Telegram
2. Send `/newbot` and follow prompts
3. Save the bot token
4. Get your chat ID: message [@userinfobot](https://t.me/userinfobot)
5. Add to GitHub repo secrets:
   - `TELEGRAM_BOT_TOKEN`
   - `TELEGRAM_CHAT_ID`
   - `GITHUB_TOKEN` (classic PAT with repo scope)

### 7. Configure Custom Domain (for HTTPS)
- Point your domain's A record to the OCI VM public IP
- Update `.env` with your domain
- Caddy will auto-provision Let's Encrypt certificates

---

## 📋 Phase 1 Success Criteria

- [x] n8n accessible via HTTP at http://80.225.65.148
- [x] GitHub repo created and pushed
- [ ] Test workflow runs in n8n
- [ ] Telegram notifications working
- [ ] GitHub Actions daily report runs

---

## 🔐 GitHub Secrets Required (Add these to the repo)

| Secret | Description | Status |
|--------|-------------|--------|
| `TELEGRAM_BOT_TOKEN` | From @BotFather | ⏳ Pending |
| `TELEGRAM_CHAT_ID` | Your chat ID from @userinfobot | ⏳ Pending |
| `GITHUB_TOKEN` | Classic PAT with `repo` scope | ⏳ Pending |

---

## 💰 Cost Verification

All resources in Phase 1 use **Always Free tiers**:
- OCI: Ampere A1 VM (2 OCPU, 12 GB) - Always Free
- n8n: Self-hosted - No license cost
- PostgreSQL: Included in Docker Compose
- Caddy: Open source
- GitHub: Free private repos + 2000 Actions min/month
- Telegram Bot API: Free

**Total: $0/month**

---

## 📞 Next Steps After Phase 1

Once Phase 1 is complete, proceed to **Phase 2: Core Agents**:
1. Import workflows into n8n
2. Create 3 function manager agents in n8n
3. Configure approval queue
4. Connect Telegram notifications
5. Test end-to-end: intake → assignment → notification

See blueprint Section 9 for full Phase 2 details.