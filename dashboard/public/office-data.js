/* Virtual Office 2.0 — Floorplan, Furniture Catalog, Agents & Courier Waypoints */
window.OFFICE_CONFIG = {
  cols: 28,
  rows: 19,
  brandName: "Al Sakr Virtual Office",
  ceoName: "CEO",
};

window.OFFICE_ROOMS = [
  {
    id: "ceo-suite",
    title: "CEO Executive Suite",
    shortTitle: "CEO Suite",
    floor: "parquet",
    accent: "#3b82f6",
    x: 1, y: 1, w: 7, h: 5,
    action: "approvals",
    subtitle: "Gate 1 / 2 / 3 Approval Console",
  },
  {
    id: "boardroom",
    title: "Central Boardroom",
    shortTitle: "Meeting Room",
    floor: "carpet",
    accent: "#06b6d4",
    x: 9, y: 1, w: 10, h: 5,
    action: "approvals",
    subtitle: "Strategy & KPI Review Whiteboard",
  },
  {
    id: "coffee-lounge",
    title: "Executive Lounge & Fireplace",
    shortTitle: "Coffee Lounge",
    floor: "lounge",
    accent: "#f59e0b",
    x: 20, y: 1, w: 7, h: 5,
    action: "lounge",
    subtitle: "Espresso Bar, Fireplace & Office Pets",
  },
  {
    id: "marketing-wing",
    title: "Marketing Wing",
    shortTitle: "Marketing",
    floor: "tile",
    accent: "#ec4899",
    x: 1, y: 8, w: 7, h: 4,
    agentName: "marketing-manager",
    subtitle: "Campaign Strategy & Growth",
  },
  {
    id: "ai-qa-lab",
    title: "AI/ML & QA Lab",
    shortTitle: "QA Lab",
    floor: "carpet",
    accent: "#8b5cf6",
    x: 9, y: 8, w: 9, h: 4,
    agentName: "ai-ml-manager",
    subtitle: "OpenRouter QA & Compliance Guard",
  },
  {
    id: "content-studio",
    title: "Content & Flow Studio",
    shortTitle: "Flow Studio",
    floor: "parquet",
    accent: "#f59e0b",
    x: 19, y: 8, w: 8, h: 4,
    agentName: "content-specialist",
    subtitle: "Copywriting & Google Flow Media",
  },
  {
    id: "research-hub",
    title: "Research Hub",
    shortTitle: "Research",
    floor: "tile",
    accent: "#10b981",
    x: 1, y: 14, w: 7, h: 4,
    agentName: "research-analyst",
    subtitle: "Market & Competitor Intelligence",
  },
  {
    id: "reception",
    title: "Client Reception & Intake",
    shortTitle: "Reception",
    floor: "tile",
    accent: "#60a5fa",
    x: 9, y: 14, w: 6, h: 4,
    action: "newcase",
    subtitle: "Front Desk & New Client Cases",
  },
  {
    id: "analytics-desk",
    title: "Analytics & Reports",
    shortTitle: "Analytics",
    floor: "tile",
    accent: "#06b6d4",
    x: 16, y: 14, w: 5, h: 4,
    agentName: "analytics-specialist",
    subtitle: "KPI Telemetry & Daily Reports",
  },
  {
    id: "automation-ctrl",
    title: "Automation Control",
    shortTitle: "Automation",
    floor: "carpet",
    accent: "#3b82f6",
    x: 22, y: 14, w: 5, h: 4,
    agentName: "automation-manager",
    subtitle: "16 n8n Workflows & Guardrails",
  },
];

/* Partition walls as tile-edge segments: {x1,y1,x2,y2, type:'solid'|'glass'|'door'} */
window.OFFICE_WALLS = [
  // Exterior North Wall (glass across Coffee Lounge!)
  { x1: 1, y1: 1, x2: 20, y2: 1, type: "solid" },
  { x1: 20, y1: 1, x2: 27, y2: 1, type: "glass" },
  // Exterior East Wall (glass across top lounge)
  { x1: 27, y1: 1, x2: 27, y2: 6, type: "glass" },
  { x1: 27, y1: 6, x2: 27, y2: 18, type: "solid" },
  // Exterior West Wall
  { x1: 1, y1: 1, x2: 1, y2: 18, type: "solid" },
  // Exterior South Wall with Double Glass Entrance at x=11..13
  { x1: 1, y1: 18, x2: 11, y2: 18, type: "solid" },
  { x1: 11, y1: 18, x2: 13, y2: 18, type: "door" },
  { x1: 13, y1: 18, x2: 27, y2: 18, type: "solid" },

  // Interior glass partitions separating top rooms (with 2-tile doorways)
  { x1: 8, y1: 1, x2: 8, y2: 4, type: "glass" },
  { x1: 19, y1: 1, x2: 19, y2: 4, type: "glass" },
  { x1: 1, y1: 6, x2: 4, y2: 6, type: "glass" },
  { x1: 6, y1: 6, x2: 12, y2: 6, type: "glass" },
  { x1: 15, y1: 6, x2: 22, y2: 6, type: "glass" },
  { x1: 24, y1: 6, x2: 27, y2: 6, type: "glass" },

  // Middle wing dividers
  { x1: 8, y1: 8, x2: 8, y2: 11, type: "glass" },
  { x1: 18, y1: 8, x2: 18, y2: 11, type: "glass" },

  // Lower wing dividers
  { x1: 8, y1: 14, x2: 8, y2: 17, type: "glass" },
  { x1: 15, y1: 14, x2: 15, y2: 17, type: "glass" },
  { x1: 21, y1: 14, x2: 21, y2: 17, type: "glass" },
];

window.FURNITURE_CATALOG = [
  { type: "exec_desk", name: "Executive Desk", icon: "🖥️", w: 2, h: 1, solid: true, cat: "Desks" },
  { type: "desk", name: "Workstation Desk", icon: "💻", w: 2, h: 1, solid: true, cat: "Desks" },
  { type: "conf_table", name: "Conference Table", icon: "🪑", w: 4, h: 2, solid: true, cat: "Desks" },
  { type: "chair", name: "Swivel Chair", icon: "💺", w: 1, h: 1, solid: false, cat: "Seating" },
  { type: "sofa", name: "Lounge Sofa", icon: "🛋️", w: 2, h: 1, solid: true, cat: "Seating" },
  { type: "whiteboard", name: "Live KPI Whiteboard", icon: "📋", w: 2, h: 1, solid: true, cat: "Tech" },
  { type: "server_rack", name: "Server Rack", icon: "🗄️", w: 1, h: 1, solid: true, cat: "Tech" },
  { type: "printer", name: "Office Copier", icon: "🖨️", w: 1, h: 1, solid: true, cat: "Tech" },
  { type: "espresso", name: "Espresso Bar", icon: "☕", w: 2, h: 1, solid: true, cat: "Lounge" },
  { type: "water_cooler", name: "Water Cooler", icon: "🚰", w: 1, h: 1, solid: true, cat: "Lounge" },
  { type: "fireplace", name: "Stone Fireplace", icon: "🔥", w: 2, h: 1, solid: true, cat: "Lounge" },
  { type: "bookshelf", name: "Bookshelf", icon: "📚", w: 1, h: 1, solid: true, cat: "Decor" },
  { type: "cabinet", name: "Filing Cabinet", icon: "🗃️", w: 1, h: 1, solid: true, cat: "Decor" },
  { type: "plant", name: "Potted Plant", icon: "🪴", w: 1, h: 1, solid: true, cat: "Decor" },
  { type: "lamp", name: "Warm Floor Lamp", icon: "💡", w: 1, h: 1, solid: true, cat: "Decor" },
  { type: "rug", name: "Accent Rug", icon: "🟥", w: 3, h: 2, solid: false, cat: "Decor" },
];

window.DEFAULT_FURNITURE = [
  // CEO Suite (1..7, 1..5)
  { id: "f-ceo-rug", type: "rug", x: 2, y: 2, w: 4, h: 3, rot: 0, tint: "#1e3a8a" },
  { id: "f-ceo-desk", type: "exec_desk", x: 3, y: 2, w: 2, h: 1, rot: 0 },
  { id: "f-ceo-chair", type: "chair", x: 3, y: 3, w: 1, h: 1, rot: 0, tint: "#3b82f6" },
  { id: "f-ceo-shelf", type: "bookshelf", x: 1, y: 1, w: 1, h: 1, rot: 0 },
  { id: "f-ceo-cab", type: "cabinet", x: 2, y: 1, w: 1, h: 1, rot: 0 },
  { id: "f-ceo-plant", type: "plant", x: 7, y: 1, w: 1, h: 1, rot: 0 },
  { id: "f-ceo-lamp", type: "lamp", x: 1, y: 5, w: 1, h: 1, rot: 0 },

  // Central Boardroom (9..18, 1..5)
  { id: "f-br-rug", type: "rug", x: 11, y: 2, w: 6, h: 3, rot: 0, tint: "#0f766e" },
  { id: "f-br-wb", type: "whiteboard", x: 13, y: 1, w: 2, h: 1, rot: 0 },
  { id: "f-br-table", type: "conf_table", x: 12, y: 2, w: 4, h: 2, rot: 0 },
  { id: "f-br-c1", type: "chair", x: 12, y: 1, w: 1, h: 1, rot: 2, tint: "#475569" },
  { id: "f-br-c2", type: "chair", x: 15, y: 1, w: 1, h: 1, rot: 2, tint: "#475569" },
  { id: "f-br-c3", type: "chair", x: 12, y: 4, w: 1, h: 1, rot: 0, tint: "#475569" },
  { id: "f-br-c4", type: "chair", x: 13, y: 4, w: 1, h: 1, rot: 0, tint: "#475569" },
  { id: "f-br-c5", type: "chair", x: 14, y: 4, w: 1, h: 1, rot: 0, tint: "#475569" },
  { id: "f-br-c6", type: "chair", x: 15, y: 4, w: 1, h: 1, rot: 0, tint: "#475569" },
  { id: "f-br-c7", type: "chair", x: 11, y: 2, w: 1, h: 1, rot: 1, tint: "#475569" },
  { id: "f-br-c8", type: "chair", x: 16, y: 2, w: 1, h: 1, rot: 3, tint: "#475569" },
  { id: "f-br-p1", type: "plant", x: 9, y: 1, w: 1, h: 1, rot: 0 },
  { id: "f-br-p2", type: "plant", x: 18, y: 1, w: 1, h: 1, rot: 0 },

  // Coffee Lounge & Fireplace (20..26, 1..5)
  { id: "f-lg-rug", type: "rug", x: 21, y: 2, w: 4, h: 3, rot: 0, tint: "#92400e" },
  { id: "f-lg-esp", type: "espresso", x: 20, y: 1, w: 2, h: 1, rot: 0 },
  { id: "f-lg-wc", type: "water_cooler", x: 22, y: 1, w: 1, h: 1, rot: 0 },
  { id: "f-lg-fire", type: "fireplace", x: 24, y: 1, w: 2, h: 1, rot: 0 },
  { id: "f-lg-sofa1", type: "sofa", x: 21, y: 3, w: 2, h: 1, rot: 0, tint: "#b45309" },
  { id: "f-lg-lamp", type: "lamp", x: 26, y: 2, w: 1, h: 1, rot: 0 },
  { id: "f-lg-plant", type: "plant", x: 26, y: 4, w: 1, h: 1, rot: 0 },

  // Marketing Wing (1..7, 8..11)
  { id: "f-mk-desk", type: "desk", x: 3, y: 9, w: 2, h: 1, rot: 0 },
  { id: "f-mk-chair", type: "chair", x: 3, y: 10, w: 1, h: 1, rot: 0, tint: "#ec4899" },
  { id: "f-mk-shelf", type: "bookshelf", x: 1, y: 8, w: 1, h: 1, rot: 0 },
  { id: "f-mk-plant", type: "plant", x: 7, y: 8, w: 1, h: 1, rot: 0 },

  // AI/ML & QA Lab (9..17, 8..11)
  { id: "f-qa-desk", type: "desk", x: 11, y: 9, w: 2, h: 1, rot: 0 },
  { id: "f-qa-chair", type: "chair", x: 11, y: 10, w: 1, h: 1, rot: 0, tint: "#8b5cf6" },
  { id: "f-qa-srv1", type: "server_rack", x: 16, y: 8, w: 1, h: 1, rot: 0 },
  { id: "f-qa-srv2", type: "server_rack", x: 17, y: 8, w: 1, h: 1, rot: 0 },
  { id: "f-qa-plant", type: "plant", x: 9, y: 8, w: 1, h: 1, rot: 0 },

  // Content & Flow Studio (19..26, 8..11)
  { id: "f-ct-desk", type: "exec_desk", x: 21, y: 9, w: 2, h: 1, rot: 0 },
  { id: "f-ct-chair", type: "chair", x: 21, y: 10, w: 1, h: 1, rot: 0, tint: "#f59e0b" },
  { id: "f-ct-lamp", type: "lamp", x: 25, y: 8, w: 1, h: 1, rot: 0 },
  { id: "f-ct-sofa", type: "sofa", x: 24, y: 10, w: 2, h: 1, rot: 0, tint: "#3b82f6" },

  // Research Hub (1..7, 14..17)
  { id: "f-rs-desk", type: "desk", x: 3, y: 15, w: 2, h: 1, rot: 0 },
  { id: "f-rs-chair", type: "chair", x: 3, y: 16, w: 1, h: 1, rot: 0, tint: "#10b981" },
  { id: "f-rs-sh1", type: "bookshelf", x: 1, y: 14, w: 1, h: 1, rot: 0 },
  { id: "f-rs-sh2", type: "bookshelf", x: 2, y: 14, w: 1, h: 1, rot: 0 },
  { id: "f-rs-plant", type: "plant", x: 7, y: 17, w: 1, h: 1, rot: 0 },

  // Client Reception & Intake (9..14, 14..17)
  { id: "f-rc-rug", type: "rug", x: 10, y: 15, w: 4, h: 2, rot: 0, tint: "#1d4ed8" },
  { id: "f-rc-desk", type: "exec_desk", x: 11, y: 14, w: 2, h: 1, rot: 0 },
  { id: "f-rc-plant1", type: "plant", x: 9, y: 17, w: 1, h: 1, rot: 0 },
  { id: "f-rc-plant2", type: "plant", x: 14, y: 17, w: 1, h: 1, rot: 0 },

  // Analytics & Reports (16..20, 14..17)
  { id: "f-an-desk", type: "desk", x: 17, y: 15, w: 2, h: 1, rot: 0 },
  { id: "f-an-chair", type: "chair", x: 17, y: 16, w: 1, h: 1, rot: 0, tint: "#06b6d4" },
  { id: "f-an-prt", type: "printer", x: 20, y: 14, w: 1, h: 1, rot: 0 },

  // Automation Control (22..26, 14..17)
  { id: "f-au-desk", type: "exec_desk", x: 23, y: 15, w: 2, h: 1, rot: 0 },
  { id: "f-au-chair", type: "chair", x: 23, y: 16, w: 1, h: 1, rot: 0, tint: "#3b82f6" },
  { id: "f-au-srv", type: "server_rack", x: 26, y: 14, w: 1, h: 1, rot: 0 },
  { id: "f-au-cab", type: "cabinet", x: 22, y: 14, w: 1, h: 1, rot: 0 },
];

window.AGENT_APPEARANCES = {
  ceo: {
    name: "ceo",
    shortName: "CEO",
    role: "Chief Executive Officer",
    roomId: "ceo-suite",
    deskTile: { x: 3.5, y: 3.2 },
    homeTile: { x: 4.5, y: 4.2 },
    outfit: "#1e3a8a",
    hair: "#0f172a",
    skin: "#f1c27d",
    hairStyle: "short",
    glasses: false,
    tie: "#f59e0b",
  },
  "marketing-manager": {
    roomId: "marketing-wing",
    deskTile: { x: 3.5, y: 10.2 },
    meetingSeat: { x: 12.5, y: 4.2 },
    outfit: "#db2777",
    hair: "#3b2314",
    skin: "#e0ac69",
    hairStyle: "long",
    glasses: true,
  },
  "ai-ml-manager": {
    roomId: "ai-qa-lab",
    deskTile: { x: 11.5, y: 10.2 },
    meetingSeat: { x: 13.5, y: 4.2 },
    outfit: "#7c3aed",
    hair: "#cbd5e1",
    skin: "#f1c27d",
    hairStyle: "bob",
    glasses: true,
  },
  "automation-manager": {
    roomId: "automation-ctrl",
    deskTile: { x: 23.5, y: 16.2 },
    meetingSeat: { x: 14.5, y: 4.2 },
    outfit: "#2563eb",
    hair: "#1e293b",
    skin: "#c68642",
    hairStyle: "short",
    glasses: false,
  },
  "content-specialist": {
    roomId: "content-studio",
    deskTile: { x: 21.5, y: 10.2 },
    meetingSeat: { x: 15.5, y: 4.2 },
    outfit: "#d97706",
    hair: "#7c2d12",
    skin: "#ffdbac",
    hairStyle: "bun",
    glasses: false,
  },
  "research-analyst": {
    roomId: "research-hub",
    deskTile: { x: 3.5, y: 16.2 },
    meetingSeat: { x: 12.5, y: 1.5 },
    outfit: "#059669",
    hair: "#0f172a",
    skin: "#e0ac69",
    hairStyle: "short",
    glasses: true,
  },
  "analytics-specialist": {
    roomId: "analytics-desk",
    deskTile: { x: 17.5, y: 16.2 },
    meetingSeat: { x: 15.5, y: 1.5 },
    outfit: "#0891b2",
    hair: "#f59e0b",
    skin: "#ffdbac",
    hairStyle: "ponytail",
    glasses: false,
  },
};

window.PET_PROFILES = [
  { id: "pet-cat", name: "Mochi", species: "cat", color: "#1e293b", accent: "#fbbf24", x: 22.5, y: 4.5, home: { x: 22.5, y: 4.5 } },
  { id: "pet-dog", name: "Pixel", species: "dog", color: "#475569", accent: "#f8fafc", x: 12.0, y: 6.5, home: { x: 21.0, y: 4.5 } },
];

window.PIPELINE_WAYPOINTS = [
  { stage: "intake", label: "1. Client Intake", x: 12.0, y: 15.5, color: "#60a5fa" },
  { stage: "gate1", label: "Gate 1: Budget & Scope", x: 5.0, y: 4.5, color: "#f59e0b" },
  { stage: "research", label: "2. AI Research", x: 4.0, y: 15.5, color: "#10b981" },
  { stage: "strategy", label: "3. AI Strategy", x: 4.0, y: 10.0, color: "#ec4899" },
  { stage: "gate2", label: "Gate 2: Strategy Boardroom", x: 14.0, y: 4.5, color: "#06b6d4" },
  { stage: "task-plan", label: "4. AI Task Plan", x: 23.0, y: 15.5, color: "#3b82f6" },
  { stage: "draft", label: "5. AI Draft & Flow", x: 21.5, y: 10.0, color: "#f59e0b" },
  { stage: "qa", label: "6. AI QA & Compliance", x: 11.5, y: 10.0, color: "#8b5cf6" },
  { stage: "analytics", label: "7. AI Analytics", x: 18.0, y: 15.5, color: "#06b6d4" },
  { stage: "report", label: "8. Final Report", x: 14.0, y: 5.0, color: "#3b82f6" },
  { stage: "gate3", label: "Gate 3: CEO Sign-Off", x: 5.0, y: 4.5, color: "#ef4444" },
  { stage: "closed", label: "Delivered & Closed", x: 12.0, y: 17.0, color: "#10b981" },
];
