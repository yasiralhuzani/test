"""Build the English presentation-style PDF of the study.

Usage:  python3 tools/build_deck.py <output_dir>
Writes  <output_dir>/deck_en.html  (intermediate)  and the PDF (via render_deck.py)
"""
import html, os, statistics, sys

sys.path.insert(0, os.path.dirname(__file__))
import competitors_data as C          # noqa: E402
import model_data as M                # noqa: E402
from deck_competitors_en import EN, MODEL_EN, EVID_EN, CAT_EN, NP   # noqa: E402

E = html.escape
DATE = "4 December 2026"
FOOT = "Saudi Chronic Disease & Preventive Cardiovascular Packages — Market Study | December 2026"

# ---------------------------------------------------------------- helpers
def fmt(x, dec=0):
    if x is None:
        return "—"
    if isinstance(x, str):
        return x
    if abs(x - round(x)) < 1e-9 and dec == 0:
        return f"{int(round(x)):,}"
    s = f"{x:,.2f}"
    return s.rstrip("0").rstrip(".") if dec == 0 else f"{x:,.{dec}f}"

def pct(x):
    return f"{x*100:.0f}%"

def table(headers, rows, cls="", widths=None, num_cols=()):
    h = "<table class='%s'>" % cls
    if widths:
        h += "<colgroup>" + "".join(f"<col style='width:{w}'>" for w in widths) + "</colgroup>"
    h += "<thead><tr>" + "".join(
        f"<th class='{'num' if i in num_cols else ''}'>{c}</th>" for i, c in enumerate(headers)) + "</tr></thead><tbody>"
    for r in rows:
        h += "<tr>" + "".join(
            f"<td class='{'num' if i in num_cols else ''}'>{c}</td>" for i, c in enumerate(r)) + "</tr>"
    return h + "</tbody></table>"

def ul(items, cls=""):
    return f"<ul class='{cls}'>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>"

def callout(text, kind=""):
    return f"<div class='callout {kind}'>{text}</div>"

Y = "<span class='yes'>✓</span>"
N = "<span class='no'>—</span>"
def CND(t="Add-on"):
    return f"<span class='cond'>{t}</span>"

def link(url, label="link"):
    return f"<a href='{E(url)}'>{E(label)}</a>"

SLIDES = []          # (section_key, html)
SECTION_START = {}

def slide(section, kicker, title, body, lead=None, cls=""):
    if section and section not in SECTION_START:
        SECTION_START[section] = len(SLIDES) + 1
    lead_html = f"<p class='lead'>{lead}</p>" if lead else ""
    SLIDES.append(f"""
<section class='slide {cls}'>
  <div class='kicker'>{kicker}</div>
  <h2>{title}</h2>
  {lead_html}
  <div class='content'>{body}</div>
  <div class='footer'><span>{FOOT}</span><span>{{PAGE}}</span></div>
</section>""")

# ---------------------------------------------------------------- data derived from the model
STAFF_MIN = {s[0]: s[2] / s[3] / 60 for s in M.STAFF}
ITEM = {it[0]: it for it in M.ITEMS}
def unit(code):
    return STAFF_MIN[code[:-4]] if code.endswith("_MIN") else ITEM[code][4]

def breakdown(code, labf=1.0, ovh=None):
    b = dict(phys=0, labs=0, diag=0, care=0, ovh=0)
    for k, q in M.BOM[code].items():
        u = unit(k)
        cat = ITEM[k][2]
        if k in ("PHY_MIN", "PHYC_MIN"):
            b["phys"] += q * u
        elif cat == "مختبر":
            b["labs"] += q * (u * labf if k != "DRAW" else u)
        elif cat == "تشخيص":
            b["diag"] += q * u
        elif cat == "تشغيل":
            b["ovh"] += q * (ovh if (ovh and k == "OVH_VISIT") else u)
        else:   # nurse, dietitian, education
            b["care"] += q * u
    return b

FEES = M.PARAMS[0][2] + M.PARAMS[1][2]           # 6.5 %
TARGET = M.PARAMS[2][2]
def margin(p, c):
    return (p - c - p * FEES) / p

PKG_EN = {
 "HTN-B": "BP Control – Basic", "HTN-S": "BP Control – Standard", "HTN-P": "BP Control – Premium",
 "DM-B": "Diabetes Care+ – Quarterly Follow-up Visit", "DM-S": "Diabetes Care+ – Annual Comprehensive Review",
 "DM-P": "Diabetes Care+ – 12-Month Program",
 "CVR-B": "HeartSafe – Basic Risk Check", "CVR-S": "HeartSafe – Comprehensive Prevention Assessment",
 "CVR-P": "HeartSafe – Advanced Prevention (6 months)",
 "LIP-B": "Lipid Smart – Basic", "LIP-S": "Lipid Smart – Standard (with treatment follow-up)",
 "LIP-P": "Lipid Smart – Advanced Lipid Clinic (ApoB + Lp(a))",
 "OBS-B": "Healthy Weight – Metabolic Assessment", "OBS-S": "Healthy Weight – 3-Month Program",
 "OBS-P": "Healthy Weight – 6-Month Program", "CM-1": "CardioMetabolic 360 (BP + Diabetes + Lipids)",
}
FIN = {}
for p in M.PACKAGES:
    code, comp, mkt, prem = p[0], p[5], p[6], p[7]
    b = breakdown(code)
    full = sum(b.values())
    cash = b["labs"] + b["diag"] + sum(q * unit(k) for k, q in M.BOM[code].items() if k == "EDU")
    opt = sum(breakdown(code, 0.75, 25).values())
    FIN[code] = dict(b=b, full=full, comp=comp, mkt=mkt, prem=prem,
                     m_comp=margin(comp, full), m_mkt=margin(mkt, full), m_prem=margin(prem, full),
                     minp=full / (1 - TARGET - FEES), cash=margin(mkt, cash), opt=margin(mkt, opt))

# benchmark statistics (same inclusion rule as the workbook)
def included(r):
    return isinstance(r[6], (int, float)) and r[18] in ("أ", "ب") and r[19] in ("INT", "LAB")
STATS = {}
for cat in ["HTN", "DM", "CVR", "LIP", "OBS"]:
    for mod in ["INT", "LAB"]:
        v = sorted(r[6] for r in C.ROWS if r[1] == cat and r[19] == mod and included(r))
        STATS[(cat, mod)] = dict(n=len(v), min=min(v) if v else None, med=statistics.median(v) if v else None,
                                 mean=statistics.mean(v) if v else None, max=max(v) if v else None)

ROWS_ALL = C.ROWS + C.GENERAL
assert all(r[0] in EN for r in ROWS_ALL), [r[0] for r in ROWS_ALL if r[0] not in EN]

# ---------------------------------------------------------------- charts (inline SVG)
BLUE, ORANGE, AQUA, YELLOW, MAGENTA = "#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"
INK, INK2, GRID = "#1b1f24", "#5b6573", "#e3e8ee"

def chart_price_ranges():
    W, H = 560, 400
    left, right, top = 112, 405, 48
    xmax = 3000
    sx = lambda v: left + (right - left) * v / xmax
    lines = []
    for cat in ["HTN", "DM", "CVR", "LIP", "OBS"]:
        lines.append(("H", cat))
        lines.append(("INT", cat))
        lines.append(("LAB", cat))
    bottom = H - 40
    rh = (bottom - top) / len(lines)
    s = [f"<svg viewBox='0 0 {W} {H}' style='width:100%;height:auto;display:block' xmlns='http://www.w3.org/2000/svg' font-family='Inter, DejaVu Sans, sans-serif'>"]
    s.append(f"<circle cx='6' cy='12' r='5' fill='{BLUE}'/><text x='16' y='16' font-size='11.5' fill='{INK}'>Integrated (includes physician)</text>")
    s.append(f"<circle cx='206' cy='12' r='5' fill='{ORANGE}'/><text x='216' y='16' font-size='11.5' fill='{INK}'>Lab only</text>")
    s.append(f"<text x='0' y='36' font-size='10.5' fill='{INK2}'>Bar = min–max · dot = median · label = range and median (SAR)</text>")
    for t in range(0, xmax + 1, 500):
        x = sx(t)
        s.append(f"<line x1='{x}' y1='{top}' x2='{x}' y2='{bottom}' stroke='{GRID}' stroke-width='1'/>")
        s.append(f"<text x='{x}' y='{bottom+14}' font-size='10' fill='{INK2}' text-anchor='middle'>{t:,}</text>")
    s.append(f"<text x='{(left+right)/2}' y='{bottom+32}' font-size='10.5' fill='{INK2}' text-anchor='middle'>Published package price (SAR, excl. VAT)</text>")
    for i, (kind, cat) in enumerate(lines):
        y = top + rh * i + rh / 2
        if kind == "H":
            s.append(f"<text x='0' y='{y+5}' font-size='12' font-weight='700' fill='{INK}'>{CAT_EN[cat]}</text>")
            continue
        st = STATS[(cat, kind)]
        col = BLUE if kind == "INT" else ORANGE
        s.append(f"<text x='{left-8}' y='{y+4}' font-size='10.5' fill='{INK2}' text-anchor='end'>{'Integrated' if kind=='INT' else 'Lab only'} (n={st['n']})</text>")
        if st["n"] == 0:
            s.append(f"<text x='{left+4}' y='{y+4}' font-size='10.5' font-style='italic' fill='{INK}'>None found — market gap</text>")
            continue
        x1, x2, xm = sx(st["min"]), sx(st["max"]), sx(st["med"])
        s.append(f"<line x1='{x1}' y1='{y}' x2='{max(x2, x1+0.1)}' y2='{y}' stroke='{col}' stroke-width='6' stroke-linecap='round' opacity='0.45'/>")
        s.append(f"<circle cx='{xm}' cy='{y}' r='5.5' fill='{col}' stroke='#fff' stroke-width='2'/>")
        rng = fmt(st['min']) if st['min'] == st['max'] else f"{fmt(st['min'])}–{fmt(st['max'])}"
        s.append(f"<text x='{right+14}' y='{y+4}' font-size='10.5' fill='{INK}'>{rng} · med {fmt(st['med'])}</text>")
    s.append("</svg>")
    return "".join(s)

def chart_costs():
    codes = [p[0] for p in M.PACKAGES]
    W, H = 1160, 456
    left, right, top = 70, 1000, 40
    xmax = 2800
    sx = lambda v: (right - left) * v / xmax
    rh = (H - top - 40) / len(codes)
    segs = [("phys", "Physician time", BLUE), ("labs", "Laboratory", ORANGE), ("diag", "Diagnostics", AQUA),
            ("care", "Nursing, dietitian & education", YELLOW), ("ovh", "Indirect operating", MAGENTA)]
    s = [f"<svg viewBox='0 0 {W} {H}' style='width:100%;height:auto;display:block' xmlns='http://www.w3.org/2000/svg' font-family='Inter, DejaVu Sans, sans-serif'>"]
    lx = left
    for key, lab, col in segs:
        s.append(f"<rect x='{lx}' y='8' width='12' height='12' rx='2' fill='{col}'/><text x='{lx+17}' y='18' font-size='11' fill='{INK}'>{lab}</text>")
        lx += 34 + len(lab) * 5.9
    s.append(f"<line x1='{lx+4}' y1='14' x2='{lx+4}' y2='14'/><rect x='{lx}' y='7' width='2.5' height='14' fill='{INK}'/><text x='{lx+8}' y='18' font-size='11' fill='{INK}'>Recommended launch price</text>")
    for t in range(0, xmax + 1, 400):
        x = left + sx(t)
        s.append(f"<line x1='{x}' y1='{top-6}' x2='{x}' y2='{H-34}' stroke='{GRID}'/>")
        s.append(f"<text x='{x}' y='{H-20}' font-size='10' fill='{INK2}' text-anchor='middle'>{t:,}</text>")
    s.append(f"<text x='{(left+right)/2}' y='{H-4}' font-size='10' fill='{INK2}' text-anchor='middle'>SAR per package (estimated full cost, placeholder inputs)</text>")
    for i, code in enumerate(codes):
        f = FIN[code]
        y = top + rh * i + 3
        bh = rh - 8
        s.append(f"<text x='{left-8}' y='{y+bh/2+4}' font-size='11' font-weight='600' fill='{INK}' text-anchor='end'>{code}</text>")
        x = left
        for key, lab, col in segs:
            w = sx(f["b"][key])
            if w <= 0:
                continue
            s.append(f"<rect x='{x}' y='{y}' width='{max(w-2,0.5)}' height='{bh}' rx='2' fill='{col}'/>")
            x += w
        px = left + sx(f["mkt"])
        s.append(f"<rect x='{px-1.25}' y='{y-3}' width='2.5' height='{bh+6}' fill='{INK}'/>")
        s.append(f"<text x='{max(x, px)+8}' y='{y+bh/2+4}' font-size='10.5' fill='{INK}'>cost {fmt(round(f['full']))} · price {fmt(f['mkt'])} · margin {pct(f['m_mkt'])}</text>")
    s.append("</svg>")
    return "".join(s)

def chart_prevalence():
    data = [("Overweight (15+)", 45.1), ("Obesity (15+)", 23.1), ("Any chronic disease – diagnosed", 18.95),
            ("Hypertension – measured", 12.69), ("Diabetes – diagnosed", 9.1), ("Hypertension – diagnosed", 7.9),
            ("High cholesterol – diagnosed", 3.6), ("Heart disease – diagnosed", 1.5)]
    W, H = 560, 300
    left, right, top = 210, 500, 10
    sx = lambda v: (right - left) * v / 50
    rh = (H - top - 26) / len(data)
    s = [f"<svg viewBox='0 0 {W} {H}' style='width:100%;height:auto;display:block' xmlns='http://www.w3.org/2000/svg' font-family='Inter, DejaVu Sans, sans-serif'>"]
    for t in range(0, 51, 10):
        x = left + sx(t)
        s.append(f"<line x1='{x}' y1='{top}' x2='{x}' y2='{H-22}' stroke='{GRID}'/><text x='{x}' y='{H-8}' font-size='10' fill='{INK2}' text-anchor='middle'>{t}%</text>")
    for i, (lab, v) in enumerate(data):
        y = top + rh * i + 4
        bh = rh - 9
        col = BLUE if "measured" not in lab else "#1757ac"
        s.append(f"<text x='{left-8}' y='{y+bh/2+4}' font-size='11' fill='{INK}' text-anchor='end'>{lab}</text>")
        s.append(f"<rect x='{left}' y='{y}' width='{sx(v)}' height='{bh}' rx='3' fill='{col}'/>")
        s.append(f"<text x='{left+sx(v)+6}' y='{y+bh/2+4}' font-size='10.5' fill='{INK}'>{v}%</text>")
    s.append("</svg>")
    return "".join(s)

# ================================================================= SLIDES
# ---- 0. Title
SLIDES.append(f"""
<section class='slide title'>
  <div class='t-kicker'>Market Study · Kingdom of Saudi Arabia</div>
  <h1>Chronic Disease &amp; Preventive<br>Cardiovascular Packages</h1>
  <p class='t-sub'>Competitor benchmarking, package design, costing &amp; pricing, regulatory review,<br>marketing strategy and a 30-60-90 day launch roadmap</p>
  <div class='t-tags'><span>Hypertension</span><span>Diabetes</span><span>Cardiovascular risk</span><span>Dyslipidemia</span><span>Obesity</span></div>
  <div class='t-meta'>Prepared {DATE} · Riyadh first, then Jeddah, Dammam/Khobar, Makkah/Madinah and other regions</div>
</section>""")

# ---- 0b. Study at a glance + methodology
slide(None, "About this study", "Study at a glance",
 "<div class='grid2'>" +
 "<div>" + table(["Item", "Detail"], [
   ["Date prepared / sources accessed", DATE + " (2026-12-04)"],
   ["Geography", "Riyadh (priority) → Jeddah → Dammam/Khobar → Makkah/Madinah → other regions"],
   ["Diseases covered", "Hypertension (HTN), Diabetes (DM), Cardiovascular risk (CVR), Dyslipidemia (LIP), Obesity (OBS)"],
   ["Sample", "72 disease-specific packages/services + 10 general check-ups for context = <b>82 records</b> from <b>30+ providers</b> in 10+ cities; <b>73</b> with a published price"],
   ["Team roles", "Healthcare market research · Family & preventive medicine · Operations & quality · Costing & pricing · Healthcare marketing"],
 ], widths=["32%", "68%"]) + "</div>"
 "<div>" + table(["Deliverable", "Content"], [
   ["This PDF (English)", "Full study in presentation format; complete competitor database in Appendix A"],
   ["README.md (Arabic)", "Full written report in Arabic"],
   ["competitor_database.csv / _EN.csv", "82 records × 25 fields (Arabic and English versions), source link and access date per price"],
   ["cost_pricing_model.xlsx", "Formula-driven, fillable cost & pricing model: staff, unit costs, bill of materials, 3 price scenarios, add-ons, competitor benchmarks"],
   ["tools/", "Python scripts that regenerate all files after prices or costs are updated"],
 ], widths=["34%", "66%"]) + "</div></div>")

slide(None, "About this study", "Methodology and limitations — read before using the numbers",
 "<div class='grid2'><div>" + ul([
   "<b>Sources:</b> official provider pages (hospitals, labs, pharmacies, digital platforms); Saudi booking & offer platforms (Tabib Group, Lahalak, Vezeeta, Tebcan); government sources (MOH, GASTAT, CHI, ZATCA, SFDA, SPA); Saudi and international clinical guidelines.",
   "<b>Price statistics</b> use only priced records with evidence level A or B, and are computed <b>separately</b> for integrated (physician-led) and lab-only packages. Programs, digital offers and single services are shown for context only. Single-test prices are never mixed with package prices.",
   "<b>No price or component was invented.</b> Where a price is not published the database states: “" + NP + "”.",
   "<b>Temporary offers</b> are recorded with their ‘before discount’ price in a separate field.",
 ]) + table(["Evidence level", "Meaning"], [
   ["A", "Official provider page; price and content visible"],
   ["B", "Marketplace / landing page / partial snippet"],
   ["C", "Outdated, conflicting or expired page — <b>excluded from statistics</b>"]], widths=["22%", "78%"]) +
 "</div><div>" +
 callout("<b>Important limitation — price verification.</b> The research environment blocked direct access to provider websites. Prices and contents were therefore read from <b>search-engine-indexed copies</b> of the pages, and the original link is recorded next to every price. Some indexed copies may be older than the live page. <b>Confirm prices by phone or mystery shopping before any final pricing decision</b> (checklist in Appendix B).", "warn") +
 callout("<b>Costs are placeholder assumptions</b>, not actual costs of any lab or centre. They are flagged as yellow input cells in the Excel model and must be replaced with actual salaries, the reference-lab (B2B) contract and real purchase prices.", "warn") +
 callout("Regulatory points (Section 8) are a research summary, <b>not legal advice</b>; confirm with the MOH licensing department and legal counsel before launch.") +
 table(["Model code", "Meaning"], [["INT", "Integrated – includes a physician consultation"], ["LAB", "Lab tests only"],
   ["PROG", "Multi-visit program"], ["DIG", "Digital platform"], ["SVC", "Single service (e.g., Echo, CAC, InBody)"]], widths=["22%", "78%"]) +
 "</div></div>")

AGENDA_INDEX = len(SLIDES)   # placeholder slot, filled at the end
SLIDES.append("AGENDA")

# ================================================================= 1. EXECUTIVE SUMMARY
S = "s1"
st = STATS
slide(S, "1 · Executive summary", "Key findings (1/2): a crowded, price-driven market with almost no follow-up",
 "<div class='cards'>" +
 "".join(f"<div class='card'><div class='big'>{b}</div><div class='cap'>{c}</div></div>" for b, c in [
   ("SAR 300", "Median lab-only diabetes package (n=15; range 91–1,199). Lab-only lipid packages: median SAR 199."),
   ("14–78%", "Advertised discounts off ‘original’ price; list prices act as marketing anchors."),
   ("7 of 72", "Disease packages with any declared follow-up (mostly obesity programs); 9 of 72 include a dietitian."),
   ("0 of 7", "Hypertension packages with home BP monitoring (HBPM) or ABPM; none include ACR or HbA1c."),
 ]) + "</div>" +
 table(["Finding", "Evidence"], [
   ["<b>Integrated (physician-led) packages command a clear premium</b>", "Diabetes median SAR 740 (299–2,700.80; n=7) vs SAR 300 lab-only (≈2.5×). Cardiac median SAR 599 (300–1,259; n=9). Hypertension SAR 399–599 (n=2)."],
   ["<b>Diabetes packages miss key complication screening</b>", "Urine ACR in only 6 of 26; retinal exam in 3 of 26; foot exam in 2 of 26 (Fakeeh, Dallah Al Nakheel). Vitamin B12 for metformin users: none."],
   ["<b>New public competitor: ‘Taakkad’</b>",
    "Health Holding Company launched drive-through preventive screening in Riyadh (Dec 2025) for adults ≥35, booked via Sehhaty; basic package covers diabetes, lipids, BP and BMI (free of charge per a third-party source only — unconfirmed). <b>Screening alone will commoditise; value shifts to diagnosis, follow-up and treatment.</b>"],
   ["<b>Regulation requires early planning</b>",
    "Discounts/promotions need prior MOH licensing approval with the approval displayed; prices must be MOH-approved and published; PDPL requires opt-in consent for marketing reminders; VAT 15% for non-Saudis (borne by the state for citizens)."],
 ], widths=["38%", "62%"]))

slide(S, "1 · Executive summary", "Key findings (2/2): clinical gaps are the opportunity",
 table(["Finding", "Evidence and implication"], [
   ["<b>‘Heart check-ups’ misuse tests and never compute risk</b>",
    "Several packages rely on Troponin, CK-MB, LDH or BNP — diagnostic markers of myocardial injury/heart failure, not screening tools (Delta 580, SGH Jeddah 300, Nahdi 699). Echo appears in 8 records and stress testing in 5 aimed at asymptomatic people, contrary to USPSTF/ESC advice for low-risk adults. <b>No package declares a 10-year risk score (SCORE2 / ASCVD / Saudi calculator) as an output.</b>"],
   ["<b>No physician-led lipid package exists</b>",
    "All lipid packages are lab-only. ApoB and Lp(a) appear together in only one (cardiac) package — Nahdi Advanced Heart Wellness, SAR 699; Delta’s Advanced Lipid (SAR 820) content is not visible. The NHC/Saudi Heart Association 2025 guideline supports measuring Lp(a) once in a lifetime."],
   ["<b>Obesity market is fragmented and mixes service with drug</b>",
    "Lab packages SAR 299–999; digital GLP-1 platforms (Valeo: SAR 1,500 for 3 months incl. Wegovy); aesthetic clinics (Saxenda Gold SAR 2,700 incl. drug); hospital program (Dallah Al Nakheel SAR 1,600). Drug cost dominates: Mounjaro SAR 1,261.40 per pen (≈ one month); Wegovy SAR 481.45 per pen → <b>price the service separately from the drug</b>."],
 ], widths=["26%", "74%"]))

rows = []
for p in M.PACKAGES:
    f = FIN[p[0]]
    rows.append([f"<b>{p[0]}</b>", PKG_EN[p[0]], fmt(f["mkt"]), f"{fmt(f['comp'])}–{fmt(f['prem'])}", fmt(round(f["full"])), pct(f["m_mkt"])])
slide(S, "1 · Executive summary", "Recommendation: physician-led, guideline-based packages with real follow-up",
 "<div class='grid2 g37'><div>" + ul([
   "<b>Positioning:</b> competing on ‘number of tests’ is a losing game against labs; competing on <b>follow-up and clinical outcome</b> is almost uncontested.",
   "<b>Portfolio:</b> 5 diseases × 3 tiers (Basic / Standard / Premium) + one combined CardioMetabolic package (CM-1) + an annual <b>Chronic Care Membership</b> + 6 indication-only add-ons (Echo, ETT, CAC, Aldosterone/Renin, Home sleep test, FibroScan).",
   "<b>Financial read:</b> at market-average prices the gross margin after full staff and overhead loading is <b>23–48%</b>; the cash margin (excluding fixed staff time and fixed overhead) is <b>61–85%</b>.",
   "<b>Margin levers:</b> reference-lab (B2B) prices and physician productivity. Cutting lab cost 25% and overhead from 35 to 25 SAR/visit adds 6–9 margin points.",
   "Treat Basic tiers as <b>acquisition products</b>; earn on Standard/Premium tiers, memberships and indicated add-ons.",
 ]) + "</div><div>" +
 table(["Code", "Package", "Launch price", "Range", "Est. full cost", "Gross margin"], rows, cls="compact",
       widths=["9%", "45%", "11%", "13%", "11%", "11%"], num_cols=(2, 3, 4, 5)) +
 "<div class='note'>SAR, excluding VAT. Launch price = market-average scenario. Costs are placeholder estimates.</div></div></div>")

slide(S, "1 · Executive summary", "Priorities for the first 90 days",
 "<div class='steps'>" + "".join(f"<div class='step'><div class='n'>{n}</div><div><b>{t}</b><br>{d}</div></div>" for n, t, d in [
   ("1", "Secure MOH approvals first", "Submit package prices for approval and file the promotional calendar in advance (discounts require prior approval)."),
   ("2", "Mystery-shop the top 15 Riyadh competitors", "Confirm published prices and obtain undisclosed prices of major Riyadh hospitals (Appendix B)."),
   ("3", "Wave 1 (days 31–60)", "HeartSafe CVR-B/S, CardioMetabolic 360 (CM-1), Lipid Smart LIP-B/S (the clearest gap), and Diabetes Care+ DM-S/DM-B with a <b>‘Ready for Ramadan’</b> campaign — Ramadan 1448 AH is expected around 8 Feb 2027 and pre-Ramadan assessment is advised 6–8 weeks ahead, i.e. from mid-December 2026."),
   ("4", "Wave 2 (days 61–90)", "BP Control HTN-S/P with home monitoring, Healthy Weight OBS-B/S/P with drugs fully separated, LIP-P, DM-P, the Chronic Care Membership and corporate offers."),
 ]) + "</div>")

# ================================================================= 2. MARKET OVERVIEW
S = "s2"
slide(S, "2 · Saudi market overview", "Disease burden: a large diagnosed base to follow up, and an undiagnosed pool to screen",
 "<div class='grid2'><div>" + chart_prevalence() +
 "<div class='note'>Source: GASTAT Health Status Survey 2024 and Health Determinants 2024 (age 15+, self-reported diagnosis); measured hypertension from a nationally representative sample of 8,266 adults (PMC12930371).</div></div><div>" +
 table(["Indicator", "Value", "Source"], [
   ["Adults (15+) with any diagnosed chronic disease", "18.95%", link("https://www.stats.gov.sa/en/news?q=chronic+disease", "GASTAT 2024")],
   ["Diabetes (self-reported, 15+)", "9.1%", "GASTAT 2024"],
   ["Hypertension (self-reported, 15+)", "7.9%", "GASTAT 2024"],
   ["High cholesterol (self-reported, 15+)", "3.6%", "GASTAT 2024 — low figure suggests major under-diagnosis"],
   ["Heart disease (self-reported)", "1.5%", "GASTAT 2024"],
   ["Obesity / Overweight (15+)", "23.1% / 45.1%", "GASTAT Health Determinants 2024"],
   ["Hypertension — <b>measured</b>", "12.69%", link("https://pmc.ncbi.nlm.nih.gov/articles/PMC12930371/", "PMC12930371")],
 ], widths=["50%", "16%", "34%"], num_cols=(1,)) +
 callout("<b>Commercial implication:</b> the gap between measured (12.69%) and self-reported (7.9%) hypertension signals a large undiagnosed segment — the market for <b>screening</b> packages. The 18.95% already diagnosed are the recurring, higher-lifetime-value market for <b>follow-up</b> programs.") +
 "</div></div>")

slide(S, "2 · Saudi market overview", "Market size and structure",
 "<div class='grid2 g37'><div>" + table(["Indicator", "Value", "Reliability"], [
   ["Saudi health check-up market", "USD 175M (Ken Research, base year 2024) or USD 290M in 2025 with 7.2% CAGR (another Ken estimate)", "Vendor estimates, unverified — use for direction, not planning"],
   ["Private-sector share of outpatient care in Riyadh", "≈70%", link("https://www.zawya.com/en/projects/industry/private-providers-drive-riyadhs-rapid-healthcare-expansion-ahead-of-2030-fukj5hjy", "Zawya")],
 ], widths=["32%", "38%", "30%"]) + "</div><div>" +
 table(["Player type", "Examples observed", "Dominant model", "Observed price range (SAR)"], [
   ["Major hospital groups", "Saudi German (several cities), Dallah, Dr. Soliman Fakeeh, Mouwasat, Almoosa, Dr. Sulaiman Al Habib, King Faisal Specialist, Al Hayat National, Al Mana", "Integrated packages with consultant visit; often Echo/ETT", "300–2,700.80 (disease packages); executive packages mostly unpublished"],
   ["Laboratory chains", "Al Borg, Delta, Biolab, Wareed, Arab Labs, Al Shamel, Qumra, Aneis Al Khair", "Tests only; free or paid home collection; deep discounts", "78.75–820"],
   ["Home care", "Aoun Care, Rahah", "Home collection + follow-up panels", "258–340 (some unpublished)"],
   ["Pharmacy clinics", "Nahdi Care Clinics, Nahdi Pharmacies", "Tests + ‘free doctor consultation’; high discounts", "25 (InBody)–699"],
   ["Digital & marketplaces", "Valeo, Lahalak, Tabib Group, Vezeeta, Tebcan", "SAR 29 tele-consult; GLP-1 sales; third-party listings", "29–1,500"],
   ["Nutrition & aesthetic", "Aesthetic clinics in Riyadh, independent dietitians, Slimworks", "Monthly programs; some include medication", "250–2,996 / month"],
   ["Government", "‘Taakkad’ (Health Holding Company), primary care centres", "Free/subsidised screening for adults ≥35", "Not published (reportedly free — unconfirmed)"],
 ], cls="compact", widths=["15%", "37%", "27%", "21%"]) + "</div></div>")

slide(S, "2 · Saudi market overview", "Payers, policy and tax",
 table(["Topic", "What we found", "Implication"], [
   ["Out-of-pocket", "Self-pay is the dominant model for preventive packages; no package page stated insurance coverage.", "Price transparency and perceived value drive choice."],
   ["Council of Health Insurance (CHI)", "Population Health Management strategy targets diabetes, hypertension, obesity, coronary heart disease and smoking (" + link("https://pmc.ncbi.nlm.nih.gov/articles/PMC10883434", "PMC10883434") + ").", "Opens a path to contracted chronic-disease management programs with insurers."],
   ["SME insurance policies", "E.g., Bupa ‘Munsha’at’ lists diabetes screening (FBS/HbA1c) and lipid profile among benefits (" + link("https://bupa.com.sa/en/business/Munshaat", "Bupa") + ").", "Corporate offers must <b>complement</b>, not duplicate, insurance cover."],
   ["Ministry of Health", "Cardiometabolic Risk Management Guidelines in PHC (2021); ‘Taakkad’ initiative; Sehhaty booking.", "Public sector is moving decisively into early detection."],
   ["VAT", "State bears VAT on private healthcare for Saudi citizens; non-Saudis pay 15% (" + link("https://zatca.gov.sa/en/HelpCenter/guidelines/Documents/Guideline-For-the-Healthcare-Sector-under-VAT-Provisions.pdf", "ZATCA guideline") + ").", "Show prices clearly ‘incl./excl. VAT’. All prices in this study are before VAT unless stated."],
 ], widths=["18%", "50%", "32%"]))

slide(S, "2 · Saudi market overview", "Seven market trends shaping package design",
 "<div class='grid2'><div>" + ul([
   "<b>1. Permanent ‘discount’ pricing</b> — packages shown with a high list price and an offer price 14–78% lower; compare against the actual offer price.",
   "<b>2. Selling by test count</b> (‘13 tests’, ‘15 tests’, ‘20 tests’, ‘21 tests’) rather than clinical value — an opening for the message “we test only what you need, and follow up with you”.",
   "<b>3. Home sample collection is standard</b> for labs — free at Delta, Rahah and Aoun; SAR 50 at some others.",
   "<b>4. ‘Free doctor consultation’ bundled with test packages</b> (Nahdi Care, Andalusia) lowers the perceived value of a consultation.",
 ]) + "</div><div>" + ul([
   "<b>5. Surging GLP-1/GIP demand</b> (Wegovy, Mounjaro, Saxenda) with digital platforms and aesthetic clinics entering — met by tighter enforcement on weight-loss product promotion (MOH campaign, March 2026).",
   "<b>6. Jeddah is more price-transparent than Riyadh</b> — most priced hospital offers are from Jeddah; major Riyadh hospitals (Al Habib, Mouwasat, Almoosa, KFSH&amp;RC) do not publish executive package prices.",
   "<b>7. Government entry into free preventive screening (‘Taakkad’)</b> pressures simple screening packages and raises demand for the post-screening stage: confirmation, diagnosis and follow-up.",
 ]) + "</div></div>")

# ================================================================= 3. COMPETITOR DATABASE
S = "s3"
cats = ["HTN", "DM", "CVR", "LIP", "OBS", "GEN"]
mods = ["INT", "LAB", "PROG", "DIG", "SVC"]
crow = []
for c in cats:
    rr = [r for r in ROWS_ALL if r[1] == c]
    crow.append([CAT_EN[c], str(len(rr)), str(sum(isinstance(r[6], (int, float)) for r in rr))] +
                [str(sum(r[19] == m for r in rr)) for m in mods] + [str(sum(r[18] == "ج" for r in rr))])
crow.append(["<b>Total</b>", f"<b>{len(ROWS_ALL)}</b>", f"<b>{sum(isinstance(r[6], (int, float)) for r in ROWS_ALL)}</b>"] +
            [f"<b>{sum(r[19] == m for r in ROWS_ALL)}</b>" for m in mods] + [f"<b>{sum(r[18] == 'ج' for r in ROWS_ALL)}</b>"])
slide(S, "3 · Competitor database", "Database overview: 82 records, 30+ providers, 10+ cities",
 table(["Category", "Records", "Priced", "INT", "LAB", "PROG", "DIG", "SVC", "Level C (excluded)"], crow,
       widths=["24%", "9%", "9%", "8%", "8%", "8%", "8%", "8%", "18%"], num_cols=tuple(range(1, 9))) +
 "<div class='grid2'>" +
 callout("<b>Unpriced records (9):</b> Rahah (HTN follow-up), Aoun Care (heart), Mouwasat, Almoosa, King Faisal Specialist, Dallah Clinics (Cardiac Protection), Dr. Sulaiman Al Habib, Valeo (full program) and Taif Medical Complex (Mounjaro follow-up) — each marked “" + NP + "”. <b>Most are major Riyadh hospitals — the key premium-segment competitors and first on the mystery-shopping list.</b>") +
 callout("<b>Conflicting records</b> are noted and level-C items excluded: Delta lipid profile 99 vs 220; Wareed 95 and 199 on one page; Dallah Al Nakheel price-to-package mapping (960 / 1,300 / 1,800) inconsistent between two pages; SGH Riyadh hypertension (1,799) page outdated. <b>Full database:</b> Appendix A (English) and competitor_database.csv / competitor_database_EN.csv (25 fields incl. validity, hidden fees, source URL and access date 2026-12-04).") +
 "</div>")

hl = [
 ["HTN", "SGH Jeddah — Hypertension Check-up", "599", "Cardiology + Internal Medicine consults + ECG + basic labs", "A"],
 ["HTN", "Andalusia Clinics Jeddah — Periodic HTN Check", "399", "IM consult + ECG + 9 labs", "B"],
 ["DM", "Dr. Soliman Fakeeh — Adult Diabetes Screening", "2,700.80", "Endocrinology + dietitian + eye + foot exams + labs", "A"],
 ["DM", "Dallah Al Nakheel — Diabetes Package", "1,300", "Endocrine + nutrition + foot care + fundoscopy + urine albumin", "A"],
 ["DM", "SGH — Diabetes Follow-up", "500", "IM consult + HbA1c, LDL, ALT, microalbumin", "A"],
 ["DM", "Dallah Al Ahsa — Diabetes Care (program)", "1,299", "6 physician + 4 nutrition visits", "A"],
 ["CVR", "SGH Riyadh — Periodic Cardiology Check-up", "599", "Cardiology consult + Echo + ECG", "A"],
 ["CVR", "Nahdi Care — Advanced Heart Wellness", "699 (was 2,199)", "ApoA, ApoB, Lp(a), CK-MB, Troponin T, lipids ×2, ECG, Echo", "A"],
 ["CVR", "Al Borg — Cardiovascular Care (21 tests)", "499", "HbA1c, hs-CRP, lipids, renal, potassium (lab only)", "A"],
 ["LIP", "Delta — Lipid Profile / Advanced Lipid", "99 / 820", "5-test lipid profile / advanced content not shown", "A"],
 ["OBS", "Dallah Al Nakheel — Obesity Care (program)", "1,600", "5 consults (4 nutrition) + HbA1c, lipids, thyroid, insulin", "A"],
 ["OBS", "Valeo — Wegovy 3-Month Package (digital)", "1,500", "Tele-physician + diet consult + 3 Wegovy pens", "A"],
]
slide(S, "3 · Competitor database", "Reference competitors by disease (selected)",
 table(["Disease", "Provider — package", "Price (SAR)", "Key content", "Evid."], hl,
       widths=["8%", "36%", "13%", "37%", "6%"], num_cols=(2,)) +
 "<div class='note'>Selection of the most relevant priced references; the complete list with source links is in Appendix A.</div>")

# ================================================================= 4. BENCHMARKING
S = "s4"
brow = []
for cat in ["HTN", "DM", "CVR", "LIP", "OBS"]:
    for mod in ["INT", "LAB"]:
        x = STATS[(cat, mod)]
        brow.append([CAT_EN[cat], MODEL_EN[mod], str(x["n"]), fmt(x["min"]), fmt(x["med"]),
                     fmt(round(x["mean"], 1)) if x["mean"] is not None else "—", fmt(x["max"])])
slide(S, "4 · Package-by-package benchmarking", "Price benchmarks by disease and model",
 "<div class='grid2 g55'><div>" +
 table(["Category", "Model", "n", "Min", "Median", "Mean", "Max"], brow, cls="compact",
       widths=["24%", "26%", "7%", "10%", "11%", "11%", "11%"], num_cols=(2, 3, 4, 5, 6)) +
 "<div class='note'>SAR. Evidence levels A/B only; integrated and lab-only computed separately; n&lt;5 indicates direction only. Formula-driven in the ‘Benchmarks’ sheet of the Excel model.</div></div><div>" +
 chart_price_ranges() + "</div></div>")

disc = []
for r in C.ROWS:
    if r[7]:
        disc.append((1 - r[6] / r[7], r))
disc.sort(key=lambda t: -t[0])
slide(S, "4 · Package-by-package benchmarking", "Temporary offers vs regular prices",
 "<div class='grid2 g55'><div>" +
 table(["ID", "Provider — package", "Price", "Before", "Discount"],
       [[r[0], f"{EN[r[0]][0]} — {EN[r[0]][2]}", fmt(r[6]), fmt(r[7]), pct(d)] for d, r in disc],
       cls="compact", widths=["10%", "54%", "12%", "12%", "12%"], num_cols=(2, 3, 4)) + "</div><div>" +
 callout("<b>8 records</b> advertise a ‘before discount’ price. Discounts range <b>14–78%</b> (median ≈58%, mean ≈53%). Nahdi and lab chains use discounts most.") +
 callout("<b>Conclusion:</b> the ‘original’ price is often a marketing anchor; the real comparison point is the offer price.") +
 callout("<b>Regulatory note:</b> any discounted offer requires prior MOH approval (Section 8).", "warn") +
 "</div></div>")

def bench_slide(title, rows, lead=None):
    slide(S, "4 · Package-by-package benchmarking", title, table(["Item", "Result"], rows, widths=["22%", "78%"]), lead=lead)

bench_slide("Hypertension — tiny published market, no confirmation of diagnosis, no follow-up", [
 ["Records", "7 — six priced, of which 3 level C excluded (SGH Riyadh 1,799; Al Hayat 920; Aneis Al Khair 250)."],
 ["Price statistics", "Integrated SAR 399–599, median 499 (n=2). Lab only: Delta SAR 555 (n=1, content not visible). Very small sample — the market has almost no published BP packages."],
 ["Most common tests", "Lipid profile (3/7), renal function (3/7), ECG (3/7), CBC (2/7), FBS, urinalysis; electrolytes (Na/K) in one package."],
 ["Absent from all packages", "Urine ACR (0/7), HbA1c (0/7 — FBS used instead), home BP monitoring or ABPM (0/7), CV risk score (0/7), fundoscopy."],
 ["Follow-up & education", "No declared follow-up (0/7); no dietitian (0/7)."],
 ["Competitor strengths", "SGH Jeddah (599): two consultations (cardiology + internal medicine) with ECG. Andalusia Jeddah (399): consultation + ECG + 9 labs."],
 ["Weaknesses", "No out-of-office confirmation (recommended by ESC 2024 and Saudi guidelines to avoid white-coat hypertension); no titration follow-up; no target-organ damage screening (ACR)."],
 ["Best value", "Andalusia 399 (confirm the consultation is included), then SGH Jeddah 599."],
 ["Opportunity", "A ‘real’ BP package: diagnosis confirmation (HBPM/ABPM), target-organ assessment (ACR, ECG, eGFR), risk calculation and a 4–6-week follow-up."],
])
bench_slide("Diabetes — initial assessment vs periodic follow-up", [
 ["Records & statistics", "26 (25 priced; 3 level C). <b>Integrated</b> n=7: SAR 299–2,700.80, median 740, mean 976. <b>Lab only</b> n=15: SAR 91–1,199, median 300, mean 337.5. Program: Dallah Al Ahsa SAR 1,299 (6 physician + 4 nutrition visits; T&amp;C unpublished)."],
 ["Most common tests (of 26)", "HbA1c 19 · Lipid profile 13 · Renal function 12 · LFT 7 · Urine ACR/microalbumin 6 · Insulin/HOMA-IR 6 · CBC 4 · TSH 3 · Retinal exam 3 · Foot exam 2."],
 ["Initial comprehensive (as offered)", "Fakeeh 2,700.80 (endocrinology + nutrition + eye + foot); Dallah Al Nakheel 1,300 (endocrine + nutrition + foot care + fundoscopy + urine albumin) and 960; Al Zubaidi 740 (‘first visit’, 20 tests + treatment plan)."],
 ["Periodic follow-up (as offered)", "SGH 500 (IM consult + HbA1c, LDL, ALT, microalbumin) — the best clinically designed follow-up package. Andalusia 299 (consult + HbA1c + renal). Rahah 258, Arab Labs 149, Taib 395 (tests only)."],
 ["Early detection (non-diabetics)", "SGH Riyadh 399 (FBS + PPBS + HbA1c), Delta 199, Biolab 99, Wareed 199 — often add insulin/HOMA-IR, which ADA does not recommend for diagnosing diabetes (mainly marketing)."],
 ["Weaknesses", "No clear separation between ‘annual comprehensive review’ and ‘quarterly follow-up’; B12 for metformin users absent; structured self-management education (DSMES) nearly absent; no annual program priced monthly."],
 ["Best value", "Comprehensive: Dallah Al Nakheel 1,300 (price mapping to be confirmed). Follow-up: SGH 500. Program: Dallah Al Ahsa 1,299."],
 ["Integrated premium", "Integrated median (740) ≈ 2.5× lab-only median (300): customers pay a clear premium for a physician and treatment plan."],
])
bench_slide("Cardiovascular risk — the most important package, and the most mis-designed", [
 ["Records & statistics", "21 (15 priced; 6 unpublished: Mouwasat, Almoosa, KFSH&amp;RC, Dallah Clinics, Al Habib, Aoun Care). <b>Integrated</b> n=9: SAR 300–1,259, median 599, mean 706. <b>Lab only</b> n=3: SAR 249–580, median 499."],
 ["Single services", "Echo + ECG SAR 555 (SGH Aseer); Stress ECG SAR 499; CT calcium score ‘from SAR 1,380’ (Lahalak — city not specified)."],
 ["Most common tests (of 21)", "Lipid profile 11 · ECG 10 · Echo 8 · Stress/treadmill 5 · HbA1c 3 · Troponin/CK-MB/LDH/BNP 3 · hs-CRP 2 · ApoB/Lp(a) 1."],
 ["Market reference price", "SGH dominates published cardiac packages (9 records: Riyadh, Jeddah, Dammam, Hail, Makkah, Aseer). ‘Cardiology consult + ECG + Echo’ at SAR 499–599 is the customer’s mental anchor."],
 ["Risk segmentation", "SGH Makkah: ‘Cardiology check-up for smokers’ 899 and ‘for diabetics’ 1,259 — segmenting by risk factor is a good marketing idea."],
 ["Clinical observations", "(1) <b>No package declares a risk score</b> (SCORE2, ASCVD PCE or the Saudi calculator) — the core of risk assessment. (2) Echo/stress testing for asymptomatic people is widespread, contrary to USPSTF (grade D) for low-risk adults. (3) Lab ‘heart packages’ (Delta 580) rely on injury markers (Troponin, CK-MB, LDH, natriuretic peptide) without a lipid profile."],
 ["Strengths", "Nahdi 699: the only package with ApoB, Lp(a) and ApoA plus a repeat lipid profile at 3 months. Al Borg 499: 21 tests incl. HbA1c, hs-CRP, lipids and renal function."],
 ["Lab vs integrated", "Small gap between medians (499 vs 599): the market barely rewards the physician here, because the physician reads an Echo rather than calculating risk."],
 ["Opportunity", "A true risk-assessment package at SAR 349–649 that delivers a written 10-year risk report, LDL and BP targets, and a conditional CAC pathway for intermediate risk — instead of routine Echo/stress tests."],
])
bench_slide("Dyslipidemia — the clearest gap: no physician-led offer at all", [
 ["Records & statistics", "6, all lab-only; 5 priced at level A/B (1 level C: Al Mana 200, 2021). <b>Lab only</b> n=5: SAR 78.75–820, median 199, mean 287. <b>Integrated: zero.</b>"],
 ["Typical content", "Standard lipid profile (TC, LDL, HDL, TG, VLDL). Advanced: Delta Advanced Lipid SAR 820, content not visible."],
 ["Single-test prices (context only)", "LDL ‘from’ 26.25; lipoprotein electrophoresis ‘from’ 35; comprehensive lipid profile ‘from’ 78.75 (Lahalak). <b>No reliable published Saudi price found for ApoB or Lp(a).</b>"],
 ["Gaps", "No secondary-cause work-up (TSH, HbA1c, LFT, eGFR); no risk calculation; no post-statin follow-up (lipids + LFT after 4–12 weeks per 2022 Saudi dyslipidemia guidelines/ESC); no familial hypercholesterolaemia (FH) screening; no once-in-a-lifetime Lp(a)."],
 ["Best value", "Delta 99 (5 tests); Aoun Care 240 (home collection)."],
 ["Opportunity", "A three-tier ‘Lipid Clinic’ moving the customer from ‘a cholesterol number’ to ‘a treatment plan, an LDL target and follow-up’."],
])
bench_slide("Obesity — four competing models; drug cost distorts comparisons", [
 ["Records", "12 — 9 priced; 2 unpublished (Valeo full program, Taif Medical Complex Mounjaro follow-up)."],
 ["Price statistics", "<b>Integrated</b> n=1: Nahdi 299 (pre-weight-loss labs + free consult; was 999). <b>Lab only</b> n=3: SAR 399–999, median 462, mean 620 (Delta 399, Fakeeh 462, SGH 999)."],
 ["Programs (context)", "Dallah Al Nakheel Obesity Care 1,600; independent dietitian 250 (first visit + follow-up); Slimworks 2,996/month (nutrition + training, no physician); Saxenda Gold at a Riyadh aesthetic clinic 2,700 <b>including drug</b>."],
 ["Digital (context)", "Valeo: physician tele-consult 29, dietitian 99, home blood test 699, Wegovy 3-month bundle 1,500 <b>incl. 3 pens</b>, medication ‘from 459/month’."],
 ["Single service", "InBody at Nahdi pharmacies: SAR 25."],
 ["Most common tests (of 12)", "TSH 5 · HbA1c 5 · CBC 4 · Lipids 3 · LFT 3; Vitamin D and ferritin at Nahdi."],
 ["Follow-up & nutrition", "5 of 12 include follow-up and 5 include a dietitian — obesity is the only category with a ‘program’ model."],
 ["Weaknesses", "Mixing service and drug prices makes comparisons misleading; aesthetic programs provide drugs without full metabolic assessment; no MASLD (FIB-4), sleep apnoea (STOP-BANG) or behavioural/psychological screening."],
 ["Best value", "Assessment: Nahdi 299. Medical program: Dallah Al Nakheel 1,600."],
])
slide(S, "4 · Package-by-package benchmarking", "Obesity medication prices — shown separately, never inside package prices",
 table(["Medication", "Published retail price (SAR)", "Approx. monthly cost", "Source"], [
   [d[0].replace("جرعات أسبوعية", "weekly doses").replace("كل التركيزات", "all strengths").replace("قلم واحد", "one pen")
        .replace("أقلام", "pens").replace("(معتمد للسكري من النوع 2)", "(approved for type 2 diabetes)").replace("–", "–"),
    d[1], {"≈ 1,261 شهرياً": "≈ 1,261 per month", "حسب عدد الجرعات في القلم وفق النشرة": "Depends on doses per pen per label",
           "≈ شهر عند الجرعة 3 mg/يوم": "≈ one month at 3 mg/day", "—": "—"}.get(d[2], d[2]),
    link(d[4], {"النهدي / وايتس": "Nahdi / Whites", "النهدي / وايتس / الدواء": "Nahdi / Whites / Al-Dawaa",
                "الدواء / وايتس": "Al-Dawaa / Whites"}.get(d[3], d[3]))]
   for d in C.DRUGS], widths=["44%", "18%", "20%", "18%"], num_cols=(1,)) +
 "<div class='grid2'>" +
 callout("<b>Six months of Mounjaro ≈ SAR 7,568</b> — about 3× the proposed 6-month service program (SAR 2,699).") +
 callout("<b>Therefore:</b> price programs <b>without</b> medication, dispense by prescription from a licensed pharmacy, and state clearly: “program price excludes medication”.") +
 "</div><div class='note'>Online pharmacy list prices accessed 2026-12-04. Ozempic is approved for type 2 diabetes, not obesity.</div>")

slide(S, "4 · Package-by-package benchmarking", "Cross-model summary",
 table(["Question", "Data-based answer"], [
   ["Lab-only or integrated?", "Labs dominate the count (35 lab-only vs 27 integrated records). Highest physician premium in diabetes (≈2.5×), lowest in cardiac (≈1.2×)."],
   ["Published or undisclosed?", "9 of 72 records unpublished — mostly major Riyadh hospitals and executive packages."],
   ["Temporary offers or regular prices?", "8 records with an advertised discount, median ≈58%; Nahdi and lab chains use discounts most."],
   ["Most frequently shared tests", "HbA1c, lipid profile, renal function, ECG."],
   ["Important tests usually missing", "Urine ACR, retinal exam, foot exam, HBPM/ABPM, cardiovascular risk score, once-in-a-lifetime Lp(a), B12 with metformin, FIB-4."],
 ], widths=["28%", "72%"]))

# ================================================================= 5. GAPS
S = "s5"
gaps = [
 ["1", "<b>No physician-led lipid package</b>", "0 of 6 lipid packages include a physician", "Lipid Smart (LIP-B/S/P) with treatment plan and follow-up", "Very high"],
 ["2", "<b>No true cardiovascular risk assessment</b>", "0 of 21 packages declare a SCORE2/ASCVD result", "HeartSafe CVR-B/S/P with written 10-year risk report and treatment targets", "Very high"],
 ["3", "<b>Overuse of Echo / stress / troponin in asymptomatic people</b>", "Echo in 8 records, stress test in 5, injury markers in 3", "Evidence-based message (“no tests you don’t need”) + indication-only add-ons", "High"],
 ["4", "<b>Follow-up is missing</b>", "7 of 72 records declare follow-up; hypertension 0/7", "Scheduled follow-up in Standard/Premium tiers + annual membership", "Very high"],
 ["5", "<b>No out-of-office BP confirmation</b>", "0/7 include HBPM or ABPM", "HTN-S with home-monitoring training; HTN-P with ABPM + validated home device", "High"],
 ["6", "<b>Diabetic microvascular complications neglected</b>", "ACR 6/26, retinal exam 3/26, foot exam 2/26", "DM-S/DM-P with ACR, non-mydriatic retinal photography (remote reading) and foot exam", "High"],
 ["7", "<b>Screening and follow-up are mixed</b>", "Packages blend both purposes", "Separate products: ‘Discover’ for the undiagnosed, ‘Control’ for the diagnosed", "Medium–high"],
]
gaps2 = [
 ["8", "<b>No annual chronic-care subscriptions</b>", "Dallah Al Ahsa is the only clear program", "Chronic Care Membership, annual or monthly", "High"],
 ["9", "<b>Obesity market mixes service and drug</b>", "‘Drug-included’ bundles hard to compare", "Medical program priced without drug; assesses MASLD, sleep apnoea and mental health", "Medium–high"],
 ["10", "<b>Weak structured education (DSMES) and nutrition</b>", "Only 9 of 72 records include a dietitian", "Embedded nutrition sessions; low-cost group education", "Medium"],
 ["11", "<b>Lack of price transparency in Riyadh</b>", "Major Riyadh hospitals do not publish prices", "A clear published price and detailed content is itself a differentiator — and a regulatory requirement", "Medium"],
 ["12", "<b>Special populations without packages</b>", "None for post-gestational diabetes, PCOS, pre-Ramadan or elderly chronic patients", "Seasonal and segment products (Section 9)", "Medium"],
 ["13", "<b>Government ‘Taakkad’ competing on basic screening</b>", "Free (unconfirmed) screening for adults ≥35 in Riyadh", "Capture the post-Taakkad step: “Abnormal Taakkad result? Book an assessment and follow-up”", "Strategic"],
]
for t, g in [("Market gaps (1/2)", gaps), ("Market gaps (2/2)", gaps2)]:
    slide(S, "5 · Market gaps", t, table(["#", "Gap", "Evidence from the data", "Opportunity", "Priority"], g,
                                         widths=["4%", "26%", "25%", "35%", "10%"]))

# ================================================================= 6. PACKAGES
S = "s6"
slide(S, "6 · Recommended packages", "Design principles applied to every package",
 "<div class='grid2'><div>" + ul([
   "<b>1. The physician leads the package</b> — family/internal medicine specialist in Basic & Standard, consultant in Premium; referral to cardiology, endocrinology or nephrology <b>only when indicated</b>, with preferential appointments.",
   "<b>2. Every test has a written guideline reason.</b> Tests not recommended for asymptomatic people are excluded and offered only as indication-based add-ons approved by the physician (6.7).",
   "<b>3. Screening is separated from follow-up:</b> ‘Discover / Assess’ packages for healthy or undiagnosed people; ‘Control / Follow-up’ packages for diagnosed patients.",
 ]) + "</div><div>" + ul([
   "<b>4. A written output for every package:</b> diagnosis or risk level; treatment targets (LDL, BP, HbA1c); the plan; the next follow-up date.",
   "<b>5. Tiers differ in depth of follow-up more than in test count:</b> Basic = assessment + remote results review; Standard = in-person follow-up to adjust treatment; Premium = consultant, dietitian, extended follow-up and home measurement tools.",
   "<b>6. Obesity and chronic-disease medications are never included</b> — prescribed separately and stated explicitly.",
   "<b>7. Prices are before VAT</b> (15% for non-Saudis).",
 ]) + "</div></div>")

prow = []
TGT = {
 "HTN-B": "First high BP reading, or known hypertensive wanting an annual target-organ review", "HTN-S": "Newly diagnosed or uncontrolled; needs confirmation and titration",
 "HTN-P": "Uncontrolled despite treatment, suspected secondary/resistant HTN, high risk or executive clients",
 "DM-B": "Known, stable diabetic between annual reviews", "DM-S": "Newly diagnosed or annual complications review",
 "DM-P": "All diabetics, especially uncontrolled (HbA1c > 8%) or on insulin",
 "CVR-B": "Asymptomatic adults 40–75 without known CVD/diabetes (≥35 with family history)", "CVR-S": "≥1 risk factor (HTN, smoking, premature family history, obesity, prediabetes) or intermediate risk on CVR-B",
 "CVR-P": "High risk, multiple risk factors, or executives wanting a prevention program",
 "LIP-B": "Previous high cholesterol result; first assessment with treatment decision", "LIP-S": "Starting statin therapy or not at LDL target",
 "LIP-P": "LDL ≥190, suspected FH, premature family history, statin intolerance or high risk",
 "OBS-B": "BMI ≥25 (or ≥23 with risk factors) wanting assessment and a plan", "OBS-S": "BMI ≥27 with comorbidity, or ≥30",
 "OBS-P": "BMI ≥30, GLP-1/GIP candidates, or post-bariatric surgery", "CM-1": "Adults ≥40 or with any of HTN, diabetes, high cholesterol or obesity; corporate staple",
}
VAL = {"HTN-B": "30 days", "HTN-S": "90 days", "HTN-P": "4 months", "DM-B": "14 days per visit", "DM-S": "30 days", "DM-P": "12 months",
       "CVR-B": "30 days", "CVR-S": "60 days", "CVR-P": "6 months", "LIP-B": "30 days", "LIP-S": "4 months", "LIP-P": "6 months",
       "OBS-B": "30 days", "OBS-S": "3 months", "OBS-P": "6 months", "CM-1": "30 days"}
for p in M.PACKAGES:
    f = FIN[p[0]]
    prow.append([f"<b>{p[0]}</b>", PKG_EN[p[0]], TGT[p[0]], f"{fmt(f['comp'])} / <b>{fmt(f['mkt'])}</b> / {fmt(f['prem'])}", VAL[p[0]]])
slide(S, "6 · Recommended packages", "Portfolio overview: 16 packages",
 table(["Code", "Package", "Target customer", "Price SAR (competitive / <b>market</b> / premium)", "Validity"], prow, cls="compact",
       widths=["7%", "27%", "41%", "16%", "9%"]))

def matrix(rows):
    return table(["Service", "Basic", "Standard", "Premium", "Details"], rows, cls="matrix compact",
                 widths=["24%", "9%", "9%", "9%", "49%"])

def tiers(codes):
    return table(["Tier", "Package", "Target", "Price (SAR)", "Validity"],
                 [[c.split("-")[1].replace("B", "Basic").replace("S", "Standard").replace("P", "Premium"), PKG_EN[c], TGT[c],
                   f"{fmt(FIN[c]['comp'])} / <b>{fmt(FIN[c]['mkt'])}</b> / {fmt(FIN[c]['prem'])}", VAL[c]] for c in codes],
                 cls="compact", widths=["9%", "25%", "44%", "13%", "9%"])

# ---- Hypertension
slide(S, "6.1 · Hypertension — BP Control", "BP Control: tiers and what each includes",
 tiers(["HTN-B", "HTN-S", "HTN-P"]) + matrix([
   ["Physician consultation", "Specialist", "Specialist", "Consultant", "≈20 min initial (history, exam, medication & risk-factor review); Premium adds results review and 3-month review"],
   ["Standardised office BP, BMI, waist", Y, Y, Y, "Validated device; 3 readings after 5 min rest; both arms at first visit (nursing)"],
   ["Creatinine + eGFR, Na/K, lipid profile, HbA1c, urine ACR, urinalysis", Y, Y, Y, "Baseline work-up and target-organ damage screening"],
   ["CBC", N, Y, Y, "Baseline before treatment"],
   ["Uric acid; repeat creatinine/K", N, N, Y, "Before diuretics; 2–4 weeks after starting or adjusting ACEi/ARB/diuretic"],
   ["12-lead ECG", Y, Y, Y, "LVH and arrhythmia"],
   ["10-year CV risk score", Y, Y, Y, "SCORE2/SCORE2-OP, Saudi calculator or ASCVD PCE"],
   ["Home BP monitoring (HBPM) program", "Training", Y, Y, "7-day protocol (2 readings morning + 2 evening); patient device checked for accuracy"],
   ["24-h ABPM", N, CND(), Y, "Gold standard for confirming diagnosis, nocturnal and masked hypertension"],
   ["Validated home BP device given to patient", N, CND("Discounted"), Y, "Device kept by patient"],
   ["Results review", "Remote", "In person", "In person", "Basic: call/video ≈10 min within 7 days + written report"],
   ["Nurse visit (week 2) + physician follow-up (weeks 4–6)", N, Y, Y, "Confirm diagnosis (exclude white-coat HTN), start/adjust treatment, set targets"],
   ["Dietitian (45 min)", N, N, Y, "DASH, sodium reduction, weight plan"],
   ["TSH; Aldosterone/renin; sleep study; Echo/stress", CND(), CND(), CND(), "Only when clinically indicated (6.7)"],
 ]))
slide(S, "6.1 · Hypertension — BP Control", "Medical and commercial rationale",
 table(["Element", "Medical rationale", "Commercial rationale"], [
   ["Cr/eGFR, Na/K, ACR, urinalysis, lipids, HbA1c, ECG", "Core work-up for every hypertensive per ESC 2024, NHC/SHA 2023 and MOH PHC cardiometabolic guidelines 2021", "Bundles ‘target-organ assessment’ in one visit; competitors include neither ACR nor HbA1c"],
   ["CV risk score", "Hypertension is one risk factor; lipid treatment and targets depend on total risk", "Tangible output (“your risk is 7% over 10 years”) raises perceived value and leads into lipid packages"],
   ["HBPM / ABPM", "ESC 2024 and NHC/SHA recommend out-of-office confirmation; ~10–30% of cases are white-coat hypertension", "<b>No competitor offers it</b> — clear differentiator that avoids misdiagnosis and unnecessary treatment"],
   ["Follow-up at 4–6 weeks", "Reaching target requires dose titration; guidelines advise review within 1–3 months", "Turns a one-off check into an ongoing relationship"],
   ["Dietitian (Premium)", "Salt reduction and DASH lower systolic BP by ≈5–11 mmHg", "Justifies the Premium price"],
   ["Validated home device (Premium)", "Self-monitoring improves control", "Tangible, branded item used daily"],
   ["No routine Echo/stress", "Not recommended routinely for asymptomatic hypertensives", "Medical transparency as a marketing message (“we don’t do tests you don’t need”)"],
 ], widths=["22%", "42%", "36%"]))

# ---- Diabetes
slide(S, "6.2 · Diabetes — Diabetes Care+", "Diabetes Care+: annual review vs quarterly follow-up vs 12-month program",
 tiers(["DM-B", "DM-S", "DM-P"]) +
 callout("<b>Product separation:</b> DM-S = initial or <b>annual comprehensive review</b>; DM-B = <b>quarterly follow-up visit</b>; DM-P combines both in a 12-month program. <b>Early detection</b> in non-diabetics (HbA1c/FPG) is done through CVR-B, CM-1 or OBS-B — not diabetes packages — so screening and follow-up are never mixed.") +
 matrix([
   ["Physician consultation", "15 min", "2 visits", "Consultant", "DM-B: medication & home-reading review, hypo episodes, prescription renewal. DM-S: ≈25 min + 15 min results visit with written plan"],
   ["Nursing measurements", Y, Y, Y, "BP, weight, waist; glucometer/CGM review"],
   ["HbA1c", "1", "1", "4 / year", "Every 3 months if uncontrolled or treatment changed; every 6 months if stable (ADA)"],
   ["FPG, creatinine/eGFR, electrolytes, urine ACR, lipid profile, LFT", N, Y, Y, "Annual; ACR yearly for every patient (ADA, Saudi guidelines 2021); LFT for MASLD/FIB-4"],
   ["Vitamin B12 (metformin users)", N, Y, Y, "ADA: periodic check with long-term metformin"],
   ["Comprehensive foot exam", N, Y, Y, "10 g monofilament, 128 Hz tuning fork, pulses, skin; risk category"],
   ["Non-mydriatic retinal photography", N, Y, Y, "Remote reading by ophthalmologist; referral when needed"],
   ["Diabetes educator (30 min)", N, Y, Y, "Hypoglycaemia, sick days, insulin technique, home monitoring, Ramadan readiness"],
   ["ECG", N, CND("If indicated"), Y, "Symptoms, CV risk factors or age ≥40 per physician"],
   ["Dietitian", N, N, Y, "45 min initial + 30 min follow-up: carbohydrate counting, meal plan"],
   ["Care coordinator; pre-Ramadan assessment; priority referral", N, N, Y, "Reminders, monthly check-in call, fasting-risk stratification, preferred referral to endocrine/eye/renal"],
   ["Insulin / HOMA-IR / C-peptide", N, N, N, "Not needed for T2DM diagnosis or follow-up; C-peptide only if type 1/LADA suspected"],
   ["Medication, insulin, CGM sensors", N, N, N, "Prescribed separately"],
 ]))
slide(S, "6.2 · Diabetes — Diabetes Care+", "Medical and commercial rationale",
 table(["Element", "Medical rationale", "Commercial rationale"], [
   ["Quarterly HbA1c", "ADA and Saudi 2021 guidelines: every 3 months if not at target", "Recurring visit and revenue; DM-B (249) is priced below SGH’s follow-up package (500)"],
   ["Annual ACR + eGFR", "Early detection of diabetic kidney disease changes treatment (SGLT2i, ACEi/ARB)", "Present in only 6 of 26 competitor packages — a differentiator"],
   ["Retinal photography", "Retinopathy is a leading cause of blindness; screen every 1–2 years", "Only in 3 competitor packages, all expensive (1,300–2,700); non-mydriatic photo with remote reading is low cost"],
   ["Foot exam", "Reduces amputations; annual for every patient", "Near-zero cost, high perceived value"],
   ["Vitamin B12", "Long-term metformin causes B12 deficiency and neuropathy", "Absent from the market — a visible quality signal"],
   ["Educator and care coordinator", "DSMES lowers HbA1c by ≈0.5–1%", "Builds loyalty and annual renewal"],
   ["Dietitian", "Medical nutrition therapy is core treatment", "Justifies the program price"],
   ["Excluding insulin/HOMA-IR", "No value for T2DM diagnosis or follow-up (ADA)", "“We test what helps you” vs labs selling by test count"],
 ], widths=["20%", "42%", "38%"]))

# ---- Cardiovascular
slide(S, "6.3 · Cardiovascular risk — HeartSafe", "HeartSafe: risk is calculated, classified and acted on — not ‘more heart tests’",
 "<div class='grid2 g37'><div>" + ul([
   "<b>SCORE2</b> (age 40–69) and <b>SCORE2-OP</b> (≥70), ESC 2021 — choose and document the appropriate regional chart.",
   "<b>ASCVD Pooled Cohort Equations</b> (ACC/AHA 2019), age 40–79.",
   "<b>Saudi cardiovascular risk calculator</b> referenced by NHC/SHA 2025 — once officially available.",
   "<b>Not for calculators:</b> diabetes, moderate/severe CKD, FH and established CVD are high/very-high risk by definition.",
 ]) + "</div><div>" + tiers(["CVR-B", "CVR-S", "CVR-P"]) + "</div></div>" +
 matrix([
   ["Physician consultation", "Specialist", "Specialist", "Consultant", "≈20 min: family history, smoking, symptoms, exam; Premium adds results visit and 6-month review"],
   ["Standardised BP, BMI, waist", Y, Y, Y, "Nursing"],
   ["Lipid profile (incl. calculated non-HDL), HbA1c, creatinine/eGFR", Y, Y, Y, "Calculator inputs; CKD reclassifies risk"],
   ["<b>Written 10-year risk report</b>", Y, Y, Y, "Risk category, LDL and BP targets, plan"],
   ["Urine ACR", N, Y, Y, "Risk enhancer; target-organ marker in hypertensives"],
   ["Lp(a) once in a lifetime", N, Y, Y, "NHC/SHA 2025, ESC/EAS"],
   ["ECG", N, Y, Y, "Justified for people with risk factors; USPSTF grade D for low-risk asymptomatic adults"],
   ["ApoB; repeat lipids at 6 months; InBody", N, N, Y, "Residual risk; target attainment; body composition"],
   ["Dietitian + lifestyle program", N, N, Y, "Mediterranean/DASH; exercise prescription; smoking-cessation referral"],
   ["Results review", "Remote", "In person", "In person", "Treatment plan (statin, BP, smoking) and follow-up date"],
   ["CT calcium score (CAC)", CND(), CND("Pathway"), CND("Preferential price"), "Intermediate/borderline risk when statin decision is uncertain (ACC/AHA 2019 IIa)"],
   ["Echo / stress test / troponin / hs-CRP", N, N, CND(), "Not screening tests; Echo/ETT only with symptoms, murmur, LVH or before high-intensity exercise in high-risk people"],
 ]))
slide(S, "6.3 · Cardiovascular risk — HeartSafe", "Which cardiac tests are appropriate for asymptomatic people?",
 table(["Test", "For asymptomatic people?", "When to order", "Reference"], [
   ["Lipid profile, HbA1c/FPG, eGFR, blood pressure", "✓ Yes", "Every adult within risk assessment, by age and risk factors", "ESC 2021, ADA, USPSTF, Saudi dyslipidemia 2022"],
   ["Lp(a)", "✓ Once in a lifetime", "Especially with premature family history or intermediate/high risk", "NHC/SHA 2025, ESC/EAS 2022"],
   ["Urine ACR", "✓ In HTN, diabetes, CKD", "—", "ESC 2024 HTN, ADA"],
   ["ApoB", "◐ Selected cases", "High TG, diabetes, obesity, very low LDL", "ESC/EAS 2019"],
   ["Resting ECG", "✗ Low risk / ◐ higher risk", "Baseline in HTN and diabetes, or with symptoms", "USPSTF 2018 (D low risk; I intermediate)"],
   ["Exercise stress test (ETT)", "✗ No", "Only with angina or exertional dyspnoea", "USPSTF 2018 (D), ESC"],
   ["Echocardiography", "✗ Not a screening tool", "Murmur, heart-failure symptoms, LVH on ECG, resistant HTN", "ESC 2024 HTN"],
   ["CT coronary calcium score (CAC)", "◐ Selective", "Age 40–75, intermediate/borderline risk, statin decision uncertain", "ACC/AHA 2019 (IIa); ESC 2021 (IIb); USPSTF (I)"],
   ["hs-CRP", "✗ Not routinely", "Adds little to calculators", "USPSTF (I), ESC 2021"],
   ["Troponin / CK-MB / LDH / BNP", "✗ No", "Diagnosis of myocardial injury / heart failure with symptoms. A 2025 SHA position statement on hs-cTn in apparently healthy people was reviewed in abstract only — not included until the full text is reviewed", "SHA 2025 (abstract)"],
   ["Ankle-brachial index (ABI)", "✗ Not routinely", "Suspected peripheral artery disease", "USPSTF (I)"],
   ["Carotid ultrasound / CIMT", "✗ No", "CIMT not recommended; carotid plaque may be considered selectively", "ESC 2021"],
   ["Cardiology consultation", "✗ Not for everyone", "Very high risk, abnormal results or symptoms", "—"],
 ], cls="compact", widths=["22%", "17%", "38%", "23%"]))
slide(S, "6.3 · Cardiovascular risk — HeartSafe", "Medical and commercial rationale",
 table(["Element", "Medical rationale", "Commercial rationale"], [
   ["Written risk report", "Core of primary prevention in all guidelines (ESC 2021, ACC/AHA 2019, NHC/SHA 2025)", "<b>No competitor provides it</b> — the heart of differentiation (“a number and a plan, not a sheet of results”)"],
   ["Lp(a) once in a lifetime", "Independent genetic risk factor; explicit 2025 Saudi recommendation", "In demand and widely discussed; only one competitor (Nahdi) includes it"],
   ["ACR and eGFR", "Risk enhancers that reclassify risk", "Low cost, high clinical value"],
   ["ECG in CVR-S only", "Justified with risk factors; not for low-risk healthy people", "Evidence-based stance protects reputation and avoids costly false positives"],
   ["Conditional CAC pathway", "Validated reclassification tool for intermediate risk", "Justified extra revenue (≈30% est. margin) instead of routine Echo/ETT"],
   ["ApoB and repeat lipids (CVR-P)", "Measures treatment effect and target attainment", "Justifies Premium and opens long-term follow-up"],
 ], widths=["20%", "42%", "38%"]))

# ---- Lipids
slide(S, "6.4 · Dyslipidemia — Lipid Smart", "Lipid Smart: filling the clearest gap in the market",
 tiers(["LIP-B", "LIP-S", "LIP-P"]) + matrix([
   ["Physician consultation", "Specialist", "Specialist", "Consultant", "≈20 min: family history, medications, secondary causes"],
   ["Lipid profile (TC, LDL-C, HDL-C, TG + non-HDL)", "1", "2", "3", "Baseline; after 6–12 weeks of treatment; Premium also at 6 months"],
   ["HbA1c, LFT, creatinine/eGFR", Y, Y, Y, "Secondary causes and pre-statin baseline (LFT repeated after treatment in S/P)"],
   ["Risk calculation and LDL target", Y, Y, Y, "Saudi 2022 dyslipidemia guidelines and ESC"],
   ["TSH", N, Y, Y, "Hypothyroidism is a common secondary cause"],
   ["Lp(a) once in a lifetime", N, Y, Y, "—"],
   ["Clinical FH assessment (Dutch Lipid Clinic Network score)", N, Y, Y, "With high LDL or family history"],
   ["Post-treatment review", N, "Remote", "In person", "Adjust dose or add ezetimibe"],
   ["ApoB", N, N, Y, "Residual risk, especially with high TG or diabetes"],
   ["Dietitian (45 min) + 6-month review", N, N, Y, "LDL- and TG-lowering diet; confirm long-term target"],
   ["Cascade family screening counselling", N, N, Y, "If FH suspected; discount for first-degree relatives"],
   ["CK", CND("If symptoms"), CND("If symptoms"), CND("If symptoms"), "Only with muscle symptoms on statin"],
   ["FH genetic testing; lipid-lowering drugs (statin, ezetimibe, PCSK9i)", N, N, N, "Referral / separate prescription"],
 ]))
slide(S, "6.4 · Dyslipidemia — Lipid Smart", "Medical and commercial rationale",
 table(["Element", "Medical rationale", "Commercial rationale"], [
   ["Physician and treatment plan", "Saudi 2022 guidelines: treatment depends on total risk, not cholesterol alone", "<b>No integrated lipid package exists in the market</b> — a segment without a direct competitor"],
   ["Secondary-cause tests (TSH, HbA1c, LFT, eGFR)", "Exclude secondary causes before treatment", "Perceived value without inflating test count"],
   ["Follow-up at 6–12 weeks", "Assess response and safety after starting a statin", "Repeat visit and loyalty"],
   ["Lp(a) and ApoB", "NHC/SHA 2025 and ESC/EAS recommendations", "In-demand ‘advanced’ product; only clear competitors are Nahdi (699, cardiac package) and Delta (820, content not visible)"],
   ["Cascade screening for FH", "FH is relatively common where consanguinity is common; early detection changes the disease course", "Brings new customers from the same family"],
 ], widths=["22%", "42%", "36%"]))

# ---- Obesity
slide(S, "6.5 · Obesity — Healthy Weight", "Healthy Weight: a medical program priced without medication",
 tiers(["OBS-B", "OBS-S", "OBS-P"]) + matrix([
   ["Physician", "Specialist", "Specialist", "Consultant", "≈25 min initial (history, weight-gaining drugs, eating, sleep, mental health); S: end-of-program review; P: 4 short follow-ups + final review incl. drug titration if prescribed"],
   ["InBody + anthropometrics", "1", "4", "7", "Weight, BMI, waist, BP, body composition — baseline then monthly"],
   ["HbA1c, lipid profile, LFT + CBC (platelets for FIB-4)", Y, Y, "×2 (HbA1c, lipids, LFT)", "MASLD assessment via FIB-4; Premium repeats at 6 months"],
   ["Creatinine/eGFR", N, Y, Y, "Baseline before pharmacotherapy"],
   ["Screening questionnaires", Y, Y, Y, "STOP-BANG (sleep apnoea), PHQ-2 (depression), eating-disorder questions"],
   ["Obesity staging and treatment options", Y, Y, Y, "Lifestyle, medication eligibility, bariatric referral (BMI ≥40 or ≥35 with comorbidity — Saudi CPG 2016)"],
   ["Dietitian", N, "45 min + 3 × 20 min", "45 min + 6 × 25 min", "Individual meal plan; 5–10% weight-loss goal"],
   ["Nursing / digital follow-up", N, Y, Y, "Measurements, behavioural support, weekly messages; exercise plan in Premium"],
   ["In-person visits", "1", "4 (combined)", "8", "OBS-S: visit 1 physician+dietitian+labs+InBody; visits 2–3 dietitian+InBody; visit 4 physician+dietitian+InBody"],
   ["Results review", "Remote", "In person", "In person", "—"],
   ["TSH", CND("If indicated"), CND("If indicated"), CND("If indicated"), "Symptoms or physician judgement"],
   ["FibroScan; home sleep test", N, CND(), CND(), "FIB-4 ≥1.3; high STOP-BANG"],
   ["GLP-1/GIP medication", N, N, N, "Separate cost (Mounjaro ≈1,261/month; Wegovy 481.45/pen)"],
 ]))
slide(S, "6.5 · Obesity — Healthy Weight", "Medical and commercial rationale",
 table(["Element", "Medical rationale", "Commercial rationale"], [
   ["Separating drug from service", "Medication is an individual clinical decision; all-inclusive pricing pushes drugs to every customer", "Transparency; avoids drug-advertising violations (SFDA/MOH); no exposure to drug price or supply risk"],
   ["FIB-4 and MASLD", "Fatty liver is very common with obesity and diabetes", "Absent from all competitors; opens FibroScan add-on"],
   ["STOP-BANG", "Sleep apnoea is common, hampers weight loss and raises BP", "Opens home sleep test add-on"],
   ["Repeated nutrition and InBody", "Behavioural adherence is the main success factor", "Visible progress raises satisfaction and retention"],
   ["Medical follow-up of pharmacotherapy", "GLP-1/GIP need dose escalation and side-effect monitoring", "What distinguishes a medical program from drug-selling platforms and aesthetic clinics"],
 ], widths=["22%", "42%", "36%"]))

# ---- CM-1, add-ons, membership
slide(S, "6.6 · Combined package", "CardioMetabolic 360 (CM-1): blood pressure + diabetes + lipids in one report",
 "<div class='grid2 g55'><div>" + table(["Service", "Included", "Details"], [
   ["Specialist consultation — 2 visits", Y, "Comprehensive assessment + in-person results review"],
   ["Nursing measurements", Y, "Standardised BP, BMI, waist"],
   ["Lipid profile, HbA1c, creatinine/eGFR, electrolytes", Y, "—"],
   ["Urine ACR + urinalysis", Y, "—"],
   ["CBC + LFT", Y, "FIB-4; baseline before treatment"],
   ["Lp(a) once in a lifetime", Y, "—"],
   ["ECG", Y, "Target group has risk factors"],
   ["Integrated report", Y, "10-year CV risk; BP, glucose, lipid and kidney classification (cardiovascular-kidney-metabolic framework); targets; follow-up pathway"],
   ["Education", Y, "—"],
   ["Post-treatment follow-up", N, "Upgrade to the relevant disease program or membership"],
   ["Echo / stress / CAC", N, "Indication-only add-ons"],
 ], cls="compact", widths=["38%", "10%", "52%"]) + "</div><div>" +
 table(["Item", "Value"], [["Target", TGT["CM-1"]], ["Price (SAR)", "799 / <b>949</b> / 1,149"], ["Validity", "30 days"],
                           ["Estimated full cost", fmt(round(FIN['CM-1']['full']))], ["Gross margin at 949", pct(FIN['CM-1']['m_mkt']) + " — highest in the portfolio"]],
       widths=["40%", "60%"]) +
 callout("<b>Rationale:</b> hypertension, diabetes, dyslipidaemia and obesity usually co-exist; assessing them together saves time and cost (one blood draw, two visits). Commercially it is the easiest package to sell to companies and the simplest for individuals.") +
 "</div></div>")

slide(S, "6.7–6.8 · Add-ons and membership", "Indication-only add-ons and the Chronic Care Membership",
 table(["Code", "Add-on", "Price (SAR)", "Indication (never sold without a documented indication)", "Market reference"], [
   ["AO-ECHO", "Echocardiography", "450", "Symptoms, murmur, LVH on ECG, resistant HTN, or consultant decision", "Echo + ECG 555 (SGH Aseer)"],
   ["AO-ETT", "Exercise stress test", "450", "Angina or exertional dyspnoea, or before high-intensity exercise in high-risk people", "Stress ECG 499 (SGH)"],
   ["AO-CAC", "CT coronary calcium score", "1,100", "Age 40–75, intermediate/borderline risk, statin decision uncertain", "From 1,380 (Lahalak)"],
   ["AO-ARR", "Aldosterone/renin ratio", "300", "Resistant HTN, hypokalaemia, early-onset HTN, adrenal incidentaloma", "No published price found"],
   ["AO-HSAT", "Home sleep apnoea test", "750", "High STOP-BANG or apnoea symptoms", "No published price found"],
   ["AO-FIBRO", "Liver elastography (FibroScan)", "450", "FIB-4 ≥1.3 in suspected MASLD", "No published price found"],
 ], cls="compact", widths=["9%", "20%", "9%", "42%", "20%"], num_cols=(2,)) +
 table(["Chronic Care Membership", "Proposed design"], [
   ["Concept", "Annual subscription for chronic patients (HTN, diabetes, dyslipidaemia or multimorbidity) built on the DM-P structure: annual comprehensive review, 3 quarterly visits, condition-specific follow-up tests, nutrition and a care coordinator"],
   ["Indicative price", "SAR 1,999 per year upfront, or SAR 179 per month × 12 (2,148); 10% off for a second family member"],
   ["Cost", "Close to DM-P (≈1,266 estimated). <b>Build a separate bill of materials per condition in the model before launch</b> — BP follow-up tests (Cr/K/ACR) and lipid tests (lipids/LFT) differ from HbA1c"],
   ["Member benefits", "15% off indicated add-ons; priority booking; pre-Ramadan assessment; annual report; automated reminders"],
   ["Regulatory condition", "Confirm how MOH classifies the subscription (package vs membership program) and define refund terms on cancellation"],
 ], cls="compact", widths=["18%", "82%"]))

# ================================================================= 7. COSTING
S = "s7"
slide(S, "7 · Cost & pricing model", "Method and assumptions",
 callout("<b>All costs in this section are placeholder assumptions</b> built to demonstrate the logic — <b>not actual costs</b> of any laboratory or centre. They are yellow, blue-font input cells in cost_pricing_model.xlsx and must be replaced with actual loaded salaries, the reference-lab (B2B) contract, consumable and device purchase prices, and the facility’s real operating costs; margins then recalculate automatically. Retail prices shown next to some items are <b>consumer selling prices, not costs</b> — included only as a plausibility check.", "warn") +
 table(["Component", "How the model calculates it"], [
   ["Staff time", "(Loaded monthly cost ÷ productive hours per month ÷ 60) × minutes in the package"],
   ["Tests & diagnostics", "Quantity × unit cost, plus a sample-draw & transport cost per draw"],
   ["Indirect operating costs", "Fixed cost per in-person visit (reception, IT, utilities, rent share); lower cost per remote visit"],
   ["<b>Full cost</b>", "Sum of the above"],
   ["Marketing + payment fees", "5% + 1.5% = 6.5% of the selling price (Params sheet)"],
   ["<b>Gross margin</b>", "(Price − full cost − 6.5% × price) ÷ price"],
   ["<b>Minimum price for 50% margin</b>", "Full cost ÷ (1 − 50% − 6.5%)"],
   ["<b>Cash margin</b>", "Margin excluding fixed staff time and fixed operating cost — the incremental profit when using spare capacity"],
 ], widths=["28%", "72%"]))

staff_rows = [[s[1].split("(")[0].replace("أخصائي طب أسرة/باطنة", "Family/internal medicine specialist (Basic & Standard)")
               .replace("استشاري طب أسرة/باطنة", "Family/internal medicine consultant (Premium)")
               .replace("أخصائي تغذية علاجية", "Clinical dietitian").replace("ممرض / مثقف سكري", "Nurse / diabetes educator").strip(" –"),
               fmt(s[2]), str(s[3]), f"{s[2]/s[3]/60:.2f}"] for s in M.STAFF]
staff_src = ["≈16.5k SAR/month salary + allowances & insurance (Naukrigulf estimate)", "≈33–40k SAR/month (Naukrigulf estimate)",
             "Assumption — no reliable published source", "Assumption"]
for r, s_ in zip(staff_rows, staff_src):
    r.append(s_)
unit_rows = [
 ["Indirect cost per in-person visit", "35", "—"], ["Indirect cost per remote visit", "10", "—"], ["Sample draw + consumables + transport", "10", "—"],
 ["CBC", "12", "—"], ["Creatinine + eGFR", "8", "—"], ["Electrolytes (Na, K)", "10", "—"], ["Urinalysis", "8", "—"], ["Urine ACR", "25", "—"],
 ["HbA1c", "22", "Retail 43.75 (from) – 55 – 99"], ["Fasting glucose", "4", "—"], ["Lipid profile", "20", "Retail 78.75 (from) – 99"],
 ["LFT", "20", "—"], ["TSH", "20", "—"], ["Uric acid", "5", "—"], ["Vitamin B12", "30", "—"],
 ["ApoB", "55", "No published Saudi price found"], ["Lp(a)", "65", "No reliable published Saudi price found"],
 ["12-lead ECG (consumables + device)", "25", "Home ECG from 500; Echo + ECG 555"], ["24-h ABPM", "90", "—"], ["Validated home BP device", "120", "—"],
 ["Retinal photography + remote reading", "60", "—"], ["Foot exam consumables", "5", "—"], ["InBody", "8", "Retail 25 (Nahdi)"], ["Education materials / app", "10", "—"],
 ["Add-ons: Echo / ETT / CAC / ARR / HSAT / FibroScan", "200 / 250 / 700 / 150 / 350 / 250", "Echo+ECG 555; Stress 499; CAC from 1,380"],
]
slide(S, "7 · Cost & pricing model", "Staff and unit-cost assumptions (placeholders)",
 "<div class='grid2 g37'><div>" +
 table(["Staff", "Loaded cost / month", "Productive h / month", "SAR / min", "Basis"], staff_rows, cls="compact",
       widths=["30%", "15%", "14%", "11%", "30%"], num_cols=(1, 2, 3)) +
 "<div class='note'>Consumer reference prices (selling prices, not costs): family-medicine consultant consultation in Riyadh SAR 250–300, lowest observed 55–100 (" +
 link("https://saudi.vezeeta.com/en/doctor/family-medicine/al-riyadh", "Vezeeta") + "); tele-consultation SAR 29 and tele-dietitian SAR 99 (Valeo).</div></div><div>" +
 table(["Unit", "Assumed cost (SAR)", "Consumer reference (not a cost)"], unit_rows, cls="tiny",
       widths=["44%", "22%", "34%"], num_cols=(1,)) + "</div></div>")

slide(S, "7 · Cost & pricing model", "Estimated cost structure of each package",
 chart_costs() +
 "<div class='note'>Physician time is the largest cost item in most packages. Values in the table on the next page; all inputs are placeholders to be replaced in the Excel model.</div>")

crows = []
for p in M.PACKAGES:
    f = FIN[p[0]]
    b = f["b"]
    crows.append([f"<b>{p[0]}</b>", fmt(round(b['phys'])), fmt(round(b['labs'])), fmt(round(b['diag'])), fmt(round(b['care'])),
                  fmt(round(b['ovh'])), f"<b>{fmt(round(f['full']))}</b>", fmt(round(f['mkt'] * FEES)), fmt(f['mkt']), f"<b>{pct(f['m_mkt'])}</b>"])
slide(S, "7 · Cost & pricing model", "Financial table per package (market-average price)",
 table(["Package", "Physician", "Laboratory (incl. draw)", "Diagnostics", "Nursing, dietitian, education", "Indirect operating",
        "Full cost", "Marketing + payment (6.5%)", "Suggested price", "Gross margin"], crows, cls="compact",
       widths=["9%", "9%", "11%", "9%", "12%", "10%", "9%", "11%", "10%", "10%"], num_cols=tuple(range(1, 10))) +
 "<div class='note'>SAR, estimated. Diagnostics = ECG, ABPM, retinal photo, foot exam, InBody, devices. Follow-up visits are included in the physician, nursing and indirect columns. Detailed quantities per item are in the BOM sheet.</div>")

srows = []
for p in M.PACKAGES:
    f = FIN[p[0]]
    srows.append([f"<b>{p[0]}</b>", fmt(round(f['full'])), f"{fmt(f['comp'])} / {pct(f['m_comp'])}", f"{fmt(f['mkt'])} / <b>{pct(f['m_mkt'])}</b>",
                  f"{fmt(f['prem'])} / {pct(f['m_prem'])}", fmt(round(f['minp'])), pct(f['cash']), pct(f['opt'])])
slide(S, "7 · Cost & pricing model", "Three price scenarios and sensitivity",
 table(["Package", "Full cost", "Competitive (price / margin)", "Market average (price / margin)", "Premium (price / margin)",
        "Min. price for 50%", "Cash margin (market)", "Margin after optimisation*"], srows, cls="compact",
       widths=["9%", "9%", "15%", "16%", "14%", "12%", "12%", "13%"], num_cols=(1, 5, 6, 7)) +
 "<div class='note'>* Margin at market price if lab costs fall 25% (B2B volume negotiation) and indirect cost per in-person visit falls from 35 to 25 SAR: +6 to +9 points.</div>")

slide(S, "7 · Cost & pricing model", "Interpreting the results",
 "<div class='grid2'><div>" + ul([
   "<b>The competitive scenario does not suit Premium tiers</b> (9–19% margin). Use competitive prices for Basic tiers as acquisition tools.",
   "<b>Market-average pricing is recommended for launch:</b> 23–48% full-cost margin; 61–85% cash margin.",
   "<b>50% full-cost margin</b> is reached in the Premium scenario for DM-B, DM-S, OBS-S, OBS-P and CM-1. Elsewhere it requires (a) lower costs — B2B contract, nurse-led follow-up, remote results review, group education — or (b) accepting a lower package margin in exchange for downstream revenue (add-ons, specialist consultations, membership renewals, pharmacy).",
 ]) + "</div><div>" + ul([
   "<b>Most profitable:</b> CM-1, OBS-S, DM-S and DM-B. <b>Weakest:</b> LIP-P and HTN-P (consultant time, ApoB/Lp(a), ABPM and the home device) — sell at the Premium price or replace the consultant with a specialist and reserve the consultant for complex cases.",
   "<b>Sensitivity:</b> physician time is the largest cost line; every extra 5 consultant minutes ≈ SAR 23.",
   "<b>Most uncertain inputs:</b> Lp(a) and ApoB (≈SAR 120 together in the current assumption) — <b>obtain actual quotes</b>.",
 ]) + "</div></div>")

addon_rows = []
for a in M.ADDONS:
    c = ITEM[a[1]][4]
    addon_rows.append([a[2], fmt(a[3]), fmt(c), pct(margin(a[3], c))])
oc = 6 * 1261.40
slide(S, "7 · Cost & pricing model", "Add-on margins and the obesity customer’s total cost",
 "<div class='grid2'><div>" + table(["Add-on", "Suggested price", "Assumed cost", "Gross margin (after 6.5%)"], addon_rows,
                                     widths=["40%", "20%", "18%", "22%"], num_cols=(1, 2, 3)) + "</div><div>" +
 table(["Item", "6-month program, no drug", "6-month program + Mounjaro"], [
   ["Program price (OBS-P, market)", "2,699", "2,699"],
   ["Medication (6 pens × 1,261.40)", "—", f"≈ {fmt(round(oc))}"],
   ["<b>Total paid by customer (pre-VAT)</b>", "<b>2,699</b>", f"<b>≈ {fmt(round(oc + 2699))}</b>"],
 ], widths=["44%", "28%", "28%"], num_cols=(1, 2)) +
 callout(f"Medication is ≈{pct(oc/(oc+2699))} of customer spend. Separating it (1) protects the facility from drug price and supply volatility, (2) complies with prescription-drug advertising limits, and (3) enables fair comparison with ‘drug-included’ bundles (Valeo 1,500 / 3 months; aesthetic clinic 2,700).") +
 "</div></div>")

slide(S, "7 · Cost & pricing model", "How to use the fillable Excel model",
 "<div class='steps'>" + "".join(f"<div class='step'><div class='n'>{n}</div><div>{t}</div></div>" for n, t in [
   ("1", "Open <b>cost_pricing_model.xlsx</b> → README sheet for the colour legend: <b>yellow with blue font</b> = input to edit; black = formula; green = link from another sheet."),
   ("2", "<b>Staff:</b> enter actual loaded monthly cost and productive hours per role; cost per minute recalculates."),
   ("3", "<b>Inputs:</b> enter the actual reference-lab purchase price per test and actual operating costs."),
   ("4", "<b>BOM:</b> adjust quantities per package (minutes, visits, tests) or add rows for a new package such as the Chronic Care Membership."),
   ("5", "<b>Params:</b> marketing %, payment fee % and target margin."),
   ("6", "<b>Pricing:</b> edit the three prices per package; margins and minimum price for target update automatically."),
   ("7", "<b>Competitors:</b> update prices after mystery shopping; the <b>Benchmarks</b> sheet (min, median, mean, max by category and model) updates automatically."),
 ]) + "</div>")

# ================================================================= 8. MEDICAL & REGULATORY
S = "s8"
slide(S, "8 · Medical & regulatory", "Clinical guidelines used in package design",
 table(["Disease", "Saudi guidelines", "International", "Key design points"], [
   ["Hypertension", link("https://www.j-saudi-heart.com/jsha/vol35/iss1/3", "NHC/SHA 2023 HTN guidelines") + "; " +
    link("https://shms.wildapricot.org/resources/Guidelines/Saudi%20Hypertension%20Guideline%202018.pdf/", "SHMS 2018") + "; " +
    link("https://www.pha.gov.sa/ar-sa/EvidenceAndProcedures/Documents/Saudi%20HTN%20HP%20P%20guideline%20v1%20(1).pdf", "PHA prevention guideline") + "; " +
    link("https://extranet.who.int/ncdccs/Data/SAU_NCD_CMR_CPG_Book_2021.pdf", "MOH PHC cardiometabolic 2021"),
    "ESC 2024 Hypertension; WHO HEARTS", "Out-of-office confirmation (HBPM/ABPM); core tests (Cr/eGFR, K, ACR, lipids, HbA1c, ECG); follow-up to target"],
   ["Diabetes", link("https://www.moh.gov.sa/Ministry/MediaCenter/Publications/Documents/Saudi-Diabetes-Clinical-Practice-Guidelines.pdf", "Saudi Diabetes CPG 2021 (SNDC)") + "; " +
    link("https://www.pha.gov.sa/ar-sa/EvidenceAndProcedures/Documents/Saudi%20Health%20Promotion%20and%20Prevention%20Guideline%20for%20Diabetes%20Mellitus%20-%20v1.pdf", "PHA diabetes prevention") + "; " +
    link("https://www.moh.gov.sa/en/HealthAwareness/EducationalContent/Diseases/diabetic/Pages/Periodic-Check-Ups-for-Diabetic-Patients.aspx", "MOH periodic check-ups page"),
    "ADA Standards of Care (latest annual edition)", "HbA1c every 3–6 months; annual ACR, eGFR, lipids, retina and feet; B12 with metformin; DSMES and nutrition"],
   ["Cardiovascular risk", link("https://pmc.ncbi.nlm.nih.gov/articles/PMC12971116/", "NHC/SHA 2025 CVD prevention & risk assessment") + "; " +
    link("https://www.j-saudi-heart.com/jsha/vol37/iss3/10", "SHA 2025 hs-cTn statement (abstract only)"),
    "ESC 2021 prevention (SCORE2); ACC/AHA 2019 primary prevention; USPSTF (ECG/stress 2018, statins, lipids)", "Risk first; Lp(a) once; CAC for intermediate risk; no routine ECG/stress/Echo in low-risk people"],
   ["Dyslipidemia", link("https://pmc.ncbi.nlm.nih.gov/articles/PMC10249637", "2022 Saudi dyslipidemia guidelines (Heart Views 2023)"),
    "ESC/EAS 2019; EAS Lp(a) consensus 2022", "LDL targets by risk; secondary causes; lipids + LFT after statin start; FH"],
   ["Obesity", link("https://pmc.ncbi.nlm.nih.gov/articles/PMC5221364", "Saudi CPG for adult overweight & obesity 2016 (MOH + McMaster, GRADE)") + "; " +
    link("https://extranet.who.int/ncdccs/Data/SAU_D1bic_S23_SAUDI%20GUIDELINE%20ON%20THE%20PREVENTION%20AND%20MANAGEMENT%20OF%20OVERWEIGHT%20AND%20OBESITY%20(1).pdf", "Saudi prevention & management guideline"),
    "WHO; AACE/Endocrine Society; AASLD/EASL (MASLD, FIB-4)", "Complication assessment (diabetes, lipids, liver, sleep); multi-visit behavioural programs; surgery at BMI ≥40 or ≥35 with comorbidity"],
 ], cls="compact", widths=["12%", "38%", "22%", "28%"]) +
 "<div class='note'>The Saudi obesity CPG (2016) predates modern GLP-1/GIP weight-loss drugs; prescribe per SFDA-approved labels and the latest international guidance, and review periodically.</div>")

slide(S, "8 · Medical & regulatory", "Screening vs follow-up, and which tests are routine",
 table(["Type", "Purpose", "Packages", "Not sold to"], [
   ["<b>Screening / Discover</b>", "Detect disease or risk in asymptomatic, undiagnosed people", "CVR-B, CVR-S, CM-1, OBS-B, LIP-B", "Known cardiac patients (refer to cardiology)"],
   ["<b>Confirmation / diagnosis</b>", "Confirm a diagnosis after an abnormal reading or result (e.g., from Taakkad)", "HTN-S (HBPM), HTN-P (ABPM), LIP-S", "—"],
   ["<b>Follow-up / Control</b>", "Control a diagnosed disease and prevent complications", "DM-B, DM-S, DM-P, HTN-S/P, LIP-S/P, OBS-S/P, membership", "Healthy people without a diagnosis (direct to screening)"],
 ], widths=["18%", "34%", "28%", "20%"]) +
 table(["Routine in packages (recommended for the target group)", "Indication-only (add-on on physician decision)", "Not recommended and not sold"], [[
   "Standardised BP, BMI, waist; lipid profile; HbA1c; Cr/eGFR; electrolytes (HTN); ACR (HTN, diabetes); urinalysis (HTN); LFT (diabetes, obesity, lipids); B12 (metformin); retina and feet (diabetes); Lp(a) once; ECG (HTN, diabetes, risk factors)",
   "Echo, ETT, CAC, aldosterone/renin, home sleep test, FibroScan; TSH (symptoms); ApoB outside LIP-P/CVR-P; CK (muscle symptoms); C-peptide (suspected type 1)",
   "Troponin, CK-MB, LDH, BNP as screening; routine hs-CRP; insulin/HOMA-IR to diagnose diabetes; CIMT; ECG or stress test in low-risk people",
 ]], widths=["40%", "32%", "28%"]))

slide(S, "8 · Medical & regulatory", "Special populations",
 table(["Population", "Required adjustments"], [
   ["<b>Pregnant women and those planning pregnancy</b>", "Obesity and lipid packages are not sold in pregnancy. Statins, GLP-1/GIP and ACEi/ARB are <b>contraindicated</b>. Gestational hypertension/diabetes follow a separate obstetric pathway (GDM screening at 24–28 weeks). After GDM: postpartum HbA1c or OGTT then periodically — an opportunity for a dedicated package. Pregnancy question mandatory on intake."],
   ["<b>Chronic kidney disease</b>", "eGFR &lt;60 or raised ACR = high risk directly; adjust metformin and other doses; refer to nephrology if eGFR &lt;30, rapid decline or ACR &gt;300 mg/g; generic risk calculators not used."],
   ["<b>Older adults (≥75 or frail)</b>", "Less strict HbA1c and BP targets (avoid hypoglycaemia and falls); medication review and deprescribing; SCORE2-OP for ≥70; transport or home sampling when needed."],
   ["<b>Adolescents (&lt;18)</b>", "<b>Adult packages are not sold to them.</b> Adolescent obesity programs require paediatrics, guardian consent and BMI percentiles. FH screening of children of affected parents is part of LIP-P cascade screening."],
   ["<b>Ramadan fasting</b>", "Pre-Ramadan assessment 6–8 weeks ahead: diabetes fasting-risk stratification (IDF-DAR), medication timing and dose adjustment, education on hypoglycaemia and dehydration. Included in DM-P; marketed seasonally with DM-S."],
   ["<b>Known cardiac patients</b>", "<b>Not sold ‘risk assessment’ packages</b> — they are very high risk by definition; refer to cardiology or secondary prevention."],
   ["<b>Women with prior GDM, PCOS or early menopause</b>", "Risk-enhancing conditions considered in risk classification."],
   ["<b>Smokers</b>", "Smoking-cessation program embedded in CVR-P; referral to MOH smoking-cessation clinics."],
 ], widths=["24%", "76%"]))

slide(S, "8 · Medical & regulatory", "Clinical governance and quality",
 "<div class='steps'>" + "".join(f"<div class='step'><div class='n'>{n}</div><div>{t}</div></div>" for n, t in [
   ("1", "<b>Written protocol for every package</b>, approved by the medical director and updated annually with ADA, ESC and Saudi guideline updates."),
   ("2", "<b>Critical-result notification within hours</b> — e.g., K &gt;6, HbA1c &gt;10% with symptoms, abnormal ECG, BP ≥180/110."),
   ("3", "<b>Documented referral pathways</b> to cardiology, endocrinology, nephrology, ophthalmology and obstetrics, with service-level agreements for appointment times."),
   ("4", "<b>Clinical quality indicators</b> published internally: % at BP target, % at HbA1c target, % at LDL target, % completing eye and foot exams, and % of add-ons with a documented indication (overuse audit)."),
   ("5", "<b>Informed-consent form</b> stating package limits and exclusions — especially that medication is excluded."),
   ("6", "<b>Licensed laboratory</b> (preferably CBAHI-accredited) with quality certificates for advanced tests (Lp(a), ApoB)."),
 ]) + "</div>")

REG = [
 ["Licensing & scope", "Each service must fall within the facility licence (family medicine, lab, nutrition, etc.)", link("https://www.moh.gov.sa/eServices/Licences/Documents/10.pdf", "MOH Annex 10"), "Review licence before listing each service, especially ABPM, retinal photography, InBody and home visits", "Confirmed (official source)"],
 ["Price approval & publication", "Service prices must be MOH-approved, clearly displayed and published online", link("https://www.alwatan.com.sa/article/1107593", "Al Watan") + "; " + link("https://saudigazette.com.sa/article/621072/SAUDI-ARABIA/Medical-institutions-are-obligated-to-publish-prices-online", "Saudi Gazette"), "Submit package price list for approval before launch and publish on the website", "Confirmed (press reports of official direction)"],
 ["Discounts & promotions", "Prior approval from the health licensing department; valid licence; no quality reduction; display approval number. Older reports cite a 60-day maximum per offer and 3 approvals per year", link("https://www.moh.gov.sa/eServices/Licences/Documents/10.pdf", "Annex 10") + "; " + link("https://ajel.sa/local/health-official-6-requirements-to-reduce-the-price-of-services-in-health-facilities", "Ajel"), "File an annual promotions calendar in advance; never write ‘free’ or ‘discount’ without approval", "Prior approval confirmed; <b>60-day limit and 3 approvals/year need verification</b>"],
 ["Health advertising content", "Health institutions may advertise only per executive regulations; no misleading claims; severe penalties", link("https://spa.gov.sa/en/N2261208", "SPA, Feb 2025"), "Legal and medical review of every ad; no outcome promises (“lose 10 kg guaranteed”)", "<b>Penalty attribution (up to SAR 10M, prison, closure) needs verification</b>"],
 ["Practitioner self-advertising", "Practitioners may not advertise themselves (Art. 10, Law of Practicing Healthcare Professions)", "Law of Practicing Healthcare Professions", "Advertise under the facility name, not the individual physician; review influencer content", "Review current legal text"],
]
REG2 = [
 ["Medicine advertising", "Prescription drugs (incl. GLP-1/GIP) are not advertised to the public; influencer promotion of products needs SFDA approval (≈SAR 14,000 per ad per CMS guide); MOH enforcement campaign on weight-loss promotion (Mar 2026)", link("https://cms.law/en/int/expert-guides/cms-expert-guide-to-advertising-of-medicines-and-medical-devices/saudi-arabia", "CMS guide") + "; " + link("https://www.moh.gov.sa/en/Ministry/MediaCenter/News/Pages/news-2026-03-30-001.aspx", "MOH 2026-03-30"), "<b>Never name Mounjaro, Wegovy or Saxenda in ads</b>; advertise a ‘medical weight-management program’ only", "Confirmed in principle; SFDA fee needs verification"],
 ["Personal Data Protection Law (PDPL)", "Health data is sensitive; direct marketing requires explicit opt-in and an opt-out; SDAIA enforces against unsolicited marketing messages", link("https://iapp.org/news/a/saudi-arabia-s-data-protection-authority-steps-up-enforcement", "IAPP") + "; " + link("https://resourcehub.bakermckenzie.com/en/resources/global-data-and-cyber-handbook/emea/saudi-arabia/topics/cookies-online-tracking-and-direct-marketing", "Baker McKenzie"), "Separate consent for clinical reminders and for marketing offers; corporate reports aggregated and anonymised only", "Confirmed"],
 ["VAT", "State bears VAT for citizens on private healthcare; 15% for non-Saudis", link("https://zatca.gov.sa/en/HelpCenter/guidelines/Documents/Guideline-For-the-Healthcare-Sector-under-VAT-Provisions.pdf", "ZATCA"), "Show prices before and after VAT; configure billing by nationality", "Confirmed"],
 ["Telehealth", "Remote results reviews fall under MOH virtual-care requirements", "Not reviewed in this study", "Verify platform, licensing and documentation requirements", "<b>Needs verification</b>"],
 ["Home sample collection", "May require a home-care licence or contracting a licensed provider", "Not reviewed in this study", "Contract a licensed provider (e.g., labs offering home collection)", "<b>Needs verification</b>"],
 ["Refund & cancellation", "Multi-visit programs and subscriptions need clear terms", "Not reviewed in this study", "Written terms signed at purchase (pro-rata refund of unused visits)", "<b>Needs legal review</b>"],
]
for t, rr in [("Saudi regulatory requirements (1/2)", REG), ("Saudi regulatory requirements (2/2)", REG2)]:
    slide(S, "8 · Medical & regulatory", t, table(["Topic", "Requirement", "Source", "Action", "Verification status"], rr, cls="compact",
                                                   widths=["13%", "31%", "17%", "23%", "16%"]))

# ================================================================= 9. MARKETING
S = "s9"
slide(S, "9 · Marketing strategy", "Brand architecture and package names",
 table(["Line", "English name", "Arabic name", "Proposed tagline"], [
   ["Hypertension", "BP Control", "<span dir='rtl'>ضغطك تحت السيطرة</span>", "“We confirm your blood pressure — in the clinic and at home”"],
   ["Diabetes", "Diabetes Care+", "<span dir='rtl'>سكّرك بأمان</span>", "“Follow-up every 3 months — and your eyes, feet and kidneys kept safe”"],
   ["Cardiovascular", "HeartSafe", "<span dir='rtl'>قلبك أمانة</span>", "“Know your risk number — before the disease knows you”"],
   ["Lipids", "Lipid Smart", "<span dir='rtl'>كوليسترولك تحت المراقبة</span>", "“Not just a number — a plan, a target and follow-up”"],
   ["Obesity", "Healthy Weight", "<span dir='rtl'>وزنك صحتك</span>", "“A medical program — not a temporary diet”"],
   ["Combined", "CardioMetabolic 360", "<span dir='rtl'>الفحص القلبي الأيضي الشامل</span>", "“Blood pressure, sugar, cholesterol and kidneys — in one report”"],
   ["Membership", "Chronic Care Membership", "<span dir='rtl'>عضوية الرعاية المزمنة</span>", "“Your doctor with you all year”"],
 ], widths=["14%", "20%", "24%", "42%"]) +
 callout("<b>Unifying message:</b> “We test only what you need — and follow up with you until you reach your target.” This differentiates directly from labs selling by test count (13, 15, 21 tests) and from heart packages loaded with Echo and stress tests."))

slide(S, "9 · Marketing strategy", "Target segments",
 table(["Segment", "Need", "Lead package", "Channel"], [
   ["Employees 35–55 (especially men), undiagnosed", "“Am I at risk?”", "CVR-B, CM-1", "Corporate offers; Google search (‘heart check’, ‘comprehensive check-up’); Snapchat and X"],
   ["Diagnosed diabetics", "Better control, fewer complications, safe fasting", "DM-S, DM-P, membership", "Internal family-medicine referral; WhatsApp Business; Ramadan campaign"],
   ["Hypertensives", "Diagnosis confirmation and treatment adjustment", "HTN-S, HTN-P", "Partner pharmacies (BP checks); post-Taakkad"],
   ["High cholesterol or premature family history", "“Do I need medication?”", "LIP-S, LIP-P", "Google search; lab referrals; Lp(a) awareness content"],
   ["Overweight/obesity (especially women 25–45)", "Safe, medically supervised weight loss", "OBS-B, OBS-S, OBS-P", "Instagram and TikTok (educational, no drug names); dietitians"],
   ["Older adults and their children", "Organised follow-up and easy access", "Membership + home sampling", "Adult children as buyers; WhatsApp; family discount"],
   ["Companies (HR)", "Lower absenteeism and insurance cost", "Group CM-1; employee chronic-care program", "Direct B2B sales; insurance brokers"],
   ["Taakkad graduates", "Abnormal result needs confirmation and follow-up", "HTN-S, LIP-S, DM-S", "Google search (‘Taakkad result’, ‘high HbA1c’); explanatory content"],
 ], widths=["26%", "24%", "18%", "32%"]))

slide(S, "9 · Marketing strategy", "Channels, program models and payment options",
 "<div class='grid2'><div>" + ul([
   "<b>Paid search & SEO:</b> clear package pages with content and price (also a price-publication requirement); educational articles — “When do you need an Echo?”, “What is Lp(a)?”, “Ready to fast in Ramadan with diabetes?”",
   "<b>Booking platforms:</b> Vezeeta, Tabib Group, Lahalak — costly, but speed early reach.",
   "<b>WhatsApp Business:</b> booking, results and reports (with consent), reminders.",
   "<b>Internal referral:</b> every chronic patient seen in family/internal medicine is offered the relevant program.",
   "<b>Partnerships:</b> nearby pharmacies (BP and InBody → referral); labs (“High result? Book a medical review”); gyms (weight programs).",
   "<b>Corporate sales (B2B)</b> and <b>social media</b> (Snapchat, X, Instagram, TikTok) — educational content by facility physicians under the facility name, within practitioner and drug-advertising limits.",
 ]) + "</div><div>" + table(["Model", "Strengths", "Weaknesses", "Recommendation"], [
   ["One-off package", "Easy to sell and understand", "No loyalty or recurring revenue", "Entry product (Basic tiers, CM-1)"],
   ["Fixed-term program (3 or 6 months)", "Tangible result and commitment", "Needs scheduling and coordination", "Obesity, BP and lipids (S/P)"],
   ["Annual membership (upfront or monthly)", "Recurring revenue, loyalty, capacity planning", "Needs strong reminders and clear cancellation terms", "Diabetes and multimorbidity; target 25% conversion of DM-S patients"],
 ], cls="compact", widths=["24%", "24%", "24%", "28%"]) +
 callout("<b>Payment options:</b> upfront with discount; facility instalments (SAR 179/month for the membership); or licensed buy-now-pay-later services — verify suitability and regulatory terms for healthcare first.") +
 "</div></div>")

slide(S, "9 · Marketing strategy", "Corporate offers and the combined cardiovascular package",
 table(["Offer", "Content", "Indicative pricing", "Note"], [
   ["<b>CardioMetabolic screening day</b> at the workplace", "CM-1 or CVR-B for all employees (on-site sampling and measurements); results review remotely or in clinic", "Volume tiers: 50–199 employees at the competitive price (CVR-B 299; CM-1 799); ≥200 negotiated with a ≥25% margin floor", "Company receives an aggregated, anonymised report only (PDPL)"],
   ["<b>Employee chronic-care program</b>", "Annual membership for employees with diabetes or hypertension", "Membership price with 10–15% discount", "Designed to complement, not duplicate, insurance cover"],
   ["<b>Corporate weight program</b>", "Group OBS-S with an inter-department health challenge", "Group discount", "Medication excluded"],
 ], widths=["20%", "32%", "28%", "20%"]) +
 "<div class='grid2'>" +
 callout("<b>CM-1 positioning:</b> “one check instead of three” — an evidence-based alternative to generic comprehensive check-ups (SAR 700–1,799 in the market).") +
 callout(f"<b>Follow-on path:</b> after CM-1, offer a 15% upgrade discount within 30 days to the relevant program (HTN-S, DM-P, LIP-S) or the membership. CM-1 has the highest margin ({pct(FIN['CM-1']['m_mkt'])} at SAR 949), so it anchors corporate and seasonal campaigns.") +
 "</div>")

slide(S, "9 · Marketing strategy", "Reminder and recall system",
 table(["Event", "Timing", "Channel", "Content", "Consent"], [
   ["Booking confirmation & preparation", "At booking and 24 h before", "SMS / WhatsApp", "8–10 h fasting for lipids/glucose when needed; bring medications", "Service"],
   ["Results ready", "On medical sign-off", "App / WhatsApp", "Secure report link and review appointment", "Service"],
   ["Nurse visit / HBPM readings", "Day 7 and 14", "WhatsApp", "Reminder to send readings", "Service"],
   ["Physician follow-up (BP, lipids)", "Weeks 4–6 or 6–12", "Call / WhatsApp", "Book follow-up and post-treatment tests", "Service"],
   ["Quarterly HbA1c", "Every 3 months", "WhatsApp / call", "Book DM-B", "Service"],
   ["Annual review (eyes, feet, kidneys)", "Month 11", "WhatsApp / call", "Book DM-S", "Service"],
   ["Pre-Ramadan assessment", "6–8 weeks before Ramadan", "WhatsApp / SMS", "Invitation to fasting assessment", "<b>Marketing (opt-in)</b> for non-members"],
   ["Membership renewal", "30 days before expiry", "WhatsApp / call", "Annual summary and renewal", "Service (members)"],
   ["Seasonal offers", "Per calendar", "SMS / e-mail", "Approved offer with approval number", "<b>Marketing (opt-in)</b>"],
   ["CV risk re-assessment", "Every 3–5 years if low risk; yearly otherwise", "SMS", "Invitation to CVR-B or CM-1", "<b>Marketing (opt-in)</b>"],
 ], cls="compact", widths=["22%", "18%", "13%", "30%", "17%"]) +
 "<div class='note'>Technical requirements: EMR field ‘next due date’ per patient; coordinator dashboard; two separate consents (service vs marketing).</div>")

slide(S, "9 · Marketing strategy", "Seasonal campaign calendar (2027) and KPIs",
 "<div class='grid2 g55'><div>" + table(["Season", "Date (approx.)", "Campaign", "Packages"], [
   ["<b>Ramadan 1448 readiness</b>", "Ramadan ≈ 8 Feb 2027; campaign from mid-Dec 2026", "“Safe fasting with diabetes and BP”", "DM-S, DM-B, HTN-S"],
   ["Founding Day", "22 Feb", "Family offer (needs approval)", "CM-1"],
   ["World Obesity Day", "4 Mar", "“Healthy Weight”", "OBS-B, OBS-S"],
   ["World Kidney Day", "2nd Thursday of March (11 Mar 2027)", "“Check your kidneys: ACR”", "DM-S, HTN-B"],
   ["World Hypertension Day", "17 May", "“Know your number”", "HTN-B, HTN-S"],
   ["Back from summer", "Aug–Sep", "Employee screening", "Corporate CM-1"],
   ["Saudi National Day", "23 Sep", "National offer (needs approval)", "CVR-S"],
   ["World Heart Day", "29 Sep", "“HeartSafe — know your risk”", "CVR-B, CVR-S, LIP-S"],
   ["World Diabetes Day", "14 Nov", "“Diabetes Care+” + membership launch", "DM-P, membership"],
 ], cls="compact", widths=["24%", "28%", "28%", "20%"]) + "</div><div>" +
 table(["Area", "KPI", "Year-1 indicative target"], [
   ["Sales", "Packages sold per month per line", "Set by capacity"],
   ["Conversion", "Basic → Standard/Premium/membership", "≥20%"],
   ["Retention", "Attendance at scheduled follow-ups", "≥75%"],
   ["Retention", "Annual membership renewal", "≥60%"],
   ["Clinical", "% at BP / HbA1c / LDL target at 6 months", "Baseline, then improve"],
   ["Clinical", "Add-ons with documented indication", "100% (audit)"],
   ["Financial", "Actual gross margin vs model", "Within ±5 points"],
   ["Marketing", "Customer acquisition cost vs 5% of price", "≤ assumption"],
   ["Satisfaction", "NPS", "≥50"],
 ], cls="compact", widths=["22%", "50%", "28%"]) + "</div></div>")

# ================================================================= 10. ROADMAP
S = "s10"
RM = [
 ["<b>Days 1–30</b><br>Validate & prepare", "Market validation", "Mystery-shop the top 15 Riyadh competitors (Appendix B); confirm conflicting prices", "Updated Competitors and Benchmarks sheets", "Marketing"],
 ["", "Costs", "Request B2B quotes from ≥2 reference labs (especially Lp(a), ApoB, ACR); enter actual salaries", "Cost model with actual inputs; final price decision", "Finance"],
 ["", "Clinical", "Write package protocols and referral pathways; adopt the risk calculator; report templates", "Protocols approved by the medical director", "Medical director"],
 ["", "Regulatory", "Licence-scope review; submit prices for approval; file the ‘Ready for Ramadan’ offer; check telehealth and home-collection requirements", "MOH approvals", "Regulatory & legal"],
 ["", "Operations", "ABPM devices, retinal camera (or remote-reading contract), InBody; train nurses on HBPM and foot exams", "Equipment and staff ready", "Operations"],
 ["<b>Days 31–60</b><br>First launch", "Wave 1", "Launch CVR-B/S, CM-1, LIP-B/S, DM-S/DM-B (with Ramadan campaign) in one Riyadh branch", "Soft launch", "Operations & marketing"],
 ["", "Marketing", "Package pages with prices; paid search; ‘safe fasting’ content; WhatsApp activation", "Live Ramadan campaign", "Marketing"],
 ["", "Systems", "EMR due-date fields; reminder templates; two consent forms (service and marketing)", "Working recall system", "IT"],
 ["", "B2B", "Pitch CM-1 to 10 target companies", "2–3 pilot contracts", "Sales"],
 ["<b>Days 61–90</b><br>Scale", "Wave 2", "Launch HTN-S/P, OBS-B/S/P (no drug), LIP-P, DM-P and the annual membership", "Full portfolio", "Operations"],
 ["", "Marketing", "World Obesity Day (4 Mar) and World Kidney Day (11 Mar) campaigns", "Scheduled, approved campaigns", "Marketing"],
 ["", "Review", "60-day review: sales, conversion, actual vs model margins, satisfaction, quality indicators", "Review report; price/content adjustments", "Management"],
 ["", "Geographic expansion", "Assess roll-out to Jeddah, then Dammam/Khobar, based on Riyadh results", "Expansion plan", "Management"],
]
slide(S, "10 · Implementation roadmap", "30-60-90 day roadmap",
 table(["Period", "Workstream", "Activities", "Deliverable", "Owner"], RM, cls="compact roadmap",
       widths=["12%", "13%", "43%", "20%", "12%"]) +
 "<div class='note'>Day 1 = 4 Dec 2026; day 30 ≈ 3 Jan 2027; day 60 ≈ 2 Feb 2027; day 90 ≈ 4 Mar 2027 (World Obesity Day).</div>")

# ================================================================= APPENDIX A — competitor database
S = "sA"
def comp_rows(cat):
    out = []
    for r in ROWS_ALL:
        if r[1] != cat:
            continue
        e = EN[r[0]]
        price = fmt(r[6]) if isinstance(r[6], (int, float)) else f"<span class='np'>{NP}</span>"
        out.append([f"<b>{r[0]}</b>", E(e[0]), E(e[1]), E(e[2]), price, fmt(r[7]) if r[7] else "—", E(e[3]), E(e[4]),
                    E(e[5]), E(e[6]), r[19], EVID_EN[r[18]], link(r[17], "link")])
    return out

def chunks(rows, budget=2500):
    cur, size, res = [], 0, []
    for r in rows:
        s = max(len(r[7]), 60) + max(len(r[9]), 40) + len(r[3]) + len(r[6]) + len(r[8])
        if cur and size + s > budget:
            res.append(cur)
            cur, size = [], 0
        cur.append(r)
        size += s
    if cur:
        res.append(cur)
    return res

HDR = ["ID", "Provider", "City", "Package", "Price (SAR)", "Before discount", "Physician (visits – specialty)", "Tests & diagnostics",
       "Follow-up / review / education", "Validity & notes", "Model", "Evid.", "Link"]
WID = ["5%", "10%", "7%", "11%", "6.5%", "5.5%", "9%", "15%", "9%", "11.5%", "4%", "3%", "3.5%"]
for cat in ["HTN", "DM", "CVR", "LIP", "OBS", "GEN"]:
    parts = chunks(comp_rows(cat))
    for i, part in enumerate(parts):
        suffix = f" ({i+1}/{len(parts)})" if len(parts) > 1 else ""
        slide(S, "Appendix A · Competitor database", f"{CAT_EN[cat]}{suffix}",
              table(HDR, part, cls="db", widths=WID, num_cols=(4, 5)) +
              "<div class='note'>All prices accessed 2026-12-04 from search-indexed copies of the linked pages; verify before use. Evidence: A official page · B marketplace/landing page · C outdated/conflicting (excluded from statistics). Models: INT integrated · LAB lab only · PROG program · DIG digital · SVC single service.</div>")

# ================================================================= APPENDIX B, C, D
S = "sB"
slide(S, "Appendix B", "Mystery-shopping checklist (Riyadh priority)",
 table(["#", "Provider", "What to confirm"], [
   ["1", "Dr. Sulaiman Al Habib Medical Group", "Executive and cardiac package prices and contents"],
   ["2", "King Faisal Specialist Hospital & Research Centre", "Cardiac check-up package price and contents"],
   ["3", "Mouwasat", "Cardiac & Metabolic Health price"],
   ["4", "Almoosa (Al Ahsa / Khobar)", "Comprehensive Screening Program price"],
   ["5", "Dallah Clinics", "Cardiac Protection Package price and contents"],
   ["6", "Dallah Al Nakheel", "Correct mapping of 960 / 1,300 / 1,800 to packages"],
   ["7", "Saudi German Hospital Riyadh", "Current hypertension package price (page outdated: 1,799)"],
   ["8", "Delta", "Contents of Advanced Lipid (820) and Blood Pressure Package (555); correct lipid profile price (99 or 220)"],
   ["9", "Al Borg", "The 21 tests in the cardiac package and current prices"],
   ["10", "Nahdi Care", "Continuation and duration of offers (333, 699, 299)"],
   ["11", "Rahah", "Hypertension follow-up package price"],
   ["12", "Aoun Care", "Heart package (9 tests) price"],
   ["13", "Riyadh imaging centres", "<b>CT calcium score price</b> (none published in Riyadh)"],
   ["14", "2–3 reference laboratories", "<b>Lp(a) and ApoB</b> retail and B2B prices"],
   ["15", "‘Taakkad’", "Is it really free? Contents of the three packages? Pathway after an abnormal result?"],
 ], cls="compact", widths=["5%", "35%", "60%"]))

S = "sC"
slide(S, "Appendix C", "Declared data gaps — not estimated, not invented",
 ul([
   "CAC price in Riyadh — only ‘from SAR 1,380’ on Lahalak, city unspecified.",
   "Stand-alone ApoB and Lp(a) prices in the Saudi market.",
   "Package prices of Al Habib, KFSH&amp;RC, Mouwasat, Almoosa and Dallah Clinics (cardiac and executive).",
   "Full contents of the three ‘Taakkad’ packages, and whether they are free (stated by a third-party blog only).",
   "Full text of the Saudi Heart Association position statement on hs-cTn (abstract only reviewed).",
   "Actual costs (salaries, purchase prices) — all are replaceable assumptions in the model.",
   "Current maximum duration and annual number of discount approvals under MOH regulations.",
   "Exact amount and legal basis of the advertising penalties reported by SPA (Feb 2025).",
 ]))

S = "sD"
slide(S, "Appendix D", "Key sources",
 "<div class='grid2'><div>" + "<h3>Statistics & market</h3>" + ul([
   link("https://www.stats.gov.sa/en/news?q=chronic+disease", "GASTAT — Health Status 2024"),
   link("https://pmc.ncbi.nlm.nih.gov/articles/PMC12930371/", "Measured hypertension prevalence — PMC12930371"),
   link("https://www.zawya.com/en/projects/industry/private-providers-drive-riyadhs-rapid-healthcare-expansion-ahead-of-2030-fukj5hjy", "Zawya — private providers in Riyadh"),
   link("https://pmc.ncbi.nlm.nih.gov/articles/PMC10883434", "CHI population health — PMC10883434"),
   link("https://bupa.com.sa/en/business/Munshaat", "Bupa Munsha’at"),
 ]) + "<h3>Government initiatives</h3>" + ul([
   link("https://www.moh.gov.sa/en/ministry/mediacenter/news/pages/news-2025-12-30-001.aspx", "MOH — Taakkad (2025-12-30)"),
   link("https://www.moh.gov.sa/en/ministry/mediacenter/news/pages/news-2026-01-06-001.aspx", "MOH (2026-01-06)"),
   link("https://www.spa.gov.sa/en/N2521524", "SPA — Taakkad"),
   link("https://saudigazette.com.sa/article/657802/SAUDI-ARABIA/HHC-launches-Taakkad-preventive-drive-through-health-screening-centers", "Saudi Gazette — Taakkad"),
 ]) + "</div><div><h3>Regulation</h3>" + ul([
   link("https://www.moh.gov.sa/eServices/Licences/Documents/10.pdf", "MOH Annex 10 — discounts, promotions and advertising"),
   link("https://saudigazette.com.sa/article/621072/SAUDI-ARABIA/Medical-institutions-are-obligated-to-publish-prices-online", "Saudi Gazette — obligation to publish prices"),
   link("https://spa.gov.sa/en/N2261208", "SPA — health advertising (Feb 2025)"),
   link("https://zatca.gov.sa/en/HelpCenter/guidelines/Documents/Guideline-For-the-Healthcare-Sector-under-VAT-Provisions.pdf", "ZATCA — VAT healthcare guideline"),
   link("https://cms.law/en/int/expert-guides/cms-expert-guide-to-advertising-of-medicines-and-medical-devices/saudi-arabia", "CMS — advertising of medicines in KSA"),
   link("https://iapp.org/news/a/saudi-arabia-s-data-protection-authority-steps-up-enforcement", "IAPP — PDPL enforcement"),
 ]) + "<h3>Clinical guidelines</h3><p class='small'>See the guideline table in Section 8 (all linked).</p>" +
 "<h3>Competitor prices &amp; cost references</h3><p class='small'>One link per price in Appendix A and in the CSV files; " +
 link("https://saudi.vezeeta.com/en/doctor/family-medicine/al-riyadh", "Vezeeta") + " (consultation fees); " +
 link("https://www.naukrigulf.com/salaries/consultant-family-medicine-salary-in-saudi-arabia", "Naukrigulf") + " (salaries).</p>" +
 callout("Prepared for planning purposes. Prices, costs and regulatory requirements are subject to change and must be verified before decisions. Clinical content must be approved by the facility’s medical director.") +
 "</div></div>")

# ================================================================= AGENDA (filled last)
SECTIONS = [("s1", "1", "Executive summary"), ("s2", "2", "Saudi market overview"), ("s3", "3", "Competitor database"),
            ("s4", "4", "Package-by-package benchmarking"), ("s5", "5", "Market gaps"), ("s6", "6", "Recommended packages"),
            ("s7", "7", "Cost & pricing model"), ("s8", "8", "Medical & regulatory considerations"), ("s9", "9", "Marketing strategy"),
            ("s10", "10", "Implementation roadmap (30-60-90 days)"), ("sA", "A", "Competitor database (full, English)"),
            ("sB", "B", "Mystery-shopping checklist"), ("sC", "C", "Declared data gaps"), ("sD", "D", "Key sources")]
items = "".join(f"<div class='ag'><a href='#p{SECTION_START[k]}'><span class='agn'>{n}</span><span class='agt'>{t}</span><span class='agp'>{SECTION_START[k]}</span></a></div>"
                for k, n, t in SECTIONS)
SLIDES[AGENDA_INDEX] = f"""
<section class='slide'>
  <div class='kicker'>Contents</div>
  <h2>Agenda</h2>
  <div class='content'><div class='agenda'>{items}</div></div>
  <div class='footer'><span>{FOOT}</span><span>{{PAGE}}</span></div>
</section>"""

CSS = """
@page { size: 1280px 720px; margin: 0; }
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; }
body { font-family: Inter, 'DejaVu Sans', sans-serif; color: #1b1f24; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
.slide { width: 1280px; height: 720px; position: relative; overflow: hidden; break-after: page; page-break-after: always;
         padding: 34px 52px 44px; background: #fff; display: flex; flex-direction: column; }
.slide:last-child { break-after: auto; page-break-after: auto; }
.slide::before { content: ''; position: absolute; left: 0; top: 0; bottom: 0; width: 8px; background: #0B3954; }
.kicker { font-size: 11px; letter-spacing: .12em; text-transform: uppercase; color: #0F7C7C; font-weight: 700; }
h2 { font-size: 24px; line-height: 1.2; margin: 4px 0 10px; color: #0B3954; font-weight: 700; letter-spacing: -.01em; }
.lead { font-size: 13px; color: #4a5563; margin: -4px 0 10px; }
/* everything inside .content scales with its font-size (auto-fitted per slide at render time) */
.content { flex: 1; min-height: 0; display: flex; flex-direction: column; gap: .85em; font-size: 12px; }
h3 { font-size: 1.08em; color: #0B3954; margin: .5em 0 .3em; }
.footer { position: absolute; bottom: 14px; left: 52px; right: 52px; display: flex; justify-content: space-between;
          font-size: 9.5px; color: #8a94a3; border-top: 1px solid #e3e8ee; padding-top: 5px; }
table { border-collapse: collapse; width: 100%; font-size: .96em; line-height: 1.35; table-layout: fixed; }
th { background: #0B3954; color: #fff; text-align: left; font-weight: 600; padding: .5em .6em; vertical-align: bottom; }
td { padding: .42em .6em; border-bottom: 1px solid #e3e8ee; vertical-align: top; overflow-wrap: anywhere; }
tbody tr:nth-child(even) td { background: #f6f8fa; }
th.num, td.num { text-align: right; font-variant-numeric: tabular-nums; }
table.compact { font-size: .875em; }
table.compact th, table.compact td { padding: .38em .55em; }
table.tiny { font-size: .8em; line-height: 1.25; }
table.tiny th, table.tiny td { padding: .26em .5em; }
table.db { font-size: .7em; line-height: 1.28; }
table.db th { padding: .45em .45em; }
table.db td { padding: .35em .45em; }
table.matrix td:nth-child(2), table.matrix td:nth-child(3), table.matrix td:nth-child(4),
table.matrix th:nth-child(2), table.matrix th:nth-child(3), table.matrix th:nth-child(4) { text-align: center; }
table.roadmap td:first-child { color: #0B3954; }
.yes { color: #0a7d2c; font-weight: 700; font-size: 1.15em; }
.no { color: #9aa3ae; }
.cond { display: inline-block; background: #fff1d6; color: #7a5200; border-radius: 3px; padding: 0 .4em; font-size: .92em; font-weight: 600; }
.np { color: #8a4b00; font-weight: 600; }
a { color: #1757ac; text-decoration: none; }
ul { margin: 0; padding-left: 1.5em; font-size: 1.04em; line-height: 1.45; }
li { margin-bottom: .5em; }
.callout { background: #eef6f6; border-left: 4px solid #0F7C7C; padding: .65em 1em; font-size: .96em; line-height: 1.45; border-radius: 0 4px 4px 0; }
.callout.warn { background: #fff7e8; border-left-color: #d28e05; }
.note { font-size: .8em; color: #5b6573; margin-top: .3em; line-height: 1.35; }
.small { font-size: .92em; color: #4a5563; margin: 0 0 .5em; }
.grid2 { display: grid; grid-template-columns: 1fr 1fr; gap: 22px; align-items: start; }
.grid2 > div { display: flex; flex-direction: column; gap: .85em; min-width: 0; }
.grid2.g37 { grid-template-columns: 37fr 63fr; }
.grid2.g55 { grid-template-columns: 52fr 48fr; }
.cards { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; }
.card { background: #f2f6f9; border-radius: 6px; padding: 1em 1.15em; border-top: 4px solid #0F7C7C; }
.card .big { font-size: 2.15em; font-weight: 800; color: #0B3954; letter-spacing: -.02em; }
.card .cap { font-size: .96em; color: #3d4652; margin-top: .3em; line-height: 1.4; }
.steps { display: flex; flex-direction: column; gap: .8em; }
.step { display: flex; gap: 1.1em; align-items: flex-start; font-size: 1.04em; line-height: 1.45; background: #f6f8fa; padding: .8em 1.15em; border-radius: 6px; }
.step .n { flex: 0 0 2.2em; height: 2.2em; border-radius: 50%; background: #0F7C7C; color: #fff; font-weight: 700; display: flex; align-items: center; justify-content: center; }
.agenda { columns: 2; column-gap: 48px; margin-top: 6px; }
.ag { display: flex; align-items: baseline; gap: 12px; padding: .7em 0; border-bottom: 1px solid #e3e8ee; break-inside: avoid; font-size: 1.25em; }
.ag a { color: inherit; display: flex; gap: 12px; width: 100%; }
.agn { flex: 0 0 30px; font-weight: 800; color: #0F7C7C; }
.agt { flex: 1; }
.agp { color: #5b6573; font-variant-numeric: tabular-nums; }
.slide.title { background: #0B3954; color: #fff; padding: 90px 90px; justify-content: center; }
.slide.title::before { background: #0F7C7C; width: 14px; }
.t-kicker { font-size: 14px; letter-spacing: .16em; text-transform: uppercase; color: #8fd3cf; font-weight: 700; }
.slide.title h1 { font-size: 52px; line-height: 1.08; margin: 14px 0 18px; font-weight: 800; letter-spacing: -.02em; }
.t-sub { font-size: 18px; line-height: 1.5; color: #d5e3ee; margin: 0 0 26px; }
.t-tags span { display: inline-block; border: 1px solid #5f8fb0; color: #e7f0f6; border-radius: 20px; padding: 5px 14px; margin: 0 8px 8px 0; font-size: 13px; }
.t-meta { position: absolute; bottom: 48px; left: 90px; font-size: 13px; color: #a9c1d3; }
"""

def build(out_dir):
    pages = []
    for i, s in enumerate(SLIDES, start=1):
        pages.append(s.replace("{PAGE}", str(i)).replace("<section class='", f"<section id='p{i}' class='", 1))
    doc = f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><title>Saudi Chronic Disease &amp; Preventive Cardiovascular Packages — Market Study</title><style>{CSS}</style></head><body>{''.join(pages)}</body></html>"
    path = os.path.join(out_dir, "deck_en.html")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(doc)
    # English CSV of the competitor database
    import csv
    with open(os.path.join(out_dir, "competitor_database_EN.csv"), "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["ID", "Category", "Provider", "City", "Package", "Published price (SAR)", "Price before discount (SAR)", "Discount",
                    "Physician (visits – specialty)", "Tests & diagnostics", "Follow-up / results review / education", "Validity, hidden fees & notes",
                    "Model code", "Model", "Evidence level", "Included in statistics (1/0)", "Source URL", "Access date"])
        for r in ROWS_ALL:
            e = EN[r[0]]
            price = r[6] if isinstance(r[6], (int, float)) else NP
            disc = f"{(1 - r[6] / r[7]) * 100:.0f}%" if (r[7] and isinstance(r[6], (int, float))) else ""
            inc = 1 if (isinstance(r[6], (int, float)) and r[18] != "ج" and r[19] in ("INT", "LAB") and r[1] != "GEN") else 0
            w.writerow([r[0], CAT_EN[r[1]], e[0], e[1], e[2], price, r[7] or "", disc, e[3], e[4], e[5], e[6],
                        r[19], MODEL_EN[r[19]], EVID_EN[r[18]], inc, r[17], C.ACCESSED])
    return path, len(SLIDES)

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    p, n = build(out)
    print(p, n, "slides")
