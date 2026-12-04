# -*- coding: utf-8 -*-
"""Build competitor_database.csv and cost_pricing_model.xlsx.

Usage:  python3 build_model.py [output_dir]
"""
import csv, json, os, statistics, sys
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.formula import ArrayFormula
from openpyxl.comments import Comment

import competitors_data as C
import model_data as M

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..")
XLSX = os.path.join(OUT, "cost_pricing_model.xlsx")
CSV = os.path.join(OUT, "competitor_database.csv")

FONT = "Arial"
F_BASE = Font(name=FONT, size=10)
F_BOLD = Font(name=FONT, size=10, bold=True)
F_HEAD = Font(name=FONT, size=10, bold=True, color="FFFFFF")
F_TITLE = Font(name=FONT, size=14, bold=True, color="0B4F6C")
F_INPUT = Font(name=FONT, size=10, color="0000FF")
F_LINK = Font(name=FONT, size=10, color="008000")
FILL_HEAD = PatternFill("solid", fgColor="0B4F6C")
FILL_INPUT = PatternFill("solid", fgColor="FFFF00")
FILL_TOTAL = PatternFill("solid", fgColor="E8F1F5")
THIN = Side(style="thin", color="BFBFBF")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WRAP = Alignment(wrap_text=True, vertical="top")
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
SAR = '#,##0;(#,##0);"-"'
SAR2 = '#,##0.00;(#,##0.00);"-"'
PCT = '0.0%;(0.0%);"-"'


def header(ws, row, labels, widths=None):
    for i, lab in enumerate(labels, start=1):
        c = ws.cell(row=row, column=i, value=lab)
        c.font, c.fill, c.alignment, c.border = F_HEAD, FILL_HEAD, CENTER, BORDER
    if widths:
        for i, w in enumerate(widths, start=1):
            ws.column_dimensions[get_column_letter(i)].width = w
    ws.row_dimensions[row].height = 32


def cell(ws, r, c, v, font=F_BASE, fmt=None, fill=None, align=WRAP):
    x = ws.cell(row=r, column=c, value=v)
    x.font, x.alignment, x.border = font, align, BORDER
    if fmt:
        x.number_format = fmt
    if fill:
        x.fill = fill
    return x


def title(ws, text, sub=None):
    ws["A1"] = text
    ws["A1"].font = F_TITLE
    if sub:
        ws["A2"] = sub
        ws["A2"].font = Font(name=FONT, size=9, italic=True, color="595959")


wb = Workbook()

# ------------------------------------------------------------------ README
ws = wb.active
ws.title = "README"
ws.sheet_view.rightToLeft = True
ws.column_dimensions["A"].width = 120
lines = [
    ("نموذج تكلفة وتسعير باقات الأمراض المزمنة والوقاية القلبية الوعائية", F_TITLE),
    ("تاريخ الإعداد: 2026-12-04 — يرافق تقرير الدراسة السوقية (README.md في نفس المجلد).", F_BASE),
    ("", F_BASE),
    ("كيف تستخدم النموذج", F_BOLD),
    ("1) ورقة Staff: أدخل التكلفة الشهرية المحمّلة الفعلية لكل فئة (راتب + بدلات + تأمينات + تراخيص) وعدد الساعات السريرية المنتجة شهرياً.", F_BASE),
    ("2) ورقة Inputs: استبدل كل تكلفة وحدة في الخلايا الصفراء بسعر المختبر المتعاقد معه (B2B) وتكاليفك الفعلية. القيم الحالية افتراضات توضيحية وليست أسعار شراء فعلية.", F_BASE),
    ("3) ورقة Params: نسب التسويق ورسوم الدفع وهامش الربح المستهدف.", F_BASE),
    ("4) ورقة BOM: مكونات كل باقة والكمية (دقائق/تحاليل/زيارات). عدّل الكميات (العمود E) لتطابق بروتوكولك.", F_BASE),
    ("5) ورقة Pricing: تُحسب التكلفة المباشرة تلقائياً، وتُقارن بثلاثة أسعار (تنافسي / متوسط السوق / متميز) يمكنك تعديلها، مع الهامش والحد الأدنى للسعر لبلوغ الهامش المستهدف.", F_BASE),
    ("6) ورقة AddOns: الفحوصات المشروطة (Echo, Stress test, CAC…) تُباع كإضافات عند الاستطباب فقط وليست ضمن السعر الأساسي.", F_BASE),
    ("7) ورقتا Competitors وBenchmarks: قاعدة بيانات المنافسين والإحصاءات السعرية المحسوبة منها بالصيغ.", F_BASE),
    ("", F_BASE),
    ("دليل الألوان", F_BOLD),
    ("خلية صفراء بخط أزرق = مُدخل يجب مراجعته/تعبئته. خط أسود = صيغة محسوبة. خط أخضر = رابط من ورقة أخرى.", F_BASE),
    ("", F_BASE),
    ("تنبيهات مهمة", F_BOLD),
    ("• جميع تكاليف الوحدات وتكاليف الكوادر الافتراضية تقديرية للتوضيح فقط؛ لا تعتمد عليها قبل استبدالها بأسعارك الفعلية.", F_BASE),
    ("• أسعار المنافسين مأخوذة من صفحات مفهرسة بتاريخ 2026-12-04 وقد تكون عروضاً مؤقتة أو قديمة؛ عمود مستوى الموثوقية يوضح ذلك (أ/ب/ج)، والفئة (ج) مستبعدة من الإحصاءات.", F_BASE),
    ("• أسعار الأدوية (GLP-1) غير مشمولة في أي باقة وتُعرض منفصلة في التقرير.", F_BASE),
    ("• ضريبة القيمة المضافة: تتحمل الدولة الضريبة على الخدمات الصحية الخاصة للمواطنين، ويدفع غير السعوديين 15% (دليل هيئة الزكاة والضريبة والجمارك للقطاع الصحي). الأسعار في النموذج قبل الضريبة.", F_BASE),
    ("• أي خصم أو عرض ترويجي يتطلب موافقة مسبقة من وزارة الصحة (المرفق 10 من اللائحة التنفيذية لنظام المؤسسات الصحية الخاصة).", F_BASE),
    ("", F_BASE),
    ("الهامش في ورقة Pricing محسوب على التكلفة الكاملة (وقت الكوادر + التشغيل + المستلزمات). عمود \"الهامش النقدي\" يستبعد وقت الكوادر والتشغيل الثابت ليعكس الربحية الحدّية عند وجود طاقة غير مستغلة.", F_BASE),
]
for i, (t, f) in enumerate(lines, start=1):
    c = ws.cell(row=i, column=1, value=t)
    c.font, c.alignment = f, Alignment(wrap_text=True, vertical="top")

# ------------------------------------------------------------------ Staff
ws = wb.create_sheet("Staff")
ws.sheet_view.rightToLeft = True
title(ws, "تكلفة الكوادر لكل دقيقة", "عدّل الخلايا الصفراء بالتكلفة الفعلية")
header(ws, 3, ["الرمز", "الفئة", "التكلفة الشهرية المحمّلة (ريال)", "الساعات السريرية المنتجة/شهر", "التكلفة لكل دقيقة (ريال)", "الأساس/الملاحظة"],
       [10, 52, 22, 22, 20, 90])
staff_row = {}
for i, (code, role, monthly, hours, note) in enumerate(M.STAFF):
    r = 4 + i
    staff_row[code] = r
    cell(ws, r, 1, code)
    cell(ws, r, 2, role)
    cell(ws, r, 3, monthly, F_INPUT, SAR, FILL_INPUT)
    cell(ws, r, 4, hours, F_INPUT, "#,##0", FILL_INPUT)
    cell(ws, r, 5, f"=IF(D{r}>0,C{r}/D{r}/60,0)", F_BASE, SAR2)
    cell(ws, r, 6, note)

# ------------------------------------------------------------------ Params
ws = wb.create_sheet("Params")
ws.sheet_view.rightToLeft = True
title(ws, "معايير عامة")
header(ws, 3, ["الرمز", "البند", "القيمة", "الملاحظة"], [14, 60, 14, 50])
param_cell = {}
for i, (code, name, val, note) in enumerate(M.PARAMS):
    r = 4 + i
    param_cell[code] = f"Params!$C${r}"
    cell(ws, r, 1, code)
    cell(ws, r, 2, name)
    cell(ws, r, 3, val, F_INPUT, PCT, FILL_INPUT)
    cell(ws, r, 4, note)
VAR = f"({param_cell['MKT_PCT']}+{param_cell['PAY_PCT']})"

# ------------------------------------------------------------------ Inputs
ws = wb.create_sheet("Inputs")
ws.sheet_view.rightToLeft = True
title(ws, "تكاليف الوحدات (افتراضات قابلة للتعديل)", "القيم الصفراء افتراضات توضيحية – استبدلها بأسعار المختبر المتعاقد معه وتكاليفك الفعلية")
header(ws, 3, ["الرمز", "البند", "المجموعة", "الوحدة", "تكلفة الوحدة (ريال)", "الأساس", "سعر تجزئة مرصود في السوق (ريال)", "مصدر سعر التجزئة"],
       [12, 52, 12, 10, 18, 52, 34, 60])
item_row = {}
for i, (code, name, grp, unit, cost, note, retail, url) in enumerate(M.ITEMS):
    r = 4 + i
    item_row[code] = r
    cell(ws, r, 1, code)
    cell(ws, r, 2, name)
    cell(ws, r, 3, grp)
    cell(ws, r, 4, unit)
    if cost is None:
        sr = staff_row[code.rsplit("_", 1)[0]]
        cell(ws, r, 5, f"=Staff!$E${sr}", F_LINK, SAR2)
    else:
        cell(ws, r, 5, cost, F_INPUT, SAR2, FILL_INPUT)
    cell(ws, r, 6, note)
    cell(ws, r, 7, retail)
    cell(ws, r, 8, url)
INP_LAST = 3 + len(M.ITEMS)
ws.freeze_panes = "A4"

# ------------------------------------------------------------------ BOM
ws = wb.create_sheet("BOM")
ws.sheet_view.rightToLeft = True
title(ws, "مكونات الباقات (Bill of Materials)", "عدّل الكميات في العمود E (دقائق / تحاليل / زيارات)")
header(ws, 3, ["رمز الباقة", "اسم الباقة", "رمز البند", "البند", "الكمية", "تكلفة الوحدة (ريال)", "تكلفة السطر (ريال)", "المجموعة"],
       [11, 44, 12, 50, 10, 16, 16, 12])
pkg_name = {p[0]: p[1] for p in M.PACKAGES}
r = 4
for p in M.PACKAGES:
    code = p[0]
    for item, qty in M.BOM[code].items():
        cell(ws, r, 1, code)
        cell(ws, r, 2, pkg_name[code])
        cell(ws, r, 3, item)
        cell(ws, r, 4, f"=INDEX(Inputs!$B$4:$B${INP_LAST},MATCH(C{r},Inputs!$A$4:$A${INP_LAST},0))", F_LINK)
        cell(ws, r, 5, qty, F_INPUT, "#,##0", FILL_INPUT)
        cell(ws, r, 6, f"=INDEX(Inputs!$E$4:$E${INP_LAST},MATCH(C{r},Inputs!$A$4:$A${INP_LAST},0))", F_LINK, SAR2)
        cell(ws, r, 7, f"=E{r}*F{r}", F_BASE, SAR2)
        cell(ws, r, 8, f"=INDEX(Inputs!$C$4:$C${INP_LAST},MATCH(C{r},Inputs!$A$4:$A${INP_LAST},0))", F_LINK)
        r += 1
BOM_LAST = r - 1
ws.freeze_panes = "A4"
ws.auto_filter.ref = f"A3:H{BOM_LAST}"

# ------------------------------------------------------------------ Pricing
ws = wb.create_sheet("Pricing")
ws.sheet_view.rightToLeft = True
title(ws, "التكلفة والتسعير والربحية لكل باقة", "الأسعار الثلاثة (صفراء) قابلة للتعديل؛ الهامش = (السعر − التكلفة الكاملة − نسب التسويق والدفع) ÷ السعر")
cols = ["الرمز", "الباقة", "English name", "المرض", "المستوى",
        "التكلفة المباشرة الكاملة", "منها: وقت الكوادر", "منها: تشغيل غير مباشر", "التكلفة النقدية (مختبر/مستلزمات/تشخيص)",
        "سعر تنافسي", "سعر متوسط السوق", "سعر متميز",
        "ربح إجمالي – تنافسي", "هامش – تنافسي", "ربح إجمالي – متوسط", "هامش – متوسط", "ربح إجمالي – متميز", "هامش – متميز",
        "أدنى سعر لبلوغ الهامش المستهدف", "الهامش النقدي عند سعر متوسط السوق", "مرجع السوق"]
header(ws, 3, cols, [9, 40, 30, 8, 10, 14, 13, 13, 16, 11, 11, 11, 12, 10, 12, 10, 12, 10, 16, 14, 48])
for i, (code, ar, en, dis, tier, comp, mkt, prem, ref) in enumerate(M.PACKAGES):
    r = 4 + i
    cell(ws, r, 1, code)
    cell(ws, r, 2, ar)
    cell(ws, r, 3, en)
    cell(ws, r, 4, dis)
    cell(ws, r, 5, tier)
    cell(ws, r, 6, f"=SUMIF(BOM!$A$4:$A${BOM_LAST},A{r},BOM!$G$4:$G${BOM_LAST})", F_LINK, SAR)
    cell(ws, r, 7, f'=SUMIFS(BOM!$G$4:$G${BOM_LAST},BOM!$A$4:$A${BOM_LAST},A{r},BOM!$H$4:$H${BOM_LAST},"كوادر")', F_LINK, SAR)
    cell(ws, r, 8, f'=SUMIFS(BOM!$G$4:$G${BOM_LAST},BOM!$A$4:$A${BOM_LAST},A{r},BOM!$H$4:$H${BOM_LAST},"تشغيل")', F_LINK, SAR)
    cell(ws, r, 9, f"=F{r}-G{r}-H{r}", F_BASE, SAR)
    cell(ws, r, 10, comp, F_INPUT, SAR, FILL_INPUT)
    cell(ws, r, 11, mkt, F_INPUT, SAR, FILL_INPUT)
    cell(ws, r, 12, prem, F_INPUT, SAR, FILL_INPUT)
    for k, pc in enumerate(["J", "K", "L"]):
        gp_col = 13 + 2 * k
        cell(ws, r, gp_col, f"={pc}{r}-F{r}-{pc}{r}*{VAR}", F_BASE, SAR)
        gl = get_column_letter(gp_col)
        cell(ws, r, gp_col + 1, f"=IF({pc}{r}>0,{gl}{r}/{pc}{r},0)", F_BASE, PCT)
    cell(ws, r, 19, f"=IF((1-{param_cell['TARGET_GM']}-{VAR})>0,F{r}/(1-{param_cell['TARGET_GM']}-{VAR}),0)", F_BASE, SAR)
    cell(ws, r, 20, f"=IF(K{r}>0,(K{r}-I{r}-K{r}*{VAR})/K{r},0)", F_BASE, PCT)
    cell(ws, r, 21, ref)
PR_LAST = 3 + len(M.PACKAGES)
tr = PR_LAST + 2
cell(ws, tr, 2, "ملاحظة: التكلفة الكاملة تشمل وقت الكوادر بالتكلفة المحمّلة وتكاليف تشغيل غير مباشرة لكل زيارة. الأدوية غير مشمولة.", F_BOLD)
ws.merge_cells(start_row=tr, start_column=2, end_row=tr, end_column=12)
ws.freeze_panes = "C4"

# ------------------------------------------------------------------ AddOns
ws = wb.create_sheet("AddOns")
ws.sheet_view.rightToLeft = True
title(ws, "إضافات مشروطة (تُطلب عند الاستطباب السريري فقط)")
header(ws, 3, ["الرمز", "الفحص", "التكلفة (ريال)", "سعر البيع المقترح (ريال)", "الهامش", "الاستطباب"], [10, 34, 14, 18, 10, 90])
for i, (code, item, name, price, ind) in enumerate(M.ADDONS):
    r = 4 + i
    cell(ws, r, 1, code)
    cell(ws, r, 2, name)
    cell(ws, r, 3, f"=INDEX(Inputs!$E$4:$E${INP_LAST},MATCH(\"{item}\",Inputs!$A$4:$A${INP_LAST},0))", F_LINK, SAR)
    cell(ws, r, 4, price, F_INPUT, SAR, FILL_INPUT)
    cell(ws, r, 5, f"=IF(D{r}>0,(D{r}-C{r}-D{r}*{VAR})/D{r},0)", F_BASE, PCT)
    cell(ws, r, 6, ind)

# ------------------------------------------------------------------ Competitors
ws = wb.create_sheet("Competitors")
ws.sheet_view.rightToLeft = True
ccols = ["الرمز", "رمز الفئة", "الفئة", "اسم الجهة", "نوع الجهة", "المدينة", "اسم الباقة",
         "السعر المعلن (ريال)", "السعر قبل الخصم (ريال)", "نسبة الخصم", "صلاحية العرض / حداثة الصفحة",
         "عدد زيارات الطبيب", "نوع الطبيب/التخصص", "التحاليل المشمولة", "فحوصات إضافية",
         "زيارة متابعة؟", "مراجعة النتائج؟", "تثقيف/تغذية؟", "رسوم إضافية / ملاحظات",
         "رمز النموذج", "نموذج الباقة", "مستوى الموثوقية", "يدخل في الإحصاء (1/0)", "الرابط", "تاريخ التحقق"]
widths = [9, 7, 16, 30, 14, 16, 40, 12, 12, 9, 26, 14, 20, 60, 28, 14, 14, 14, 36, 8, 18, 9, 10, 60, 12]
for i, h in enumerate(ccols, start=1):
    c = ws.cell(row=1, column=i, value=h)
    c.font, c.fill, c.alignment, c.border = F_HEAD, FILL_HEAD, CENTER, BORDER
    ws.column_dimensions[get_column_letter(i)].width = widths[i - 1]
ws.row_dimensions[1].height = 34
all_rows = C.ROWS + C.GENERAL
csv_rows = []
for i, row in enumerate(all_rows):
    (rid, cat, prov, ptype, city, pkg, price, before, valid, visits, doc, tests, fu, review, edu, extra,
     fees, url, ev, model) = row
    r = 2 + i
    vals = [rid, cat, C.CAT_AR[cat], prov, ptype, city, pkg,
            price if price is not None else C.NOT_PUBLISHED,
            before if before is not None else "",
            None, valid, visits, doc, tests, extra, fu, review, edu, fees,
            model, C.MODEL_AR[model], ev, None, url, C.ACCESSED]
    for j, v in enumerate(vals, start=1):
        x = cell(ws, r, j, v)
        if j in (8, 9) and isinstance(v, (int, float)):
            x.number_format = SAR2 if (isinstance(v, float) and v % 1) else SAR
    ws.cell(row=r, column=10, value=f'=IF(AND(ISNUMBER(H{r}),ISNUMBER(I{r})),IF(I{r}>0,1-H{r}/I{r},""),"")').number_format = PCT
    ws.cell(row=r, column=10).font = F_BASE
    ws.cell(row=r, column=23, value=f'=IF(AND(ISNUMBER(H{r}),V{r}<>"ج",OR(T{r}="INT",T{r}="LAB"),B{r}<>"GEN"),1,0)').font = F_BASE
    include = 1 if (price is not None and ev != "ج" and model in ("INT", "LAB") and cat != "GEN") else 0
    csv_rows.append(vals[:9] + [round(1 - price / before, 3) if (price and before) else ""] + vals[10:22] + [include] + vals[23:])
CMP_LAST = 1 + len(all_rows)
ws.freeze_panes = "E2"
ws.auto_filter.ref = f"A1:Y{CMP_LAST}"

# ------------------------------------------------------------------ Benchmarks
ws = wb.create_sheet("Benchmarks")
ws.sheet_view.rightToLeft = True
title(ws, "مؤشرات الأسعار المحسوبة من قاعدة المنافسين",
      "تستبعد الصيغ البنود ذات الموثوقية (ج) والبنود غير المسعّرة والبرامج/الخدمات المنفردة")
header(ws, 4, ["رمز الفئة", "رمز النموذج", "الفئة", "النموذج", "عدد البنود", "الأدنى", "الوسيط", "المتوسط", "الأعلى"],
       [10, 10, 24, 24, 10, 12, 12, 12, 12])
rng = lambda col: f"Competitors!${col}$2:${col}${CMP_LAST}"
r = 5
bench_rows = []
for cat in ["HTN", "DM", "CVR", "LIP", "OBS"]:
    for model in ["INT", "LAB"]:
        cond = f"{rng('B')},$A{r},{rng('T')},$B{r},{rng('W')},1"
        cell(ws, r, 1, cat)
        cell(ws, r, 2, model)
        cell(ws, r, 3, C.CAT_AR[cat])
        cell(ws, r, 4, C.MODEL_AR[model])
        cell(ws, r, 5, f"=COUNTIFS({cond})", F_LINK, "#,##0")
        cell(ws, r, 6, f'=IF(E{r}=0,"-",_xlfn.MINIFS({rng("H")},{cond}))', F_LINK, SAR)
        mc = ws.cell(row=r, column=7)
        mc.value = ArrayFormula(f"G{r}", f'=IF(E{r}=0,"-",MEDIAN(IF(({rng("B")}=$A{r})*({rng("T")}=$B{r})*({rng("W")}=1),{rng("H")})))')
        mc.font, mc.border, mc.number_format = F_LINK, BORDER, SAR
        cell(ws, r, 8, f'=IF(E{r}=0,"-",AVERAGEIFS({rng("H")},{cond}))', F_LINK, SAR)
        cell(ws, r, 9, f'=IF(E{r}=0,"-",_xlfn.MAXIFS({rng("H")},{cond}))', F_LINK, SAR)
        bench_rows.append((cat, model))
        r += 1
r += 1
cell(ws, r, 1, "أسعار خدمات منفردة واستشارات مرصودة (تجزئة)", F_BOLD)
r += 1
header(ws, r, ["البند", "السعر (ريال)", "المصدر", "الرابط"])
for name, price, src, url in C.BENCHMARKS:
    r += 1
    cell(ws, r, 1, name); cell(ws, r, 2, price); cell(ws, r, 3, src); cell(ws, r, 4, url)
r += 2
cell(ws, r, 1, "أسعار أدوية السمنة (تُفصل عن سعر الباقة – لا تُدرج فيها)", F_BOLD)
r += 1
header(ws, r, ["الدواء", "السعر المعلن (ريال)", "تقدير شهري", "المصدر", "الرابط"])
for name, price, monthly, src, url in C.DRUGS:
    r += 1
    cell(ws, r, 1, name); cell(ws, r, 2, price); cell(ws, r, 3, monthly); cell(ws, r, 4, src); cell(ws, r, 5, url)
for col, w in zip("ABCDE", [44, 18, 24, 30, 60]):
    ws.column_dimensions[col].width = max(ws.column_dimensions[col].width or 0, w)

# set default font for any untouched cells
for sh in wb.worksheets:
    for row in sh.iter_rows():
        for c in row:
            if c.value is not None and c.font is None:
                c.font = F_BASE

wb.save(XLSX)

# ------------------------------------------------------------------ CSV
csv_header = ccols[:22] + ["يدخل في الإحصاء (1/0)", "الرابط", "تاريخ التحقق"]
with open(CSV, "w", encoding="utf-8-sig", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(csv_header)
    for row in csv_rows:
        w.writerow(row)

# ------------------------------------------------------------------ python-side stats (cross-check)
stats = {}
for cat, model in bench_rows:
    vals = [r[6] for r in C.ROWS if r[1] == cat and r[19] == model and r[6] is not None and r[18] != "ج"]
    if vals:
        stats[f"{cat}-{model}"] = dict(n=len(vals), min=min(vals), median=statistics.median(vals),
                                       mean=round(sum(vals) / len(vals), 1), max=max(vals))
    else:
        stats[f"{cat}-{model}"] = dict(n=0)
providers = sorted({r[2] for r in all_rows})
print(json.dumps({"stats": stats, "rows": len(all_rows), "priced": sum(1 for r in all_rows if r[6] is not None),
                  "providers": len(providers)}, ensure_ascii=False, indent=1))
