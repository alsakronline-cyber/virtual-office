/* Virtual Office 2.0 — HUD Controller, Live Sync, In-Office Approvals, Agent Chat & CRM */
let STATE = null;
let IS_LIVE = true;
let engine = null;
const CHAT_HISTORY = {};
let activeChatAgent = null;

const STAGE_META = [
  ["intake", "1. Intake"], ["gate1", "Gate 1"], ["research", "2. Research"],
  ["strategy", "3. Strategy"], ["gate2", "Gate 2"], ["task-plan", "4. Task Plan"],
  ["draft", "5. Draft"], ["qa", "6. QA"], ["analytics", "7. Analytics"],
  ["report", "8. Report"], ["gate3", "Gate 3"], ["closed", "Closed"],
];

function esc(s) {
  return String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

function fmtTime(iso) {
  if (!iso) return "—";
  try { return new Date(iso).toLocaleString(); } catch { return iso; }
}

function statusBadge(st) {
  if (st === "Closed" || st === "ACTIVE_IDLE" || st === "success") return `<span class="badge ok">${esc(st)}</span>`;
  if (st === "Awaiting CEO Approval" || st === "WAITING_APPROVAL" || st === "waiting") return `<span class="badge warn">${esc(st)}</span>`;
  if (st === "ERROR" || st === "PAUSED" || st === "error") return `<span class="badge err">${esc(st)}</span>`;
  return `<span class="badge info">${esc(st)}</span>`;
}

/* ------------------------------------------------------------------ */
/* Bootstrap & Live Sync                                               */
/* ------------------------------------------------------------------ */
window.addEventListener("DOMContentLoaded", async () => {
  engine = new window.VirtualOfficeEngine(
    document.getElementById("officeCanvas"),
    document.getElementById("officeMinimap"),
    {
      onAgentClick: (ag) => openAgentDrawer(ag.name),
      onRoomAction: (action) => {
        if (action === "approvals") openPanel("gates");
        else if (action === "newcase") openClientModal();
        else openPanel("ops");
      },
      onProximityChange: (target) => {
        const el = document.getElementById("proximityBanner");
        if (target) {
          el.textContent = "💡 " + target.label;
          el.classList.add("show");
        } else {
          el.classList.remove("show");
        }
      },
      onLayoutChange: () => autoSaveLocalDraft(),
      onViewChange: (deg, mode, dragMode) => updateIsoViewButtons(deg, mode, dragMode),
    }
  );
  window.engine = engine;
  const savedYaw = Number(localStorage.getItem("vo_iso_yaw") || "45");
  if (Number.isFinite(savedYaw) && savedYaw >= 0 && savedYaw < 360 && savedYaw !== 45) {
    engine.setYawDeg(savedYaw, true);
  }
  bindTouchPad();
  buildEditorCatalog();
  await loadSavedLayout();
  await loadData(false);
  setInterval(() => { if (IS_LIVE) loadData(false); }, 15000);
});

function bindTouchPad() {
  document.querySelectorAll("#touchPad .tbtn[data-vkey]").forEach((btn) => {
    const k = btn.dataset.vkey;
    const down = (e) => { e.preventDefault(); engine?.setVirtualKey(k, true); };
    const up = () => { engine?.setVirtualKey(k, false); };
    btn.addEventListener("pointerdown", down);
    btn.addEventListener("pointerup", up);
    btn.addEventListener("pointerleave", up);
    btn.addEventListener("pointercancel", up);
  });
}

async function loadData(force = false) {
  try {
    const url = force ? "./api/overview?refresh=1" : "./api/overview";
    const res = await fetch(url, { cache: "no-store" });
    if (!res.ok) throw new Error("Live API returned " + res.status);
    STATE = await res.json();
    IS_LIVE = STATE.mode === "live";
  } catch {
    try {
      const res = await fetch("./data/dashboard.json", { cache: "no-store" });
      STATE = await res.json();
      IS_LIVE = false;
    } catch (e) {
      document.getElementById("activityTicker").textContent = "Unable to load telemetry: " + e.message;
      return;
    }
  }
  renderHud();
  engine?.updateOverviewData(STATE);
}

function renderHud() {
  if (!STATE) return;
  const k = STATE.kpis || {};
  const ft = STATE.freeTier || {};
  const oci = STATE.oci || {};

  const pill = document.getElementById("modePill");
  if (IS_LIVE) {
    pill.innerHTML = `<span class="dot live"></span> LIVE OCI`;
  } else {
    pill.innerHTML = `<span class="dot static"></span> SNAPSHOT · <a href="https://n8n.alsakronline.com/office/" target="_blank">Open Live</a>`;
  }
  document.getElementById("hudKpiLine").textContent =
    `${k.activeWorkflows ?? 0}/${k.totalWorkflows ?? 16} WFs · ${k.activeCases ?? 0} Active Cases · n8n ${ft.n8nExecutionsToday ?? 0}/500 · Disk ${oci.diskPct ?? 0}% · $0/mo`;

  document.getElementById("dockGateCount").textContent = k.pendingApprovals ?? 0;
  document.getElementById("dockClientCount").textContent = k.totalClients ?? 0;
  document.getElementById("dockWfCount").textContent = k.totalWorkflows ?? 16;
  document.getElementById("dockRepCount").textContent = (STATE.reports || []).length;

  const latestCase = (STATE.cases || [])[0];
  const latestExec = (STATE.recentExecutions || [])[0];
  document.getElementById("activityTicker").textContent = latestExec
    ? `Latest n8n: ${latestExec.workflowName} (${latestExec.status}) · Top Case: ${latestCase ? latestCase.caseId + " (" + latestCase.currentStage + ")" : "None"}`
    : `Synced ${fmtTime(STATE.generatedAt)}`;
}

/* ------------------------------------------------------------------ */
/* HUD Controls: Mode, Audio, Follow, Layout Editor                    */
/* ------------------------------------------------------------------ */
function setRenderMode(mode) {
  engine.setMode(mode);
  document.getElementById("btnIso").classList.toggle("active", mode === "isometric");
  document.getElementById("btnPixel").classList.toggle("active", mode === "pixel");
  const vc = document.getElementById("isoViewControls");
  if (vc) vc.style.display = mode === "isometric" ? "inline-flex" : "none";
}

function setIsoView(v) {
  engine.setIsoView(v);
}

function rotateIsoView(deltaDeg = 90) {
  engine.rotateIsoView(deltaDeg);
}

function onYawSlider(val) {
  engine.setYawDeg(Number(val), true);
}

function toggleDragMode() {
  const next = engine.dragMode === "pan" ? "orbit" : "pan";
  engine.setDragMode(next);
}

function updateIsoViewButtons(deg, mode, dragMode) {
  const d = ((Math.round(deg) % 360) + 360) % 360;
  try { localStorage.setItem("vo_iso_yaw", String(d)); } catch {}
  const sl = document.getElementById("yawSlider");
  const ro = document.getElementById("yawReadout");
  if (sl) sl.value = String(d);
  if (ro) ro.textContent = d + "°";

  document.querySelectorAll("#isoViewControls [data-yaw]").forEach((btn) => {
    const target = Number(btn.dataset.yaw);
    const diff = Math.abs(((d - target + 540) % 360) - 180);
    btn.classList.toggle("active", diff <= 12);
  });

  const db = document.getElementById("btnDragMode");
  if (db) {
    const isOrbit = (dragMode || engine?.dragMode) === "orbit";
    db.textContent = isOrbit ? "🔄 360° Spin" : "✋ Move";
    db.classList.toggle("active", true);
  }

  if (mode === "isometric") {
    document.getElementById("btnIso").classList.add("active");
    document.getElementById("btnPixel").classList.remove("active");
    const vc = document.getElementById("isoViewControls");
    if (vc) vc.style.display = "inline-flex";
  }
}

function toggleAudio() {
  const on = window.OfficeAudio.toggle();
  const btn = document.getElementById("btnAudio");
  btn.textContent = on ? "🔊 Sound On" : "🔇 Sound";
  btn.classList.toggle("active", on);
}

function toggleFollowCeo() {
  const next = !engine.followCeo;
  engine.setFollowCeo(next);
  document.getElementById("btnFollowCeo").classList.toggle("active", next);
}

function toggleEditMode() {
  const next = !engine.editMode;
  engine.setEditMode(next);
  document.getElementById("btnEdit").classList.toggle("active", next);
  document.getElementById("editorBar").classList.toggle("open", next);
}

function buildEditorCatalog() {
  const strip = document.getElementById("catalogStrip");
  strip.innerHTML = window.FURNITURE_CATALOG.map(
    (c) => `<button class="cat-item" data-type="${esc(c.type)}" onclick="selectCatalogItem('${esc(c.type)}')">${esc(c.icon)} ${esc(c.name)}</button>`
  ).join("");
}

function selectCatalogItem(type) {
  const next = engine.placeCatalogType === type ? null : type;
  engine.setPlaceItem(next);
  document.querySelectorAll(".cat-item").forEach((el) => el.classList.toggle("selected", el.dataset.type === next));
}

function autoSaveLocalDraft() {
  try {
    localStorage.setItem("vo_office_layout", JSON.stringify(engine.getFurniture()));
  } catch {}
}

async function loadSavedLayout() {
  if (IS_LIVE) {
    try {
      const res = await fetch("./api/office/layout", { cache: "no-store" });
      if (res.ok) {
        const d = await res.json();
        if (d.layout && Array.isArray(d.layout.furniture) && d.layout.furniture.length) {
          engine.setFurniture(d.layout.furniture);
          return;
        }
      }
    } catch {}
  }
  try {
    const raw = localStorage.getItem("vo_office_layout");
    if (raw) {
      const parsed = JSON.parse(raw);
      if (Array.isArray(parsed) && parsed.length) engine.setFurniture(parsed);
    }
  } catch {}
}

async function saveLayoutNow() {
  const payload = { furniture: engine.getFurniture() };
  autoSaveLocalDraft();
  if (!IS_LIVE) {
    alert("Saved to browser localStorage (snapshot mode). Open live OCI dashboard to persist in SQLite.");
    return;
  }
  try {
    const res = await fetch("./api/office/layout", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ layout: payload }),
    });
    if (!res.ok) throw new Error("HTTP " + res.status);
    window.OfficeAudio.playSuccess();
    alert("Office layout saved to OCI SQLite database!");
  } catch (e) {
    alert("Save failed: " + e.message);
  }
}

async function resetLayoutNow() {
  if (!confirm("Reset office furniture layout back to default studio?")) return;
  engine.setFurniture(window.DEFAULT_FURNITURE);
  try { localStorage.removeItem("vo_office_layout"); } catch {}
  if (IS_LIVE) {
    try { await fetch("./api/office/layout", { method: "DELETE" }); } catch {}
  }
  window.OfficeAudio.playPlace();
}

/* ------------------------------------------------------------------ */
/* Slide-Over Panels (Gates, CRM, Agents, Chat, Ops, Reports, Dossier) */
/* ------------------------------------------------------------------ */
function openDrawer(title, html) {
  document.getElementById("drawerTitle").textContent = title;
  document.getElementById("drawerBody").innerHTML = html;
  document.getElementById("drawerOverlay").classList.add("open");
}

function closeDrawer() {
  document.getElementById("drawerOverlay").classList.remove("open");
}

function openPanel(name) {
  if (!STATE) return;
  if (name === "gates") return renderGatesPanel();
  if (name === "clients") return renderClientsPanel();
  if (name === "agents") return renderAgentsPanel();
  if (name === "ops") return renderOpsPanel();
  if (name === "reports") return renderReportsPanel();
}

/* 1. CEO Approval Gates Panel (With Live Approve/Reject & Inline Deliverable Preview!) */
function _gatePreviewHtml(a) {
  const cs = (STATE.cases || []).find((c) => c.caseId === a.caseId);
  if (!cs || !cs.stages) return "";
  const g = String(a.gate || "").toLowerCase();
  const keys = g.includes("gate 1") ? ["intake"] : g.includes("gate 3") ? ["qa", "report", "analytics"] : ["research", "strategy"];
  const blocks = keys
    .map((k) => cs.stages[k])
    .filter(Boolean)
    .map((st) => `
      <div style="margin-top:8px;">
        <div style="font-weight:700; font-size:0.78rem; color:#93c5fd; margin-bottom:4px;">#${esc(st.issueNumber)} — ${esc(st.stageLabel || st.stage)}</div>
        <pre style="white-space:pre-wrap; word-break:break-word; max-height:240px; overflow:auto; margin:0; padding:10px; border-radius:8px; background:rgba(7,11,20,0.75); border:1px solid var(--border); font-size:0.78rem; line-height:1.5; color:#e2e8f0; font-family:inherit;">${esc(st.body || "")}</pre>
      </div>`)
    .join("");
  if (!blocks) return "";
  return `
    <details style="margin-top:10px;" open>
      <summary style="cursor:pointer; font-weight:600; font-size:0.82rem; color:#60a5fa;">📋 View Deliverable Preview (Research / Strategy / Brief)</summary>
      ${blocks}
    </details>`;
}

function renderGatesPanel() {
  const apps = STATE.pendingApprovals || [];
  const listHtml = apps.length
    ? apps.map((a) => `
      <div class="card">
        <div style="display:flex; justify-content:space-between; gap:8px; align-items:center; flex-wrap:wrap;">
          <div>
            <strong>${esc(a.caseId)} — ${esc(a.gate)}</strong>
            <div class="muted">${esc(a.clientName)} · Issue #${esc(a.issueNumber || "—")} ${a.executionId ? `· n8n Exec #${esc(a.executionId)}` : ""}</div>
          </div>
          <span class="badge warn">Waiting CEO</span>
        </div>
        ${_gatePreviewHtml(a)}
        <div style="display:flex; gap:8px; margin-top:12px; flex-wrap:wrap;">
          ${IS_LIVE && a.executionId ? `
            <button class="hbtn ok" onclick="decideGate('${esc(a.executionId)}', 'approved', this)">✅ Approve Gate</button>
            <button class="hbtn danger" onclick="decideGate('${esc(a.executionId)}', 'rejected', this)">❌ Reject Gate</button>
          ` : `<span class="muted">Live one-click decision available on live OCI dashboard (or via Telegram inline buttons).</span>`}
          ${IS_LIVE && a.caseId ? `<a class="hbtn active" href="./api/cases/${encodeURIComponent(a.caseId)}/report.html" target="_blank">📄 Open Full Dossier</a>` : ""}
          ${a.htmlUrl ? `<a class="hbtn" href="${esc(a.htmlUrl)}" target="_blank">GitHub Issue ↗</a>` : ""}
        </div>
      </div>`).join("")
    : `<div class="card"><strong>🎉 All CEO Approval Gates Clear!</strong><p class="muted">No Gate 1, Gate 2, or Gate 3 executions are currently paused.</p></div>`;

  openDrawer("🛂 CEO Approval Gates Console", `
    <p class="muted">Approve or reject live waiting n8n workflows directly from the Virtual Office. Decisions resume the n8n pipeline and auto-close the GitHub approval issue.</p>
    ${listHtml}
  `);
}

async function decideGate(execId, decision, btn) {
  if (!confirm(`Confirm ${decision.toUpperCase()} for waiting n8n Execution #${execId}?`)) return;
  if (btn) { btn.disabled = true; btn.textContent = "Processing…"; }
  try {
    const res = await fetch("./api/approvals/decide", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ executionId: execId, decision }),
    });
    const out = await res.json();
    if (!res.ok || !out.ok) throw new Error(out.error || "Failed");
    if (decision === "approved") engine.triggerConfetti(5, 4.5);
    else window.OfficeAudio.playAlert();
    await loadData(true);
    renderGatesPanel();
  } catch (e) {
    alert("Gate decision failed: " + e.message);
    if (btn) btn.disabled = false;
  }
}

/* 2. Clients & Cases CRM Panel */
function renderClientsPanel() {
  openDrawer("👥 Clients & Case Pipeline CRM", `
    <div style="display:flex; gap:8px; flex-wrap:wrap; align-items:center;">
      <input id="clientSearch" placeholder="Search client, case ID, scope…" style="flex:1; min-width:200px;" oninput="filterClientsTable()" />
      <select id="clientFilter" onchange="filterClientsTable()">
        <option value="all">All Statuses</option>
        <option value="In Progress">In Progress</option>
        <option value="Awaiting CEO Approval">Awaiting CEO Approval</option>
        <option value="Closed">Closed</option>
        <option value="crm-only">CRM Profile Only</option>
      </select>
      <button class="hbtn active" onclick="openClientModal()">+ New Client / Case</button>
      <a class="hbtn ok" href="https://n8n.alsakronline.com/start/" target="_blank">🌐 Client Landing Page ↗</a>
    </div>
    <div class="card" style="overflow-x:auto;">
      <table>
        <thead><tr><th>Client</th><th>Track</th><th>Latest Case</th><th>Progress</th><th>QA / Flow</th><th>Actions</th></tr></thead>
        <tbody id="clientsTbody"></tbody>
      </table>
    </div>
  `);
  filterClientsTable();
}

function filterClientsTable() {
  const q = (document.getElementById("clientSearch")?.value || "").toLowerCase();
  const flt = document.getElementById("clientFilter")?.value || "all";
  const rows = (STATE.clients || []).filter((cl) => {
    const latest = (cl.cases && cl.cases[0]) || null;
    const st = latest ? latest.status : "crm-only";
    if (flt !== "all" && st !== flt) return false;
    const hay = `${cl.clientName} ${cl.contact} ${cl.scope} ${(cl.cases || []).map((x) => x.caseId).join(" ")}`.toLowerCase();
    return !q || hay.includes(q);
  });
  const tbody = document.getElementById("clientsTbody");
  if (!tbody) return;
  tbody.innerHTML = rows.length
    ? rows.map((cl, idx) => {
      const latest = (cl.cases && cl.cases[0]) || null;
      const pct = latest ? latest.progressPct : 0;
      const st = latest ? latest.status : (cl.status || "CRM");
      const qa = latest && latest.qaScore !== null ? `${latest.qaScore}/100` : "—";
      return `<tr>
        <td><strong>${esc(cl.clientName)}</strong><div class="muted">${esc(cl.budget || "TBD")} · ${esc(cl.timeline || "TBD")}</div></td>
        <td><div>${esc(cl.serviceType || "")}</div><div class="muted">${esc(cl.contact || "—")}</div></td>
        <td><strong>${esc(latest ? latest.caseId : "—")}</strong></td>
        <td style="min-width:140px;">
          <div style="font-size:0.73rem; display:flex; justify-content:space-between;"><span>${esc(latest ? latest.currentStage : "CRM Ready")}</span><span>${pct}%</span></div>
          <div class="prog-wrap"><div class="prog-fill" style="width:${pct}%"></div></div>
          <div style="margin-top:4px;">${statusBadge(st)}</div>
        </td>
        <td>QA: ${esc(qa)}</td>
        <td>
          <div style="display:flex; gap:5px; flex-wrap:wrap;">
            ${latest ? `<button class="hbtn" onclick="openCaseDrawer('${esc(latest.caseId)}')">Dossier</button>` : ""}
            ${latest && IS_LIVE ? `<a class="hbtn" href="./api/cases/${esc(latest.caseId)}/report.html" target="_blank">📄 PDF</a>` : ""}
            ${latest?.portalUrl ? `<button class="hbtn" onclick="copyPortalUrl('${esc(latest.portalUrl)}')">🔗 Portal</button>` : ""}
            <button class="hbtn" onclick="openClientModal(${idx})">Edit</button>
          </div>
        </td>
      </tr>`;
    }).join("")
    : `<tr><td colspan="6" class="muted">No matching clients or cases.</td></tr>`;
}

/* 3. AI Agents Control Center + Interactive Chat */
function renderAgentsPanel() {
  const agents = STATE.agents || [];
  openDrawer("🤖 AI Agents Roster (6 Specialists & Managers)", `
    <div class="grid-3">
      ${agents.map((ag) => `
        <div class="card" style="border-top:3px solid ${esc(ag.color)};">
          <div style="display:flex; justify-content:space-between; gap:6px; align-items:flex-start;">
            <div><strong>${esc(ag.role)}</strong><div class="muted">${esc(ag.room)}</div></div>
            ${statusBadge(ag.liveState)}
          </div>
          <p class="muted" style="margin:8px 0;">${esc(ag.description)}</p>
          <div class="muted" style="margin-bottom:10px;">Today: <strong>${ag.runsToday || 0}</strong> · Recent OK: <strong>${ag.successRate ?? 100}%</strong></div>
          <div style="display:flex; gap:6px; flex-wrap:wrap;">
            <button class="hbtn active" onclick="openAgentChat('${esc(ag.name)}')">💬 Chat</button>
            <button class="hbtn" onclick="openAgentDrawer('${esc(ag.name)}')">Inspect</button>
            <button class="hbtn" onclick="engine.focusAgent('${esc(ag.name)}'); closeDrawer();">📍 Locate</button>
          </div>
        </div>
      `).join("")}
    </div>
  `);
}

function openAgentDrawer(agentName) {
  const ag = (STATE?.agents || []).find((a) => a.name === agentName);
  if (!ag) return;
  openDrawer(`🤖 ${ag.role} — ${ag.room}`, `
    <div class="card">
      <div style="display:flex; gap:8px; flex-wrap:wrap; margin-bottom:8px;">
        ${statusBadge(ag.liveState)}
        <span class="badge info">Model: ${esc(ag.model)}</span>
        <span class="badge purple">Reports to: ${esc(ag.reportsTo)}</span>
      </div>
      <p style="margin:6px 0;">${esc(ag.description)}</p>
      <div style="display:flex; gap:8px; flex-wrap:wrap; margin-top:10px;">
        <button class="hbtn active" onclick="openAgentChat('${esc(ag.name)}')">💬 Live Chat with ${esc(ag.shortName)}</button>
        <button class="hbtn" onclick="engine.focusAgent('${esc(ag.name)}'); closeDrawer();">📍 Focus on Map</button>
        <button class="hbtn" onclick="openPanel('agents')">← All Agents</button>
      </div>
    </div>
    <div class="card">
      <strong>Wired n8n Workflows</strong>
      <div style="margin-top:8px;">
        ${(ag.linkedWorkflows || []).map((w) => `<div class="list-item" style="display:flex; justify-content:space-between;"><span>${esc(w.name)}</span>${statusBadge(w.active ? "success" : "PAUSED")}</div>`).join("") || `<div class="muted">None mapped</div>`}
      </div>
    </div>
    <div class="card">
      <strong>System Prompt (<code>agents/${esc(ag.name)}/agent-config.json</code>)</strong>
      <pre class="codebox" style="margin-top:8px;">${esc(ag.prompt || "No prompt")}</pre>
    </div>
  `);
}

function openAgentChat(agentName) {
  const ag = (STATE?.agents || []).find((a) => a.name === agentName);
  if (!ag) return;
  activeChatAgent = agentName;
  if (!CHAT_HISTORY[agentName]) {
    CHAT_HISTORY[agentName] = [{ role: "assistant", content: `Hello CEO! I'm the ${ag.role} (${ag.room}). Ask me for a status check, strategy idea, or next step on any active case.` }];
  }
  openDrawer(`💬 Live Chat — ${ag.role}`, `
    <div class="card">
      <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; flex-wrap:wrap;">
        <span class="muted">Powered by OpenRouter (<code>${esc(ag.model)}</code>) via n8n <code>/webhook/agent-chat</code></span>
        <button class="hbtn" onclick="openAgentDrawer('${esc(ag.name)}')">← Agent Profile</button>
      </div>
    </div>
    <div id="agentChatBox" class="chat-box"></div>
    <div style="display:flex; gap:6px; flex-wrap:wrap;">
      <button class="hbtn" onclick="sendQuickChat('Give a 2-sentence status update on our current pipeline.')">📋 Status Check</button>
      <button class="hbtn" onclick="sendQuickChat('What is your top optimization recommendation today?')">⚡ Top Recommendation</button>
      <button class="hbtn" onclick="sendQuickChat('Draft a client check-in message we can send on WhatsApp.')">✉️ Draft Client Msg</button>
    </div>
    <form onsubmit="submitAgentChat(event)" style="display:flex; gap:8px;">
      <input id="chatInput" style="flex:1;" placeholder="Message ${esc(ag.shortName)}…" required />
      <button id="chatSendBtn" type="submit" class="hbtn active">Send</button>
    </form>
  `);
  renderChatMessages();
}

function renderChatMessages() {
  const box = document.getElementById("agentChatBox");
  if (!box || !activeChatAgent) return;
  const msgs = CHAT_HISTORY[activeChatAgent] || [];
  box.innerHTML = msgs.map((m, idx) => {
    const act = m.suggestedAction;
    const actHtml = act ? `
      <div class="action-card">
        <span class="muted">⚡ Suggested Action: <strong>${esc(act.label || act.type)}</strong></span>
        <button class="hbtn ok" onclick="executeChatAction('${esc(activeChatAgent)}', ${idx})">Execute</button>
      </div>` : "";
    return `<div class="msg ${m.role === "user" ? "user" : "agent"}">${esc(m.content)}${actHtml}</div>`;
  }).join("");
  box.scrollTop = box.scrollHeight;
}

async function executeChatAction(agentName, msgIdx) {
  const act = CHAT_HISTORY[agentName]?.[msgIdx]?.suggestedAction;
  if (!act) return;
  if (act.type === "open_gates") return openPanel("gates");
  if (act.type === "open_crm") return openPanel("clients");
  if (act.type === "replay_pipeline") { closeDrawer(); return engine.triggerCourierDemo(); }
  if (act.type === "run_weekly_review") {
    if (!IS_LIVE) return alert("Weekly Review trigger requires live OCI dashboard.");
    try {
      const r = await fetch("./api/ops/weekly-review", { method: "POST" });
      if (!r.ok) throw new Error("HTTP " + r.status);
      window.OfficeAudio.playSuccess();
      alert("Weekly CEO Review triggered in n8n! Results incoming on Telegram/GitHub.");
      await loadData(true);
    } catch (e) { alert("Failed: " + e.message); }
    return;
  }
  if (act.type === "launch_case") {
    const p = act.payload || {};
    closeDrawer();
    openClientModal(null);
    document.getElementById("cfName").value = p.clientName || "";
    document.getElementById("cfScope").value = p.scope || "";
    document.getElementById("cfBudget").value = p.budget || "TBD";
    document.getElementById("cfTimeline").value = p.timeline || "TBD";
    if (p.serviceType) document.getElementById("cfService").value = p.serviceType;
    document.getElementById("cfMedia").checked = Boolean(p.mediaNeeded);
    document.getElementById("cfMediaBriefWrap").style.display = p.mediaNeeded ? "flex" : "none";
    document.getElementById("cfLaunch").checked = true;
  }
}

function sendQuickChat(text) {
  const inp = document.getElementById("chatInput");
  if (inp) { inp.value = text; submitAgentChat(new Event("submit")); }
}

async function submitAgentChat(e) {
  e.preventDefault();
  if (!activeChatAgent) return;
  const inp = document.getElementById("chatInput");
  const btn = document.getElementById("chatSendBtn");
  const text = (inp.value || "").trim();
  if (!text) return;

  CHAT_HISTORY[activeChatAgent].push({ role: "user", content: text });
  inp.value = "";
  renderChatMessages();

  if (!IS_LIVE) {
    CHAT_HISTORY[activeChatAgent].push({ role: "assistant", content: "Snapshot mode is read-only. Open the live OCI dashboard (https://n8n.alsakronline.com/office/) to run live OpenRouter agent chat." });
    renderChatMessages();
    return;
  }

  btn.disabled = true;
  btn.textContent = "Thinking…";
  try {
    const res = await fetch("./api/agents/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        agentName: activeChatAgent,
        message: text,
        history: CHAT_HISTORY[activeChatAgent].slice(-6),
      }),
    });
    const out = await res.json();
    CHAT_HISTORY[activeChatAgent].push({
      role: "assistant",
      content: out.reply || out.error || "No reply",
      suggestedAction: out.suggestedAction || null,
    });
    window.OfficeAudio.playChime([587.33, 783.99], 0.06);
  } catch (err) {
    CHAT_HISTORY[activeChatAgent].push({ role: "assistant", content: "Chat error: " + err.message });
  } finally {
    btn.disabled = false;
    btn.textContent = "Send";
    renderChatMessages();
  }
}

/* 4. Case Dossier Stepper */
function openCaseDrawer(caseId, selectedStage = null) {
  const cs = (STATE?.cases || []).find((c) => c.caseId === caseId);
  if (!cs) return;
  const stageKeys = Object.keys(cs.stages || {});
  const curStage = selectedStage && cs.stages[selectedStage] ? selectedStage : stageKeys[stageKeys.length - 1] || "intake";
  const stageObj = cs.stages[curStage];

  openDrawer(`📁 Case Dossier: ${cs.caseId} — ${cs.clientName}`, `
    <div class="card">
      <div style="display:flex; justify-content:space-between; flex-wrap:wrap; gap:8px;">
        <div><strong>${esc(cs.serviceType || "Marketing & Automation")}</strong><div class="muted">Budget: ${esc(cs.budget || "TBD")} · Timeline: ${esc(cs.timeline || "TBD")} · Contact: ${esc(cs.contact || "—")}</div></div>
        ${statusBadge(cs.status)}
      </div>
      <div style="margin-top:8px;" class="muted">${esc(cs.scope || "")}</div>
      <div style="display:flex; gap:8px; flex-wrap:wrap; margin-top:10px;">
        ${IS_LIVE ? `<a class="hbtn active" href="./api/cases/${esc(cs.caseId)}/report.html" target="_blank">📄 Branded Report / Print PDF</a>` : ""}
        ${cs.portalUrl ? `<button class="hbtn ok" onclick="copyPortalUrl('${esc(cs.portalUrl)}')">🔗 Copy Client Status Portal</button>` : ""}
      </div>
      <div class="stepper">
        ${STAGE_META.map(([k, lbl]) => {
          const done = Boolean(cs.stages[k]);
          return `<button class="step-pill ${done ? "done" : ""} ${curStage === k ? "selected" : ""}" ${done ? `onclick="openCaseDrawer('${esc(cs.caseId)}','${k}')"` : "disabled"}>${esc(lbl)}</button>`;
        }).join("")}
      </div>
    </div>
    ${stageObj ? `
      <div class="card">
        <div style="display:flex; justify-content:space-between; margin-bottom:8px;">
          <strong>#${stageObj.issueNumber}: ${esc(stageObj.title)}</strong>
          <a href="${esc(stageObj.htmlUrl)}" target="_blank">Open in GitHub ↗</a>
        </div>
        <pre class="codebox">${esc(stageObj.body || "")}</pre>
      </div>` : ""}
  `);
}

function copyPortalUrl(url) {
  navigator.clipboard?.writeText(url).then(() => {
    window.OfficeAudio.playChime([659.25, 880], 0.05);
    alert("Copied read-only Client Portal URL:\n" + url);
  }).catch(() => prompt("Copy Client Portal URL:", url));
}

async function runWeeklyReviewNow() {
  if (!IS_LIVE) return alert("Only available on live OCI dashboard.");
  try {
    const r = await fetch("./api/ops/weekly-review", { method: "POST" });
    if (!r.ok) throw new Error("HTTP " + r.status);
    window.OfficeAudio.playSuccess();
    alert("Weekly CEO Review triggered in n8n!");
    await loadData(true);
    renderOpsPanel();
  } catch (e) { alert("Error: " + e.message); }
}

/* 5. Operations & Telemetry Panel */
function renderOpsPanel() {
  const ft = STATE.freeTier || {};
  const oci = STATE.oci || {};
  const bk = STATE.backups || {};
  const n8nPct = Math.min(100, Math.round(((ft.n8nExecutionsToday || 0) / (ft.n8nLimit || 500)) * 100));
  const flowPct = Math.min(100, Math.round(((ft.flowCreditsToday || 0) / (ft.flowLimit || 50)) * 100));

  openDrawer("⚡ Operations, Free-Tier Guardrails & OCI Telemetry", `
    <div class="grid-equal-2">
      <div class="card">
        <strong>🛡️ Free-Tier 90% Guardrails</strong>
        <div style="margin-top:10px; font-size:0.8rem;">n8n Today: ${ft.n8nExecutionsToday ?? 0}/${ft.n8nLimit ?? 500} (${n8nPct}%)</div>
        <div class="prog-wrap" style="margin:5px 0 10px;"><div class="prog-fill ${n8nPct >= 90 ? "warn" : ""}" style="width:${n8nPct}%"></div></div>
        <div style="font-size:0.8rem;">Google Flow: ${ft.flowCreditsToday ?? 0}/${ft.flowLimit ?? 50} (${flowPct}%)</div>
        <div class="prog-wrap" style="margin-top:5px;"><div class="prog-fill ${flowPct >= 90 ? "warn" : ""}" style="width:${flowPct}%"></div></div>
      </div>
      <div class="card">
        <strong>🖥️ OCI Ampere VM (${oci.uptimeDays ?? 0}d uptime)</strong>
        <div style="margin-top:10px; font-size:0.8rem;">CPU: ${oci.cpuPct ?? 0}% (${oci.cpuCores ?? 4} cores)</div>
        <div class="prog-wrap" style="margin:4px 0 8px;"><div class="prog-fill" style="width:${oci.cpuPct ?? 0}%"></div></div>
        <div style="font-size:0.8rem;">RAM: ${oci.memUsedGb ?? 0}/${oci.memTotalGb ?? 23} GB (${oci.memPct ?? 0}%) · Disk: ${oci.diskPct ?? 0}% (${oci.diskFreeGb ?? 0} GB free)</div>
        <div class="prog-wrap" style="margin-top:4px;"><div class="prog-fill ${(oci.diskPct || 0) > 88 ? "warn" : ""}" style="width:${oci.diskPct ?? 0}%"></div></div>
      </div>
    </div>

    <div class="grid-equal-2">
      <div class="card" style="max-height:320px; overflow:auto;">
        <strong>⚙️ Virtual Office Workflows (${(STATE.workflows || []).length})</strong>
        <table style="margin-top:8px;">
          <thead><tr><th>Name</th><th>Status</th></tr></thead>
          <tbody>${(STATE.workflows || []).map((w) => `<tr><td>${esc(w.name)}</td><td>${statusBadge(w.active ? "ACTIVE_IDLE" : "PAUSED")}</td></tr>`).join("")}</tbody>
        </table>
      </div>
      <div class="card" style="max-height:320px; overflow:auto;">
        <strong>📜 Recent n8n Executions</strong>
        <table style="margin-top:8px;">
          <thead><tr><th>#</th><th>Workflow</th><th>Status</th></tr></thead>
          <tbody>${(STATE.recentExecutions || []).slice(0, 15).map((e) => `<tr><td>#${esc(e.id)}</td><td>${esc(e.workflowName)}</td><td>${statusBadge(e.status)}</td></tr>`).join("")}</tbody>
        </table>
      </div>
    </div>

    <div class="card">
      <div style="display:flex; justify-content:space-between; align-items:center; gap:10px; flex-wrap:wrap;">
        <div>
          <strong>💾 Automated Nightly Backups &amp; Weekly Review</strong>
          <div class="muted">Archives on OCI: <strong>${bk.count ?? 0}</strong> · Latest: <code>${esc(bk.latestFile || "Pending first cron")}</code> (${bk.latestSizeKb ?? 0} KB)</div>
        </div>
        ${IS_LIVE ? `<button class="hbtn active" onclick="runWeeklyReviewNow()">📈 Run Weekly Review Now</button>` : ""}
      </div>
    </div>

    <div class="card" style="border-color:rgba(239,68,68,0.45);">
      <div style="display:flex; justify-content:space-between; align-items:center; gap:10px; flex-wrap:wrap;">
        <div><strong>🚨 Emergency Stop</strong><div class="muted">Deactivates allowlisted Virtual Office workflows (never touches unrelated server workflows).</div></div>
        <button class="hbtn danger" onclick="triggerEmergencyStop()">Trigger Emergency Stop…</button>
      </div>
    </div>
  `);
}

/* 6. Daily Reports Panel */
function renderReportsPanel() {
  const reps = STATE.reports || [];
  openDrawer("📊 Daily Reports & Archives", `
    <div id="reportsHost">
      ${reps.length ? reps.map((r, i) => `
        <div class="card" style="margin-bottom:10px;">
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
            <strong>${esc(r.filename)}</strong><span class="badge info">${esc(r.date)}</span>
          </div>
          <pre class="codebox" style="max-height:${i === 0 ? "320px" : "180px"};">${esc(r.content)}</pre>
        </div>
      `).join("") : `<div class="card">No daily reports found yet.</div>`}
    </div>
  `);
}

/* ------------------------------------------------------------------ */
/* Client Modal & Emergency Stop                                       */
/* ------------------------------------------------------------------ */
function openClientModal(clientIdx = null) {
  const modal = document.getElementById("clientModal");
  document.getElementById("clientForm").reset();
  document.getElementById("cfId").value = "";
  document.getElementById("cfMediaBriefWrap").style.display = "none";
  if (clientIdx !== null && STATE?.clients?.[clientIdx]) {
    const cl = STATE.clients[clientIdx];
    document.getElementById("clientModalTitle").textContent = "Edit / Launch: " + cl.clientName;
    document.getElementById("cfId").value = cl.crmId || "";
    document.getElementById("cfName").value = cl.clientName || "";
    document.getElementById("cfContact").value = cl.contact || "";
    document.getElementById("cfService").value = cl.serviceType || "Marketing + AI Automation";
    document.getElementById("cfTier").value = cl.tier || "Standard";
    document.getElementById("cfBudget").value = cl.budget || "";
    document.getElementById("cfTimeline").value = cl.timeline || "";
    document.getElementById("cfScope").value = cl.scope || "";
    document.getElementById("cfNotes").value = cl.notes || "";
    document.getElementById("cfMedia").checked = Boolean(cl.mediaNeeded);
    document.getElementById("cfMediaBrief").value = cl.mediaBrief || "";
    if (cl.mediaNeeded) document.getElementById("cfMediaBriefWrap").style.display = "flex";
    document.getElementById("cfLaunch").checked = false;
  } else {
    document.getElementById("clientModalTitle").textContent = "New Client / Launch Case";
    document.getElementById("cfLaunch").checked = true;
  }
  modal.classList.add("open");
}

function closeClientModal() {
  document.getElementById("clientModal").classList.remove("open");
}

async function submitClientForm(e) {
  e.preventDefault();
  if (!IS_LIVE) {
    alert("GitHub Pages snapshot is read-only. Open https://n8n.alsakronline.com/office/ to create clients or launch cases.");
    return;
  }
  const payload = {
    id: document.getElementById("cfId").value || undefined,
    clientName: document.getElementById("cfName").value.trim(),
    contact: document.getElementById("cfContact").value.trim(),
    serviceType: document.getElementById("cfService").value,
    tier: document.getElementById("cfTier").value,
    budget: document.getElementById("cfBudget").value.trim() || "TBD",
    timeline: document.getElementById("cfTimeline").value.trim() || "TBD",
    scope: document.getElementById("cfScope").value.trim(),
    notes: document.getElementById("cfNotes").value.trim(),
    mediaNeeded: document.getElementById("cfMedia").checked,
    mediaBrief: document.getElementById("cfMediaBrief").value.trim(),
    launchCase: document.getElementById("cfLaunch").checked,
  };
  try {
    const res = await fetch("./api/clients", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const out = await res.json();
    if (!res.ok) throw new Error(out.error || "Save failed");
    closeClientModal();
    if (payload.launchCase) engine.triggerCourierDemo();
    await loadData(true);
  } catch (err) {
    alert("Error: " + err.message);
  }
}

async function triggerEmergencyStop() {
  if (!IS_LIVE) { alert("Only available on live OCI dashboard."); return; }
  const reason = prompt("Reason for Virtual Office Emergency Stop:");
  if (!reason) return;
  try {
    const res = await fetch("./api/emergency-stop", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ caseId: "GLOBAL", reason }),
    });
    const out = await res.json();
    alert("Emergency Stop Triggered: " + JSON.stringify(out));
    await loadData(true);
  } catch (err) {
    alert("Emergency Stop failed: " + err.message);
  }
}
