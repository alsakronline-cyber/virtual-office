# Lessons Learned (Stages 1–4 Implementation)

## 1. n8n v2.26 Workflow & Node Pitfalls Solved
- **Expression `=` prefix is mandatory:** Bare `{{ $json.field }}` strings without a leading `=` are treated as literal text in n8n v2.26. Every dynamic parameter must start with `=`.
- **Webhook v1.1 payload path:** Incoming POST JSON lives under `$json.body.*`, not `$json.*`. Adding a `Normalize Input` Code node (`$input.first().json.body ?? $input.first().json`) at the start of every workflow keeps downstream node references (`$('Normalize Input').first().json.*`) immune to intermediate API overwrites (e.g., GitHub Issue creation responses).
- **GitHub node `labels` schema:** `n8n-nodes-base.github` v1 rejects plain string arrays (`["a", "b"]`) with HTTP 422 (`For 'items', nil is not a string or object`). Labels must be `[{"label": "a"}, {"label": "b"}]`.
- **`$execution.resumeUrl` query strings:** n8n v2.26 already appends `?signature=<hmac>` to `$execution.resumeUrl`. Always join extra query params dynamically (`url.includes('?') ? '&' : '?'`) — appending `?decision=approved` directly breaks signature verification with `Invalid token`.
- **`Wait` node timeout placement:** `limitWaitTime`, `limitType`, `resumeAmount`, and `resumeUnit` are top-level parameters on `n8n-nodes-base.wait` v1.1, not nested inside `options`.
- **Public API read-only fields:** `PUT /api/v1/workflows/{id}` and `POST /api/v1/workflows` reject read-only top-level keys (`active`, `id`, `versionId`). Activation must be called separately via `POST /api/v1/workflows/{id}/activate`.

## 2. AI Agent Reliability (OpenRouter `:free` Models)
- Reasoning models such as `nvidia/nemotron-3-ultra-550b-a55b:free` may emit `<think>...</think>` blocks or markdown code fences around JSON. Wrapping every `chainLlm` node with `onError: "continueRegularOutput"` and a balanced-brace JSON extractor + deterministic fallback guarantees pipelines never stall on transient 429s or formatting variance.

## 3. Shared OCI Host & Networking Isolation
- On this OCI VM (`wordpress-vcn`), n8n lives under `/home/ubuntu/walaa3d-autopost/repo/automation/n8n/docker-compose.yml` and shares the instance with `TopgroupBlogDraft1`, `rbMediaServer001`, and `rbAutoPublish001`.
- **Docker ↔ Host boundary:** `n8n` runs inside Docker bridge `n8n_default`, while `virtual-office-dashboard.service` binds `127.0.0.1:8095` on the host. Workflows inside `n8n` must call the Nginx HTTPS URL (`https://n8n.alsakronline.com/office/...`), whereas workflow-to-workflow calls inside `n8n` can use `http://127.0.0.1:5678/webhook/...`.
- **Emergency Stop safety:** Always use an explicit Virtual Office workflow allowlist excluding `emergency-stop-workflow` and unrelated project workflows.

## 4. Google Flow Integration & Git Tracking
- Driving Google Flow from the local Windows host via `flow-mcp` (`http://127.0.0.1:8787`) through `[FLOW-JOB]` GitHub Issues avoids headless bot-detection issues on the cloud VM and keeps `Nano Banana Pro` images at **0 credits**.
- `.gitignore` rules like `**/data/` silently hide static site data folders (`docs/data/`); always add `!docs/data/` and `!docs/data/**` when runtime DBs (`dashboard/data/`) share the folder name.
