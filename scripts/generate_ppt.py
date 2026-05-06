"""
Generate DelayGuard AI hackathon PPT matching CBRE styling.
Run: python scripts/generate_ppt.py
Output: ~/Downloads/DelayGuard_AI_Hackathon.pptx
"""
from pptx import Presentation
from pptx.util import Emu, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.oxml.ns import qn
from lxml import etree

# ── colours ──────────────────────────────────────────────────────────────────
C = {
    "dark_green":   RGBColor(0x00, 0x3F, 0x2D),
    "mid_green":    RGBColor(0x0F, 0x6E, 0x56),
    "lt_green_bg":  RGBColor(0xE1, 0xF5, 0xEE),
    "dk_green_text":RGBColor(0x3B, 0x6D, 0x11),
    "lt_green_bg2": RGBColor(0xEA, 0xF3, 0xDE),
    "purple":       RGBColor(0x53, 0x4A, 0xB7),
    "lt_purple_bg": RGBColor(0xEE, 0xED, 0xFE),
    "amber":        RGBColor(0xBA, 0x75, 0x17),
    "lt_amber_bg":  RGBColor(0xFA, 0xEE, 0xDA),
    "rust":         RGBColor(0x99, 0x3C, 0x1D),
    "lt_rust_bg":   RGBColor(0xFA, 0xEC, 0xE7),
    "blue":         RGBColor(0x18, 0x5F, 0xA5),
    "lt_blue_bg":   RGBColor(0xE6, 0xF1, 0xFB),
    "yellow_bg":    RGBColor(0xFF, 0xF3, 0xCD),
    "yellow_text":  RGBColor(0x85, 0x64, 0x04),
    "gray_bg":      RGBColor(0xF3, 0xF4, 0xF6),
    "gray_text":    RGBColor(0x6B, 0x72, 0x80),
    "body_text":    RGBColor(0x1F, 0x29, 0x37),
    "white":        RGBColor(0xFF, 0xFF, 0xFF),
    "mint_text":    RGBColor(0xCC, 0xE8, 0xDF),
}

W = 12188952   # slide width
H = 6858000    # slide height
FOOT_TOP  = 6693408
FOOT_H    = 164592
HDR_H_BIG = 1234440   # tall header (title slides)
HDR_H_SM  = 822960    # short header (content slides)
MARGIN    = 320040


# ── helpers ──────────────────────────────────────────────────────────────────
def rgb(color): return color

def add_rect(slide, x, y, w, h, fill_color, line=False):
    shape = slide.shapes.add_shape(1, Emu(x), Emu(y), Emu(w), Emu(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    shape.line.fill.background()
    if not line:
        shape.line.fill.background()
    return shape

def add_text(slide, x, y, w, h, text, size_pt, bold, color,
             align=PP_ALIGN.LEFT, wrap=True):
    tb = slide.shapes.add_textbox(Emu(x), Emu(y), Emu(w), Emu(h))
    tf = tb.text_frame
    tf.word_wrap = wrap
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.bold = bold
    run.font.size = Pt(size_pt)
    run.font.color.rgb = color
    return tb

def add_footer(slide, page, total):
    add_rect(slide, 0, FOOT_TOP, W, FOOT_H, C["dark_green"])
    add_text(slide, MARGIN, FOOT_TOP+9144, 9144000, 146304,
             "CBRE  ·  DelayGuard AI  ·  Reimagine Client Experiences",
             7, False, C["white"])
    add_text(slide, 11430000, FOOT_TOP+9144, 640080, 146304,
             f"{page} / {total}", 7, False, C["white"], PP_ALIGN.RIGHT)

def section_card(slide, x, y, w, h, accent_color, bg_color,
                 label, label_color, title, body, body_size=9):
    """A colored card with left accent bar, label, title, body text."""
    add_rect(slide, x, y, w, h, bg_color)
    add_rect(slide, x + 137160, y + 137160, 256032, int(h * 0.07), accent_color)
    add_text(slide, x + 137160, y + 228600, w - 182880, 164592,
             label, 7.5, True, label_color)
    add_text(slide, x + 137160, y + 420000, w - 182880, h - 480000,
             body, body_size, False, C["body_text"])


# ── create presentation ──────────────────────────────────────────────────────
def new_prs():
    prs = Presentation()
    prs.slide_width  = Emu(W)
    prs.slide_height = Emu(H)
    return prs

def blank_slide(prs):
    layout = prs.slide_layouts[6]   # blank
    return prs.slides.add_slide(layout)


# ═══════════════════════════════════════════════════════════════════════════
# SLIDE 1 — Title / Cover
# ═══════════════════════════════════════════════════════════════════════════
def slide_title(prs):
    s = blank_slide(prs)
    add_rect(s, 0, 0, W, H, C["white"])
    add_rect(s, 0, 0, W, HDR_H_BIG, C["dark_green"])

    # badges
    for bx, label, bg, fg in [
        (320040, "Ready for Review", C["yellow_bg"], C["yellow_text"]),
        (2240280, "BOE", C["lt_green_bg"], C["dark_green"]),
        (4160520, "Reimagine Client Experiences", C["lt_green_bg"], C["dark_green"]),
    ]:
        add_rect(s, bx, 164592, 1737360, 201168, bg)
        add_text(s, bx+45720, 164592, 1645920, 201168, label, 7, True, fg)

    add_text(s, MARGIN, 402336, 11430000, 384048,
             "DelayGuard AI  —  Project Delay → Financial Impact Predictor",
             20, True, C["white"])
    add_text(s, MARGIN, 804672, 11430000, 228600,
             "Submitted by Shib S / Shikhar   ·   Agentic delay cascade predictor with financial exposure quantification & GenAI narratives",
             9, False, C["mint_text"])

    # Description
    add_rect(s, 274320, 1325880, 11640312, 777240, C["lt_green_bg"])
    add_rect(s, 411480, 1389888, 256032, 50292, C["mid_green"])
    add_text(s, 411480, 1444752, 1828800, 164592, "DESCRIPTION", 7.5, True, C["mid_green"])
    add_text(s, 411480, 1618488, 11247120, 438912,
             "An AI engine that predicts how milestone delays trigger cascading cost increases, penalties, and downstream "
             "timeline shifts. It models each project as a dependency graph (DAG), propagates delay risk forward through "
             "the chain, quantifies financial exposure at each node (LD penalties, overhead burn, revenue-at-risk), and "
             "uses Generative AI to surface plain-language \"impact chains\" — enabling PMs and leadership to act before "
             "slippages become unrecoverable.", 9, False, C["body_text"])

    # 4 lower cards
    cards = [
        (274320, 2194560, 5669280, 1719072,
         C["rust"], C["lt_rust_bg"], "IMPACT TO CBRE", C["rust"],
         "• Prevents avoidable LD penalties and liquidated damages\n"
         "• Reduces last-minute escalations consuming senior PM bandwidth\n"
         "• Improves delivery predictability across construction, FM, and IT portfolios\n"
         "• Enables proactive planning rather than reactive firefighting\n"
         "• Directly supports client satisfaction and retention metrics"),
        (6080760, 2194560, 5669280, 1719072,
         C["purple"], C["lt_purple_bg"], "BUSINESS IMPACT", C["purple"],
         "• Hard cost avoidance through early penalty prevention\n"
         "• Reduced project overrun rates and improved burn-rate discipline\n"
         "• Reusable financial impact model across all accounts and geographies\n"
         "• Shifts executive conversations from 'what happened' to 'what will happen'\n"
         "• Quantified risk exposure replaces subjective status reporting"),
        (274320, 4023360, 5669280, 1719072,
         C["amber"], C["lt_amber_bg"], "INNOVATION OF AI SOLUTION", C["amber"],
         "• Delay propagation modeled as a directed acyclic graph (DAG)\n"
         "• A milestone slip traced forward with probability-weighted financial estimates\n"
         "• Monte Carlo simulation provides P10/P50/P90 confidence-interval forecasts\n"
         "• GenAI converts risk scores into named impact chains in plain business language\n"
         "• Example: \"2-week permitting slip → 3-week handover delay + $180K LD clause\""),
        (6080760, 4023360, 5669280, 1719072,
         C["blue"], C["lt_blue_bg"], "QUALITY OF IMPLEMENTATION", C["blue"],
         "• Integrates with PJM via REST APIs — no new data entry required from PMs\n"
         "• Model accuracy improves as completed project outcomes feed quarterly retraining\n"
         "• Clear explainability embedded at every prediction step\n"
         "• Phased rollout: advisory insights first, automated alerts second\n"
         "• Strong governance and auditability at each stage"),
    ]
    for cx, cy, cw, ch, ac, bg, lbl, lc, body in cards:
        add_rect(s, cx, cy, cw, ch, bg)
        add_rect(s, cx+137160, cy+137160, 256032, 54864, ac)
        add_text(s, cx+137160, cy+228600, cw-182880, 182880, lbl, 7.5, True, lc)
        add_text(s, cx+137160, cy+460000, cw-182880, ch-520000, body, 9, False, C["body_text"])

    # Market Readiness bar
    add_rect(s, 274320, 5815584, 11640312, 768096, C["lt_green_bg2"])
    add_rect(s, 411480, 5870448, 256032, 50292, C["dk_green_text"])
    add_text(s, 411480, 5925312, 1828800, 164592, "MARKET READINESS", 7.5, True, C["dk_green_text"])
    add_text(s, 411480, 6089904, 11247120, 438912,
             "Scalable across all CBRE project types (construction, FM, IT). Most data already exists in PJM — "
             "milestone dates, budget forecasts, and progress updates are live. Primary gap: contract metadata "
             "(penalty clauses, LD thresholds). Financial model reusable across all accounts. Ready for phased "
             "deployment as a PJM-embedded advisory module — no greenfield data infrastructure required.",
             9, False, C["body_text"])

    add_footer(s, 1, 6)


# ═══════════════════════════════════════════════════════════════════════════
# SLIDE 2 — The Problem
# ═══════════════════════════════════════════════════════════════════════════
def slide_problem(prs):
    s = blank_slide(prs)
    add_rect(s, 0, 0, W, H, C["white"])
    add_rect(s, 0, 0, W, HDR_H_SM, C["dark_green"])
    add_text(s, MARGIN, 73152, W-640080, 347472, "The Problem", 20, True, C["white"])
    add_text(s, MARGIN, 475488, W-640080, 201168,
             "DelayGuard AI  ·  Why project delay management is broken", 9, False, C["mint_text"])

    stats = [
        (C["rust"], C["lt_rust_bg"],
         "80 %", "of major construction projects overrun — avg 20 months late, 80 % over budget",
         "McKinsey Global Infrastructure Initiative"),
        (C["amber"], C["lt_amber_bg"],
         "$1.8 T", "lost annually in global construction delays — equivalent to 2 % of world GDP",
         "World Economic Forum, 2023"),
        (C["blue"], C["lt_blue_bg"],
         "Reactive", "Current PJM flags a delay only after it has happened — zero predictive horizon",
         "CBRE internal PM survey"),
        (C["purple"], C["lt_purple_bg"],
         "Siloed", "Financial exposure calculated manually per project, inconsistently and too late",
         "CBRE PJM gap analysis"),
    ]
    card_w = (W - 2*MARGIN - 3*91440) // 4
    card_h = 3200000
    cy = 950000
    for i, (ac, bg, big, desc, source) in enumerate(stats):
        cx = MARGIN + i*(card_w + 91440)
        add_rect(s, cx, cy, card_w, card_h, bg)
        add_rect(s, cx, cy, card_w, 82296, ac)
        add_text(s, cx+91440, cy+150000, card_w-182880, 650000,
                 big, 32, True, ac, PP_ALIGN.LEFT)
        add_text(s, cx+91440, cy+820000, card_w-182880, card_h-1000000,
                 desc, 10, False, C["body_text"])
        add_text(s, cx+91440, cy+card_h-250000, card_w-182880, 200000,
                 f"Source: {source}", 7.5, False, C["gray_text"])

    # Pain points row
    py = 4300000
    add_text(s, MARGIN, py, W-2*MARGIN, 182880,
             "WHAT'S MISSING IN TODAY'S PJM", 8, True, C["dark_green"])
    pains = [
        ("No Cascade Modelling",
         "A permit slip affecting steel delivery affecting M&E affecting handover — invisible today"),
        ("No Financial Quantification",
         "LD clauses, overhead burn, and revenue-at-risk not computed until it's too late"),
        ("No Confidence Intervals",
         "PMs give single-point estimates; boards need P10/P50/P90 to make go/no-go decisions"),
        ("No Plain-Language Narrative",
         "Risk scores are numbers — executives need \"what does this mean in £ and weeks?\""),
    ]
    pw = (W - 2*MARGIN - 3*91440) // 4
    for i, (title, body) in enumerate(pains):
        px = MARGIN + i*(pw + 91440)
        add_rect(s, px, py+228600, pw, 1800000, C["gray_bg"])
        add_rect(s, px, py+228600, pw, 54864, C["dark_green"])
        add_text(s, px+91440, py+350000, pw-182880, 300000, title, 9, True, C["mid_green"])
        add_text(s, px+91440, py+680000, pw-182880, 1300000, body, 9, False, C["body_text"])

    add_footer(s, 2, 6)


# ═══════════════════════════════════════════════════════════════════════════
# SLIDE 3 — How It Works (simplified visual flow)
# ═══════════════════════════════════════════════════════════════════════════
def slide_solution(prs):
    s = blank_slide(prs)
    add_rect(s, 0, 0, W, H, C["white"])
    add_rect(s, 0, 0, W, HDR_H_SM, C["dark_green"])
    add_text(s, MARGIN, 73152, W-640080, 347472, "How DelayGuard AI Works", 20, True, C["white"])
    add_text(s, MARGIN, 475488, W-640080, 201168,
             "PJM data  →  dependency graph  →  ML scoring  →  £ exposure  →  AI narrative  →  recovery plan",
             9, False, C["mint_text"])

    steps = [
        (C["gray_text"],  C["gray_bg"],      "01", "INGEST",
         "PJM REST API\npulls milestones,\nbudgets & vendors\nevery 15 min",
         "No PM data\nentry needed"),
        (C["purple"],     C["lt_purple_bg"], "02", "MODEL",
         "Projects built\nas a DAG\n(dependency graph)\nin NetworkX",
         "Nodes = milestones\nEdges = dependencies"),
        (C["mid_green"],  C["lt_green_bg"],  "03", "PREDICT",
         "XGBoost scores\neach milestone\nfor delay risk\n(14 features)",
         "0–100% delay\nprobability\nper node"),
        (C["amber"],      C["lt_amber_bg"],  "04", "PROPAGATE",
         "Risk cascades\nforward through\nDAG — £ exposure\nat each node",
         "LD penalties +\noverhead burn +\nP10/P50/P90"),
        (C["rust"],       C["lt_rust_bg"],   "05", "NARRATE",
         "Claude converts\nrisk chain to\nplain-language\nexec summary",
         "\"Steel slip →\n3 wks + £180K\nLD — act by Thu\""),
        (C["blue"],       C["lt_blue_bg"],   "06", "RECOVER",
         "Agentic planner\nsimulates fast-track\nvs worst-case\npaths",
         "Savings shown:\nbaseline vs\nrecovery"),
    ]

    n = len(steps)
    gap = 55000
    card_w = (W - 2*MARGIN - (n-1)*gap) // n
    card_h = 4500000
    cy = 950000
    badge_size = 440000

    for i, (num_col, bg_col, num, name, desc, note) in enumerate(steps):
        cx = MARGIN + i*(card_w + gap)

        # card background
        add_rect(s, cx, cy, card_w, card_h, bg_col)

        # numbered circle badge centred at top
        badge_x = cx + (card_w - badge_size) // 2
        badge_y = cy + 130000
        add_rect(s, badge_x, badge_y, badge_size, badge_size, num_col)
        add_text(s, badge_x, badge_y + 70000, badge_size, 300000,
                 num, 18, True, C["white"], PP_ALIGN.CENTER)

        # step name
        add_text(s, cx + 45720, badge_y + badge_size + 90000, card_w - 91440, 260000,
                 name, 10, True, num_col, PP_ALIGN.CENTER)

        # description
        add_text(s, cx + 91440, badge_y + badge_size + 390000, card_w - 182880, 1700000,
                 desc, 9, False, C["body_text"], PP_ALIGN.CENTER)

        # coloured footer note
        add_rect(s, cx, cy + card_h - 480000, card_w, 480000, num_col)
        add_text(s, cx + 45720, cy + card_h - 460000, card_w - 91440, 440000,
                 note, 7.5, False, C["white"], PP_ALIGN.CENTER)

        # arrow to next step
        if i < n - 1:
            ax = cx + card_w + (gap - 100000) // 2
            ay = cy + card_h // 2 - 80000
            add_text(s, ax, ay, 100000, 160000, "▶", 13, True, C["dark_green"], PP_ALIGN.CENTER)

    add_footer(s, 3, 6)


# ═══════════════════════════════════════════════════════════════════════════
# SLIDE 4 — Architecture Diagram (3-layer: Data In → AI Engine → Actions Out)
# ═══════════════════════════════════════════════════════════════════════════
def slide_architecture(prs):
    s = blank_slide(prs)
    add_rect(s, 0, 0, W, H, C["white"])
    add_rect(s, 0, 0, W, HDR_H_SM, C["dark_green"])
    add_text(s, MARGIN, 73152, W-640080, 347472, "System Architecture", 20, True, C["white"])
    add_text(s, MARGIN, 475488, W-640080, 201168,
             "Three layers: data sources  →  AI engine  →  output actions  +  feedback loop that compounds accuracy",
             9, False, C["mint_text"])

    label_w = 860000
    layer_h  = 1560000
    layer_gap = 200000
    ly1 = 960000

    def draw_layer(ly, label, label_fg, label_bg, items):
        """Draw one horizontal band: label column + item chips."""
        add_rect(s, MARGIN, ly, label_w - 60000, layer_h, label_bg)
        add_text(s, MARGIN + 45720, ly + layer_h//2 - 130000, label_w - 150000, 260000,
                 label, 9, True, label_fg, PP_ALIGN.CENTER)

        n = len(items)
        area_w = W - MARGIN - label_w - MARGIN
        chip_w = (area_w - (n-1)*80000) // n
        for j, (bg, ac, title, sub) in enumerate(items):
            cx = MARGIN + label_w + j*(chip_w + 80000)
            add_rect(s, cx, ly + 140000, chip_w, layer_h - 280000, bg)
            add_rect(s, cx, ly + 140000, chip_w, 55000, ac)
            add_text(s, cx + 55000, ly + 270000, chip_w - 110000, 290000,
                     title, 9, True, ac, PP_ALIGN.CENTER)
            add_text(s, cx + 55000, ly + 590000, chip_w - 110000, 750000,
                     sub, 8, False, C["body_text"], PP_ALIGN.CENTER)

    def draw_arrow_row(ly):
        add_text(s, W//2 - 120000, ly + 40000, 240000, layer_gap - 80000,
                 "▼", 14, True, C["dark_green"], PP_ALIGN.CENTER)

    # ── Layer 1: DATA IN ─────────────────────────────────────────────────────
    draw_layer(ly1, "DATA\nIN", C["gray_text"], C["gray_bg"], [
        (C["gray_bg"],      C["gray_text"],  "PJM Milestones",    "Live dates\n& progress"),
        (C["gray_bg"],      C["gray_text"],  "Contract Metadata", "LD clauses &\npenalty rates"),
        (C["gray_bg"],      C["gray_text"],  "Vendor History",    "Reliability\nscores"),
        (C["gray_bg"],      C["gray_text"],  "Weather / Permits", "External\nrisk signals"),
    ])
    draw_arrow_row(ly1 + layer_h)

    # ── Layer 2: AI ENGINE ───────────────────────────────────────────────────
    ly2 = ly1 + layer_h + layer_gap
    engine_bg = C["dark_green"]
    add_rect(s, MARGIN, ly2, label_w - 60000, layer_h, engine_bg)
    add_text(s, MARGIN + 45720, ly2 + layer_h//2 - 130000, label_w - 150000, 260000,
             "AI\nENGINE", 9, True, C["mint_text"], PP_ALIGN.CENTER)

    engine_items = [
        (C["lt_purple_bg"], C["purple"],    "DAG Builder",     "NetworkX\ndependency\ngraph"),
        (C["lt_green_bg"],  C["mid_green"], "XGBoost\nScorer", "14-feature\ndelay\nprobability"),
        (C["lt_amber_bg"],  C["amber"],     "Cascade\nEngine", "Propagate\nrisk + £\nexposure"),
        (C["gray_bg"],      C["gray_text"], "Monte Carlo",     "1 000 runs\nP10/P50/P90\nbands"),
        (C["lt_rust_bg"],   C["rust"],      "Claude AI",       "Plain-language\nnarrative +\nrecovery plan"),
    ]
    n_eng = len(engine_items)
    eng_area_w = W - MARGIN - label_w - MARGIN
    eng_w = (eng_area_w - (n_eng-1)*80000) // n_eng
    for j, (bg, ac, title, sub) in enumerate(engine_items):
        ex = MARGIN + label_w + j*(eng_w + 80000)
        add_rect(s, ex, ly2 + 130000, eng_w, layer_h - 260000, bg)
        add_rect(s, ex, ly2 + 130000, eng_w, 55000, ac)
        add_text(s, ex + 55000, ly2 + 260000, eng_w - 110000, 290000,
                 title, 9, True, ac, PP_ALIGN.CENTER)
        add_text(s, ex + 55000, ly2 + 580000, eng_w - 110000, 750000,
                 sub, 8, False, C["body_text"], PP_ALIGN.CENTER)
        if j < n_eng - 1:
            arx = ex + eng_w + 15000
            add_text(s, arx, ly2 + layer_h//2 - 80000, 50000, 160000,
                     "▶", 10, True, C["mid_green"], PP_ALIGN.CENTER)

    draw_arrow_row(ly2 + layer_h)

    # ── Layer 3: ACTIONS OUT ─────────────────────────────────────────────────
    ly3 = ly2 + layer_h + layer_gap
    draw_layer(ly3, "ACTIONS\nOUT", C["rust"], C["lt_rust_bg"], [
        (C["lt_purple_bg"], C["purple"],    "Risk Dashboard",   "Live command\ncentre for PMs"),
        (C["lt_amber_bg"],  C["amber"],     "PM Alerts",        "Teams / Email\nescalations"),
        (C["lt_green_bg"],  C["mid_green"], "What-If\nSimulator","Interactive\nscenario builder"),
        (C["lt_rust_bg"],   C["rust"],      "Recovery Planner", "Fast-track vs\nworst-case paths"),
    ])

    # feedback note
    fb_y = ly3 + layer_h + 80000
    add_rect(s, MARGIN, fb_y, W-2*MARGIN, 260000, C["lt_green_bg2"])
    add_text(s, MARGIN + 91440, fb_y + 70000, W-2*MARGIN-182880, 140000,
             "↻  Feedback loop:  completed project outcomes retrain the XGBoost model quarterly — prediction accuracy compounds over time",
             8, False, C["dk_green_text"])

    add_footer(s, 4, 6)


# ═══════════════════════════════════════════════════════════════════════════
# SLIDE 5 — Real-Life Scenarios
# ═══════════════════════════════════════════════════════════════════════════
def slide_scenarios(prs):
    s = blank_slide(prs)
    add_rect(s, 0, 0, W, H, C["white"])
    add_rect(s, 0, 0, W, HDR_H_SM, C["dark_green"])
    add_text(s, MARGIN, 73152, W-640080, 347472, "Real-Life Demo Scenarios", 20, True, C["white"])
    add_text(s, MARGIN, 475488, W-640080, 201168,
             "Four scripted CBRE project archetypes that showcase the full delay → financial impact cascade",
             9, False, C["mint_text"])

    scenarios = [
        (C["rust"],    C["lt_rust_bg"],   "CRITICAL",
         "demo-001  |  London HQ Fit-Out",
         "Trigger: Permit Approval delayed +21 days",
         "Cascade: Permit → Structural Works → M&E Installation → Fit-Out → Handover\n"
         "LD Clause: £12,500 / day after contractual completion\n"
         "Exposure: ~£315,000 in LD penalties + £48,000 overhead burn\n"
         "Revenue at Risk: £1.2M contract completion payment withheld\n"
         "AI Narrative: \"Permitting delay propagates to 5 downstream milestones. "
         "Intervene before structural works mobilise to contain exposure below £80K.\""),
        (C["amber"],   C["lt_amber_bg"],  "HIGH",
         "demo-002  |  Manchester Data Centre",
         "Trigger: Structural Steel delivery delayed +28 days",
         "Cascade: Steel → Raised Floors → Server Rack Install → Cabling → Commissioning\n"
         "LD Clause: £8,000 / day, capped at 10% of contract value\n"
         "Exposure: ~£224,000 in LD penalties + £31,000 overhead\n"
         "Revenue at Risk: £680K milestone payment at commissioning\n"
         "AI Narrative: \"Supply chain delay triggers critical path breach. "
         "Fast-track alternative supplier can recover 14 days at £22K premium.\""),
        (C["blue"],    C["lt_blue_bg"],   "MEDIUM",
         "demo-003  |  Edinburgh FM Contract",
         "Trigger: Contractor Mobilisation delayed +14 days",
         "Cascade: Mobilisation → PPPM → Hard Services SLA activation\n"
         "LD Clause: £3,500 / day, 5% contract cap\n"
         "Exposure: ~£49,000 in LD penalties + £18,000 overhead\n"
         "Revenue at Risk: £290K annual FM contract at risk of client termination clause\n"
         "AI Narrative: \"14-day slip breaches SLA commencement deadline. "
         "Partial mobilisation by Day 7 reduces penalty exposure by 60%.\""),
        (C["dk_green_text"], C["lt_green_bg2"], "HIGH",
         "demo-004  |  Bristol Office Refresh",
         "Trigger: Permit Approval delayed +14 days (tight LD terms)",
         "Cascade: Permit → Demolition → Partition Install → AV/IT → Snagging → Handover\n"
         "LD Clause: £5,000 / day (above-market rate, fixed-price contract)\n"
         "Exposure: ~£70,000 in LD penalties despite small project value\n"
         "Revenue at Risk: £180K retention release blocked\n"
         "AI Narrative: \"Disproportionate LD rate makes this low-value project high-risk. "
         "Contract renegotiation or accelerated snagging recommended immediately.\""),
    ]

    card_w = (W - 2*MARGIN - 3*91440) // 4
    card_h = 5000000
    cy = 1000000
    for i, (ac, bg, badge, title, trigger, body) in enumerate(scenarios):
        cx = MARGIN + i*(card_w + 91440)
        add_rect(s, cx, cy, card_w, card_h, bg)
        add_rect(s, cx, cy, card_w, 91440, ac)
        # badge
        add_rect(s, cx+91440, cy+140000, card_w-182880, 164592, ac)
        add_text(s, cx+91440+36288, cy+150000, card_w-280000, 146304, badge, 7, True, C["white"])
        add_text(s, cx+91440, cy+360000, card_w-182880, 228600, title, 9, True, C["body_text"])
        add_text(s, cx+91440, cy+620000, card_w-182880, 182880, trigger, 8.5, True, ac)
        add_text(s, cx+91440, cy+850000, card_w-182880, card_h-950000, body, 8, False, C["body_text"])

    add_footer(s, 5, 6)


# ═══════════════════════════════════════════════════════════════════════════
# SLIDE 6 — Production Implementation Roadmap
# ═══════════════════════════════════════════════════════════════════════════
def slide_production(prs):
    s = blank_slide(prs)
    add_rect(s, 0, 0, W, H, C["white"])
    add_rect(s, 0, 0, W, HDR_H_SM, C["dark_green"])
    add_text(s, MARGIN, 73152, W-640080, 347472, "Production Implementation", 20, True, C["white"])
    add_text(s, MARGIN, 475488, W-640080, 201168,
             "Phased rollout from prototype to CBRE-wide deployment across PJM", 9, False, C["mint_text"])

    phases = [
        (C["purple"], C["lt_purple_bg"],
         "PHASE 1  —  Advisory (Months 1–3)",
         [
             "PJM API read-only integration (no write-back)",
             "Deploy DelayGuard AI alongside PJM as a sidecar advisory service",
             "Risk dashboard surfaced as embedded iframe within PJM project detail",
             "PM opt-in email/Teams alerts for milestones exceeding 40% delay probability",
             "Synthetic + historical data used; no live LD clause ingestion yet",
             "KPI: 5 pilot accounts · 50 active projects · baseline prediction accuracy",
         ],
         "Deliverable: Working advisory dashboard + alert engine deployed on Azure AKS"),
        (C["mid_green"], C["lt_green_bg"],
         "PHASE 2  —  Active Alerting (Months 4–6)",
         [
             "Contract metadata ingestion (LD clauses, penalty rates, cap values)",
             "Live financial exposure calculations surfaced in PJM project view",
             "What-If Simulator embedded: PMs can model delay scenarios before committing",
             "Automated escalation routing: PM → Senior PM → Director based on exposure tier",
             "Model retraining on first closed-project cohort (outcome-labelled data)",
             "KPI: 200 projects · LD avoidance tracking · false-positive rate < 15%",
         ],
         "Deliverable: Full financial risk engine + escalation workflow in PJM"),
        (C["amber"], C["lt_amber_bg"],
         "PHASE 3  —  Enterprise Scale (Months 7–12)",
         [
             "Full CBRE portfolio onboarding: construction, FM, and IT project types",
             "Executive KPI pack auto-generated weekly: cross-portfolio exposure summary",
             "Azure ML quarterly retraining pipeline (automated, versioned, auditable)",
             "Power BI embedding for C-suite portfolio heat map by geography / account",
             "API gateway for client-portal read access (selected enterprise clients)",
             "KPI: 1,000+ projects · measurable LD avoidance · model AUC > 0.75",
         ],
         "Deliverable: Production-grade multi-account AI risk platform"),
    ]

    # header row
    ph_w = (W - 2*MARGIN - 2*91440) // 3
    ph_top = 1050000
    ph_label_h = 280000
    ph_card_h = 4300000

    for i, (ac, bg, title, bullets, deliverable) in enumerate(phases):
        px = MARGIN + i*(ph_w + 91440)
        # phase number badge
        add_rect(s, px, ph_top, ph_w, ph_label_h, ac)
        add_text(s, px+91440, ph_top+60000, ph_w-182880, ph_label_h-120000,
                 title, 9, True, C["white"])
        # card
        add_rect(s, px, ph_top+ph_label_h, ph_w, ph_card_h, bg)
        bullet_text = "\n".join(f"• {b}" for b in bullets)
        add_text(s, px+91440, ph_top+ph_label_h+100000,
                 ph_w-182880, ph_card_h-420000, bullet_text, 8.5, False, C["body_text"])
        # deliverable footer
        add_rect(s, px, ph_top+ph_label_h+ph_card_h-280000, ph_w, 280000, ac)
        add_text(s, px+91440, ph_top+ph_label_h+ph_card_h-220000,
                 ph_w-182880, 200000, deliverable, 7.5, True, C["white"])

    # bottom bar
    bb_y = ph_top + ph_label_h + ph_card_h + 150000
    add_rect(s, MARGIN, bb_y, W-2*MARGIN, 420000, C["dark_green"])
    add_text(s, MARGIN+182880, bb_y+100000, W-2*MARGIN-364000, 250000,
             "Infrastructure:  Azure AKS  ·  Azure ML  ·  Snowflake  ·  Azure Data Factory  ·  "
             "Azure OpenAI  ·  Power BI Embedded  ·  Azure Key Vault  ·  Azure Monitor",
             8.5, False, C["white"])

    add_footer(s, 6, 6)


# ═══════════════════════════════════════════════════════════════════════════
# ASSEMBLE & SAVE
# ═══════════════════════════════════════════════════════════════════════════
def main():
    prs = new_prs()
    slide_title(prs)
    slide_problem(prs)
    slide_solution(prs)
    slide_architecture(prs)
    slide_scenarios(prs)
    slide_production(prs)

    out = "/Users/SBhandari/Downloads/DelayGuard_AI_Hackathon.pptx"
    prs.save(out)
    print(f"Saved → {out}")

if __name__ == "__main__":
    main()
