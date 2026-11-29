/* Virtual Office 2.0 — Dual-Mode (Isometric 2.5D + Top-Down 16-Bit Pixel Art) Engine */
(function () {
  const CFG = window.OFFICE_CONFIG;
  const ROOMS = window.OFFICE_ROOMS;
  const WALLS = window.OFFICE_WALLS;
  const CATALOG = window.FURNITURE_CATALOG;

  const ISO_W = 68;
  const ISO_H = 34;
  const ISO_SCALE = 48;
  const ISO_PITCH = 0.5;
  const PX_TILE = 38;

  class VirtualOfficeEngine {
    constructor(canvas, minimapCanvas, callbacks = {}) {
      this.canvas = canvas;
      this.ctx = canvas.getContext("2d");
      this.minimap = minimapCanvas;
      this.mctx = minimapCanvas ? minimapCanvas.getContext("2d") : null;
      this.cb = callbacks;

      this.mode = "isometric"; // 'isometric' | 'pixel'
      this.yawDeg = 45;
      this.targetYawDeg = 45;
      this.dragMode = "pan"; // 'pan' (left=move, right=orbit 360) | 'orbit' (left=orbit 360, right=move)
      this.lighting = "auto"; // 'auto' | 'dawn' | 'day' | 'sunset' | 'night'
      this.followCeo = false;
      this.editMode = false;
      this.placeCatalogType = null;
      this.selectedFurnitureId = null;
      this.draggingFurniture = false;
      this.hoverTile = null;

      this.cam = { x: 0, y: 0, zoom: 1.0 };
      this.panning = false;
      this.orbiting = false;
      this.panStart = { x: 0, y: 0, camX: 0, camY: 0, moved: false };
      this.orbitStart = { x: 0, yaw: 45, moved: false };
      this.keys = {};
      this.time = 0;

      this.furniture = JSON.parse(JSON.stringify(window.DEFAULT_FURNITURE));
      this.solidGrid = [];
      this.wallEdges = new Set();

      this.ceo = this._createActor("ceo", window.AGENT_APPEARANCES.ceo, {
        role: "Chief Executive Officer",
        shortName: CFG.ceoName || "CEO",
        liveState: "ACTIVE_IDLE",
        isCeo: true,
      });
      this.ceo.x = 4.5;
      this.ceo.y = 4.2;

      this.agents = [];
      this.pets = (window.PET_PROFILES || []).map((p, i) => ({
        ...p,
        vx: 0,
        vy: 0,
        path: [],
        timer: 3 + i * 4,
        dir: 0,
        frame: 0,
      }));
      this.couriers = [];
      this.visitors = [];
      this.particles = [];
      this.confetti = [];
      this.walkTarget = null;
      this.nearbyTarget = null;
      this.pendingApprovals = [];
      this.activeCases = [];
      this.kpis = {};

      this._initAgentsFromConfig([]);
      this.rebuildWalkGrid();
      this._bindEvents();
      this.centerCamera();
      this._lastTs = performance.now();
      this._raf = requestAnimationFrame((ts) => this._loop(ts));
    }

    destroy() {
      if (this._raf) cancelAnimationFrame(this._raf);
    }

    /* ------------------------------------------------------------------ */
    /* Public State & Mode Controls                                        */
    /* ------------------------------------------------------------------ */
    setMode(mode) {
      this.mode = mode === "pixel" ? "pixel" : "isometric";
      this.centerCamera();
      this.cb.onViewChange?.(Math.round(this.targetYawDeg), this.mode, this.dragMode);
    }

    setYawDeg(deg, instant = false) {
      let norm = ((Number(deg) % 360) + 360) % 360;
      if (!Number.isFinite(norm)) norm = 45;
      this.targetYawDeg = norm;
      if (instant) this.yawDeg = norm;
      if (this.mode !== "isometric") {
        this.mode = "isometric";
        this.centerCamera();
      }
      this.cb.onViewChange?.(Math.round(this.targetYawDeg), this.mode, this.dragMode);
    }

    setIsoView(idx) {
      const presets = [45, 135, 225, 315];
      const i = ((Number(idx) % 4) + 4) % 4;
      this.setYawDeg(presets[i], false);
    }

    rotateIsoView(deltaDeg = 90) {
      this.setYawDeg(this.targetYawDeg + deltaDeg, false);
    }

    setDragMode(mode) {
      this.dragMode = mode === "orbit" ? "orbit" : "pan";
      this.canvas.style.cursor = this.dragMode === "orbit" ? "ew-resize" : "grab";
      this.cb.onViewChange?.(Math.round(this.targetYawDeg), this.mode, this.dragMode);
    }

    setLighting(mode) {
      this.lighting = mode || "auto";
    }

    setFollowCeo(v) {
      this.followCeo = Boolean(v);
      if (this.followCeo) this.focusTile(this.ceo.x, this.ceo.y);
    }

    setEditMode(on) {
      this.editMode = Boolean(on);
      if (!on) {
        this.placeCatalogType = null;
        this.selectedFurnitureId = null;
        this.draggingFurniture = false;
      }
    }

    setPlaceItem(type) {
      this.placeCatalogType = type || null;
      if (type) this.selectedFurnitureId = null;
    }

    setFurniture(items) {
      if (Array.isArray(items) && items.length) {
        this.furniture = JSON.parse(JSON.stringify(items));
      } else {
        this.furniture = JSON.parse(JSON.stringify(window.DEFAULT_FURNITURE));
      }
      this.rebuildWalkGrid();
    }

    getFurniture() {
      return JSON.parse(JSON.stringify(this.furniture));
    }

    rotateSelected() {
      if (!this.selectedFurnitureId) return false;
      const item = this.furniture.find((f) => f.id === this.selectedFurnitureId);
      if (!item) return false;
      const oldW = item.w;
      item.w = item.h;
      item.h = oldW;
      item.rot = ((item.rot || 0) + 1) % 4;
      this.rebuildWalkGrid();
      this._emitLayout();
      return true;
    }

    deleteSelected() {
      if (!this.selectedFurnitureId) return false;
      const idx = this.furniture.findIndex((f) => f.id === this.selectedFurnitureId);
      if (idx === -1) return false;
      this.furniture.splice(idx, 1);
      this.selectedFurnitureId = null;
      this.rebuildWalkGrid();
      this._emitLayout();
      return true;
    }

    updateOverviewData(state) {
      if (!state) return;
      this.kpis = state.kpis || {};
      this.pendingApprovals = state.pendingApprovals || [];
      this.activeCases = (state.cases || []).filter((c) => c.status !== "Closed");
      this._syncAgents(state.agents || []);
      this._syncLiveCouriers();
      this._syncVisitors();
    }

    focusTile(tx, ty) {
      const world = this.tileToWorld(tx, ty);
      this.cam.x = world.x;
      this.cam.y = world.y;
    }

    focusAgent(agentName) {
      const ag = this.agents.find((a) => a.name === agentName);
      if (ag) {
        this.followCeo = false;
        this.focusTile(ag.x, ag.y);
        ag.highlightTimer = 2.5;
      }
    }

    centerCamera() {
      this.focusTile(CFG.cols / 2, CFG.rows / 2 - 0.5);
      const cw = this.canvas.clientWidth || window.innerWidth;
      const ch = this.canvas.clientHeight || window.innerHeight;
      if (this.mode === "isometric") {
        this.cam.zoom = Math.max(0.65, Math.min(1.15, Math.min(cw / 1750, ch / 900)));
      } else {
        this.cam.zoom = Math.max(0.75, Math.min(1.35, Math.min(cw / (CFG.cols * PX_TILE + 120), ch / (CFG.rows * PX_TILE + 120))));
      }
    }

    zoomBy(factor) {
      this.cam.zoom = Math.max(0.48, Math.min(2.2, this.cam.zoom * factor));
    }

    setVirtualKey(k, pressed) {
      this.keys[k] = Boolean(pressed);
    }

    triggerNearbyInteract() {
      if (this.nearbyTarget && !this.editMode) {
        this._activateTarget(this.nearbyTarget);
      } else {
        this.cb.onRoomAction?.("approvals", ROOMS[0]);
      }
    }

    triggerCourierDemo() {
      const demo = {
        id: "demo-" + Date.now(),
        caseId: "DEMO-FLOW",
        clientName: "Pipeline Demo",
        isDemo: true,
        wpIndex: 0,
        progress: 0,
        x: window.PIPELINE_WAYPOINTS[0].x,
        y: window.PIPELINE_WAYPOINTS[0].y,
        label: window.PIPELINE_WAYPOINTS[0].label,
        color: window.PIPELINE_WAYPOINTS[0].color,
      };
      this.couriers = this.couriers.filter((c) => !c.isDemo);
      this.couriers.push(demo);
      window.OfficeAudio.playChime([523.25, 659.25, 783.99], 0.06);
    }

    triggerConfetti(tx = 5, ty = 4) {
      const colors = ["#3b82f6", "#10b981", "#f59e0b", "#ec4899", "#8b5cf6", "#06b6d4"];
      for (let i = 0; i < 65; i++) {
        const angle = Math.random() * Math.PI * 2;
        const speed = 1.5 + Math.random() * 4.5;
        this.confetti.push({
          x: tx,
          y: ty,
          vx: Math.cos(angle) * speed,
          vy: Math.sin(angle) * speed - 2.5,
          life: 1.8 + Math.random() * 1.2,
          maxLife: 2.8,
          color: colors[i % colors.length],
          size: 4 + Math.random() * 4,
        });
      }
      window.OfficeAudio.playSuccess();
    }

    /* ------------------------------------------------------------------ */
    /* Agents, Grid & A* Pathfinding                                       */
    /* ------------------------------------------------------------------ */
    _createActor(name, app, meta) {
      return {
        name,
        shortName: meta.shortName || name,
        role: meta.role || name,
        dept: meta.dept || "Operations",
        color: meta.color || app.outfit || "#3b82f6",
        liveState: meta.liveState || "ACTIVE_IDLE",
        runsToday: meta.runsToday || 0,
        successRate: meta.successRate ?? 100,
        app,
        isCeo: Boolean(meta.isCeo),
        x: app.deskTile.x,
        y: app.deskTile.y,
        tx: app.deskTile.x,
        ty: app.deskTile.y,
        path: [],
        dir: 0, // 0:S, 1:W, 2:N, 3:E
        walkCycle: 0,
        moving: false,
        seated: true,
        wanderTimer: 4 + Math.random() * 10,
        bubbleText: "",
        highlightTimer: 0,
      };
    }

    _initAgentsFromConfig(apiAgents) {
      const names = [
        "marketing-manager",
        "ai-ml-manager",
        "automation-manager",
        "content-specialist",
        "research-analyst",
        "analytics-specialist",
      ];
      this.agents = names.map((nm) => {
        const app = window.AGENT_APPEARANCES[nm];
        const meta = apiAgents.find((a) => a.name === nm) || {};
        const actor = this._createActor(nm, app, meta);
        actor.x = app.deskTile.x;
        actor.y = app.deskTile.y;
        return actor;
      });
    }

    _syncAgents(apiAgents) {
      apiAgents.forEach((meta) => {
        let ag = this.agents.find((a) => a.name === meta.name);
        if (!ag && window.AGENT_APPEARANCES[meta.name]) {
          ag = this._createActor(meta.name, window.AGENT_APPEARANCES[meta.name], meta);
          this.agents.push(ag);
        }
        if (!ag) return;
        ag.shortName = meta.shortName || ag.shortName;
        ag.role = meta.role || ag.role;
        ag.dept = meta.dept || ag.dept;
        ag.color = meta.color || ag.color;
        ag.runsToday = meta.runsToday || 0;
        ag.successRate = meta.successRate ?? 100;
        const prevState = ag.liveState;
        ag.liveState = meta.liveState || "ACTIVE_IDLE";

        if (ag.liveState === "WAITING_APPROVAL" && prevState !== "WAITING_APPROVAL") {
          const seat = ag.app.meetingSeat || { x: 13.5, y: 4.5 };
          this._sendActorTo(ag, seat.x, seat.y);
          ag.bubbleText = "⏳ Gate Review";
        } else if (ag.liveState === "WORKING") {
          if (Math.hypot(ag.x - ag.app.deskTile.x, ag.y - ag.app.deskTile.y) > 0.6 && ag.path.length === 0) {
            this._sendActorTo(ag, ag.app.deskTile.x, ag.app.deskTile.y);
          }
          ag.bubbleText = "⚡ Running n8n";
        } else if (ag.liveState === "ERROR" || ag.liveState === "PAUSED") {
          this._sendActorTo(ag, ag.app.deskTile.x, ag.app.deskTile.y);
          ag.bubbleText = ag.liveState === "PAUSED" ? "⏸ Paused" : "⚠ Alert";
        }
      });
    }

    _syncLiveCouriers() {
      const demos = this.couriers.filter((c) => c.isDemo);
      const real = this.activeCases.slice(0, 5).map((cs, idx) => {
        const wp =
          window.PIPELINE_WAYPOINTS.find((w) => cs.currentStage && cs.currentStage.toLowerCase().includes(w.stage.replace("-", " "))) ||
          window.PIPELINE_WAYPOINTS.find((w) => (cs.completedStages || []).slice(-1)[0] === w.stage) ||
          window.PIPELINE_WAYPOINTS[Math.min(idx, window.PIPELINE_WAYPOINTS.length - 1)];
        return {
          id: cs.caseId,
          caseId: cs.caseId,
          clientName: cs.clientName,
          isDemo: false,
          x: wp.x + (idx % 2 === 0 ? -0.25 : 0.25),
          y: wp.y + 0.1,
          label: `${cs.caseId}: ${cs.currentStage}`,
          color: wp.color,
        };
      });
      this.couriers = [...real, ...demos];
    }

    _syncVisitors() {
      const slots = [
        { x: 10.6, y: 16.0 },
        { x: 13.4, y: 15.8 },
        { x: 10.6, y: 17.0 },
        { x: 13.4, y: 17.0 },
      ];
      const outfits = ["#0ea5e9", "#f43f5e", "#10b981", "#a855f7"];
      const list = this.activeCases.length
        ? this.activeCases.slice(0, 4)
        : [{ caseId: "WELCOME", clientName: "Guest Lobby" }];
      this.visitors = list.map((cs, i) => ({
        name: cs.clientName || cs.caseId,
        x: slots[i].x,
        y: slots[i].y,
        outfit: outfits[i % outfits.length],
        hair: i % 2 === 0 ? "#1e293b" : "#92400e",
        skin: i % 2 === 0 ? "#e0ac69" : "#f1c27d",
      }));
    }

    rebuildWalkGrid() {
      const cols = CFG.cols;
      const rows = CFG.rows;
      this.solidGrid = Array.from({ length: rows }, () => Array(cols).fill(false));
      // Outer void tiles at row 0 and col 0 are unwalkable (floor begins at 1..26, 1..17)
      for (let y = 0; y < rows; y++) {
        for (let x = 0; x < cols; x++) {
          if (x < 1 || y < 1 || x >= cols - 1 || y >= rows - 1) {
            this.solidGrid[y][x] = true;
          }
        }
      }
      // Build wall blocker map between tiles
      this.wallEdges.clear();
      WALLS.forEach((w) => {
        if (w.type === "door") return;
        if (w.y1 === w.y2) {
          const y = w.y1;
          for (let x = Math.min(w.x1, w.x2); x < Math.max(w.x1, w.x2); x++) {
            this.wallEdges.add(`H:${x},${y}`);
          }
        } else if (w.x1 === w.x2) {
          const x = w.x1;
          for (let y = Math.min(w.y1, w.y2); y < Math.max(w.y1, w.y2); y++) {
            this.wallEdges.add(`V:${x},${y}`);
          }
        }
      });

      // Mark solid furniture tiles
      const catByType = Object.fromEntries(CATALOG.map((c) => [c.type, c]));
      this.furniture.forEach((f) => {
        const spec = catByType[f.type];
        if (!spec || !spec.solid) return;
        for (let dy = 0; dy < (f.h || 1); dy++) {
          for (let dx = 0; dx < (f.w || 1); dx++) {
            const gx = Math.floor(f.x + dx);
            const gy = Math.floor(f.y + dy);
            if (gy >= 0 && gy < rows && gx >= 0 && gx < cols) {
              this.solidGrid[gy][gx] = true;
            }
          }
        }
      });
    }

    _canStep(x1, y1, x2, y2) {
      if (x2 < 1 || y2 < 1 || x2 >= CFG.cols - 1 || y2 >= CFG.rows - 1) return false;
      if (this.solidGrid[y2]?.[x2]) return false;
      if (x2 === x1 + 1 && y2 === y1) return !this.wallEdges.has(`V:${x2},${y1}`);
      if (x2 === x1 - 1 && y2 === y1) return !this.wallEdges.has(`V:${x1},${y1}`);
      if (y2 === y1 + 1 && x2 === x1) return !this.wallEdges.has(`H:${x1},${y2}`);
      if (y2 === y1 - 1 && x2 === x1) return !this.wallEdges.has(`H:${x1},${y1}`);
      return true;
    }

    findPath(sx, sy, gx, gy) {
      const start = { x: Math.max(1, Math.min(CFG.cols - 2, Math.floor(sx))), y: Math.max(1, Math.min(CFG.rows - 2, Math.floor(sy))) };
      let goal = { x: Math.max(1, Math.min(CFG.cols - 2, Math.floor(gx))), y: Math.max(1, Math.min(CFG.rows - 2, Math.floor(gy))) };

      // If goal is solid (e.g. a desk), pick nearest walkable neighbor
      if (this.solidGrid[goal.y]?.[goal.x]) {
        const dirs = [[0, 1], [0, -1], [1, 0], [-1, 0], [1, 1], [-1, 1]];
        for (const [dx, dy] of dirs) {
          const nx = goal.x + dx, ny = goal.y + dy;
          if (!this.solidGrid[ny]?.[nx]) {
            goal = { x: nx, y: ny };
            break;
          }
        }
      }
      if (this.solidGrid[goal.y]?.[goal.x]) return [];

      const key = (x, y) => `${x},${y}`;
      const open = [start];
      const came = new Map();
      const gScore = new Map([[key(start.x, start.y), 0]]);
      const fScore = new Map([[key(start.x, start.y), Math.abs(goal.x - start.x) + Math.abs(goal.y - start.y)]]);
      const closed = new Set();

      let guard = 0;
      while (open.length && guard++ < 900) {
        open.sort((a, b) => (fScore.get(key(a.x, a.y)) ?? 1e9) - (fScore.get(key(b.x, b.y)) ?? 1e9));
        const cur = open.shift();
        const ck = key(cur.x, cur.y);
        if (cur.x === goal.x && cur.y === goal.y) {
          const pts = [];
          let p = cur;
          while (p && (p.x !== start.x || p.y !== start.y)) {
            pts.unshift({ x: p.x + 0.5, y: p.y + 0.5 });
            p = came.get(key(p.x, p.y));
          }
          return pts;
        }
        closed.add(ck);
        const neigh = [
          [cur.x + 1, cur.y],
          [cur.x - 1, cur.y],
          [cur.x, cur.y + 1],
          [cur.x, cur.y - 1],
        ];
        for (const [nx, ny] of neigh) {
          const nk = key(nx, ny);
          if (closed.has(nk) || !this._canStep(cur.x, cur.y, nx, ny)) continue;
          const tg = (gScore.get(ck) ?? 1e9) + 1;
          if (tg < (gScore.get(nk) ?? 1e9)) {
            came.set(nk, cur);
            gScore.set(nk, tg);
            fScore.set(nk, tg + Math.abs(goal.x - nx) + Math.abs(goal.y - ny));
            if (!open.some((o) => o.x === nx && o.y === ny)) open.push({ x: nx, y: ny });
          }
        }
      }
      return [];
    }

    _sendActorTo(actor, tx, ty) {
      const path = this.findPath(actor.x, actor.y, tx, ty);
      if (path.length) {
        actor.path = path;
        actor.seated = false;
      }
    }

    /* ------------------------------------------------------------------ */
    /* Coordinate Projections (Continuous 360-degree Isometric)            */
    /* ------------------------------------------------------------------ */
    _yawRad() {
      return (this.yawDeg * Math.PI) / 180;
    }

    _rotDepth(tx, ty) {
      const a = this._yawRad();
      return (tx - CFG.cols / 2) * Math.sin(a) + (ty - CFG.rows / 2) * Math.cos(a);
    }

    tileToWorld(tx, ty) {
      if (this.mode === "isometric") {
        return this._iso(tx, ty, 0);
      }
      return {
        x: tx * PX_TILE,
        y: ty * PX_TILE,
      };
    }

    worldToTile(wx, wy) {
      if (this.mode === "isometric") {
        const a = this._yawRad();
        const u = wx / ISO_SCALE;
        const v = wy / (ISO_SCALE * ISO_PITCH);
        return {
          x: u * Math.cos(a) + v * Math.sin(a) + CFG.cols / 2,
          y: -u * Math.sin(a) + v * Math.cos(a) + CFG.rows / 2,
        };
      }
      return { x: wx / PX_TILE, y: wy / PX_TILE };
    }

    screenToTile(sx, sy) {
      const rect = this.canvas.getBoundingClientRect();
      const cx = sx - rect.left;
      const cy = sy - rect.top;
      const wx = (cx - rect.width / 2) / this.cam.zoom + this.cam.x;
      const wy = (cy - rect.height / 2) / this.cam.zoom + this.cam.y;
      return this.worldToTile(wx, wy);
    }

    /* ------------------------------------------------------------------ */
    /* Input Events                                                        */
    /* ------------------------------------------------------------------ */
    _bindEvents() {
      window.addEventListener("keydown", (e) => {
        if (["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement?.tagName)) return;
        const k = e.key.toLowerCase();
        this.keys[k] = true;
        if (["arrowup", "arrowdown", "arrowleft", "arrowright"].includes(k)) e.preventDefault();
        if (k === "e" && this.nearbyTarget && !this.editMode) {
          this._activateTarget(this.nearbyTarget);
        }
        if (k === "[" || k === "q") this.rotateIsoView(-15);
        if (k === "]") this.rotateIsoView(15);
        if (this.editMode && k === "r") this.rotateSelected();
        if (this.editMode && (k === "delete" || k === "backspace")) this.deleteSelected();
      });
      window.addEventListener("keyup", (e) => {
        this.keys[e.key.toLowerCase()] = false;
      });

      this.canvas.addEventListener("contextmenu", (e) => e.preventDefault());

      this.canvas.addEventListener("mousedown", (e) => {
        const tile = this.screenToTile(e.clientX, e.clientY);
        const gx = Math.floor(tile.x);
        const gy = Math.floor(tile.y);

        if (this.editMode && e.button === 0 && !e.shiftKey) {
          if (this.placeCatalogType) {
            this._placeItemAt(this.placeCatalogType, gx, gy);
            return;
          }
          const hit = this._findFurnitureAt(gx, gy);
          if (hit) {
            this.selectedFurnitureId = hit.id;
            this.draggingFurniture = true;
            this.cb.onSelectFurniture?.(hit);
            return;
          }
          this.selectedFurnitureId = null;
          this.cb.onSelectFurniture?.(null);
        }

        const wantOrbit =
          this.mode === "isometric" &&
          (e.button === 1 || e.shiftKey || (this.dragMode === "pan" && e.button === 2) || (this.dragMode === "orbit" && e.button === 0));

        if (wantOrbit) {
          this.orbiting = true;
          this.orbitStart = { x: e.clientX, yaw: this.yawDeg, moved: false };
          this.canvas.style.cursor = "ew-resize";
          return;
        }

        this.panning = true;
        this.panStart = { x: e.clientX, y: e.clientY, camX: this.cam.x, camY: this.cam.y, moved: false };
        this.canvas.style.cursor = "grabbing";
      });

      window.addEventListener("mousemove", (e) => {
        const tile = this.screenToTile(e.clientX, e.clientY);
        this.hoverTile = { x: Math.floor(tile.x), y: Math.floor(tile.y) };

        if (this.editMode && this.draggingFurniture && this.selectedFurnitureId) {
          const item = this.furniture.find((f) => f.id === this.selectedFurnitureId);
          if (item && this._canPlaceRect(this.hoverTile.x, this.hoverTile.y, item.w, item.h, item.id)) {
            item.x = this.hoverTile.x;
            item.y = this.hoverTile.y;
            this.rebuildWalkGrid();
          }
          return;
        }

        if (this.orbiting) {
          const dx = e.clientX - this.orbitStart.x;
          if (Math.abs(dx) > 3) this.orbitStart.moved = true;
          this.setYawDeg(this.orbitStart.yaw + dx * 0.45, true);
          return;
        }

        if (this.panning) {
          const dx = e.clientX - this.panStart.x;
          const dy = e.clientY - this.panStart.y;
          if (Math.hypot(dx, dy) > 5) {
            this.panStart.moved = true;
            this.followCeo = false;
            this.cam.x = this.panStart.camX - dx / this.cam.zoom;
            this.cam.y = this.panStart.camY - dy / this.cam.zoom;
          }
        }
      });

      window.addEventListener("mouseup", (e) => {
        if (this.editMode && this.draggingFurniture) {
          this.draggingFurniture = false;
          this._emitLayout();
          window.OfficeAudio.playPlace();
        }
        if (this.orbiting) {
          if (!this.orbitStart.moved && e.button === 0) {
            this._handleCanvasClick(e.clientX, e.clientY);
          }
          this.orbiting = false;
          this.canvas.style.cursor = this.dragMode === "orbit" ? "ew-resize" : "grab";
        }
        if (this.panning) {
          if (!this.panStart.moved && e.button === 0) {
            this._handleCanvasClick(e.clientX, e.clientY);
          }
          this.panning = false;
          this.canvas.style.cursor = this.dragMode === "orbit" ? "ew-resize" : "grab";
        }
      });

      this.canvas.addEventListener(
        "wheel",
        (e) => {
          e.preventDefault();
          const factor = e.deltaY < 0 ? 1.09 : 0.91;
          this.zoomBy(factor);
        },
        { passive: false }
      );

      if (this.minimap) {
        this.minimap.addEventListener("mousedown", (e) => {
          const rect = this.minimap.getBoundingClientRect();
          const tx = ((e.clientX - rect.left) / rect.width) * CFG.cols;
          const ty = ((e.clientY - rect.top) / rect.height) * CFG.rows;
          this.followCeo = false;
          this.focusTile(tx, ty);
        });
      }
    }

    _handleCanvasClick(sx, sy) {
      if (this.editMode) return;
      const tile = this.screenToTile(sx, sy);

      // 1. Check clicked agent
      for (const ag of this.agents) {
        if (Math.hypot(tile.x - ag.x, tile.y - ag.y) < 0.95) {
          this.cb.onAgentClick?.(ag);
          return;
        }
      }

      // 2. Check clicked interactive room furniture (Whiteboard, Approval Desk, Reception)
      const hitF = this._findFurnitureAt(Math.floor(tile.x), Math.floor(tile.y));
      if (hitF && hitF.type === "whiteboard") {
        this.cb.onRoomAction?.("approvals", ROOMS.find((r) => r.id === "boardroom"));
        return;
      }

      // 3. Walk CEO there if walkable tile!
      const gx = Math.floor(tile.x);
      const gy = Math.floor(tile.y);
      if (gx >= 1 && gy >= 1 && gx < CFG.cols - 1 && gy < CFG.rows - 1) {
        if (this.solidGrid[gy]?.[gx]) {
          const room = ROOMS.find((r) => gx >= r.x && gx < r.x + r.w && gy >= r.y && gy < r.y + r.h);
          if (room) {
            if (room.agentName) {
              const ag = this.agents.find((a) => a.name === room.agentName);
              if (ag) this.cb.onAgentClick?.(ag);
            } else if (room.action) {
              this.cb.onRoomAction?.(room.action, room);
            }
          }
          return;
        }
        const path = this.findPath(this.ceo.x, this.ceo.y, gx, gy);
        if (path.length) {
          this.ceo.path = path;
          this.ceo.seated = false;
          this.walkTarget = { x: gx + 0.5, y: gy + 0.5, ttl: 1.0 };
        }
      }
    }

    _activateTarget(target) {
      if (target.kind === "agent") this.cb.onAgentClick?.(target.agent);
      if (target.kind === "room") this.cb.onRoomAction?.(target.room.action, target.room);
    }

    _findFurnitureAt(gx, gy) {
      for (let i = this.furniture.length - 1; i >= 0; i--) {
        const f = this.furniture[i];
        if (gx >= f.x && gx < f.x + (f.w || 1) && gy >= f.y && gy < f.y + (f.h || 1)) {
          return f;
        }
      }
      return null;
    }

    _canPlaceRect(gx, gy, w, h, ignoreId = null) {
      if (gx < 1 || gy < 1 || gx + w > CFG.cols - 1 || gy + h > CFG.rows - 1) return false;
      const catByType = Object.fromEntries(CATALOG.map((c) => [c.type, c]));
      for (const f of this.furniture) {
        if (f.id === ignoreId) continue;
        const spec = catByType[f.type];
        if (!spec || !spec.solid) continue;
        if (gx < f.x + f.w && gx + w > f.x && gy < f.y + f.h && gy + h > f.y) return false;
      }
      return true;
    }

    _placeItemAt(type, gx, gy) {
      const spec = CATALOG.find((c) => c.type === type);
      if (!spec) return;
      if (spec.solid && !this._canPlaceRect(gx, gy, spec.w, spec.h)) return;
      if (gx < 1 || gy < 1 || gx + spec.w > CFG.cols - 1 || gy + spec.h > CFG.rows - 1) return;
      const newItem = {
        id: "f-" + Date.now() + "-" + Math.floor(Math.random() * 999),
        type: spec.type,
        x: gx,
        y: gy,
        w: spec.w,
        h: spec.h,
        rot: 0,
      };
      this.furniture.push(newItem);
      this.selectedFurnitureId = newItem.id;
      this.rebuildWalkGrid();
      this._emitLayout();
      window.OfficeAudio.playPlace();
    }

    _emitLayout() {
      this.cb.onLayoutChange?.(this.getFurniture());
    }

    /* ------------------------------------------------------------------ */
    /* Simulation Loop                                                     */
    /* ------------------------------------------------------------------ */
    _loop(ts) {
      const dt = Math.min(0.05, (ts - this._lastTs) / 1000);
      this._lastTs = ts;
      this.time += dt;
      this._update(dt);
      this._render();
      this._raf = requestAnimationFrame((t) => this._loop(t));
    }

    _update(dt) {
      // Smooth continuous 360-degree camera interpolation toward targetYawDeg
      const yawDiff = ((this.targetYawDeg - this.yawDeg + 540) % 360) - 180;
      if (Math.abs(yawDiff) > 0.15) {
        this.yawDeg = ((this.yawDeg + yawDiff * Math.min(1, dt * 11)) % 360 + 360) % 360;
      } else {
        this.yawDeg = this.targetYawDeg;
      }

      this._updateCeo(dt);
      this._updateAgents(dt);
      this._updatePets(dt);
      this._updateCouriers(dt);
      this._updateParticles(dt);

      // Proximity check for CEO interaction prompt
      let best = null;
      let bestDist = 1.9;
      for (const ag of this.agents) {
        const d = Math.hypot(this.ceo.x - ag.x, this.ceo.y - ag.y);
        if (d < bestDist) {
          bestDist = d;
          best = { kind: "agent", agent: ag, label: `Press E or Click — Chat with ${ag.shortName}` };
        }
      }
      if (!best) {
        const ceoRoom = ROOMS.find((r) => this.ceo.x >= r.x && this.ceo.x < r.x + r.w && this.ceo.y >= r.y && this.ceo.y < r.y + r.h);
        if (ceoRoom && (ceoRoom.id === "boardroom" || ceoRoom.id === "ceo-suite") && this.pendingApprovals.length > 0) {
          best = { kind: "room", room: ceoRoom, label: `Press E — Open ${this.pendingApprovals.length} Pending CEO Gate(s)` };
        } else if (ceoRoom && ceoRoom.id === "reception") {
          best = { kind: "room", room: ceoRoom, label: `Press E — Launch New Client Case` };
        }
      }
      if ((best?.label || "") !== (this.nearbyTarget?.label || "")) {
        this.cb.onProximityChange?.(best);
      }
      this.nearbyTarget = best;

      if (this.followCeo) {
        this.focusTile(this.ceo.x, this.ceo.y);
      }
    }

    _updateCeo(dt) {
      let vx = 0, vy = 0;
      if (this.keys["w"] || this.keys["arrowup"]) vy -= 1;
      if (this.keys["s"] || this.keys["arrowdown"]) vy += 1;
      if (this.keys["a"] || this.keys["arrowleft"]) vx -= 1;
      if (this.keys["d"] || this.keys["arrowright"]) vx += 1;

      if (vx !== 0 || vy !== 0) {
        this.ceo.path = [];
        this.walkTarget = null;
        if (this.mode === "isometric") {
          const a = this._yawRad();
          const du = vx;
          const dv = vy;
          vx = du * Math.cos(a) + dv * Math.sin(a);
          vy = -du * Math.sin(a) + dv * Math.cos(a);
        }
        const len = Math.hypot(vx, vy) || 1;
        const speed = 4.6 * dt;
        const nx = this.ceo.x + (vx / len) * speed;
        const ny = this.ceo.y + (vy / len) * speed;
        if (this._tileWalkableFloat(nx, this.ceo.y)) this.ceo.x = nx;
        if (this._tileWalkableFloat(this.ceo.x, ny)) this.ceo.y = ny;
        this.ceo.moving = true;
        this.ceo.seated = false;
        this.ceo.walkCycle += dt * 10;
        this.ceo.dir = Math.abs(vx) > Math.abs(vy) ? (vx > 0 ? 3 : 1) : vy > 0 ? 0 : 2;
        window.OfficeAudio.playStep();
      } else if (this.ceo.path.length) {
        this._followPath(this.ceo, 4.4, dt, true);
      } else {
        this.ceo.moving = false;
      }
      if (this.walkTarget) {
        this.walkTarget.ttl -= dt;
        if (this.walkTarget.ttl <= 0) this.walkTarget = null;
      }
    }

    _tileWalkableFloat(fx, fy) {
      const gx = Math.floor(fx), gy = Math.floor(fy);
      if (gx < 1 || gy < 1 || gx >= CFG.cols - 1 || gy >= CFG.rows - 1) return false;
      if (this.solidGrid[gy]?.[gx]) return false;
      const curX = Math.floor(this.ceo.x), curY = Math.floor(this.ceo.y);
      if (gx !== curX || gy !== curY) {
        return this._canStep(curX, curY, gx, gy);
      }
      return true;
    }

    _followPath(actor, speed, dt, isCeo = false) {
      if (!actor.path.length) {
        actor.moving = false;
        return;
      }
      const next = actor.path[0];
      const dx = next.x - actor.x;
      const dy = next.y - actor.y;
      const dist = Math.hypot(dx, dy);
      if (dist < 0.08) {
        actor.x = next.x;
        actor.y = next.y;
        actor.path.shift();
        if (!actor.path.length) {
          actor.moving = false;
          if (!isCeo && Math.hypot(actor.x - actor.app.deskTile.x, actor.y - actor.app.deskTile.y) < 0.7) {
            actor.seated = true;
            actor.dir = 2;
          }
        }
        return;
      }
      const step = Math.min(dist, speed * dt);
      actor.x += (dx / dist) * step;
      actor.y += (dy / dist) * step;
      actor.moving = true;
      actor.seated = false;
      actor.walkCycle += dt * 9;
      actor.dir = Math.abs(dx) > Math.abs(dy) ? (dx > 0 ? 3 : 1) : dy > 0 ? 0 : 2;
      if (isCeo) window.OfficeAudio.playStep();
    }

    _updateAgents(dt) {
      const loungeSpots = [
        { x: 20.5, y: 2.5, text: "☕ Espresso break" },
        { x: 22.5, y: 2.5, text: "💧 Water cooler" },
        { x: 24.5, y: 3.5, text: "🔥 Warming up" },
        { x: 13.5, y: 4.5, text: "📋 Checking KPIs" },
      ];
      for (const ag of this.agents) {
        if (ag.highlightTimer > 0) ag.highlightTimer -= dt;
        if (ag.path.length) {
          this._followPath(ag, 2.6, dt);
          continue;
        }
        if (ag.liveState === "WORKING") {
          ag.seated = true;
          ag.dir = 2;
          if (Math.hypot(this.ceo.x - ag.x, this.ceo.y - ag.y) < 4.5 && Math.random() < dt * 2.5) {
            window.OfficeAudio.playType();
          }
          continue;
        }
        if (ag.liveState !== "ACTIVE_IDLE") continue;

        ag.wanderTimer -= dt;
        if (ag.wanderTimer <= 0) {
          ag.wanderTimer = 14 + Math.random() * 18;
          const atDesk = Math.hypot(ag.x - ag.app.deskTile.x, ag.y - ag.app.deskTile.y) < 0.8;
          if (atDesk && Math.random() < 0.55) {
            const spot = loungeSpots[Math.floor(Math.random() * loungeSpots.length)];
            this._sendActorTo(ag, spot.x, spot.y);
            ag.bubbleText = spot.text;
          } else {
            this._sendActorTo(ag, ag.app.deskTile.x, ag.app.deskTile.y);
            ag.bubbleText = "";
          }
        }
      }
    }

    _updatePets(dt) {
      const bounds = [
        { x: 21.5, y: 4.5 },
        { x: 23.5, y: 2.5 },
        { x: 13.5, y: 6.5 },
        { x: 10.5, y: 6.5 },
        { x: 22.5, y: 4.5 },
        { x: 12.0, y: 15.5 },
      ];
      for (const p of this.pets) {
        p.frame += dt * 6;
        if (p.path.length) {
          const nxt = p.path[0];
          const dx = nxt.x - p.x, dy = nxt.y - p.y;
          const d = Math.hypot(dx, dy);
          if (d < 0.08) {
            p.x = nxt.x;
            p.y = nxt.y;
            p.path.shift();
          } else {
            const s = Math.min(d, 1.8 * dt);
            p.x += (dx / d) * s;
            p.y += (dy / d) * s;
            p.dir = dx >= 0 ? 1 : -1;
          }
        } else {
          p.timer -= dt;
          if (p.timer <= 0) {
            p.timer = 6 + Math.random() * 10;
            const tgt = bounds[Math.floor(Math.random() * bounds.length)];
            p.path = this.findPath(p.x, p.y, tgt.x, tgt.y);
          }
        }
      }
    }

    _updateCouriers(dt) {
      const wps = window.PIPELINE_WAYPOINTS;
      for (let i = this.couriers.length - 1; i >= 0; i--) {
        const c = this.couriers[i];
        if (!c.isDemo) continue;
        const cur = wps[c.wpIndex];
        const nxt = wps[c.wpIndex + 1];
        if (!nxt) {
          this.triggerConfetti(cur.x, cur.y);
          this.couriers.splice(i, 1);
          continue;
        }
        c.progress += dt * 0.72;
        if (c.progress >= 1) {
          c.wpIndex++;
          c.progress = 0;
          c.label = wps[c.wpIndex].label;
          c.color = wps[c.wpIndex].color;
          c.x = wps[c.wpIndex].x;
          c.y = wps[c.wpIndex].y;
        } else {
          c.x = cur.x + (nxt.x - cur.x) * c.progress;
          c.y = cur.y + (nxt.y - cur.y) * c.progress;
        }
      }
    }

    _updateParticles(dt) {
      // Spawn fireplace embers & espresso steam
      if (Math.random() < dt * 8) {
        this.particles.push({ x: 24.9 + (Math.random() - 0.5) * 0.6, y: 1.5, z: 0.4, vz: 0.9 + Math.random() * 0.7, life: 1.1, maxLife: 1.1, kind: "ember" });
      }
      if (Math.random() < dt * 4) {
        this.particles.push({ x: 20.6, y: 1.4, z: 0.8, vz: 0.7, life: 1.2, maxLife: 1.2, kind: "steam" });
      }
      for (let i = this.particles.length - 1; i >= 0; i--) {
        const p = this.particles[i];
        p.life -= dt;
        p.z += p.vz * dt;
        if (p.life <= 0) this.particles.splice(i, 1);
      }
      for (let i = this.confetti.length - 1; i >= 0; i--) {
        const c = this.confetti[i];
        c.life -= dt;
        c.x += c.vx * dt * 0.35;
        c.y += c.vy * dt * 0.35;
        c.vy += 6 * dt;
        if (c.life <= 0) this.confetti.splice(i, 1);
      }
    }

    _resolvedLighting() {
      if (this.lighting !== "auto") return this.lighting;
      const hr = new Date().getHours();
      if (hr >= 5 && hr < 8) return "dawn";
      if (hr >= 8 && hr < 17) return "day";
      if (hr >= 17 && hr < 20) return "sunset";
      return "night";
    }

    /* ------------------------------------------------------------------ */
    /* Main Render Dispatch                                                */
    /* ------------------------------------------------------------------ */
    _render() {
      const canvas = this.canvas;
      const dpr = window.devicePixelRatio || 1;
      const cw = canvas.clientWidth || window.innerWidth;
      const ch = canvas.clientHeight || window.innerHeight;
      if (canvas.width !== Math.floor(cw * dpr) || canvas.height !== Math.floor(ch * dpr)) {
        canvas.width = Math.floor(cw * dpr);
        canvas.height = Math.floor(ch * dpr);
      }
      const ctx = this.ctx;
      ctx.save();
      ctx.scale(dpr, dpr);

      const phase = this._resolvedLighting();
      this._drawBackgroundSky(ctx, cw, ch, phase);

      ctx.save();
      ctx.translate(cw / 2, ch / 2);
      ctx.scale(this.cam.zoom, this.cam.zoom);
      ctx.translate(-this.cam.x, -this.cam.y);

      if (this.mode === "isometric") {
        this._renderIsometricWorld(ctx, phase);
      } else {
        this._renderPixelWorld(ctx, phase);
      }

      ctx.restore();
      this._drawAmbientOverlay(ctx, cw, ch, phase);
      ctx.restore();

      this._renderMinimap();
    }

    _drawBackgroundSky(ctx, cw, ch, phase) {
      const grad = ctx.createLinearGradient(0, 0, 0, ch);
      if (phase === "dawn") {
        grad.addColorStop(0, "#1e1b4b");
        grad.addColorStop(0.55, "#4c1d95");
        grad.addColorStop(1, "#0f172a");
      } else if (phase === "day") {
        grad.addColorStop(0, "#0c1b33");
        grad.addColorStop(1, "#091121");
      } else if (phase === "sunset") {
        grad.addColorStop(0, "#1f1235");
        grad.addColorStop(0.6, "#3b1d4a");
        grad.addColorStop(1, "#0b1020");
      } else {
        grad.addColorStop(0, "#050914");
        grad.addColorStop(1, "#091021");
      }
      ctx.fillStyle = grad;
      ctx.fillRect(0, 0, cw, ch);
    }

    _drawAmbientOverlay(ctx, cw, ch, phase) {
      if (phase === "night") {
        ctx.fillStyle = "rgba(8, 15, 42, 0.24)";
        ctx.fillRect(0, 0, cw, ch);
      } else if (phase === "sunset") {
        ctx.fillStyle = "rgba(245, 118, 60, 0.08)";
        ctx.fillRect(0, 0, cw, ch);
      } else if (phase === "dawn") {
        ctx.fillStyle = "rgba(167, 139, 250, 0.08)";
        ctx.fillRect(0, 0, cw, ch);
      }
    }

    /* ================================================================== */
    /* MODE A: ISOMETRIC 2.5D ILLUSTRATED STUDIO (References 1-3)          */
    /* ================================================================== */
    _iso(tx, ty, tz = 0) {
      const a = this._yawRad();
      const dx = tx - CFG.cols / 2;
      const dy = ty - CFG.rows / 2;
      const u = dx * Math.cos(a) - dy * Math.sin(a);
      const v = dx * Math.sin(a) + dy * Math.cos(a);
      return {
        x: u * ISO_SCALE,
        y: v * ISO_SCALE * ISO_PITCH - tz,
      };
    }

    _isoPoly(ctx, pts, fill, stroke, lw = 1) {
      ctx.beginPath();
      ctx.moveTo(pts[0].x, pts[0].y);
      for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i].x, pts[i].y);
      ctx.closePath();
      if (fill) {
        ctx.fillStyle = fill;
        ctx.fill();
      }
      if (stroke) {
        ctx.strokeStyle = stroke;
        ctx.lineWidth = lw;
        ctx.stroke();
      }
    }

    _isoBox(ctx, tx, ty, w, h, height, topCol, leftCol, rightCol, stroke = "#1e293b") {
      const zBot = height < 0 ? height : 0;
      const zTop = height < 0 ? 0 : height;
      const a = this._yawRad();
      const sinA = Math.sin(a);
      const cosA = Math.cos(a);

      const t0 = this._iso(tx, ty, zTop);
      const t1 = this._iso(tx + w, ty, zTop);
      const t2 = this._iso(tx + w, ty + h, zTop);
      const t3 = this._iso(tx, ty + h, zTop);
      const b0 = this._iso(tx, ty, zBot);
      const b1 = this._iso(tx + w, ty, zBot);
      const b2 = this._iso(tx + w, ty + h, zBot);
      const b3 = this._iso(tx, ty + h, zBot);

      // Draw whichever vertical faces point toward the camera (dot(normal, eyeVec) > 0)
      if (-cosA > 0.005) this._isoPoly(ctx, [t0, t1, b1, b0], leftCol, stroke, 1.05);
      if (sinA > 0.005) this._isoPoly(ctx, [t1, t2, b2, b1], rightCol, stroke, 1.05);
      if (cosA > 0.005) this._isoPoly(ctx, [t3, t2, b2, b3], leftCol, stroke, 1.05);
      if (-sinA > 0.005) this._isoPoly(ctx, [t0, t3, b3, b0], rightCol, stroke, 1.05);
      this._isoPoly(ctx, [t0, t1, t2, t3], topCol, stroke, 1.05);
    }

    _renderIsometricWorld(ctx, phase) {
      // 1. Outdoor Pine Garden Terrace behind Coffee Lounge (Images 1 & 3)
      this._drawIsoOutdoorGarden(ctx, phase);

      // 2. Floor Slab & Room Tiles
      this._isoBox(ctx, 1, 1, CFG.cols - 2, CFG.rows - 2, -10, "#1e293b", "#0f172a", "#172554", "#334155");
      for (let y = 1; y < CFG.rows - 1; y++) {
        for (let x = 1; x < CFG.cols - 1; x++) {
          const room = ROOMS.find((r) => x >= r.x && x < r.x + r.w && y >= r.y && y < r.y + r.h);
          const { fill, line } = this._floorPalette(room?.floor || "hall", x, y);
          const pts = [this._iso(x, y), this._iso(x + 1, y), this._iso(x + 1, y + 1), this._iso(x, y + 1)];
          this._isoPoly(ctx, pts, fill, line, 0.7);
        }
      }

      // 3. Colored Room Zone Borders & Floor Labels (Gather/Onlineboard look!)
      ROOMS.forEach((r) => {
        const pts = [this._iso(r.x + 0.08, r.y + 0.08), this._iso(r.x + r.w - 0.08, r.y + 0.08), this._iso(r.x + r.w - 0.08, r.y + r.h - 0.08), this._iso(r.x + 0.08, r.y + r.h - 0.08)];
        ctx.save();
        ctx.strokeStyle = r.accent;
        ctx.globalAlpha = 0.78;
        ctx.lineWidth = 2.4;
        ctx.beginPath();
        ctx.moveTo(pts[0].x, pts[0].y);
        pts.slice(1).forEach((p) => ctx.lineTo(p.x, p.y));
        ctx.closePath();
        ctx.stroke();

        // Angled Floor Label
        const lblPos = this._iso(r.x + r.w * 0.5, r.y + r.h * 0.5 + (r.h > 4 ? 1.2 : 0.7));
        ctx.globalAlpha = 0.92;
        ctx.font = "700 11px Inter, sans-serif";
        ctx.textAlign = "center";
        ctx.fillStyle = "rgba(15, 23, 42, 0.72)";
        const tw = ctx.measureText(r.shortTitle).width + 14;
        ctx.fillRect(lblPos.x - tw / 2, lblPos.y - 10, tw, 16);
        ctx.fillStyle = r.accent;
        ctx.fillText(r.shortTitle.toUpperCase(), lblPos.x, lblPos.y + 2);
        ctx.restore();
      });

      // 4. Flat Rugs (drawn before depth-sorted solids)
      this.furniture
        .filter((f) => f.type === "rug")
        .forEach((f) => {
          const pts = [this._iso(f.x + 0.05, f.y + 0.05, 1), this._iso(f.x + f.w - 0.05, f.y + 0.05, 1), this._iso(f.x + f.w - 0.05, f.y + f.h - 0.05, 1), this._iso(f.x + 0.05, f.y + f.h - 0.05, 1)];
          this._isoPoly(ctx, pts, f.tint || "#1e3a8a", "#e2e8f0", 1);
          const inner = [this._iso(f.x + 0.22, f.y + 0.22, 1.5), this._iso(f.x + f.w - 0.22, f.y + 0.22, 1.5), this._iso(f.x + f.w - 0.22, f.y + f.h - 0.22, 1.5), this._iso(f.x + 0.22, f.y + f.h - 0.22, 1.5)];
          this._isoPoly(ctx, inner, null, "rgba(255,255,255,0.28)", 1);
        });

      // 5. Walk Target Ring
      if (this.walkTarget) {
        const p = this._iso(this.walkTarget.x, this.walkTarget.y, 2);
        ctx.save();
        ctx.strokeStyle = "#38bdf8";
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.ellipse(p.x, p.y, 14 * (1 - (1 - this.walkTarget.ttl) * 0.3), 7 * (1 - (1 - this.walkTarget.ttl) * 0.3), 0, 0, Math.PI * 2);
        ctx.stroke();
        ctx.restore();
      }

      // 6. Depth-sorted Drawables: Trees + Walls + Furniture + Actors + Pets + Visitors + Couriers
      const drawables = [];

      [[21.5, -1.0], [24.2, -1.1], [27.8, 0.8], [28.0, 3.8]].forEach(([px, py]) => {
        drawables.push({
          depth: this._rotDepth(px, py) - 0.1,
          draw: () => this._drawIsoPineTree(ctx, px, py),
        });
      });

      WALLS.forEach((w) => {
        const depth = this._rotDepth((w.x1 + w.x2) / 2, (w.y1 + w.y2) / 2) - 0.2;
        drawables.push({ depth, draw: () => this._drawIsoWall(ctx, w, phase) });
      });

      this.furniture
        .filter((f) => f.type !== "rug")
        .forEach((f) => {
          const depth = this._rotDepth(f.x + f.w * 0.5, f.y + f.h * 0.5);
          drawables.push({ depth, draw: () => this._drawIsoFurniture(ctx, f, phase) });
        });

      const allActors = [...this.agents, this.ceo];
      allActors.forEach((a) => {
        drawables.push({ depth: this._rotDepth(a.x, a.y) + 0.15, draw: () => this._drawIsoActor(ctx, a) });
      });

      this.pets.forEach((p) => {
        drawables.push({ depth: this._rotDepth(p.x, p.y) + 0.1, draw: () => this._drawIsoPet(ctx, p) });
      });

      this.visitors.forEach((v) => {
        drawables.push({ depth: this._rotDepth(v.x, v.y) + 0.12, draw: () => this._drawIsoVisitor(ctx, v) });
      });

      this.couriers.slice(0, 3).forEach((c) => {
        drawables.push({ depth: this._rotDepth(c.x, c.y) + 0.35, draw: () => this._drawIsoCourier(ctx, c) });
      });

      drawables.sort((a, b) => a.depth - b.depth);
      drawables.forEach((d) => d.draw());

      // 7. Particles & Confetti & Editor Ghost
      this._drawIsoParticles(ctx);
      if (this.editMode) this._drawIsoEditGhost(ctx);
    }

    _floorPalette(floor, x, y) {
      const chk = (x + y) % 2 === 0;
      if (floor === "parquet") return { fill: chk ? "#d6b083" : "#cca373", line: "#b58958" };
      if (floor === "lounge") return { fill: chk ? "#b8875a" : "#ab7a4d", line: "#94643a" };
      if (floor === "carpet") return { fill: chk ? "#c7cdd9" : "#bec5d2", line: "#a8b1c2" };
      if (floor === "tile") return { fill: chk ? "#e2e8f0" : "#d8e0eb", line: "#cbd5e1" };
      return { fill: chk ? "#cbd5e1" : "#c1cbd8", line: "#b2becd" };
    }

    _drawIsoOutdoorGarden(ctx, phase) {
      // Grounded 3D isometric grass terrace outside Coffee Lounge (no floating sky billboard)
      this._isoBox(ctx, 19.5, -2.2, 9.5, 8.2, -10, "#3f6212", "#29410b", "#1a2e05", "#14532d");
      const pts = [this._iso(20.0, -1.8, 0.5), this._iso(28.5, -1.8, 0.5), this._iso(28.5, 5.6, 0.5), this._iso(20.0, 5.6, 0.5)];
      this._isoPoly(ctx, pts, null, "rgba(134, 239, 172, 0.25)", 1.5);
    }

    _drawIsoPineTree(ctx, px, py) {
      const base = this._iso(px, py, 0);
      ctx.fillStyle = "rgba(0,0,0,0.25)";
      ctx.beginPath();
      ctx.ellipse(base.x, base.y + 2, 16, 8, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = "#5c3a21";
      ctx.fillRect(base.x - 4, base.y - 16, 8, 16);
      [["#166534", 16, 26], ["#15803d", 28, 22], ["#22c55e", 40, 16]].forEach(([col, hOff, w]) => {
        ctx.beginPath();
        ctx.moveTo(base.x, base.y - hOff - 28);
        ctx.lineTo(base.x + w, base.y - hOff);
        ctx.lineTo(base.x - w, base.y - hOff);
        ctx.closePath();
        ctx.fillStyle = col;
        ctx.fill();
        ctx.strokeStyle = "#052e16";
        ctx.lineWidth = 1;
        ctx.stroke();
      });
    }

    _drawIsoWall(ctx, w, phase) {
      const aRad = this._yawRad();
      const sinA = Math.sin(aRad);
      const cosA = Math.cos(aRad);

      let nx = 0, ny = 0, isPerim = false;
      if (w.y1 === 1 && w.y2 === 1) { ny = -1; isPerim = true; }
      else if (w.y1 === 18 && w.y2 === 18) { ny = 1; isPerim = true; }
      else if (w.x1 === 1 && w.x2 === 1) { nx = -1; isPerim = true; }
      else if (w.x1 === 27 && w.x2 === 27) { nx = 1; isPerim = true; }

      const dot = nx * sinA + ny * cosA;
      const isFrontPerim = isPerim && dot > 0.08;
      const isBackPerim = isPerim && dot <= -0.08;

      const h = isFrontPerim ? (w.type === "door" ? 20 : 12) : w.type === "glass" ? 36 : 46;
      const a = this._iso(w.x1, w.y1, 0);
      const b = this._iso(w.x2, w.y2, 0);
      const at = this._iso(w.x1, w.y1, h);
      const bt = this._iso(w.x2, w.y2, h);

      if (w.type === "door") {
        this._isoPoly(ctx, [at, bt, b, a], "rgba(56, 189, 248, 0.25)", "#0284c7", 2);
        return;
      }
      if (w.type === "glass") {
        this._isoPoly(ctx, [at, bt, b, a], "rgba(186, 230, 253, 0.24)", "#475569", 1.5);
        ctx.beginPath();
        ctx.moveTo(at.x, at.y);
        ctx.lineTo(bt.x, bt.y);
        ctx.strokeStyle = "#1e293b";
        ctx.lineWidth = 2.4;
        ctx.stroke();
        return;
      }
      const wallCol = w.y1 === w.y2 ? "#f1e4c8" : "#e2d1b0";
      this._isoPoly(ctx, [at, bt, b, a], wallCol, "#334155", 1.3);
      const b1t = this._iso(w.x1, w.y1, isFrontPerim ? 4 : 6);
      const b2t = this._iso(w.x2, w.y2, isFrontPerim ? 4 : 6);
      this._isoPoly(ctx, [b1t, b2t, b, a], "#92400e", null, 0);

      // Wall clocks & framed art only when North wall (y=1) is a back wall (Views 0 & 1)
      if (isBackPerim && w.y1 === 1 && w.y2 === 1 && w.x1 === 1) {
        this._drawIsoWallClock(ctx, 4.5, 1, 28);
        this._drawIsoFramedArt(ctx, 6.2, 1, 26, "#3b82f6");
        this._drawIsoWallClock(ctx, 11.2, 1, 28);
        this._drawIsoFramedArt(ctx, 16.5, 1, 26, "#10b981");
      }
    }

    _drawIsoWallClock(ctx, tx, ty, tz) {
      const c = this._iso(tx, ty + 0.04, tz);
      const now = new Date();
      const minA = (now.getMinutes() / 60) * Math.PI * 2 - Math.PI / 2;
      const hrA = ((now.getHours() % 12) / 12) * Math.PI * 2 - Math.PI / 2;
      ctx.save();
      ctx.fillStyle = "#f8fafc";
      ctx.strokeStyle = "#b45309";
      ctx.lineWidth = 2.2;
      ctx.beginPath();
      ctx.arc(c.x, c.y, 7.5, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      ctx.strokeStyle = "#0f172a";
      ctx.lineWidth = 1.4;
      ctx.beginPath();
      ctx.moveTo(c.x, c.y);
      ctx.lineTo(c.x + Math.cos(hrA) * 4, c.y + Math.sin(hrA) * 4);
      ctx.moveTo(c.x, c.y);
      ctx.lineTo(c.x + Math.cos(minA) * 5.5, c.y + Math.sin(minA) * 5.5);
      ctx.stroke();
      ctx.restore();
    }

    _drawIsoFramedArt(ctx, tx, ty, tz, accent) {
      const c = this._iso(tx, ty + 0.04, tz);
      ctx.save();
      ctx.fillStyle = "#78350f";
      ctx.fillRect(c.x - 10, c.y - 8, 20, 14);
      ctx.fillStyle = "#bae6fd";
      ctx.fillRect(c.x - 8, c.y - 6, 16, 10);
      ctx.fillStyle = accent;
      ctx.beginPath();
      ctx.moveTo(c.x - 8, c.y + 4);
      ctx.lineTo(c.x - 2, c.y - 3);
      ctx.lineTo(c.x + 8, c.y + 4);
      ctx.fill();
      ctx.restore();
    }

    _drawIsoFurniture(ctx, f, phase) {
      const isSelected = this.editMode && this.selectedFurnitureId === f.id;
      const glow = phase === "night" || phase === "sunset";

      if (f.type === "exec_desk" || f.type === "desk") {
        const isExec = f.type === "exec_desk";
        const top = isExec ? "#9a5b32" : "#d8c3a5";
        const left = isExec ? "#7c4521" : "#bca483";
        const right = isExec ? "#653618" : "#a38b6b";
        this._isoBox(ctx, f.x + 0.08, f.y + 0.12, f.w - 0.16, f.h - 0.24, 22, top, left, right);
        // Dual Monitors + animated scrolling code/chart lines
        for (let m = 0; m < (isExec ? 2 : 1); m++) {
          const mx = f.x + 0.35 + m * 0.65;
          const my = f.y + 0.35;
          this._isoBox(ctx, mx, my, 0.48, 0.12, 37, "#1e293b", "#0f172a", "#020617");
          const scr = this._iso(mx + 0.24, my + 0.08, 30);
          ctx.fillStyle = glow ? "#38bdf8" : "#0ea5e9";
          ctx.fillRect(scr.x - 10, scr.y - 7, 20, 11);
          // Scrolling terminal / chart lines
          const scroll = Math.floor(this.time * 4) % 3;
          ctx.fillStyle = "#e0f2fe";
          ctx.fillRect(scr.x - 8, scr.y - 5 + scroll * 2, 11, 1.5);
          ctx.fillStyle = "#86efac";
          ctx.fillRect(scr.x - 8, scr.y - 1, 14, 1.5);
          if (glow) {
            ctx.fillStyle = "rgba(56, 189, 248, 0.18)";
            ctx.beginPath();
            ctx.arc(scr.x, scr.y, 24, 0, Math.PI * 2);
            ctx.fill();
          }
        }
      } else if (f.type === "conf_table") {
        this._isoBox(ctx, f.x + 0.15, f.y + 0.15, f.w - 0.3, f.h - 0.3, 21, "#a16236", "#7c4722", "#633617");
        // Laptops on conference table (Image 1!)
        [[0.6, 0.45], [2.4, 0.45], [1.1, 1.3], [2.6, 1.3]].forEach(([dx, dy]) => {
          this._isoBox(ctx, f.x + dx, f.y + dy, 0.42, 0.32, 24, "#cbd5e1", "#64748b", "#475569");
        });
      } else if (f.type === "chair") {
        const tint = f.tint || "#475569";
        this._isoBox(ctx, f.x + 0.26, f.y + 0.26, 0.48, 0.48, 13, tint, "#334155", "#1e293b");
        this._isoBox(ctx, f.x + 0.26, f.y + 0.62, 0.48, 0.14, 26, tint, "#334155", "#1e293b");
      } else if (f.type === "sofa") {
        const tint = f.tint || "#d97706";
        this._isoBox(ctx, f.x + 0.08, f.y + 0.15, f.w - 0.16, 0.72, 16, tint, "#78350f", "#451a03");
        this._isoBox(ctx, f.x + 0.08, f.y + 0.15, f.w - 0.16, 0.2, 27, tint, "#92400e", "#451a03");
      } else if (f.type === "whiteboard") {
        this._isoBox(ctx, f.x + 0.1, f.y + 0.35, f.w - 0.2, 0.16, 52, "#f8fafc", "#e2e8f0", "#cbd5e1");
        const c = this._iso(f.x + f.w * 0.5, f.y + 0.45, 36);
        ctx.save();
        ctx.fillStyle = "#0f172a";
        ctx.font = "700 9px Inter, sans-serif";
        ctx.textAlign = "center";
        ctx.fillText("AL SAKR KPI", c.x, c.y - 4);
        ctx.fillStyle = this.pendingApprovals.length ? "#d97706" : "#10b981";
        ctx.font = "600 8px Inter, sans-serif";
        ctx.fillText(`${this.pendingApprovals.length} Gates | ${this.activeCases.length} Active`, c.x, c.y + 7);
        ctx.restore();
      } else if (f.type === "fireplace") {
        // Stone hearth & chimney (Image 1!)
        this._isoBox(ctx, f.x + 0.1, f.y + 0.1, f.w - 0.2, 0.8, 52, "#a8a29e", "#78716c", "#57534e");
        const fc = this._iso(f.x + f.w * 0.5, f.y + 0.7, 10);
        const flicker = Math.sin(this.time * 12) * 3;
        ctx.fillStyle = "#1c1917";
        ctx.beginPath();
        ctx.ellipse(fc.x, fc.y + 3, 18, 12, 0, 0, Math.PI * 2);
        ctx.fill();
        ctx.fillStyle = "#f97316";
        ctx.beginPath();
        ctx.moveTo(fc.x - 10, fc.y + 6);
        ctx.quadraticCurveTo(fc.x, fc.y - 16 - flicker, fc.x + 10, fc.y + 6);
        ctx.fill();
        ctx.fillStyle = "#fde047";
        ctx.beginPath();
        ctx.moveTo(fc.x - 5, fc.y + 6);
        ctx.quadraticCurveTo(fc.x, fc.y - 8 + flicker * 0.5, fc.x + 5, fc.y + 6);
        ctx.fill();
      } else if (f.type === "espresso") {
        this._isoBox(ctx, f.x + 0.08, f.y + 0.15, f.w - 0.16, 0.7, 23, "#e7e5e4", "#a8a29e", "#78716c");
        this._isoBox(ctx, f.x + 0.3, f.y + 0.25, 0.6, 0.45, 38, "#475569", "#334155", "#1e293b");
      } else if (f.type === "water_cooler") {
        this._isoBox(ctx, f.x + 0.25, f.y + 0.25, 0.5, 0.5, 22, "#e2e8f0", "#cbd5e1", "#94a3b8");
        this._isoBox(ctx, f.x + 0.3, f.y + 0.3, 0.4, 0.4, 37, "#38bdf8", "#0ea5e9", "#0284c7");
      } else if (f.type === "server_rack") {
        this._isoBox(ctx, f.x + 0.15, f.y + 0.15, 0.7, 0.7, 46, "#334155", "#1e293b", "#0f172a");
        const sc = this._iso(f.x + 0.5, f.y + 0.85, 28);
        const blink = Math.floor(this.time * 4) % 2 === 0;
        ctx.fillStyle = blink ? "#10b981" : "#38bdf8";
        ctx.fillRect(sc.x - 8, sc.y - 8, 4, 3);
        ctx.fillStyle = blink ? "#f59e0b" : "#10b981";
        ctx.fillRect(sc.x - 2, sc.y - 2, 4, 3);
      } else if (f.type === "printer") {
        this._isoBox(ctx, f.x + 0.15, f.y + 0.15, 0.7, 0.7, 28, "#f1f5f9", "#cbd5e1", "#94a3b8");
      } else if (f.type === "bookshelf" || f.type === "cabinet") {
        const isShelf = f.type === "bookshelf";
        this._isoBox(ctx, f.x + 0.12, f.y + 0.12, 0.76, 0.76, 42, isShelf ? "#9a5b32" : "#94a3b8", isShelf ? "#78350f" : "#64748b", isShelf ? "#451a03" : "#475569");
        if (isShelf) {
          const bc = this._iso(f.x + 0.5, f.y + 0.88, 22);
          ["#ef4444", "#3b82f6", "#10b981", "#f59e0b", "#8b5cf6"].forEach((col, bi) => {
            ctx.fillStyle = col;
            ctx.fillRect(bc.x - 10 + bi * 4, bc.y - 10, 3, 9);
            ctx.fillRect(bc.x - 10 + bi * 4, bc.y + 2, 3, 9);
          });
        }
      } else if (f.type === "plant") {
        this._isoBox(ctx, f.x + 0.28, f.y + 0.28, 0.44, 0.44, 14, "#b45309", "#92400e", "#78350f");
        const pc = this._iso(f.x + 0.5, f.y + 0.5, 28);
        [[-8, 0, "#15803d"], [8, -2, "#16a34a"], [0, -10, "#22c55e"], [-4, -6, "#166534"]].forEach(([ox, oy, col]) => {
          ctx.beginPath();
          ctx.arc(pc.x + ox, pc.y + oy, 9, 0, Math.PI * 2);
          ctx.fillStyle = col;
          ctx.fill();
          ctx.strokeStyle = "#052e16";
          ctx.lineWidth = 1;
          ctx.stroke();
        });
      } else if (f.type === "lamp") {
        const base = this._iso(f.x + 0.5, f.y + 0.5, 0);
        ctx.strokeStyle = "#334155";
        ctx.lineWidth = 3;
        ctx.beginPath();
        ctx.moveTo(base.x, base.y);
        ctx.lineTo(base.x, base.y - 34);
        ctx.stroke();
        ctx.fillStyle = glow ? "#fef08a" : "#fde68a";
        ctx.beginPath();
        ctx.arc(base.x, base.y - 36, 8, Math.PI, 0);
        ctx.fill();
        if (glow) {
          const rg = ctx.createRadialGradient(base.x, base.y - 10, 4, base.x, base.y - 10, 52);
          rg.addColorStop(0, "rgba(253, 224, 71, 0.28)");
          rg.addColorStop(1, "rgba(253, 224, 71, 0)");
          ctx.fillStyle = rg;
          ctx.beginPath();
          ctx.arc(base.x, base.y - 10, 52, 0, Math.PI * 2);
          ctx.fill();
        }
      }

      if (isSelected) {
        const pts = [this._iso(f.x, f.y, 2), this._iso(f.x + f.w, f.y, 2), this._iso(f.x + f.w, f.y + f.h, 2), this._iso(f.x, f.y + f.h, 2)];
        this._isoPoly(ctx, pts, "rgba(59, 130, 246, 0.25)", "#38bdf8", 2.5);
      }
    }

    _drawIsoActor(ctx, a) {
      const p = this._iso(a.x, a.y, 0);
      const bob = a.moving ? Math.abs(Math.sin(a.walkCycle)) * 4 : a.seated ? 0 : Math.sin(this.time * 2.5 + a.x) * 1.2;
      const y = p.y - bob;

      // Ground shadow
      ctx.fillStyle = "rgba(0,0,0,0.3)";
      ctx.beginPath();
      ctx.ellipse(p.x, p.y + 2, 11, 5.5, 0, 0, Math.PI * 2);
      ctx.fill();

      if (a.highlightTimer > 0) {
        ctx.strokeStyle = "#38bdf8";
        ctx.lineWidth = 2.5;
        ctx.beginPath();
        ctx.ellipse(p.x, p.y + 2, 16, 8, 0, 0, Math.PI * 2);
        ctx.stroke();
      }

      // Legs
      const legSwing = a.moving ? Math.sin(a.walkCycle) * 3 : 0;
      ctx.fillStyle = "#1e293b";
      ctx.fillRect(p.x - 5, y - 12 + legSwing, 4, 12);
      ctx.fillRect(p.x + 1, y - 12 - legSwing, 4, 12);

      // Torso (suit/shirt)
      ctx.fillStyle = a.app.outfit || a.color;
      ctx.strokeStyle = "#0f172a";
      ctx.lineWidth = 1.4;
      ctx.beginPath();
      ctx.roundRect(p.x - 8, y - 28, 16, 17, 4);
      ctx.fill();
      ctx.stroke();

      if (a.isCeo && a.app.tie) {
        ctx.fillStyle = a.app.tie;
        ctx.fillRect(p.x - 1.5, y - 26, 3, 9);
      }

      // Head
      ctx.fillStyle = a.app.skin || "#f1c27d";
      ctx.beginPath();
      ctx.arc(p.x, y - 36, 9, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();

      // Hair
      ctx.fillStyle = a.app.hair || "#1e293b";
      ctx.beginPath();
      ctx.arc(p.x, y - 39, 9.2, Math.PI, 0);
      ctx.fill();
      if (a.app.hairStyle === "long" || a.app.hairStyle === "bob") {
        ctx.fillRect(p.x - 9, y - 39, 3, a.app.hairStyle === "long" ? 13 : 8);
        ctx.fillRect(p.x + 6, y - 39, 3, a.app.hairStyle === "long" ? 13 : 8);
      } else if (a.app.hairStyle === "bun") {
        ctx.beginPath();
        ctx.arc(p.x, y - 48, 4.5, 0, Math.PI * 2);
        ctx.fill();
      }

      // Eyes
      ctx.fillStyle = "#0f172a";
      ctx.fillRect(p.x - 3.5, y - 36, 2, 2.2);
      ctx.fillRect(p.x + 1.5, y - 36, 2, 2.2);
      if (a.app.glasses) {
        ctx.strokeStyle = "#1e293b";
        ctx.lineWidth = 1;
        ctx.strokeRect(p.x - 5, y - 37.5, 4.2, 3.8);
        ctx.strokeRect(p.x + 0.8, y - 37.5, 4.2, 3.8);
      }

      // Animated typing hands when seated & working
      if (a.seated && a.liveState === "WORKING") {
        const tap = Math.sin(this.time * 18) * 2.2;
        ctx.fillStyle = a.app.skin || "#f1c27d";
        ctx.beginPath();
        ctx.arc(p.x - 7, y - 20 + tap, 2.5, 0, Math.PI * 2);
        ctx.arc(p.x + 7, y - 20 - tap, 2.5, 0, Math.PI * 2);
        ctx.fill();
      }

      // Nameplate & Live Status Pill
      const label = a.isCeo ? "CEO (You)" : a.shortName;
      const stCol = a.liveState === "WORKING" ? "#3b82f6" : a.liveState === "WAITING_APPROVAL" ? "#f59e0b" : a.liveState === "ERROR" ? "#ef4444" : "#10b981";
      ctx.save();
      ctx.font = "700 10px Inter, sans-serif";
      const tw = ctx.measureText(label).width + 18;
      ctx.fillStyle = "rgba(15, 23, 42, 0.86)";
      ctx.strokeStyle = stCol;
      ctx.lineWidth = 1.2;
      ctx.beginPath();
      ctx.roundRect(p.x - tw / 2, y - 62, tw, 16, 8);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = stCol;
      ctx.beginPath();
      ctx.arc(p.x - tw / 2 + 7, y - 54, 3, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = "#f8fafc";
      ctx.textAlign = "left";
      ctx.fillText(label, p.x - tw / 2 + 13, y - 50.5);

      if (a.bubbleText) {
        ctx.font = "600 9.5px Inter, sans-serif";
        const bw = ctx.measureText(a.bubbleText).width + 12;
        ctx.fillStyle = "rgba(255,255,255,0.94)";
        ctx.beginPath();
        ctx.roundRect(p.x - bw / 2, y - 80, bw, 15, 6);
        ctx.fill();
        ctx.fillStyle = "#0f172a";
        ctx.textAlign = "center";
        ctx.fillText(a.bubbleText, p.x, y - 69.5);
      }
      ctx.restore();
    }

    _drawIsoPet(ctx, pet) {
      const p = this._iso(pet.x, pet.y, 0);
      const hop = pet.path.length ? Math.abs(Math.sin(pet.frame * 2)) * 2.5 : 0;
      ctx.save();
      ctx.fillStyle = "rgba(0,0,0,0.22)";
      ctx.beginPath();
      ctx.ellipse(p.x, p.y + 1, 7, 3.5, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = pet.color;
      ctx.strokeStyle = "#0f172a";
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.ellipse(p.x, p.y - 5 - hop, 7, 5, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      ctx.beginPath();
      ctx.arc(p.x + (pet.dir >= 0 ? 5 : -5), p.y - 9 - hop, 4.5, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      // Ears
      const hx = p.x + (pet.dir >= 0 ? 5 : -5);
      ctx.beginPath();
      ctx.moveTo(hx - 3, p.y - 12 - hop);
      ctx.lineTo(hx - 4, p.y - 17 - hop);
      ctx.lineTo(hx - 1, p.y - 13 - hop);
      ctx.moveTo(hx + 3, p.y - 12 - hop);
      ctx.lineTo(hx + 4, p.y - 17 - hop);
      ctx.lineTo(hx + 1, p.y - 13 - hop);
      ctx.fill();
      ctx.restore();
    }

    _drawIsoVisitor(ctx, v) {
      const p = this._iso(v.x, v.y, 0);
      const y = p.y - Math.sin(this.time * 2 + v.x) * 1.1;
      ctx.save();
      ctx.fillStyle = "rgba(0,0,0,0.24)";
      ctx.beginPath();
      ctx.ellipse(p.x, p.y + 2, 9, 4.5, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = v.outfit;
      ctx.strokeStyle = "#0f172a";
      ctx.lineWidth = 1.2;
      ctx.beginPath();
      ctx.roundRect(p.x - 6.5, y - 24, 13, 15, 3);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = v.skin;
      ctx.beginPath();
      ctx.arc(p.x, y - 31, 7.5, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = v.hair;
      ctx.beginPath();
      ctx.arc(p.x, y - 34, 7.6, Math.PI, 0);
      ctx.fill();
      ctx.font = "600 8.5px Inter, sans-serif";
      const lbl = String(v.name).slice(0, 16);
      const tw = ctx.measureText(lbl).width + 10;
      ctx.fillStyle = "rgba(15, 23, 42, 0.82)";
      ctx.fillRect(p.x - tw / 2, y - 50, tw, 13);
      ctx.fillStyle = "#93c5fd";
      ctx.textAlign = "center";
      ctx.fillText(lbl, p.x, y - 41);
      ctx.restore();
    }

    _drawIsoCourier(ctx, c) {
      const p = this._iso(c.x, c.y, 22 + Math.sin(this.time * 5) * 3.5);
      ctx.save();
      ctx.fillStyle = c.color || "#38bdf8";
      ctx.strokeStyle = "#ffffff";
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.roundRect(p.x - 8, p.y - 6, 16, 12, 3);
      ctx.fill();
      ctx.stroke();
      const shortLbl = c.isDemo ? c.label : String(c.caseId || c.label);
      ctx.font = "700 8.5px Inter, sans-serif";
      const tw = ctx.measureText(shortLbl).width + 10;
      ctx.fillStyle = "rgba(15,23,42,0.88)";
      ctx.fillRect(p.x - tw / 2, p.y - 22, tw, 12);
      ctx.fillStyle = "#f8fafc";
      ctx.textAlign = "center";
      ctx.fillText(shortLbl, p.x, p.y - 13.5);
      ctx.restore();
    }

    _drawIsoParticles(ctx) {
      this.particles.forEach((pt) => {
        const pos = this._iso(pt.x, pt.y, pt.z * 28);
        const alpha = Math.max(0, pt.life / pt.maxLife);
        ctx.fillStyle = pt.kind === "ember" ? `rgba(251, 146, 60, ${alpha})` : `rgba(226, 232, 240, ${alpha * 0.55})`;
        ctx.beginPath();
        ctx.arc(pos.x, pos.y, pt.kind === "ember" ? 2.5 : 3.5, 0, Math.PI * 2);
        ctx.fill();
      });
      this.confetti.forEach((c) => {
        const pos = this._iso(c.x, c.y, 26);
        ctx.fillStyle = c.color;
        ctx.fillRect(pos.x, pos.y, c.size, c.size * 0.65);
      });
    }

    _drawIsoEditGhost(ctx) {
      if (!this.hoverTile || !this.placeCatalogType) return;
      const spec = CATALOG.find((c) => c.type === this.placeCatalogType);
      if (!spec) return;
      const valid = !spec.solid || this._canPlaceRect(this.hoverTile.x, this.hoverTile.y, spec.w, spec.h);
      const pts = [
        this._iso(this.hoverTile.x, this.hoverTile.y, 3),
        this._iso(this.hoverTile.x + spec.w, this.hoverTile.y, 3),
        this._iso(this.hoverTile.x + spec.w, this.hoverTile.y + spec.h, 3),
        this._iso(this.hoverTile.x, this.hoverTile.y + spec.h, 3),
      ];
      this._isoPoly(ctx, pts, valid ? "rgba(16, 185, 129, 0.35)" : "rgba(239, 68, 68, 0.35)", valid ? "#10b981" : "#ef4444", 2);
    }

    /* ================================================================== */
    /* MODE B: TOP-DOWN 16-BIT PIXEL ART OFFICE (References 4-7)           */
    /* ================================================================== */
    _renderPixelWorld(ctx, phase) {
      ctx.save();
      ctx.imageSmoothingEnabled = false;
      const T = PX_TILE;

      // Outdoor Pine Forest top-right strip
      ctx.fillStyle = "#365314";
      ctx.fillRect(19.5 * T, -2 * T, 8 * T, 3 * T);
      for (let px = 20.5; px <= 26.5; px += 2) {
        const tx = px * T, ty = -0.3 * T;
        ctx.fillStyle = "#5c3a21";
        ctx.fillRect(tx - 4, ty - 12, 8, 12);
        ctx.fillStyle = "#166534";
        ctx.fillRect(tx - 16, ty - 34, 32, 22);
        ctx.fillStyle = "#22c55e";
        ctx.fillRect(tx - 11, ty - 46, 22, 16);
      }

      // Floor Tiles (Pixel RPG look from Image 6 & 7!)
      for (let y = 1; y < CFG.rows - 1; y++) {
        for (let x = 1; x < CFG.cols - 1; x++) {
          const room = ROOMS.find((r) => x >= r.x && x < r.x + r.w && y >= r.y && y < r.y + r.h);
          const chk = (x + y) % 2 === 0;
          let col = chk ? "#e2dcc8" : "#d8d1bc";
          if (room?.floor === "parquet" || room?.floor === "lounge") col = chk ? "#c68b59" : "#b87b48";
          if (room?.floor === "carpet") col = chk ? "#9fb3c8" : "#90a4bb";
          if (room?.floor === "tile") col = chk ? "#f5ebd6" : "#ece0c6";
          ctx.fillStyle = col;
          ctx.fillRect(x * T, y * T, T, T);
          ctx.strokeStyle = "rgba(15, 23, 42, 0.14)";
          ctx.lineWidth = 1;
          ctx.strokeRect(x * T, y * T, T, T);
        }
      }

      // Room Pixel Zone Borders & Labels
      ROOMS.forEach((r) => {
        ctx.strokeStyle = r.accent;
        ctx.lineWidth = 2;
        ctx.strokeRect(r.x * T + 3, r.y * T + 3, r.w * T - 6, r.h * T - 6);
        ctx.fillStyle = "#0f172a";
        ctx.fillRect(r.x * T + 8, (r.y + r.h) * T - 18, r.shortTitle.length * 6.5 + 10, 14);
        ctx.fillStyle = r.accent;
        ctx.font = "700 10px monospace";
        ctx.fillText(r.shortTitle.toUpperCase(), r.x * T + 13, (r.y + r.h) * T - 8);
      });

      // Rugs first
      this.furniture.filter((f) => f.type === "rug").forEach((f) => this._drawPxFurniture(ctx, f, phase));
      // Walls with floor drop shadow (Image 6!)
      WALLS.forEach((w) => {
        ctx.fillStyle = w.type === "door" ? "#38bdf8" : w.type === "glass" ? "#67e8f9" : "#334155";
        if (w.y1 === w.y2) {
          ctx.fillStyle = "rgba(0,0,0,0.22)";
          ctx.fillRect(w.x1 * T, w.y1 * T, (w.x2 - w.x1) * T, 9);
          ctx.fillStyle = w.type === "door" ? "#38bdf8" : w.type === "glass" ? "#0284c7" : "#475569";
          ctx.fillRect(w.x1 * T, w.y1 * T - 4, (w.x2 - w.x1) * T, 8);
        } else {
          ctx.fillStyle = "rgba(0,0,0,0.18)";
          ctx.fillRect(w.x1 * T, w.y1 * T, 8, (w.y2 - w.y1) * T);
          ctx.fillStyle = w.type === "glass" ? "#0284c7" : "#475569";
          ctx.fillRect(w.x1 * T - 4, w.y1 * T, 8, (w.y2 - w.y1) * T);
        }
      });

      // Solid furniture & wall art
      this.furniture.filter((f) => f.type !== "rug").forEach((f) => this._drawPxFurniture(ctx, f, phase));
      [4.5, 11.2].forEach((cx) => {
        ctx.fillStyle = "#f8fafc";
        ctx.fillRect(cx * T - 6, T - 7, 12, 12);
        ctx.strokeStyle = "#b45309";
        ctx.lineWidth = 2;
        ctx.strokeRect(cx * T - 6, T - 7, 12, 12);
      });

      // Actors, Visitors, Pets, Couriers
      [...this.agents, this.ceo].forEach((a) => this._drawPxActor(ctx, a));
      this.visitors.forEach((v) => {
        ctx.fillStyle = v.outfit;
        ctx.fillRect(v.x * T - 6, v.y * T - 5, 12, 12);
        ctx.fillStyle = v.skin;
        ctx.fillRect(v.x * T - 5, v.y * T - 15, 10, 10);
      });
      this.pets.forEach((p) => {
        ctx.fillStyle = p.color;
        ctx.fillRect(p.x * T - 7, p.y * T - 5, 14, 10);
        ctx.fillStyle = p.accent;
        ctx.fillRect(p.x * T - 3, p.y * T - 9, 6, 5);
      });
      this.couriers.forEach((c) => {
        ctx.fillStyle = c.color;
        ctx.fillRect(c.x * T - 9, c.y * T - 7, 18, 14);
        ctx.strokeStyle = "#fff";
        ctx.lineWidth = 2;
        ctx.strokeRect(c.x * T - 9, c.y * T - 7, 18, 14);
      });

      if (this.editMode && this.hoverTile && this.placeCatalogType) {
        const spec = CATALOG.find((c) => c.type === this.placeCatalogType);
        if (spec) {
          const valid = !spec.solid || this._canPlaceRect(this.hoverTile.x, this.hoverTile.y, spec.w, spec.h);
          ctx.fillStyle = valid ? "rgba(16,185,129,0.35)" : "rgba(239,68,68,0.35)";
          ctx.fillRect(this.hoverTile.x * T, this.hoverTile.y * T, spec.w * T, spec.h * T);
        }
      }
      ctx.restore();
    }

    _drawPxFurniture(ctx, f, phase) {
      const T = PX_TILE;
      const x = f.x * T, y = f.y * T, w = f.w * T, h = f.h * T;
      if (f.type === "rug") {
        ctx.fillStyle = f.tint || "#1e3a8a";
        ctx.fillRect(x + 4, y + 4, w - 8, h - 8);
        ctx.strokeStyle = "#fbbf24";
        ctx.lineWidth = 2;
        ctx.strokeRect(x + 8, y + 8, w - 16, h - 16);
      } else if (f.type === "desk" || f.type === "exec_desk") {
        ctx.fillStyle = "#1e293b";
        ctx.fillRect(x + 4, y + 8, w - 8, h - 10);
        ctx.fillStyle = f.type === "exec_desk" ? "#9a5b32" : "#d97706";
        ctx.fillRect(x + 6, y + 6, w - 12, h - 14);
        ctx.fillStyle = "#38bdf8";
        ctx.fillRect(x + 12, y + 10, 18, 10);
        if (f.type === "exec_desk") ctx.fillRect(x + w - 30, y + 10, 18, 10);
      } else if (f.type === "conf_table") {
        ctx.fillStyle = "#7c4722";
        ctx.fillRect(x + 8, y + 6, w - 16, h - 12);
        ctx.strokeStyle = "#1e293b";
        ctx.lineWidth = 2;
        ctx.strokeRect(x + 8, y + 6, w - 16, h - 12);
        // White paper sheets (Image 7!)
        for (let px = 0; px < 3; px++) {
          ctx.fillStyle = "#ffffff";
          ctx.fillRect(x + 22 + px * 38, y + 14, 14, 10);
          ctx.fillRect(x + 22 + px * 38, y + h - 24, 14, 10);
        }
      } else if (f.type === "chair") {
        ctx.fillStyle = f.tint || "#ef4444";
        ctx.fillRect(x + 9, y + 9, T - 18, T - 18);
        ctx.strokeStyle = "#0f172a";
        ctx.lineWidth = 2;
        ctx.strokeRect(x + 9, y + 9, T - 18, T - 18);
      } else if (f.type === "plant") {
        ctx.fillStyle = "#b45309";
        ctx.fillRect(x + 11, y + 20, 16, 12);
        ctx.fillStyle = "#16a34a";
        ctx.fillRect(x + 6, y + 6, 26, 18);
        ctx.fillStyle = "#22c55e";
        ctx.fillRect(x + 10, y + 4, 18, 10);
      } else if (f.type === "fireplace") {
        ctx.fillStyle = "#78716c";
        ctx.fillRect(x + 4, y + 4, w - 8, h - 8);
        ctx.fillStyle = Math.floor(this.time * 8) % 2 === 0 ? "#f97316" : "#fde047";
        ctx.fillRect(x + w / 2 - 12, y + 12, 24, 16);
      } else if (f.type === "whiteboard") {
        ctx.fillStyle = "#f8fafc";
        ctx.fillRect(x + 4, y + 10, w - 8, 16);
        ctx.strokeStyle = "#0f172a";
        ctx.lineWidth = 2;
        ctx.strokeRect(x + 4, y + 10, w - 8, 16);
      } else if (f.type === "bookshelf") {
        ctx.fillStyle = "#78350f";
        ctx.fillRect(x + 4, y + 4, w - 8, h - 8);
        ["#ef4444", "#3b82f6", "#10b981", "#f59e0b"].forEach((col, bi) => {
          ctx.fillStyle = col;
          ctx.fillRect(x + 7 + bi * 6, y + 9, 4, 18);
        });
      } else {
        ctx.fillStyle = f.type === "espresso" ? "#78716c" : f.type === "water_cooler" ? "#38bdf8" : f.type === "server_rack" ? "#1e293b" : f.type === "sofa" ? (f.tint || "#2563eb") : "#94a3b8";
        ctx.fillRect(x + 5, y + 5, w - 10, h - 10);
        ctx.strokeStyle = "#0f172a";
        ctx.lineWidth = 2;
        ctx.strokeRect(x + 5, y + 5, w - 10, h - 10);
      }

      if (this.editMode && this.selectedFurnitureId === f.id) {
        ctx.strokeStyle = "#38bdf8";
        ctx.lineWidth = 3;
        ctx.strokeRect(x, y, w, h);
      }
    }

    _drawPxActor(ctx, a) {
      const T = PX_TILE;
      const cx = a.x * T;
      const cy = a.y * T - (a.moving ? Math.abs(Math.sin(a.walkCycle)) * 3 : 0);
      ctx.fillStyle = "rgba(0,0,0,0.3)";
      ctx.fillRect(cx - 8, a.y * T + 6, 16, 6);
      ctx.fillStyle = a.app.outfit || a.color;
      ctx.fillRect(cx - 8, cy - 6, 16, 14);
      ctx.fillStyle = a.app.skin || "#f1c27d";
      ctx.fillRect(cx - 7, cy - 18, 14, 12);
      ctx.fillStyle = a.app.hair || "#0f172a";
      ctx.fillRect(cx - 8, cy - 21, 16, 6);
      ctx.fillStyle = "#0f172a";
      ctx.fillRect(cx - 4, cy - 13, 2, 2);
      ctx.fillRect(cx + 2, cy - 13, 2, 2);

      ctx.font = "700 9px monospace";
      ctx.textAlign = "center";
      ctx.fillStyle = "rgba(15,23,42,0.85)";
      const lbl = a.isCeo ? "CEO" : a.shortName;
      ctx.fillRect(cx - lbl.length * 3.5 - 4, cy - 35, lbl.length * 7 + 8, 12);
      ctx.fillStyle = "#fff";
      ctx.fillText(lbl, cx, cy - 26);
    }

    /* ------------------------------------------------------------------ */
    /* Minimap                                                             */
    /* ------------------------------------------------------------------ */
    _renderMinimap() {
      if (!this.mctx) return;
      const m = this.minimap;
      const ctx = this.mctx;
      const sx = m.width / CFG.cols;
      const sy = m.height / CFG.rows;
      ctx.clearRect(0, 0, m.width, m.height);
      ctx.fillStyle = "#091021";
      ctx.fillRect(0, 0, m.width, m.height);

      ROOMS.forEach((r) => {
        ctx.fillStyle = r.accent + "33";
        ctx.fillRect(r.x * sx, r.y * sy, r.w * sx, r.h * sy);
        ctx.strokeStyle = r.accent;
        ctx.lineWidth = 1;
        ctx.strokeRect(r.x * sx, r.y * sy, r.w * sx, r.h * sy);
      });

      this.agents.forEach((a) => {
        ctx.fillStyle = a.color;
        ctx.beginPath();
        ctx.arc(a.x * sx, a.y * sy, 3.2, 0, Math.PI * 2);
        ctx.fill();
      });

      ctx.fillStyle = "#ffffff";
      ctx.beginPath();
      ctx.arc(this.ceo.x * sx, this.ceo.y * sy, 4, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  window.VirtualOfficeEngine = VirtualOfficeEngine;
})();
