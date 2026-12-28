import base64
import io
import json
import os
import re
import requests
from pypdf import PdfReader
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

try:
    import arabic_reshaper
    from bidi.algorithm import get_display
    HAS_ARABIC_LIBS = True
except Exception:
    HAS_ARABIC_LIBS = False


def _register_unicode_fonts():
    """يسجّل خطاً يدعم الحروف العربية والإنجليزية على سيرفر Linux أو Windows."""
    candidates = [
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        ("/usr/share/fonts/truetype/freefont/FreeSans.ttf", "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf"),
        ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf"),
    ]
    for reg_path, bold_path in candidates:
        if os.path.exists(reg_path):
            try:
                if "UniReg" not in pdfmetrics.getRegisteredFontNames():
                    pdfmetrics.registerFont(TTFont("UniReg", reg_path))
                if os.path.exists(bold_path) and "UniBold" not in pdfmetrics.getRegisteredFontNames():
                    pdfmetrics.registerFont(TTFont("UniBold", bold_path))
                return "UniReg", ("UniBold" if os.path.exists(bold_path) else "UniReg")
            except Exception:
                continue
    return "Helvetica", "Helvetica-Bold"


def _shape(text: str, is_ar: bool = False) -> str:
    if text is None:
        return ""
    s = str(text)
    if not is_ar and not re.search(r"[\u0600-\u06FF]", s):
        return s
    if HAS_ARABIC_LIBS:
        try:
            reshaped = arabic_reshaper.reshape(s)
            return get_display(reshaped)
        except Exception:
            return s
    return s


def generate_client_intake_pdf(form_data: dict, lang: str = "en", brand_name: str = "Amr Mohammed — Solar Engineering") -> bytes:
    """
    يولّد استمارة مشروع طاقة شمسية احترافية بصيغة PDF (إنجليزي أو عربي).
    يمكن للعميل تحميلها وتعبئتها أو حفظها ثم إعادة رفعها للمنصة لتحليلها وتصميم المحطة تلقائياً.
    """
    is_ar = lang == "ar"
    f_reg, f_bold = _register_unicode_fonts()
    buf = io.BytesIO()

    # تخزين البيانات المهيكلة داخل PDF Keywords ليقرأها النظام بدقة 100% عند إعادة الرفع
    payload_str = "SOLAR_AI_INTAKE_V1:" + json.dumps(form_data, ensure_ascii=False)

    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        rightMargin=16 * mm,
        leftMargin=16 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title=f"Solar Project Intake Form - {form_data.get('project_name', 'Project')}",
        author=brand_name,
        keywords=payload_str,
    )

    styles = getSampleStyleSheet()
    align = 2 if is_ar else 0  # 2=RIGHT, 0=LEFT
    st_title = ParagraphStyle("T", parent=styles["Normal"], fontName=f_bold, fontSize=15, textColor=colors.white, alignment=1, leading=20)
    st_sub = ParagraphStyle("S", parent=styles["Normal"], fontName=f_reg, fontSize=9.5, textColor=colors.HexColor("#e2e8f0"), alignment=1, leading=14)
    st_sec = ParagraphStyle("H", parent=styles["Normal"], fontName=f_bold, fontSize=11, textColor=colors.HexColor("#1e3a5f"), alignment=align, spaceBefore=8, spaceAfter=4)
    st_cell_b = ParagraphStyle("CB", parent=styles["Normal"], fontName=f_bold, fontSize=9.5, textColor=colors.HexColor("#0f172a"), alignment=align, leading=13)
    st_cell = ParagraphStyle("C", parent=styles["Normal"], fontName=f_reg, fontSize=9.5, textColor=colors.HexColor("#1e293b"), alignment=align, leading=13)
    st_note = ParagraphStyle("N", parent=styles["Normal"], fontName=f_reg, fontSize=8, textColor=colors.HexColor("#64748b"), alignment=1, leading=11)

    story = []
    hdr_title = "استمارة بيانات وتصميم مشروع طاقة شمسية" if is_ar else "SOLAR PV PROJECT TECHNICAL INTAKE FORM"
    hdr_sub = f"{brand_name} | جاهز للتحليل التلقائي بالذكاء الاصطناعي" if is_ar else f"{brand_name} | AI-Ready Engineering Intake Specification"

    banner = Table([[Paragraph(_shape(hdr_title, is_ar), st_title)], [Paragraph(_shape(hdr_sub, is_ar), st_sub)]], colWidths=[178 * mm])
    banner.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#1e3a5f")),
        ("TOPPADDING", (0, 0), (-1, 0), 10),
        ("BOTTOMPADDING", (0, 1), (-1, 1), 10),
        ("BOX", (0, 0), (-1, -1), 1.5, colors.HexColor("#f5b800")),
    ]))
    story.append(banner)
    story.append(Spacer(1, 5 * mm))

    def build_section(sec_title, rows):
        story.append(Paragraph(_shape(sec_title, is_ar), st_sec))
        tbl_rows = []
        for lbl, val in rows:
            p_lbl = Paragraph(_shape(lbl, is_ar), st_cell_b)
            p_val = Paragraph(_shape(val if str(val).strip() else "______________________", is_ar), st_cell)
            tbl_rows.append([p_val, p_lbl] if is_ar else [p_lbl, p_val])
        col_w = [110 * mm, 68 * mm] if is_ar else [68 * mm, 110 * mm]
        t = Table(tbl_rows, colWidths=col_w)
        t.setStyle(TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("BACKGROUND", (1 if is_ar else 0, 0), (1 if is_ar else 0, -1), colors.HexColor("#f1f5f9")),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ]))
        story.append(t)
        story.append(Spacer(1, 3 * mm))

    if is_ar:
        build_section("1. بيانات العميل والمشروع", [
            ("اسم المشروع", form_data.get("project_name", "")),
            ("اسم العميل / الجهة", form_data.get("client_name", "")),
            ("رقم التواصل / البريد", form_data.get("contact", "")),
            ("المدينة / الدولة", form_data.get("city", "")),
        ])
        build_section("2. إحداثيات وأبعاد الموقع", [
            ("الإحداثيات (خط العرض، خط الطول)", f"{form_data.get('lat', '')}, {form_data.get('lon', '')}"),
            ("نوع الموقع", form_data.get("site_type", "")),
            ("الطول × العرض التقريبي (متر)", f"{form_data.get('land_l', '')}m x {form_data.get('land_w', '')}m"),
            ("ارتفاع المبنى / بيت الدرج (متر)", f"المبنى: {form_data.get('bldg_h', '')}م | بيت الدرج: {form_data.get('stair_h', '')}م"),
            ("فئة التعرض للرياح (ASCE 7)", form_data.get("exposure", "C")),
        ])
        build_section("3. الاحتياج الكهربائي ونوع المنظومة", [
            ("نوع المنظومة المطلوبة", form_data.get("system_type", "on_grid")),
            ("القدرة المستهدفة (kWp)", str(form_data.get("target_kwp", ""))),
            ("متوسط الاستهلاك الشهري (kWh)", str(form_data.get("monthly_kwh", ""))),
            ("متوسط الفاتورة الشهرية (ريال/دولار)", str(form_data.get("monthly_bill", ""))),
            ("سعة التخزين بالبطاريات (kWh) إن وجدت", str(form_data.get("battery_kwh", 0))),
        ])
        build_section("4. تفضيلات الهيكل والمعادن والمعدات", [
            ("نظام التوجيه والهيكل", form_data.get("mounting_mode", "fixed_optimal")),
            ("نوع المعدن المفضل", form_data.get("metal_type", "hdg_s275")),
            ("الألواح الشمسية المفضلة", form_data.get("panel_key", "Auto")),
            ("الانفرتر المفضل", form_data.get("inverter_key", "Auto")),
            ("ملاحظات / عوائق / متطلبات خاصة", form_data.get("notes", "")),
        ])
        footer_txt = "ارفع هذا الملف مباشرة في قسم (تحليل ملفات PDF) بالمنصة لتوليد التصميم 3D و2D وملفات AutoCAD وRevit وجدول الكميات تلقائياً."
    else:
        build_section("1. Client & Project Identification", [
            ("Project Name", form_data.get("project_name", "")),
            ("Client / Organization", form_data.get("client_name", "")),
            ("Phone / Email", form_data.get("contact", "")),
            ("City / Country", form_data.get("city", "")),
        ])
        build_section("2. Site Coordinates & Geometry", [
            ("GPS Coordinates (Lat, Lon)", f"{form_data.get('lat', '')}, {form_data.get('lon', '')}"),
            ("Site Type", form_data.get("site_type", "")),
            ("Approx. Dimensions L x W (m)", f"{form_data.get('land_l', '')}m x {form_data.get('land_w', '')}m"),
            ("Building / Staircase Height (m)", f"Bldg: {form_data.get('bldg_h', '')}m | Stair: {form_data.get('stair_h', '')}m"),
            ("Wind Exposure (ASCE 7-22)", form_data.get("exposure", "C")),
        ])
        build_section("3. Electrical Demand & System Scope", [
            ("System Type", form_data.get("system_type", "on_grid")),
            ("Target DC Capacity (kWp)", str(form_data.get("target_kwp", ""))),
            ("Monthly Energy Consumption (kWh)", str(form_data.get("monthly_kwh", ""))),
            ("Average Monthly Utility Bill", str(form_data.get("monthly_bill", ""))),
            ("LiFePO4 Battery Storage (kWh)", str(form_data.get("battery_kwh", 0))),
        ])
        build_section("4. Structural, Metal & Equipment Preferences", [
            ("Mounting / Tracking System", form_data.get("mounting_mode", "fixed_optimal")),
            ("Preferred Structural Metal", form_data.get("metal_type", "hdg_s275")),
            ("Preferred Solar Module", form_data.get("panel_key", "Auto")),
            ("Preferred Inverter", form_data.get("inverter_key", "Auto")),
            ("Special Notes / Obstacles / Requirements", form_data.get("notes", "")),
        ])
        footer_txt = "Upload this PDF back into the Platform's PDF Analyzer to automatically generate the full 3D/2D design, AutoCAD DXF, Revit IFC, and BOQ."

    story.append(Spacer(1, 3 * mm))
    story.append(Paragraph(_shape(footer_txt, is_ar), st_note))
    doc.build(story)
    return buf.getvalue()


def _parse_coords_any(text: str):
    dms_pat = r"(\d+(?:\.\d+)?)\s*[°d]\s*(\d+(?:\.\d+)?)\s*['′m]\s*(\d+(?:\.\d+)?)\s*[\"″s]?\s*([NSEWnsew])"
    matches = re.findall(dms_pat, text)
    if len(matches) >= 2:
        vals = {}
        for d, m, sec, hemi in matches[:2]:
            dec = float(d) + float(m) / 60.0 + float(sec) / 3600.0
            if hemi.upper() in ("S", "W"):
                dec = -dec
            vals["lat" if hemi.upper() in ("N", "S") else "lon"] = round(dec, 6)
        if "lat" in vals and "lon" in vals:
            return vals["lat"], vals["lon"]
    pair_pat = r"([-+]?\d{1,2}\.\d{3,7})\s*[,،\s]+\s*([-+]?\d{1,3}\.\d{3,7})"
    m_pair = re.search(pair_pat, text)
    if m_pair:
        la, lo = float(m_pair.group(1)), float(m_pair.group(2))
        if -90 <= la <= 90 and -180 <= lo <= 180:
            return round(la, 6), round(lo, 6)
    return None


def analyze_uploaded_pdf(pdf_bytes: bytes, gemini_api_key: str = "") -> dict:
    """
    يقرأ أي ملف PDF (عربي أو إنجليزي — رقمي أو ممسوح ضوئياً) ويستخرج منه معاملات التصميم الهندسي.
    1) يفحص إن كان الملف استمارة صادرة من المنصة لقراءتها بدقة 100%.
    2) إن توفر مفتاح Gemini API يرسل الملف مباشرة لـ Gemini 2.5 لقراءة الجداول والنصوص العربية والممسوحة ضوئياً.
    3) وإلا يستخدم محرك استخراج نصوص pypdf + محلل هندسي ثنائي اللغة (Regex).
    """
    extracted_text = ""
    # 1. فحص البيانات المضمنة في استمارة المنصة أولاً
    try:
        reader = PdfReader(io.BytesIO(pdf_bytes))
        meta = reader.metadata or {}
        kw_raw = str(meta.get("/Keywords", "") or "")
        if "SOLAR_AI_INTAKE_V1:" in kw_raw:
            json_part = kw_raw.split("SOLAR_AI_INTAKE_V1:", 1)[1].strip()
            parsed = json.loads(json_part)
            return {
                "status": "ok",
                "method": "Platform Smart Intake PDF (100% Exact Match)",
                "data": parsed,
                "summary_en": f"Loaded exact client intake form for '{parsed.get('project_name', 'Project')}'.",
                "summary_ar": f"تم استخراج بيانات استمارة العميل بدقة 100% للمشروع '{parsed.get('project_name', 'Project')}'.",
            }
        pages_txt = []
        for pg in reader.pages[:12]:
            pages_txt.append(pg.extract_text() or "")
        extracted_text = "\n".join(pages_txt).strip()
    except Exception:
        extracted_text = ""

    # 2. التحليل العميق عبر Gemini 2.5 Native PDF (يدعم العربية والإنجليزية والملفات المصورة/الفواتير)
    if gemini_api_key and gemini_api_key.strip():
        try:
            pdf_b64 = base64.b64encode(pdf_bytes).decode("ascii")
            prompt = (
                "You are a senior solar PV design engineer. Read this attached PDF document (may be Arabic or English, "
                "could be an RFP, client intake form, utility electricity bill, or site survey). Extract all solar project parameters "
                "and return ONLY valid JSON with these exact keys (use null if not mentioned):\n"
                "- project_name (string)\n"
                "- client_name (string)\n"
                "- lat (float or null)\n"
                "- lon (float or null)\n"
                "- site_type (one of: 'metal_hangar', 'concrete_roof', 'elevated_roof_canopy', 'ground_mount', 'carport', or null)\n"
                "- system_type (one of: 'on_grid', 'hybrid', 'off_grid', 'solar_pumping', or null)\n"
                "- mounting_mode (one of: 'fixed_optimal', 'fixed_space_opt', 'east_west_dome', 'tracker_1p', 'tracker_2p', 'tracker_dual', or null)\n"
                "- metal_type (one of: 'hdg_s275', 'magnelis_zm310', 'alu_6005_t5', 'pregalv_z275', or null)\n"
                "- target_kwp (float or null; if only monthly kWh or electricity bill is given, estimate needed kWp assuming 155 kWh/kWp/month)\n"
                "- monthly_kwh (float or null)\n"
                "- battery_kwh (float or null)\n"
                "- land_l (float in meters or null)\n"
                "- land_w (float in meters or null)\n"
                "- bldg_h (float in meters or null)\n"
                "- stair_h (float in meters or null)\n"
                "- panel_key (one of: 'AIKO_665W_MDE72Dw', 'AIKO_650W', 'LONGi_HiMO7_620W', 'Jinko_Neo_585W', 'Trina_Vertex_670W', or null)\n"
                "- inverter_key (one of: 'Deye_80kW_HV_Hybrid', 'Deye_50kW_Hybrid', 'Sungrow_110kW_OnGrid', 'Huawei_50kW_OnGrid', 'Huawei_100kW_OnGrid', 'Veichi_37kW_Pump', 'Veichi_75kW_Pump', or null)\n"
                "- summary_en (2-sentence engineering brief in English)\n"
                "- summary_ar (ملخص هندسي موجز من جملتين بالعربية)\n"
            )
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={gemini_api_key.strip()}"
            payload = {
                "contents": [{"parts": [{"text": prompt}, {"inline_data": {"mime_type": "application/pdf", "data": pdf_b64}}]}],
                "generationConfig": {"responseMimeType": "application/json"},
            }
            r = requests.post(url, json=payload, timeout=30)
            if r.status_code == 200:
                raw_json = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                ai_data = json.loads(raw_json)
                return {
                    "status": "ok",
                    "method": "Gemini 2.5 Native PDF AI (Arabic/English + OCR)",
                    "data": {k: v for k, v in ai_data.items() if v is not None},
                    "summary_en": ai_data.get("summary_en", "PDF analyzed successfully with AI."),
                    "summary_ar": ai_data.get("summary_ar", "تم تحليل ملف PDF واستخراج معطيات المشروع بالذكاء الاصطناعي."),
                }
        except Exception:
            pass

    # 3. المحلل المحلي المجاني (بدون API Key — يدعم النصوص العربية والإنجليزية)
    low = extracted_text.lower()
    data = {}

    coords = _parse_coords_any(extracted_text)
    if coords:
        data["lat"], data["lon"] = coords

    # القدرة المستهدفة (kWp / kW / كيلووات)
    m_kwp = re.search(r"(\d+(?:\.\d+)?)\s*(?:kwp|kw|كيلو\s*وات|كيلوواط)", low)
    if m_kwp:
        data["target_kwp"] = float(m_kwp.group(1))

    # الاستهلاك الشهري (kWh) لتقدير القدرة إن لم تُذكر
    m_kwh = re.search(r"(\d[\d,\.]*)\s*(?:kwh|كيلو\s*وات\s*ساعة)", low)
    if m_kwh:
        kwh_val = float(m_kwh.group(1).replace(",", ""))
        data["monthly_kwh"] = kwh_val
        if "target_kwp" not in data and kwh_val > 200:
            data["target_kwp"] = round(kwh_val / 155.0, 1)

    # الأبعاد (مثلاً 40x25 أو 40م × 25م)
    m_dim = re.search(r"(\d+(?:\.\d+)?)\s*(?:m|م|متر)?\s*[x×\*]\s*(\d+(?:\.\d+)?)\s*(?:m|م|متر)?", low)
    if m_dim:
        d1, d2 = float(m_dim.group(1)), float(m_dim.group(2))
        if 4.0 <= d1 <= 600.0 and 4.0 <= d2 <= 600.0:
            data["land_l"], data["land_w"] = max(d1, d2), min(d1, d2)

    # تصنيف الموقع
    if any(w in low for w in ["hangar", "warehouse", "metal roof", "هنجر", "مستودع", "شينكو", "سندوتش بانل"]):
        data["site_type"] = "metal_hangar"
    elif any(w in low for w in ["carport", "parking", "مواقف", "مظلة سيارات", "مظلات سيارات"]):
        data["site_type"] = "carport"
    elif any(w in low for w in ["staircase", "canopy", "بيت الدرج", "مظلة مرتفعة"]):
        data["site_type"] = "elevated_roof_canopy"
    elif any(w in low for w in ["ground", "farm", "agricultural", "open land", "أرض", "ارض", "مزرعة", "زراعية", "فضاء"]):
        data["site_type"] = "ground_mount"
    elif any(w in low for w in ["roof", "concrete", "building", "سطح", "مبنى", "خرساني"]):
        data["site_type"] = "concrete_roof"

    # نوع المنظومة
    if any(w in low for w in ["pump", "submersible", "بئر", "غطاس", "مضخة", "ضخ"]):
        data["system_type"] = "solar_pumping"
    elif any(w in low for w in ["hybrid", "battery", "lifepo4", "هجين", "بطاريات", "تخزين"]):
        data["system_type"] = "hybrid"
    elif any(w in low for w in ["off-grid", "off grid", "standalone", "منفصل", "مستقل"]):
        data["system_type"] = "off_grid"
    elif any(w in low for w in ["on-grid", "on grid", "grid-tied", "اون جريد", "أون جريد", "مرتبط بالشبكة"]):
        data["system_type"] = "on_grid"

    # نظام التتبع والمعدن
    if any(w in low for w in ["dual-axis", "dual axis", "ثنائي المحور"]):
        data["mounting_mode"] = "tracker_dual"
    elif any(w in low for w in ["2p tracker", "tracker 2p"]):
        data["mounting_mode"] = "tracker_2p"
    elif any(w in low for w in ["tracker", "single-axis", "متتبع", "تتبع الشمس"]):
        data["mounting_mode"] = "tracker_1p"
    elif any(w in low for w in ["east-west", "east west", "شرق غرب", "شرق-غرب"]):
        data["mounting_mode"] = "east_west_dome"

    if any(w in low for w in ["magnelis", "zm310", "posmac", "ماجنيليس"]):
        data["metal_type"] = "magnelis_zm310"
    elif any(w in low for w in ["aluminum", "aluminium", "6005", "ألمنيوم", "المنيوم"]):
        data["metal_type"] = "alu_6005_t5"

    # العلامات التجارية المفضلة
    if "aiko" in low or "ايكو" in low or "أيكو" in low:
        data["panel_key"] = "AIKO_665W_MDE72Dw" if "665" in low else "AIKO_650W"
    elif "longi" in low or "لونجي" in low:
        data["panel_key"] = "LONGi_HiMO7_620W"
    elif "trina" in low or "ترينا" in low:
        data["panel_key"] = "Trina_Vertex_670W"
    elif "jinko" in low or "جينكو" in low:
        data["panel_key"] = "Jinko_Neo_585W"

    if "deye" in low or "دايا" in low or "داي" in low:
        data["inverter_key"] = "Deye_80kW_HV_Hybrid" if "80" in low else "Deye_50kW_Hybrid"
    elif "sungrow" in low or "سنجرو" in low:
        data["inverter_key"] = "Sungrow_110kW_OnGrid"
    elif "veichi" in low or "فيتشي" in low:
        data["inverter_key"] = "Veichi_75kW_Pump" if "75" in low else "Veichi_37kW_Pump"
    elif "huawei" in low or "هواوي" in low:
        data["inverter_key"] = "Huawei_100kW_OnGrid" if "100" in low else "Huawei_50kW_OnGrid"

    if not data:
        return {
            "status": "partial",
            "method": "Local Text Parser (No structured fields found — add Gemini Key for scanned PDFs)",
            "data": {},
            "summary_en": "Could not extract text (PDF may be scanned image). Enter your free Gemini API Key in the sidebar to enable full Arabic/English AI OCR.",
            "summary_ar": "لم يُستخرج نص رقمي كافٍ (قد يكون الملف صورة ممسوحة ضوئياً). أدخل مفتاح Gemini API المجاني في القائمة الجانبية لتفعيل القراءة البصرية الكاملة لملفات PDF.",
        }

    return {
        "status": "ok",
        "method": "Built-in Bilingual PDF Parser (EN/AR)",
        "data": data,
        "summary_en": f"Extracted {len(data)} engineering parameters from PDF: {', '.join(data.keys())}.",
        "summary_ar": f"تم استخراج {len(data)} معامل هندسي من ملف PDF بنجاح: {', '.join(data.keys())}.",
    }
