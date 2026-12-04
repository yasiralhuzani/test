# -*- coding: utf-8 -*-
"""Build the English A4 comparative review of three market studies (Report A, Report B, our study).

Usage:  python3 tools/build_comparison.py <out_dir> [<final_pdf_path>]
Writes <out_dir>/comparison.html and renders it to PDF in two passes (the second pass fills the
contents-page numbers from the first). Requires node + Playwright (tools/render_report.js).
Our own package figures are read from the cost model (model_data.py) so the review stays in step with it.
"""
import os, sys, subprocess, statistics, logging, csv

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import model_data as M  # noqa: E402

logging.getLogger("pdfminer").setLevel(logging.ERROR)

DATE = "4 December 2026"

# ============================================================== our model (same formulas as build_deck.py)
STAFF_MIN = {s[0]: s[2] / s[3] / 60 for s in M.STAFF}
ITEM = {it[0]: it for it in M.ITEMS}
FEES = M.PARAMS[0][2] + M.PARAMS[1][2]


def unit(code):
    return STAFF_MIN[code[:-4]] if code.endswith("_MIN") else ITEM[code][4]


def costs(code):
    b = dict(phys=0, labs=0, diag=0, care=0, ovh=0)
    for k, q in M.BOM[code].items():
        u, cat = unit(k), ITEM[k][2]
        if k in ("PHY_MIN", "PHYC_MIN"):
            b["phys"] += q * u
        elif cat == "مختبر":
            b["labs"] += q * u
        elif cat == "تشخيص":
            b["diag"] += q * u
        elif cat == "تشغيل":
            b["ovh"] += q * u
        else:
            b["care"] += q * u
    return b


OURS = {}
for p in M.PACKAGES:
    b = costs(p[0])
    full = sum(b.values())
    direct = full - b["ovh"]
    OURS[p[0]] = dict(comp=p[5], mkt=p[6], prem=p[7], full=full, direct=direct,
                      gm_direct=(p[6] - direct) / p[6], net=(p[6] - full - p[6] * FEES) / p[6],
                      net_comp=(p[5] - full - p[5] * FEES) / p[5])

# competitor database
with open(os.path.join(HERE, "..", "competitor_database_EN.csv"), encoding="utf-8-sig") as fh:
    DB = list(csv.DictReader(fh))
N_REC = len(DB)
N_PROV = len({r["Provider"] for r in DB})
N_PRICED = sum(1 for r in DB if r["Published price (SAR)"][:1].isdigit())

# ============================================================== Reports A and B (extracted from the PDFs)
DIS = [("HTN", "Hypertension"), ("DM", "Diabetes"), ("CVR", "Cardiovascular risk"), ("LIP", "Dyslipidaemia"), ("OBS", "Obesity")]
TIERS = [("B", "Basic"), ("S", "Standard"), ("P", "Premium")]
PRICE_A = {"HTN": (449, 699, 999), "DM": (499, 799, 1199), "CVR": (549, 849, 1299), "LIP": (449, 699, 999), "OBS": (499, 799, 1199)}
PRICE_B = {"HTN": (299, 479, 890), "DM": (279, 549, 990), "CVR": (329, 599, 1390), "LIP": (249, 399, 749), "OBS": (399, 950, 1790)}
# Report B unit economics: MD/diet, lab, diagnostics, follow-up+misc, total direct cost, market-average price
COST_B = {"HTN-B": 165, "HTN-S": 230, "HTN-P": 495, "DM-B": 135, "DM-S": 280, "DM-P": 555, "CVR-B": 160, "CVR-S": 310, "CVR-P": 810,
          "LIP-B": 125, "LIP-S": 200, "LIP-P": 405, "OBS-B": 185, "OBS-S": 560, "OBS-P": 1110}


def pa(code):
    d, t = code.split("-")
    return PRICE_A[d]["BSP".index(t)]


def pb(code):
    d, t = code.split("-")
    return PRICE_B[d]["BSP".index(t)]


CODES = [f"{d}-{t}" for d, _ in DIS for t, _ in TIERS]
GM_B = {c: (pb(c) - COST_B[c]) / pb(c) for c in CODES}
MED = {t: dict(A=statistics.median(pa(f"{d}-{t}") for d, _ in DIS), B=statistics.median(pb(f"{d}-{t}") for d, _ in DIS),
               O=statistics.median(OURS[f"{d}-{t}"]["mkt"] for d, _ in DIS)) for t, _ in TIERS}
HIGHER_COST = sum(1 for c in CODES if OURS[c]["direct"] > COST_B[c])
GMO = [OURS[c]["gm_direct"] for c in CODES]
GMB = [GM_B[c] for c in CODES]
NETO = [OURS[c]["net"] for c in CODES]
# price-test rule: both external reports at least 20% below our market-scenario price
TEST = [c for c in CODES if max(pa(c), pb(c)) <= 0.8 * OURS[c]["mkt"]]

# ---------------------------------------------------------------- competitor price cross-check
# status: C consistent · P partly consistent · X conflict or likely error · N not independently verified · None = no claim
CC = [
 ("Dr. Soliman Fakeeh Hospital, Jeddah — Adult Diabetes Screening", "2,700, attributed to “Dr. Sulaiman Al Habib, Jeddah”", "2,700.80 (Fakeeh)",
  "2,700.80 · DM-01 (A)", "Fakeeh package page indexed at SR 2,700.80", "X", "C"),
 ("Dallah Al Nakheel Hospital, Riyadh — Diabetes packages", "960–1,300", "Listed among hospitals with no online prices",
  "960 and 1,300 · DM-03/04 (A); Dallah Al Ahsa programme 1,299 · DM-06 (A)", "—", "C", "X"),
 ("Delta Medical Laboratories — Blood-pressure package", "555", "555", "555 · HTN-04 (A)", "—", "C", "C"),
 ("Andalusia Clinics, Jeddah — Periodic hypertension check", "—", "399 (628 regular)", "399 · HTN-03 (B)", "—", None, "C"),
 ("Saudi German Hospital — Hypertension tests offer", "333 (Jeddah, with consultation)", "333 (Dammam/Riyadh, 1 consultation)",
  "Not captured (SGH hypertension packages: 599 Jeddah; 1,799 Riyadh)", "Not found in indexed sources; reported by both A and B", "N", "N"),
 ("Al Hayat National Hospital, Madinah — Hypertension follow-up", "399", "Listed among hospitals with no online prices",
  "Cardiac-patient follow-up 399 · CVR-17 (C); hypertension & diabetes screening 920 · HTN-05 (C)", "—", "P", "X"),
 ("Nahdi Care Clinics — Chronic-disease tests + video consultation", "—", "333 (was 1,499), 16 tests", "333 (was 1,499), 15 tests · DM-14 (A)", "—", None, "C"),
 ("Al Borg Diagnostics — Diabetes Care (13 tests)", "—", "194 (was 299)", "299 · DM-15 (A)", "194 not found; probably a newer promotion", None, "P"),
 ("Delta / Wareed — Diabetes screening", "Wareed 96–199", "199", "Delta 199 · DM-16 (A); Wareed 199 · DM-20 (C)", "Lower bound of 96 not found", "P", "C"),
 ("Al Borg Diagnostics — Cardiovascular Care (21 tests)", "—", "499", "499 · CVR-11 (A)", "—", None, "C"),
 ("Delta Medical Laboratories — Heart Health package", "—", "580", "580 · CVR-12 (A)", "—", None, "C"),
 ("Saudi German Hospital — Heart check-ups (stress ECG; Echo + ECG; ECG + labs)", "—", "499; 599; 999",
  "499 · CVR-05; 599 · CVR-01/02; 999 · CVR-04 (all A)", "—", None, "C"),
 ("Medical World, Riyadh — Check-up packages", "“Check on your heart” 350", "Silver/Gold 299; 499–599", "Silver/Gold 299 · GEN-07 (A)",
  "350 heart package not found", "N", "C"),
 ("Valeo — Wegovy 3-month package (medication included)", "—", "1,500", "1,500 · OBS-07 (A)", "—", None, "C"),
 ("Delta Medical Laboratories — Slimming / pre-GLP-1 lab package", "—", "399", "399 · OBS-09 (A)", "—", None, "C"),
 ("Mouwasat Hospitals — Cardiac & metabolic packages", "—", "No online price", "Price not published · CVR-15 (A)", "—", None, "C"),
 ("Raha (Rahah) — Diabetes follow-up / hypertension / obesity", "300 / 250 / 200", "Lab-only, no price",
  "Diabetes follow-up 258 (was 450) · DM-19 (B); hypertension price not published · HTN-07 (A)",
  "Raha site lists other packages (e.g. cholesterol + sugar 85; insulin resistance 160); 300 / 250 / 200 not found", "X", None),
 ("Al Farabi Laboratories — Diabetes; Heart; Obesity (with ApoB, Lp(a))", "96 / 396 / 396", "—", "Not in our database", "Not found in indexed sources", "N", None),
 ("King Faisal Specialist Hospital — Cardiac risk assessment", "≈ 550 USD", "—", "Price not published · CVR-18 (B)",
  "Appears only on a medical-tourism aggregator (Placidway), not on a KFSHRC price page", "N", None),
 ("Saudi German Hospital — Diabetes screening with consultation", "550 (Jeddah/Dammam)", "—", "Diabetes follow-up with IM consultation 500 · DM-09 (A)",
  "550 not found", "N", None),
 ("Dr. Sulaiman Al Habib (HMG) — Executive check-ups", "Sector range only (2,000–15,000)", "5,700 (men) / 6,150 (women), excl. VAT",
  "Price not published · CVR-21 (A)", "Not found in indexed sources", None, "N"),
 ("Dr. Sulaiman Al Habib (HMG) — Obesity packages", "—", "950 / 1,945, excl. VAT", "Not in our database", "Not found", None, "N"),
 ("IMC, Jeddah — Wellgevity longevity programme", "—", "8,599", "Not in our database", "Not found", None, "N"),
 ("Medlab, Jeddah — Diabetes packages (basic to advanced)", "—", "200 / 295 / 475 / 690", "Not in our database", "Not found", None, "N"),
 ("Wateen / MMC / Al Hilal — Diabetes follow-up panels", "—", "170 / 99 / 400 (was 600)", "Not in our database", "Not found", None, "N"),
 ("Abeer Medical Group — Cardio Gold (ECG, Echo, stress test, troponin)", "—", "899", "Not in our database",
  "Abeer promotions page indexed; this package not found", None, "N"),
 ("Dr. Soliman Fakeeh Hospital lab — Chronic-disease lab profile", "—", "373", "Different package: T2DM risk profile 403 · DM-02 (A)", "Not found", None, "N"),
 ("Wareed — Lp(a) single test", "—", "150", "No published Saudi Lp(a) price found; model uses a 65 SAR B2B placeholder", "Not found", None, "N"),
]
STAT_LABEL = {"C": "Consistent", "P": "Partly consistent", "X": "Conflict / likely error", "N": "Not verified"}
STAT_COL = {"C": "#1f9d63", "P": "#d99a00", "X": "#d64545", "N": "#9aa5b1"}


def counts(idx):
    out = {k: 0 for k in "CPXN"}
    for r in CC:
        if r[idx]:
            out[r[idx]] += 1
    out["n"] = sum(out[k] for k in "CPXN")
    return out


CA, CB = counts(5), counts(6)

VER = [
    ("Saudi German Hospital — 333 SAR hypertension offer (Jeddah / Dammam / Riyadh)", "Call + website", "Marketing"),
    ("HMG executive check-ups (5,700 / 6,150) and obesity packages (950 / 1,945)", "Call as a customer", "Marketing"),
    ("IMC Wellgevity (8,599); Abeer Cardio Gold (899)", "Call as a customer", "Marketing"),
    ("Medlab, Wateen, MMC, Al Hilal diabetes panels", "Website / app", "Marketing"),
    ("Al Borg Diabetes Care — current promotion (194 vs 299)", "Website / app", "Marketing"),
    ("Raha packages (300 / 250 / 200 in Report A vs 258 in ours)", "Website + call", "Marketing"),
    ("Al Farabi packages (96 / 396)", "Website / app", "Marketing"),
    ("Wareed Lp(a) (150); reference-laboratory B2B Lp(a) and ApoB", "Quote request", "Finance"),
    ("Dallah and Al Hayat current package prices", "Website + call", "Marketing"),
    ("MOH Annex 10 — promotion limits (60 days, 3 per year)", "Current regulation text", "Regulatory"),
    ("MOH 14-day free follow-up — official wording and scope (does a results review count?)", "MOH patient-rights page / licensing department", "Regulatory"),
    ("Health-advertising fines for practitioner personal accounts", "MOH health-advertising rules", "Regulatory"),
    ("VAT wording on invoices for citizens and non-Saudis", "ZATCA healthcare guideline", "Finance"),
]

# ============================================================== HTML helpers
SER = {"A": ("Report A", "#257de0", "sq"), "B": ("Report B", "#f47230", "di"), "O": ("Our study", "#00b894", "ci")}


def mk(s):
    return f"<span class='mk {SER[s][2]}' style='--c:{SER[s][1]}'></span>"


def hdr(s):
    return f"{mk(s)}{SER[s][0]}"


def hdr_s(s):
    return f"{mk(s)}{'Ours' if s == 'O' else s}"


def fmt(x):
    return f"{x:,.0f}"


def pct(x):
    return f"{x * 100:.0f}%"


def table(headers, rows, widths=None, cls="", num=()):
    cg = "".join(f"<col style='width:{w}'>" for w in widths) if widths else ""
    th = "".join(f"<th class='{'n' if i in num else ''}'>{h}</th>" for i, h in enumerate(headers))
    body = []
    for r in rows:
        if isinstance(r, str):  # full-width group row
            body.append(f"<tr class='grp'><td colspan='{len(headers)}'>{r}</td></tr>")
        else:
            body.append("<tr>" + "".join(f"<td class='{'n' if i in num else ''}'>{c}</td>" for i, c in enumerate(r)) + "</tr>")
    return f"<table class='{cls}'><colgroup>{cg}</colgroup><thead><tr>{th}</tr></thead><tbody>{''.join(body)}</tbody></table>"


def ul(items, cls=""):
    return f"<ul class='{cls}'>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>"


def ol(items, cls=""):
    return f"<ol class='{cls}'>" + "".join(f"<li>{i}</li>" for i in items) + "</ol>"


def callout(text, title=None, kind=""):
    t = f"<div class='ct'>{title}</div>" if title else ""
    return f"<div class='callout {kind}'>{t}{text}</div>"


RATE = {"S": ("Strong", "s", "●●●"), "A": ("Adequate", "a", "●●○"), "L": ("Limited", "l", "●○○")}


def rate(code, txt):
    lab, cls, dots = RATE[code]
    return f"<span class='chip {cls}'><span class='dots'>{dots}</span>{lab}</span><div class='ev'>{txt}</div>"


FIT = {"Y": ("Yes", "s"), "P": ("Partly", "a"), "N": ("No", "l")}


def fit(code, txt=""):
    lab, cls = FIT[code]
    return f"<span class='chip {cls}'>{lab}</span>" + (f"<div class='ev'>{txt}</div>" if txt else "")


def st(code):
    if not code:
        return ""
    return f"<span class='stat' style='--c:{STAT_COL[code]}'>{STAT_LABEL[code]}</span>"


AG = {"Y": "<span class='ag y'>✓</span>", "P": "<span class='ag p'>◐</span>", "N": "<span class='ag n'>—</span>"}
SEV = {"H": ("High", "l"), "M": ("Medium", "a"), "L": ("Low", "g")}


def sev(code):
    lab, cls = SEV[code]
    return f"<span class='chip {cls}'>{lab}</span>"


def link(url, label):
    return f"<a href='{url}'>{label}</a>"


SECTIONS = []   # (num, title, html)


def section(num, title, body, kicker=None):
    k = kicker or (f"Section {num}" if num.isdigit() else num)
    SECTIONS.append((num, title, f"<section class='sec'><div class='kicker'>{k}</div><h1>{title}</h1>{body}</section>"))


# ============================================================== charts (inline SVG)
def chart_status():
    W, H = 665, 150
    x0, x1 = 112, 600
    top = -(-max(CA["n"], CB["n"]) // 5) * 5
    scale = (x1 - x0) / top
    out = [f"<svg viewBox='0 0 {W} {H}' role='img' aria-label='Price cross-check status by report' style='width:100%;height:auto'>"]
    lx = x0
    for k in "CPXN":
        out.append(f"<rect x='{lx}' y='8' width='11' height='11' rx='2' fill='{STAT_COL[k]}'/>"
                   f"<text x='{lx + 16}' y='17.5' class='lg'>{STAT_LABEL[k]}</text>")
        lx += 30 + len(STAT_LABEL[k]) * 6.1
    for i, (key, c) in enumerate((("A", CA), ("B", CB))):
        y = 44 + i * 46
        out.append(f"<text x='{x0 - 12}' y='{y + 15}' class='yl' text-anchor='end'>{SER[key][0]}</text>")
        out.append(f"<text x='{x0 - 12}' y='{y + 29}' class='ys' text-anchor='end'>{c['n']} price claims</text>")
        xx = x0
        for k in "CPXN":
            v = c[k]
            if not v:
                continue
            w = v * scale
            out.append(f"<rect x='{xx:.1f}' y='{y}' width='{w - 2:.1f}' height='24' rx='3' fill='{STAT_COL[k]}'/>")
            if w > 13:
                fill = "#ffffff" if k in "CX" else "#1d2733"
                out.append(f"<text x='{xx + (w - 2) / 2:.1f}' y='{y + 16.5}' text-anchor='middle' class='vl' fill='{fill}'>{v}</text>")
            xx += w
    out.append(f"<line x1='{x0}' y1='{H - 14}' x2='{x1}' y2='{H - 14}' class='ax'/>")
    for t in range(0, top + 1, 5):
        out.append(f"<text x='{x0 + t * scale:.1f}' y='{H - 2}' text-anchor='middle' class='tk'>{t}</text>")
    out.append("</svg>")
    return "".join(out)


def marker(s, x, y, r=5):
    col = SER[s][1]
    ring = "stroke='#ffffff' stroke-width='1.6'"
    if s == "A":
        return f"<rect x='{x - r:.1f}' y='{y - r:.1f}' width='{2 * r}' height='{2 * r}' rx='1.5' fill='{col}' {ring}/>"
    if s == "B":
        rr = r * 1.3
        return f"<polygon points='{x:.1f},{y - rr:.1f} {x + rr:.1f},{y:.1f} {x:.1f},{y + rr:.1f} {x - rr:.1f},{y:.1f}' fill='{col}' {ring}/>"
    return f"<circle cx='{x:.1f}' cy='{y:.1f}' r='{r + .4}' fill='{col}' {ring}/>"


def chart_prices():
    W = 665
    x0, x1, vmax = 150, 505, 3000
    sx = lambda v: x0 + v / vmax * (x1 - x0)
    cols = {"A": 548, "B": 596, "O": 646}
    rows = []
    for d, dn in DIS:
        rows.append(("h", dn))
        for t, tn in TIERS:
            c = f"{d}-{t}"
            rows.append(("r", tn, pa(c), pb(c), OURS[c]["mkt"]))
    rows.append(("h", "Combined cardiometabolic package"))
    rows.append(("r", "Single tier", None, 799, OURS["CM-1"]["mkt"]))
    y = 52
    body = []
    for r in rows:
        if r[0] == "h":
            y += 6
            body.append(f"<text x='0' y='{y + 11}' class='gh'>{r[1]}</text>")
            y += 18
            continue
        _, tn, a, b, o = r
        cy = y + 9
        vals = [v for v in (a, b, o) if v]
        body.append(f"<text x='14' y='{cy + 4}' class='rl'>{tn}</text>")
        body.append(f"<line x1='{x0}' y1='{cy}' x2='{x1}' y2='{cy}' class='rowl'/>")
        body.append(f"<line x1='{sx(min(vals)):.1f}' y1='{cy}' x2='{sx(max(vals)):.1f}' y2='{cy}' class='span'/>")
        for s, v in (("A", a), ("B", b), ("O", o)):
            if v:
                body.append(marker(s, sx(v), cy))
            body.append(f"<text x='{cols[s]}' y='{cy + 4}' text-anchor='end' class='val{' strong' if s == 'O' else ''}'>{fmt(v) if v else '—'}</text>")
        y += 20
    H = y + 34
    out = [f"<svg viewBox='0 0 {W} {H}' role='img' aria-label='Recommended launch prices by package and study' style='width:100%;height:auto'>"]
    # legend + column heads
    lx = x0
    for s in "ABO":
        out.append(marker(s, lx + 5, 14) + f"<text x='{lx + 15}' y='18' class='lg'>{SER[s][0]}</text>")
        lx += 98
    for s in "ABO":
        out.append(f"<text x='{cols[s]}' y='42' text-anchor='end' class='ch'>{SER[s][0].replace('Report ', '').replace('Our study', 'Ours')}</text>")
    out.append(f"<text x='{cols['O']}' y='18' text-anchor='end' class='ch'>Price, SAR</text>")
    # grid
    for v in range(0, vmax + 1, 500):
        out.append(f"<line x1='{sx(v):.1f}' y1='48' x2='{sx(v):.1f}' y2='{H - 26}' class='grid'/>"
                   f"<text x='{sx(v):.1f}' y='{H - 12}' text-anchor='middle' class='tk'>{fmt(v)}</text>")
    out.append(f"<text x='{(x0 + x1) / 2}' y='{H}' text-anchor='middle' class='tk'>Recommended price, SAR (our study: market scenario)</text>")
    out.extend(body)
    out.append("</svg>")
    return "".join(out)


# ============================================================== SECTION CONTENT
cA = lambda k: CA[k]
cB = lambda k: CB[k]

# ---------------------------------------------------------------- 1. Executive summary
kpi_rows = [
    ["Format", "15-page report", "15-page report", "Arabic report, 72-slide English deck, CSV database, Excel cost model"],
    ["Competitor prices documented", "≈16 package prices from 10 providers", "≈45 prices from ≈26 providers, plus 10 hospitals listed as undisclosed",
     f"{N_REC} records from {N_PROV} providers ({N_PRICED} priced)"],
    ["Source links", "None", "22 (16 provider pages, 6 references)", f"One per record ({N_REC}), plus ≈40 references; access date and evidence grade per record"],
    ["Packages designed / costed", "15 / 1", "15 / 15", "16 + membership + 6 add-ons / all"],
    ["Price claims consistent with our database", f"{CA['C']} of {CA['n']}", f"{CB['C']} of {CB['n']}", "Reference"],
    ["Overall", "Confirms the strategy; not a reliable source of prices", "Useful complement with newer inputs; new prices need verification",
     "Most complete and traceable base case; update in 8 places"],
]
exec_sum = (
    callout("All three studies reach the <b>same strategic answer</b>: launch physician-led, guideline-based packages with structured follow-up, "
            "priced between discount laboratory panels and hospital executive check-ups. They differ in how well that answer is evidenced and priced. "
            "<b>Our study remains the base case</b> — it is the only one with a traceable source for every price and a full cost model. "
            "<b>Report B</b> adds more recent guideline and regulatory points that we should adopt, and new competitor prices that we should verify. "
            "<b>Report A</b> confirms the direction but should not be used as a source of prices.", "Bottom line", "lead")
    + "<h2>The three studies at a glance</h2>"
    + table(["", hdr("A"), hdr("B"), hdr("O")], [[f"<b>{r[0]}</b>"] + r[1:] for r in kpi_rows], widths=["21%", "23%", "27%", "29%"], cls="kpi")
    + "<h2>Five conclusions</h2>"
    + ol([
        "<b>The strategy is settled.</b> All three studies identify the same gap — physician interpretation, a personal plan and follow-up — between "
        "laboratory panels (≈100–600 SAR) and multi-specialty hospital or executive packages (≈1,000–15,000 SAR). Report A puts the gap at 449–899 SAR, "
        "Report B at 350–950 SAR; our Basic and Standard tiers sit in the same band.",
        f"<b>Evidence quality differs sharply.</b> Report A gives no sources and attributes a 2,700 SAR diabetes package to the wrong hospital. "
        f"Of Report B's {CB['n']} price claims, {CB['C']} match our database and {CB['N']} could not be found in any indexed source. "
        f"Our {N_REC} records each carry a link and an evidence grade, but they were taken from search-indexed copies of the pages and still need mystery shopping.",
        f"<b>Prices agree for entry tiers and diverge for premium programmes.</b> Median Basic prices: A {fmt(MED['B']['A'])}, B {fmt(MED['B']['B'])}, ours {fmt(MED['B']['O'])} SAR. "
        f"Median Premium: A {fmt(MED['P']['A'])}, B {fmt(MED['P']['B'])}, ours {fmt(MED['P']['O'])} SAR. Ours are higher mainly because our programmes run longer and include more. "
        "Per month, our 12-month diabetes programme (≈167 SAR) costs the same as Report B's 6-month programme (≈165 SAR).",
        "<b>Report B is more up to date in three places.</b> It uses the ACC/AHA 2026 dyslipidaemia guideline (PREVENT risk equations), it builds every package around "
        "the MOH patient right to a free follow-up within 14 days, and it treats hs-CRP as a risk marker. Report A cites the IDF diabetes prevalence (≈23%), which is more realistic than "
        "the self-reported 9.1% we used.",
        f"<b>The published margins are not comparable.</b> Reports A and B quote gross margin on direct cost only. Our study quotes net margin after overhead, "
        f"marketing and payment fees. On the same basis, our margins at market price ({pct(min(GMO))}–{pct(max(GMO))}) are in line with Report B's ({pct(min(GMB))}–{pct(max(GMB))}). "
        f"After all costs, our net margins are {pct(min(NETO))}–{pct(max(NETO))}.",
    ], "num")
    + "<div class='grid2'><div>"
    + "<h3>Adopt from the other reports</h3>"
    + ul(["Add the PREVENT-ASCVD risk equations (ACC/AHA 2026) alongside SCORE2",
          "Put a results-review visit within 14 days into every package — included in the price, never sold separately",
          "Offer hs-CRP as an optional risk marker for borderline or intermediate risk",
          "Use IDF 2024 diabetes prevalence (23.1%; 44% undiagnosed) in market sizing",
          "Add the new or disputed competitor prices to the mystery-shopping list (Section 13.3)",
          "Ask laboratories for Lp(a) quotes (Report B cites 150 SAR retail) and update the cost model",
          f"Test lower prices for {len(TEST)} premium programmes during the soft launch",
          "Offer instalment payment for programmes priced at 1,000 SAR or more, subject to compliance review"], "tick")
    + "</div><div>"
    + "<h3>Do not adopt</h3>"
    + ul(["CAC score included for every Premium cardiovascular client (Report B) — keep it an add-on for indicated patients",
          "A hypertension Basic tier without ECG and electrolytes (Report A)",
          "Any unverified price in the benchmark statistics",
          "“0% VAT” wording on invoices — use the ZATCA wording instead (the State bears VAT for citizens)",
          "Report A's prices as benchmarks"], "cross")
    + callout("1 · Approve the eight updates above. 2 · Approve price tests for "
              + ", ".join(TEST) + f" during the soft launch. 3 · Approve the {len(VER)}-item verification list in Section 13.3 before launch.",
              "Decisions requested")
    + "</div></div>"
)
section("1", "Executive summary", exec_sum)

# ---------------------------------------------------------------- 2. Studies reviewed and method
s2 = (
    "<h2>2.1 What was reviewed</h2>"
    + table(["", "Title as published", "Producer and format", "Scope claimed"], [
        [hdr("A"), "Comprehensive Market Research — Chronic Disease Packages & Preventive Cardiovascular Screening in the Kingdom of Saudi Arabia",
         "External AI tool (client-supplied); 15-page PDF; 4 Dec 2026", "Riyadh (priority), Jeddah, Eastern Province, Makkah, Madinah"],
        [hdr("B"), "Saudi Private Clinics Can Capture a 350–950 SAR Clinical Value Gap Between Discount Labs and Executive Hospital Checkups",
         "External AI tool (client-supplied); 15-page PDF; “verified December 4, 2026”", "28+ providers in Riyadh, Jeddah, Eastern Province, Makkah, Madinah"],
        [hdr("O"), "Saudi Chronic Disease & Preventive Cardiovascular Packages — Market Study",
         "This project; Arabic report, 72-slide deck, CSV database, Excel model; 4 Dec 2026",
         "Riyadh first, then Jeddah, Dammam/Khobar, Makkah/Madinah and other regions"],
    ], widths=["11%", "41%", "26%", "22%"], cls="compact")
    + "<h2>2.2 Method</h2>"
    + ol([
        "<b>Extraction.</b> Both reports were read in full; every price, package component, cost assumption, guideline and regulatory statement was logged.",
        f"<b>Matching.</b> Each competitor price was matched to our {N_REC}-record database by provider and package ({CA['n'] + CB['n']} claims in total).",
        "<b>Independent checks.</b> Contested and new items were searched again on 4 December 2026 in provider pages, MOH, ACC/AHA, IDF and Saudi press (Appendix A).",
        "<b>Like-for-like comparison.</b> Packages were compared tier by tier; our margins were recalculated on Report B's basis (direct cost only).",
        "<b>Rating.</b> Each study was rated on 12 dimensions and against the 13 requirements of the original brief.",
    ], "num")
    + "<div class='grid2'><div>"
    + table(["Rating", "Meaning"], [
        [rate("S", ""), "Meets the brief fully; evidence is traceable"],
        [rate("A", ""), "Meets most of the brief, or evidence is only partly traceable"],
        [rate("L", ""), "Major gaps, or evidence cannot be traced"],
    ], widths=["34%", "66%"], cls="legend compact")
    + "</div><div>"
    + table(["Price-check status", "Meaning"], [
        [st("C"), "Matches our database or a provider page"],
        [st("P"), "Same provider; price or package differs"],
        [st("X"), "Contradicted by our database or a source"],
        [st("N"), "New to us; no indexed source found"],
    ], widths=["44%", "56%"], cls="legend compact")
    + "</div></div>"
    + "<h2>2.3 Limitations and disclosure</h2>"
    + ul([
        "Provider websites could not be opened directly, so checks relied on search-indexed copies. <b>“Not verified” means no indexed source was found — "
        "not that the price is wrong.</b> Promotions change weekly, so some differences may reflect timing.",
        "This review was prepared by the team that produced <b>our study</b>. To limit bias, the same tests were applied to all three studies. "
        "Our own gaps are listed alongside the others in Section 12, and where another report is more current or more accurate, this review says so.",
    ])
)
section("2", "Studies reviewed and method", s2)

# ---------------------------------------------------------------- 3. Scorecard
SC = [
    ("Market coverage", ("L", "≈10 providers, mostly Riyadh and Jeddah; one Madinah price"),
     ("A", "≈26 priced providers incl. Jeddah and Eastern chains; rows group several providers"),
     ("S", f"{N_REC} records, {N_PROV} providers, 13+ cities; one row per package")),
    ("Source traceability", ("L", "No links; “verified from official sources” is unsupported"),
     ("A", "22 links, per provider rather than per price"),
     ("S", "Link, access date and A/B/C evidence grade for every record")),
    ("Price reliability (spot checks)", ("L", f"{CA['X']} contradicted or misattributed; {CA['N']} of {CA['n']} not verifiable"),
     ("A", f"{CB['C']} of {CB['n']} consistent; {CB['X']} contradicted; {CB['N']} not verifiable"),
     ("A", "Graded, but taken from search-indexed copies; mystery shopping still required")),
    ("Benchmark statistics", ("L", "Approximate ranges and medians; no sample size or method"),
     ("A", "Range and median per category; no sample size; promotional and list prices mixed"),
     ("S", "n, min, median, mean and max by category and model; explicit inclusion rule")),
    ("Gap analysis", ("A", "7 gaps, qualitative"), ("A", "One gap per category; some quantitative claims inaccurate"),
     ("S", "13 gaps with evidence counts and priority")),
    ("Package design", ("A", "Full matrices for 3 of 5 diseases; one-line tiers for lipids and obesity"),
     ("S", "15 tier matrices (Yes / No / Indicated + detail) with Arabic names"),
     ("S", "16 packages + membership + 6 add-ons; matrices, rationale, target and validity")),
    ("Clinical test selection", ("A", "Sound principles; hypertension Basic omits ECG and Na/K"),
     ("A", "Strong basics; CAC bundled in CV Premium; hs-CRP routine in CV Standard"),
     ("S", "Add-ons only on indication; screening and follow-up separated")),
    ("Currency of clinical evidence", ("L", "Guidelines named without year or link"),
     ("S", "ACC/AHA 2026, ADA 2026, ESC 2024, NHC/SHA 2025"),
     ("A", "NHC/SHA 2025, ESC 2024; risk equations still cite ACC/AHA 2019")),
    ("Costing and pricing model", ("L", "One package costed; scenarios described, not priced"),
     ("A", "All 15 costed with 3 prices each; direct cost only; static tables"),
     ("S", "Full cost incl. overhead and fees; 3 scenarios, minimum price, sensitivity; editable Excel")),
    ("Regulatory review", ("L", "Generic statements without sources"),
     ("A", "Specific rules incl. the 14-day follow-up; some unverified items stated as fact"),
     ("S", "Sourced, with verification status per rule; missed the 14-day follow-up rule")),
    ("Marketing and roadmap", ("A", "Names, segments, channels; generic 30-60-90"),
     ("A", "Subscriptions, B2B prices, recall cadence, package-mix KPI; brief roadmap"),
     ("S", "Brand architecture, seasonal calendar, 9 KPIs, roadmap with owners")),
    ("Presentation and usability", ("A", "Clean layout; Arabic names render as empty boxes"),
     ("S", "Headline-led with charts; one chart uses a non-linear axis"),
     ("S", "Deck, report, CSV and Excel; long for executive reading")),
]
tally = {s: {k: 0 for k in "SAL"} for s in "ABO"}
for row in SC:
    for s, cell in zip("ABO", row[1:]):
        tally[s][cell[0]] += 1
sc_rows = [[f"<b>{r[0]}</b>"] + [rate(c[0], c[1]) for c in r[1:]] for r in SC]
sc_rows.append(["<b>Count</b>"] + [f"<span class='tally'>{tally[s]['S']} Strong · {tally[s]['A']} Adequate · {tally[s]['L']} Limited</span>" for s in "ABO"])

BRIEF = [
    ("20–30+ competitors documented", ("N", "≈10"), ("Y", "28+ claimed; ≈26 priced"), ("Y", f"{N_PROV} providers")),
    ("16 data fields per package", ("N", "6 columns"), ("P", "6 combined columns"), ("Y", "25 columns")),
    ("A source link for every price", ("N", ""), ("P", "Per provider"), ("Y", "")),
    ("“Price not published – contact provider” where no price", ("N", "Not used"), ("Y", ""), ("Y", "")),
    ("Benchmarks: mean, median and range", ("P", "Approx. median and range"), ("P", "Median and range"), ("Y", "")),
    ("Market gaps", ("Y", ""), ("Y", ""), ("Y", "")),
    ("Basic / Standard / Premium with “Service | Included | Details”", ("P", "3 of 5 diseases"), ("Y", ""), ("Y", "")),
    ("Medical and commercial rationale per package", ("P", "One line per disease"), ("P", "Brief"), ("Y", "")),
    ("Costing with three price scenarios", ("P", "One package"), ("Y", ""), ("Y", "")),
    ("Medical and regulatory review", ("P", "Generic"), ("Y", ""), ("Y", "")),
    ("Marketing strategy", ("Y", ""), ("Y", ""), ("Y", "")),
    ("30-60-90 day roadmap", ("Y", ""), ("Y", ""), ("Y", "")),
    ("Estimates clearly separated from facts", ("Y", ""), ("P", "Some unverified items stated as fact"), ("Y", "")),
]
bt = {s: {k: 0 for k in "YPN"} for s in "ABO"}
for row in BRIEF:
    for s, cell in zip("ABO", row[1:]):
        bt[s][cell[0]] += 1
br_rows = [[r[0]] + [fit(*c) for c in r[1:]] for r in BRIEF]
br_rows.append(["<b>Requirements fully met</b>"] + [f"<b>{bt[s]['Y']} of {len(BRIEF)}</b>" for s in "ABO"])
s3 = (
    "<p class='intro'>Twelve dimensions, rated on the evidence in each document. The short note under each rating gives the reason.</p>"
    + table(["Dimension", hdr("A"), hdr("B"), hdr("O")], sc_rows, widths=["19%", "27%", "27%", "27%"], cls="score")
    + "<h2>3.2 Fit to the original brief</h2>"
    + "<p>The client's original brief set 13 concrete requirements. Each was checked against each study.</p>"
    + table(["Requirement", hdr("A"), hdr("B"), hdr("O")], br_rows, widths=["40%", "20%", "20%", "20%"], cls="fit")
)
section("3", "Scorecard and fit to the brief", s3.replace("<p class='intro'>", "<h2>3.1 Scorecard</h2><p class='intro'>", 1))

# ---------------------------------------------------------------- 4. Agreement
AGREE = [
    ("The market is split between cheap laboratory panels and expensive hospital packages; physician-led care with follow-up in the middle is under-served.", "YYY",
     "Position in the middle band"),
    ("Laboratory chains compete on price, home collection and test counts, without physician interpretation or a care plan.", "YYY", "Do not compete on test count"),
    ("Validated cardiovascular risk scoring (SCORE2 / ASCVD) is almost absent from competitor packages.", "YYY", "Make the written risk report the headline output"),
    ("Structured follow-up and annual chronic-care subscriptions are rare.", "YYY", "Build recurring revenue (membership)"),
    ("Echo, stress test, CAC and cardiac enzymes should not be routine for asymptomatic people.", "YPY", "Sell them as add-ons only when indicated"),
    ("Diabetes care should cover HbA1c, ACR/eGFR, lipids, foot and eye screening.", "YYY", "Use these as the clinical core"),
    ("ApoB and Lp(a) are an opportunity that clinical packages have not yet taken up.", "YYY", "Premium lipid and cardiovascular tiers"),
    ("Obesity programmes should price medication separately from the service and screen for complications.", "PYY", "Programme without the drug; drug prescribed separately"),
    ("Family medicine should lead, with referral when indicated.", "YYY", "Staffing model"),
    ("Prices must be transparent and MOH-approved; promotions need prior approval.", "PYY", "Regulatory workstream in days 1–30"),
    ("Free government screening (Taakkad) puts pressure on basic screening packages.", "YNY", "Target people after an abnormal result"),
    ("Launch in phases over 90 days, with a soft launch and a review.", "YYY", "Roadmap"),
]
s4 = (
    "<p class='intro'>When three separately produced studies reach the same conclusion, confidence is high. "
    "These points can be treated as settled for planning.</p>"
    + table(["#", "Finding", hdr_s("A"), hdr_s("B"), hdr_s("O"), "Implication"],
            [[str(i + 1), f[0]] + [AG[c] for c in f[1]] + [f[2]] for i, f in enumerate(AGREE)],
            widths=["4%", "50%", "8.5%", "8.5%", "8.5%", "20.5%"], cls="agree")
    + "<p class='note'>✓ stated · ◐ partly (Report B bundles CAC into its cardiovascular Premium tier; Report A mentions price publication only in general terms and separates medication only for obesity) · — not covered.</p>"
)
section("4", "Where the studies agree", s4)

# ---------------------------------------------------------------- 5. Differences
DIFF = [
    ("Size of the price gap", "449–899 SAR", "350–950 SAR (title); 249–990 SAR (recommendation)",
     "Basic 249–449; Standard 649–1,499 (market scenario)",
     "Same idea, different bands. Standard tiers cluster around 500–900 SAR; our obesity programmes sit above the band."),
    ("Executive check-up prices", "2,000–15,000 SAR (no source)", "HMG 5,700–6,150 excl. VAT; IMC 8,599", "Flagship hospitals: “Price not published”",
     "Unresolved — none of these prices was found in indexed sources. Confirm by mystery shopping."),
    ("Which hospitals publish prices", "—", "Dallah, Hayat, Almana and others “omit online pricing”",
     "Dallah (960; 1,300; 1,800; 1,299 Al Ahsa), Al Hayat (399; 920) and Al Mana (200; 350) publish package prices; Mouwasat does not",
     "Report B overstates how opaque the market is."),
    ("Dietitian in competitor packages", "Only in packages of 1,500 SAR or more", "Andalusia integrated diabetes package (555) includes a dietitian",
     "9 records include a dietitian, from 960 SAR (Dallah)", "Report A is inaccurate."),
    ("ApoB / Lp(a) on the market", "Al Farabi laboratory package (396)", "“0 of 15 hospitals”; Medlab advanced lipid panel (685)",
     "Nahdi Care Advanced Heart Wellness (699) includes ApoB, Lp(a) and a cardiology consultation",
     "The gap is real but not absolute — one clinic package already combines them."),
    ("Cardiovascular risk equation", "SCORE2 / ASCVD", "SCORE2 / PREVENT-ASCVD (ACC/AHA 2026)", "SCORE2, SCORE2-OP, ASCVD Pooled Cohort Equations (ACC/AHA 2019)",
     "<b>Report B is current.</b> The ACC/AHA 2026 dyslipidaemia guideline (13 Mar 2026) recommends PREVENT over the Pooled Cohort Equations. Update ours."),
    ("hs-CRP", "Not mentioned", "Routine in CV Standard (“NHC/SHA Class IIa”)", "Not routine (USPSTF I; ESC 2021)",
     "Middle ground: ACC/AHA 2026 uses hs-CRP ≥2 mg/L on two occasions as a risk enhancer at borderline risk → offer as an option, not as routine."),
    ("CAC score", "Not routine", "Included in CV Premium (1,390)", "Add-on for indicated patients (1,100; market from 1,380)",
     "Keep it conditional. Guidelines support CAC only selectively, for intermediate or borderline risk."),
    ("ECG in hypertension Basic", "No (Premium, or if indicated)", "Yes", "Yes",
     "ESC 2024 includes a 12-lead ECG in the baseline work-up of every person with hypertension, so Report A falls short."),
    ("Diabetes Basic tier", "Full initial work-up (499)", "Follow-up every 3–6 months (279)", "Quarterly follow-up visit (249)",
     "Report B and our study separate routine follow-up from the annual review, in line with ADA. Report A mixes the two."),
    ("Disease burden", "Diabetes “exceeds 23%” of adults", "Not given", "GASTAT 2024 self-reported 9.1%; measured hypertension 12.69%",
     "Report A is right on the order of magnitude: IDF 2024 gives 23.1% (age-standardised, 20–79), with 44% undiagnosed. Add to ours."),
    ("Free follow-up within 14 days", "—", "Mandatory (MOH patient rights); used for the results review", "Not covered",
     "<b>Supported by MOH patient-rights material.</b> Adopt."),
    ("Limits on promotions", "Approval “recommended”", "Maximum 60 days, 3 per year (stated as fact)", "Prior approval confirmed; 60 days / 3 per year unverified",
     "Check against the current Annex 10 text before planning the campaign calendar."),
    ("VAT", "“Including VAT if applicable”", "0% for citizens, 15% for non-Saudis", "The State bears VAT for citizens; 15% for non-Saudis",
     "Same effect for the patient. Use the ZATCA wording on invoices."),
    ("Margin definition", "Gross margin before overhead", "Gross margin on direct cost", "Net margin after overhead, marketing (5%) and payment fees (1.5%)",
     "Not comparable as published. See Section 9."),
]
s5 = (
    "<p class='intro'>Fifteen points where the studies disagree, with an assessment of which position holds up. "
    "Several are resolved in favour of Report A or Report B.</p>"
    + table(["Topic", hdr("A"), hdr("B"), hdr("O"), "Assessment"], [[f"<b>{d[0]}</b>"] + list(d[1:]) for d in DIFF],
            widths=["13%", "16%", "19%", "21%", "31%"], cls="diff")
)
section("5", "Where the studies differ", s5)

# ---------------------------------------------------------------- 6. Price cross-check
cc_rows = []
for i, r in enumerate(CC):
    a = r[1] + (f"<div class='sw'>{st(r[5])}</div>" if r[5] else "")
    b = r[2] + (f"<div class='sw'>{st(r[6])}</div>" if r[6] else "")
    cc_rows.append([str(i + 1), f"<b>{r[0]}</b>", a, b, r[3], r[4]])
s6 = (
    f"<p class='intro'>Every competitor price in Reports A and B was matched to our database. Where they disagreed with ours or were new to us, "
    f"they were searched again on {DATE}. Prices are in SAR as published; letters after a database ID give our evidence grade.</p>"
    + "<figure>" + chart_status()
    + f"<figcaption><b>Figure 1.</b> Status of competitor price claims by report (Report A: {CA['n']} claims; Report B: {CB['n']} claims). "
      "Counts are shown in the bars; the full list is in Table 6.1.</figcaption></figure>"
    + "<h2>What the cross-check shows</h2>"
    + ul([
        f"<b>Report B is largely corroborated where it overlaps with us.</b> {CB['C']} of its {CB['n']} claims match our database: lab chains (Delta, Al Borg), "
        "Saudi German Hospital, Andalusia, Nahdi Care, Valeo and Medical World. This agreement also supports our own figures.",
        "<b>Report A's 2,700 SAR diabetes package is almost certainly misattributed.</b> It names Dr. Sulaiman Al Habib, but the price, package name and city "
        "match Dr. Soliman Fakeeh Hospital's published Adult Diabetes Screening package (2,700.80), as both Report B and our database record.",
        f"<b>{CB['N']} of Report B's prices are new to us and could not be found</b> (HMG executive and obesity packages, IMC, Medlab, Wateen, MMC, Al Hilal, "
        "Abeer, the Fakeeh chronic-disease lab profile and Wareed's Lp(a) test). They belong on the mystery-shopping list, not in the benchmarks.",
        "<b>Saudi German Hospital's 333 SAR hypertension offer</b> appears in both external reports (for different cities) but not in ours. It is probably a real promotion that we missed.",
        "<b>Report B is contradicted on price opacity.</b> It lists Dallah and Al Hayat among hospitals that publish no prices, but both publish package prices.",
    ])
    + "<h2>Table 6.1 — Full cross-check</h2>"
    + table(["#", "Provider — package", hdr("A"), hdr("B"), "Our database", f"Independent check, {DATE}"], cc_rows,
            widths=["3.5%", "21%", "17%", "17%", "21.5%", "20%"], cls="cc")
)
section("6", "Competitor price cross-check", s6)

# ---------------------------------------------------------------- 7. Portfolio and pricing
pc = OURS
port = table(["Element", hdr("A"), hdr("B"), hdr("O")], [
    ["<b>Disease lines × tiers</b>", "5 × 3 = 15", "5 × 3 = 15", "5 × 3 = 15"],
    ["<b>Combined package</b>", "—", "Cardiometabolic bundle, 799", f"CardioMetabolic 360 (CM-1), {fmt(pc['CM-1']['mkt'])}"],
    ["<b>Annual subscription</b>", "Proposed, not priced", "Chronic Disease Care Program, 990–1,490 / year", "Chronic Care Membership, 1,999 / year or 179 × 12 months"],
    ["<b>Conditional add-ons</b>", "Advice not to include routinely", "Inside tiers as “when indicated”", "6 priced add-ons: Echo 450, ETT 450, CAC 1,100, ARR 300, home sleep test 750, FibroScan 450"],
    ["<b>Corporate offer</b>", "Generic", "329–599 per employee", "CM-1 pitched to 10 target companies"],
    ["<b>Results review</b>", "Follow-up visit in Standard and Premium", "Within 14 days in every package", "Remote (Basic) or in person (Standard, Premium)"],
    ["<b>Target customer and validity</b>", "—", "—", "Stated for every package"],
    ["<b>Medication</b>", "Separate (obesity)", "Always separate", "Always separate"],
], widths=["22%", "22%", "26%", "30%"])

TIER_TXT = {
 "HTN": [
  ("Family-medicine visit, BP, CBC, creatinine/eGFR, ACR, lipids; HbA1c if indicated; written advice. <i>No ECG, no Na/K, no follow-up.</i>",
   "Visit + review within 14 days; creatinine/eGFR, Na/K, urinalysis, ACR; 12-lead ECG; DASH advice and home BP log.",
   "Specialist visit + remote review; creatinine/eGFR, Na/K, lipids, HbA1c, ACR, urinalysis; ECG; written 10-year risk score; HBPM training."),
  ("Adds electrolytes, urinalysis, ECG if indicated, follow-up visit, spoken and written education.",
   "Adds SCORE2, BMI/waist, CBC, HbA1c, lipids, 7-day HBPM, BP re-check at 3 months.",
   "Adds CBC, structured HBPM programme, nurse visit + physician follow-up at 4–6 weeks; ABPM as an add-on."),
  ("Adds ECG, home BP, nutrition education, follow-up + contact.",
   "Consultant; reviews at 14 days, 3 and 6 months; uric acid, TSH; aldosterone/renin, ABPM or Echo when indicated; dietitian.",
   "Consultant; 24-h ABPM and a validated home BP device; dietitian; repeat creatinine/K and uric acid; valid 4 months."),
  "Report B is the cheapest, and at Basic level it covers the most of ESC 2024's baseline work-up. Report A's Basic misses ECG and Na/K. "
  "Only our Premium guarantees ABPM and a home device; Report B's lower price relies on “when indicated”."],
 "DM": [
  ("Initial work-up: visit, HbA1c, FBS, renal + ACR, lipids, basic foot check, eye-referral advice.",
   "Periodic 3–6-month follow-up: visit, HbA1c, FBG, creatinine/eGFR, K⁺; foot inspection; review within 14 days.",
   "Quarterly follow-up visit (15 min), HbA1c and nursing measurements."),
  ("Adds comprehensive foot exam, eye screening, dietitian, follow-up visit, education session.",
   "Initial or annual review: monofilament foot and neuropathy exam, retinal referral, ACR, lipids, LFT/CBC (FIB-4), dietitian, visits at 14 days and 3 months.",
   "Annual review: 2 physician visits, FPG, eGFR, electrolytes, ACR, lipids, LFT, B12, foot exam, retinal photography with remote reading, diabetes educator."),
  ("Adds LFT, neuropathy screen, coordinated eye screening, 3-month follow-up.",
   "Consultant; reviews at 3 and 6 months; B12, TSH, repeat HbA1c, ECG, dilated retinal exam, 2 dietitian sessions.",
   "12-month programme: consultant, HbA1c 4 times a year, full annual review, ECG, dietitian, educator, care coordinator, pre-Ramadan assessment."),
  "Report B and our study split routine follow-up from the annual review, as ADA recommends. Per month, our 12-month programme (≈167 SAR) "
  "is priced the same as Report B's ≈6-month Premium (≈165 SAR). The difference is length, not value."],
 "CVR": [
  ("Visit, basic risk assessment, BP/BMI/waist, lipids, HbA1c/FBS, renal, lifestyle check.",
   "SCORE2/PREVENT, lipids + non-HDL, HbA1c/FBG, creatinine/eGFR, review within 14 days with a plan; ECG only if hypertension or symptoms.",
   "Specialist visit; written 10-year risk report (SCORE2/ASCVD); lipids incl. non-HDL, HbA1c, creatinine/eGFR; remote review."),
  ("SCORE2/ASCVD, ECG if indicated, detailed lifestyle review, follow-up visit.",
   "Adds ACR, hs-CRP, ECG (hypertension or age >40), dietitian, risk re-assessment at 6 months; CAC referral optional.",
   "Adds ACR, Lp(a) once in a lifetime, ECG, in-person review; CAC pathway when indicated."),
  ("Adds non-HDL, ECG, family-history review, plan; cardiology if indicated.",
   "Adds ApoB, Lp(a), LFT, TSH, <i>CAC score for everyone</i>, dietitian, cardiology consultation, follow-ups at 3 and 6 months.",
   "Consultant; ApoB, Lp(a), lipids repeated at 6 months, InBody, dietitian and lifestyle programme; CAC at a preferential price when indicated."),
  "Our cardiovascular line has the lowest Premium price of the three, because CAC stays an add-on. Only our Standard tier includes Lp(a), "
  "in line with NHC/SHA 2025 and ACC/AHA 2026 (“at least once in adulthood”)."],
 "LIP": [
  ("Lipid profile, HbA1c, family-medicine visit.",
   "Visit (family history, SCORE2), lipids + non-HDL, HbA1c, review within 14 days.",
   "Visit; lipids, HbA1c, LFT, creatinine/eGFR; remote follow-up."),
  ("Adds renal, LFT, risk assessment, follow-up.",
   "Adds TSH, LFT, renal; lipid re-check at 8–12 weeks.",
   "45-min physician time; lipids at baseline and on treatment; LFT ×2, TSH, Lp(a), creatinine/eGFR, HbA1c."),
  ("Adds TSH if indicated; ApoB and Lp(a) optional at extra cost.",
   "Consultant; ApoB + Lp(a); dietitian; re-check at 12 weeks; family-screening advice.",
   "Consultant (60 min); 3 lipid profiles, ApoB, Lp(a), dietitian, LFT ×2, TSH."),
  "All three treat a physician-led lipid clinic as a gap. Report B is the cheapest at every tier. Our Standard and Premium tiers add on-treatment re-testing and Lp(a), "
  "but our Premium is 60% above Report B's, which makes it a candidate for price testing."],
 "OBS": [
  ("Visit, BMI, waist, BP, HbA1c, lipids, LFT.",
   "Adds renal, TSH, InBody, STOP-Bang and FIB-4 scores.",
   "Visit, InBody, HbA1c, lipids, LFT, CBC (FIB-4), STOP-BANG, PHQ-2; remote review."),
  ("Adds lifestyle assessment, dietitian, plan, 3-month follow-up.",
   "3 months: monthly physician visits, 3 dietitian sessions, monthly InBody, extended labs.",
   "3 months: 4 visits, 105 min of dietitian time, 4 InBody scans, labs."),
  ("Adds sleep screening and a check of suitability for anti-obesity medication.",
   "6 months: 6 physician visits, 6 dietitian sessions, 6 InBody scans, repeat labs, ultrasound if indicated.",
   "6 months: consultant, 195 min of dietitian time, 7 InBody scans, repeat labs."),
  f"Report B and our study have the same programme structure, but our prices are 50–60% higher. Our net margin at the market price "
  f"({pct(pc['OBS-S']['net'])} for 3 months) leaves room to test our competitive-scenario price."],
}
tier_rows = []
for d, dn in DIS:
    tier_rows.append(f"{dn}")
    txt = TIER_TXT[d]
    for i, (t, tn) in enumerate(TIERS):
        c = f"{d}-{t}"
        tier_rows.append([f"<b>{tn}</b>",
                          f"<div class='pp'>{fmt(pa(c))}</div>{txt[i][0]}",
                          f"<div class='pp'>{fmt(pb(c))}</div>{txt[i][1]}",
                          f"<div class='pp'>{fmt(pc[c]['mkt'])}</div>{txt[i][2]}"])
    tier_rows.append(f"<span class='as'>Assessment</span> {txt[3]}")
s7 = (
    "<h2>7.1 Recommended prices side by side</h2>"
    + "<figure>" + chart_prices()
    + "<figcaption><b>Figure 2.</b> Recommended launch price per package. Our study uses its market-average scenario (competitive and premium scenarios in Section 9). "
      "The grey line spans the lowest to the highest of the three; exact values are in the right-hand columns.</figcaption></figure>"
    + ul([
        f"<b>Report B is the cheapest at every tier</b> (median Basic {fmt(MED['B']['B'])}, Standard {fmt(MED['S']['B'])}, Premium {fmt(MED['P']['B'])} SAR). "
        f"Report A has no low entry point: its median Basic tier ({fmt(MED['B']['A'])}) is above ours ({fmt(MED['B']['O'])}).",
        "<b>Entry and Standard tiers agree within ≈150 SAR</b> for hypertension, cardiovascular risk and lipids. The gaps open in the Premium tiers and in obesity.",
        "<b>Our Premium tiers are the highest for hypertension, diabetes, lipids and obesity</b> because they run longer or include more "
        "(ABPM and a home device; a 12-month diabetes programme; a 6-month obesity programme with more dietitian time). "
        "Our cardiovascular Premium is the cheapest of the three because CAC stays an add-on.",
    ])
    + "<h2>7.2 Portfolio structure</h2>" + port
    + "<h2>7.3 Tier-by-tier content</h2>"
    + "<p>Price in SAR, followed by what the tier includes. Items in italics are the weaknesses discussed in Section 8.</p>"
    + table(["Tier", hdr("A"), hdr("B"), hdr("O")], tier_rows, widths=["10%", "28%", "31%", "31%"], cls="tiers")
)
section("7", "Package portfolio and pricing", s7)

# ---------------------------------------------------------------- 8. Clinical appropriateness
CLIN = [
    ("Baseline 12-lead ECG for every person with hypertension", "ESC 2024 (Class I)", "Premium, or if indicated", "All tiers", "All tiers", "Report A falls short"),
    ("Na/K, creatinine/eGFR, urine ACR in hypertension", "ESC 2024 baseline work-up", "ACR all tiers; Na/K from Standard", "All tiers", "All tiers", "Report A partly"),
    ("Out-of-office BP (HBPM / ABPM)", "ESC 2024, NHC/SHA: confirm the diagnosis", "Home BP in Premium", "HBPM in Standard; ABPM if indicated", "HBPM from Basic; ABPM + device in Premium", "Ours most complete"),
    ("Annual diabetes set: ACR, eGFR, lipids, foot, retina", "ADA 2026; Saudi diabetes guideline 2021", "Yes (eye by referral)", "Yes", "Yes (retinal photography in-house)", "All aligned"),
    ("Vitamin B12 with long-term metformin", "ADA", "—", "Premium", "Standard and Premium", "Ours earlier"),
    ("10-year risk calculator", "ESC 2021 (SCORE2); ACC/AHA 2026 (PREVENT)", "Standard and Premium", "All tiers (SCORE2 / PREVENT)", "All tiers (SCORE2 / Pooled Cohort)", "Update ours to PREVENT"),
    ("Lp(a) at least once in adulthood", "NHC/SHA 2025; ACC/AHA 2026", "Optional add-on", "CV and lipid Premium", "CV and lipid Standard/Premium; CM-1", "Ours closest"),
    ("ApoB in selected patients", "ACC/AHA 2026 (residual risk)", "Optional", "Premium", "Premium", "All aligned"),
    ("hs-CRP", "ACC/AHA 2026: risk enhancer at borderline risk; USPSTF: I", "—", "Routine in CV Standard", "Not routine", "Make optional"),
    ("CAC score", "Selective: intermediate or borderline risk", "Not routine", "Included in CV Premium", "Add-on when indicated", "Report B over-includes"),
    ("Echo, stress test, troponin / CK-MB for asymptomatic people", "USPSTF D/I; ESC", "Not routine", "Not routine", "Not routine", "All aligned"),
    ("Obesity complication screening (FIB-4, STOP-Bang)", "AASLD/EASL; ADA 2026", "Sleep screening in Premium", "All tiers", "All tiers + PHQ-2; FibroScan and sleep test as add-ons", "B and ours aligned"),
    ("Screening kept separate from follow-up", "ADA; good practice", "Recommended", "Diabetes only", "Every line", "Ours most systematic"),
]
s8 = (
    callout("Report B's two deviations — routine hs-CRP and CAC for every Premium client — make its packages look richer but move away from the selective use guidelines recommend. "
            "Report A's hypertension Basic tier is the only design below the guideline minimum. Thirteen choices are checked below, with the ACC/AHA 2026 dyslipidaemia "
            "guideline (13 March 2026) added where it changes the answer. All clinical content still needs sign-off by the centre's medical director.",
            "Clinical bottom line")
    + table(["Test or practice", "Guideline position", hdr("A"), hdr("B"), hdr("O"), "Verdict"], [[f"<b>{r[0]}</b>"] + list(r[1:]) for r in CLIN],
            widths=["20%", "19%", "14%", "15%", "17%", "15%"], cls="clin compact")
)
section("8", "Clinical appropriateness", s8)

# ---------------------------------------------------------------- 9. Costing and margins
ASSUME = [
    ("Physician time", "80–120 SAR per visit (internal cost)", "60–90 SAR per slot (salaried allocation)",
     f"{fmt(STAFF_MIN['PHY'] * 30)} SAR per 30 min specialist; {fmt(STAFF_MIN['PHYC'] * 30)} per 30 min consultant (loaded salary ÷ clinical hours)"),
    ("Dietitian time", "60–100 SAR per consultation", "Retail benchmark 100–160 SAR", f"{fmt(STAFF_MIN['DIET'] * 30)} SAR per 30 min"),
    ("Laboratory tests", "40–60% of retail price", "30–40% of retail price", "Itemised B2B placeholders (e.g. HbA1c 22, lipid profile 20, ACR 25, Lp(a) 65, ApoB 55)"),
    ("Overhead", "Excluded", "Excluded", "35 SAR per in-person visit; 10 SAR per remote visit"),
    ("Marketing and payment fees", "Excluded", "Excluded", "5% + 1.5% of price"),
    ("Margin reported", "Gross, before overhead", "Gross, on direct cost", "Net, after all of the above (direct-cost basis also shown below)"),
    ("Packages costed", "1 (Diabetes Standard)", "15", "16, plus add-ons"),
    ("Scenarios", "Described, not priced", "Competitive / market / premium price", "Competitive / market / premium, minimum price for a 50% margin, sensitivity"),
    ("Format", "Static table", "Static tables", "Editable Excel with formulas"),
]
mrows = []
for d, dn in DIS:
    mrows.append(dn)
    for t, tn in TIERS:
        c = f"{d}-{t}"
        o = OURS[c]
        mrows.append([tn, fmt(pa(c)), fmt(pb(c)), fmt(o["mkt"]), fmt(COST_B[c]), fmt(o["direct"]), pct(GM_B[c]), pct(o["gm_direct"]), f"<b>{pct(o['net'])}</b>"])
s9 = (
    "<h2>9.1 Cost assumptions</h2>"
    + table(["Item", hdr("A"), hdr("B"), hdr("O")], [[f"<b>{r[0]}</b>"] + list(r[1:]) for r in ASSUME], widths=["17%", "22%", "24%", "37%"])
    + "<h2>9.2 Margins on the same basis</h2>"
    + "<p>Gross margin = (price − direct cost) ÷ price, with direct cost covering staff time, tests, diagnostics and consumables. "
      "Report A costs one package only: Diabetes Standard, direct cost 455 SAR at 799 SAR, a 43% gross margin.</p>"
    + table(["Tier", "Price A", "Price B", "Price ours", "Direct cost B", "Direct cost ours", "Gross margin B", "Gross margin ours", "Net margin ours"],
            mrows, widths=["13%", "9%", "9%", "10%", "11%", "12%", "12%", "12%", "12%"], num=(1, 2, 3, 4, 5, 6, 7, 8), cls="money")
    + ul([
        f"<b>On the same basis the two studies agree.</b> At market price, our gross margins are {pct(min(GMO))}–{pct(max(GMO))} and Report B's are {pct(min(GMB))}–{pct(max(GMB))}. "
        f"Our direct cost is higher in {HIGHER_COST} of 15 packages, because we include nursing and education time and more tests.",
        f"<b>Plan with the net figure.</b> After overhead, marketing and payment fees, our net margins fall to {pct(min(NETO))}–{pct(max(NETO))}. "
        "Neither external report shows this step.",
        f"<b>Report B's cardiovascular Premium is probably under-costed.</b> It includes a CAC score within a 280 SAR diagnostics budget, yet CAC retails from 1,380 SAR "
        f"(Lahalak) and our placeholder cost is 700. Its stated {pct(GM_B['CVR-P'])} margin is therefore likely overstated.",
        "<b>Report B allocates little physician time to multi-visit packages.</b> Its hypertension Basic covers two physician contacts with 90 SAR in total, below its own 60–90 SAR per-slot assumption.",
        "<b>All three cost bases are estimates.</b> Replace them with contracted laboratory prices and actual payroll before fixing prices.",
    ])
)
section("9", "Costing and margins", s9)

# ---------------------------------------------------------------- 10. Regulatory
REG = [
    ("Price approval and publication", "Prices “clearly published, including VAT if applicable”", "Submit to MOH for approval and display (Annex 10)",
     "MOH-approved, displayed and published online (Annex 10; press)", "—", "Consistent"),
    ("Promotions and discounts", "Approval “recommended” before large campaigns", "Prior approval; maximum 60 days; 3 per year",
     "Prior approval confirmed; 60 days / 3 per year from older press reports — unverified", "—", "Verify the 60/3 limits in the current Annex 10"),
    ("Free follow-up within 14 days", "—", "Mandatory under MOH patient rights; used for the results review", "Not covered",
     "MOH patient-rights material and press coverage: follow-up in private facilities is free within 14 days of the first consultation", "<b>Adopt</b>"),
    ("Practitioner advertising", "Advertising must be clear and truthful", "No patient photos, superlatives or ads on physicians' personal accounts (MOH, June 2026); fines 10k–100k SAR",
     "Practitioners may not advertise themselves (Art. 10); use the facility name", "June 2026 MOH action against practitioners promoting a facility on personal accounts confirmed (Okaz); fine range not found",
     "Consistent; Report B's fine range unverified"),
    ("Prescription GLP-1 advertising", "—", "SFDA prohibits consumer ads", "No consumer advertising of prescription medicines; MOH monitoring of weight-loss drug ads (Mar 2026)", "—", "Consistent"),
    ("VAT", "Include VAT if applicable", "0% for citizens, 15% for non-Saudis", "The State bears VAT for citizens; 15% for non-Saudis (ZATCA healthcare guideline)", "—",
     "Same effect; use the ZATCA wording"),
    ("Insurance coverage of screening", "—", "CHI/CCHI policies exclude asymptomatic screening, so payment is cash", "Mostly self-pay, but some SME policies (e.g. Bupa Munsha'at) list FBS/HbA1c/lipid screening",
     "—", "Partly conflicting; check payer by payer"),
    ("Licensing and accreditation", "MOH regulations and CBAHI standards", "—", "Licence scope reviewed per service (e.g. ABPM, retinal photography, home visits)", "—", "Complementary"),
    ("Personal data (PDPL)", "—", "—", "Explicit opt-in before marketing reminders", "—", "Only our study covers it"),
]
s10 = (
    callout("MOH patient-rights material states that follow-up in private facilities is free within 14 days of the first consultation. "
            "Design every package so the results review falls inside this window, and price it into the package rather than selling it as a separate visit. "
            "Our study did not cover this rule; Report B did. Other statements below were checked against public sources on " + DATE + ".",
            "Most important addition", "warn")
    + table(["Requirement", hdr("A"), hdr("B"), hdr("O"), "Independent check", "Status / action"], [[f"<b>{r[0]}</b>"] + list(r[1:]) for r in REG],
            widths=["13%", "15%", "18%", "19%", "20%", "15%"], cls="reg compact")
)
section("10", "Regulatory and compliance", s10)

# ---------------------------------------------------------------- 11. Marketing and roadmap
MKT = [
    ("Positioning", "Integrated family-medicine value", "“Compete on clinical integration, not lab price”", "“Physician-led, guideline-based, with real follow-up”"),
    ("Package names", "English + Arabic (the Arabic does not render in the PDF)", "Bilingual name for every tier", "Bilingual brand per line, with taglines"),
    ("Segments", "Diagnosed patients, people at risk, companies", "The same, plus Riyadh corporate wellness", "The same, plus Taakkad graduates and Ramadan readiness"),
    ("Channels", "Website, booking platforms, social media, referrals", "Landing pages, instalments (Tabby/Tamara), B2B", "Paid search, WhatsApp, companies, pharmacies, seasonal calendar"),
    ("Retention", "WhatsApp/SMS 7 days before follow-up", "Recall at day 14, months 3, 6 and 12", "EMR due dates, reminder templates, PDPL consent"),
    ("KPIs", "—", "Package mix ≥45% Standard/Premium; margin audit", "9 KPIs, e.g. upgrade ≥20%, attendance ≥75%, renewal ≥60%, NPS ≥50"),
    ("Roadmap", "Prepare → soft launch (Standard first) → expand", "Lab contract, MOH price submission, EHR templates, VAT billing → training, ad permit → B2B, recall",
     "5 workstreams with owners; launch in two waves; mystery shopping; review at day 60; then Jeddah and Dammam/Khobar"),
]
s11 = (
    table(["Area", hdr("A"), hdr("B"), hdr("O")], [[f"<b>{r[0]}</b>"] + list(r[1:]) for r in MKT], widths=["13%", "25%", "29%", "33%"])
    + "<h2>Worth adopting</h2>"
    + ul([
        "<b>Instalment payment</b> (Report B) for programmes of 1,000 SAR or more — subject to a compliance check of the financing terms.",
        "<b>A package-mix KPI</b> (Report B): Standard and Premium tiers should make up at least 45% of sales, alongside our nine KPIs.",
        "<b>Recall at day 14, then months 3, 6 and 12</b> (Report B), aligned with the free follow-up window and with our EMR due dates.",
        "<b>Corporate price points per employee</b> (Report B, 329–599 SAR) to test against our CM-1 corporate pitch.",
        "<b>Launch Standard tiers first</b> (Report A) — consistent with our wave 1, which leads with the cardiovascular, CM-1, lipid and diabetes lines.",
    ])
)
section("11", "Marketing, operations and roadmap", s11)

# ---------------------------------------------------------------- 12. Quality issues
ISS = [
    "Report A",
    ("A-1", "2,700 SAR diabetes package attributed to Dr. Sulaiman Al Habib", "Price, name and city match Dr. Soliman Fakeeh Hospital (2,700.80), as recorded by Report B and our database", "H"),
    ("A-2", "No source link for any price; “verified from official sources” cannot be checked", "Sources given only as “official websites – December 2026”", "H"),
    ("A-3", "Hypertension Basic tier omits ECG and Na/K", "ESC 2024 baseline work-up (Class I)", "M"),
    ("A-4", "KFSHRC price quoted in USD from a medical-tourism aggregator", "Listing appears on Placidway, not on a KFSHRC price page", "M"),
    ("A-5", "Only one package costed; overhead excluded", "Section 7 of Report A", "M"),
    ("A-6", "Arabic package names render as empty boxes", "Page 14 of Report A (font without Arabic glyphs)", "M"),
    ("A-7", "“Dietitian only in packages of 1,500 SAR or more” is inaccurate", "Dallah 960 (endocrinology + nutrition); Andalusia 555 (Report B)", "L"),
    "Report B",
    ("B-1", f"{CB['N']} prices could not be found in indexed sources although “every entry was verified from official portals”",
     "16 provider links for ≈26 priced providers; no per-price link or access record", "M"),
    ("B-2", "Dallah and Al Hayat listed as hospitals without online prices", "Both publish package prices (our records DM-03/04/06, HTN-05, CVR-17)", "M"),
    ("B-3", "CAC included for every cardiovascular Premium client, within a 280 SAR diagnostics budget", "Selective use in guidelines; CAC retails from 1,380 SAR", "M"),
    ("B-4", "Headline ranges inconsistent", "Gap stated as 350–950 (title), 249–990 (recommendation); integrated range as 399–2,701 (cover) and 299–2,701 (chart)", "L"),
    ("B-5", "Non-linear price axis above 500 SAR; one label overlaps the axis", "Chart on page 5 of Report B", "L"),
    ("B-6", "hs-CRP made routine, citing a class of recommendation that could not be verified", "ACC/AHA 2026 uses it as a risk enhancer at borderline risk; USPSTF: I", "L"),
    ("B-7", "Physician time under-allocated in multi-visit packages", "Hypertension Basic: 2 contacts with 90 SAR in total", "L"),
    "Our study",
    ("O-1", "Prices taken from search-indexed copies of the pages; provider sites were blocked", "Stated in our methodology; mystery shopping planned (Appendix B of our deck)", "M"),
    ("O-2", "Risk equations cite ACC/AHA 2019 (Pooled Cohort Equations)", "Replaced by the ACC/AHA 2026 dyslipidaemia guideline (PREVENT), 13 Mar 2026", "M"),
    ("O-3", "MOH free follow-up within 14 days not covered", "MOH patient-rights material; Report B", "M"),
    ("O-4", "Premium programmes priced well above both external reports", f"{', '.join(TEST)}: both reports at least 20% lower", "M"),
    ("O-5", "Cost inputs are placeholders", "Flagged in the model; contracted laboratory prices and payroll still needed", "M"),
    ("O-6", "Disease burden based on self-reported prevalence only", "IDF 2024: diabetes 23.1% (age-standardised), 44% undiagnosed", "L"),
    ("O-7", "Some Jeddah and Eastern Province providers missing", "Medlab, Wateen, MMC, Al Hilal, Abeer, IMC (from Report B)", "L"),
]
s12 = (
    "<p class='intro'>Specific errors and weaknesses found in each study, our own included, ranked by their effect on decisions.</p>"
    + table(["ID", "Issue", "Evidence", "Severity"], [r if isinstance(r, str) else [f"<b>{r[0]}</b>", r[1], r[2], sev(r[3])] for r in ISS],
            widths=["6%", "44%", "40%", "10%"], cls="iss")
    + "<p class='note'>Severity: <b>High</b> — could lead to a wrong pricing or positioning decision; <b>Medium</b> — weakens a section or needs correction before use; <b>Low</b> — presentation or minor accuracy.</p>"
)
section("12", "Quality issues found", s12)

# ---------------------------------------------------------------- 13. Recommendations
UPD = [
    ("Add PREVENT-ASCVD (ACC/AHA 2026) alongside SCORE2/SCORE2-OP in every risk report; retire the Pooled Cohort references", "Report B", "Medical director", "Days 1–30"),
    ("Put a results-review contact within 14 days into every package, included in the price", "Report B; MOH patient rights", "Operations, regulatory", "Days 1–30"),
    ("Offer hs-CRP as an optional risk marker for borderline or intermediate risk (≥2 mg/L on two occasions)", "Report B, revised with ACC/AHA 2026", "Medical director", "Days 1–30"),
    ("Add IDF 2024 diabetes prevalence (23.1%; 44% undiagnosed) to market sizing", "Report A, verified", "Strategy", "Days 1–30"),
    ("Add the new or disputed competitor prices in Section 13.3 to the mystery-shopping list", "Reports A and B", "Marketing", "Days 1–30"),
    ("Get Lp(a) and ApoB quotes from at least two reference laboratories; update LAB_LPA and LAB_APOB in the model", "Report B (Wareed Lp(a) 150 retail)", "Finance", "Days 1–30"),
    ("Test the competitive-scenario price for " + ", ".join(TEST) + " in the soft launch; show the monthly equivalent", "This review", "Commercial", "Days 31–90"),
    ("Offer instalments for programmes of 1,000 SAR or more, after a compliance check", "Report B", "Finance, legal", "Days 31–60"),
]
trows = []
for c in TEST:
    o = OURS[c]
    months = {"HTN-P": 4, "DM-P": 12, "OBS-S": 3, "OBS-P": 6}.get(c)
    pm = f"{fmt(o['mkt'] / months)} / {fmt(o['comp'] / months)}" if months else "—"
    trows.append([f"<b>{c}</b>", fmt(o["mkt"]), fmt(pa(c)), fmt(pb(c)), f"{(1 - max(pa(c), pb(c)) / o['mkt']) * 100:.0f}%",
                  fmt(o["comp"]), pct(o["net"]), pct(o["net_comp"]), pm])
s13 = (
    callout("Keep our study as the base case: the 16-package portfolio with membership and add-ons, the positioning, the clinical rules and the cost model. "
            "Absorb the eight updates below, verify the disputed items, and let the soft launch decide the premium price points.", "Recommendation", "lead")
    + "<h2>13.1 Eight updates to our study</h2>"
    + table(["#", "Update", "Insight from", "Owner", "When"], [[str(i + 1)] + list(u) for i, u in enumerate(UPD)], widths=["4%", "52%", "18%", "14%", "12%"])
    + "<h2>13.2 Premium price tests</h2>"
    + "<p>Rule: both external reports price the package at least 20% below our market-scenario price. "
      "The content stays the same; the test shows whether our longer programmes justify the difference.</p>"
    + table(["Package", "Ours (market)", "A", "B", "Gap to higher of A/B", "Ours (competitive)", "Net margin, market", "Net margin, competitive", "Per month, market / competitive"],
            trows, widths=["9%", "10%", "8%", "8%", "12%", "12%", "12%", "13%", "16%"], num=(1, 2, 3, 4, 5, 6, 7), cls="money")
    + "<h2>13.3 Verification list before launch</h2>"
    + table(["#", "Item to verify", "Method", "Owner"], [[str(i + 1)] + list(v) for i, v in enumerate(VER)], widths=["4%", "62%", "20%", "14%"])
    + "<h2>13.4 What not to adopt</h2>"
    + ul(["CAC included for every cardiovascular Premium client (Report B) — keep it an add-on for indicated patients.",
          "A hypertension Basic tier without ECG and electrolytes (Report A).",
          "Unverified prices in the benchmark statistics — keep them in the verification list until confirmed.",
          "“0% VAT” wording — use the ZATCA formulation.",
          "Report A's prices as benchmarks."], "cross")
)
section("13", "Recommendations and next steps", s13)

# ---------------------------------------------------------------- Appendix A — sources
SRC = [
    ("Regulation", [
        ("MOH — patient rights (free follow-up within 14 days)", "https://www.moh.gov.sa/HealthAwareness/Rights/Pages/26.aspx"),
        ("Okaz — patient rights in private health facilities", "https://www.okaz.com.sa/ampArticle/2150734"),
        ("Al Watan — patient rights coverage", "https://www.alwatan.com.sa/article/1159606"),
        ("Okaz — MOH action on practitioners promoting a facility on personal accounts (June 2026)", "https://www.okaz.com.sa/local/saudi-arabia/2253267"),
        ("Al Watan — advertising content conditions (Article 7)", "https://www.alwatan.com.sa/article/1160286"),
        ("MOH — Annex 10: discounts, promotions and advertising", "https://www.moh.gov.sa/eServices/Licences/Documents/10.pdf"),
        ("ZATCA — healthcare sector VAT guideline", "https://zatca.gov.sa/en/HelpCenter/guidelines/Documents/Guideline-For-the-Healthcare-Sector-under-VAT-Provisions.pdf"),
    ]),
    ("Clinical guidelines", [
        ("ACC — ACC/AHA issue updated guideline for managing lipids (13 Mar 2026)", "https://www.acc.org/About-ACC/Press-Releases/2026/03/13/18/01/ACCAHA-Issue-Updated-Guideline-for-Managing-Lipids-Cholesterol"),
        ("AHA Newsroom — updated dyslipidaemia guideline", "https://newsroom.heart.org/news/accaha-issue-updated-guideline-for-managing-lipids-cholesterol"),
        ("AHA — hsCRP toolkit for professionals", "https://professional.heart.org/en/-/media/PHD-Files/Education/hsCRP-Toolkit-for-Professionals.pdf"),
        ("ACC — Prioritizing Health: hsCRP (Dec 2025)", "https://www.acc.org/Latest-in-Cardiology/Articles/2025/12/01/01/Prioritizing-Health-hsCRP"),
        ("NHC/SHA 2025 CVD prevention and risk assessment", "https://pmc.ncbi.nlm.nih.gov/articles/PMC12971116/"),
    ]),
    ("Disease burden", [
        ("IDF Diabetes Atlas — Saudi Arabia", "https://diabetesatlas.org/data-by-location/country/saudi-arabia/"),
        ("Arab News — 2.3 million Saudi adults with undiagnosed diabetes", "https://www.arabnews.pk/saudi-arabia/saudi-arabia-steps-up-diabetes-prevention-efforts-as-23m-adults-remain-undiagnosed-3007146"),
    ]),
    ("Competitor prices", [
        ("Dr. Soliman Fakeeh Hospital — Adult Diabetes Screening Package", "https://en.dsfhjeddah.fakeeh.care/health-packages/adult-diabetes-screening-package"),
        ("Raha Health — laboratory packages", "https://rahahealth.com.sa/en/medical_analysis/2/75"),
        ("Placidway — KFSHRC cardiac risk assessment listing", "https://www.placidway.com/package/8699/Cardiac-Risk-Assessment-Package-in-Riyadh-Saudi-Arabia-at-KFSHRC"),
        ("Abeer Medical Group — promotions", "https://abeergroup.com/ksa/News/august-promotions-.html"),
        ("Lahalak — coronary calcium scoring (CT)", "https://lahalak.sa/en/medical-service/coronary-calcium-scoring-ct-scan-854"),
        (f"Our competitor database ({N_REC} records, one source link each)", "competitor_database.csv / competitor_database_EN.csv"),
    ]),
]
s_app = ("<h2>Documents reviewed</h2>" + ul([
    "<b>Report A</b> — “Comprehensive Market Research: Chronic Disease Packages & Preventive Cardiovascular Screening in the Kingdom of Saudi Arabia”, 15 pages, December 2026 (supplied by the client).",
    "<b>Report B</b> — “Saudi Private Clinics Can Capture a 350–950 SAR Clinical Value Gap Between Discount Labs and Executive Hospital Checkups”, 15 pages, December 2026 (supplied by the client).",
    "<b>Our study</b> — README.md (Arabic report), Saudi_Chronic_Care_Packages_Market_Study_EN.pdf (72-slide deck), competitor_database.csv, cost_pricing_model.xlsx.",
]))
s_app += "".join(f"<h2>{g}</h2>" + ol([(link(u, t) if u.startswith("http") else f"{t} — <i>{u}</i>") + (f"<div class='url'>{u}</div>" if u.startswith("http") else "") for t, u in items], "src")
                for g, items in SRC)
section("Appendix A", "Sources used in this review", s_app, kicker="Appendix A")

# ============================================================== cover + contents
def cover():
    cards = ""
    info = {
        "A": ("External AI study", "15-page report", ["≈16 prices, 10 providers", "No source links", "1 package costed"],
              "Confirms the strategy; not a price source"),
        "B": ("External AI study", "15-page report", ["≈45 prices, ≈26 providers", "22 source links", "15 packages costed"],
              "Useful and current; verify new prices"),
        "O": ("This project", "Report, deck, database, model", [f"{N_REC} records, {N_PROV} providers", "A link for every record", "16 packages + add-ons costed"],
              "Base case; update in 8 places"),
    }
    for s in "ABO":
        sub, fmt_, facts, verdict = info[s]
        cards += (f"<div class='card'><div class='ch'>{mk(s)}<b>{SER[s][0]}</b></div><div class='cs'>{sub} · {fmt_}</div>"
                  + "".join(f"<div class='cf'>{f}</div>" for f in facts) + f"<div class='cv'>{verdict}</div></div>")
    return f"""<section class='cover'>
<div class='band'>
  <div class='ck'>Comparative review · December 2026</div>
  <div class='ct1'>Comparative Review of<br>Three Market Studies</div>
  <div class='ct2'>Chronic Disease &amp; Preventive Cardiovascular Packages — Saudi Arabia</div>
  <div class='bar'></div>
  <div class='ct3'>Two external AI-generated studies compared with our study on evidence, competitor prices, package design, clinical appropriateness, costing, regulation and go-to-market.</div>
</div>
<div class='cards'>{cards}</div>
<div class='brief'>
  <div class='bh'>In brief</div>
  <div class='bl'><span class='bn'>1</span><div><b>Same strategy.</b> All three studies point to physician-led, guideline-based packages with structured follow-up, priced between laboratory panels and hospital executive check-ups.</div></div>
  <div class='bl'><span class='bn'>2</span><div><b>Different evidence.</b> {CB['C']} of Report B's {CB['n']} price claims match our database; Report A cites no sources and misattributes its highest price.</div></div>
  <div class='bl'><span class='bn'>3</span><div><b>Our study stays the base case</b>, with eight updates from the other reports — including the 2026 ACC/AHA risk equations and the MOH free follow-up within 14 days.</div></div>
</div>
<table class='meta'><tr><th>Prepared for</th><td>Private medical centre — management team</td></tr>
<tr><th>Date</th><td>{DATE}</td></tr>
<tr><th>Scope</th><td>Hypertension · Diabetes · Cardiovascular risk · Dyslipidaemia · Obesity — Riyadh first, then Jeddah, Eastern Province, Makkah and Madinah</td></tr>
<tr><th>Classification</th><td>Confidential — internal decision-making</td></tr></table>
</section>"""


def contents(pages):
    rows = ""
    for num, title, _ in SECTIONS:
        n = num if num.isdigit() else "A"
        pg = pages.get(title, "")
        rows += f"<div class='toc-row{' app' if not num.isdigit() else ''}'><span class='tn'>{n}</span><span class='tt'>{title}</span><span class='dots'></span><span class='tp'>{pg}</span></div>"
    guide = table(["", "What it is", "Marker used in charts and tables"], [
        ["<b>Report A</b>", "External AI-generated study, 15 pages (supplied by the client)", mk("A") + "Blue square"],
        ["<b>Report B</b>", "External AI-generated study, 15 pages (supplied by the client)", mk("B") + "Orange diamond"],
        ["<b>Our study</b>", "This project's study: Arabic report, 72-slide English deck, database and cost model", mk("O") + "Green circle"],
    ], widths=["16%", "56%", "28%"], cls="legend")
    return (f"<section class='toc'><div class='kicker'>Contents</div><h1 class='tochead'>Contents</h1>{rows}"
            f"<h2>Reading guide</h2>{guide}"
            "<p class='note'>All prices are in Saudi riyals (SAR) as published, before VAT unless stated. “Our study” prices are the market-average scenario unless stated. "
            "Ratings and price-check statuses are defined in Section 2.</p></section>")


CSS = """
@page { size: A4; margin: 24mm 17mm 19mm 17mm;
  @top-left { content: "Comparative Review of Three Market Studies"; font: 500 7.2pt Inter; color: #6b7a89;
              vertical-align: bottom; padding-bottom: 3.2mm; border-bottom: .6pt solid #d3dbe3; }
  @top-right { content: "4 December 2026"; font: 500 7.2pt Inter; color: #6b7a89; vertical-align: bottom; padding-bottom: 3.2mm; border-bottom: .6pt solid #d3dbe3; }
  @bottom-left { content: "Confidential — internal decision-making"; font: 500 7.2pt Inter; color: #8795a3; vertical-align: top; padding-top: 4mm; }
  @bottom-right { content: "Page " counter(page) " of " counter(pages); font: 600 7.2pt Inter; color: #0B3954; vertical-align: top; padding-top: 4mm; }
}
@page cover { margin: 0; @top-left { content: none } @top-right { content: none } @bottom-left { content: none } @bottom-right { content: none } }
* { box-sizing: border-box; }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { margin: 0; font-family: Inter, 'DejaVu Sans', sans-serif; font-size: 9.1pt; line-height: 1.45; color: #1d2733; font-variant-ligatures: no-contextual; }
a { color: #1b62b3; text-decoration: none; }
b { font-weight: 600; }
.sec, .toc { break-before: page; }
.kicker { font-size: 7.6pt; font-weight: 700; letter-spacing: .14em; text-transform: uppercase; color: #0F7C7C; margin-bottom: 2mm; }
h1 { font-size: 20pt; line-height: 1.15; font-weight: 700; color: #0B3954; margin: 0 0 5mm; padding-bottom: 3mm; border-bottom: 2.2pt solid #0F7C7C; letter-spacing: -.01em; }
h2 { font-size: 11.6pt; font-weight: 650; color: #0B3954; margin: 6.5mm 0 2.6mm; break-after: avoid; }
h3 { font-size: 9.6pt; font-weight: 650; color: #0B3954; margin: 4mm 0 2mm; break-after: avoid; }
p { margin: 0 0 2.6mm; }
p.intro { font-size: 9.8pt; color: #33414f; margin-bottom: 4mm; }
.note { font-size: 7.6pt; color: #5b6b7b; margin-top: 2mm; }
ul, ol { margin: 0 0 3mm; padding-left: 5mm; }
li { margin: 0 0 1.6mm; }
ol.num { padding-left: 0; list-style: none; counter-reset: n; }
ol.num > li { counter-increment: n; position: relative; padding-left: 8mm; margin-bottom: 2.4mm; }
ol.num > li::before { content: counter(n); position: absolute; left: 0; top: .1mm; width: 5.2mm; height: 5.2mm; border-radius: 50%;
  background: #0B3954; color: #fff; font-size: 7.4pt; font-weight: 700; text-align: center; line-height: 5.2mm; }
ul.tick, ul.cross { list-style: none; padding-left: 0; }
ul.tick li, ul.cross li { position: relative; padding-left: 5.5mm; }
ul.tick li::before { content: "✓"; position: absolute; left: 0; color: #0d7a52; font-weight: 700; }
ul.cross li::before { content: "✕"; position: absolute; left: 0; color: #b23a2e; font-weight: 700; }
.grid2 { display: grid; grid-template-columns: 1fr 1fr; gap: 6mm; }
.grid2 > div > h3:first-child { margin-top: 3mm; }
.callout { background: #eef6f6; border-left: 3pt solid #0F7C7C; padding: 3mm 4mm; margin: 2mm 0 4mm; break-inside: avoid; }
.callout .ct { font-size: 7.4pt; font-weight: 700; text-transform: uppercase; letter-spacing: .12em; color: #0F7C7C; margin-bottom: 1.2mm; }
.callout.lead { background: #0B3954; color: #fff; border-left-color: #5fd0c2; font-size: 9.8pt; line-height: 1.5; }
.callout.lead .ct { color: #7fe0d4; }
.callout.lead b { color: #fff; }
.callout.warn { background: #fff6e5; border-left-color: #d99a00; }
.callout.warn .ct { color: #946200; }
table { width: 100%; border-collapse: collapse; margin: 0 0 3.5mm; font-size: 7.9pt; line-height: 1.38; table-layout: fixed; }
thead { display: table-header-group; }
th { background: #0B3954; color: #fff; font-weight: 600; text-align: left; padding: 1.9mm 2mm; vertical-align: bottom; font-size: 7.7pt; }
td { padding: 1.7mm 2mm; border-bottom: .5pt solid #dde3ea; vertical-align: top; }
tbody tr:nth-child(even) td { background: #f6f8fa; }
tr { break-inside: avoid; }
td.n, th.n { text-align: right; }
tr.grp td { background: #e6eef4 !important; color: #0B3954; font-weight: 700; font-size: 7.9pt; padding-top: 1.6mm; padding-bottom: 1.6mm; }
.tiers tr.grp:has(.as) td, tr.grp td:has(.as) { background: #fbf8ee !important; font-weight: 400; color: #2c3a47; font-size: 7.8pt; }
.as { display: inline-block; font-size: 6.6pt; font-weight: 700; text-transform: uppercase; letter-spacing: .08em; color: #8a6200; margin-right: 1.5mm; }
.pp { font-weight: 700; color: #0B3954; font-size: 8.6pt; margin-bottom: .6mm; }
table.kpi td:first-child { color: #0B3954; }
table.kpi tr:last-child td { background: #eef6f6 !important; font-weight: 600; }
.mk { display: inline-block; width: 7pt; height: 7pt; margin-right: 1.6mm; vertical-align: -.2pt; background: var(--c); }
.mk.ci { border-radius: 50%; }
.mk.sq { border-radius: 1.2pt; }
.mk.di { transform: rotate(45deg) scale(.86); border-radius: .8pt; }
th .mk { outline: 1pt solid #fff; }
.chip { display: inline-block; font-size: 6.9pt; font-weight: 700; padding: .4mm 1.6mm; border-radius: 6pt; white-space: nowrap; }
.chip .dots { letter-spacing: -.5pt; margin-right: 1.2mm; font-size: 6.4pt; }
.chip.s { background: #dff3ea; color: #0b6b45; }
.chip.a { background: #fff0cc; color: #855a00; }
.chip.l { background: #fde3e0; color: #a3291c; }
.chip.g { background: #e9edf1; color: #4b5a68; }
.ev { font-size: 7.4pt; color: #3e4c5a; margin-top: .9mm; }
.legend .ev { display: none; }
.tally { font-size: 7.4pt; font-weight: 600; color: #0B3954; }
table.score tr:last-child td, table.fit tr:last-child td { background: #eef6f6 !important; }
.ag { display: inline-block; width: 100%; text-align: center; font-weight: 700; font-size: 9pt; }
.ag.y { color: #0d7a52; } .ag.p { color: #b07800; } .ag.n { color: #9aa5b1; }
table.agree td:nth-child(3), table.agree td:nth-child(4), table.agree td:nth-child(5),
table.agree th:nth-child(3), table.agree th:nth-child(4), table.agree th:nth-child(5) { text-align: center; }
.stat { display: inline-block; font-size: 6.7pt; font-weight: 700; color: #1d2733; padding: .3mm 1.5mm .3mm 3.4mm; border-radius: 5pt; background: #f0f2f5; position: relative; white-space: nowrap; }
.stat::before { content: ""; position: absolute; left: 1.2mm; top: 50%; width: 4.4pt; height: 4.4pt; margin-top: -2.2pt; border-radius: 50%; background: var(--c); }
.sw { margin-top: 1mm; }
table.cc { font-size: 7.4pt; }
table.cc td:first-child, table.iss td:first-child { color: #6b7a89; }
figure { margin: 2mm 0 4.5mm; break-inside: avoid; }
figcaption { font-size: 7.5pt; color: #4b5a68; margin-top: 2mm; line-height: 1.4; }
svg text { font-family: Inter, sans-serif; font-variant-ligatures: no-contextual; }
svg .lg { font-size: 10px; fill: #1d2733; }
svg .yl { font-size: 11px; font-weight: 600; fill: #1d2733; }
svg .ys { font-size: 9px; fill: #6b7a89; }
svg .vl { font-size: 10.5px; font-weight: 700; }
svg .tk { font-size: 9px; fill: #6b7a89; }
svg .ax { stroke: #c4ccd5; stroke-width: 1; }
svg .grid { stroke: #e7ebef; stroke-width: 1; }
svg .rowl { stroke: #f1f3f6; stroke-width: 1; }
svg .span { stroke: #c4ccd5; stroke-width: 2; stroke-linecap: round; }
svg .gh { font-size: 10px; font-weight: 700; fill: #0B3954; }
svg .rl { font-size: 10px; fill: #33414f; }
svg .val { font-size: 9.5px; fill: #33414f; }
svg .val.strong { font-weight: 700; fill: #0B3954; }
svg .ch { font-size: 9px; font-weight: 700; fill: #6b7a89; }
ol.src li { margin-bottom: 1.8mm; break-inside: avoid; }
ol.src li::marker { font-variant-numeric: normal; font-variant-ligatures: no-contextual; }
li::marker { font-variant-numeric: normal; }
tr.grp { break-after: avoid; }
table.compact { font-size: 7.6pt; }
table.compact td { padding: 1.3mm 1.8mm; }
.cover .brief { margin: 9mm 20mm 0; }
.cover .brief .bh { font-size: 7.6pt; font-weight: 700; letter-spacing: .14em; text-transform: uppercase; color: #0F7C7C; margin-bottom: 2.5mm; }
.cover .brief .bl { display: flex; gap: 3mm; font-size: 9pt; line-height: 1.45; margin-bottom: 2.4mm; color: #2c3a47; }
.cover .brief .bn { flex: 0 0 5mm; height: 5mm; border-radius: 50%; background: #0B3954; color: #fff; font-size: 7.2pt; font-weight: 700; text-align: center; line-height: 5mm; margin-top: .3mm; }
.url { font-size: 6.6pt; color: #7a8896; word-break: break-all; }
/* cover */
.cover { page: cover; height: 297mm; position: relative; background: #fff; }
.cover .band { background: #0B3954; color: #fff; padding: 34mm 20mm 16mm; height: 150mm; position: relative; }
.cover .band::after { content: ""; position: absolute; right: 0; top: 0; width: 62mm; height: 150mm;
  background: linear-gradient(160deg, rgba(15,124,124,.55), rgba(15,124,124,0) 70%); }
.cover .ck { font-size: 8.4pt; font-weight: 700; letter-spacing: .18em; text-transform: uppercase; color: #7fe0d4; margin-bottom: 9mm; }
.cover .ct1 { font-size: 31pt; line-height: 1.1; font-weight: 750; letter-spacing: -.015em; position: relative; z-index: 1; }
.cover .ct2 { font-size: 13.5pt; font-weight: 500; color: #d6e4ef; margin-top: 6mm; position: relative; z-index: 1; }
.cover .bar { width: 22mm; height: 2.4pt; background: #5fd0c2; margin: 9mm 0 6mm; }
.cover .ct3 { font-size: 10pt; color: #c7d6e3; max-width: 135mm; line-height: 1.5; position: relative; z-index: 1; }
.cover .cards { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 5mm; padding: 0 20mm; margin-top: -16mm; position: relative; z-index: 2; }
.cover .card { background: #fff; border: .6pt solid #d6dee6; border-top: 3pt solid #0F7C7C; padding: 4.5mm 4.5mm 4mm; box-shadow: 0 2mm 5mm rgba(11,57,84,.10); }
.cover .card .ch { font-size: 11pt; color: #0B3954; margin-bottom: 1mm; }
.cover .card .cs { font-size: 7.4pt; color: #6b7a89; margin-bottom: 3mm; }
.cover .card .cf { font-size: 8.2pt; padding: 1.2mm 0; border-bottom: .5pt solid #edf0f3; }
.cover .card .cv { font-size: 8.2pt; font-weight: 600; color: #0F7C7C; margin-top: 3mm; }
.cover table.meta { position: absolute; left: 20mm; right: 20mm; bottom: 18mm; width: auto; font-size: 8.4pt; }
.cover table.meta th { background: none; color: #6b7a89; font-weight: 600; width: 34mm; padding: 1.6mm 0; border-bottom: .5pt solid #e3e8ed; font-size: 8pt; }
.cover table.meta td { padding: 1.6mm 0; background: none !important; }
/* contents */
.tochead { margin-bottom: 4mm; }
.toc-row { display: flex; align-items: baseline; padding: 2.1mm 0; border-bottom: .5pt solid #e7ebef; font-size: 10.2pt; }
.toc-row .tn { width: 10mm; font-weight: 700; color: #0F7C7C; }
.toc-row .tt { font-weight: 500; color: #0B3954; }
.toc-row .dots { flex: 1; border-bottom: .8pt dotted #b7c2cc; margin: 0 2mm 1.2mm; }
.toc-row .tp { width: 10mm; text-align: right; font-weight: 600; color: #0B3954; }
.toc-row.app { margin-top: 2mm; }
"""


def build_html(pages):
    body = cover() + contents(pages) + "<main>" + "".join(s[2] for s in SECTIONS) + "</main>"
    return ("<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'>"
            "<title>Comparative Review of Three Market Studies — Saudi Chronic Disease &amp; Preventive Cardiovascular Packages</title>"
            f"<style>{CSS}</style></head><body>{body}</body></html>")


def render(html_path, pdf_path):
    out = subprocess.run(["node", os.path.join(HERE, "render_report.js"), html_path, pdf_path], capture_output=True, text=True)
    if out.returncode != 0:
        raise SystemExit(out.stderr)
    return out.stdout.strip()


def find_pages(pdf_path):
    import pdfplumber
    pages = {}
    with pdfplumber.open(pdf_path) as pdf:
        texts = [(p.extract_text() or "").splitlines() for p in pdf.pages]
    for _, title, _ in SECTIONS:
        for i, lines in enumerate(texts[2:], start=3):
            if title in [ln.strip() for ln in lines[:6]]:
                pages[title] = i
                break
    return pages, len(texts)


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else "."
    final_pdf = sys.argv[2] if len(sys.argv) > 2 else os.path.join(out_dir, "comparison.pdf")
    html_path = os.path.join(out_dir, "comparison.html")
    pages = {}
    for _ in range(3):
        with open(html_path, "w", encoding="utf-8") as fh:
            fh.write(build_html(pages))
        log = render(html_path, final_pdf)
        new, n = find_pages(final_pdf)
        if new == pages:
            break
        pages = new
    missing = [t for _, t, _ in SECTIONS if t not in pages]
    print(log)
    print(f"{final_pdf}: {n} pages; sections: {pages}; missing: {missing}")


if __name__ == "__main__":
    main()
