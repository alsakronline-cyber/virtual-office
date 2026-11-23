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

## 🔴 Human-Required Actions (You must do these)

### 1. Create OCI Free Tier Account
- Go to [cloud.oracle.com](https://cloud.oracle.com)
- Sign up for Always Free tier (requires credit card verification)
- Note your home region

### 2. Provision Ampere A1 VM
```
# In OCI Console:
# 1. Create Compute Instance
# 2. Shape: VM.Standard.A1.Flex (2 OCPU, 12 GB RAM)
# 3. Image: Ubuntu 22.04 or 24.04
# 4. SSH Key: Upload your public key
# 5. Public IP: Assign
# 6. Security Rules: Allow ports 22, 80, 443
```

### 3. SSH Key Setup
Your blueprint references:
- **Key file**: `ssh-key-2026-03-05.key`
- **VM IP**: `80.225.65.148` (port 2222)
- **User**: `ubuntu`

Test connection:
```bash
ssh -i "ssh-key-2026-03-05.key" -p 2222 ubuntu@80.225.65.148
```

### 4. Deploy n8n on VM
```bash
# On the OCI VM:
sudo apt update && sudo apt install -y docker.io docker-compose-plugin
sudo usermod -aG docker $USER
# Log out and back in

git clone https://github.com/YOUR_USERNAME/virtual-office.git
cd virtual-office/n8n-deployment

# Copy .env.example to .env and edit with your values
cp .env.example .env
# Edit .env with: POSTGRES_PASSWORD, N8N_HOST, N8N_ENCRYPTION_KEY, CADDY_EMAIL

docker compose up -d
```

### 5. Create GitHub Repository
```bash
# On your local machine:
gh repo create virtual-office --private --source=. --push
# Or manually at github.com/new
```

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

- [ ] n8n accessible via HTTPS at your domain
- [ ] GitHub repo created and pushed
- [ ] Test workflow runs in n8n
- [ ] Telegram notifications working
- [ ] GitHub Actions daily report runs

---

## 🔐 GitHub Secrets Required

| Secret | Description |
|--------|-------------|
| `TELEGRAM_BOT_TOKEN` | From @BotFather |
| `TELEGRAM_CHAT_ID` | Your chat ID from @userinfobot |
| `GITHUB_TOKEN` | Classic PAT with `repo` scope |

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