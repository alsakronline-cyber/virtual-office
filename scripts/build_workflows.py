#!/usr/bin/env python3
"""
Generator for all 14 Virtual Office n8n workflow JSON files (Stage 3).
- Uses n8n v2.26.9 validated node schemas
- Wires OpenRouter AI Agents (@n8n/n8n-nodes-langchain.chainLlm + lmChatOpenRouter)
- Enforces 90% free-tier guardrails (n8n 450/500/day, Google Flow 45/50 credits/day)
- Outputs Google Flow Media Spec JSON + [FLOW-JOB] GitHub Issues for local flow-mcp
- Keeps 3 hard CEO approval gates (Telegram inline buttons + WhatsApp + GitHub audit)
"""
import json
import os
import uuid

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
WF_ROOT = os.path.join(REPO_ROOT, "n8n-workflows")

GITHUB_OWNER = "alsakronline-cyber"
GITHUB_REPO = "virtual-office"
TELEGRAM_CHAT_ID = "1896671921"
CEO_WHATSAPP_NUMBER = "201023798567"
OPENROUTER_MODEL = "nvidia/nemotron-3-ultra-550b-a55b:free"

CREDS = {
    "github": {"githubApi": {"id": "HPYMZ6KD6CjTlrs9", "name": "GitHub Account"}},
    "telegram": {"telegramApi": {"id": "a21vnWLYtxzhrvzW", "name": "Telegram Account"}},
    "evolution": {"httpHeaderAuth": {"id": "lcwcNIUzl6Bw1cwY", "name": "Evolution API"}},
    "n8n_api": {"httpHeaderAuth": {"id": "93WQxDJB8IKZx4UX", "name": "n8n Local API"}},
    "openrouter": {"openRouterApi": {"id": "nP6xMOBjUa0Ijbzn", "name": "OpenRouter account"}},
    "office_auth": {"httpBasicAuth": {"id": "tOnXvzzerkAyxFVB", "name": "Virtual Office Dashboard"}},
}

EXTRACT_JSON_JS = """
function extractJson(rawText, fallback) {
  let s = String(rawText || '').replace(/<think>[\\s\\S]*?<\\/think>/gi, '').trim();
  s = s.replace(/^```(?:json)?\\s*/i, '').replace(/\\s*```$/i, '').trim();
  const start = s.indexOf('{');
  if (start !== -1) {
    let depth = 0;
    let inStr = false;
    let esc = false;
    for (let i = start; i < s.length; i++) {
      const ch = s[i];
      if (esc) { esc = false; continue; }
      if (ch === '\\\\' && inStr) { esc = true; continue; }
      if (ch === '"') { inStr = !inStr; continue; }
      if (!inStr) {
        if (ch === '{') depth++;
        else if (ch === '}') {
          depth--;
          if (depth === 0) {
            try {
              const parsed = JSON.parse(s.slice(start, i + 1));
              if (parsed && typeof parsed === 'object') return { parsed, aiStatus: 'ok' };
            } catch (_) {}
            break;
          }
        }
      }
    }
  }
  return { parsed: fallback, aiStatus: 'fallback' };
}
""".strip()


def deterministic_uuid(seed: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"virtual-office:{seed}"))


def webhook_node(nid, name, path, response_body_expr, pos, method="POST", response_mode="onReceived"):
    params = {
        "httpMethod": method,
        "path": path,
        "responseMode": response_mode,
    }
    if response_mode == "onReceived":
        params["respondWith"] = "json"
        params["responseBody"] = response_body_expr
    return {
        "parameters": params,
        "id": nid,
        "name": name,
        "type": "n8n-nodes-base.webhook",
        "typeVersion": 1.1,
        "position": pos,
        "webhookId": deterministic_uuid(f"wh-{nid}-{path}"),
    }


def respond_webhook_node(nid, name, body_expr, pos):
    return {
        "parameters": {
            "respondWith": "json",
            "responseBody": body_expr,
            "options": {},
        },
        "id": nid,
        "name": name,
        "type": "n8n-nodes-base.respondToWebhook",
        "typeVersion": 1.1,
        "position": pos,
    }


def code_node(nid, name, js_code, pos):
    return {
        "parameters": {"jsCode": js_code},
        "id": nid,
        "name": name,
        "type": "n8n-nodes-base.code",
        "typeVersion": 2,
        "position": pos,
    }


def openrouter_model_node(nid, name, pos, max_tokens=2500, temperature=0.4):
    return {
        "parameters": {
            "model": OPENROUTER_MODEL,
            "options": {
                "maxTokens": max_tokens,
                "temperature": temperature,
            },
        },
        "id": nid,
        "name": name,
        "type": "@n8n/n8n-nodes-langchain.lmChatOpenRouter",
        "typeVersion": 1,
        "position": pos,
        "credentials": CREDS["openrouter"],
    }


def chain_llm_node(nid, name, prompt_expr, pos):
    return {
        "parameters": {
            "promptType": "define",
            "text": prompt_expr,
            "batching": {},
        },
        "id": nid,
        "name": name,
        "type": "@n8n/n8n-nodes-langchain.chainLlm",
        "typeVersion": 1.7,
        "position": pos,
        "onError": "continueRegularOutput",
    }


def github_create_issue_node(nid, name, title_expr, body_expr, labels, pos):
    return {
        "parameters": {
            "authentication": "accessToken",
            "resource": "issue",
            "operation": "create",
            "owner": GITHUB_OWNER,
            "repository": GITHUB_REPO,
            "title": title_expr,
            "body": body_expr,
            "labels": [{"label": lbl} for lbl in labels],
        },
        "id": nid,
        "name": name,
        "type": "n8n-nodes-base.github",
        "typeVersion": 1,
        "position": pos,
        "credentials": CREDS["github"],
    }


def github_comment_node(nid, name, issue_number_expr, body_expr, pos):
    return {
        "parameters": {
            "authentication": "accessToken",
            "resource": "issue",
            "operation": "createComment",
            "owner": GITHUB_OWNER,
            "repository": GITHUB_REPO,
            "issueNumber": issue_number_expr,
            "body": body_expr,
        },
        "id": nid,
        "name": name,
        "type": "n8n-nodes-base.github",
        "typeVersion": 1,
        "position": pos,
        "credentials": CREDS["github"],
    }


def github_close_issue_node(nid, name, issue_number_expr, pos):
    return {
        "parameters": {
            "authentication": "accessToken",
            "resource": "issue",
            "operation": "edit",
            "owner": GITHUB_OWNER,
            "repository": GITHUB_REPO,
            "issueNumber": issue_number_expr,
            "editFields": {"state": "closed"},
        },
        "id": nid,
        "name": name,
        "type": "n8n-nodes-base.github",
        "typeVersion": 1,
        "position": pos,
        "credentials": CREDS["github"],
        "onError": "continueRegularOutput",
    }


def telegram_send_node(nid, name, text_expr, pos, chat_id=TELEGRAM_CHAT_ID, inline_buttons=None):
    params = {
        "chatId": chat_id,
        "text": text_expr,
        "additionalFields": {
            "appendAttribution": False,
        },
    }
    if inline_buttons:
        params["replyMarkup"] = "inlineKeyboard"
        params["inlineKeyboard"] = {
            "rows": [{"row": {"buttons": inline_buttons}}]
        }
    return {
        "parameters": params,
        "id": nid,
        "name": name,
        "type": "n8n-nodes-base.telegram",
        "typeVersion": 1.2,
        "position": pos,
        "credentials": CREDS["telegram"],
    }


def whatsapp_send_node(nid, name, text_expr, pos):
    return {
        "parameters": {
            "method": "POST",
            "url": "https://api.alsakronline.com/message/sendText/alsakr",
            "authentication": "genericCredentialType",
            "genericAuthType": "httpHeaderAuth",
            "sendBody": True,
            "specifyBody": "json",
            "jsonBody": f"={{{{ JSON.stringify({{ number: '{CEO_WHATSAPP_NUMBER}', text: {text_expr} }}) }}}}",
            "options": {"timeout": 15000},
        },
        "id": nid,
        "name": name,
        "type": "n8n-nodes-base.httpRequest",
        "typeVersion": 4.2,
        "position": pos,
        "credentials": CREDS["evolution"],
        "onError": "continueRegularOutput",
    }


def http_post_internal(nid, name, path_expr_or_literal, json_body_expr, pos, is_expr_url=False, continue_on_fail=False, timeout=20000):
    url = path_expr_or_literal if is_expr_url else f"http://127.0.0.1:5678/webhook/{path_expr_or_literal}"
    node = {
        "parameters": {
            "method": "POST",
            "url": url,
            "sendBody": True,
            "specifyBody": "json",
            "jsonBody": json_body_expr,
            "options": {"timeout": timeout},
        },
        "id": nid,
        "name": name,
        "type": "n8n-nodes-base.httpRequest",
        "typeVersion": 4.2,
        "position": pos,
    }
    if continue_on_fail:
        node["onError"] = "continueRegularOutput"
    return node


def if_string_equals(nid, name, left_expr, right_val, pos, op="equals"):
    return {
        "parameters": {
            "conditions": {
                "options": {
                    "caseSensitive": True,
                    "leftValue": "",
                    "typeValidation": "strict",
                    "version": 2,
                },
                "conditions": [
                    {
                        "id": f"cond-{nid}",
                        "leftValue": left_expr,
                        "rightValue": right_val,
                        "operator": {"type": "string", "operation": op},
                    }
                ],
                "combinator": "and",
            },
            "options": {},
        },
        "id": nid,
        "name": name,
        "type": "n8n-nodes-base.if",
        "typeVersion": 2.2,
        "position": pos,
    }


def if_boolean_true(nid, name, left_expr, pos):
    return {
        "parameters": {
            "conditions": {
                "options": {
                    "caseSensitive": True,
                    "leftValue": "",
                    "typeValidation": "strict",
                    "version": 2,
                },
                "conditions": [
                    {
                        "id": f"cond-{nid}",
                        "leftValue": left_expr,
                        "rightValue": "",
                        "operator": {"type": "boolean", "operation": "true", "singleValue": True},
                    }
                ],
                "combinator": "and",
            },
            "options": {},
        },
        "id": nid,
        "name": name,
        "type": "n8n-nodes-base.if",
        "typeVersion": 2.2,
        "position": pos,
    }


def conn_chain(*names):
    conns = {}
    for a, b in zip(names, names[1:]):
        conns[a] = {"main": [[{"node": b, "type": "main", "index": 0}]]}
    return conns


def wrap_workflow(wf_id, name, description, nodes, connections):
    return {
        "id": wf_id,
        "name": name,
        "description": description,
        "nodes": nodes,
        "connections": connections,
        "active": False,
        "settings": {"executionOrder": "v1"},
    }


def save(rel_path, wf):
    out = os.path.join(WF_ROOT, rel_path)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(wf, f, indent=2)
    print(f"Wrote {rel_path}")


# ---------------------------------------------------------------------------
# 0. Free Tier Guardrail Workflow (n8n 450/500/day, Google Flow 45/50/day)
# ---------------------------------------------------------------------------
def build_free_tier_guardrail():
    eval_js = """
const raw = $('Guardrail Webhook').first().json.body ?? $('Guardrail Webhook').first().json;
const action = String(raw.action || 'check').toLowerCase();
const resource = String(raw.resource || 'all').toLowerCase();
const amount = Number(raw.amount || 0);
const caseId = String(raw.caseId || 'SYSTEM');

const today = new Date().toISOString().slice(0, 10);
const staticData = $getWorkflowStaticData('global');
if (!staticData.flowCreditsByDate || typeof staticData.flowCreditsByDate !== 'object') {
  staticData.flowCreditsByDate = {};
}
// Prune date keys older than 7 days
for (const k of Object.keys(staticData.flowCreditsByDate)) {
  if (k < new Date(Date.now() - 7 * 86400000).toISOString().slice(0, 10)) {
    delete staticData.flowCreditsByDate[k];
  }
}
if (action === 'reset-flow') {
  staticData.flowCreditsByDate[today] = 0;
}

const execResp = $input.first().json || {};
const execList = Array.isArray(execResp.data) ? execResp.data : [];
const n8nExecutionsToday = execList.filter(e => String(e.startedAt || '').startsWith(today)).length;

const n8nLimit = 500;
const n8nThreshold = 450; // 90%
const flowLimit = 50;
const flowThreshold = 45; // 90%

const flowUsedBefore = Number(staticData.flowCreditsByDate[today] || 0);
const n8nBlocked = n8nExecutionsToday >= n8nThreshold;
const flowBlocked = (resource === 'google_flow') && ((flowUsedBefore + amount) >= flowThreshold);
const allowed = !(n8nBlocked || flowBlocked);

let flowCreditsToday = flowUsedBefore;
if (action === 'check' && resource === 'google_flow' && allowed && amount > 0) {
  flowCreditsToday = flowUsedBefore + amount;
  staticData.flowCreditsByDate[today] = flowCreditsToday;
}

const warnings = [];
if (n8nBlocked) warnings.push(`n8n executions reached ${n8nExecutionsToday}/${n8nLimit} (90% threshold ${n8nThreshold})`);
if (flowBlocked) warnings.push(`Google Flow credits ${flowUsedBefore}+${amount} >= ${flowThreshold}/${flowLimit} (90% threshold)`);

return [{
  json: {
    allowed,
    action,
    resource,
    caseId,
    date: today,
    n8nBlocked,
    flowBlocked,
    n8nExecutionsToday,
    n8nLimit,
    n8nThreshold,
    flowCreditsToday,
    flowRequested: amount,
    flowLimit,
    flowThreshold,
    warning: warnings.join('; ') || 'Within free-tier limits',
    shouldAlert: (!allowed && action !== 'dry-check' && action !== 'status'),
  }
}];
""".strip()

    n_trig = webhook_node(
        "guardrail-webhook",
        "Guardrail Webhook",
        "free-tier-check",
        "",
        [200, 300],
        response_mode="responseNode",
    )
    n_execs = {
        "parameters": {
            "method": "GET",
            "url": "http://127.0.0.1:5678/api/v1/executions?limit=250",
            "authentication": "genericCredentialType",
            "genericAuthType": "httpHeaderAuth",
            "options": {"timeout": 10000},
        },
        "id": "fetch-executions",
        "name": "Fetch Recent Executions",
        "type": "n8n-nodes-base.httpRequest",
        "typeVersion": 4.2,
        "position": [420, 300],
        "credentials": CREDS["n8n_api"],
        "onError": "continueRegularOutput",
    }
    n_eval = code_node("eval-limits", "Evaluate Free Tier Limits", eval_js, [640, 300])
    n_if = if_boolean_true("limit-exceeded-if", "Should Block & Alert?", "={{ $json.shouldAlert }}", [860, 300])

    # Blocked branch
    n_gh = github_create_issue_node(
        "log-limit-issue",
        "Log Free Tier Limit Issue",
        '={{ "[FREE-TIER ALERT] " + $json.resource.toUpperCase() + " 90% limit reached (" + $json.date + ")" }}',
        '={{ "=== FREE-TIER 90% GUARDRAIL TRIGGERED ===\\n\\nCase ID: " + $json.caseId + "\\nDate: " + $json.date + "\\nWarning: " + $json.warning + "\\n\\nn8n Executions Today: " + $json.n8nExecutionsToday + "/" + $json.n8nLimit + "\\nGoogle Flow Credits Today: " + $json.flowCreditsToday + "/" + $json.flowLimit }}',
        ["free-tier-limit", "warning"],
        [1100, 180],
    )
    n_tg = telegram_send_node(
        "notify-limit-tg",
        "Notify CEO Limit Alert (Telegram)",
        '={{ "⚠️ FREE-TIER 90% GUARDRAIL TRIGGERED\\n\\nCase: " + $("Evaluate Free Tier Limits").first().json.caseId + "\\nWarning: " + $("Evaluate Free Tier Limits").first().json.warning + "\\nn8n Today: " + $("Evaluate Free Tier Limits").first().json.n8nExecutionsToday + "/500\\nFlow Credits Today: " + $("Evaluate Free Tier Limits").first().json.flowCreditsToday + "/50\\nIssue: " + $("Log Free Tier Limit Issue").first().json.html_url }}',
        [1320, 180],
    )
    n_wa = whatsapp_send_node(
        "notify-limit-wa",
        "Notify CEO Limit Alert (WhatsApp)",
        '"FREE-TIER ALERT: " + $("Evaluate Free Tier Limits").first().json.warning + " (Case " + $("Evaluate Free Tier Limits").first().json.caseId + ")."',
        [1540, 180],
    )
    n_resp_block = respond_webhook_node(
        "respond-blocked",
        "Respond Blocked",
        '={{ JSON.stringify($("Evaluate Free Tier Limits").first().json) }}',
        [1760, 180],
    )

    # Allowed branch
    n_resp_ok = respond_webhook_node(
        "respond-allowed",
        "Respond Allowed",
        '={{ JSON.stringify($("Evaluate Free Tier Limits").first().json) }}',
        [1100, 420],
    )

    conns = conn_chain("Guardrail Webhook", "Fetch Recent Executions", "Evaluate Free Tier Limits", "Should Block & Alert?")
    conns["Should Block & Alert?"] = {
        "main": [
            [{"node": "Log Free Tier Limit Issue", "type": "main", "index": 0}],
            [{"node": "Respond Allowed", "type": "main", "index": 0}],
        ]
    }
    conns.update(conn_chain("Log Free Tier Limit Issue", "Notify CEO Limit Alert (Telegram)", "Notify CEO Limit Alert (WhatsApp)", "Respond Blocked"))

    save(
        "automation/free-tier-guardrail.json",
        wrap_workflow(
            "free-tier-guardrail",
            "Free Tier Guardrail",
            "Enforces 90% daily free-tier limits (n8n 450/500 execs/day, Google Flow 45/50 credits/day) and alerts CEO",
            [n_trig, n_execs, n_eval, n_if, n_gh, n_tg, n_wa, n_resp_block, n_resp_ok],
            conns,
        ),
    )


# ---------------------------------------------------------------------------
# 1. CEO Approval Queue (Gate 1 / Gate 2 / Gate 3)
# ---------------------------------------------------------------------------
def build_approval_queue():
    norm_js = """
const raw = $input.first().json.body ?? $input.first().json;
const caseId = raw.caseId || 'C-UNKNOWN';
return [{
  json: {
    caseId,
    clientName: raw.clientName || 'Unknown Client',
    gateName: raw.gateName || 'CEO Approval Gate',
    actionType: raw.actionType || 'approval-required',
    priority: raw.priority || 'high',
    requestedBy: raw.requestedBy || 'virtual-office',
    description: raw.description || 'Action requires CEO approval.',
    impact: raw.impact || 'Blocks next pipeline stage until approved.',
    parentIssueNumber: raw.parentIssueNumber || null,
    parentIssueUrl: raw.parentIssueUrl || '',
    nextWebhookPath: raw.nextWebhookPath || '',
    nextPayload: raw.nextPayload || {},
  }
}];
""".strip()

    n_trig = webhook_node(
        "webhook-trigger",
        "Approval Webhook Trigger",
        "approval-request",
        '={{ ({ status: "received", message: "Approval request queued", caseId: $json.body?.caseId || $json.caseId || "unknown" }) }}',
        [200, 300],
    )
    n_norm = code_node("normalize-approval", "Normalize Approval", norm_js, [420, 300])
    n_gh = github_create_issue_node(
        "save-approval",
        "Create Approval GitHub Issue",
        '={{ "[APPROVAL] " + $json.gateName + ": " + $json.caseId + " (" + $json.clientName + ")" }}',
        '={{ "=== CEO APPROVAL REQUIRED ===\\n\\nCase ID: " + $json.caseId + "\\nClient: " + $json.clientName + "\\nGate: " + $json.gateName + "\\nAction: " + $json.actionType + "\\nPriority: " + $json.priority + "\\nRequested By: " + $json.requestedBy + "\\nParent Issue: " + ($json.parentIssueUrl || "N/A") + "\\n\\nDescription:\\n" + $json.description + "\\n\\nImpact:\\n" + $json.impact }}',
        ["approval", "needs-ceo-approval"],
        [640, 300],
    )
    n_tg = telegram_send_node(
        "notify-ceo",
        "Notify CEO Telegram (Approve/Reject)",
        '={{ "CEO APPROVAL REQUIRED\\n\\nGate: " + $("Normalize Approval").first().json.gateName + "\\nCase: " + $("Normalize Approval").first().json.caseId + " (" + $("Normalize Approval").first().json.clientName + ")\\nAction: " + $("Normalize Approval").first().json.actionType + "\\nPriority: " + $("Normalize Approval").first().json.priority + "\\n\\nDescription: " + $("Normalize Approval").first().json.description + "\\n\\nGitHub Issue: " + $("Create Approval GitHub Issue").first().json.html_url }}',
        [880, 300],
        inline_buttons=[
            {"text": "✅ Approve", "additionalFields": {"url": '={{ $execution.resumeUrl + ($execution.resumeUrl.includes("?") ? "&" : "?") + "decision=approved" }}'}},
            {"text": "❌ Reject", "additionalFields": {"url": '={{ $execution.resumeUrl + ($execution.resumeUrl.includes("?") ? "&" : "?") + "decision=rejected" }}'}},
        ],
    )
    n_wa = whatsapp_send_node(
        "notify-ceo-wa",
        "Notify CEO WhatsApp",
        '"CEO APPROVAL REQUIRED\\nGate: " + $("Normalize Approval").first().json.gateName + "\\nCase: " + $("Normalize Approval").first().json.caseId + " (" + $("Normalize Approval").first().json.clientName + ")\\nAction: " + $("Normalize Approval").first().json.actionType + "\\nGitHub: " + $("Create Approval GitHub Issue").first().json.html_url + "\\n\\nPlease tap Approve or Reject in Telegram."',
        [1100, 300],
    )
    n_wait = {
        "parameters": {
            "resume": "webhook",
            "httpMethod": "GET",
            "responseMode": "onReceived",
            "limitWaitTime": True,
            "limitType": "afterTimeInterval",
            "resumeAmount": 48,
            "resumeUnit": "hours",
            "options": {},
        },
        "id": "wait-for-ceo",
        "name": "Wait for CEO Decision",
        "type": "n8n-nodes-base.wait",
        "typeVersion": 1.1,
        "position": [1320, 300],
        "webhookId": deterministic_uuid("wait-approval-queue"),
    }
    n_if_dec = if_string_equals(
        "check-decision",
        "Check Decision",
        '={{ String($json.query?.decision || "").toLowerCase() }}',
        "approved",
        [1540, 300],
    )
    n_gh_ok = github_comment_node(
        "comment-approved",
        "Comment Approved on GitHub Issue",
        '={{ $("Create Approval GitHub Issue").first().json.number }}',
        '={{ "✅ APPROVED by CEO at " + new Date().toISOString() + "\\nGate: " + $("Normalize Approval").first().json.gateName + "\\nProceeding to next stage: " + ($("Normalize Approval").first().json.nextWebhookPath || "none") }}',
        [1760, 180],
    )
    n_gh_close_ok = github_close_issue_node(
        "close-approved-issue",
        "Close Approved GitHub Issue",
        '={{ $("Create Approval GitHub Issue").first().json.number }}',
        [1920, 180],
    )
    n_tg_ok = telegram_send_node(
        "notify-approved-tg",
        "Notify CEO Approved (Telegram)",
        '={{ "✅ Approved: " + $("Normalize Approval").first().json.gateName + " for " + $("Normalize Approval").first().json.caseId + ". Advancing pipeline." }}',
        [2100, 180],
    )
    n_if_next = if_boolean_true(
        "has-next-stage",
        "Has Next Stage?",
        '={{ Boolean($("Normalize Approval").first().json.nextWebhookPath) }}',
        [2300, 180],
    )
    n_next = http_post_internal(
        "dispatch-next-stage",
        "Dispatch Next Stage",
        '={{ "http://127.0.0.1:5678/webhook/" + $("Normalize Approval").first().json.nextWebhookPath }}',
        '={{ JSON.stringify($("Normalize Approval").first().json.nextPayload || {}) }}',
        [2520, 140],
        is_expr_url=True,
    )
    n_gh_no = github_comment_node(
        "comment-rejected",
        "Comment Rejected on GitHub Issue",
        '={{ $("Create Approval GitHub Issue").first().json.number }}',
        '={{ "❌ " + (String($("Wait for CEO Decision").first().json.query?.decision || "").toLowerCase() === "rejected" ? "REJECTED by CEO" : "TIMED OUT (48h)") + " at " + new Date().toISOString() + "\\nGate: " + $("Normalize Approval").first().json.gateName + "\\nPipeline halted." }}',
        [1760, 440],
    )
    n_gh_close_no = github_close_issue_node(
        "close-rejected-issue",
        "Close Rejected GitHub Issue",
        '={{ $("Create Approval GitHub Issue").first().json.number }}',
        [1920, 440],
    )
    n_tg_no = telegram_send_node(
        "notify-rejected-tg",
        "Notify CEO Rejected (Telegram)",
        '={{ "❌ Halted at " + $("Normalize Approval").first().json.gateName + " for " + $("Normalize Approval").first().json.caseId + " (" + (String($("Wait for CEO Decision").first().json.query?.decision || "").toLowerCase() === "rejected" ? "rejected by CEO" : "48h timeout") + ")." }}',
        [2100, 440],
    )
    n_wa_no = whatsapp_send_node(
        "notify-rejected-wa",
        "Notify CEO Rejected (WhatsApp)",
        '"Halted at " + $("Normalize Approval").first().json.gateName + " for case " + $("Normalize Approval").first().json.caseId + "."',
        [2300, 440],
    )

    conns = conn_chain(
        "Approval Webhook Trigger",
        "Normalize Approval",
        "Create Approval GitHub Issue",
        "Notify CEO Telegram (Approve/Reject)",
        "Notify CEO WhatsApp",
        "Wait for CEO Decision",
        "Check Decision",
    )
    conns["Check Decision"] = {
        "main": [
            [{"node": "Comment Approved on GitHub Issue", "type": "main", "index": 0}],
            [{"node": "Comment Rejected on GitHub Issue", "type": "main", "index": 0}],
        ]
    }
    conns["Comment Approved on GitHub Issue"] = {"main": [[{"node": "Close Approved GitHub Issue", "type": "main", "index": 0}]]}
    conns["Close Approved GitHub Issue"] = {"main": [[{"node": "Notify CEO Approved (Telegram)", "type": "main", "index": 0}]]}
    conns["Notify CEO Approved (Telegram)"] = {"main": [[{"node": "Has Next Stage?", "type": "main", "index": 0}]]}
    conns["Has Next Stage?"] = {"main": [[{"node": "Dispatch Next Stage", "type": "main", "index": 0}], []]}
    conns["Comment Rejected on GitHub Issue"] = {"main": [[{"node": "Close Rejected GitHub Issue", "type": "main", "index": 0}]]}
    conns["Close Rejected GitHub Issue"] = {"main": [[{"node": "Notify CEO Rejected (Telegram)", "type": "main", "index": 0}]]}
    conns["Notify CEO Rejected (Telegram)"] = {"main": [[{"node": "Notify CEO Rejected (WhatsApp)", "type": "main", "index": 0}]]}

    save(
        "approvals/approval-queue.json",
        wrap_workflow(
            "approval-queue",
            "CEO Approval Queue",
            "Tracks pending CEO approvals via GitHub Issues + Telegram inline buttons + WhatsApp alerts and auto-closes resolved approval issues",
            [n_trig, n_norm, n_gh, n_tg, n_wa, n_wait, n_if_dec, n_gh_ok, n_gh_close_ok, n_tg_ok, n_if_next, n_next, n_gh_no, n_gh_close_no, n_tg_no, n_wa_no],
            conns,
        ),
    )


# ---------------------------------------------------------------------------
# 2. Emergency Stop Workflow
# ---------------------------------------------------------------------------
def build_emergency_stop(extra_vo_ids=None):
    base_ids = [
        "intake-workflow",
        "research-workflow",
        "strategy-workflow",
        "task-planning-workflow",
        "draft-creation-workflow",
        "qa-workflow",
        "analytics-workflow",
        "reporting-workflow",
        "orchestrator-workflow",
        "approval-queue",
        "free-tier-guardrail",
    ]
    for eid in (extra_vo_ids or []):
        if eid and eid not in base_ids:
            base_ids.append(eid)

    norm_js = """
const raw = $input.first().json.body ?? $input.first().json;
return [{
  json: {
    caseId: raw.caseId || 'GLOBAL',
    reason: raw.reason || 'Manual emergency stop triggered',
    initiatedBy: raw.initiatedBy || 'CEO',
    timestamp: new Date().toISOString()
  }
}];
""".strip()

    allowlist_js = f"""
const ids = {json.dumps(base_ids)};
return ids.map(id => ({{ json: {{ workflowId: id }} }}));
""".strip()

    agg_js = """
const items = $input.all();
const ok = items.filter(i => !i.json.error && !i.json.message).length;
const total = items.length;
const meta = $("Normalize Stop Input").first().json;
return [{ json: { ...meta, deactivatedCount: ok, attemptedCount: total } }];
""".strip()

    n_trig = webhook_node(
        "emergency-webhook",
        "Emergency Stop Webhook",
        "emergency-stop",
        '={{ ({ status: "emergency-stopped", message: "Virtual Office workflows deactivating" }) }}',
        [200, 300],
    )
    n_norm = code_node("normalize-stop", "Normalize Stop Input", norm_js, [420, 300])
    n_list = code_node("build-allowlist", "Build Virtual Office Allowlist", allowlist_js, [640, 300])
    n_deact = {
        "parameters": {
            "method": "POST",
            "url": '={{ "http://127.0.0.1:5678/api/v1/workflows/" + $json.workflowId + "/deactivate" }}',
            "authentication": "genericCredentialType",
            "genericAuthType": "httpHeaderAuth",
            "options": {"timeout": 10000},
        },
        "id": "deactivate-workflow",
        "name": "Deactivate Workflow via n8n API",
        "type": "n8n-nodes-base.httpRequest",
        "typeVersion": 4.2,
        "position": [860, 300],
        "credentials": CREDS["n8n_api"],
        "onError": "continueRegularOutput",
    }
    n_agg = code_node("aggregate-stop", "Aggregate Deactivation Results", agg_js, [1080, 300])
    n_gh = github_create_issue_node(
        "save-emergency-stop",
        "Create GitHub Emergency Issue",
        '={{ "[EMERGENCY STOP] " + $json.caseId + " - " + $json.timestamp }}',
        '={{ "=== EMERGENCY STOP ACTIVATED ===\\n\\nCase Scope: " + $json.caseId + "\\nInitiated By: " + $json.initiatedBy + "\\nReason: " + $json.reason + "\\nTime: " + $json.timestamp + "\\nWorkflows Deactivated: " + $json.deactivatedCount + "/" + $json.attemptedCount }}',
        ["emergency", "stopped"],
        [1300, 300],
    )
    n_tg = telegram_send_node(
        "notify-ceo-emergency",
        "Notify CEO Emergency (Telegram)",
        '={{ "🚨 EMERGENCY STOP ACTIVATED\\n\\nScope: " + $("Aggregate Deactivation Results").first().json.caseId + "\\nBy: " + $("Aggregate Deactivation Results").first().json.initiatedBy + "\\nReason: " + $("Aggregate Deactivation Results").first().json.reason + "\\nDeactivated: " + $("Aggregate Deactivation Results").first().json.deactivatedCount + "/" + $("Aggregate Deactivation Results").first().json.attemptedCount + " workflows\\nIssue: " + $("Create GitHub Emergency Issue").first().json.html_url }}',
        [1520, 300],
    )
    n_wa = whatsapp_send_node(
        "notify-ceo-emergency-wa",
        "Notify CEO Emergency (WhatsApp)",
        '"EMERGENCY STOP ACTIVATED! Scope: " + $("Aggregate Deactivation Results").first().json.caseId + " | Deactivated: " + $("Aggregate Deactivation Results").first().json.deactivatedCount + "/" + $("Aggregate Deactivation Results").first().json.attemptedCount + " | Issue: " + $("Create GitHub Emergency Issue").first().json.html_url',
        [1740, 300],
    )

    conns = conn_chain(
        "Emergency Stop Webhook",
        "Normalize Stop Input",
        "Build Virtual Office Allowlist",
        "Deactivate Workflow via n8n API",
        "Aggregate Deactivation Results",
        "Create GitHub Emergency Issue",
        "Notify CEO Emergency (Telegram)",
        "Notify CEO Emergency (WhatsApp)",
    )
    save(
        "approvals/emergency-stop-workflow.json",
        wrap_workflow(
            "emergency-stop-workflow",
            "Emergency Stop Workflow",
            "Deactivates Virtual Office workflows via n8n API (allowlist-only), logs GitHub emergency issue, and alerts CEO on Telegram & WhatsApp",
            [n_trig, n_norm, n_list, n_deact, n_agg, n_gh, n_tg, n_wa],
            conns,
        ),
    )


# ---------------------------------------------------------------------------
# 3. Intake Workflow (n8n 90% Guardrail) -> Gate 1 -> Research
# ---------------------------------------------------------------------------
def build_intake():
    norm_js = """
const raw = $input.first().json.body ?? $input.first().json;
const ts = new Date().toISOString().slice(0, 10).replace(/-/g, '');
const rnd = Math.floor(100 + Math.random() * 900);
return [{
  json: {
    caseId: raw.caseId || `C-${ts}-${rnd}`,
    clientName: raw.clientName || 'Unnamed Client',
    scope: raw.scope || 'General marketing & automation',
    timeline: raw.timeline || 'TBD',
    budget: raw.budget || 'TBD',
    contact: raw.contact || 'Not provided',
    serviceType: raw.serviceType || 'Marketing + AI Automation',
    mediaNeeded: Boolean(raw.mediaNeeded),
    mediaBrief: raw.mediaBrief || '',
    deliverToClient: Boolean(raw.deliverToClient),
    clientWhatsApp: raw.clientWhatsApp || '',
    source: raw.source || 'webhook',
  }
}];
""".strip()

    n_trig = webhook_node(
        "intake-webhook",
        "Intake Webhook",
        "client-intake",
        '={{ ({ status: "received", caseId: $json.body?.caseId || $json.caseId || "auto", message: "Intake received, checking free-tier guardrail and queuing Gate 1" }) }}',
        [200, 300],
    )
    n_norm = code_node("normalize-intake", "Normalize Input", norm_js, [420, 300])
    n_guard = http_post_internal(
        "check-n8n-guardrail",
        "Check n8n Free-Tier Limit",
        "free-tier-check",
        '={{ JSON.stringify({ action: "check", resource: "n8n", amount: 0, caseId: $("Normalize Input").first().json.caseId }) }}',
        [640, 300],
        continue_on_fail=True,
    )
    n_if_ok = if_boolean_true(
        "within-free-tier-if",
        "Within Free Tier?",
        '={{ $json.allowed !== false }}',
        [860, 300],
    )
    n_gh = github_create_issue_node(
        "create-github-case",
        "Create GitHub Case",
        '={{ "New Client Case: " + $("Normalize Input").first().json.caseId + " - " + $("Normalize Input").first().json.clientName }}',
        '={{ "=== Client Case Created ===\\n\\nCase ID: " + $("Normalize Input").first().json.caseId + "\\nClient: " + $("Normalize Input").first().json.clientName + "\\nService Track: " + $("Normalize Input").first().json.serviceType + "\\nScope: " + $("Normalize Input").first().json.scope + "\\nTimeline: " + $("Normalize Input").first().json.timeline + "\\nBudget: " + $("Normalize Input").first().json.budget + "\\nContact: " + $("Normalize Input").first().json.contact + "\\nMedia Needed (Google Flow): " + ($("Normalize Input").first().json.mediaNeeded ? "Yes — " + ($("Normalize Input").first().json.mediaBrief || "Brief TBD") : "No") + "\\nSource: " + $("Normalize Input").first().json.source + "\\n\\nStatus: Awaiting CEO Gate 1 (Budget & Scope) approval before Research starts." }}',
        ["client-intake", "needs-ceo-approval"],
        [1100, 200],
    )
    n_gate1 = http_post_internal(
        "dispatch-gate1-approval",
        "Request CEO Gate 1 Approval",
        "approval-request",
        '={{ JSON.stringify({ caseId: $("Normalize Input").first().json.caseId, clientName: $("Normalize Input").first().json.clientName, gateName: "Gate 1: Budget & Scope", actionType: "approve-case-intake", priority: "high", requestedBy: "Client Intake Workflow", description: "Budget: " + $("Normalize Input").first().json.budget + " | Timeline: " + $("Normalize Input").first().json.timeline + " | Scope: " + $("Normalize Input").first().json.scope, impact: "Approving starts AI Research -> AI Strategy pipeline.", parentIssueNumber: $("Create GitHub Case").first().json.number, parentIssueUrl: $("Create GitHub Case").first().json.html_url, nextWebhookPath: "research-request", nextPayload: { researchId: "R-" + $("Normalize Input").first().json.caseId, caseId: $("Normalize Input").first().json.caseId, clientName: $("Normalize Input").first().json.clientName, focusArea: $("Normalize Input").first().json.serviceType, researchScope: $("Normalize Input").first().json.scope, budget: $("Normalize Input").first().json.budget, timeline: $("Normalize Input").first().json.timeline, contact: $("Normalize Input").first().json.contact, deliverToClient: $("Normalize Input").first().json.deliverToClient, clientWhatsApp: $("Normalize Input").first().json.clientWhatsApp, mediaNeeded: $("Normalize Input").first().json.mediaNeeded, mediaBrief: $("Normalize Input").first().json.mediaBrief, parentIssueNumber: $("Create GitHub Case").first().json.number, parentIssueUrl: $("Create GitHub Case").first().json.html_url } }) }}',
        [1340, 200],
    )
    n_paused_tg = telegram_send_node(
        "notify-intake-paused",
        "Notify CEO Intake Paused (Telegram)",
        '={{ "⛔ Case " + $("Normalize Input").first().json.caseId + " paused at Intake: n8n daily free-tier 90% threshold reached (" + ($("Check n8n Free-Tier Limit").first().json.n8nExecutionsToday || "450+") + "/500)." }}',
        [1100, 420],
    )

    conns = conn_chain("Intake Webhook", "Normalize Input", "Check n8n Free-Tier Limit", "Within Free Tier?")
    conns["Within Free Tier?"] = {
        "main": [
            [{"node": "Create GitHub Case", "type": "main", "index": 0}],
            [{"node": "Notify CEO Intake Paused (Telegram)", "type": "main", "index": 0}],
        ]
    }
    conns["Create GitHub Case"] = {"main": [[{"node": "Request CEO Gate 1 Approval", "type": "main", "index": 0}]]}

    save(
        "marketing/intake-workflow.json",
        wrap_workflow(
            "intake-workflow",
            "Client Intake Workflow",
            "Checks n8n 90% free-tier cap, creates GitHub client case, and pauses at CEO Gate 1 before AI Research",
            [n_trig, n_norm, n_guard, n_if_ok, n_gh, n_gate1, n_paused_tg],
            conns,
        ),
    )


# ---------------------------------------------------------------------------
# 4. Research Workflow (Research Analyst + AI/ML Manager Agent) -> Strategy
# ---------------------------------------------------------------------------
def build_research():
    norm_js = """
const raw = $input.first().json.body ?? $input.first().json;
const caseId = raw.caseId || 'C-UNKNOWN';
return [{
  json: {
    researchId: raw.researchId || `R-${caseId}`,
    caseId,
    clientName: raw.clientName || 'Unnamed Client',
    focusArea: raw.focusArea || 'Marketing & AI Automation',
    researchScope: raw.researchScope || raw.scope || 'Market analysis & tool benchmarking',
    budget: raw.budget || 'TBD',
    timeline: raw.timeline || 'TBD',
    contact: raw.contact || 'Not provided',
    deliverToClient: Boolean(raw.deliverToClient),
    clientWhatsApp: raw.clientWhatsApp || '',
    mediaNeeded: Boolean(raw.mediaNeeded),
    mediaBrief: raw.mediaBrief || '',
    parentIssueNumber: raw.parentIssueNumber || null,
    parentIssueUrl: raw.parentIssueUrl || '',
  }
}];
""".strip()

    prompt_expr = (
        '=You are the Research Analyst & AI/ML Manager for Virtual Office (marketing, AI, and automation agency). '
        'Analyze this client case and return ONLY valid JSON with no markdown fences and no extra prose:\n'
        '{"marketOverview":"2-3 sentences","competitors":["comp1","comp2","comp3"],'
        '"targetAudience":"1-2 sentences","recommendedFreeTools":["tool1","tool2","tool3"],'
        '"opportunities":["opp1","opp2","opp3"],"risks":["risk1","risk2"],"recommendedFocus":"1-2 sentences"}\n\n'
        'CASE:\nClient: {{ $json.clientName }}\nService Track: {{ $json.focusArea }}\n'
        'Scope: {{ $json.researchScope }}\nBudget: {{ $json.budget }}\nTimeline: {{ $json.timeline }}'
    )

    parse_js = f"""
{EXTRACT_JSON_JS}
const inp = $("Normalize Input").first().json;
const fallback = {{
  marketOverview: `Market assessment for ${{inp.clientName}} in ${{inp.focusArea}} within ${{inp.budget}} over ${{inp.timeline}}.`,
  competitors: ['Regional direct agencies', 'In-house client marketing teams', 'Low-cost freelancer platforms'],
  targetAudience: 'Decision makers and procurement leads aligned with the client scope.',
  recommendedFreeTools: ['n8n Self-Hosted (OCI Free)', 'GitHub Issues & Actions', 'OpenRouter Free Models + Google Flow'],
  opportunities: ['Automated lead capture & follow-up', 'AI-assisted bilingual or targeted content', 'Zero-cost reporting telemetry'],
  risks: ['Scope creep vs fixed budget', 'Compliance / unverified marketing claims'],
  recommendedFocus: `Focus on high-ROI execution of: ${{inp.researchScope}}`
}};
const {{ parsed, aiStatus }} = extractJson($input.first().json.text, fallback);
const md = [
  `=== Research Findings (AI Status: ${{aiStatus.toUpperCase()}}) ===`,
  `Research ID: ${{inp.researchId}} | Case: ${{inp.caseId}} | Client: ${{inp.clientName}}`,
  `Parent Case: ${{inp.parentIssueUrl || 'N/A'}}`,
  '',
  '## Market Overview',
  String(parsed.marketOverview || fallback.marketOverview),
  '',
  '## Target Audience',
  String(parsed.targetAudience || fallback.targetAudience),
  '',
  '## Competitor Landscape',
  ...(Array.isArray(parsed.competitors) ? parsed.competitors : fallback.competitors).map(c => `- ${{c}}`),
  '',
  '## Recommended Free/Low-Cost Tools',
  ...(Array.isArray(parsed.recommendedFreeTools) ? parsed.recommendedFreeTools : fallback.recommendedFreeTools).map(t => `- ${{t}}`),
  '',
  '## Key Opportunities',
  ...(Array.isArray(parsed.opportunities) ? parsed.opportunities : fallback.opportunities).map(o => `- ${{o}}`),
  '',
  '## Key Risks',
  ...(Array.isArray(parsed.risks) ? parsed.risks : fallback.risks).map(r => `- ${{r}}`),
  '',
  '## Recommended Focus',
  String(parsed.recommendedFocus || fallback.recommendedFocus),
].join('\\n');

return [{{
  json: {{
    ...inp,
    aiStatus,
    researchFindings: parsed,
    researchMarkdown: md,
    researchSummary: String(parsed.recommendedFocus || fallback.recommendedFocus),
  }}
}}];
""".strip()

    n_trig = webhook_node(
        "research-webhook",
        "Research Webhook",
        "research-request",
        '={{ ({ status: "received", researchId: $json.body?.researchId || $json.researchId || "auto", message: "AI Research started" }) }}',
        [200, 300],
    )
    n_norm = code_node("normalize-research", "Normalize Input", norm_js, [420, 300])
    n_llm_model = openrouter_model_node("research-model", "OpenRouter Research Model", [640, 520], max_tokens=2000, temperature=0.3)
    n_llm = chain_llm_node("ai-research-agent", "AI Research Agent", prompt_expr, [640, 300])
    n_parse = code_node("parse-research", "Parse Research AI Output", parse_js, [880, 300])
    n_gh = github_create_issue_node(
        "create-github-research",
        "Create GitHub Research",
        '={{ "Research: " + $json.researchId + " (" + $json.clientName + ")" }}',
        '={{ $json.researchMarkdown }}',
        ["research", "in-progress"],
        [1100, 300],
    )
    n_tg = telegram_send_node(
        "notify-ceo-research",
        "Notify CEO Research (Telegram)",
        '={{ "🔍 AI Research (" + $("Parse Research AI Output").first().json.aiStatus.toUpperCase() + ") completed for " + $("Parse Research AI Output").first().json.caseId + " (" + $("Parse Research AI Output").first().json.clientName + ").\\nFocus: " + $("Parse Research AI Output").first().json.researchSummary + "\\nIssue: " + $("Create GitHub Research").first().json.html_url }}',
        [1320, 300],
    )
    n_wa = whatsapp_send_node(
        "notify-ceo-research-wa",
        "Notify CEO Research (WhatsApp)",
        '"AI Research (" + $("Parse Research AI Output").first().json.aiStatus.toUpperCase() + ") completed for case " + $("Parse Research AI Output").first().json.caseId + ". Dispatching to Strategy."',
        [1540, 300],
    )
    n_next = http_post_internal(
        "dispatch-to-strategy",
        "Dispatch to Strategy Team",
        "strategy-request",
        '={{ JSON.stringify({ strategyId: "S-" + $("Parse Research AI Output").first().json.caseId, caseId: $("Parse Research AI Output").first().json.caseId, clientName: $("Parse Research AI Output").first().json.clientName, approach: $("Parse Research AI Output").first().json.focusArea, objectives: $("Parse Research AI Output").first().json.researchScope, researchFindings: $("Parse Research AI Output").first().json.researchFindings, researchSummary: $("Parse Research AI Output").first().json.researchSummary, budget: $("Parse Research AI Output").first().json.budget, timeline: $("Parse Research AI Output").first().json.timeline, contact: $("Parse Research AI Output").first().json.contact, deliverToClient: $("Parse Research AI Output").first().json.deliverToClient, clientWhatsApp: $("Parse Research AI Output").first().json.clientWhatsApp, mediaNeeded: $("Parse Research AI Output").first().json.mediaNeeded, mediaBrief: $("Parse Research AI Output").first().json.mediaBrief, parentIssueNumber: $("Parse Research AI Output").first().json.parentIssueNumber, parentIssueUrl: $("Parse Research AI Output").first().json.parentIssueUrl }) }}',
        [1760, 300],
    )

    conns = conn_chain(
        "Research Webhook",
        "Normalize Input",
        "AI Research Agent",
        "Parse Research AI Output",
        "Create GitHub Research",
        "Notify CEO Research (Telegram)",
        "Notify CEO Research (WhatsApp)",
        "Dispatch to Strategy Team",
    )
    conns["OpenRouter Research Model"] = {"ai_languageModel": [[{"node": "AI Research Agent", "type": "ai_languageModel", "index": 0}]]}

    save(
        "research/research-workflow.json",
        wrap_workflow(
            "research-workflow",
            "Research Workflow",
            "AI Research Analyst & AI/ML Manager agent logs market & tool assessment to GitHub and dispatches to Strategy",
            [n_trig, n_norm, n_llm_model, n_llm, n_parse, n_gh, n_tg, n_wa, n_next],
            conns,
        ),
    )


# ---------------------------------------------------------------------------
# 5. Strategy Workflow (Marketing Manager Agent) -> Gate 2 -> Task Planning
# ---------------------------------------------------------------------------
def build_strategy():
    norm_js = """
const raw = $input.first().json.body ?? $input.first().json;
const caseId = raw.caseId || 'C-UNKNOWN';
return [{
  json: {
    strategyId: raw.strategyId || `S-${caseId}`,
    caseId,
    clientName: raw.clientName || 'Unnamed Client',
    approach: raw.approach || 'Integrated marketing & automation strategy',
    objectives: raw.objectives || 'Deliver agreed scope on time',
    researchSummary: raw.researchSummary || '',
    researchFindings: typeof raw.researchFindings === 'object' ? JSON.stringify(raw.researchFindings) : (raw.researchFindings || '{}'),
    budget: raw.budget || 'TBD',
    timeline: raw.timeline || 'TBD',
    contact: raw.contact || 'Not provided',
    deliverToClient: Boolean(raw.deliverToClient),
    clientWhatsApp: raw.clientWhatsApp || '',
    mediaNeeded: Boolean(raw.mediaNeeded),
    mediaBrief: raw.mediaBrief || '',
    parentIssueNumber: raw.parentIssueNumber || null,
    parentIssueUrl: raw.parentIssueUrl || '',
  }
}];
""".strip()

    prompt_expr = (
        '=You are the Marketing Manager for Virtual Office. Using the research findings below, build an actionable strategy. '
        'Return ONLY valid JSON with no markdown fences and no extra prose:\n'
        '{"approach":"2 sentences","objectives":["obj1","obj2","obj3"],'
        '"channels":["ch1","ch2","ch3"],"kpis":["kpi1","kpi2","kpi3","kpi4"],'
        '"milestones":["m1","m2","m3"],"budgetAllocation":"1-2 sentences","executiveSummary":"2 concise sentences"}\n\n'
        'CASE:\nClient: {{ $json.clientName }}\nScope: {{ $json.objectives }}\n'
        'Budget: {{ $json.budget }}\nTimeline: {{ $json.timeline }}\nResearch Summary: {{ $json.researchSummary }}\n'
        'Research JSON: {{ $json.researchFindings }}'
    )

    parse_js = f"""
{EXTRACT_JSON_JS}
const inp = $("Normalize Input").first().json;
const fallback = {{
  approach: `Phased execution of ${{inp.approach}} tailored for ${{inp.clientName}}.`,
  objectives: [inp.objectives, 'Establish measurable KPI tracking', 'Maintain 100% CEO compliance gates'],
  channels: ['LinkedIn B2B Outreach', 'Email Nurture Automation', 'Targeted Content Assets'],
  kpis: ['Qualified Leads', 'Reply / Conversion Rate', 'Cost per Lead ($0 infra)', 'Delivery SLA'],
  milestones: ['Week 1: Strategy & Assets', 'Week 2: Launch & QA', 'Week 3: Analytics & Optimization'],
  budgetAllocation: `Allocate within approved budget (${{inp.budget}}) prioritizing high-intent outreach.`,
  executiveSummary: `Strategy for ${{inp.clientName}}: ${{inp.approach}} targeting ${{inp.objectives}} within ${{inp.timeline}}.`
}};
const {{ parsed, aiStatus }} = extractJson($input.first().json.text, fallback);
const objs = Array.isArray(parsed.objectives) ? parsed.objectives : fallback.objectives;
const kpis = Array.isArray(parsed.kpis) ? parsed.kpis : fallback.kpis;
const channels = Array.isArray(parsed.channels) ? parsed.channels : fallback.channels;
const milestones = Array.isArray(parsed.milestones) ? parsed.milestones : fallback.milestones;
const execSum = String(parsed.executiveSummary || fallback.executiveSummary);

const md = [
  `=== Strategy Document (AI Status: ${{aiStatus.toUpperCase()}}) ===`,
  `Strategy ID: ${{inp.strategyId}} | Case: ${{inp.caseId}} | Client: ${{inp.clientName}}`,
  `Budget: ${{inp.budget}} | Timeline: ${{inp.timeline}}`,
  '',
  '## Executive Summary',
  execSum,
  '',
  '## Strategic Approach',
  String(parsed.approach || fallback.approach),
  '',
  '## Objectives',
  ...objs.map(o => `- ${{o}}`),
  '',
  '## Channels',
  ...channels.map(c => `- ${{c}}`),
  '',
  '## Target KPIs',
  ...kpis.map(k => `- ${{k}}`),
  '',
  '## Milestones',
  ...milestones.map(m => `- ${{m}}`),
  '',
  '## Budget Allocation',
  String(parsed.budgetAllocation || fallback.budgetAllocation),
  '',
  'Status: AWAITING CEO GATE 2 APPROVAL before Task Planning begins.',
].join('\\n');

return [{{
  json: {{
    ...inp,
    aiStatus,
    strategyDoc: parsed,
    strategyMarkdown: md,
    executiveSummary: execSum,
    objectivesText: objs.join('; '),
    kpisList: kpis,
    channelsList: channels,
  }}
}}];
""".strip()

    n_trig = webhook_node(
        "strategy-webhook",
        "Strategy Webhook",
        "strategy-request",
        '={{ ({ status: "received", strategyId: $json.body?.strategyId || $json.strategyId || "auto", message: "AI Strategy generation started" }) }}',
        [200, 300],
    )
    n_norm = code_node("normalize-strategy", "Normalize Input", norm_js, [420, 300])
    n_llm_model = openrouter_model_node("strategy-model", "OpenRouter Strategy Model", [640, 520], max_tokens=2000, temperature=0.4)
    n_llm = chain_llm_node("ai-strategy-agent", "AI Strategy Agent", prompt_expr, [640, 300])
    n_parse = code_node("parse-strategy", "Parse Strategy AI Output", parse_js, [880, 300])
    n_gh = github_create_issue_node(
        "create-github-strategy",
        "Create GitHub Strategy",
        '={{ "Strategy: " + $json.strategyId + " (" + $json.clientName + ") - Pending CEO Approval" }}',
        '={{ $json.strategyMarkdown }}',
        ["strategy", "needs-ceo-approval"],
        [1100, 300],
    )
    n_gate2 = http_post_internal(
        "dispatch-gate2-approval",
        "Request CEO Gate 2 Approval",
        "approval-request",
        '={{ JSON.stringify({ caseId: $("Parse Strategy AI Output").first().json.caseId, clientName: $("Parse Strategy AI Output").first().json.clientName, gateName: "Gate 2: Strategy Approval", actionType: "approve-strategy", priority: "high", requestedBy: "Marketing Manager AI (" + $("Parse Strategy AI Output").first().json.aiStatus.toUpperCase() + ")", description: $("Parse Strategy AI Output").first().json.executiveSummary, impact: "Approving triggers AI Task Planning -> AI Draft -> AI QA -> AI Analytics -> Final Report.", parentIssueNumber: $("Create GitHub Strategy").first().json.number, parentIssueUrl: $("Create GitHub Strategy").first().json.html_url, nextWebhookPath: "task-planning-request", nextPayload: { taskPlanId: "TP-" + $("Parse Strategy AI Output").first().json.caseId, caseId: $("Parse Strategy AI Output").first().json.caseId, clientName: $("Parse Strategy AI Output").first().json.clientName, strategyId: $("Parse Strategy AI Output").first().json.strategyId, strategySummary: $("Parse Strategy AI Output").first().json.executiveSummary, objectives: $("Parse Strategy AI Output").first().json.objectivesText, channels: $("Parse Strategy AI Output").first().json.channelsList, kpis: $("Parse Strategy AI Output").first().json.kpisList, budget: $("Parse Strategy AI Output").first().json.budget, timeline: $("Parse Strategy AI Output").first().json.timeline, contact: $("Parse Strategy AI Output").first().json.contact, deliverToClient: $("Parse Strategy AI Output").first().json.deliverToClient, clientWhatsApp: $("Parse Strategy AI Output").first().json.clientWhatsApp, mediaNeeded: $("Parse Strategy AI Output").first().json.mediaNeeded, mediaBrief: $("Parse Strategy AI Output").first().json.mediaBrief, parentIssueNumber: $("Parse Strategy AI Output").first().json.parentIssueNumber, parentIssueUrl: $("Parse Strategy AI Output").first().json.parentIssueUrl } }) }}',
        [1340, 300],
    )

    conns = conn_chain(
        "Strategy Webhook",
        "Normalize Input",
        "AI Strategy Agent",
        "Parse Strategy AI Output",
        "Create GitHub Strategy",
        "Request CEO Gate 2 Approval",
    )
    conns["OpenRouter Strategy Model"] = {"ai_languageModel": [[{"node": "AI Strategy Agent", "type": "ai_languageModel", "index": 0}]]}

    save(
        "automation/strategy-workflow.json",
        wrap_workflow(
            "strategy-workflow",
            "Strategy Workflow",
            "AI Marketing Manager creates strategy document on GitHub and pauses at CEO Gate 2",
            [n_trig, n_norm, n_llm_model, n_llm, n_parse, n_gh, n_gate2],
            conns,
        ),
    )


# ---------------------------------------------------------------------------
# 6. Task Planning Workflow (Automation Manager Agent) -> Draft Creation
# ---------------------------------------------------------------------------
def build_task_planning():
    norm_js = """
const raw = $input.first().json.body ?? $input.first().json;
const caseId = raw.caseId || 'C-UNKNOWN';
return [{
  json: {
    taskPlanId: raw.taskPlanId || `TP-${caseId}`,
    caseId,
    clientName: raw.clientName || 'Unnamed Client',
    strategyId: raw.strategyId || `S-${caseId}`,
    strategySummary: raw.strategySummary || '',
    objectives: raw.objectives || 'Execute approved strategy',
    channels: Array.isArray(raw.channels) ? raw.channels.join(', ') : (raw.channels || 'Primary digital channels'),
    kpis: Array.isArray(raw.kpis) ? raw.kpis : ['Lead volume', 'Conversion rate'],
    timeline: raw.timeline || 'TBD',
    contact: raw.contact || 'Not provided',
    deliverToClient: Boolean(raw.deliverToClient),
    clientWhatsApp: raw.clientWhatsApp || '',
    mediaNeeded: Boolean(raw.mediaNeeded),
    mediaBrief: raw.mediaBrief || '',
    parentIssueNumber: raw.parentIssueNumber || null,
    parentIssueUrl: raw.parentIssueUrl || '',
  }
}];
""".strip()

    prompt_expr = (
        '=You are the Automation/Operations Manager for Virtual Office. Break the approved strategy into an execution task plan. '
        'Return ONLY valid JSON with no markdown fences and no extra prose:\n'
        '{"tasks":[{"id":"T1","title":"...","owner":"content-specialist|automation-manager|ai-ml-manager|analytics-specialist","deliverable":"...","eta":"..."}],'
        '"assignees":["content-specialist","ai-ml-manager","analytics-specialist"],'
        '"automationHooks":["hook1","hook2"],"dependencies":["dep1"],"executionSummary":"1-2 sentences"}\n\n'
        'APPROVED STRATEGY:\nClient: {{ $json.clientName }}\nStrategy Summary: {{ $json.strategySummary }}\n'
        'Objectives: {{ $json.objectives }}\nChannels: {{ $json.channels }}\nTimeline: {{ $json.timeline }}\nMedia Needed: {{ $json.mediaNeeded }}'
    )

    parse_js = f"""
{EXTRACT_JSON_JS}
const inp = $("Normalize Input").first().json;
const fallback = {{
  tasks: [
    {{ id: 'T1', title: 'Draft campaign copy and automation spec', owner: 'content-specialist', deliverable: 'Campaign copy package', eta: 'Day 2' }},
    {{ id: 'T2', title: 'Prepare Google Flow visual assets spec', owner: 'content-specialist', deliverable: 'Flow media spec JSON', eta: 'Day 3' }},
    {{ id: 'T3', title: 'Compliance & QA verification', owner: 'ai-ml-manager', deliverable: 'QA scorecard', eta: 'Day 4' }},
    {{ id: 'T4', title: 'KPI instrumentation & final report', owner: 'analytics-specialist', deliverable: 'Analytics baseline', eta: 'Day 5' }},
  ],
  assignees: ['content-specialist', 'automation-manager', 'ai-ml-manager', 'analytics-specialist'],
  automationHooks: ['n8n Intake -> Gate 1/2/3 webhooks', 'GitHub Issues audit trail'],
  dependencies: ['CEO Gate 2 approved', 'Client assets confirmed'],
  executionSummary: `4-task execution plan for ${{inp.clientName}} across ${{inp.channels}}.`
}};
const {{ parsed, aiStatus }} = extractJson($input.first().json.text, fallback);
const tasks = Array.isArray(parsed.tasks) && parsed.tasks.length ? parsed.tasks : fallback.tasks;
const assignees = Array.isArray(parsed.assignees) ? parsed.assignees : fallback.assignees;
const hooks = Array.isArray(parsed.automationHooks) ? parsed.automationHooks : fallback.automationHooks;
const deps = Array.isArray(parsed.dependencies) ? parsed.dependencies : fallback.dependencies;
const execSum = String(parsed.executionSummary || fallback.executionSummary);

const md = [
  `=== Task Plan (AI Status: ${{aiStatus.toUpperCase()}}) ===`,
  `Plan ID: ${{inp.taskPlanId}} | Case: ${{inp.caseId}} | Client: ${{inp.clientName}}`,
  `Strategy: ${{inp.strategyId}} | Timeline: ${{inp.timeline}}`,
  '',
  '## Execution Summary',
  execSum,
  '',
  '## Task Breakdown',
  ...tasks.map(t => `- [ ] **${{t.id || 'T'}}: ${{t.title}}** — Owner: \\`${{t.owner}}\\` | Deliverable: ${{t.deliverable}} | ETA: ${{t.eta}}`),
  '',
  '## Automation Hooks',
  ...hooks.map(h => `- ${{h}}`),
  '',
  '## Dependencies',
  ...deps.map(d => `- ${{d}}`),
  '',
  'Next step: AI Content Specialist Draft Creation',
].join('\\n');

return [{{
  json: {{
    ...inp,
    aiStatus,
    tasks,
    assignees,
    executionSummary: execSum,
    taskPlanMarkdown: md,
  }}
}}];
""".strip()

    n_trig = webhook_node(
        "task-planning-webhook",
        "Task Planning Webhook",
        "task-planning-request",
        '={{ ({ status: "received", taskPlanId: $json.body?.taskPlanId || $json.taskPlanId || "auto", message: "AI Task Planning started" }) }}',
        [200, 300],
    )
    n_norm = code_node("normalize-tp", "Normalize Input", norm_js, [420, 300])
    n_llm_model = openrouter_model_node("tp-model", "OpenRouter Task Plan Model", [640, 520], max_tokens=2000, temperature=0.3)
    n_llm = chain_llm_node("ai-tp-agent", "AI Task Planning Agent", prompt_expr, [640, 300])
    n_parse = code_node("parse-tp", "Parse Task Plan AI Output", parse_js, [880, 300])
    n_gh = github_create_issue_node(
        "create-github-taskplan",
        "Create GitHub Task Plan",
        '={{ "Task Plan: " + $json.taskPlanId + " (" + $json.clientName + ")" }}',
        '={{ $json.taskPlanMarkdown }}',
        ["task-plan", "in-progress"],
        [1100, 300],
    )
    n_tg = telegram_send_node(
        "notify-ceo-taskplan",
        "Notify CEO Task Plan (Telegram)",
        '={{ "📋 AI Task Plan (" + $("Parse Task Plan AI Output").first().json.aiStatus.toUpperCase() + ") created for " + $("Parse Task Plan AI Output").first().json.caseId + " (" + $("Parse Task Plan AI Output").first().json.clientName + ").\\n" + $("Parse Task Plan AI Output").first().json.executionSummary + "\\nIssue: " + $("Create GitHub Task Plan").first().json.html_url }}',
        [1320, 300],
    )
    n_wa = whatsapp_send_node(
        "notify-ceo-taskplan-wa",
        "Notify CEO Task Plan (WhatsApp)",
        '"AI Task Plan created for case " + $("Parse Task Plan AI Output").first().json.caseId + ". Dispatching to Draft Creation."',
        [1540, 300],
    )
    n_next = http_post_internal(
        "dispatch-to-draft",
        "Dispatch to Draft Creation",
        "draft-request",
        '={{ JSON.stringify({ draftId: "D-" + $("Parse Task Plan AI Output").first().json.caseId, caseId: $("Parse Task Plan AI Output").first().json.caseId, clientName: $("Parse Task Plan AI Output").first().json.clientName, strategySummary: $("Parse Task Plan AI Output").first().json.strategySummary, executionSummary: $("Parse Task Plan AI Output").first().json.executionSummary, tasks: $("Parse Task Plan AI Output").first().json.tasks, kpis: $("Parse Task Plan AI Output").first().json.kpis, contact: $("Parse Task Plan AI Output").first().json.contact, deliverToClient: $("Parse Task Plan AI Output").first().json.deliverToClient, clientWhatsApp: $("Parse Task Plan AI Output").first().json.clientWhatsApp, mediaNeeded: $("Parse Task Plan AI Output").first().json.mediaNeeded, mediaBrief: $("Parse Task Plan AI Output").first().json.mediaBrief, parentIssueNumber: $("Parse Task Plan AI Output").first().json.parentIssueNumber, parentIssueUrl: $("Parse Task Plan AI Output").first().json.parentIssueUrl }) }}',
        [1760, 300],
    )

    conns = conn_chain(
        "Task Planning Webhook",
        "Normalize Input",
        "AI Task Planning Agent",
        "Parse Task Plan AI Output",
        "Create GitHub Task Plan",
        "Notify CEO Task Plan (Telegram)",
        "Notify CEO Task Plan (WhatsApp)",
        "Dispatch to Draft Creation",
    )
    conns["OpenRouter Task Plan Model"] = {"ai_languageModel": [[{"node": "AI Task Planning Agent", "type": "ai_languageModel", "index": 0}]]}

    save(
        "automation/task-planning-workflow.json",
        wrap_workflow(
            "task-planning-workflow",
            "Task Planning Workflow",
            "AI Automation Manager breaks approved strategy into tasks on GitHub and dispatches to Draft Creation",
            [n_trig, n_norm, n_llm_model, n_llm, n_parse, n_gh, n_tg, n_wa, n_next],
            conns,
        ),
    )


# ---------------------------------------------------------------------------
# 7. Draft Creation Workflow (Content Specialist Agent + Google Flow Guardrail) -> QA
# ---------------------------------------------------------------------------
def build_draft_creation():
    norm_js = """
const raw = $input.first().json.body ?? $input.first().json;
const caseId = raw.caseId || 'C-UNKNOWN';
return [{
  json: {
    draftId: raw.draftId || `D-${caseId}`,
    caseId,
    clientName: raw.clientName || 'Unnamed Client',
    strategySummary: raw.strategySummary || 'Integrated marketing & automation deliverables',
    executionSummary: raw.executionSummary || 'Campaign & automation draft package',
    kpis: Array.isArray(raw.kpis) ? raw.kpis : ['Lead volume', 'Conversion rate'],
    contact: raw.contact || 'Not provided',
    deliverToClient: Boolean(raw.deliverToClient),
    clientWhatsApp: raw.clientWhatsApp || '',
    mediaNeeded: Boolean(raw.mediaNeeded),
    mediaBrief: raw.mediaBrief || 'None',
    revisionCount: Number(raw.revisionCount || 0),
    qaFeedback: String(raw.qaFeedback || ''),
    parentIssueNumber: raw.parentIssueNumber || null,
    parentIssueUrl: raw.parentIssueUrl || '',
  }
}];
""".strip()

    prompt_expr = (
        '=You are the Content Specialist for Virtual Office. Write the client deliverable draft package and (if mediaNeeded is true) a Google Flow media specification compatible with flow-mcp. '
        'IMPORTANT rules: Include an honest AI-assisted disclosure note, avoid unsubstantiated guarantees like "100% guaranteed", and for flowMediaSpec use 0-credit "image" scenes ("Nano Banana Pro") unless video is explicitly requested; keep total estimatedCredits <= 15. '
        'Return ONLY valid JSON with no markdown fences:\n'
        '{"contentType":"...","headline":"...","deliverableCopy":"200-350 word ready-to-use copy","callToAction":"...",'
        '"aiDisclosure":"AI-assisted draft prepared for human QA & CEO review.",'
        '"flowMediaSpec":{"needed":true,"mode":"image","estimatedCredits":0,"scenes":[{"prompt":"detailed visual prompt","type":"image","model":"Nano Banana Pro","aspect_ratio":"16:9","max_credits":0}]}}\n\n'
        'INPUT:\nClient: {{ $json.clientName }}\nStrategy: {{ $json.strategySummary }}\n'
        'Task Plan: {{ $json.executionSummary }}\nMedia Needed: {{ $json.mediaNeeded }}\nMedia Brief: {{ $json.mediaBrief }}\n'
        'Revision Attempt: {{ $json.revisionCount }}\nPrevious QA Feedback to Fix (if any): {{ $json.qaFeedback || "None" }}'
    )

    parse_js = f"""
{EXTRACT_JSON_JS}
const inp = $("Normalize Input").first().json;
const fallback = {{
  contentType: 'B2B Campaign & Automation Copy Package',
  headline: `${{inp.clientName}} — Automated Growth & Lead Generation Draft`,
  deliverableCopy: `Draft deliverables prepared for ${{inp.clientName}} aligned with: ${{inp.strategySummary}}. Focuses on clear value propositions, structured outreach sequences, and measurable KPI tracking without unverified performance claims.`,
  callToAction: 'Schedule a strategy alignment call to finalize launch parameters.',
  aiDisclosure: 'AI-assisted draft prepared by Virtual Office Content Specialist for QA & CEO review.',
  flowMediaSpec: {{
    needed: inp.mediaNeeded,
    mode: 'image',
    estimatedCredits: 0,
    scenes: inp.mediaNeeded ? [{{
      prompt: `Clean industrial B2B showcase graphic for ${{inp.clientName}}: ${{inp.mediaBrief || 'modern product showcase'}}, crisp studio lighting, neutral slate background, zero text overlay`,
      type: 'image',
      model: 'Nano Banana Pro',
      aspect_ratio: '16:9',
      max_credits: 0
    }}] : []
  }}
}};
const {{ parsed, aiStatus }} = extractJson($input.first().json.text, fallback);
const spec = parsed.flowMediaSpec && typeof parsed.flowMediaSpec === 'object' ? parsed.flowMediaSpec : fallback.flowMediaSpec;
const scenes = Array.isArray(spec.scenes) ? spec.scenes : fallback.flowMediaSpec.scenes;
const mediaNeeded = Boolean(inp.mediaNeeded || spec.needed);
const requestedCredits = mediaNeeded ? Math.max(0, Number(spec.estimatedCredits || 0)) : 0;

return [{{
  json: {{
    ...inp,
    aiStatus,
    contentType: String(parsed.contentType || fallback.contentType),
    headline: String(parsed.headline || fallback.headline),
    deliverableCopy: String(parsed.deliverableCopy || fallback.deliverableCopy),
    callToAction: String(parsed.callToAction || fallback.callToAction),
    aiDisclosure: String(parsed.aiDisclosure || fallback.aiDisclosure),
    mediaNeeded,
    flowMediaSpec: {{
      needed: mediaNeeded,
      mode: spec.mode || 'image',
      estimatedCredits: requestedCredits,
      project: inp.caseId,
      scenes,
    }},
    requestedCredits,
  }}
}}];
""".strip()

    finalize_js = """
const d = $("Parse Draft AI Output").first().json;
const guard = $input.first().json || {};
const allowed = guard.allowed !== false;

let mediaStatus = 'NOT_REQUIRED';
let shouldQueueFlowJob = false;
if (d.mediaNeeded) {
  if (!allowed) {
    mediaStatus = 'PAUSED_FLOW_LIMIT_90PCT';
  } else {
    mediaStatus = 'QUEUED_FOR_FLOW_MCP';
    shouldQueueFlowJob = d.flowMediaSpec.scenes.length > 0;
  }
}

const flowJsonBlock = JSON.stringify({
  caseId: d.caseId,
  clientName: d.clientName,
  project: d.caseId,
  estimatedCredits: d.requestedCredits,
  scenes: d.flowMediaSpec.scenes,
}, null, 2);

const draftMarkdown = [
  `=== Draft Created (AI Status: ${d.aiStatus.toUpperCase()}) ===`,
  `Draft ID: ${d.draftId} | Case: ${d.caseId} | Client: ${d.clientName}`,
  d.revisionCount > 0 ? `Revision Attempt: ${d.revisionCount} (QA Feedback Addressed)` : '',
  `Content Type: ${d.contentType}`,
  '',
  `## ${d.headline}`,
  d.deliverableCopy,
  '',
  `**Call to Action:** ${d.callToAction}`,
  `**AI Disclosure:** ${d.aiDisclosure}`,
  '',
  '## Google Flow Media Handoff',
  `Media Status: **${mediaStatus}** | Estimated Credits: ${d.requestedCredits}/50 daily`,
  `Brief: ${d.mediaBrief}`,
  guard.warning ? `Guardrail Note: ${guard.warning}` : '',
  '',
  d.mediaNeeded ? '```json\\n' + flowJsonBlock + '\\n```' : '_No media assets requested._',
  '',
  'Next step: AI QA & Compliance Specialist review',
].filter(Boolean).join('\\n');

return [{
  json: {
    ...d,
    mediaStatus,
    shouldQueueFlowJob,
    flowJsonBlock,
    draftMarkdown,
  }
}];
""".strip()

    n_trig = webhook_node(
        "draft-webhook",
        "Draft Webhook",
        "draft-request",
        '={{ ({ status: "received", draftId: $json.body?.draftId || $json.draftId || "auto", message: "AI Draft Creation started" }) }}',
        [200, 300],
    )
    n_norm = code_node("normalize-draft", "Normalize Input", norm_js, [420, 300])
    n_llm_model = openrouter_model_node("draft-model", "OpenRouter Draft Model", [640, 520], max_tokens=2500, temperature=0.5)
    n_llm = chain_llm_node("ai-draft-agent", "AI Content Specialist Agent", prompt_expr, [640, 300])
    n_parse = code_node("parse-draft", "Parse Draft AI Output", parse_js, [880, 300])
    n_guard = http_post_internal(
        "check-flow-guardrail",
        "Check Google Flow Credit Guardrail",
        "free-tier-check",
        '={{ JSON.stringify({ action: "check", resource: "google_flow", amount: $json.requestedCredits, caseId: $json.caseId }) }}',
        [1100, 300],
        continue_on_fail=True,
    )
    n_fin = code_node("finalize-draft", "Finalize Draft & Flow Job", finalize_js, [1320, 300])
    n_gh = github_create_issue_node(
        "create-github-draft",
        "Create GitHub Draft",
        '={{ "Draft: " + $json.draftId + " (" + $json.clientName + ") - Needs QA Review" }}',
        '={{ $json.draftMarkdown }}',
        ["draft", "needs-qa"],
        [1540, 300],
    )
    n_if_flow = if_boolean_true(
        "media-job-if",
        "Media Job Needed?",
        '={{ Boolean($("Finalize Draft & Flow Job").first().json.shouldQueueFlowJob) }}',
        [1760, 300],
    )
    n_gh_flow = github_create_issue_node(
        "create-flow-job-issue",
        "Create Flow Job GitHub Issue",
        '={{ "[FLOW-JOB] " + $("Finalize Draft & Flow Job").first().json.caseId + " - " + $("Finalize Draft & Flow Job").first().json.clientName }}',
        '={{ "=== Google Flow MCP Job Spec ===\\n\\nCase ID: " + $("Finalize Draft & Flow Job").first().json.caseId + "\\nDraft Issue: " + $("Create GitHub Draft").first().json.html_url + "\\nEstimated Credits: " + $("Finalize Draft & Flow Job").first().json.requestedCredits + "/50\\n\\nRun locally with `python scripts/flow_mcp_bridge.py --dry-run`\\n\\n```json\\n" + $("Finalize Draft & Flow Job").first().json.flowJsonBlock + "\\n```" }}',
        ["google-flow-job", "media"],
        [1980, 180],
    )
    n_next = http_post_internal(
        "dispatch-to-qa",
        "Dispatch to QA",
        "qa-request",
        '={{ JSON.stringify({ qaId: "QA-" + $("Finalize Draft & Flow Job").first().json.caseId, draftId: $("Finalize Draft & Flow Job").first().json.draftId, caseId: $("Finalize Draft & Flow Job").first().json.caseId, clientName: $("Finalize Draft & Flow Job").first().json.clientName, contentType: $("Finalize Draft & Flow Job").first().json.contentType, headline: $("Finalize Draft & Flow Job").first().json.headline, deliverableCopy: $("Finalize Draft & Flow Job").first().json.deliverableCopy, aiDisclosure: $("Finalize Draft & Flow Job").first().json.aiDisclosure, mediaStatus: $("Finalize Draft & Flow Job").first().json.mediaStatus, draftIssueUrl: $("Create GitHub Draft").first().json.html_url, strategySummary: $("Finalize Draft & Flow Job").first().json.strategySummary, executionSummary: $("Finalize Draft & Flow Job").first().json.executionSummary, kpis: $("Finalize Draft & Flow Job").first().json.kpis, mediaNeeded: $("Finalize Draft & Flow Job").first().json.mediaNeeded, mediaBrief: $("Finalize Draft & Flow Job").first().json.mediaBrief, revisionCount: $("Finalize Draft & Flow Job").first().json.revisionCount, contact: $("Finalize Draft & Flow Job").first().json.contact, deliverToClient: $("Finalize Draft & Flow Job").first().json.deliverToClient, clientWhatsApp: $("Finalize Draft & Flow Job").first().json.clientWhatsApp, parentIssueNumber: $("Finalize Draft & Flow Job").first().json.parentIssueNumber, parentIssueUrl: $("Finalize Draft & Flow Job").first().json.parentIssueUrl }) }}',
        [2220, 300],
    )

    conns = conn_chain(
        "Draft Webhook",
        "Normalize Input",
        "AI Content Specialist Agent",
        "Parse Draft AI Output",
        "Check Google Flow Credit Guardrail",
        "Finalize Draft & Flow Job",
        "Create GitHub Draft",
        "Media Job Needed?",
    )
    conns["OpenRouter Draft Model"] = {"ai_languageModel": [[{"node": "AI Content Specialist Agent", "type": "ai_languageModel", "index": 0}]]}
    conns["Media Job Needed?"] = {
        "main": [
            [{"node": "Create Flow Job GitHub Issue", "type": "main", "index": 0}],
            [{"node": "Dispatch to QA", "type": "main", "index": 0}],
        ]
    }
    conns["Create Flow Job GitHub Issue"] = {"main": [[{"node": "Dispatch to QA", "type": "main", "index": 0}]]}

    save(
        "marketing/draft-creation-workflow.json",
        wrap_workflow(
            "draft-creation-workflow",
            "Draft Creation Workflow",
            "AI Content Specialist generates deliverable copy + Google Flow media spec, checks 45/50 Flow credit guardrail, queues [FLOW-JOB] issue, and dispatches to QA",
            [n_trig, n_norm, n_llm_model, n_llm, n_parse, n_guard, n_fin, n_gh, n_if_flow, n_gh_flow, n_next],
            conns,
        ),
    )


# ---------------------------------------------------------------------------
# 8. QA Workflow (AI/ML Manager QA & Compliance Agent) -> Analytics
# ---------------------------------------------------------------------------
def build_qa():
    norm_js = """
const raw = $input.first().json.body ?? $input.first().json;
const caseId = raw.caseId || 'C-UNKNOWN';
return [{
  json: {
    qaId: raw.qaId || `QA-${caseId}`,
    draftId: raw.draftId || `D-${caseId}`,
    caseId,
    clientName: raw.clientName || 'Unnamed Client',
    contentType: raw.contentType || 'Deliverable Draft',
    headline: raw.headline || 'Draft Headline',
    deliverableCopy: raw.deliverableCopy || '',
    aiDisclosure: raw.aiDisclosure || '',
    mediaStatus: raw.mediaStatus || 'NOT_REQUIRED',
    draftIssueUrl: raw.draftIssueUrl || '',
    strategySummary: raw.strategySummary || '',
    executionSummary: raw.executionSummary || 'Campaign & automation draft package',
    kpis: Array.isArray(raw.kpis) ? raw.kpis : ['Lead volume', 'Conversion rate'],
    mediaNeeded: Boolean(raw.mediaNeeded),
    mediaBrief: raw.mediaBrief || '',
    revisionCount: Number(raw.revisionCount || 0),
    contact: raw.contact || 'Not provided',
    deliverToClient: Boolean(raw.deliverToClient),
    clientWhatsApp: raw.clientWhatsApp || '',
    statusOverride: raw.status ? String(raw.status).toLowerCase() : '',
    parentIssueNumber: raw.parentIssueNumber || null,
    parentIssueUrl: raw.parentIssueUrl || '',
  }
}];
""".strip()

    prompt_expr = (
        '=You are the AI/ML Manager performing Quality Assurance & Compliance review for Virtual Office. '
        'Audit the draft below against FTC truthful advertising rules (no fake guarantees like "100% effective"), '
        'presence of AI disclosure, privacy hygiene, and clarity. '
        'Return ONLY valid JSON with no markdown fences:\n'
        '{"qualityScore":85,"complianceCheck":"PASS","issuesFound":[],"recommendations":["rec1"],"status":"approved","qaSummary":"2 sentences"}\n\n'
        'DRAFT TO AUDIT:\nClient: {{ $json.clientName }}\nHeadline: {{ $json.headline }}\n'
        'Copy: {{ $json.deliverableCopy }}\nAI Disclosure: {{ $json.aiDisclosure }}\nMedia Status: {{ $json.mediaStatus }}'
    )

    parse_js = f"""
{EXTRACT_JSON_JS}
const inp = $("Normalize Input").first().json;
const fallback = {{
  qualityScore: 85,
  complianceCheck: 'PASS',
  issuesFound: [],
  recommendations: ['Confirm final metrics placeholders with client before launch'],
  status: 'approved',
  qaSummary: `Draft ${{inp.draftId}} passed baseline compliance and quality checks.`
}};
const {{ parsed, aiStatus }} = extractJson($input.first().json.text, fallback);
const score = Number.isFinite(Number(parsed.qualityScore)) ? Number(parsed.qualityScore) : 85;
const compliance = String(parsed.complianceCheck || 'PASS').toUpperCase();
const computedStatus = (score >= 70 && compliance === 'PASS') ? 'approved' : 'needs-revision';
const finalStatus = inp.statusOverride === 'needs-revision' ? 'needs-revision' : (inp.statusOverride === 'approved' ? 'approved' : computedStatus);
const issues = Array.isArray(parsed.issuesFound) ? parsed.issuesFound : [];
const recs = Array.isArray(parsed.recommendations) ? parsed.recommendations : fallback.recommendations;
const qaSummary = String(parsed.qaSummary || fallback.qaSummary);
const canAutoRevise = (finalStatus === 'needs-revision') && (inp.revisionCount < 2);
const nextRevisionCount = inp.revisionCount + 1;
const qaFeedbackText = [
  issues.length ? 'Issues: ' + issues.join('; ') : '',
  recs.length ? 'Recommendations: ' + recs.join('; ') : '',
].filter(Boolean).join(' | ') || qaSummary;

const md = [
  `=== Quality Assurance Report (AI Status: ${{aiStatus.toUpperCase()}}) ===`,
  `QA ID: ${{inp.qaId}} | Draft ID: ${{inp.draftId}} | Case: ${{inp.caseId}} (Revision: ${{inp.revisionCount}})`,
  `Client: ${{inp.clientName}} | Draft Issue: ${{inp.draftIssueUrl || 'N/A'}}`,
  '',
  `- **Quality Score:** ${{score}}/100`,
  `- **Compliance Check:** ${{compliance}}`,
  `- **Verdict:** ${{finalStatus.toUpperCase()}}`,
  '',
  '## Summary',
  qaSummary,
  '',
  '## Issues Found',
  ...(issues.length ? issues.map(i => `- ${{i}}`) : ['- None']),
  '',
  '## Recommendations',
  ...recs.map(r => `- ${{r}}`),
].join('\\n');

return [{{
  json: {{
    ...inp,
    aiStatus,
    qualityScore: score,
    complianceCheck: compliance,
    issuesFound: issues.length ? issues.join('; ') : 'None',
    status: finalStatus,
    canAutoRevise,
    nextRevisionCount,
    qaFeedbackText,
    qaSummary,
    qaMarkdown: md,
  }}
}}];
""".strip()

    n_trig = webhook_node(
        "qa-webhook",
        "QA Webhook",
        "qa-request",
        '={{ ({ status: "received", qaId: $json.body?.qaId || $json.qaId || "auto", message: "AI QA review started" }) }}',
        [200, 300],
    )
    n_norm = code_node("normalize-qa", "Normalize Input", norm_js, [420, 300])
    n_llm_model = openrouter_model_node("qa-model", "OpenRouter QA Model", [640, 520], max_tokens=1500, temperature=0.2)
    n_llm = chain_llm_node("ai-qa-agent", "AI QA & Compliance Agent", prompt_expr, [640, 300])
    n_parse = code_node("parse-qa", "Parse QA AI Output", parse_js, [880, 300])
    n_gh = github_create_issue_node(
        "create-github-qa",
        "Create GitHub QA Report",
        '={{ "QA Report: " + $json.qaId + " (" + $json.clientName + ") - " + $json.qualityScore + "/100 " + $json.status.toUpperCase() }}',
        '={{ $json.qaMarkdown }}',
        ["qa"],
        [1100, 300],
    )
    n_if = if_string_equals(
        "qa-passed-if",
        "QA Passed?",
        '={{ $("Parse QA AI Output").first().json.status }}',
        "needs-revision",
        [1320, 300],
        op="notEquals",
    )
    n_next = http_post_internal(
        "dispatch-to-analytics",
        "Dispatch to Analytics",
        "analytics-request",
        '={{ JSON.stringify({ analyticsId: "A-" + $("Parse QA AI Output").first().json.caseId, caseId: $("Parse QA AI Output").first().json.caseId, clientName: $("Parse QA AI Output").first().json.clientName, kpis: $("Parse QA AI Output").first().json.kpis, qaScore: $("Parse QA AI Output").first().json.qualityScore, qaSummary: $("Parse QA AI Output").first().json.qaSummary, deliverableHeadline: $("Parse QA AI Output").first().json.headline, mediaStatus: $("Parse QA AI Output").first().json.mediaStatus, strategySummary: $("Parse QA AI Output").first().json.strategySummary, contact: $("Parse QA AI Output").first().json.contact, deliverToClient: $("Parse QA AI Output").first().json.deliverToClient, clientWhatsApp: $("Parse QA AI Output").first().json.clientWhatsApp, period: "Initial Delivery Baseline", parentIssueNumber: $("Parse QA AI Output").first().json.parentIssueNumber, parentIssueUrl: $("Parse QA AI Output").first().json.parentIssueUrl }) }}',
        [1560, 180],
    )
    n_if_revise = if_boolean_true(
        "can-auto-revise-if",
        "Can Auto-Revise?",
        '={{ Boolean($("Parse QA AI Output").first().json.canAutoRevise) }}',
        [1560, 440],
    )
    n_autorev_tg = telegram_send_node(
        "notify-auto-revise-tg",
        "Notify CEO Auto-Revision (Telegram)",
        '={{ "🔄 AI QA flagged revision for " + $("Parse QA AI Output").first().json.caseId + " (Score: " + $("Parse QA AI Output").first().json.qualityScore + "/100). Auto-revising draft (attempt " + $("Parse QA AI Output").first().json.nextRevisionCount + "/2).\\nFeedback: " + $("Parse QA AI Output").first().json.qaFeedbackText }}',
        [1800, 340],
    )
    n_autorev_dispatch = http_post_internal(
        "dispatch-auto-revision",
        "Dispatch Auto-Revision to Draft",
        "draft-request",
        '={{ JSON.stringify({ draftId: "D-" + $("Parse QA AI Output").first().json.caseId + "-R" + $("Parse QA AI Output").first().json.nextRevisionCount, caseId: $("Parse QA AI Output").first().json.caseId, clientName: $("Parse QA AI Output").first().json.clientName, strategySummary: $("Parse QA AI Output").first().json.strategySummary, executionSummary: $("Parse QA AI Output").first().json.executionSummary, kpis: $("Parse QA AI Output").first().json.kpis, mediaNeeded: $("Parse QA AI Output").first().json.mediaNeeded, mediaBrief: $("Parse QA AI Output").first().json.mediaBrief, revisionCount: $("Parse QA AI Output").first().json.nextRevisionCount, qaFeedback: $("Parse QA AI Output").first().json.qaFeedbackText, contact: $("Parse QA AI Output").first().json.contact, deliverToClient: $("Parse QA AI Output").first().json.deliverToClient, clientWhatsApp: $("Parse QA AI Output").first().json.clientWhatsApp, parentIssueNumber: $("Parse QA AI Output").first().json.parentIssueNumber, parentIssueUrl: $("Parse QA AI Output").first().json.parentIssueUrl }) }}',
        [2040, 340],
    )
    n_rev_tg = telegram_send_node(
        "notify-qa-revision",
        "Notify CEO QA Revision Needed (Telegram)",
        '={{ "⚠️ AI QA flagged revision needed for case " + $("Parse QA AI Output").first().json.caseId + " after max auto-revisions (Score: " + $("Parse QA AI Output").first().json.qualityScore + "/100).\\nIssues: " + $("Parse QA AI Output").first().json.issuesFound + "\\nIssue: " + $("Create GitHub QA Report").first().json.html_url }}',
        [1800, 560],
    )
    n_rev_wa = whatsapp_send_node(
        "notify-qa-revision-wa",
        "Notify CEO QA Revision Needed (WhatsApp)",
        '"QA halted after max revisions for case " + $("Parse QA AI Output").first().json.caseId + " (Score " + $("Parse QA AI Output").first().json.qualityScore + "/100): " + $("Parse QA AI Output").first().json.issuesFound',
        [2040, 560],
    )

    conns = conn_chain("QA Webhook", "Normalize Input", "AI QA & Compliance Agent", "Parse QA AI Output", "Create GitHub QA Report", "QA Passed?")
    conns["OpenRouter QA Model"] = {"ai_languageModel": [[{"node": "AI QA & Compliance Agent", "type": "ai_languageModel", "index": 0}]]}
    conns["QA Passed?"] = {
        "main": [
            [{"node": "Dispatch to Analytics", "type": "main", "index": 0}],
            [{"node": "Can Auto-Revise?", "type": "main", "index": 0}],
        ]
    }
    conns["Can Auto-Revise?"] = {
        "main": [
            [{"node": "Notify CEO Auto-Revision (Telegram)", "type": "main", "index": 0}],
            [{"node": "Notify CEO QA Revision Needed (Telegram)", "type": "main", "index": 0}],
        ]
    }
    conns["Notify CEO Auto-Revision (Telegram)"] = {"main": [[{"node": "Dispatch Auto-Revision to Draft", "type": "main", "index": 0}]]}
    conns["Notify CEO QA Revision Needed (Telegram)"] = {"main": [[{"node": "Notify CEO QA Revision Needed (WhatsApp)", "type": "main", "index": 0}]]}

    save(
        "ai-ml/qa-workflow.json",
        wrap_workflow(
            "qa-workflow",
            "Quality Assurance Workflow",
            "AI/ML Manager QA & compliance check routes approved drafts to Analytics, auto-revises up to 2x, or escalates to CEO",
            [n_trig, n_norm, n_llm_model, n_llm, n_parse, n_gh, n_if, n_next, n_if_revise, n_autorev_tg, n_autorev_dispatch, n_rev_tg, n_rev_wa],
            conns,
        ),
    )


# ---------------------------------------------------------------------------
# 9. Analytics Workflow (Analytics Specialist Agent) -> Reporting
# ---------------------------------------------------------------------------
def build_analytics():
    norm_js = """
const raw = $input.first().json.body ?? $input.first().json;
const caseId = raw.caseId || 'C-UNKNOWN';
return [{
  json: {
    analyticsId: raw.analyticsId || `A-${caseId}`,
    caseId,
    clientName: raw.clientName || 'Unnamed Client',
    kpis: Array.isArray(raw.kpis) ? raw.kpis.join(', ') : (raw.kpis || 'KPIs tracked'),
    period: raw.period || 'Initial Delivery Baseline',
    qaScore: raw.qaScore || 85,
    qaSummary: raw.qaSummary || '',
    deliverableHeadline: raw.deliverableHeadline || '',
    mediaStatus: raw.mediaStatus || 'NOT_REQUIRED',
    strategySummary: raw.strategySummary || '',
    contact: raw.contact || 'Not provided',
    deliverToClient: Boolean(raw.deliverToClient),
    clientWhatsApp: raw.clientWhatsApp || '',
    parentIssueNumber: raw.parentIssueNumber || null,
    parentIssueUrl: raw.parentIssueUrl || '',
  }
}];
""".strip()

    prompt_expr = (
        '=You are the Analytics Specialist for Virtual Office. Design the KPI measurement plan and baseline assessment for this case. '
        'Return ONLY valid JSON with no markdown fences:\n'
        '{"kpis":[{"name":"...","target":"...","measurementMethod":"..."}],'
        '"trackingEvents":["ev1","ev2","ev3"],"baselineAssessment":"2 sentences","expectedRoi":"1-2 sentences","analyticsSummary":"2 sentences"}\n\n'
        'CASE:\nClient: {{ $json.clientName }}\nStrategy: {{ $json.strategySummary }}\n'
        'Deliverable: {{ $json.deliverableHeadline }}\nQA Score: {{ $json.qaScore }}/100\nRequested KPIs: {{ $json.kpis }}'
    )

    parse_js = f"""
{EXTRACT_JSON_JS}
const inp = $("Normalize Input").first().json;
const fallback = {{
  kpis: [
    {{ name: 'Qualified Leads', target: 'Track weekly baseline', measurementMethod: 'Webhook / CRM conversion events' }},
    {{ name: 'Engagement Rate', target: 'Establish week-1 benchmark', measurementMethod: 'Platform native analytics' }},
    {{ name: 'Pipeline Automation Rate', target: '100% logged to GitHub Issues', measurementMethod: 'n8n execution telemetry' }},
  ],
  trackingEvents: ['intake_submitted', 'gate_approved', 'campaign_asset_published', 'lead_converted'],
  baselineAssessment: `Baseline instrumentation established for ${{inp.clientName}} with QA score ${{inp.qaScore}}/100.`,
  expectedRoi: 'Automated execution reduces manual coordination overhead while maintaining $0 infrastructure cost.',
  analyticsSummary: `KPI measurement framework ready for ${{inp.clientName}} (${{inp.period}}).`
}};
const {{ parsed, aiStatus }} = extractJson($input.first().json.text, fallback);
const kpiRows = Array.isArray(parsed.kpis) && parsed.kpis.length ? parsed.kpis : fallback.kpis;
const events = Array.isArray(parsed.trackingEvents) ? parsed.trackingEvents : fallback.trackingEvents;
const summary = String(parsed.analyticsSummary || fallback.analyticsSummary);

const md = [
  `=== Analytics & KPI Baseline (AI Status: ${{aiStatus.toUpperCase()}}) ===`,
  `Analytics ID: ${{inp.analyticsId}} | Case: ${{inp.caseId}} | Client: ${{inp.clientName}}`,
  `Period: ${{inp.period}} | QA Score: ${{inp.qaScore}}/100 | Media Status: ${{inp.mediaStatus}}`,
  '',
  '## Summary',
  summary,
  '',
  '## KPI Measurement Plan',
  ...kpiRows.map(k => `- **${{k.name}}** — Target: ${{k.target}} | Method: ${{k.measurementMethod}}`),
  '',
  '## Tracking Events',
  ...events.map(e => `- \\`${{e}}\\``),
  '',
  '## Baseline & ROI Outlook',
  String(parsed.baselineAssessment || fallback.baselineAssessment),
  String(parsed.expectedRoi || fallback.expectedRoi),
].join('\\n');

return [{{
  json: {{
    ...inp,
    aiStatus,
    kpiPlan: kpiRows,
    analyticsSummary: summary,
    analyticsMarkdown: md,
  }}
}}];
""".strip()

    n_trig = webhook_node(
        "analytics-webhook",
        "Analytics Webhook",
        "analytics-request",
        '={{ ({ status: "received", analyticsId: $json.body?.analyticsId || $json.analyticsId || "auto", message: "AI Analytics started" }) }}',
        [200, 300],
    )
    n_norm = code_node("normalize-analytics", "Normalize Input", norm_js, [420, 300])
    n_llm_model = openrouter_model_node("analytics-model", "OpenRouter Analytics Model", [640, 520], max_tokens=1800, temperature=0.3)
    n_llm = chain_llm_node("ai-analytics-agent", "AI Analytics Agent", prompt_expr, [640, 300])
    n_parse = code_node("parse-analytics", "Parse Analytics AI Output", parse_js, [880, 300])
    n_gh = github_create_issue_node(
        "create-github-analytics",
        "Create GitHub Analytics",
        '={{ "Analytics Report: " + $json.analyticsId + " (" + $json.clientName + ")" }}',
        '={{ $json.analyticsMarkdown }}',
        ["analytics", "in-progress"],
        [1100, 300],
    )
    n_tg = telegram_send_node(
        "notify-ceo-analytics",
        "Notify CEO Analytics (Telegram)",
        '={{ "📊 AI Analytics (" + $("Parse Analytics AI Output").first().json.aiStatus.toUpperCase() + ") compiled for " + $("Parse Analytics AI Output").first().json.caseId + " (" + $("Parse Analytics AI Output").first().json.clientName + ").\\n" + $("Parse Analytics AI Output").first().json.analyticsSummary + "\\nIssue: " + $("Create GitHub Analytics").first().json.html_url }}',
        [1320, 300],
    )
    n_wa = whatsapp_send_node(
        "notify-ceo-analytics-wa",
        "Notify CEO Analytics (WhatsApp)",
        '"AI Analytics compiled for case " + $("Parse Analytics AI Output").first().json.caseId + ". Generating Final Report for Gate 3."',
        [1540, 300],
    )
    n_next = http_post_internal(
        "dispatch-to-reporting",
        "Dispatch to Reporting",
        "report-request",
        '={{ JSON.stringify({ reportId: "REP-" + $("Parse Analytics AI Output").first().json.caseId, caseId: $("Parse Analytics AI Output").first().json.caseId, clientName: $("Parse Analytics AI Output").first().json.clientName, strategySummary: $("Parse Analytics AI Output").first().json.strategySummary, deliverableHeadline: $("Parse QA AI Output", true)?.first?.()?.json?.headline || $("Parse Analytics AI Output").first().json.deliverableHeadline, qaScore: $("Parse Analytics AI Output").first().json.qaScore, qaSummary: $("Parse Analytics AI Output").first().json.qaSummary, mediaStatus: $("Parse Analytics AI Output").first().json.mediaStatus, analyticsSummary: $("Parse Analytics AI Output").first().json.analyticsSummary, kpiPlan: $("Parse Analytics AI Output").first().json.kpiPlan, parentIssueNumber: $("Parse Analytics AI Output").first().json.parentIssueNumber, parentIssueUrl: $("Parse Analytics AI Output").first().json.parentIssueUrl }) }}',
        [1760, 300],
    )
    # Clean expression without invalid cross-workflow node lookup:
    n_next["parameters"]["jsonBody"] = '={{ JSON.stringify({ reportId: "REP-" + $("Parse Analytics AI Output").first().json.caseId, caseId: $("Parse Analytics AI Output").first().json.caseId, clientName: $("Parse Analytics AI Output").first().json.clientName, strategySummary: $("Parse Analytics AI Output").first().json.strategySummary, deliverableHeadline: $("Parse Analytics AI Output").first().json.deliverableHeadline, qaScore: $("Parse Analytics AI Output").first().json.qaScore, qaSummary: $("Parse Analytics AI Output").first().json.qaSummary, mediaStatus: $("Parse Analytics AI Output").first().json.mediaStatus, analyticsSummary: $("Parse Analytics AI Output").first().json.analyticsSummary, kpiPlan: $("Parse Analytics AI Output").first().json.kpiPlan, contact: $("Parse Analytics AI Output").first().json.contact, deliverToClient: $("Parse Analytics AI Output").first().json.deliverToClient, clientWhatsApp: $("Parse Analytics AI Output").first().json.clientWhatsApp, parentIssueNumber: $("Parse Analytics AI Output").first().json.parentIssueNumber, parentIssueUrl: $("Parse Analytics AI Output").first().json.parentIssueUrl }) }}'

    conns = conn_chain(
        "Analytics Webhook",
        "Normalize Input",
        "AI Analytics Agent",
        "Parse Analytics AI Output",
        "Create GitHub Analytics",
        "Notify CEO Analytics (Telegram)",
        "Notify CEO Analytics (WhatsApp)",
        "Dispatch to Reporting",
    )
    conns["OpenRouter Analytics Model"] = {"ai_languageModel": [[{"node": "AI Analytics Agent", "type": "ai_languageModel", "index": 0}]]}

    save(
        "automation/analytics-workflow.json",
        wrap_workflow(
            "analytics-workflow",
            "Analytics Workflow",
            "AI Analytics Specialist designs KPI plan on GitHub, notifies CEO, and dispatches to Reporting",
            [n_trig, n_norm, n_llm_model, n_llm, n_parse, n_gh, n_tg, n_wa, n_next],
            conns,
        ),
    )


# ---------------------------------------------------------------------------
# 10. Reporting Workflow (Final Report Synthesizer Agent) -> Gate 3 -> Closure
# ---------------------------------------------------------------------------
def build_reporting():
    norm_js = """
const raw = $input.first().json.body ?? $input.first().json;
const caseId = raw.caseId || 'C-UNKNOWN';
return [{
  json: {
    reportId: raw.reportId || `REP-${caseId}`,
    caseId,
    clientName: raw.clientName || 'Unnamed Client',
    strategySummary: raw.strategySummary || 'Approved strategy executed',
    deliverableHeadline: raw.deliverableHeadline || 'Client Deliverable Package',
    qaScore: raw.qaScore || 85,
    qaSummary: raw.qaSummary || 'Passed QA & compliance checks',
    mediaStatus: raw.mediaStatus || 'NOT_REQUIRED',
    analyticsSummary: raw.analyticsSummary || 'KPI plan ready',
    contact: raw.contact || 'Not provided',
    deliverToClient: Boolean(raw.deliverToClient),
    clientWhatsApp: raw.clientWhatsApp || '',
    parentIssueNumber: raw.parentIssueNumber || null,
    parentIssueUrl: raw.parentIssueUrl || '',
  }
}];
""".strip()

    prompt_expr = (
        '=You are the Analytics & Reporting Lead for Virtual Office. Synthesize an executive final client delivery report. '
        'Return ONLY valid JSON with no markdown fences:\n'
        '{"executiveSummary":"2-3 sentences","deliverablesSummary":["d1","d2"],'
        '"kpiHighlights":["k1","k2"],"recommendations":["r1","r2"],"nextSteps":["n1","n2"]}\n\n'
        'CASE OUTPUTS:\nClient: {{ $json.clientName }}\nCase ID: {{ $json.caseId }}\n'
        'Strategy: {{ $json.strategySummary }}\nDeliverable: {{ $json.deliverableHeadline }}\n'
        'QA: {{ $json.qaScore }}/100 — {{ $json.qaSummary }}\nMedia Status: {{ $json.mediaStatus }}\nAnalytics: {{ $json.analyticsSummary }}'
    )

    parse_js = f"""
{EXTRACT_JSON_JS}
const inp = $("Normalize Input").first().json;
const fallback = {{
  executiveSummary: `Case ${{inp.caseId}} for ${{inp.clientName}} completed Research, Strategy, Task Planning, Draft Creation, QA (${{inp.qaScore}}/100), and Analytics.`,
  deliverablesSummary: [inp.deliverableHeadline, `Media Status: ${{inp.mediaStatus}}`],
  kpiHighlights: [inp.analyticsSummary],
  recommendations: ['Review deliverables and approve external delivery at Gate 3', 'Track KPIs over the first 14 days'],
  nextSteps: ['CEO approves Gate 3 in Telegram', 'Close case and deliver package to client']
}};
const {{ parsed, aiStatus }} = extractJson($input.first().json.text, fallback);
const execSum = String(parsed.executiveSummary || fallback.executiveSummary);
const delivs = Array.isArray(parsed.deliverablesSummary) ? parsed.deliverablesSummary : fallback.deliverablesSummary;
const kpis = Array.isArray(parsed.kpiHighlights) ? parsed.kpiHighlights : fallback.kpiHighlights;
const recs = Array.isArray(parsed.recommendations) ? parsed.recommendations : fallback.recommendations;
const nexts = Array.isArray(parsed.nextSteps) ? parsed.nextSteps : fallback.nextSteps;

const md = [
  `=== FINAL CLIENT REPORT (AI Status: ${{aiStatus.toUpperCase()}}) ===`,
  `Report ID: ${{inp.reportId}} | Case: ${{inp.caseId}} | Client: ${{inp.clientName}}`,
  `QA Score: ${{inp.qaScore}}/100 | Media Status: ${{inp.mediaStatus}}`,
  '',
  '## Executive Summary',
  execSum,
  '',
  '## Deliverables Ready',
  ...delivs.map(d => `- ${{d}}`),
  '',
  '## KPI Highlights',
  ...kpis.map(k => `- ${{k}}`),
  '',
  '## Recommendations',
  ...recs.map(r => `- ${{r}}`),
  '',
  '## Next Steps',
  ...nexts.map(n => `- ${{n}}`),
  '',
  'Status: AWAITING CEO GATE 3 APPROVAL FOR CLIENT DELIVERY & PUBLISHING',
].join('\\n');

return [{{
  json: {{
    ...inp,
    aiStatus,
    executiveSummary: execSum,
    reportMarkdown: md,
  }}
}}];
""".strip()

    n_trig = webhook_node(
        "report-webhook",
        "Report Webhook",
        "report-request",
        '={{ ({ status: "received", reportId: $json.body?.reportId || $json.reportId || "auto", message: "AI Final Report generation started" }) }}',
        [200, 300],
    )
    n_norm = code_node("normalize-report", "Normalize Input", norm_js, [420, 300])
    n_llm_model = openrouter_model_node("report-model", "OpenRouter Report Model", [640, 520], max_tokens=1800, temperature=0.3)
    n_llm = chain_llm_node("ai-report-agent", "AI Final Report Agent", prompt_expr, [640, 300])
    n_parse = code_node("parse-report", "Parse Report AI Output", parse_js, [880, 300])
    n_gh = github_create_issue_node(
        "create-github-report",
        "Create GitHub Report",
        '={{ "Final Report: " + $json.reportId + " (" + $json.clientName + ") - Awaiting CEO Approval" }}',
        '={{ $json.reportMarkdown }}',
        ["report", "needs-ceo-approval"],
        [1100, 300],
    )
    n_gate3 = http_post_internal(
        "dispatch-gate3-approval",
        "Request CEO Gate 3 Approval",
        "approval-request",
        '={{ JSON.stringify({ caseId: $("Parse Report AI Output").first().json.caseId, clientName: $("Parse Report AI Output").first().json.clientName, gateName: "Gate 3: Final Delivery & Publishing", actionType: "approve-final-delivery", priority: "critical", requestedBy: "Reporting AI (" + $("Parse Report AI Output").first().json.aiStatus.toUpperCase() + ")", description: $("Parse Report AI Output").first().json.executiveSummary, impact: "Approving closes the case and authorizes external delivery/publishing.", parentIssueNumber: $("Create GitHub Report").first().json.number, parentIssueUrl: $("Create GitHub Report").first().json.html_url, nextWebhookPath: "case-close", nextPayload: { caseId: $("Parse Report AI Output").first().json.caseId, clientName: $("Parse Report AI Output").first().json.clientName, reportId: $("Parse Report AI Output").first().json.reportId, reportIssueUrl: $("Create GitHub Report").first().json.html_url, deliverableHeadline: $("Parse Report AI Output").first().json.deliverableHeadline, executiveSummary: $("Parse Report AI Output").first().json.executiveSummary, contact: $("Parse Report AI Output").first().json.contact, deliverToClient: $("Parse Report AI Output").first().json.deliverToClient, clientWhatsApp: $("Parse Report AI Output").first().json.clientWhatsApp, parentIssueNumber: $("Parse Report AI Output").first().json.parentIssueNumber, parentIssueUrl: $("Parse Report AI Output").first().json.parentIssueUrl } }) }}',
        [1340, 300],
    )

    conns = conn_chain(
        "Report Webhook",
        "Normalize Input",
        "AI Final Report Agent",
        "Parse Report AI Output",
        "Create GitHub Report",
        "Request CEO Gate 3 Approval",
    )
    conns["OpenRouter Report Model"] = {"ai_languageModel": [[{"node": "AI Final Report Agent", "type": "ai_languageModel", "index": 0}]]}

    save(
        "automation/reporting-workflow.json",
        wrap_workflow(
            "reporting-workflow",
            "Reporting Workflow",
            "AI Final Report synthesizer logs report to GitHub and pauses at CEO Gate 3 before case closure",
            [n_trig, n_norm, n_llm_model, n_llm, n_parse, n_gh, n_gate3],
            conns,
        ),
    )


# ---------------------------------------------------------------------------
# 11. Orchestrator Workflow (/webhook/case-start -> /webhook/client-intake)
# ---------------------------------------------------------------------------
def build_orchestrator():
    norm_js = """
const raw = $input.first().json.body ?? $input.first().json;
const ts = new Date().toISOString().slice(0, 10).replace(/-/g, '');
const rnd = Math.floor(100 + Math.random() * 900);
return [{
  json: {
    caseId: raw.caseId || `C-${ts}-${rnd}`,
    clientName: raw.clientName || 'Unnamed Client',
    scope: raw.scope || 'Marketing & automation case',
    timeline: raw.timeline || 'TBD',
    budget: raw.budget || 'TBD',
    contact: raw.contact || 'Not provided',
    initiatedBy: raw.initiatedBy || 'Orchestrator',
    startDate: raw.startDate || new Date().toISOString(),
    mediaNeeded: Boolean(raw.mediaNeeded),
    mediaBrief: raw.mediaBrief || '',
    deliverToClient: Boolean(raw.deliverToClient),
    clientWhatsApp: raw.clientWhatsApp || '',
  }
}];
""".strip()

    n_trig = webhook_node(
        "case-start-webhook",
        "Case Start Webhook",
        "case-start",
        '={{ ({ status: "case-started", caseId: $json.body?.caseId || $json.caseId || "auto", message: "Case orchestration initiated" }) }}',
        [200, 300],
    )
    n_norm = code_node("normalize-orch", "Normalize Input", norm_js, [420, 300])
    n_gh = github_create_issue_node(
        "create-github-case",
        "Create GitHub Orchestration Issue",
        '={{ "Case Orchestration: " + $json.caseId + " (" + $json.clientName + ")" }}',
        '={{ "=== Case Workflow Initiated ===\\n\\nCase ID: " + $json.caseId + "\\nClient: " + $json.clientName + "\\nInitiated By: " + $json.initiatedBy + "\\nStart Date: " + $json.startDate + "\\n\\nRouting to Client Intake." }}',
        ["orchestration", "initialization"],
        [640, 300],
    )
    n_tg = telegram_send_node(
        "notify-ceo-orchestration",
        "Notify CEO Orchestration Start",
        '={{ "🚀 Case orchestration started for " + $("Normalize Input").first().json.caseId + " (" + $("Normalize Input").first().json.clientName + "). Routing to Intake." }}',
        [860, 300],
    )
    n_next = http_post_internal(
        "dispatch-to-intake",
        "Dispatch to Client Intake",
        "client-intake",
        '={{ JSON.stringify({ caseId: $("Normalize Input").first().json.caseId, clientName: $("Normalize Input").first().json.clientName, scope: $("Normalize Input").first().json.scope, timeline: $("Normalize Input").first().json.timeline, budget: $("Normalize Input").first().json.budget, contact: $("Normalize Input").first().json.contact, deliverToClient: $("Normalize Input").first().json.deliverToClient, clientWhatsApp: $("Normalize Input").first().json.clientWhatsApp, mediaNeeded: $("Normalize Input").first().json.mediaNeeded, mediaBrief: $("Normalize Input").first().json.mediaBrief, source: "orchestrator" }) }}',
        [1080, 300],
    )

    save(
        "orchestration/orchestrator-workflow.json",
        wrap_workflow(
            "orchestrator-workflow",
            "Orchestrator Workflow",
            "Initializes case orchestration on GitHub and routes cleanly into Client Intake",
            [n_trig, n_norm, n_gh, n_tg, n_next],
            conn_chain("Case Start Webhook", "Normalize Input", "Create GitHub Orchestration Issue", "Notify CEO Orchestration Start", "Dispatch to Client Intake"),
        ),
    )


# ---------------------------------------------------------------------------
# 12. Master Orchestrator Workflow (/webhook/master-start + /webhook/case-close)
# ---------------------------------------------------------------------------
def build_master_orchestrator():
    norm_start_js = """
const raw = $input.first().json.body ?? $input.first().json;
const ts = new Date().toISOString().slice(0, 10).replace(/-/g, '');
const rnd = Math.floor(100 + Math.random() * 900);
return [{
  json: {
    caseId: raw.caseId || `C-${ts}-${rnd}`,
    clientName: raw.clientName || 'Unnamed Client',
    scope: raw.scope || 'Marketing & automation case',
    timeline: raw.timeline || 'TBD',
    budget: raw.budget || 'TBD',
    contact: raw.contact || 'Not provided',
    initiatedBy: raw.initiatedBy || 'Master Orchestrator',
    mediaNeeded: Boolean(raw.mediaNeeded),
    mediaBrief: raw.mediaBrief || '',
    deliverToClient: Boolean(raw.deliverToClient),
    clientWhatsApp: raw.clientWhatsApp || '',
  }
}];
""".strip()

    norm_close_js = """
const raw = $input.first().json.body ?? $input.first().json;
const rawPhone = String(raw.clientWhatsApp || raw.contact || '').replace(/\\D/g, '');
const deliverFlag = Boolean(raw.deliverToClient);
return [{
  json: {
    caseId: raw.caseId || 'C-UNKNOWN',
    clientName: raw.clientName || 'Unnamed Client',
    reportId: raw.reportId || 'N/A',
    reportIssueUrl: raw.reportIssueUrl || '',
    parentIssueUrl: raw.parentIssueUrl || '',
    deliverableHeadline: raw.deliverableHeadline || 'Client Deliverable Package',
    executiveSummary: raw.executiveSummary || 'All agreed deliverables completed and approved.',
    deliverToClient: deliverFlag,
    clientWhatsApp: rawPhone,
    shouldDeliverClient: deliverFlag && rawPhone.length >= 10,
    closedAt: new Date().toISOString(),
  }
}];
""".strip()

    n_start_trig = webhook_node(
        "master-start-webhook",
        "Master Start Webhook",
        "master-start",
        '={{ ({ status: "master-started", caseId: $json.body?.caseId || $json.caseId || "auto", message: "Master pipeline initiated at Intake" }) }}',
        [200, 180],
    )
    n_start_norm = code_node("normalize-master-start", "Normalize Start Input", norm_start_js, [420, 180])
    n_start_dispatch = http_post_internal(
        "master-dispatch-intake",
        "Dispatch to Client Intake",
        "client-intake",
        '={{ JSON.stringify($json) }}',
        [640, 180],
    )

    n_close_trig = webhook_node(
        "case-close-webhook",
        "Case Close Webhook",
        "case-close",
        '={{ ({ status: "closed", caseId: $json.body?.caseId || $json.caseId || "unknown", message: "Case closed" }) }}',
        [200, 440],
    )
    n_close_norm = code_node("normalize-case-close", "Normalize Close Input", norm_close_js, [420, 440])
    n_close_gh = github_create_issue_node(
        "create-github-closure",
        "Create GitHub Closure Summary",
        '={{ "[CLOSED] Case " + $json.caseId + " - " + $json.clientName }}',
        '={{ "=== CASE CLOSED (ALL 3 CEO GATES APPROVED) ===\\n\\nCase ID: " + $json.caseId + "\\nClient: " + $json.clientName + "\\nFinal Report: " + $json.reportId + "\\nReport Issue: " + ($json.reportIssueUrl || "N/A") + "\\nIntake Issue: " + ($json.parentIssueUrl || "N/A") + "\\nClosed At: " + $json.closedAt + "\\n\\nStatus: CLOSED & DELIVERED" }}',
        ["closed"],
        [640, 440],
    )
    n_close_tg = telegram_send_node(
        "notify-ceo-closed-tg",
        "Notify CEO Case Closed (Telegram)",
        '={{ "🎉 CASE CLOSED: " + $("Normalize Close Input").first().json.caseId + " (" + $("Normalize Close Input").first().json.clientName + ")\\nAll 8 stages and 3 CEO gates completed!\\nClosure Summary: " + $("Create GitHub Closure Summary").first().json.html_url }}',
        [860, 440],
    )
    n_close_wa = whatsapp_send_node(
        "notify-ceo-closed-wa",
        "Notify CEO Case Closed (WhatsApp)",
        '"CASE CLOSED: " + $("Normalize Close Input").first().json.caseId + " (" + $("Normalize Close Input").first().json.clientName + "). All 3 CEO gates passed! Summary: " + $("Create GitHub Closure Summary").first().json.html_url',
        [1080, 440],
    )
    n_if_client = if_boolean_true(
        "deliver-to-client-if",
        "Deliver to Client?",
        '={{ Boolean($("Normalize Close Input").first().json.shouldDeliverClient) }}',
        [1300, 440],
    )
    n_client_wa = {
        "parameters": {
            "method": "POST",
            "url": "https://api.alsakronline.com/message/sendText/alsakr",
            "authentication": "genericCredentialType",
            "genericAuthType": "httpHeaderAuth",
            "sendBody": True,
            "specifyBody": "json",
            "jsonBody": '={{ JSON.stringify({ number: $("Normalize Close Input").first().json.clientWhatsApp, text: "Hello " + $("Normalize Close Input").first().json.clientName + ",\\n\\nYour project (" + $("Normalize Close Input").first().json.caseId + ") — " + $("Normalize Close Input").first().json.deliverableHeadline + " — is complete and approved for delivery.\\n\\nSummary:\\n" + $("Normalize Close Input").first().json.executiveSummary + "\\n\\n— Al Sakr Virtual Office" }) }}',
            "options": {"timeout": 15000},
        },
        "id": "send-client-delivery-wa",
        "name": "Send Client Delivery Summary (WhatsApp)",
        "type": "n8n-nodes-base.httpRequest",
        "typeVersion": 4.2,
        "position": [1520, 380],
        "credentials": CREDS["evolution"],
        "onError": "continueRegularOutput",
    }

    conns = {}
    conns.update(conn_chain("Master Start Webhook", "Normalize Start Input", "Dispatch to Client Intake"))
    conns.update(conn_chain("Case Close Webhook", "Normalize Close Input", "Create GitHub Closure Summary", "Notify CEO Case Closed (Telegram)", "Notify CEO Case Closed (WhatsApp)", "Deliver to Client?"))
    conns["Deliver to Client?"] = {
        "main": [
            [{"node": "Send Client Delivery Summary (WhatsApp)", "type": "main", "index": 0}],
            [],
        ]
    }

    save(
        "master-orchestrator-workflow.json",
        wrap_workflow(
            "master-orchestrator-workflow",
            "Master Orchestrator Workflow",
            "Single-entry master controller (/webhook/master-start) and Gate 3 case closure handler (/webhook/case-close)",
            [n_start_trig, n_start_norm, n_start_dispatch, n_close_trig, n_close_norm, n_close_gh, n_close_tg, n_close_wa, n_if_client, n_client_wa],
            conns,
        ),
    )


# ---------------------------------------------------------------------------
# 13. Telegram CEO Intake Workflow
# ---------------------------------------------------------------------------
def build_telegram_ceo_intake():
    parse_js = f"""
const msg = $input.first().json.message || $input.first().json.edited_message || {{}};
const chatId = String(msg.chat?.id || '');
const text = String(msg.text || '').trim();

if (chatId !== '{TELEGRAM_CHAT_ID}') {{
  return [{{ json: {{ action: 'ignore', chatId }} }}];
}}

const cmdMatch = text.match(/^\\/([a-zA-Z0-9_]+)(?:@\\S+)?\\s*(.*)$/s);
if (!cmdMatch) {{
  return [{{ json: {{ action: 'ignore', chatId }} }}];
}}

const cmd = cmdMatch[1].toLowerCase();
const rest = (cmdMatch[2] || '').trim();

if (cmd === 'newcase') {{
  const parts = rest.split('|').map(s => s.trim()).filter(Boolean);
  if (parts.length < 2) {{
    return [{{ json: {{ action: 'help', chatId, note: 'Format: /newcase Client | Scope | Budget | Timeline | Contact' }} }}];
  }}
  const ts = new Date().toISOString().slice(0, 10).replace(/-/g, '');
  const rnd = Math.floor(100 + Math.random() * 900);
  return [{{
    json: {{
      action: 'newcase',
      chatId,
      payload: {{
        caseId: `C-${{ts}}-${{rnd}}`,
        clientName: parts[0],
        scope: parts[1],
        budget: parts[2] || 'TBD',
        timeline: parts[3] || 'TBD',
        contact: parts[4] || 'Via CEO Telegram',
        source: 'telegram-ceo-command'
      }}
    }}
  }}];
}}

if (cmd === 'stop') {{
  return [{{
    json: {{
      action: 'stop',
      chatId,
      payload: {{
        caseId: 'GLOBAL',
        reason: rest || 'CEO /stop command via Telegram',
        initiatedBy: 'CEO (Telegram)'
      }}
    }}
  }}];
}}

if (cmd === 'help' || cmd === 'start') {{
  return [{{ json: {{ action: 'help', chatId, note: '' }} }}];
}}

return [{{ json: {{ action: 'ignore', chatId }} }}];
""".strip()

    n_trig = {
        "parameters": {
            "updates": ["message"],
            "additionalFields": {},
        },
        "id": "tg-ceo-trigger",
        "name": "Telegram CEO Trigger",
        "type": "n8n-nodes-base.telegramTrigger",
        "typeVersion": 1.2,
        "position": [200, 300],
        "webhookId": deterministic_uuid("tg-ceo-trigger"),
        "credentials": CREDS["telegram"],
    }
    n_parse = code_node("parse-ceo-cmd", "Parse CEO Command", parse_js, [420, 300])

    n_if_new = if_string_equals("if-newcase", "Is /newcase?", "={{ $json.action }}", "newcase", [640, 180])
    n_post_intake = http_post_internal(
        "tg-dispatch-intake",
        "Dispatch /newcase to Intake",
        "client-intake",
        '={{ JSON.stringify($("Parse CEO Command").first().json.payload) }}',
        [880, 120],
    )
    n_reply_new = telegram_send_node(
        "tg-reply-newcase",
        "Confirm /newcase to CEO",
        '={{ "📥 Case " + $("Parse CEO Command").first().json.payload.caseId + " (" + $("Parse CEO Command").first().json.payload.clientName + ") submitted! Gate 1 approval buttons incoming." }}',
        [1100, 120],
    )

    n_if_stop = if_string_equals("if-stop", "Is /stop?", "={{ $json.action }}", "stop", [640, 420])
    n_post_stop = http_post_internal(
        "tg-dispatch-stop",
        "Dispatch /stop to Emergency Stop",
        "emergency-stop",
        '={{ JSON.stringify($("Parse CEO Command").first().json.payload) }}',
        [880, 360],
    )
    n_if_help = if_string_equals("if-help", "Is /help?", "={{ $json.action }}", "help", [880, 520])
    n_reply_help = telegram_send_node(
        "tg-reply-help",
        "Send CEO Help",
        '={{ ($("Parse CEO Command").first().json.note ? $("Parse CEO Command").first().json.note + "\\n\\n" : "") + "Virtual Office CEO Commands:\\n/newcase Client | Scope | Budget | Timeline | Contact\\n/stop [reason] — Emergency stop all Virtual Office workflows\\n/help — Show commands" }}',
        [1100, 520],
    )

    conns = {
        "Telegram CEO Trigger": {"main": [[{"node": "Parse CEO Command", "type": "main", "index": 0}]]},
        "Parse CEO Command": {
            "main": [
                [
                    {"node": "Is /newcase?", "type": "main", "index": 0},
                    {"node": "Is /stop?", "type": "main", "index": 0},
                ]
            ]
        },
        "Is /newcase?": {"main": [[{"node": "Dispatch /newcase to Intake", "type": "main", "index": 0}], []]},
        "Dispatch /newcase to Intake": {"main": [[{"node": "Confirm /newcase to CEO", "type": "main", "index": 0}]]},
        "Is /stop?": {
            "main": [
                [{"node": "Dispatch /stop to Emergency Stop", "type": "main", "index": 0}],
                [{"node": "Is /help?", "type": "main", "index": 0}],
            ]
        },
        "Is /help?": {"main": [[{"node": "Send CEO Help", "type": "main", "index": 0}], []]},
    }

    save(
        "orchestration/telegram-ceo-intake.json",
        wrap_workflow(
            "telegram-ceo-intake",
            "Telegram CEO Intake",
            "Allows CEO to start new client cases (/newcase) or trigger emergency stop (/stop) directly from Telegram",
            [n_trig, n_parse, n_if_new, n_post_intake, n_reply_new, n_if_stop, n_post_stop, n_if_help, n_reply_help],
            conns,
        ),
    )


# ---------------------------------------------------------------------------
# 14. Weekly CEO Review Workflow (Monday 09:00 UTC + /webhook/weekly-review)
# ---------------------------------------------------------------------------
def build_weekly_review():
    compose_js = """
const ov = $input.first().json || {};
const k = ov.kpis || {};
const ft = ov.freeTier || {};
const oci = ov.oci || {};
const agents = Array.isArray(ov.agents) ? ov.agents : [];
const cases = Array.isArray(ov.cases) ? ov.cases : [];
const today = new Date().toISOString().slice(0, 10);

const diskPct = Number(oci.diskPct || 0);
const cpuPct = Number(oci.cpuPct || 0);
const memPct = Number(oci.memPct || 0);

const recs = [];
if (diskPct >= 80) recs.push(`OCI root disk at ${diskPct}% (${oci.diskFreeGb || '?'} GB free) — review Docker images/volumes and logs.`);
if (Number(k.pendingApprovals || 0) > 0) recs.push(`${k.pendingApprovals} pending CEO approval gate(s) awaiting review.`);
if (Number(ft.n8nExecutionsToday || 0) >= 400) recs.push(`n8n daily executions approaching 450/500 guardrail (${ft.n8nExecutionsToday}).`);
if (!recs.length) recs.push('All systems operating well within $0/month free-tier caps.');

const agentLines = agents.map(a =>
  `- **${a.role}** (${a.liveState}): ${a.runsToday || 0} today · ${a.totalRuns || 0} recent · ${a.successRate ?? 100}% OK`
);

const caseLines = cases.slice(0, 10).map(c =>
  `- **${c.caseId}** (${c.clientName}): ${c.status} · ${c.currentStage} (${c.progressPct}%)`
);

const markdown = [
  `=== VIRTUAL OFFICE WEEKLY CEO REVIEW (${today}) ===`,
  '',
  '## Portfolio & Workflows',
  `- Active Workflows: ${k.activeWorkflows ?? 0}/${k.totalWorkflows ?? 15}`,
  `- Clients / Cases: ${k.totalClients ?? 0} clients · ${k.totalCases ?? 0} cases (${k.activeCases ?? 0} active, ${k.closedCases ?? 0} closed)`,
  `- Pending CEO Gates: ${k.pendingApprovals ?? 0}`,
  `- Open Google Flow Jobs: ${k.openFlowJobs ?? 0}`,
  '- Monthly Infrastructure Cost: $0.00',
  '',
  '## Free-Tier & OCI Health',
  `- n8n Executions Today: ${ft.n8nExecutionsToday ?? 0}/${ft.n8nLimit ?? 500}`,
  `- Google Flow Credits Today: ${ft.flowCreditsToday ?? 0}/${ft.flowLimit ?? 50}`,
  `- OCI Host: CPU ${cpuPct}% · RAM ${memPct}% · Disk ${diskPct}% (${oci.diskFreeGb ?? '?'} GB free)`,
  '',
  '## AI Agent Roster Performance',
  ...(agentLines.length ? agentLines : ['- Live overview unavailable during run']),
  '',
  '## Recent Cases',
  ...(caseLines.length ? caseLines : ['- No cases recorded']),
  '',
  '## Optimization Recommendations',
  ...recs.map(r => `- ${r}`),
].join('\\n');

const shortSummary = `WEEKLY CEO REVIEW (${today})\\nWorkflows: ${k.activeWorkflows ?? 0}/${k.totalWorkflows ?? 15}\\nCases: ${k.totalCases ?? 0} (${k.activeCases ?? 0} active, ${k.closedCases ?? 0} closed) | Pending Gates: ${k.pendingApprovals ?? 0}\\nOCI Disk: ${diskPct}% | n8n Today: ${ft.n8nExecutionsToday ?? 0}/500 | Flow: ${ft.flowCreditsToday ?? 0}/50\\nTop Note: ${recs[0]}`;

return [{ json: { today, markdown, shortSummary } }];
""".strip()

    n_sched = {
        "parameters": {
            "rule": {
                "interval": [
                    {
                        "field": "cronExpression",
                        "expression": "0 9 * * 1",
                    }
                ]
            }
        },
        "id": "weekly-schedule",
        "name": "Weekly Monday 09:00 UTC",
        "type": "n8n-nodes-base.scheduleTrigger",
        "typeVersion": 1.2,
        "position": [200, 180],
    }
    n_trig = webhook_node(
        "weekly-webhook",
        "Weekly Review Webhook",
        "weekly-review",
        '={{ ({ status: "received", message: "Weekly CEO review triggered" }) }}',
        [200, 420],
    )
    n_fetch = {
        "parameters": {
            "method": "GET",
            "url": "https://n8n.alsakronline.com/office/api/overview?refresh=1",
            "authentication": "genericCredentialType",
            "genericAuthType": "httpBasicAuth",
            "options": {"timeout": 20000},
        },
        "id": "fetch-live-overview",
        "name": "Fetch Live Overview",
        "type": "n8n-nodes-base.httpRequest",
        "typeVersion": 4.2,
        "position": [440, 300],
        "credentials": CREDS["office_auth"],
        "onError": "continueRegularOutput",
    }
    n_comp = code_node("compose-weekly", "Compose Weekly Review", compose_js, [680, 300])
    n_gh = github_create_issue_node(
        "create-github-weekly",
        "Create GitHub Weekly Review Issue",
        '={{ "[WEEKLY REVIEW] Virtual Office Ops & Optimization - " + $json.today }}',
        '={{ $json.markdown }}',
        ["weekly-review", "report"],
        [920, 300],
    )
    n_tg = telegram_send_node(
        "notify-ceo-weekly-tg",
        "Notify CEO Weekly Review (Telegram)",
        '={{ "📈 " + $("Compose Weekly Review").first().json.shortSummary + "\\n\\nFull Review: " + $("Create GitHub Weekly Review Issue").first().json.html_url + "\\nDashboard: https://n8n.alsakronline.com/office/" }}',
        [1160, 300],
    )
    n_wa = whatsapp_send_node(
        "notify-ceo-weekly-wa",
        "Notify CEO Weekly Review (WhatsApp)",
        '$("Compose Weekly Review").first().json.shortSummary + "\\nIssue: " + $("Create GitHub Weekly Review Issue").first().json.html_url',
        [1400, 300],
    )

    conns = {
        "Weekly Monday 09:00 UTC": {"main": [[{"node": "Fetch Live Overview", "type": "main", "index": 0}]]},
        "Weekly Review Webhook": {"main": [[{"node": "Fetch Live Overview", "type": "main", "index": 0}]]},
    }
    conns.update(
        conn_chain(
            "Fetch Live Overview",
            "Compose Weekly Review",
            "Create GitHub Weekly Review Issue",
            "Notify CEO Weekly Review (Telegram)",
            "Notify CEO Weekly Review (WhatsApp)",
        )
    )

    save(
        "automation/weekly-review-workflow.json",
        wrap_workflow(
            "weekly-review-workflow",
            "Weekly CEO Review Workflow",
            "Automated Monday 09:00 UTC CEO operational & optimization review across n8n, OCI, agents, and cases",
            [n_sched, n_trig, n_fetch, n_comp, n_gh, n_tg, n_wa],
            conns,
        ),
    )


# ---------------------------------------------------------------------------
# 15. Agent Live Chat Workflow (/webhook/agent-chat)
# ---------------------------------------------------------------------------
def build_agent_chat():
    norm_js = """
const raw = $input.first().json.body ?? $input.first().json;
const hist = Array.isArray(raw.history) ? raw.history.slice(-6) : [];
const historyText = hist.map(m => {
  const who = String(m.role || 'user').toLowerCase() === 'assistant' ? (raw.agentRole || 'Agent') : 'CEO';
  return `${who}: ${String(m.content || '').trim()}`;
}).filter(Boolean).join('\\n') || 'None';

return [{
  json: {
    agentName: String(raw.agentName || 'marketing-manager'),
    agentRole: String(raw.agentRole || 'Virtual Office Agent'),
    systemPrompt: String(raw.systemPrompt || 'You are a helpful AI specialist in Al Sakr Virtual Office.'),
    message: String(raw.message || 'Give a brief status update.'),
    contextSummary: String(raw.contextSummary || 'All systems operating normally.'),
    historyText,
  }
}];
""".strip()

    prompt_expr = (
        '=You are {{ $json.agentRole }} ({{ $json.agentName }}) working inside Al Sakr Virtual Office.\n'
        'IDENTITY & INSTRUCTIONS:\n{{ $json.systemPrompt }}\n\n'
        'LIVE OFFICE TELEMETRY & CONTEXT:\n{{ $json.contextSummary }}\n\n'
        'RECENT CONVERSATION:\n{{ $json.historyText }}\n\n'
        'CEO MESSAGE:\n{{ $json.message }}\n\n'
        'Respond concisely (under 140 words) directly in character as {{ $json.agentRole }}. '
        'Reference real case IDs or metrics from the context if relevant, and give actionable next steps. '
        'Do NOT use <think> tags.\n'
        'OPTIONAL ACTION: Only if the CEO clearly asks to launch a case, run the weekly review, check gates, open CRM, or replay the pipeline, '
        'append ONE final line starting with ACTION_JSON: and valid single-line JSON matching one of these exact templates:\n'
        'ACTION_JSON:{"type":"launch_case","label":"Launch Case in n8n","payload":{"clientName":"...","scope":"...","budget":"...","timeline":"...","serviceType":"Marketing + AI Automation","mediaNeeded":false}}\n'
        'ACTION_JSON:{"type":"run_weekly_review","label":"Run Weekly CEO Review Now","payload":{}}\n'
        'ACTION_JSON:{"type":"open_gates","label":"Open CEO Approval Gates","payload":{}}\n'
        'ACTION_JSON:{"type":"open_crm","label":"Open Clients & CRM","payload":{}}\n'
        'ACTION_JSON:{"type":"replay_pipeline","label":"Replay Pipeline Animation","payload":{}}'
    )

    fmt_js = """
const inp = $("Normalize Chat Input").first().json;
let rawText = String($input.first().json.text || '');
rawText = rawText.replace(/<think>[\\s\\S]*?<\\/think>/gi, '').trim();

let suggestedAction = null;
const actionMatch = rawText.match(/^\\s*ACTION_JSON:\\s*(\\{.*\\})\\s*$/m);
if (actionMatch) {
  try {
    const parsed = JSON.parse(actionMatch[1]);
    if (parsed && typeof parsed.type === 'string') {
      suggestedAction = {
        type: parsed.type,
        label: String(parsed.label || parsed.type),
        payload: (parsed.payload && typeof parsed.payload === 'object') ? parsed.payload : {},
      };
    }
  } catch (_) {}
  rawText = rawText.replace(/^\\s*ACTION_JSON:\\s*\\{.*\\}\\s*$/gm, '').trim();
}

const aiStatus = rawText ? 'ok' : 'fallback';
const reply = rawText || `${inp.agentRole} reporting in: ready to assist on "${inp.message}". Live OpenRouter model returned empty text; please retry or check OpenRouter quota.`;

return [{
  json: {
    ok: true,
    agentName: inp.agentName,
    agentRole: inp.agentRole,
    reply,
    suggestedAction,
    aiStatus,
    timestamp: new Date().toISOString(),
  }
}];
""".strip()

    n_trig = webhook_node(
        "agent-chat-webhook",
        "Agent Chat Webhook",
        "agent-chat",
        "",
        [200, 300],
        response_mode="responseNode",
    )
    n_norm = code_node("normalize-agent-chat", "Normalize Chat Input", norm_js, [440, 300])
    n_model = openrouter_model_node("agent-chat-model", "OpenRouter Chat Model", [680, 520], max_tokens=900, temperature=0.5)
    n_llm = chain_llm_node("ai-agent-responder", "AI Agent Responder", prompt_expr, [680, 300])
    n_fmt = code_node("format-chat-reply", "Format Chat Reply", fmt_js, [920, 300])
    n_resp = respond_webhook_node(
        "respond-agent-chat",
        "Respond Agent Chat",
        "={{ JSON.stringify($json) }}",
        [1160, 300],
    )

    conns = conn_chain(
        "Agent Chat Webhook",
        "Normalize Chat Input",
        "AI Agent Responder",
        "Format Chat Reply",
        "Respond Agent Chat",
    )
    conns["OpenRouter Chat Model"] = {"ai_languageModel": [[{"node": "AI Agent Responder", "type": "ai_languageModel", "index": 0}]]}

    save(
        "ai-ml/agent-chat-workflow.json",
        wrap_workflow(
            "agent-chat-workflow",
            "Agent Live Chat",
            "Live interactive CEO-to-Agent chat powered by OpenRouter using each agent's system prompt and live Virtual Office telemetry",
            [n_trig, n_norm, n_model, n_llm, n_fmt, n_resp],
            conns,
        ),
    )


def main():
    build_free_tier_guardrail()
    build_approval_queue()
    build_emergency_stop(["iQsv9f1VWtG4azYD", "gSbaZfzzzjoQGvlc", "xM0NGZV634M9H9AQ", "Mg05HCGSeLZUnyoJ", "iEMo9RIl1TrsDpdw"])
    build_intake()
    build_research()
    build_strategy()
    build_task_planning()
    build_draft_creation()
    build_qa()
    build_analytics()
    build_reporting()
    build_orchestrator()
    build_master_orchestrator()
    build_telegram_ceo_intake()
    build_weekly_review()
    build_agent_chat()
    print("All 16 workflow JSON files generated.")


if __name__ == "__main__":
    main()
