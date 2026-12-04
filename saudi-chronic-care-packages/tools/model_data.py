# -*- coding: utf-8 -*-
"""Cost-model inputs and package bills of materials (BOM).

ALL unit costs below are PLACEHOLDER ASSUMPTIONS for illustration. They are NOT actual
purchase prices. Replace them with the centre's contracted reference-lab price list and
real payroll costs in the workbook's yellow input cells.
"""

STAFF = [
 # code, role, loaded monthly cost (SAR), productive clinical hours / month, basis
 ("PHY", "أخصائي طب أسرة/باطنة (تكلفة محمّلة) – للباقات الأساسية والقياسية", 24000, 140,
  "افتراض: متوسط راتب أخصائي طب الأسرة ~16.5 ألف ريال/شهر (تقديرات Naukrigulf) + بدلات وتأمينات. استبدله بالتكلفة الفعلية."),
 ("PHYC", "استشاري طب أسرة/باطنة (تكلفة محمّلة) – للباقات المتميزة", 38000, 140,
  "افتراض: متوسط راتب استشاري طب الأسرة بالقطاع الخاص ~33–40 ألف ريال/شهر (تقديرات Naukrigulf) + بدلات وتأمينات. استبدله بالتكلفة الفعلية."),
 ("DIET", "أخصائي تغذية علاجية (تكلفة محمّلة)", 15000, 140,
  "افتراض – لم يُعثر على مصدر منشور موثوق. استبدله بالتكلفة الفعلية."),
 ("NURSE", "ممرض / مثقف سكري (تكلفة محمّلة)", 12000, 140,
  "افتراض – استبدله بالتكلفة الفعلية."),
]

# code, name, group, unit, default cost (None => linked to STAFF), basis note, observed retail (text), retail source url
ITEMS = [
 ("PHY_MIN","وقت أخصائي طب الأسرة","كوادر","دقيقة",None,"محسوب من ورقة الكوادر","استشارة طب أسرة 55–300 (الرياض)","https://saudi.vezeeta.com/en/doctor/family-medicine/al-riyadh"),
 ("PHYC_MIN","وقت استشاري طب الأسرة","كوادر","دقيقة",None,"محسوب من ورقة الكوادر","استشارة استشاري طب أسرة 250–300 (الرياض)","https://saudi.vezeeta.com/en/doctor/family-medicine/al-riyadh"),
 ("DIET_MIN","وقت أخصائي التغذية","كوادر","دقيقة",None,"محسوب من ورقة الكوادر","استشارة تغذية عن بعد 99","https://feelvaleo.com/en-sa/journey/weightloss"),
 ("NURSE_MIN","وقت التمريض/التثقيف","كوادر","دقيقة",None,"محسوب من ورقة الكوادر","—",""),
 ("OVH_VISIT","تكاليف تشغيلية غير مباشرة لكل زيارة حضورية","تشغيل","زيارة",35,"افتراض: استقبال، نظام إلكتروني، مرافق، حصة إيجار","—",""),
 ("OVH_TELE","تكاليف تشغيلية لكل زيارة عن بعد","تشغيل","زيارة",10,"افتراض: منصة الاتصال والوقت الإداري","—",""),
 ("DRAW","سحب عينة + مستهلكات + نقل للمختبر","مختبر","سحبة",10,"افتراض","—",""),
 ("LAB_CBC","CBC","مختبر","تحليل",12,"افتراض – سعر B2B من المختبر المرجعي","—",""),
 ("LAB_RFT_CR","Creatinine + eGFR","مختبر","تحليل",8,"افتراض – سعر B2B","—",""),
 ("LAB_ELEC","Electrolytes (Na, K)","مختبر","تحليل",10,"افتراض – سعر B2B","—",""),
 ("LAB_UA","Urinalysis","مختبر","تحليل",8,"افتراض – سعر B2B","—",""),
 ("LAB_ACR","Urine Albumin/Creatinine Ratio","مختبر","تحليل",25,"افتراض – سعر B2B","—",""),
 ("LAB_HBA1C","HbA1c","مختبر","تحليل",22,"افتراض – سعر B2B","تجزئة: 43.75 (يبدأ من) – 55 – 99","https://delta-medlab.com/en/product/hba1c-test/"),
 ("LAB_FBG","Fasting Blood Glucose","مختبر","تحليل",4,"افتراض – سعر B2B","—",""),
 ("LAB_LIPID","Lipid Profile (TC, LDL, HDL, TG + non-HDL محسوب)","مختبر","تحليل",20,"افتراض – سعر B2B","تجزئة: 78.75 (يبدأ من) – 99","https://delta-medlab.com/en/product/lipid-profile-package/"),
 ("LAB_LFT","Liver Function Tests (ALT, AST…)","مختبر","تحليل",20,"افتراض – سعر B2B","—",""),
 ("LAB_TSH","TSH","مختبر","تحليل",20,"افتراض – سعر B2B","—",""),
 ("LAB_URIC","Uric acid","مختبر","تحليل",5,"افتراض – سعر B2B","—",""),
 ("LAB_B12","Vitamin B12 (لمستخدمي Metformin)","مختبر","تحليل",30,"افتراض – سعر B2B","—",""),
 ("LAB_APOB","ApoB","مختبر","تحليل",55,"افتراض – سعر B2B (لم يُعثر على سعر سعودي منشور)","—",""),
 ("LAB_LPA","Lp(a)","مختبر","تحليل",65,"افتراض – سعر B2B (لم يُعثر على سعر سعودي منشور موثوق)","—",""),
 ("ECG","12-lead ECG (مستهلكات + استهلاك جهاز)","تشخيص","فحص",25,"افتراض: الوقت التمريضي محتسب في بند التمريض","Echo+ECG 555؛ ECG منزلي من 500","https://saudigermanhealth.com/en/offer/echocardiogram-electrocardiogram"),
 ("ABPM","24h Ambulatory BP Monitoring","تشخيص","فحص",90,"افتراض: استهلاك الجهاز + التركيب + القراءة","—",""),
 ("HBPM_DEV","جهاز قياس ضغط منزلي معتمد (يُسلَّم للمريض)","تشخيص","جهاز",120,"افتراض – سعر شراء بالجملة","—",""),
 ("FUNDUS","Retinal photography (non-mydriatic) + قراءة عن بعد","تشخيص","فحص",60,"افتراض: يتطلب كاميرا قاع عين أو تعاقد قراءة","—",""),
 ("FOOT","فحص القدم (Monofilament + Tuning fork)","تشخيص","فحص",5,"افتراض: مستهلكات","—",""),
 ("INBODY","Body composition (InBody)","تشخيص","قياس",8,"افتراض: استهلاك الجهاز","تجزئة: 25 (صيدليات النهدي)","https://www.nahdionline.com/ar-sa/in-body-service/pdp/101767673"),
 ("EDU","مواد تثقيفية / تطبيق متابعة","تثقيف","مريض",10,"افتراض","—",""),
 # conditional add-ons (not inside base package prices)
 ("ECHO","Echocardiography (إضافة مشروطة)","إضافات","فحص",200,"افتراض: تعاقد مع استشاري قلب/مركز","Echo+ECG 555","https://saudigermanhealth.com/en/offer/echocardiogram-electrocardiogram"),
 ("ETT","Exercise stress test (إضافة مشروطة)","إضافات","فحص",250,"افتراض","Stress ECG 499","https://hail.saudigermanhealth.com/en/offer/stress-ecg"),
 ("CAC","CT Coronary Artery Calcium score (إضافة مشروطة)","إضافات","فحص",700,"افتراض: تحويل لمركز أشعة متعاقد","يبدأ من 1,380","https://lahalak.sa/en/medical-service/coronary-calcium-scoring-ct-scan-854"),
 ("ARR","Aldosterone/Renin ratio (إضافة مشروطة)","إضافات","تحليل",150,"افتراض","—",""),
 ("HSAT","Home sleep apnea test (إضافة مشروطة)","إضافات","فحص",350,"افتراض","—",""),
 ("FIBRO","Liver elastography / FibroScan (إضافة مشروطة)","إضافات","فحص",250,"افتراض","—",""),
]

PARAMS = [
 ("MKT_PCT","تكلفة التسويق والاستحواذ (% من سعر البيع)",0.05,"افتراض"),
 ("PAY_PCT","رسوم الدفع الإلكتروني (% من سعر البيع)",0.015,"افتراض – راجع عقد مزود الدفع"),
 ("TARGET_GM","هامش الربح الإجمالي المستهدف",0.50,"قرار إداري"),
]

# code, name_ar, name_en, disease, tier, competitive, market, premium, market reference (text)
PACKAGES = [
 ("HTN-B","ضغطك تحت السيطرة – أساسي","BP Check – Basic","HTN","Basic",399,449,499,"أندلسية جدة 399 (مع كشف + ECG)"),
 ("HTN-S","ضغطك تحت السيطرة – قياسي","BP Control – Standard","HTN","Standard",549,649,749,"السعودي الألماني جدة 599 (استشارتان + ECG)"),
 ("HTN-P","ضغطك تحت السيطرة – متميز","BP Control – Premium","HTN","Premium",1199,1399,1599,"لا يوجد مكافئ يشمل ABPM ومتابعة 3 أشهر"),
 ("DM-B","متابعة السكري الدورية (ربع سنوية)","Diabetes Follow-up Visit","DM","Basic",199,249,299,"السعودي الألماني 500 (استشارة + 4 تحاليل)؛ أندلسية 299"),
 ("DM-S","التقييم الشامل للسكري (أولي/سنوي)","Diabetes Annual Review","DM","Standard",699,899,1099,"دله النخيل 960 و1,300؛ الزبيدي 740؛ فقيه 2,700.80"),
 ("DM-P","برنامج السكري السنوي المتكامل","Diabetes Care – 12-Month Program","DM","Premium",1699,1999,2399,"دله الأحساء 1,299 (6 زيارات طبيب + 4 تغذية)"),
 ("CVR-B","قلبك أمانة – تقييم الخطر الأساسي","Heart Risk Check – Basic","CVR","Basic",299,349,399,"السعودي الألماني جدة 300؛ مختبر البرج 499 (تحاليل فقط)"),
 ("CVR-S","قلبك أمانة – التقييم الوقائي الشامل","Heart Risk Assessment – Standard","CVR","Standard",549,649,749,"السعودي الألماني 499–599؛ النهدي 699"),
 ("CVR-P","قلبك أمانة – الوقاية المتقدمة","Heart Prevention – Premium","CVR","Premium",999,1199,1399,"السعودي الألماني 899–1,259 (تشمل Stress/Echo)"),
 ("LIP-B","الكوليسترول – أساسي","Cholesterol Check – Basic","LIP","Basic",299,349,399,"لا توجد باقة طبية متكاملة؛ باقات مختبر 99–240"),
 ("LIP-S","الكوليسترول – قياسي مع متابعة العلاج","Cholesterol Care – Standard","LIP","Standard",599,699,799,"لا يوجد مكافئ متكامل"),
 ("LIP-P","الكوليسترول المتقدم (ApoB + Lp(a))","Advanced Lipid Clinic – Premium","LIP","Premium",999,1199,1399,"دلتا Advanced Lipid 820 (مختبر فقط)"),
 ("OBS-B","تقييم الوزن والصحة الأيضية","Weight & Metabolic Assessment","OBS","Basic",399,449,549,"النهدي 299 (تحاليل + استشارة)؛ فقيه 462 (مختبر)"),
 ("OBS-S","برنامج الوزن الصحي – 3 أشهر","Healthy Weight – 3 Months","OBS","Standard",1199,1499,1799,"دله النخيل 1,600 (5 استشارات)"),
 ("OBS-P","برنامج الوزن الصحي – 6 أشهر","Healthy Weight – 6 Months","OBS","Premium",2199,2699,3199,"لا يوجد مكافئ طبي متكامل منشور"),
 ("CM-1","الفحص القلبي الأيضي الشامل (ضغط+سكري+دهون)","Cardiometabolic Comprehensive Check","CM","Combined",799,949,1149,"باقات عامة 700–1,799"),
]

BOM = {
 "HTN-B": {"PHY_MIN":30,"OVH_VISIT":1,"OVH_TELE":1,"NURSE_MIN":20,"DRAW":1,"LAB_RFT_CR":1,"LAB_ELEC":1,"LAB_LIPID":1,"LAB_HBA1C":1,"LAB_ACR":1,"LAB_UA":1,"ECG":1,"EDU":1},
 "HTN-S": {"PHY_MIN":35,"OVH_VISIT":3,"NURSE_MIN":50,"DRAW":1,"LAB_RFT_CR":1,"LAB_ELEC":1,"LAB_LIPID":1,"LAB_HBA1C":1,"LAB_ACR":1,"LAB_UA":1,"LAB_CBC":1,"ECG":1,"EDU":1},
 "HTN-P": {"PHYC_MIN":50,"OVH_VISIT":5,"NURSE_MIN":70,"DIET_MIN":45,"DRAW":2,"LAB_RFT_CR":2,"LAB_ELEC":2,"LAB_LIPID":1,"LAB_HBA1C":1,"LAB_ACR":1,"LAB_UA":1,"LAB_CBC":1,"LAB_URIC":1,"ECG":1,"ABPM":1,"HBPM_DEV":1,"EDU":1},
 "DM-B":  {"PHY_MIN":15,"OVH_VISIT":1,"NURSE_MIN":10,"DRAW":1,"LAB_HBA1C":1},
 "DM-S":  {"PHY_MIN":40,"OVH_VISIT":2,"NURSE_MIN":40,"DRAW":1,"LAB_HBA1C":1,"LAB_FBG":1,"LAB_RFT_CR":1,"LAB_ELEC":1,"LAB_ACR":1,"LAB_LIPID":1,"LAB_LFT":1,"LAB_B12":1,"FOOT":1,"FUNDUS":1,"EDU":1},
 "DM-P":  {"PHYC_MIN":85,"OVH_VISIT":7,"NURSE_MIN":110,"DIET_MIN":75,"DRAW":4,"LAB_HBA1C":4,"LAB_FBG":1,"LAB_RFT_CR":1,"LAB_ELEC":1,"LAB_ACR":1,"LAB_LIPID":1,"LAB_LFT":1,"LAB_B12":1,"FOOT":1,"FUNDUS":1,"ECG":1,"EDU":1},
 "CVR-B": {"PHY_MIN":30,"OVH_VISIT":1,"OVH_TELE":1,"NURSE_MIN":10,"DRAW":1,"LAB_LIPID":1,"LAB_HBA1C":1,"LAB_RFT_CR":1,"EDU":1},
 "CVR-S": {"PHY_MIN":35,"OVH_VISIT":2,"NURSE_MIN":20,"DRAW":1,"LAB_LIPID":1,"LAB_HBA1C":1,"LAB_RFT_CR":1,"LAB_ACR":1,"LAB_LPA":1,"ECG":1,"EDU":1},
 "CVR-P": {"PHYC_MIN":50,"OVH_VISIT":4,"NURSE_MIN":40,"DIET_MIN":45,"DRAW":2,"LAB_LIPID":2,"LAB_HBA1C":1,"LAB_RFT_CR":1,"LAB_ACR":1,"LAB_LPA":1,"LAB_APOB":1,"ECG":1,"INBODY":1,"EDU":1},
 "LIP-B": {"PHY_MIN":30,"OVH_VISIT":1,"OVH_TELE":1,"NURSE_MIN":10,"DRAW":1,"LAB_LIPID":1,"LAB_HBA1C":1,"LAB_LFT":1,"LAB_RFT_CR":1,"EDU":1},
 "LIP-S": {"PHY_MIN":45,"OVH_VISIT":2,"OVH_TELE":1,"NURSE_MIN":10,"DRAW":2,"LAB_LIPID":2,"LAB_HBA1C":1,"LAB_LFT":2,"LAB_RFT_CR":1,"LAB_TSH":1,"LAB_LPA":1,"EDU":1},
 "LIP-P": {"PHYC_MIN":60,"OVH_VISIT":4,"OVH_TELE":1,"NURSE_MIN":25,"DIET_MIN":45,"DRAW":3,"LAB_LIPID":3,"LAB_HBA1C":1,"LAB_LFT":2,"LAB_RFT_CR":1,"LAB_TSH":1,"LAB_LPA":1,"LAB_APOB":1,"EDU":1},
 "OBS-B": {"PHY_MIN":35,"OVH_VISIT":1,"OVH_TELE":1,"NURSE_MIN":15,"INBODY":1,"DRAW":1,"LAB_HBA1C":1,"LAB_LIPID":1,"LAB_LFT":1,"LAB_CBC":1,"EDU":1},
 "OBS-S": {"PHY_MIN":55,"OVH_VISIT":4,"NURSE_MIN":45,"DIET_MIN":105,"INBODY":4,"DRAW":1,"LAB_HBA1C":1,"LAB_LIPID":1,"LAB_LFT":1,"LAB_CBC":1,"LAB_RFT_CR":1,"EDU":1},
 "OBS-P": {"PHYC_MIN":85,"OVH_VISIT":8,"NURSE_MIN":75,"DIET_MIN":195,"INBODY":7,"DRAW":2,"LAB_HBA1C":2,"LAB_LIPID":2,"LAB_LFT":2,"LAB_CBC":1,"LAB_RFT_CR":1,"EDU":1},
 "CM-1":  {"PHY_MIN":40,"OVH_VISIT":2,"NURSE_MIN":20,"DRAW":1,"LAB_LIPID":1,"LAB_HBA1C":1,"LAB_RFT_CR":1,"LAB_ELEC":1,"LAB_ACR":1,"LAB_UA":1,"LAB_CBC":1,"LAB_LFT":1,"LAB_LPA":1,"ECG":1,"EDU":1},
}

# Add-ons: code, item code (cost), name, suggested price, indication
ADDONS = [
 ("AO-ECHO","ECHO","Echocardiography",450,"أعراض، نفخة، LVH على ECG، ضغط مقاوم، أو بقرار استشاري – ليس للفحص الروتيني"),
 ("AO-ETT","ETT","Exercise stress test",450,"أعراض ذبحة/ضيق نفس جهدي أو قبل برنامج رياضي عالي الشدة لمرضى عاليي الخطورة – لا يُوصى به لعديمي الأعراض منخفضي الخطورة"),
 ("AO-CAC","CAC","CT Coronary Calcium Score",1100,"بالغ 40–75 بخطر متوسط/حدّي وقرار Statin غير محسوم"),
 ("AO-ARR","ARR","Aldosterone/Renin ratio",300,"ضغط مقاوم، نقص بوتاسيوم، ضغط مبكر، Adrenal incidentaloma"),
 ("AO-HSAT","HSAT","Home sleep apnea test",750,"STOP-BANG مرتفع أو أعراض انقطاع النفس"),
 ("AO-FIBRO","FIBRO","Liver elastography (FibroScan)",450,"FIB-4 ≥ 1.3 لدى مرضى MASLD المشتبه"),
]
