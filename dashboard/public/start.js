/* Al Sakr Virtual Office — Bilingual Adaptive Landing Page Logic */
const CAPABILITIES = [
  {
    id: "marketing",
    icon: "📈",
    track: "Marketing Campaign",
    tagEn: "Growth & Leads",
    tagAr: "نمو وجذب عملاء",
    en: { title: "Digital Marketing & Growth", desc: "Market research, high-converting copy, SEO, paid ad funnels & lead capture." },
    ar: { title: "التسويق الرقمي والنمو", desc: "أبحاث السوق، كتابة المحتوى الإعلاني، تحسين محركات البحث ومسارات جذب العملاء." },
    qEn: { title: "Marketing Channels & Target Audience", label1: "Target Channels (SEO, LinkedIn, Meta, Google Ads)", ph1: "LinkedIn B2B + Google Search Ads", label2: "Monthly Target (Leads / Sales)", ph2: "50+ qualified inquiries / month" },
    qAr: { title: "قنوات التسويق والجمهور المستهدف", label1: "القنوات المطلوبة (إعلانات، سيو، سوشيال)", ph1: "لينكدإن + إعلانات جوجل", label2: "الهدف الشهري (عملاء / مبيعات)", ph2: "٥٠ عميل محتمل شهرياً" },
    agents: ["Marketing Manager", "Research Analyst", "Content Specialist"],
  },
  {
    id: "ai",
    icon: "🤖",
    track: "AI/ML Implementation",
    tagEn: "Custom AI Agents",
    tagAr: "وكلاء ذكاء اصطناعي",
    en: { title: "AI Agents & Chatbots", desc: "24/7 WhatsApp & Web AI assistants, RAG knowledge bases, and lead qualification." },
    ar: { title: "وكلاء الذكاء الاصطناعي والشات بوت", desc: "مساعد ذكي على واتساب والموقع ٢٤/٧، ربط ببيانات شركتك وتأهيل العملاء." },
    qEn: { title: "AI Assistant Specifications", label1: "Deployment Channels (WhatsApp, Web, Telegram)", ph1: "WhatsApp + Website widget", label2: "Knowledge Sources / Languages", ph2: "Arabic + English product catalog & PDFs" },
    qAr: { title: "مواصفات المساعد الذكي", label1: "قنوات التشغيل (واتساب، موقع، تيليجرام)", ph1: "واتساب + شات الموقع", label2: "مصادر المعرفة واللغات", ph2: "كتالوج المنتجات بالعربية والإنجليزية" },
    agents: ["AI/ML Manager", "Research Analyst"],
  },
  {
    id: "automation",
    icon: "⚙️",
    track: "Workflow Automation",
    tagEn: "n8n & CRM Sync",
    tagAr: "أتمتة العمليات",
    en: { title: "Workflow & CRM Automation", desc: "Connect WhatsApp, CRM/ERP, Google Sheets, invoicing, and daily executive reports." },
    ar: { title: "أتمتة سير العمل والـ CRM", desc: "ربط واتساب مع أنظمة الـ CRM والـ ERP وجداول البيانات والتقارير التلقائية." },
    qEn: { title: "Systems & Workflow Bottlenecks", label1: "Current Tools / CRM / ERP", ph1: "ERPNext, Google Sheets, WhatsApp", label2: "Repetitive Task to Automate", ph2: "Sync incoming leads + auto-send proposals" },
    qAr: { title: "الأنظمة والمهام المتكررة", label1: "الأدوات الحالية (CRM / ERP / Sheets)", ph1: "ERPNext، واتساب، Google Sheets", label2: "المهمة المراد أتمتتها", ph2: "ترحيل العملاء تلقائياً وإرسال التقارير" },
    agents: ["Automation Manager", "Analytics Specialist"],
  },
  {
    id: "media",
    icon: "🎬",
    track: "Marketing + AI Automation",
    tagEn: "AI Visuals & Video",
    tagAr: "تصميم وفيديو ذكي",
    en: { title: "AI Brand Visuals & Video Media", desc: "Studio product showcases, campaign creatives, and short-form promo video specs." },
    ar: { title: "المحتوى المرئي والفيديو بالذكاء الاصطناعي", desc: "صور احترافية للمنتجات، تصاميم حملات إعلانية وفيديوهات ترويجية." },
    qEn: { title: "Creative & Media Brief", label1: "Visual Assets Needed (Images / Reels / Banners)", ph1: "4 product showcase visuals + 1 promo reel", label2: "Brand Colors or Visual Style", ph2: "Modern industrial, clean studio lighting" },
    qAr: { title: "تفاصيل التصميم والميديا", label1: "المواد المطلوبة (صور / فيديو ريلز / بنرات)", ph1: "٤ صور للمنتجات + فيديو تعريفي قصير", label2: "الألوان والهوية البصرية", ph2: "طابع حديث وعصري بإضاءة استوديو" },
    agents: ["Content Specialist", "AI/ML Manager"],
  },
  {
    id: "web_ecom",
    icon: "🛒",
    track: "Marketing + AI Automation",
    tagEn: "Web, Store & ERP",
    tagAr: "مواقع ومتاجر",
    en: { title: "E-Commerce, Web & ERP Systems", desc: "Landing pages, WooCommerce/Shopify optimization, conversion tracking & order alerts." },
    ar: { title: "المتاجر الإلكترونية والمواقع والربط", desc: "صفحات الهبوط، تطوير المتاجر، تتبع التحويلات وإشعارات الطلبات الفورية." },
    qEn: { title: "Store & Platform Details", label1: "Website / Store Platform", ph1: "WordPress / WooCommerce / Custom", label2: "Key Conversion Priority", ph2: "Faster checkout + abandoned cart WhatsApp recovery" },
    qAr: { title: "تفاصيل الموقع أو المتجر", label1: "منصة الموقع الحالية", ph1: "ووردبريس / ووكومرس / متجر خاص", label2: "أهم أولوية للتحسين", ph2: "رفع المبيعات واسترجاع السلات المتروكة عبر واتساب" },
    agents: ["Automation Manager", "Marketing Manager", "Analytics Specialist"],
  },
  {
    id: "custom",
    icon: "✨",
    track: "Custom Business Solution",
    tagEn: "Tailored Scope",
    tagAr: "حل مخصص بالكامل",
    en: { title: "Custom Business Need", desc: "Have a unique workflow, multi-branch setup, or specialized AI requirement? Build it cleanly." },
    ar: { title: "متطلب عمل خاص ومخصص", desc: "هل لديك فكرة أو تحدٍ تشغيلي خاص؟ صمّم الحل المناسب لطبيعة عملك بدقة." },
    qEn: { title: "Custom Solution Notes", label1: "Industry / Niche", ph1: "Industrial Packaging / Medical / Real Estate", label2: "Expected Deliverables", ph2: "End-to-end custom workflow" },
    qAr: { title: "تفاصيل المتطلب الخاص", label1: "المجال / القطاع", ph1: "تغليف صناعي / طبي / عقارات", label2: "المخرجات المتوقعة", ph2: "حل متكامل مخصص لاحتياج الشركة" },
    agents: ["Marketing Manager", "AI/ML Manager", "Automation Manager"],
  },
];

const FAQS = [
  {
    en: ["How fast do you start after I submit my brief?", "Immediately. You receive a live Case ID and tracking portal link on submission, and our CEO reviews and approves Gate 1 kickoff within hours."],
    ar: ["كم يستغرق بدء العمل بعد إرسال الطلب؟", "فوراً. تحصل على رقم حالة ورابط بوابة متابعة حي مباشرة بعد الإرسال، ويراجع المدير التنفيذي البوابة الأولى لبدء التنفيذ خلال ساعات."],
  },
  {
    en: ["Does AI run unchecked, or do humans verify everything?", "Every critical milestone (Budget & Scope, Growth Strategy, and Final Delivery) pauses at a mandatory human CEO approval gate, plus our automated QA compliance audit must score ≥ 70/100."],
    ar: ["هل يعمل الذكاء الاصطناعي دون رقابة أم هناك مراجعة بشرية؟", "كل مرحلة حاسمة (الميزانية والنطاق، الاستراتيجية، والتسليم النهائي) تمر بموافقة إلزامية من المدير التنفيذي، بالإضافة لفحص جودة والتزام إلزامي قبل النشر."],
  },
  {
    en: ["Can I combine Marketing, AI Chatbots, and Automation in one project?", "Yes — select multiple cards in Step 1 of the Smart Brief and our estimator will combine the right specialists into a single unified roadmap."],
    ar: ["هل يمكن دمج التسويق مع الشات بوت والأتمتة في مشروع واحد؟", "نعم بالتأكيد — اختر أكثر من خدمة في الخطوة الأولى وسيقوم النظام بتخصيص فريق متكامل وخطة موحدة لمشروعك."],
  },
  {
    en: ["How do I track progress?", "You get a private HMAC-secured Client Status Portal link immediately after submitting, plus optional direct milestone summaries on WhatsApp."],
    ar: ["كيف أتابع تقدم مشروعي؟", "تحصل فوراً على رابط بوابة عميل خاصة وآمنة لمتابعة جميع المراحل الثماني لحظياً، مع خيار إرسال التحديثات مباشرة على واتساب."],
  },
];

const I18N = {
  en: {
    brand: "Al Sakr Virtual Office",
    navServices: "Services",
    navProcess: "How It Works",
    navWizard: "Smart Brief",
    navFaq: "FAQ",
    navCta: "Start Your Project",
    eyebrow: "AI-First Operations · Human CEO Oversight",
    heroTitle: "Marketing, AI Agents & Workflow Automation Built Around Your Business",
    heroLead: "Tell us what you want to grow or automate. Our AI research, strategy, creative, and engineering specialists draft your roadmap — with mandatory human CEO approval at every milestone and a live Client Portal link from day one.",
    heroBtnPrimary: "🚀 Build Your Smart Brief",
    heroBtnAi: "💬 Ask AI Consultant",
    trust1: "⚡ Instant Case ID & Portal",
    trust2: "🛡️ Human CEO Gate Approval",
    trust3: "🔍 Automated QA & Compliance",
    trust4: "💬 Direct WhatsApp Updates",
    secServicesTitle: "Select What Fits Your Business",
    secServicesSub: "Click any capability below to include it in your custom brief and unlock tailored estimation.",
    secProcTitle: "How Your Project Moves From Brief to Delivery",
    secProcSub: "Fast multi-agent execution combined with strict human review gates.",
    p1t: "Smart Brief & Portal", p1d: "Submit your goals below to receive a unique Case ID and private live tracking link.",
    p2t: "AI Research & Strategy", p2d: "Our analysts benchmark competitors and draft an actionable growth/automation plan for CEO review.",
    p3t: "Build, Media & QA Audit", p3d: "Campaign assets, workflows, and visuals pass a mandatory compliance & quality score before release.",
    p4t: "Launch & Live Telemetry", p4d: "Receive KPI instrumentation, printable dossiers, and optional WhatsApp milestone summaries.",
    secWizTitle: "Smart Project Brief & Instant Estimator",
    secWizSub: "Our questions automatically adapt to the services you choose.",
    s1Heading: "What would you like us to build or grow?",
    s1Hint: "Select one or more areas (you can customize details next).",
    lblCustomNeed: "Describe your custom requirement *",
    s2Heading: "Tailored Scope Questions",
    lblMainGoal: "Main Business Goal & Success Metric *",
    s3Heading: "Budget, Timeline & Delivery Updates",
    lblBudget: "Estimated Budget Tier *",
    lblTimeline: "Target Timeline *",
    lblWaUpdates: "Send me direct milestone & delivery notifications on WhatsApp",
    lblExtra: "Links, Existing Website, or Competitor Examples (Optional)",
    s4Heading: "Your Contact Details & Confirmation",
    lblName: "Your Full Name *",
    lblCompany: "Company / Brand Name",
    lblWhatsapp: "WhatsApp Number (with Country Code) *",
    lblEmail: "Work Email *",
    lblReviewTitle: "Brief Summary Ready for Review",
    confTitle: "Your Project Case Is Live!",
    confSub: "Our CEO has been alerted on Telegram & WhatsApp to approve kickoff.",
    confPortalBtn: "🔗 Open Live Client Status Portal",
    confWaBtn: "💬 Message CEO on WhatsApp",
    confAgainBtn: "+ Submit Another Request",
    btnBack: "← Back",
    btnNext: "Next Step →",
    btnSubmit: "🚀 Launch Brief & Get Portal",
    estTitle: "⚡ Live Scope Estimator",
    estSub: "Updates automatically as you customize your brief.",
    estTrackLbl: "Primary Track",
    estTierLbl: "Recommended Tier",
    estTimeLbl: "Estimated Turnaround",
    estGatesLbl: "Quality Control",
    estGatesVal: "3 CEO Approval Gates",
    estTeamLbl: "Assigned Virtual Office Team:",
    secFaqTitle: "Frequently Asked Questions",
    footerTeamLogin: "Team Command Center",
    aiFab: "💬 Ask AI Consultant",
    aiTitle: "🤖 Al Sakr AI Solutions Consultant",
    aiSend: "Send",
    aiWelcome: "Hi! Tell me a little about your business goal, and I will recommend the best Marketing, AI Agent, or Automation plan for you.",
    aiChips: ["Which package fits my business?", "Can you automate WhatsApp + CRM?", "Estimate timeline for marketing + AI"],
    errSelectOne: "Please select at least one service need above.",
    errNeedGoal: "Please describe your main business goal.",
    errNeedContact: "Please fill in your name, WhatsApp number, and valid email.",
  },
  ar: {
    brand: "مكتب الصقر الافتراضي",
    navServices: "الخدمات",
    navProcess: "آلية العمل",
    navWizard: "نموذج المشروع الذكي",
    navFaq: "الأسئلة الشائعة",
    navCta: "ابدأ مشروعك",
    eyebrow: "تشغيل ذكي متعدد الوكلاء · إشراف مباشر من الإدارة",
    heroTitle: "التسويق الرقمي، وكلاء الذكاء الاصطناعي وأتمتة الأعمال المصممة لشركتك",
    heroLead: "أخبرنا بأهدافك وسيتولى فريقنا من وكلاء البحث والاستراتيجية والمحتوى والأتمتة إعداد خطتك — مع موافقة بشرية من المدير التنفيذي في كل مرحلة وبوابة متابعة حية من اللحظة الأولى.",
    heroBtnPrimary: "🚀 صمّم خطة مشروعك الآن",
    heroBtnAi: "💬 اسأل المستشار الذكي",
    trust1: "⚡ رقم حالة وبوابة متابعة فورية",
    trust2: "🛡️ موافقة بشرية في 3 بوابات",
    trust3: "🔍 تدقيق جودة وامتثال تلقائي",
    trust4: "💬 إشعارات فورية عبر واتساب",
    secServicesTitle: "اختر ما يناسب احتياجات عملك",
    secServicesSub: "اضغط على أي خدمة لإضافتها إلى طلبك الذكي ومشاهدة التقدير الفوري.",
    secProcTitle: "كيف ينتقل مشروعك من الفكرة إلى التسليم",
    secProcSub: "تنفيذ سريع بالذكاء الاصطناعي مع ضمان الجودة البشرية في كل خطوة.",
    p1t: "النموذج الذكي والبوابة", p1d: "أرسل تفاصيل مشروعك لتحصل فوراً على رقم الحالة ورابط بوابة المتابعة الخاصة بك.",
    p2t: "البحث والاستراتيجية", p2d: "يدرس المحللون المنافسين ويعدّون خطة عمل دقيقة لموافقة المدير التنفيذي.",
    p3t: "التنفيذ والميديا والجودة", p3d: "تخضع المخرجات والأنظمة والمرئيات لفحص جودة وامتثال صارم قبل الاعتماد.",
    p4t: "الإطلاق وتقارير الأداء", p4d: "تستلم مؤشرات القياس والتقارير الاحترافية وتحديثات واتساب المباشرة.",
    secWizTitle: "نموذج المشروع الذكي والحاسبة الفورية",
    secWizSub: "تتكيف الأسئلة تلقائياً حسب الخدمات التي تختارها.",
    s1Heading: "ما الذي ترغب في بنائه أو تطويره؟",
    s1Hint: "اختر مجالاً واحداً أو أكثر (ستظهر أسئلة مخصصة لكل اختيار).",
    lblCustomNeed: "اشرح متطلبك الخاص *",
    s2Heading: "أسئلة مخصصة لنطاق مشروعك",
    lblMainGoal: "الهدف التجاري الرئيسي ومقياس النجاح *",
    s3Heading: "الميزانية، الجدول الزمني والتحديثات",
    lblBudget: "نطاق الميزانية التقديري *",
    lblTimeline: "المدة المستهدفة *",
    lblWaUpdates: "أرسل لي تحديثات المراحل والتسليم مباشرة على واتساب",
    lblExtra: "روابط الموقع الحالي أو أمثلة منافسين (اختياري)",
    s4Heading: "بيانات التواصل والمراجعة النهائية",
    lblName: "الاسم الكامل *",
    lblCompany: "اسم الشركة / النشاط",
    lblWhatsapp: "رقم الواتساب (مع كود الدولة) *",
    lblEmail: "البريد الإلكتروني *",
    lblReviewTitle: "ملخص الطلب الجاهز للإرسال",
    confTitle: "تم تسجيل مشروعك بنجاح!",
    confSub: "تم إرسال إشعار فوري للمدير التنفيذي لبدء المرحلة الأولى.",
    confPortalBtn: "🔗 افتح بوابة متابعة المشروع",
    confWaBtn: "💬 تواصل مع الإدارة عبر واتساب",
    confAgainBtn: "+ إرسال طلب مشروع جديد",
    btnBack: "← السابق",
    btnNext: "التالي →",
    btnSubmit: "🚀 إرسال الطلب والحصول على البوابة",
    estTitle: "⚡ التقدير الفوري للنطاق",
    estSub: "يتحدث تلقائياً مع كل اختيار في النموذج.",
    estTrackLbl: "المسار الرئيسي",
    estTierLbl: "الباقة المقترحة",
    estTimeLbl: "المدة التقديرية",
    estGatesLbl: "ضبط الجودة",
    estGatesVal: "3 بوابات موافقة تنفيذية",
    estTeamLbl: "الفريق المخصص للمشروع:",
    secFaqTitle: "الأسئلة الشائعة",
    footerTeamLogin: "لوحة تحكم الفريق",
    aiFab: "💬 اسأل المستشار الذكي",
    aiTitle: "🤖 مستشار الحلول الذكي — الصقر",
    aiSend: "إرسال",
    aiWelcome: "أهلاً بك! أخبرني باختصار عن نشاطك أو ما تريد أتمتته، وسأقترح عليك الباقة والخطوات الأنسب فوراً.",
    aiChips: ["ما الباقة الأنسب لنشاطي؟", "هل يمكن ربط واتساب بالـ CRM؟", "كم يستغرق إطلاق حملة وأتمتة؟"],
    errSelectOne: "يرجى اختيار خدمة واحدة على الأقل للمتابعة.",
    errNeedGoal: "يرجى كتابة الهدف الرئيسي للمشروع.",
    errNeedContact: "يرجى إدخال الاسم ورقم الواتساب والبريد الإلكتروني.",
  },
};

let LANG = localStorage.getItem("vo_landing_lang") || "en";
let THEME = localStorage.getItem("vo_landing_theme") || "dark";
let STEP = 1;
const SELECTED = new Set(["marketing"]);
const ADAPTIVE_VALUES = {};
const AI_HISTORY = [];

const API_BASE = window.location.pathname.startsWith("/start")
  ? "."
  : "https://n8n.alsakronline.com/start";

window.addEventListener("DOMContentLoaded", () => {
  applyTheme(THEME);
  applyLang(LANG);
  initAiChat();
});

function toggleTheme() {
  applyTheme(THEME === "dark" ? "light" : "dark");
}

function applyTheme(t) {
  THEME = t === "light" ? "light" : "dark";
  document.documentElement.setAttribute("data-theme", THEME);
  localStorage.setItem("vo_landing_theme", THEME);
  const btn = document.getElementById("btnTheme");
  if (btn) btn.textContent = THEME === "dark" ? "☀️" : "🌙";
}

function toggleLang() {
  applyLang(LANG === "en" ? "ar" : "en");
}

function applyLang(l) {
  LANG = l === "ar" ? "ar" : "en";
  localStorage.setItem("vo_landing_lang", LANG);
  document.documentElement.lang = LANG;
  document.documentElement.dir = LANG === "ar" ? "rtl" : "ltr";
  const dict = I18N[LANG];
  document.querySelectorAll("[data-i18n]").forEach((el) => {
    const key = el.getAttribute("data-i18n");
    if (dict[key]) el.textContent = dict[key];
  });
  const btn = document.getElementById("btnLang");
  if (btn) btn.textContent = LANG === "en" ? "العربية" : "English";
  renderCapabilities();
  renderNeedPills();
  renderAdaptiveFields();
  renderFaq();
  refreshEstimator();
  renderAiChips();
  updateWizardProgress();
}

function toggleCap(id) {
  if (SELECTED.has(id)) {
    if (SELECTED.size > 1) SELECTED.delete(id);
  } else {
    SELECTED.add(id);
  }
  renderCapabilities();
  renderNeedPills();
  renderAdaptiveFields();
  refreshEstimator();
}

function renderCapabilities() {
  const host = document.getElementById("capGrid");
  if (!host) return;
  host.innerHTML = CAPABILITIES.map((c) => {
    const t = c[LANG];
    const tag = LANG === "ar" ? c.tagAr : c.tagEn;
    const sel = SELECTED.has(c.id);
    return `
      <div class="cap-card ${sel ? "selected" : ""}" onclick="toggleCap('${c.id}'); document.getElementById('wizard').scrollIntoView({behavior:'smooth'});">
        <div class="cap-icon">${c.icon}</div>
        <h3>${escHtml(t.title)}</h3>
        <p>${escHtml(t.desc)}</p>
        <span class="cap-tag">${sel ? "✓ " : ""}${escHtml(tag)}</span>
      </div>`;
  }).join("");
}

function renderNeedPills() {
  const host = document.getElementById("needPills");
  if (!host) return;
  host.innerHTML = CAPABILITIES.map((c) => {
    const sel = SELECTED.has(c.id);
    return `
      <label class="need-pill ${sel ? "selected" : ""}" onclick="event.preventDefault(); toggleCap('${c.id}');">
        <input type="checkbox" ${sel ? "checked" : ""} />
        <span>${c.icon} ${escHtml(c[LANG].title)}</span>
      </label>`;
  }).join("");
  document.getElementById("customNeedWrap").style.display = SELECTED.has("custom") ? "block" : "none";
}

function renderAdaptiveFields() {
  const host = document.getElementById("adaptiveFieldsHost");
  if (!host) return;
  const arr = Array.from(SELECTED).map((id) => CAPABILITIES.find((c) => c.id === id)).filter(Boolean);
  host.innerHTML = arr.map((c) => {
    const q = LANG === "ar" ? c.qAr : c.qEn;
    const k1 = `${c.id}_1`;
    const k2 = `${c.id}_2`;
    return `
      <div class="adapt-group">
        <h4>${c.icon} ${escHtml(q.title)}</h4>
        <div class="field-grid">
          <div class="field">
            <label>${escHtml(q.label1)}</label>
            <input value="${escAttr(ADAPTIVE_VALUES[k1] || "")}" placeholder="${escAttr(q.ph1)}" oninput="ADAPTIVE_VALUES['${k1}']=this.value" />
          </div>
          <div class="field">
            <label>${escHtml(q.label2)}</label>
            <input value="${escAttr(ADAPTIVE_VALUES[k2] || "")}" placeholder="${escAttr(q.ph2)}" oninput="ADAPTIVE_VALUES['${k2}']=this.value" />
          </div>
        </div>
      </div>`;
  }).join("");
}

function refreshEstimator() {
  const arr = Array.from(SELECTED).map((id) => CAPABILITIES.find((c) => c.id === id)).filter(Boolean);
  const track = arr.length > 1 ? "Marketing + AI Automation" : (arr[0]?.track || "Marketing + AI Automation");
  const tierMap = {
    "$500 - $1,500 (Starter Sprint)": LANG === "ar" ? "باقة البداية السريعة" : "Starter Sprint",
    "$1,500 - $3,500 (Growth Engine)": LANG === "ar" ? "محرك النمو والأتمتة" : "Growth Engine",
    "$3,500 - $7,500 (Full Stack Automation)": LANG === "ar" ? "أتمتة متكاملة" : "Full Stack Suite",
    "$7,500+ / Monthly Retainer": LANG === "ar" ? "شراكة شهرية مدارة" : "Managed Retainer",
  };
  const bVal = document.getElementById("inBudget")?.value || "";
  const tVal = document.getElementById("inTimeline")?.value || "3-4 weeks";
  document.getElementById("estTrack").textContent = track;
  document.getElementById("estTier").textContent = tierMap[bVal] || (arr.length > 2 ? "Full Stack Suite" : "Custom Growth");
  document.getElementById("estTime").textContent = tVal;

  const teamSet = new Set();
  arr.forEach((c) => c.agents.forEach((a) => teamSet.add(a)));
  document.getElementById("estTeamChips").innerHTML = Array.from(teamSet)
    .map((a) => `<span class="est-chip">${escHtml(a)}</span>`)
    .join("");
}

function updateWizardProgress() {
  const pct = STEP * 25;
  const lbl = LANG === "ar" ? `الخطوة ${STEP} من 4` : `Step ${STEP} of 4`;
  document.getElementById("wizStepLabel").textContent = lbl;
  document.getElementById("wizStepPct").textContent = pct + "%";
  document.getElementById("wizProgBar").style.width = pct + "%";
  for (let i = 1; i <= 4; i++) {
    document.getElementById("wizStep" + i).style.display = i === STEP ? "block" : "none";
  }
  document.getElementById("btnPrev").style.visibility = STEP > 1 ? "visible" : "hidden";
  document.getElementById("btnNext").style.display = STEP < 4 ? "inline-flex" : "none";
  document.getElementById("btnSubmit").style.display = STEP === 4 ? "inline-flex" : "none";
  if (STEP === 4) renderReviewSummary();
}

function showErr(msg) {
  const el = document.getElementById("wizError");
  if (!msg) { el.style.display = "none"; el.textContent = ""; return; }
  el.textContent = msg;
  el.style.display = "block";
}

function nextStep() {
  showErr("");
  const dict = I18N[LANG];
  if (STEP === 1 && SELECTED.size === 0) return showErr(dict.errSelectOne);
  if (STEP === 2) {
    const goals = (document.getElementById("inGoals").value || "").trim();
    if (!goals) return showErr(dict.errNeedGoal);
  }
  if (STEP < 4) {
    STEP++;
    updateWizardProgress();
  }
}

function prevStep() {
  showErr("");
  if (STEP > 1) {
    STEP--;
    updateWizardProgress();
  }
}

function composeScopeText() {
  const needs = Array.from(SELECTED).map((id) => CAPABILITIES.find((c) => c.id === id)).filter(Boolean);
  const parts = [];
  parts.push("Selected Services: " + needs.map((n) => n.en.title).join(", "));
  if (SELECTED.has("custom") && document.getElementById("inCustomNeed").value.trim()) {
    parts.push("Custom Requirement: " + document.getElementById("inCustomNeed").value.trim());
  }
  needs.forEach((c) => {
    const v1 = ADAPTIVE_VALUES[`${c.id}_1`];
    const v2 = ADAPTIVE_VALUES[`${c.id}_2`];
    if (v1 || v2) parts.push(`${c.en.title} Details: ${[v1, v2].filter(Boolean).join(" | ")}`);
  });
  const goal = (document.getElementById("inGoals").value || "").trim();
  if (goal) parts.push("Main Goal: " + goal);
  const extra = (document.getElementById("inBriefExtra").value || "").trim();
  if (extra) parts.push("Reference URL: " + extra);
  return parts.join("\n");
}

function renderReviewSummary() {
  document.getElementById("wizReviewBox").textContent =
    `${composeScopeText()}\nBudget: ${document.getElementById("inBudget").value}\nTimeline: ${document.getElementById("inTimeline").value}`;
}

async function submitBrief() {
  showErr("");
  const dict = I18N[LANG];
  const clientName = (document.getElementById("inName").value || "").trim();
  const whatsapp = (document.getElementById("inWhatsapp").value || "").trim();
  const email = (document.getElementById("inEmail").value || "").trim();
  if (!clientName || !whatsapp || !email) return showErr(dict.errNeedContact);

  const btn = document.getElementById("btnSubmit");
  btn.disabled = true;
  const orig = btn.textContent;
  btn.textContent = LANG === "ar" ? "جاري الإرسال…" : "Submitting…";

  const mediaNeeded = SELECTED.has("media");
  const mediaBrief = mediaNeeded
    ? [ADAPTIVE_VALUES.media_1, ADAPTIVE_VALUES.media_2].filter(Boolean).join(" — ") || "Visual showcase assets"
    : "";

  const payload = {
    clientName,
    company: (document.getElementById("inCompany").value || "").trim(),
    whatsapp,
    email,
    contact: `${whatsapp} | ${email}`,
    serviceType: document.getElementById("estTrack").textContent,
    tier: document.getElementById("estTier").textContent,
    budget: document.getElementById("inBudget").value,
    timeline: document.getElementById("inTimeline").value,
    scope: composeScopeText(),
    selectedNeeds: Array.from(SELECTED),
    mediaNeeded,
    mediaBrief,
    deliverToClient: document.getElementById("inDeliverWa").checked,
    lang: LANG,
    _website: document.getElementById("inHp").value,
  };

  try {
    const res = await fetch(`${API_BASE}/api/intake`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const out = await res.json();
    if (!res.ok || !out.ok) throw new Error(out.error || "Submission failed");

    for (let i = 1; i <= 4; i++) document.getElementById("wizStep" + i).style.display = "none";
    document.getElementById("wizNavBtns").style.display = "none";
    document.getElementById("wizProgressWrap").style.display = "none";
    document.getElementById("confCaseId").textContent = out.caseId;
    document.getElementById("confPortalBtn").href = out.portalUrl;
    document.getElementById("confWaBtn").href = out.whatsappUrl;
    document.getElementById("wizConfirm").style.display = "block";
  } catch (e) {
    showErr(e.message);
  } finally {
    btn.disabled = false;
    btn.textContent = orig;
  }
}

function resetWizard() {
  STEP = 1;
  document.getElementById("wizConfirm").style.display = "none";
  document.getElementById("wizNavBtns").style.display = "flex";
  document.getElementById("wizProgressWrap").style.display = "block";
  updateWizardProgress();
}

function renderFaq() {
  const host = document.getElementById("faqList");
  if (!host) return;
  host.innerHTML = FAQS.map((item, idx) => {
    const [q, a] = item[LANG];
    return `
      <div class="faq-item ${idx === 0 ? "open" : ""}">
        <button class="faq-q" onclick="this.parentElement.classList.toggle('open')">
          <span>${escHtml(q)}</span><span>+</span>
        </button>
        <div class="faq-a">${escHtml(a)}</div>
      </div>`;
  }).join("");
}

/* AI Pre-Sales Consultant Widget */
function toggleAiWidget(force) {
  const p = document.getElementById("aiPanel");
  const open = typeof force === "boolean" ? force : !p.classList.contains("open");
  p.classList.toggle("open", open);
}

function initAiChat() {
  if (!AI_HISTORY.length) AI_HISTORY.push({ role: "assistant", content: I18N[LANG].aiWelcome });
  renderAiMessages();
  renderAiChips();
}

function renderAiChips() {
  const host = document.getElementById("aiChips");
  if (!host) return;
  host.innerHTML = I18N[LANG].aiChips.map(
    (c) => `<button type="button" class="ai-chip" onclick="quickAi('${escAttr(c)}')">${escHtml(c)}</button>`
  ).join("");
}

function renderAiMessages() {
  const host = document.getElementById("aiMsgs");
  if (!host) return;
  host.innerHTML = AI_HISTORY.map(
    (m) => `<div class="ai-msg ${m.role === "user" ? "user" : "bot"}">${escHtml(m.content)}</div>`
  ).join("");
  host.scrollTop = host.scrollHeight;
}

function quickAi(text) {
  document.getElementById("aiInput").value = text;
  sendAiConsult(new Event("submit"));
}

async function sendAiConsult(e) {
  e.preventDefault();
  const inp = document.getElementById("aiInput");
  const btn = document.getElementById("aiSendBtn");
  const msg = (inp.value || "").trim();
  if (!msg) return;
  AI_HISTORY.push({ role: "user", content: msg });
  inp.value = "";
  renderAiMessages();

  btn.disabled = true;
  try {
    const res = await fetch(`${API_BASE}/api/consult`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        message: msg,
        lang: LANG,
        selectedNeeds: Array.from(SELECTED),
        history: AI_HISTORY.slice(-4),
      }),
    });
    const out = await res.json();
    AI_HISTORY.push({ role: "assistant", content: out.reply || out.error || "Please try again." });
  } catch (err) {
    AI_HISTORY.push({ role: "assistant", content: "Error connecting: " + err.message });
  } finally {
    btn.disabled = false;
    renderAiMessages();
  }
}

function escHtml(s) {
  return String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}
function escAttr(s) {
  return escHtml(s).replace(/'/g, "&#39;");
}
