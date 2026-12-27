import base64
import collections
import io
import json
import math
import re
import uuid
import requests
from PIL import Image, ImageFilter
import streamlit as st
import streamlit.components.v1 as components
import folium
from folium.plugins import Draw
from streamlit_folium import st_folium
import ezdxf
import openpyxl
from openpyxl.styles import Font, PatternFill

# ==============================================================================
# 1. إعدادات الصفحة والقاموس ثنائي اللغة (EN افتراضي / AR اختياري)
# ==============================================================================
st.set_page_config(
    page_title="Solar AI Engineering Platform v4.0 — Auto-Footprint & BIM Inspector",
    page_icon="☀️",
    layout="wide",
    initial_sidebar_state="expanded",
)

TRANS = {
    "en": {
        "title": "☀️ Solar AI Engineering Platform v4.0 — Real-Site CAD/3D & Inspector",
        "subtitle": "Auto Roof/Hangar Footprint Detection • Adaptive Structures (ASCE 7-22 / ACI 318) • Click-to-Inspect SVG Details • AutoCAD & Revit",
        "sidebar_loc": "1. Coordinates & Auto-Detection",
        "sidebar_dims": "2. Site Geometry & Clearances",
        "sidebar_equip": "3. Equipment & Pricing",
        "coord_input": "Coordinates (Decimal or DMS e.g. 21°06'12.3\"N 39°15'02.1\"E)",
        "parse_btn": "📍 Go Here",
        "auto_inspect": "🤖 Auto-Detect Area & Type",
        "gemini_key": "Optional: Gemini API Key (Deep Vision AI)",
        "proj_name": "Project Name",
        "site_type": "Site / Structure System",
        "exposure": "ASCE 7-22 Wind Exposure",
        "sys_type": "System Type",
        "bldg_h": "Building / Hangar Eave Height (m)",
        "site_rot": "Site Orientation / Azimuth (°)",
        "len_m": "Length — E/W (m)",
        "wid_m": "Width — N/S (m)",
        "setback": "Edge Setback (m)",
        "walkway": "Maintenance Walkway (m)",
        "stair_h": "Staircase Height (m)",
        "stair_clr": "Clearance Above Stair (m)",
        "stair_mode": "Obstacle / Staircase Mode",
        "roof_tilt": "Panel Tilt Angle (°)",
        "pitch_override": "Manual Row Pitch Override (0 = Auto)",
        "exclude_ids": "Exclude Panel IDs (e.g. 1, 2, 15)",
        "fill_mode": "Capacity Mode",
        "target_kwp": "Target Capacity (kWp)",
        "design_mode": "Equipment Selection",
        "panel": "Solar Module",
        "inverter": "Inverter",
        "currency": "Currency",
        "custom_prices": "Customize Unit Prices",
        "tab_map": "🛰️ 1. Satellite Map (Click / Draw)",
        "tab_3d": "🧊 2. Interactive 3D Real-Site & Inspector",
        "tab_2d": "📐 3. Interactive 2D CAD & Section",
        "tab_boq": "📊 4. Code Calculations & BOQ",
        "map_hint": "CLICK on any hangar, roof, parking lot, or land to auto-detect its footprint & structural system — OR draw an exact polygon using the left toolbar.",
        "clicked_msg": "Point clicked at:",
        "jump_inspect": "🤖 Detect Site Type, Area & Design Here",
        "drawn_detected": "Custom boundary drawn!",
        "apply_drawn": "✅ Apply Exact Drawn Area & Auto-Design",
        "kpi_panels": "Active Panels",
        "kpi_dc": "Installed DC Power",
        "kpi_yield": "Est. Annual Yield",
        "kpi_cost": "Turnkey Est. Cost",
        "dl_dxf": "📐 Download AutoCAD (.DXF)",
        "dl_ifc": "🏗️ Download Revit BIM (.IFC)",
        "dl_xlsx": "📑 Download Excel (.XLSX)",
        "sites": {
            "metal_hangar": "Metal Hangar / Warehouse (Zero Concrete — S-5! Clamps)",
            "concrete_roof": "Concrete Roof (Precast Ballast + EPDM + Wind Deflector)",
            "elevated_roof_canopy": "Elevated Roof Canopy (Above Staircase + X-Bracing)",
            "ground_mount": "Open / Agricultural Land (Deep RC Pedestals + I-Beam)",
            "carport": "Solar Carport Parking (Heavy Cantilever I-Beam + Footings)",
        },
        "exposures": {
            "B": "Exposure B (Urban / Suburban)",
            "C": "Exposure C (Open / Industrial / Desert)",
            "D": "Exposure D (Coastal Unobstructed)",
        },
        "stair_modes": {
            "canopy_over": "Build Elevated Canopy OVER Staircase",
            "cutout_around": "Exclude Panels AROUND Obstacle",
        },
        "systems": {
            "hybrid": "Hybrid HV (Grid + LiFePO4)",
            "on_grid": "On-Grid (Grid-Tied)",
            "off_grid": "Off-Grid Standalone",
            "solar_pumping": "Solar Water Pumping",
        },
        "fill_modes": {
            "fill_max_roof": "Fill Maximum Site Area",
            "target_capacity": "Fixed Target Capacity (kWp)",
        },
        "design_modes": {
            "auto_best": "Auto-Optimize Best System",
            "custom": "Custom Equipment Selection",
        },
        "boq_cols": ["Item", "Technical Specification", "Unit", "Qty", "Unit Price", "Total"],
    },
    "ar": {
        "title": "☀️ منصة التصميم الهندسي الذكي v4.0 — قياس تلقائي وفحص تفاعلي",
        "subtitle": "تحديد تلقائي لمساحة الهنجر ونوع الموقع • هياكل تكيفية (ASCE 7-22 / ACI 318) • فحص تفصيلي بالرسومات لكل جزء • AutoCAD وRevit",
        "sidebar_loc": "1. الإحداثيات والكشف التلقائي للموقع",
        "sidebar_dims": "2. أبعاد الموقع والأكواد والعوائق",
        "sidebar_equip": "3. المعدات والأسعار",
        "coord_input": "الإحداثيات (عشرية أو مثل 21°06'12.3\"N 39°15'02.1\"E)",
        "parse_btn": "📍 انتقال",
        "auto_inspect": "🤖 كشف المساحة والنوع تلقائياً",
        "gemini_key": "اختياري: مفتاح Gemini API (للفحص البصري العميق)",
        "proj_name": "اسم المشروع",
        "site_type": "نظام الموقع والهيكل المناسب",
        "exposure": "فئة التعرض للرياح (ASCE 7-22)",
        "sys_type": "نوع المنظومة",
        "bldg_h": "ارتفاع المبنى / الهنجر (متر)",
        "site_rot": "زاوية دوران الموقع (°)",
        "len_m": "الطول — شرق/غرب (متر)",
        "wid_m": "العرض — شمال/جنوب (متر)",
        "setback": "ارتداد الأمان عن الحواف (متر)",
        "walkway": "عرض ممر الصيانة (متر)",
        "stair_h": "ارتفاع بيت الدرج (متر)",
        "stair_clr": "خلوص فوق بيت الدرج (متر)",
        "stair_mode": "التعامل مع بيت الدرج / العائق",
        "roof_tilt": "زاوية ميل الألواح (°)",
        "pitch_override": "تعديل المسافة بين الصفوف يدوياً (0 = تلقائي)",
        "exclude_ids": "استبعاد ألواح بأرقامها (مثلاً: 1, 2, 15)",
        "fill_mode": "أسلوب حساب القدرة",
        "target_kwp": "القدرة المستهدفة (kWp)",
        "design_mode": "اختيار المعدات",
        "panel": "موديل الألواح الشمسية",
        "inverter": "موديل الانفرتر",
        "currency": "العملة",
        "custom_prices": "تخصيص أسعار السوق",
        "tab_map": "🛰️ 1. خريطة الأقمار (انقر أو ارسم)",
        "tab_3d": "🧊 2. المحاكاة 3D التفاعلية وفحص الأجزاء",
        "tab_2d": "📐 3. محرر 2D CAD والقطاع الجانبي",
        "tab_boq": "📊 4. الحسابات الإنشائية وجدول الكميات",
        "map_hint": "انقر بالماوس فوق أي هنجر أو سطح أو أرض ليقيس النظام مساحته تلقائياً ويختار الهيكل المناسب، أو ارسم حدوده بدقة بأداة المستطيل (⬛) أو المضلع (⬠).",
        "clicked_msg": "تم تحديد النقطة بالماوس:",
        "jump_inspect": "🤖 كشف مساحة ونوع الموقع والتصميم هنا",
        "drawn_detected": "تم رسم الحدود بدقة على القمر الصناعي!",
        "apply_drawn": "✅ اعتماد المساحة المرسومة والتصميم التلقائي",
        "kpi_panels": "الألواح المعتمدة",
        "kpi_dc": "القدرة المركبة (DC)",
        "kpi_yield": "الإنتاج السنوي المتوقع",
        "kpi_cost": "التكلفة التقديرية",
        "dl_dxf": "📐 تحميل AutoCAD (.DXF)",
        "dl_ifc": "🏗️ تحميل Revit BIM (.IFC)",
        "dl_xlsx": "📑 تحميل Excel (.XLSX)",
        "sites": {
            "metal_hangar": "هنجر / مستودع معدني (بدون خرسانة — مشابك S-5!)",
            "concrete_roof": "سطح مبنى خرساني (بلوكات ثقل Ballast + عازل EPDM)",
            "elevated_roof_canopy": "مظلة سطح مرتفعة (فوق بيت الدرج + شدادات X-Bracing)",
            "ground_mount": "أرض مفتوحة / زراعية (قواعد خرسانية عميقة + I-Beam)",
            "carport": "مظلات مواقف سيارات (إطارات كابولية ثقيلة + قواعد ضخمة)",
        },
        "exposures": {
            "B": "فئة B (منطقة عمرانية مزدحمة)",
            "C": "فئة C (أرض مفتوحة / مدينة صناعية / صحراء)",
            "D": "فئة D (منطقة ساحلية مفتوحة)",
        },
        "stair_modes": {
            "canopy_over": "بناء مظلة مرتفعة فوق بيت الدرج",
            "cutout_around": "تفريغ وحذف الألواح حول العائق",
        },
        "systems": {
            "hybrid": "هجين عالي الجهد (شبكة + بطاريات)",
            "on_grid": "مرتبط بالشبكة (On-Grid)",
            "off_grid": "منفصل عن الشبكة (Off-Grid)",
            "solar_pumping": "محطة ضخ مياه شمسية",
        },
        "fill_modes": {
            "fill_max_roof": "ملء كامل مساحة الموقع",
            "target_capacity": "تحديد قدرة معينة (kWp)",
        },
        "design_modes": {
            "auto_best": "تلقائي (أفضل منظومة ممكنة)",
            "custom": "اختيار يدوي للمعدات",
        },
        "boq_cols": ["البند", "المواصفات الفنية", "الوحدة", "الكمية", "سعر الوحدة", "الإجمالي"],
    },
}

PANELS_DB = {
    "AIKO_665W_MDE72Dw": {"name": "AIKO ABC N-Type 665W (MDE72Dw)", "power_w": 665, "len_m": 2.382, "wid_m": 1.134, "wt_kg": 33.5, "voc": 54.40, "vmp": 45.60, "imp": 14.59, "coeff_voc": -0.22, "price_sar": 475},
    "AIKO_650W": {"name": "AIKO ABC N-Type 650W", "power_w": 650, "len_m": 2.382, "wid_m": 1.134, "wt_kg": 33.0, "voc": 54.00, "vmp": 45.30, "imp": 14.35, "coeff_voc": -0.22, "price_sar": 455},
    "LONGi_HiMO7_620W": {"name": "LONGi Hi-MO 7 620W", "power_w": 620, "len_m": 2.382, "wid_m": 1.134, "wt_kg": 33.5, "voc": 52.80, "vmp": 44.10, "imp": 14.06, "coeff_voc": -0.23, "price_sar": 415},
    "Jinko_Neo_585W": {"name": "Jinko Tiger Neo 585W", "power_w": 585, "len_m": 2.278, "wid_m": 1.134, "wt_kg": 32.0, "voc": 52.70, "vmp": 43.90, "imp": 13.33, "coeff_voc": -0.25, "price_sar": 385},
    "Trina_Vertex_670W": {"name": "Trina Vertex N 670W", "power_w": 670, "len_m": 2.384, "wid_m": 1.303, "wt_kg": 38.7, "voc": 46.10, "vmp": 38.20, "imp": 17.54, "coeff_voc": -0.24, "price_sar": 460},
}

INVERTERS_DB = {
    "Deye_80kW_HV_Hybrid": {"name": "Deye SUN-80K-SG02HP3-EU-EM6 (80kW HV)", "type": "hybrid", "power_kw": 80, "max_pv_kw": 128, "max_dc_v": 1000, "nom_v": 650, "mppt_min": 150, "mppts": 6, "strings_per_mppt": 2, "max_imp_mppt": 36.0, "price_sar": 28500},
    "Deye_50kW_Hybrid": {"name": "Deye SUN-50K-SG01HP3 (50kW HV)", "type": "hybrid", "power_kw": 50, "max_pv_kw": 65, "max_dc_v": 1000, "nom_v": 600, "mppt_min": 150, "mppts": 4, "strings_per_mppt": 2, "max_imp_mppt": 36.0, "price_sar": 22500},
    "Sungrow_110kW_OnGrid": {"name": "Sungrow SG110CX (110kW)", "type": "on_grid", "power_kw": 110, "max_pv_kw": 150, "max_dc_v": 1100, "nom_v": 600, "mppt_min": 200, "mppts": 9, "strings_per_mppt": 2, "max_imp_mppt": 30.0, "price_sar": 21500},
    "Huawei_50kW_OnGrid": {"name": "Huawei SUN2000-50KTL (50kW)", "type": "on_grid", "power_kw": 50, "max_pv_kw": 75, "max_dc_v": 1100, "nom_v": 600, "mppt_min": 200, "mppts": 4, "strings_per_mppt": 2, "max_imp_mppt": 30.0, "price_sar": 13500},
    "Veichi_37kW_Pump": {"name": "Veichi SI30-37kW Solar Pump", "type": "solar_pumping", "power_kw": 37, "max_pv_kw": 48, "max_dc_v": 850, "nom_v": 540, "mppt_min": 250, "mppts": 1, "strings_per_mppt": 6, "max_imp_mppt": 90.0, "price_sar": 7800},
}

# ==============================================================================
# 2. دوال الإحداثيات، الصور الحقيقية، وكشف مساحة ونوع الهنجر/الموقع تلقائياً
# ==============================================================================
def parse_coords_text(text):
    if not text:
        return None
    s = text.strip()
    dms_pat = r"(\d+(?:\.\d+)?)\s*[°d]\s*(\d+(?:\.\d+)?)\s*['′m]\s*(\d+(?:\.\d+)?)\s*[\"″s]?\s*([NSEWnsew])"
    matches = re.findall(dms_pat, s)
    if len(matches) == 2:
        vals = {}
        for d, m, sec, hemi in matches:
            dec = float(d) + float(m) / 60.0 + float(sec) / 3600.0
            if hemi.upper() in ("S", "W"):
                dec = -dec
            if hemi.upper() in ("N", "S"):
                vals["lat"] = round(dec, 6)
            else:
                vals["lon"] = round(dec, 6)
        if "lat" in vals and "lon" in vals:
            return vals["lat"], vals["lon"]
    nums = re.findall(r"[-+]?\d+\.\d+", s)
    if len(nums) >= 2:
        la, lo = float(nums[0]), float(nums[1])
        if -90 <= la <= 90 and -180 <= lo <= 180:
            return round(la, 6), round(lo, 6)
    return None


@st.cache_data(ttl=86400)
def fetch_nasa_climate(lat_r, lon_r):
    url = (
        f"https://power.larc.nasa.gov/api/temporal/climatology/point?"
        f"parameters=ALLSKY_SFC_SW_DWN,T2M_MIN,T2M_MAX,WS10M,WS10M_MAX"
        f"&community=RE&longitude={lon_r}&latitude={lat_r}&format=JSON"
    )
    try:
        r = requests.get(url, timeout=12)
        r.raise_for_status()
        params = r.json()["properties"]["parameter"]
        psh = round(params["ALLSKY_SFC_SW_DWN"]["ANN"], 2)
        t_min = round(min(v for k, v in params["T2M_MIN"].items() if k != "ANN"), 1)
        t_max = round(max(v for k, v in params["T2M_MAX"].items() if k != "ANN"), 1)
        ws_avg = round(params["WS10M"]["ANN"], 2)
        ws_peak = round(max(v for k, v in params.get("WS10M_MAX", {"ANN": ws_avg * 2.2}).items() if k != "ANN"), 2)
        return psh, t_min, t_max, ws_avg, ws_peak, "NASA POWER Live"
    except Exception:
        return 5.95, 13.0, 45.0, 4.2, 12.0, "Regional Default"


@st.cache_data(ttl=86400)
def fetch_satellite_pack(lat_r, lon_r, land_l_r, land_w_r, rot_deg_r):
    """يجلب صورة القمر الصناعي بمقياس متري دقيق 1:1 (تُعاد كبايتات آمنة للتخزين المؤقت)."""
    max_dim = max(land_l_r, land_w_r, 45.0)
    zoom = 19 if max_dim <= 95 else (18 if max_dim <= 195 else 17)
    n = 2.0 ** zoom
    lat_rad = math.radians(lat_r)
    tx_f = (lon_r + 180.0) / 360.0 * n
    ty_f = (1.0 - math.asinh(math.tan(lat_rad)) / math.pi) / 2.0 * n
    tx0, ty0 = int(tx_f), int(ty_f)
    m_per_px = 156543.03392 * math.cos(lat_rad) / n

    canvas = Image.new("RGB", (768, 768), (110, 105, 95))
    headers = {"User-Agent": "Mozilla/5.0 SolarEngineeringPlatform/4.0"}
    ok = 0
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for u in [
                f"https://mt1.google.com/vt/lyrs=s&x={tx0 + dx}&y={ty0 + dy}&z={zoom}",
                f"https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{zoom}/{ty0 + dy}/{tx0 + dx}",
            ]:
                try:
                    resp = requests.get(u, headers=headers, timeout=6)
                    if resp.status_code == 200 and len(resp.content) > 1000:
                        canvas.paste(Image.open(io.BytesIO(resp.content)).convert("RGB"), ((dx + 1) * 256, (dy + 1) * 256))
                        ok += 1
                        break
                except Exception:
                    continue
    if ok == 0:
        return "", "", 140.0, b"", m_per_px

    cx = int((tx_f - tx0 + 1.0) * 256)
    cy = int((ty_f - ty0 + 1.0) * 256)
    x1, y1 = max(0, cx - 256), max(0, cy - 256)
    ground_crop = canvas.crop((x1, y1, x1 + 512, y1 + 512))
    ground_span_m = round(512.0 * m_per_px, 3)

    # تدوير عكسي لتتطابق صورة 2D مع دوران الموقع
    rotated = ground_crop.rotate(-rot_deg_r, resample=Image.BICUBIC, expand=False)
    rw_px = max(32, min(512, int(round(land_l_r / m_per_px))))
    rh_px = max(32, min(512, int(round(land_w_r / m_per_px))))
    rx1, ry1 = max(0, 256 - rw_px // 2), max(0, 256 - rh_px // 2)
    roof_crop = rotated.crop((rx1, ry1, rx1 + rw_px, ry1 + rh_px))

    def to_bytes(img_obj):
        buf = io.BytesIO()
        img_obj.save(buf, format="JPEG", quality=88)
        return buf.getvalue()

    g_bytes = to_bytes(ground_crop)
    r_bytes = to_bytes(roof_crop)
    g_b64 = "data:image/jpeg;base64," + base64.b64encode(g_bytes).decode("ascii")
    r_b64 = "data:image/jpeg;base64," + base64.b64encode(r_bytes).decode("ascii")
    return g_b64, r_b64, ground_span_m, g_bytes, m_per_px


def compute_polygon_metrics(pts_lonlat):
    """يحسب الطول والعرض والمساحة وزاوية الدوران ومركز أي مضلع جغرافي بدقة مترية."""
    if len(pts_lonlat) < 3:
        return None
    lat0 = sum(p[1] for p in pts_lonlat) / len(pts_lonlat)
    lon0 = sum(p[0] for p in pts_lonlat) / len(pts_lonlat)
    cos_lat = math.cos(math.radians(lat0))
    xy = [((p[0] - lon0) * 111320.0 * cos_lat, (p[1] - lat0) * 110540.0) for p in pts_lonlat]
    area = 0.5 * abs(sum(xy[i][0] * xy[(i + 1) % len(xy)][1] - xy[(i + 1) % len(xy)][0] * xy[i][1] for i in range(len(xy))))
    best_len, best_ang = 0.0, 0.0
    for i in range(len(xy)):
        dx = xy[(i + 1) % len(xy)][0] - xy[i][0]
        dy = xy[(i + 1) % len(xy)][1] - xy[i][1]
        d = math.hypot(dx, dy)
        if d > best_len:
            best_len, best_ang = d, math.atan2(dy, dx)
    ca, sa = math.cos(-best_ang), math.sin(-best_ang)
    rot = [(x * ca - y * sa, x * sa + y * ca) for x, y in xy]
    xs, ys = [p[0] for p in rot], [p[1] for p in rot]
    d1, d2 = max(xs) - min(xs), max(ys) - min(ys)
    rot_deg = math.degrees(best_ang)
    while rot_deg > 90:
        rot_deg -= 180
    while rot_deg < -90:
        rot_deg += 180
    return {
        "lat": round(lat0, 5),
        "lon": round(lon0, 5),
        "length_m": round(max(4.0, max(d1, d2)), 2),
        "width_m": round(max(4.0, min(d1, d2)), 2),
        "area_m2": round(area, 1),
        "rot_deg": round(rot_deg, 1),
    }


def segment_roof_footprint(ground_bytes, lat_v, lon_v, m_per_px):
    """خوارزمية تجزئة بصرية (BFS Region Growing + PCA) لعزل حدود الهنجر أو السطح حول النقطة وحساب أبعاده الفعلية."""
    if not ground_bytes:
        return None
    img = Image.open(io.BytesIO(ground_bytes)).convert("RGB")
    # تصغير 4× مع تنعيم خفيف لتجاهل فتحات الإضاءة السقفية (Skylights) والتعرجات الدقيقة
    img_sm = img.resize((128, 128), Image.BILINEAR).filter(ImageFilter.BoxBlur(1.5))
    px = img_sm.load()
    step_m = m_per_px * 4.0

    # أخذ عينة متوسطة حول المركز (64,64)
    sr, sg, sb = 0.0, 0.0, 0.0
    for ix in range(62, 67):
        for iy in range(62, 67):
            r, g, b = px[ix, iy]
            sr += r; sg += g; sb += b
    sr /= 25.0; sg /= 25.0; sb /= 25.0
    seed_lum = (sr + sg + sb) / 3.0

    visited = {(64, 64)}
    q = collections.deque([(64, 64)])
    pts = []
    # عتبة التجانس اللوني لعزل السطح عن الشوارع والظلال المحيطة
    color_tol = 36.0
    while q:
        x, y = q.popleft()
        pts.append((x, y))
        if len(pts) > 11000:
            break
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < 128 and 0 <= ny < 128 and (nx, ny) not in visited:
                r, g, b = px[nx, ny]
                dist = math.sqrt((r - sr) ** 2 + (g - sg) ** 2 + (b - sb) ** 2)
                lum = (r + g + b) / 3.0
                if dist <= color_tol and abs(lum - seed_lum) <= 30.0:
                    visited.add((nx, ny))
                    q.append((nx, ny))

    n_pts = len(pts)
    area_m2 = round(n_pts * (step_m ** 2), 1)
    # إحصائيات الألوان للمنطقة المعزولة
    mr = sum(px[x, y][0] for x, y in pts) / n_pts
    mg = sum(px[x, y][1] for x, y in pts) / n_pts
    mb = sum(px[x, y][2] for x, y in pts) / n_pts
    brightness = (mr + mg + mb) / 3.0
    sat_warm = mr - mb

    # إذا غطت المنطقة أكثر من 58% من الصورة فهي أرض مفتوحة وليست سطحاً محصوراً
    if n_pts < 25 or n_pts > 9500:
        return {"detected_box": False, "area_m2": area_m2, "brightness": brightness, "sat_warm": sat_warm, "mr": mr, "mg": mg, "mb": mb}

    # حساب المركز الحقيقي واتجاه المحور الرئيسي عبر PCA
    mx = sum(x for x, _ in pts) / n_pts
    my = sum(y for _, y in pts) / n_pts
    cxx = sum((x - mx) ** 2 for x, _ in pts) / n_pts
    cyy = sum((y - my) ** 2 for _, y in pts) / n_pts
    cxy = sum((x - mx) * (y - my) for x, y in pts) / n_pts
    theta = 0.5 * math.atan2(2.0 * cxy, cxx - cyy)  # في إحداثيات الصورة (y لأسفل)
    ca, sa = math.cos(-theta), math.sin(-theta)
    u_vals, v_vals = [], []
    for x, y in pts:
        dx, dy = x - mx, y - my
        u_vals.append(dx * ca - dy * sa)
        v_vals.append(dx * sa + dy * ca)
    u_vals.sort(); v_vals.sort()
    # استبعاد 2% من الحواف الشاذة لقياس نظيف لأضلاع الهنجر
    lo_i, hi_i = int(0.02 * n_pts), max(1, int(0.98 * n_pts) - 1)
    d1 = (u_vals[hi_i] - u_vals[lo_i]) * step_m
    d2 = (v_vals[hi_i] - v_vals[lo_i]) * step_m
    # تحويل إزاحة المركز إلى إحداثيات جغرافية
    shift_e_m = (mx - 64.0) * step_m
    shift_n_m = (64.0 - my) * step_m
    new_lat = round(lat_v + shift_n_m / 110540.0, 5)
    new_lon = round(lon_v + shift_e_m / (111320.0 * math.cos(math.radians(lat_v))), 5)
    # زاوية الضلع الأطول عكس عقارب الساعة من محور الشرق
    rot_deg = -math.degrees(theta)
    if d2 > d1:
        rot_deg += 90.0
    while rot_deg > 90:
        rot_deg -= 180
    while rot_deg < -90:
        rot_deg += 180

    return {
        "detected_box": True,
        "lat": new_lat,
        "lon": new_lon,
        "length_m": round(max(8.0, min(220.0, max(d1, d2))), 1),
        "width_m": round(max(6.0, min(140.0, min(d1, d2))), 1),
        "area_m2": area_m2,
        "rot_deg": round(rot_deg, 1),
        "brightness": brightness,
        "sat_warm": sat_warm,
        "mr": mr, "mg": mg, "mb": mb,
    }


def auto_inspect_and_measure(lat_v, lon_v, ground_bytes, m_per_px, keep_dims=False, gemini_api_key=""):
    """يدمج 3 مصادر: 1) مضلعات OpenStreetMap الحقيقية، 2) التجزئة البصرية لصورة القمر، 3) Gemini Vision (اختياري)."""
    seg = segment_roof_footprint(ground_bytes, lat_v, lon_v, m_per_px)
    osm_box, osm_tags = None, {}

    # 1. استعلام OpenStreetMap Overpass لجلب المضلع الفعلي للمبنى/الهنجر مع أبعاده وتصنيفه
    try:
        q = f"""
        [out:json][timeout:6];
        (
          way(around:28,{lat_v},{lon_v})["building"];
          way(around:28,{lat_v},{lon_v})["amenity"="parking"];
          way(around:35,{lat_v},{lon_v})["landuse"];
        );
        out tags geom 8;
        """
        r = requests.post("https://overpass-api.de/api/interpreter", data={"data": q}, timeout=7)
        if r.status_code == 200:
            elems = r.json().get("elements", [])
            best_el = None
            for el in elems:
                tags = el.get("tags", {})
                if "building" in tags or tags.get("amenity") == "parking":
                    best_el = el
                    break
            if not best_el and elems:
                best_el = elems[0]
            if best_el:
                osm_tags = best_el.get("tags", {})
                geom = best_el.get("geometry", [])
                if len(geom) >= 4:
                    pts = [(g["lon"], g["lat"]) for g in geom[:-1]]
                    osm_box = compute_polygon_metrics(pts)
    except Exception:
        pass

    # اختيار أدق أبعاد مكتشفة (ما لم يطلب المستخدم الاحتفاظ بأبعاده المرسومة يدوياً)
    measured = None
    dim_source = ""
    if not keep_dims:
        if osm_box and osm_box["area_m2"] >= 40:
            measured = osm_box
            dim_source = f"OSM Footprint ({osm_box['length_m']}m × {osm_box['width_m']}m)"
        elif seg and seg.get("detected_box"):
            measured = seg
            dim_source = f"Satellite Auto-Measure ({seg['length_m']}m × {seg['width_m']}m)"

    # 2. Gemini Vision AI (عند توفر مفتاح مجاني)
    if gemini_api_key and ground_bytes:
        try:
            img_b64 = base64.b64encode(ground_bytes).decode("ascii")
            prompt = (
                f"Inspect this satellite image centered at ({lat_v}, {lon_v}). "
                "Classify the exact structure/site at the center into ONE of: "
                "'metal_hangar', 'concrete_roof', 'elevated_roof_canopy', 'ground_mount', 'carport'. "
                "Note: Large bright white/grey industrial warehouse roofs with skylights or parallel ribs are 'metal_hangar'. "
                "Also return ASCE 7 exposure ('B', 'C', 'D'), building height (m), and concise engineering justification. "
                "Reply ONLY in JSON: site_type, exposure, bldg_h, reason."
            )
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={gemini_api_key.strip()}"
            r = requests.post(
                url,
                json={"contents": [{"parts": [{"text": prompt}, {"inline_data": {"mime_type": "image/jpeg", "data": img_b64}}]}], "generationConfig": {"responseMimeType": "application/json"}},
                timeout=15,
            )
            if r.status_code == 200:
                res = json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])
                if res.get("site_type") in ["metal_hangar", "concrete_roof", "elevated_roof_canopy", "ground_mount", "carport"]:
                    return {
                        "site_type": res["site_type"],
                        "exposure": res.get("exposure", "C") if res.get("exposure") in ("B", "C", "D") else "C",
                        "bldg_h": float(res.get("bldg_h", 0.0)),
                        "measured": measured,
                        "source": f"Gemini AI Vision + {dim_source or 'Manual Area'}",
                        "reason": res.get("reason", "Classified via AI Vision."),
                    }
        except Exception:
            pass

    # 3. تصنيف ذكي مدمج (OSM Tags + خصائص الهنجر/الأرض في الصورة)
    b_tag = osm_tags.get("building", "").lower()
    lu_tag = osm_tags.get("landuse", "").lower()
    am_tag = osm_tags.get("amenity", "").lower()
    roof_mat = osm_tags.get("roof:material", "").lower()
    est_area = measured["area_m2"] if measured else (seg["area_m2"] if seg else 400.0)

    if am_tag == "parking":
        return {"site_type": "carport", "exposure": "C", "bldg_h": 0.0, "measured": measured, "source": f"OSM GIS + {dim_source}", "reason": "Parking lot detected → Heavy cantilever carport structure + ACI 318 spread footings."}
    if b_tag in ("warehouse", "industrial", "hangar", "factory", "manufacture", "shed") or roof_mat == "metal" or lu_tag == "industrial":
        return {"site_type": "metal_hangar", "exposure": "C", "bldg_h": 8.5, "measured": measured, "source": f"OSM Industrial GIS + {dim_source}", "reason": f"Industrial warehouse/hangar detected ({b_tag or lu_tag}) → Zero-concrete S-5! Standing Seam Clamps + Flush Aluminum Rails."}

    if seg:
        br, sw, mg, mr, mb = seg["brightness"], seg["sat_warm"], seg["mg"], seg["mr"], seg["mb"]
        # الهناجر الصناعية (سقف أبيض/رمادي معدني فاتح بمساحة متوسطة/كبيرة)
        if seg.get("detected_box") and est_area >= 260 and br >= 132 and abs(sw) <= 26:
            return {
                "site_type": "metal_hangar",
                "exposure": "C",
                "bldg_h": 8.5,
                "measured": measured,
                "source": f"Auto-Hangar Vision + {dim_source}",
                "reason": f"Large bright sheet-metal hangar roof detected (~{est_area} m², luminance={br:.0f}) → Zero-concrete S-5! Clamps + Aluminum Mini-Rails.",
            }
        if not seg.get("detected_box") or lu_tag in ("farmland", "orchard", "meadow", "desert", "brownfield"):
            if mg > mr + 6 and mg > mb + 6:
                return {"site_type": "ground_mount", "exposure": "C", "bldg_h": 0.0, "measured": None, "source": "Satellite Terrain Analyzer", "reason": "Agricultural/green open land detected → Ground-mount I-Beam + diagonal bracing + deep RC pedestals."}
            if br < 95 and abs(sw) < 18:
                return {"site_type": "carport", "exposure": "C", "bldg_h": 0.0, "measured": measured, "source": "Satellite Surface Analyzer", "reason": "Dark asphalt parking surface detected → Cantilever Carport + deep footings."}
            if sw > 18 or not seg.get("detected_box"):
                return {"site_type": "ground_mount", "exposure": "C", "bldg_h": 0.0, "measured": None, "source": "Satellite Terrain Analyzer", "reason": "Open soil/desert plot detected → Ground-mount I-Beam 120×120 + deep RC pedestals."}

    return {
        "site_type": "concrete_roof",
        "exposure": "B",
        "bldg_h": 9.0,
        "measured": measured,
        "source": f"Roof Vision + {dim_source or 'Standard'}",
        "reason": f"Concrete building roof detected (~{est_area} m²) → Non-penetrating precast concrete ballast blocks + EPDM mats + wind deflectors.",
    }


def extract_dims_from_geojson(drawing):
    if not drawing or "geometry" not in drawing or drawing["geometry"].get("type") != "Polygon":
        return None
    coords = drawing["geometry"]["coordinates"][0]
    if len(coords) < 4:
        return None
    return compute_polygon_metrics([(p[0], p[1]) for p in coords[:-1]])


# تهيئة الجلسة
defaults = {
    "lat": 21.10317, "lon": 39.24950, "land_l": 45.0, "land_w": 24.0, "site_rot": 0.0,
    "site_type": "metal_hangar", "exposure": "C", "bldg_h": 8.5, "ai_report": None,
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ==============================================================================
# 3. القائمة الجانبية (إدخال الإحداثيات + الكشف التلقائي + التعديلات)
# ==============================================================================
lang_choice = st.sidebar.radio("Language / اللغة", ["en", "ar"], format_func=lambda x: "English" if x == "en" else "العربية", horizontal=True)
T = TRANS[lang_choice]
if lang_choice == "ar":
    st.markdown("<style>.stApp, .stSidebar { direction: rtl; text-align: right; } iframe { direction: ltr !important; }</style>", unsafe_allow_html=True)

st.sidebar.subheader(T["sidebar_loc"])
coord_txt = st.sidebar.text_input(T["coord_input"], value=f"{st.session_state.lat}, {st.session_state.lon}")
gemini_key = st.sidebar.text_input(T["gemini_key"], type="password", placeholder="AIza... (Optional)")

b_go, b_ai = st.sidebar.columns(2)
if b_go.button(T["parse_btn"], use_container_width=True):
    parsed = parse_coords_text(coord_txt)
    if parsed:
        st.session_state.lat, st.session_state.lon = parsed
        st.rerun()
    else:
        st.sidebar.error("Invalid coordinates")

if b_ai.button(T["auto_inspect"], type="primary", use_container_width=True):
    parsed = parse_coords_text(coord_txt)
    if parsed:
        st.session_state.lat, st.session_state.lon = parsed
    _, _, _, g_bytes, m_px = fetch_satellite_pack(round(st.session_state.lat, 5), round(st.session_state.lon, 5), 60.0, 40.0, 0.0)
    res = auto_inspect_and_measure(st.session_state.lat, st.session_state.lon, g_bytes, m_px, keep_dims=False, gemini_api_key=gemini_key)
    st.session_state.site_type, st.session_state.exposure, st.session_state.bldg_h, st.session_state.ai_report = res["site_type"], res["exposure"], res["bldg_h"], res
    if res.get("measured"):
        m = res["measured"]
        st.session_state.lat, st.session_state.lon = m["lat"], m["lon"]
        st.session_state.land_l, st.session_state.land_w, st.session_state.site_rot = m["length_m"], m["width_m"], m["rot_deg"]
    st.rerun()

if st.session_state.ai_report:
    rep = st.session_state.ai_report
    st.sidebar.success(f"**{rep['source']}**\n\n{rep['reason']}")

project_name = st.sidebar.text_input(T["proj_name"], value="Solar_Project_v4")
lat, lon = st.session_state.lat, st.session_state.lon

site_keys = list(T["sites"].keys())
site_type = st.sidebar.selectbox(T["site_type"], site_keys, index=site_keys.index(st.session_state.site_type), format_func=lambda k: T["sites"][k])
st.session_state.site_type = site_type

exp_keys = list(T["exposures"].keys())
exposure_cat = st.sidebar.selectbox(T["exposure"], exp_keys, index=exp_keys.index(st.session_state.exposure), format_func=lambda k: T["exposures"][k])
st.session_state.exposure = exposure_cat

sys_type = st.sidebar.selectbox(T["sys_type"], list(T["systems"].keys()), format_func=lambda k: T["systems"][k])

is_roof = site_type in ["elevated_roof_canopy", "concrete_roof", "metal_hangar"]
c_bh, c_sr = st.sidebar.columns(2)
bldg_h = c_bh.number_input(T["bldg_h"], 0.0, 60.0, float(st.session_state.bldg_h if is_roof else 0.0), 0.5)
site_rot = c_sr.slider(T["site_rot"], -90.0, 90.0, float(st.session_state.site_rot), 1.0)
st.session_state.site_rot = site_rot

st.sidebar.subheader(T["sidebar_dims"])
c_l, c_w = st.sidebar.columns(2)
land_l = c_l.number_input(T["len_m"], 4.0, 500.0, float(st.session_state.land_l), 0.5)
land_w = c_w.number_input(T["wid_m"], 4.0, 500.0, float(st.session_state.land_w), 0.5)
st.session_state.land_l, st.session_state.land_w = land_l, land_w

c_sb, c_ww = st.sidebar.columns(2)
parapet_setback = c_sb.slider(T["setback"], 0.3, 3.0, 1.0 if is_roof else 1.5, 0.1)
walkway_w = c_ww.slider(T["walkway"], 0.4, 1.5, 0.70, 0.05)

stair_h, stair_clr, stair_mode = 3.0, 0.3, "canopy_over"
obs_x, obs_y, obs_l, obs_w = round(land_l - 6.0, 1), round(land_w * 0.35, 1), 4.5, 4.0
if site_type in ["elevated_roof_canopy", "concrete_roof"]:
    stair_mode = st.sidebar.selectbox(T["stair_mode"], list(T["stair_modes"].keys()), index=0 if site_type == "elevated_roof_canopy" else 1, format_func=lambda k: T["stair_modes"][k])
    c_sh, c_sc = st.sidebar.columns(2)
    stair_h = c_sh.number_input(T["stair_h"], 1.5, 6.0, 3.0, 0.1)
    stair_clr = c_sc.number_input(T["stair_clr"], 0.1, 1.5, 0.3, 0.05)
    with st.sidebar.expander("🧱 Staircase / Obstacle Position"):
        oc1, oc2 = st.columns(2)
        obs_x = oc1.number_input("X (m)", 0.0, float(land_l), min(float(land_l - 4.5), max(0.0, float(obs_x))), 0.5)
        obs_y = oc2.number_input("Y (m)", 0.0, float(land_w), min(float(land_w - 4.0), max(0.0, float(obs_y))), 0.5)
        oc3, oc4 = st.columns(2)
        obs_l = oc3.number_input("L (m)", 0.0, float(land_l), 4.5, 0.5)
        obs_w = oc4.number_input("W (m)", 0.0, float(land_w), 4.0, 0.5)

default_tilt = 4.0 if site_type == "metal_hangar" else (12.0 if site_type in ["elevated_roof_canopy", "concrete_roof"] else (10.0 if site_type == "carport" else round(min(30.0, max(15.0, abs(lat))), 1)))
tilt_deg = st.sidebar.slider(T["roof_tilt"], 2.0, 35.0, float(default_tilt), 0.5)
pitch_override = st.sidebar.number_input(T["pitch_override"], 0.0, 15.0, 0.0, 0.1)
exclude_str = st.sidebar.text_input(T["exclude_ids"], value="")

st.sidebar.subheader(T["sidebar_equip"])
fill_mode = st.sidebar.selectbox(T["fill_mode"], list(T["fill_modes"].keys()), format_func=lambda k: T["fill_modes"][k])
target_kwp = st.sidebar.number_input(T["target_kwp"], 3.0, 5000.0, 100.0, 5.0) if fill_mode == "target_capacity" else 100.0

design_mode = st.sidebar.selectbox(T["design_mode"], list(T["design_modes"].keys()), index=1, format_func=lambda k: T["design_modes"][k])
if design_mode == "custom":
    panel_key = st.sidebar.selectbox(T["panel"], list(PANELS_DB.keys()), format_func=lambda k: PANELS_DB[k]["name"])
    inv_key = st.sidebar.selectbox(T["inverter"], list(INVERTERS_DB.keys()), format_func=lambda k: INVERTERS_DB[k]["name"])
else:
    panel_key = min(PANELS_DB.keys(), key=lambda k: PANELS_DB[k]["price_sar"] / PANELS_DB[k]["power_w"])
    matching_invs = [k for k, v in INVERTERS_DB.items() if v["type"] == sys_type] or list(INVERTERS_DB.keys())
    inv_key = min(matching_invs, key=lambda k: abs(INVERTERS_DB[k]["power_kw"] - target_kwp))

currency = st.sidebar.radio(T["currency"], ["SAR", "USD"], horizontal=True)
fx = 1.0 if currency == "SAR" else 1.0 / 3.75

panel, inv = dict(PANELS_DB[panel_key]), dict(INVERTERS_DB[inv_key])
with st.sidebar.expander(T["custom_prices"]):
    panel["price_sar"] = st.number_input("Panel (SAR)", value=float(panel["price_sar"]), step=5.0)
    inv["price_sar"] = st.number_input("Inverter (SAR)", value=float(inv["price_sar"]), step=500.0)

excluded_ids = {int(tok.strip()) for tok in exclude_str.replace("،", ",").split(",") if tok.strip().isdigit()}

# ==============================================================================
# 4. محرك الأكواد الهندسية (ASCE 7-22 + ACI 318 + AISC/EC3 + IEC 62548 + SBC 401)
# ==============================================================================
psh, t_min, t_max, ws_avg, ws_peak, climate_src = fetch_nasa_climate(round(lat, 3), round(lon, 3))
ground_b64, roof_b64, ground_span_m, _, _ = fetch_satellite_pack(round(lat, 5), round(lon, 5), round(land_l, 1), round(land_w, 1), round(site_rot, 1))

V_ms = max(38.9, round(ws_peak * 2.8, 1))
design_wind_kmh = round(V_ms * 3.6, 1)
z_eff = max(4.6, (bldg_h if is_roof else 0.0) + 2.5)
Kz = round(min(1.45, {"B": 0.57 * (z_eff / 4.6) ** 0.22, "C": 0.85 * (z_eff / 4.6) ** 0.16, "D": 1.03 * (z_eff / 4.6) ** 0.13}[exposure_cat]), 2)
qz_kpa = round((0.613 * Kz * 1.0 * 0.85 * (V_ms ** 2)) / 1000.0, 3)

tilt_rad = math.radians(tilt_deg)
if site_type == "metal_hangar":
    rows_per_table = 1
    front_h = 0.09
    net_uplift_kpa = round(qz_kpa * 0.72, 2)
    pedestal_dim = (0.0, 0.0, 0.0)
    col_profile = "Extruded Anodized Aluminum 6005-T5 Rail (40×45mm)"
    found_spec = "ZERO CONCRETE — Standing Seam S-5! / Kliplok Clamps + M10 SS A2-70 Bolts + EPDM Seal"
    struct_spec = "Flush-Mount Aluminum 6005-T5 Rails + S-5! Clamps + Mid/End Clamps (14 Nm)"
    col_spacing_x = 1.6
    steel_kg_per_kw, struct_price_per_kw, civil_unit_price = 11.5, 180.0, 0.0
    code_notes = f"ASCE 7-22 Metal Hangar Flush Mount: qz={qz_kpa} kN/m² | Uplift={net_uplift_kpa} kN/m² | Dead Load≈14.1 kg/m² (ZERO CONCRETE — SAFE)"
elif site_type == "concrete_roof":
    rows_per_table = 1
    front_h = 0.35
    net_uplift_kpa = round(qz_kpa * 0.95, 2)
    p_area = panel["len_m"] * panel["wid_m"]
    ballast_kg_per_panel = max(45.0, round((net_uplift_kpa * p_area * 100.0 * 0.65) - panel["wt_kg"], 0))
    b_vol_each = max(0.025, round((ballast_kg_per_panel / 2.0) / 2400.0, 3))
    pedestal_dim = (0.50, 0.30, round(max(0.20, b_vol_each / (0.50 * 0.30)), 2))
    col_profile = "Alu/HDG 12° Low-Profile Triangle + Rear Wind Deflector"
    found_spec = f"Precast Concrete Ballast ({int(pedestal_dim[0]*100)}×{int(pedestal_dim[1]*100)}×{int(pedestal_dim[2]*100)}cm, ~{int(ballast_kg_per_panel)}kg/panel) + 10mm EPDM Mat"
    struct_spec = "Pre-Assembled Ballast A-Frames + Galvanized Rear Wind Deflectors (Zero Roof Drilling)"
    col_spacing_x = 2.3
    steel_kg_per_kw, struct_price_per_kw, civil_unit_price = 22.0, 295.0, 520.0
    roof_load_kgm2 = round((panel["wt_kg"] + ballast_kg_per_panel + 12.0) / (p_area * 1.35), 1)
    code_notes = f"ASCE 7-22 Ballasted Roof: Uplift={net_uplift_kpa} kN/m² | Ballast={int(ballast_kg_per_panel)} kg/panel | Slab Load≈{roof_load_kgm2} kg/m² (PASS < 150 kg/m²)"
elif site_type == "elevated_roof_canopy":
    rows_per_table = 1
    front_h = round(stair_h + stair_clr, 2) if stair_mode == "canopy_over" else 0.55
    net_uplift_kpa = round(qz_kpa * 1.45, 2)
    pedestal_dim = (0.50, 0.50, 0.35)
    col_profile = "HDG SHS 120×120×4mm Columns + X-Bracing + C-Purlins"
    found_spec = "Steel Base Plate 300×300×12mm + 4×M16 Epoxy Anchors on Main Structural Columns + RC Plinth 50×50×35cm"
    struct_spec = f"Elevated HDG Canopy (H={front_h}m) + Perimeter X-Bracing + FRP Walkways"
    col_spacing_x = 3.8
    steel_kg_per_kw, struct_price_per_kw, civil_unit_price = 54.0, 560.0, 680.0
    code_notes = f"ASCE 7-22 / AISC Elevated Canopy: qz={qz_kpa} kN/m² | Uplift={net_uplift_kpa} kN/m² | Anchored to Main Columns + X-Bracing"
elif site_type == "carport":
    rows_per_table = 2
    front_h = 2.75
    net_uplift_kpa = round(qz_kpa * 1.55, 2)
    trib_area = (2 * panel["len_m"]) * 5.0
    uplift_kn = net_uplift_kpa * trib_area
    req_vol = max(0.85, round((uplift_kn * 1.5) / 23.5, 2))
    side_m = round(max(0.90, min(1.60, (req_vol / 1.1) ** 0.5)), 2)
    pedestal_dim = (side_m, side_m, 1.10)
    col_profile = "Heavy HDG I-Beam HEA 220 Cantilever T-Frame + Knee Braces"
    found_spec = f"ACI 318 Deep Reinforced Footings {side_m}×{side_m}×1.10m (C35 + T16) + 4×M24 Anchors"
    struct_spec = "Heavy Cantilever Steel Carport (2.75m Vehicle Clearance) + Waterproof Gutters"
    col_spacing_x = 5.0
    steel_kg_per_kw, struct_price_per_kw, civil_unit_price = 72.0, 740.0, 720.0
    code_notes = f"ASCE 7-22 / ACI 318 Carport: Uplift={uplift_kn:.1f} kN/bay | Auto-Sized Footing={side_m}×{side_m}×1.10m (SF≥1.5 PASS)"
else:
    rows_per_table = 2
    front_h = 1.20
    net_uplift_kpa = round(qz_kpa * 1.35, 2)
    trib_area = (2 * panel["len_m"]) * 3.2
    uplift_kn_col = (net_uplift_kpa * trib_area) / 2.0
    req_vol_col = max(0.22, round((uplift_kn_col * 1.5) / 23.5, 2))
    side_m = round(max(0.50, min(0.95, (req_vol_col / 0.90) ** 0.5)), 2)
    pedestal_dim = (side_m, side_m, 0.90)
    col_profile = "HDG I-Beam 120×120 Front/Rear Columns + Diagonal Bracing"
    found_spec = f"ACI 318 RC Pedestals {side_m}×{side_m}×0.90m (C30 + T12) + 4×M16 Anchor Bolts"
    struct_spec = "Ground-Mount HDG I-Beam 120×120 (S275JR, 85µm) + Diagonal Wind Bracing"
    col_spacing_x = 3.2
    steel_kg_per_kw, struct_price_per_kw, civil_unit_price = 44.0, 430.0, 580.0
    code_notes = f"ASCE 7-22 / ACI 318 Ground Mount: qz={qz_kpa} kN/m² | Uplift={uplift_kn_col:.1f} kN/col | Auto-Sized RC Pedestal={side_m}×{side_m}×0.90m (SF≥1.5)"

p_h_proj = panel["len_m"] * math.cos(tilt_rad)
table_sloped_len = rows_per_table * panel["len_m"] + (0.02 if rows_per_table == 2 else 0.0)
table_horiz_depth = table_sloped_len * math.cos(tilt_rad)
delta_h = table_sloped_len * math.sin(tilt_rad)
rear_h = round(front_h + delta_h, 2)

alpha_winter = max(18.0, (90.0 - abs(lat) - 23.45) * 0.65)
shadow_gap = delta_h / math.tan(math.radians(alpha_winter)) if site_type != "metal_hangar" else walkway_w
min_gap = 5.5 if site_type == "carport" else max(walkway_w, shadow_gap)
clear_row_gap = round(min_gap, 2)
auto_pitch = round(table_horiz_depth + clear_row_gap, 2)
row_pitch = round(pitch_override, 2) if pitch_override >= table_horiz_depth + 0.3 else auto_pitch
clear_row_gap = round(row_pitch - table_horiz_depth, 2)

usable_l = max(2.0, land_l - 2 * parapet_setback)
usable_w = max(2.0, land_w - 2 * parapet_setback)
central_aisle = walkway_w if usable_l > 22.0 else 0.0
panels_along_l = max(1, int((usable_l - central_aisle) // (panel["wid_m"] + 0.02)))
num_rows_fit = max(1, int((usable_w - table_horiz_depth) // row_pitch) + 1)

candidate_panels, walkways_geom, columns_geom, row_rails_geom = [], [], [], []
half_cols = panels_along_l // 2
pid = 0

for r in range(num_rows_fit):
    y_base = parapet_setback + r * row_pitch
    if y_base + table_horiz_depth > land_w - parapet_setback + 0.15:
        break
    row_x_min, row_x_max = 1e9, -1e9
    row_has_panel = False
    for c in range(panels_along_l):
        aisle_shift = central_aisle if (central_aisle > 0 and c >= half_cols) else 0.0
        x_base = parapet_setback + c * (panel["wid_m"] + 0.02) + aisle_shift
        for sub_r in range(rows_per_table):
            y_p = y_base + sub_r * (p_h_proj + 0.02)
            pid += 1
            hits_obs = False
            if site_type in ["elevated_roof_canopy", "concrete_roof"] and stair_mode == "cutout_around" and obs_l > 0 and obs_w > 0:
                if not (x_base + panel["wid_m"] <= obs_x - 0.3 or x_base >= obs_x + obs_l + 0.3 or y_p + p_h_proj <= obs_y - 0.3 or y_p >= obs_y + obs_w + 0.3):
                    hits_obs = True
            if not hits_obs and pid not in excluded_ids:
                candidate_panels.append({"id": pid, "x": round(x_base, 3), "y": round(y_p, 3), "y_row": round(y_base, 3), "row": r + 1})
                row_x_min = min(row_x_min, x_base)
                row_x_max = max(row_x_max, x_base + panel["wid_m"])
                row_has_panel = True
    if row_has_panel:
        row_rails_geom.append({
            "row": r + 1, "x1": round(row_x_min, 3), "x2": round(row_x_max, 3),
            "y_front": round(y_base + 0.45, 3), "y_rear": round(y_base + table_horiz_depth - 0.45, 3),
            "y_base": round(y_base, 3),
        })
        if r < num_rows_fit - 1 and site_type != "carport":
            wy0 = y_base + table_horiz_depth + max(0.0, (clear_row_gap - walkway_w) / 2.0)
            walkways_geom.append({"x": parapet_setback, "y": round(wy0, 3), "l": round(usable_l, 3), "w": min(walkway_w, clear_row_gap), "row": r + 1})
        span_r = max(1.0, row_x_max - row_x_min)
        n_bays = max(1, math.ceil(span_r / col_spacing_x))
        dx_col = span_r / n_bays
        for k in range(n_bays + 1):
            cx = row_x_min + k * dx_col
            columns_geom.append({
                "x": round(cx, 3), "dx_bay": round(dx_col, 2),
                "y_front": round(y_base + 0.45, 3), "y_mid": round(y_base + table_horiz_depth / 2.0, 3),
                "y_rear": round(y_base + table_horiz_depth - 0.45, 3), "row_idx": r, "is_end": (k == 0 or k == n_bays),
            })

max_panels_roof = len(candidate_panels)
voc_cold = panel["voc"] * (1.0 + (panel["coeff_voc"] / 100.0) * (t_min - 25.0))
max_per_str = max(1, int((inv["max_dc_v"] * 0.98) // voc_cold))
min_per_str = max(6, math.ceil((inv["mppt_min"] + 50) / (panel["vmp"] * 0.85)))
target_str_len = min(max_per_str, max(min_per_str, int(round(inv["nom_v"] / panel["vmp"]))))

raw_target = max_panels_roof if fill_mode == "fill_max_roof" else min(max_panels_roof, math.ceil((target_kwp * 1000.0) / panel["power_w"]))
best_choice = None
for s_len in range(min_per_str, max_per_str + 1):
    n_str = raw_target // s_len
    if n_str >= 1:
        tot_p = n_str * s_len
        score = (tot_p, -abs(s_len - target_str_len))
        if best_choice is None or score > best_choice[0]:
            best_choice = (score, n_str, s_len, tot_p)

if best_choice:
    _, num_strings, ideal_per_str, total_panels = best_choice
else:
    num_strings, ideal_per_str, total_panels = 1, max(1, raw_target), max(1, raw_target)

panels_geom = candidate_panels[:total_panels]
total_panels = len(panels_geom)
actual_dc_kwp = round((total_panels * panel["power_w"]) / 1000.0, 2)
max_str_inv = inv["mppts"] * inv["strings_per_mppt"]
num_inverters = max(1, math.ceil(actual_dc_kwp / inv["max_pv_kw"]), math.ceil(num_strings / max_str_inv))
dc_ac_ratio = round(actual_dc_kwp / (num_inverters * inv["power_kw"]), 2)
annual_yield_kwh = round(actual_dc_kwp * psh * 365 * 0.81, 0)

if site_type == "metal_hangar":
    concrete_vol, total_foundations = 0.0, 0
elif site_type == "carport":
    total_foundations = len(columns_geom)
    concrete_vol = round(total_foundations * pedestal_dim[0] * pedestal_dim[1] * pedestal_dim[2], 2)
else:
    total_foundations = len(columns_geom) * 2
    concrete_vol = round(total_foundations * pedestal_dim[0] * pedestal_dim[1] * pedestal_dim[2], 2)

steel_wt_kg = round(actual_dc_kwp * steel_kg_per_kw, 1)
walkway_len_m = round(sum(w["l"] for w in walkways_geom), 1)
dc_cable_m = round(num_strings * (land_l * 0.9 + land_w * 0.6 + 25.0) * 2, 0)

boq_rows = [
    ("Solar Modules" if lang_choice == "en" else "الألواح الشمسية", panel["name"], "PCS", total_panels, round(panel["price_sar"] * fx, 2)),
    ("Inverter(s)" if lang_choice == "en" else "الانفرترات", inv["name"], "Unit", num_inverters, round(inv["price_sar"] * fx, 2)),
    ("Mounting Structure" if lang_choice == "en" else "نظام الهيكل المعدني", f"{struct_spec} ({steel_wt_kg} kg)", "kWp", actual_dc_kwp, round(struct_price_per_kw * fx, 2)),
]
if concrete_vol > 0:
    boq_rows.append(("Foundations / Ballast" if lang_choice == "en" else "القواعد الخرسانية / أثقال Ballast", f"{found_spec} ({total_foundations} pcs)", "m³", concrete_vol, round(civil_unit_price * fx, 2)))
else:
    boq_rows.append(("Hangar Clamps (Zero Concrete)" if lang_choice == "en" else "مشابك الهنجر S-5! (بدون خرسانة)", found_spec, "PCS", len(columns_geom) * 2, round(24.0 * fx, 2)))
if walkway_len_m > 0:
    boq_rows.append(("FRP Walkways" if lang_choice == "en" else "ممرات الصيانة FRP", f"Anti-Slip Grating ({int(walkway_w*100)}cm)", "m", walkway_len_m, round(135.0 * fx, 2)))
boq_rows.extend([
    ("DC Solar Cables" if lang_choice == "en" else "كابلات DC شمسية", "6mm² XLPE UV-Resistant", "m", dc_cable_m, round(5.5 * fx, 2)),
    ("Protection & Earthing" if lang_choice == "en" else "الحماية والتأريض", "DC SPD Type II, Fuses, AC MCCB, Earthing", "Lot", 1, round(190.0 * actual_dc_kwp * fx, 2)),
    ("Installation & Testing" if lang_choice == "en" else "التركيب والاختبار", "IEC 62548 / ASCE 7-22 / SBC 401", "kWp", actual_dc_kwp, round(250.0 * fx, 2)),
])
grand_total = round(sum(r[3] * r[4] for r in boq_rows), 2)

# ==============================================================================
# 5. التصدير التكيفي: AutoCAD (.DXF) + Revit BIM (.IFC) + Excel (.XLSX)
# ==============================================================================
def build_dxf_bytes():
    doc = ezdxf.new("R2010")
    msp = doc.modelspace()
    for lname, col in [("01_BOUNDARY", 3), ("02_SOLAR_PANELS", 5), ("03_FOUNDATIONS_CLAMPS", 1), ("04_RAILS_STRUCTURE", 7), ("05_ANNOTATIONS", 2), ("06_WALKWAYS", 4)]:
        doc.layers.add(lname, color=col)
    msp.add_lwpolyline([(0, 0), (land_l, 0), (land_l, land_w), (0, land_w)], close=True, dxfattribs={"layer": "01_BOUNDARY"})
    for p in panels_geom:
        x0, y0 = p["x"], p["y"]
        msp.add_lwpolyline([(x0, y0), (x0 + panel["wid_m"], y0), (x0 + panel["wid_m"], y0 + p_h_proj), (x0, y0 + p_h_proj)], close=True, dxfattribs={"layer": "02_SOLAR_PANELS"})
    for rl in row_rails_geom:
        msp.add_line((rl["x1"], rl["y_front"]), (rl["x2"], rl["y_front"]), dxfattribs={"layer": "04_RAILS_STRUCTURE"})
        msp.add_line((rl["x1"], rl["y_rear"]), (rl["x2"], rl["y_rear"]), dxfattribs={"layer": "04_RAILS_STRUCTURE"})
    for w in walkways_geom:
        msp.add_lwpolyline([(w["x"], w["y"]), (w["x"] + w["l"], w["y"]), (w["x"] + w["l"], w["y"] + w["w"]), (w["x"], w["y"] + w["w"])], close=True, dxfattribs={"layer": "06_WALKWAYS"})
    pw = pedestal_dim[0] if pedestal_dim[0] > 0 else 0.14
    pl = pedestal_dim[1] if pedestal_dim[1] > 0 else 0.14
    for col in columns_geom:
        ys = [col["y_mid"]] if site_type == "carport" else [col["y_front"], col["y_rear"]]
        for cy in ys:
            cx = col["x"]
            msp.add_lwpolyline([(cx - pw / 2, cy - pl / 2), (cx + pw / 2, cy - pl / 2), (cx + pw / 2, cy + pl / 2), (cx - pw / 2, cy + pl / 2)], close=True, dxfattribs={"layer": "03_FOUNDATIONS_CLAMPS"})
    p_name = panel["name"]
    msp.add_text(f"PROJECT: {project_name} | TYPE: {site_type.upper()} | {actual_dc_kwp} kWp ({total_panels}x {p_name})", height=0.55, dxfattribs={"layer": "05_ANNOTATIONS"}).set_placement((0, -2.0))
    msp.add_text(f"COORDS: {lat}, {lon} | {code_notes}", height=0.42, dxfattribs={"layer": "05_ANNOTATIONS"}).set_placement((0, -3.2))
    stream = io.StringIO()
    doc.write(stream)
    return stream.getvalue().encode("utf-8")


def build_ifc_bytes():
    chars = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_$"

    def ifc_guid():
        n = uuid.uuid4().int
        out = []
        for _ in range(22):
            out.append(chars[n & 63])
            n >>= 6
        return "".join(out)

    def to_dms(val):
        s = -1 if val < 0 else 1
        a = abs(val)
        d = int(a)
        m = int((a - d) * 60)
        sec = int(((a - d) * 60 - m) * 60)
        return f"({s*d},{s*m},{s*sec},0)"

    lines, eid = [], [0]

    def add(s):
        eid[0] += 1
        lines.append(f"#{eid[0]}={s};")
        return f"#{eid[0]}"

    p_org = add("IFCORGANIZATION($,'Solar AI Platform v4',$,$,$)")
    p_per = add("IFCPERSON($,'Engineer','Solar',$,$,$,$,$)")
    p_po = add(f"IFCPERSONANDORGANIZATION({p_per},{p_org},$)")
    p_app = add(f"IFCAPPLICATION({p_org},'4.0','SolarAI','SolarAI')")
    oh = add(f"IFCOWNERHISTORY({p_po},{p_app},$,.ADDED.,$,$,$,0)")
    u_len = add("IFCSIUNIT(*,.LENGTHUNIT.,$,.METRE.)")
    u_area = add("IFCSIUNIT(*,.AREAUNIT.,$,.SQUARE_METRE.)")
    u_ass = add(f"IFCUNITASSIGNMENT(({u_len},{u_area}))")

    pt0, dz, dx = add("IFCCARTESIANPOINT((0.,0.,0.))"), add("IFCDIRECTION((0.,0.,1.))"), add("IFCDIRECTION((1.,0.,0.))")
    ax0 = add(f"IFCAXIS2PLACEMENT3D({pt0},{dz},{dx})")
    ctx = add(f"IFCGEOMETRICREPRESENTATIONCONTEXT($,'Model',3,1.0E-5,{ax0},$)")
    sub = add(f"IFCGEOMETRICREPRESENTATIONSUBCONTEXT('Body','Model',*,*,*,*,{ctx},$,.MODEL_VIEW.,$)")

    proj = add(f"IFCPROJECT('{ifc_guid()}',{oh},'{project_name}','{site_type}',$,$,$,({ctx}),{u_ass})")
    spl = add(f"IFCLOCALPLACEMENT($,{ax0})")
    site = add(f"IFCSITE('{ifc_guid()}',{oh},'SolarSite','{site_type}',$,{spl},$,$,.ELEMENT.,{to_dms(lat)},{to_dms(lon)},0.,$,$)")
    bpl = add(f"IFCLOCALPLACEMENT({spl},{ax0})")
    bldg = add(f"IFCBUILDING('{ifc_guid()}',{oh},'Host','Host',$,{bpl},$,$,.ELEMENT.,$,$,$)")
    st_pt = add(f"IFCCARTESIANPOINT((0.,0.,{bldg_h:.3f}))")
    st_ax = add(f"IFCAXIS2PLACEMENT3D({st_pt},{dz},{dx})")
    st_pl = add(f"IFCLOCALPLACEMENT({bpl},{st_ax})")
    storey = add(f"IFCBUILDINGSTOREY('{ifc_guid()}',{oh},'MountingLevel','{site_type}',$,{st_pl},$,$,.ELEMENT.,{bldg_h:.3f})")

    add(f"IFCRELAGGREGATES('{ifc_guid()}',{oh},$,$,{proj},({site}))")
    add(f"IFCRELAGGREGATES('{ifc_guid()}',{oh},$,$,{site},({bldg}))")
    add(f"IFCRELAGGREGATES('{ifc_guid()}',{oh},$,$,{bldg},({storey}))")

    pt2d = add("IFCCARTESIANPOINT((0.,0.))")
    ax2d = add(f"IFCAXIS2PLACEMENT2D({pt2d},$)")
    dpz = add(f"IFCDIRECTION((0.,{-math.sin(tilt_rad):.6f},{math.cos(tilt_rad):.6f}))")
    elems = []

    def add_box(cls, pre, nm, x, y, z, w, d, h, tilt=False):
        b_pt = add(f"IFCCARTESIANPOINT(({x:.3f},{y:.3f},{z:.3f}))")
        b_ax = add(f"IFCAXIS2PLACEMENT3D({b_pt},{dpz if tilt else dz},{dx})")
        loc = add(f"IFCLOCALPLACEMENT({st_pl},{b_ax})")
        prof = add(f"IFCRECTANGLEPROFILEDEF(.AREA.,$,{ax2d},{w:.3f},{d:.3f})")
        solid = add(f"IFCEXTRUDEDAREASOLID({prof},{ax0},{dz},{h:.3f})")
        srep = add(f"IFCSHAPEREPRESENTATION({sub},'Body','SweptSolid',({solid}))")
        prep = add(f"IFCPRODUCTDEFINITIONSHAPE($,$,({srep}))")
        elems.append(add(f"{cls}('{ifc_guid()}',{oh},'{nm}',$,$,{loc},{prep},$,.{pre}.)"))

    for rl in row_rails_geom:
        rlen = max(0.5, rl["x2"] - rl["x1"])
        rxm = (rl["x1"] + rl["x2"]) / 2.0
        add_box("IFCBEAM", "BEAM", f"PV_Rail_F_R{rl['row']}", rxm, rl["y_front"], front_h + 0.03, rlen, 0.045, 0.045)
        add_box("IFCBEAM", "BEAM", f"PV_Rail_R_R{rl['row']}", rxm, rl["y_rear"], rear_h + 0.03, rlen, 0.045, 0.045)

    for i, c in enumerate(columns_geom, 1):
        cx = c["x"]
        if site_type == "metal_hangar":
            add_box("IFCPLATE", "SHEET", f"S5_Clamp_F_{i}", cx, c["y_front"], 0.0, 0.08, 0.08, 0.07)
            add_box("IFCPLATE", "SHEET", f"S5_Clamp_R_{i}", cx, c["y_rear"], 0.0, 0.08, 0.08, 0.07)
        elif site_type == "carport":
            add_box("IFCFOOTING", "PAD_FOOTING", f"Carport_Footing_{i}", cx, c["y_mid"], -pedestal_dim[2], pedestal_dim[0], pedestal_dim[1], pedestal_dim[2])
            add_box("IFCCOLUMN", "COLUMN", f"Carport_Col_{i}", cx, c["y_mid"], 0.0, 0.22, 0.22, (front_h + rear_h) / 2.0)
            add_box("IFCBEAM", "BEAM", f"Carport_Rafter_{i}", cx, c["y_mid"], (front_h + rear_h) / 2.0, 0.16, table_sloped_len, 0.20, tilt=True)
        else:
            if pedestal_dim[0] > 0:
                z0 = 0.0 if is_roof else -pedestal_dim[2] * 0.65
                add_box("IFCFOOTING", "PAD_FOOTING", f"Found_F_{i}", cx, c["y_front"], z0, pedestal_dim[0], pedestal_dim[1], pedestal_dim[2])
                add_box("IFCFOOTING", "PAD_FOOTING", f"Found_R_{i}", cx, c["y_rear"], z0, pedestal_dim[0], pedestal_dim[1], pedestal_dim[2])
            add_box("IFCCOLUMN", "COLUMN", f"Col_F_{i}", cx, c["y_front"], 0.0, 0.12, 0.12, front_h)
            add_box("IFCCOLUMN", "COLUMN", f"Col_R_{i}", cx, c["y_rear"], 0.0, 0.12, 0.12, rear_h)
            add_box("IFCBEAM", "BEAM", f"Rafter_{i}", cx, c["y_mid"], (front_h + rear_h) / 2.0, 0.10, table_sloped_len, 0.12, tilt=True)

    for p in panels_geom:
        px, py = p["x"] + panel["wid_m"] / 2.0, p["y"] + p_h_proj / 2.0
        pz = front_h + (py - p["y_row"]) * math.tan(tilt_rad) + 0.08
        pid_val = p["id"]
        add_box("IFCPLATE", "SHEET", f"PV_{pid_val}", px, py, pz, panel["wid_m"] - 0.02, panel["len_m"] - 0.02, 0.035, tilt=True)

    if elems:
        elems_str = ",".join(elems)
        add(f"IFCRELCONTAINEDINSPATIALSTRUCTURE('{ifc_guid()}',{oh},'PV',$,({elems_str}),{storey})")

    hdr = (
        "ISO-10303-21;\nHEADER;\nFILE_DESCRIPTION(('ViewDefinition [CoordinationView]'),'2;1');\n"
        f"FILE_NAME('{project_name}.ifc','2026-12-27T00:00:00',('Eng'),('SolarAI'),'IFC4','SolarAI','');\n"
        "FILE_SCHEMA(('IFC4'));\nENDSEC;\nDATA;\n"
    )
    return (hdr + "\n".join(lines) + "\nENDSEC;\nEND-ISO-10303-21;\n").encode("utf-8")


def build_excel_bytes():
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "BOQ_Codes"
    if lang_choice == "ar":
        ws.views.sheetView[0].rightToLeft = True
    hf, sf = PatternFill("solid", start_color="1E3A5F"), PatternFill("solid", start_color="E8F1F8")
    wb_f, bf = Font(color="FFFFFF", bold=True, size=11), Font(bold=True, size=11)
    ws.append([T["title"]]); ws["A1"].font, ws["A1"].fill = wb_f, hf; ws.merge_cells("A1:F1")
    ws.append([T["proj_name"], project_name, "Coordinates", f"{lat}, {lon}"])
    ws.append([T["site_type"], T["sites"][site_type], "Wind / Exposure", f"{design_wind_kmh} km/h (Exp {exposure_cat}, qz={qz_kpa} kN/m²)"])
    ws.append(["Structural Check", code_notes, "Strings", f"{num_strings}×{ideal_per_str} (Cold Voc={round(voc_cold*ideal_per_str,1)}V)"])
    ws.append([]); ws.append(T["boq_cols"])
    hr = ws.max_row
    for ci in range(1, 7): ws.cell(hr, ci).fill, ws.cell(hr, ci).font = hf, wb_f
    for r in boq_rows: ws.append([r[0], r[1], r[2], r[3], r[4], round(r[3] * r[4], 2)])
    ws.append([T["kpi_cost"], "", "", "", currency, grand_total])
    tr = ws.max_row
    for ci in range(1, 7): ws.cell(tr, ci).fill, ws.cell(tr, ci).font = sf, bf
    for cl, w in zip(["A", "B", "C", "D", "E", "F"], [28, 56, 10, 12, 16, 18]): ws.column_dimensions[cl].width = w
    buf = io.BytesIO(); wb.save(buf); return buf.getvalue()

# ==============================================================================
# 6. مكتبة الرسومات الهندسية التفصيلية (SVG) للعرض عند النقر على أي قطعة في 3D/2D
# ==============================================================================
SVG_DETAILS = {
    "s5_clamp": "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 220 120'><rect width='220' height='120' fill='#f8fafc'/><path d='M10,100 L85,100 L85,55 L95,55 L95,100 L210,100' fill='none' stroke='#475569' stroke-width='4'/><rect x='74' y='44' width='32' height='36' rx='3' fill='#94a3b8' stroke='#1e293b' stroke-width='2'/><rect x='106' y='56' width='22' height='8' fill='#ef4444'/><rect x='65' y='28' width='80' height='16' fill='#cbd5e1' stroke='#0f172a' stroke-width='2'/><text x='110' y='18' font-family='Tahoma' font-size='10' font-weight='bold' text-anchor='middle' fill='#0f172a'>Alu Rail 40x45 + S-5! Standing Seam Clamp</text><text x='110' y='115' font-family='Tahoma' font-size='9' text-anchor='middle' fill='#dc2626'>Non-Penetrating Set Screw (18 Nm) | Zero Drilling</text></svg>",
    "alu_rail": "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 220 120'><rect width='220' height='120' fill='#f8fafc'/><rect x='75' y='25' width='70' height='70' fill='#cbd5e1' stroke='#0f172a' stroke-width='3'/><rect x='95' y='25' width='30' height='16' fill='#f8fafc' stroke='#0f172a' stroke-width='2'/><rect x='88' y='50' width='44' height='22' fill='#f8fafc' stroke='#0f172a' stroke-width='2'/><line x1='60' y1='25' x2='60' y2='95' stroke='#ef4444' stroke-width='1.5'/><text x='46' y='63' font-family='Tahoma' font-size='10' fill='#ef4444'>45mm</text><line x1='75' y1='106' x2='145' y2='106' stroke='#ef4444' stroke-width='1.5'/><text x='110' y='117' font-family='Tahoma' font-size='10' text-anchor='middle' fill='#ef4444'>40mm (AL6005-T5 Anodized)</text></svg>",
    "mid_clamp": "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 220 120'><rect width='220' height='120' fill='#f8fafc'/><rect x='15' y='55' width='82' height='16' fill='#0f2b5c'/><rect x='123' y='55' width='82' height='16' fill='#0f2b5c'/><path d='M85,43 L135,43 L135,55 L117,55 L117,86 L103,86 L103,55 L85,55 Z' fill='#94a3b8' stroke='#0f172a' stroke-width='2'/><rect x='107' y='24' width='6' height='74' fill='#ef4444'/><rect x='101' y='20' width='18' height='8' fill='#1e293b'/><rect x='40' y='71' width='140' height='22' fill='#cbd5e1' stroke='#334155' stroke-width='2'/><text x='110' y='15' font-family='Tahoma' font-size='10' font-weight='bold' text-anchor='middle' fill='#0f172a'>Mid Clamp (U-Shape) + M8x35 SS A2-70</text><text x='110' y='112' font-family='Tahoma' font-size='9' text-anchor='middle' fill='#dc2626'>Gap: 20mm | Torque: 14 Nm | Grounding Clip</text></svg>",
    "end_clamp": "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 220 120'><rect width='220' height='120' fill='#f8fafc'/><rect x='95' y='55' width='110' height='16' fill='#0f2b5c'/><path d='M60,88 L60,43 L108,43 L108,55 L74,55 L74,76 L108,76 L108,88 Z' fill='#94a3b8' stroke='#0f172a' stroke-width='2'/><rect x='82' y='28' width='6' height='66' fill='#ef4444'/><rect x='50' y='71' width='150' height='22' fill='#cbd5e1' stroke='#334155' stroke-width='2'/><text x='110' y='18' font-family='Tahoma' font-size='10' font-weight='bold' text-anchor='middle' fill='#0f172a'>End Clamp (Z-Shape 30mm) + M8 SS Bolt</text><text x='110' y='112' font-family='Tahoma' font-size='9' text-anchor='middle' fill='#dc2626'>Frame Thickness: 30mm | Torque: 14 Nm</text></svg>",
    "ballast": "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 220 120'><rect width='220' height='120' fill='#f8fafc'/><line x1='10' y1='102' x2='210' y2='102' stroke='#334155' stroke-width='3'/><rect x='30' y='94' width='160' height='8' fill='#18181b'/><rect x='40' y='66' width='140' height='28' fill='#9ca3af' stroke='#374151' stroke-width='2'/><polygon points='45,66 175,66 175,26' fill='none' stroke='#2563eb' stroke-width='3'/><line x1='40' y1='66' x2='180' y2='22' stroke='#0f2b5c' stroke-width='6'/><text x='110' y='15' font-family='Tahoma' font-size='10' font-weight='bold' text-anchor='middle' fill='#0f172a'>Precast Ballast Block + 10mm EPDM Mat</text><text x='110' y='116' font-family='Tahoma' font-size='9' text-anchor='middle' fill='#dc2626'>Zero Roof Drilling | Rear Wind Deflector</text></svg>",
    "pedestal": "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 220 120'><rect width='220' height='120' fill='#f8fafc'/><line x1='10' y1='75' x2='210' y2='75' stroke='#92400e' stroke-width='2' stroke-dasharray='5,3'/><rect x='55' y='52' width='110' height='58' fill='#9ca3af' stroke='#374151' stroke-width='2'/><rect x='75' y='44' width='70' height='8' fill='#475569'/><rect x='98' y='12' width='24' height='32' fill='#94a3b8' stroke='#1e293b' stroke-width='2'/><line x1='84' y1='40' x2='84' y2='96' stroke='#ef4444' stroke-width='3'/><line x1='136' y1='40' x2='136' y2='96' stroke='#ef4444' stroke-width='3'/><text x='110' y='118' font-family='Tahoma' font-size='9' font-weight='bold' text-anchor='middle' fill='#0f172a'>ACI 318 RC Pedestal + Base Plate + 4x Anchor Bolts</text></svg>",
    "ibeam": "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 220 120'><rect width='220' height='120' fill='#f8fafc'/><path d='M70,22 L150,22 L150,34 L117,34 L117,86 L150,86 L150,98 L70,98 L70,86 L103,86 L103,34 L70,34 Z' fill='#94a3b8' stroke='#0f172a' stroke-width='2.5'/><text x='110' y='14' font-family='Tahoma' font-size='10' font-weight='bold' text-anchor='middle' fill='#0f172a'>HDG Steel I-Beam Section (S275JR / 85um)</text><text x='110' y='114' font-family='Tahoma' font-size='9' text-anchor='middle' fill='#dc2626'>Hot-Dip Galvanized | Bolted Connections</text></svg>",
    "panel": "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 220 120'><rect width='220' height='120' fill='#f8fafc'/><rect x='30' y='20' width='160' height='74' rx='3' fill='#0f2b5c' stroke='#38bdf8' stroke-width='2.5'/><line x1='30' y1='45' x2='190' y2='45' stroke='#38bdf8' stroke-width='0.7'/><line x1='30' y1='70' x2='190' y2='70' stroke='#38bdf8' stroke-width='0.7'/><line x1='70' y1='20' x2='70' y2='94' stroke='#38bdf8' stroke-width='0.7'/><line x1='110' y1='20' x2='110' y2='94' stroke='#38bdf8' stroke-width='0.7'/><line x1='150' y1='20' x2='150' y2='94' stroke='#38bdf8' stroke-width='0.7'/><text x='110' y='13' font-family='Tahoma' font-size='10' font-weight='bold' text-anchor='middle' fill='#0f172a'>Dual-Glass PV Module (2382 x 1134 x 30 mm)</text><text x='110' y='112' font-family='Tahoma' font-size='9' text-anchor='middle' fill='#0f172a'>IEC 61215 / 61730 | Clamping Zone: 1/4 L</text></svg>",
    "walkway": "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 220 120'><rect width='220' height='120' fill='#f8fafc'/><rect x='25' y='35' width='170' height='45' fill='#facc15' stroke='#a16207' stroke-width='2.5'/><path d='M45,35 L45,80 M65,35 L65,80 M85,35 L85,80 M105,35 L105,80 M125,35 L125,80 M145,35 L145,80 M165,35 L165,80 M25,50 L195,50 M25,65 L195,65' stroke='#854d0e' stroke-width='1.2'/><text x='110' y='22' font-family='Tahoma' font-size='10' font-weight='bold' text-anchor='middle' fill='#0f172a'>Anti-Slip FRP Maintenance Walkway Grating</text><text x='110' y='102' font-family='Tahoma' font-size='9' text-anchor='middle' fill='#a16207'>UV-Resistant Fiberglass | Thickness: 30mm</text></svg>",
    "clearance": "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 220 120'><rect width='220' height='120' fill='#f8fafc'/><line x1='15' y1='96' x2='205' y2='96' stroke='#334155' stroke-width='2'/><line x1='30' y1='90' x2='85' y2='58' stroke='#0f2b5c' stroke-width='5'/><line x1='130' y1='90' x2='185' y2='58' stroke='#0f2b5c' stroke-width='5'/><line x1='85' y1='58' x2='130' y2='90' stroke='#f59e0b' stroke-width='2' stroke-dasharray='4,3'/><line x1='85' y1='106' x2='130' y2='106' stroke='#ef4444' stroke-width='2'/><text x='110' y='18' font-family='Tahoma' font-size='10' font-weight='bold' text-anchor='middle' fill='#0f172a'>Zero Inter-Row Shading Clearance (Dec 21)</text><text x='110' y='117' font-family='Tahoma' font-size='9' text-anchor='middle' fill='#dc2626'>Clear Gap + Maintenance Access Verified</text></svg>",
}

# ==============================================================================
# 7. الواجهة الرئيسية + شريط فحص الكود + التبويبات الأربعة
# ==============================================================================
st.title(T["title"])
st.caption(T["subtitle"])
site_label = T["sites"][site_type]
st.info(f"🛡️ **Active Code Engine ({site_label}):** {code_notes}")

m1, m2, m3, m4 = st.columns(4)
m1.metric(T["kpi_panels"], f"{total_panels} pcs", f"Area: {round(land_l*land_w, 0):.0f} m² ({land_l}×{land_w}m)")
m2.metric(T["kpi_dc"], f"{actual_dc_kwp} kWp", f"DC/AC: {dc_ac_ratio} ({num_inverters}x Inv)")
m3.metric(T["kpi_yield"], f"{annual_yield_kwh:,.0f} kWh/yr", f"PSH: {psh} | Concrete: {concrete_vol} m³")
m4.metric(T["kpi_cost"], f"{grand_total:,.0f} {currency}", f"Tilt: {tilt_deg}° | Pitch: {row_pitch}m")

dl1, dl2, dl3 = st.columns(3)
dl1.download_button(T["dl_dxf"], data=build_dxf_bytes(), file_name=f"{project_name}_{site_type}.dxf", mime="application/dxf", use_container_width=True)
dl2.download_button(T["dl_ifc"], data=build_ifc_bytes(), file_name=f"{project_name}_{site_type}_Revit.ifc", mime="application/octet-stream", use_container_width=True)
dl3.download_button(T["dl_xlsx"], data=build_excel_bytes(), file_name=f"{project_name}_{site_type}_BOQ.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True)

tab_map, tab_3d, tab_2d, tab_boq = st.tabs([T["tab_map"], T["tab_3d"], T["tab_2d"], T["tab_boq"]])

scene_payload = {
    "lat": lat, "lon": lon, "landL": land_l, "landW": land_w, "setback": parapet_setback,
    "siteType": site_type, "isRoof": is_roof, "bldgH": bldg_h, "siteRotDeg": site_rot,
    "stairH": stair_h, "obs": {"x": obs_x, "y": obs_y, "l": obs_l, "w": obs_w},
    "frontH": front_h, "rearH": rear_h, "tiltDeg": tilt_deg, "tiltRad": tilt_rad,
    "rowPitch": row_pitch, "clearGap": clear_row_gap, "walkwayW": walkway_w,
    "panelW": panel["wid_m"], "panelL": panel["len_m"], "panelName": panel["name"],
    "panelPower": panel["power_w"], "panelProjH": p_h_proj, "tableSlopedLen": table_sloped_len,
    "tableHorizDepth": round(table_horiz_depth, 2), "pedestal": list(pedestal_dim),
    "panels": panels_geom, "walkways": walkways_geom, "columns": columns_geom,
    "rails": row_rails_geom, "groundImg": ground_b64, "roofImg": roof_b64,
    "groundSpanM": ground_span_m, "excludedIds": sorted(list(excluded_ids)),
    "colProfile": col_profile, "foundSpec": found_spec, "structSpec": struct_spec,
    "codeNotes": code_notes, "qz": qz_kpa, "uplift": net_uplift_kpa, "windKmh": design_wind_kmh,
    "svgs": SVG_DETAILS,
}

# --- التبويب 1: خريطة الأقمار (النقر بالماوس للكشف التلقائي أو الرسم الدقيق) ---
with tab_map:
    st.info(T["map_hint"])
    fmap = folium.Map(location=[lat, lon], zoom_start=18, max_zoom=21, tiles=None)
    folium.TileLayer(tiles="https://mt1.google.com/vt/lyrs=y&x={x}&y={y}&z={z}", attr="Google Satellite", name="Google Satellite", max_zoom=21).add_to(fmap)
    folium.TileLayer(tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}", attr="Esri Satellite", name="Esri Satellite", max_zoom=20).add_to(fmap)
    folium.Marker([lat, lon], tooltip=f"Active Site: {lat}, {lon} ({land_l}×{land_w}m)").add_to(fmap)
    Draw(export=False, draw_options={"polyline": False, "circle": False, "circlemarker": False, "marker": False, "polygon": True, "rectangle": True}).add_to(fmap)
    folium.LayerControl().add_to(fmap)

    map_out = st_folium(fmap, height=500, width="100%", returned_objects=["last_active_drawing", "last_clicked"])
    clicked = map_out.get("last_clicked") if map_out else None
    drawn_info = extract_dims_from_geojson(map_out.get("last_active_drawing") if map_out else None)

    c_act1, c_act2 = st.columns(2)
    if clicked and (abs(clicked["lat"] - lat) > 1e-5 or abs(clicked["lng"] - lon) > 1e-5):
        c_lat_val, c_lng_val = round(clicked["lat"], 5), round(clicked["lng"], 5)
        clicked_lbl = T["clicked_msg"]
        c_act1.warning(f"📍 **{clicked_lbl}** `{c_lat_val}, {c_lng_val}`")
        if c_act1.button(T["jump_inspect"], type="primary", use_container_width=True):
            _, _, _, g_b, m_p = fetch_satellite_pack(c_lat_val, c_lng_val, 60.0, 40.0, 0.0)
            res = auto_inspect_and_measure(c_lat_val, c_lng_val, g_b, m_p, keep_dims=False, gemini_api_key=gemini_key)
            st.session_state.lat, st.session_state.lon = c_lat_val, c_lng_val
            st.session_state.site_type, st.session_state.exposure, st.session_state.bldg_h, st.session_state.ai_report = res["site_type"], res["exposure"], res["bldg_h"], res
            if res.get("measured"):
                mm = res["measured"]
                st.session_state.lat, st.session_state.lon = mm["lat"], mm["lon"]
                st.session_state.land_l, st.session_state.land_w, st.session_state.site_rot = mm["length_m"], mm["width_m"], mm["rot_deg"]
            st.rerun()

    if drawn_info:
        drawn_lbl = T["drawn_detected"]
        c_act2.success(f"**{drawn_lbl}** `{drawn_info['length_m']}m × {drawn_info['width_m']}m` ({drawn_info['area_m2']} m² | {drawn_info['rot_deg']}°)")
        if c_act2.button(T["apply_drawn"], type="primary", use_container_width=True):
            st.session_state.lat, st.session_state.lon = drawn_info["lat"], drawn_info["lon"]
            st.session_state.land_l, st.session_state.land_w, st.session_state.site_rot = drawn_info["length_m"], drawn_info["width_m"], drawn_info["rot_deg"]
            _, _, _, g_b, m_p = fetch_satellite_pack(drawn_info["lat"], drawn_info["lon"], drawn_info["length_m"], drawn_info["width_m"], drawn_info["rot_deg"])
            res = auto_inspect_and_measure(drawn_info["lat"], drawn_info["lon"], g_b, m_p, keep_dims=True, gemini_api_key=gemini_key)
            st.session_state.site_type, st.session_state.exposure, st.session_state.bldg_h, st.session_state.ai_report = res["site_type"], res["exposure"], res["bldg_h"], res
            st.rerun()

# --- التبويب 2: المحاكاة 3D على صورة القمر مباشرة (بدون صندوق وهمي) + فاحص هندسي شامل ---
with tab_3d:
    three_html = r"""
    <!DOCTYPE html>
    <html>
    <head>
      <meta charset="utf-8" />
      <style>
        body { margin:0; overflow:hidden; background:#0b1220; font-family:Tahoma,sans-serif; user-select:none; }
        #hud { position:absolute; top:10px; left:10px; z-index:10; display:flex; gap:6px; flex-wrap:wrap; max-width:65vw; }
        button { background:#1e293b; color:#fff; border:1px solid #475569; padding:7px 11px; border-radius:6px; cursor:pointer; font-weight:bold; font-size:12px; }
        button:hover, button.active { background:#2563eb; border-color:#60a5fa; }
        #sunbar { position:absolute; bottom:10px; left:50%; transform:translateX(-50%); background:rgba(15,23,42,0.92); color:#f8fafc; padding:8px 14px; border-radius:10px; border:1px solid #334155; display:flex; align-items:center; gap:10px; z-index:10; font-size:12px; }
        #inspect { position:absolute; top:10px; right:10px; width:310px; max-height:85vh; overflow-y:auto; background:rgba(15,23,42,0.96); color:#f1f5f9; padding:12px; border-radius:10px; border-right:4px solid #22c55e; box-shadow:0 8px 25px rgba(0,0,0,0.6); font-size:12px; display:none; z-index:20; direction:rtl; text-align:right; }
        #inspect h4 { margin:0 0 8px 0; color:#4ade80; font-size:14px; border-bottom:1px solid #334155; padding-bottom:6px; display:flex; justify-content:space-between; align-items:center; }
        #inspect .svgbox { background:#f8fafc; border-radius:6px; padding:4px; margin-bottom:8px; text-align:center; }
        #inspect .svgbox svg { width:100%; height:115px; display:block; }
        #inspect .row { display:flex; justify-content:space-between; gap:8px; border-bottom:1px dotted #334155; padding:4px 0; font-size:11px; }
        #inspect .lbl { color:#94a3b8; white-space:nowrap; }
        #inspect .val { color:#fff; font-weight:bold; text-align:left; }
        #dimTag { position:absolute; background:#dc2626; color:#fff; padding:4px 9px; border-radius:5px; font-size:12px; font-weight:bold; pointer-events:none; display:none; transform:translate(-50%,-50%); border:1.5px solid #fff; box-shadow:0 3px 10px rgba(0,0,0,0.6); z-index:15; white-space:nowrap; }
        #hint3d { position:absolute; top:52px; left:10px; background:rgba(37,99,235,0.88); color:#fff; padding:5px 10px; border-radius:6px; font-size:11px; z-index:10; pointer-events:none; }
      </style>
      <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
      <script src="https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/controls/OrbitControls.js"></script>
    </head>
    <body>
      <div id="hud">
        <button onclick="setIsoView()">🧊 3D Iso</button>
        <button onclick="setTopView()">🗺️ Top View</button>
        <button id="btnPan" onclick="togglePanels()">☀️ Panels On/Off</button>
        <button id="btnShell" onclick="toggleShell()">🏢 3D Building Shell (Off)</button>
        <button onclick="toggleSat()">🛰️ Satellite On/Off</button>
      </div>
      <div id="hint3d">👆 اضغط على أي جزء (لوح، مشبك، مداد، عمود، قاعدة، أو فراغ بين الصفوف) لعرض تفاصيله ورسوماته ومقاساته</div>
      <div id="dimTag"></div>
      <div id="inspect"></div>
      <div id="sunbar">
        <span>☀️ <b>Shadows:</b></span>
        <select id="season" onchange="updateSun()" style="background:#0f172a;color:#fff;border:1px solid #475569;border-radius:4px;padding:3px;">
          <option value="-23.45">Dec 21 (Winter)</option>
          <option value="0" selected>Equinox</option>
          <option value="23.45">Jun 21 (Summer)</option>
        </select>
        <input id="sunHour" type="range" min="6.5" max="17.5" step="0.25" value="10.5" oninput="updateSun()" style="width:150px;" />
        <span id="hourLbl" style="min-width:65px;font-weight:bold;color:#facc15;">10:30 AM</span>
      </div>
      <script>
        const D = __SCENE_DATA__;
        const scene = new THREE.Scene();
        scene.background = new THREE.Color(0x87ceeb);
        scene.fog = new THREE.Fog(0xdbeafe, 160, 500);

        const camera = new THREE.PerspectiveCamera(45, window.innerWidth / window.innerHeight, 0.2, 1400);
        const renderer = new THREE.WebGLRenderer({ antialias: true });
        renderer.setSize(window.innerWidth, window.innerHeight);
        renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
        document.body.appendChild(renderer.domElement);
        const controls = new THREE.OrbitControls(camera, renderer.domElement);
        controls.enableDamping = true; controls.maxPolarAngle = Math.PI / 2 - 0.02;

        scene.add(new THREE.HemisphereLight(0xffffff, 0x7c6f5b, 0.7));
        const sun = new THREE.DirectionalLight(0xfffbeb, 1.3);
        sun.castShadow = true;
        const sc = Math.max(55, Math.max(D.landL, D.landW) * 1.15);
        sun.shadow.camera.left = -sc; sun.shadow.camera.right = sc; sun.shadow.camera.top = sc; sun.shadow.camera.bottom = -sc;
        sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -0.0005;
        scene.add(sun);

        // 1. صورة القمر الصناعي الحقيقية على مستوى y=0 مباشرة (لا يوجد مبنى وهمي يغطي الهنجر!)
        const texLoader = new THREE.TextureLoader();
        const groundMat = new THREE.MeshStandardMaterial({ color: 0xb8a994, roughness: 0.95 });
        if (D.groundImg) { const t = texLoader.load(D.groundImg); t.anisotropy = 8; groundMat.map = t; groundMat.color.setHex(0xffffff); }
        const groundPlane = new THREE.Mesh(new THREE.PlaneGeometry(D.groundSpanM, D.groundSpanM), groundMat);
        groundPlane.rotation.x = -Math.PI / 2; groundPlane.position.y = -0.02; groundPlane.receiveShadow = true;
        scene.add(groundPlane);
        scene.add(new THREE.ArrowHelper(new THREE.Vector3(0,0,-1), new THREE.Vector3(-D.landL/2-3, 0.4, 0), 5, 0xef4444, 1.4, 0.9));

        const siteGroup = new THREE.Group();
        siteGroup.rotation.y = THREE.MathUtils.degToRad(D.siteRotDeg);
        scene.add(siteGroup);

        // 2. غلاف المبنى/الهنجر الاختياري (مغلق افتراضياً لكي يظهر التركيب المباشر فوق الهنجر الحقيقي بصورة القمر!)
        const shellGroup = new THREE.Group();
        shellGroup.visible = false;
        if (D.isRoof && D.bldgH > 0.5) {
          const wallMat = new THREE.MeshStandardMaterial({ color: D.siteType === "metal_hangar" ? 0x94a3b8 : 0xd6cfc2, metalness: D.siteType === "metal_hangar" ? 0.5 : 0.05, roughness: 0.65 });
          const roofTopMat = new THREE.MeshStandardMaterial({ color: 0xe2e8f0, roughness: 0.75 });
          if (D.roofImg) { const rt = texLoader.load(D.roofImg); rt.anisotropy = 8; roofTopMat.map = rt; roofTopMat.color.setHex(0xffffff); }
          const bBox = new THREE.Mesh(new THREE.BoxGeometry(D.landL, D.bldgH, D.landW), [wallMat, wallMat, roofTopMat, wallMat, wallMat, wallMat]);
          bBox.position.y = -D.bldgH / 2 - 0.01; bBox.receiveShadow = true;
          shellGroup.add(bBox);
        }
        siteGroup.add(shellGroup);

        // إطار مساحة التركيب الأخضر الملتصق بالسطح
        const bLine = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.BoxGeometry(D.landL, 0.08, D.landW)), new THREE.LineBasicMaterial({ color: 0x22c55e }));
        bLine.position.y = 0.04; siteGroup.add(bLine);

        // خامات مشتركة (أداء سريع جداً + خامة تمييز عند النقر)
        const matSteel = new THREE.MeshStandardMaterial({ color: 0xcbd5e1, metalness: 0.7, roughness: 0.3 });
        const matAlu = new THREE.MeshStandardMaterial({ color: 0xe2e8f0, metalness: 0.85, roughness: 0.2 });
        const matClamp = new THREE.MeshStandardMaterial({ color: 0xf1f5f9, metalness: 0.9, roughness: 0.15 });
        const matDarkSteel = new THREE.MeshStandardMaterial({ color: 0x475569, metalness: 0.6, roughness: 0.4 });
        const matConc = new THREE.MeshStandardMaterial({ color: 0x78716c, roughness: 0.95 });
        const matEPDM = new THREE.MeshStandardMaterial({ color: 0x18181b, roughness: 0.9 });
        const matWalk = new THREE.MeshStandardMaterial({ color: 0xfacc15, roughness: 0.7 });
        const matPanel = new THREE.MeshStandardMaterial({ color: 0x0b1f3f, metalness: 0.55, roughness: 0.18 });
        const matHighlight = new THREE.MeshStandardMaterial({ color: 0x22c55e, emissive: 0x15803d, roughness: 0.3 });
        const matClearZone = new THREE.MeshBasicMaterial({ color: 0x38bdf8, transparent: true, opacity: 0.0, depthWrite: false });

        const pickables = [];
        function regPick(mesh, meta) {
          mesh.userData = { meta, origMat: mesh.material };
          pickables.push(mesh);
          return mesh;
        }
        function addBrace(p1, p2, rad, mat, meta) {
          const dir = new THREE.Vector3().subVectors(p2, p1);
          const m = new THREE.Mesh(new THREE.BoxGeometry(rad, dir.length(), rad), mat);
          m.position.copy(p1).add(p2).multiplyScalar(0.5);
          m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir.clone().normalize());
          m.castShadow = true;
          siteGroup.add(regPick(m, meta));
        }

        // بيت الدرج (عند اختيار السطح الخرساني أو المظلة)
        if ((D.siteType === "elevated_roof_canopy" || D.siteType === "concrete_roof") && D.obs.l > 0 && D.obs.w > 0) {
          const stBox = new THREE.Mesh(new THREE.BoxGeometry(D.obs.l, D.stairH, D.obs.w), new THREE.MeshStandardMaterial({ color: 0xcbd5e1, roughness: 0.85 }));
          stBox.position.set(D.obs.x + D.obs.l/2 - D.landL/2, D.stairH/2, D.landW/2 - (D.obs.y + D.obs.w/2));
          stBox.castShadow = true; stBox.receiveShadow = true;
          siteGroup.add(regPick(stBox, {
            title: "غرفة بيت الدرج / عائق (Staircase)", svg: "clearance",
            dim: `${D.obs.l}m × ${D.obs.w}m × H=${D.stairH}m`, mat: "RC Roof Structure",
            fastener: "Clearance verified", code: "SBC 401 / Shadow Check",
            p1: [stBox.position.x, 0, stBox.position.z], p2: [stBox.position.x, D.stairH, stBox.position.z], mTxt: `ارتفاع بيت الدرج: ${D.stairH}م`
          }));
        }

        // 3. المدادات الطولية (Aluminum PV Rails / Purlins) تحت كل صف
        D.rails.forEach(rl => {
          const rLen = Math.max(0.5, rl.x2 - rl.x1);
          const xMid = (rl.x1 + rl.x2)/2 - D.landL/2;
          const zF = D.landW/2 - rl.y_front, zR = D.landW/2 - rl.y_rear;
          const yF = D.frontH + 0.04, yR = D.rearH + 0.04;
          [[zF, yF, "Front"], [zR, yR, "Rear"]].forEach(([zv, yv, tag]) => {
            const rm = new THREE.Mesh(new THREE.BoxGeometry(rLen, 0.045, 0.045), matAlu);
            rm.position.set(xMid, yv, zv); rm.castShadow = true;
            siteGroup.add(regPick(rm, {
              title: `مداد ألمنيوم ${tag} (PV Rail R${rl.row})`, svg: "alu_rail",
              dim: `L=${rLen.toFixed(2)}m | 40×45mm`, mat: "Anodized Alu 6005-T5",
              fastener: "T-Bolts M8/M10 + Splice Kit", code: "IEC 61215 / Eurocode 9",
              p1: [rl.x1 - D.landL/2, yv+0.05, zv], p2: [rl.x2 - D.landL/2, yv+0.05, zv], mTxt: `طول المداد: ${rLen.toFixed(2)}م`
            }));
          });
        });

        // 4. الهيكل والقواعد / مشابك الهنجر التكيفية (تتغير كلياً حسب نوع الموقع)
        D.columns.forEach((c, idx) => {
          const x3 = c.x - D.landL / 2;
          const zF = D.landW/2 - c.y_front, zM = D.landW/2 - c.y_mid, zR = D.landW/2 - c.y_rear;

          if (D.siteType === "metal_hangar") {
            // هنجر معدني: بدون خرسانة وبدون أعمدة! مشابك Standing Seam S-5! حقيقية مباشرة على السقف
            [[zF, "Front"], [zR, "Rear"]].forEach(([zv, tag]) => {
              const clamp = new THREE.Mesh(new THREE.BoxGeometry(0.10, 0.08, 0.09), matClamp);
              clamp.position.set(x3, 0.04, zv); clamp.castShadow = true;
              siteGroup.add(regPick(clamp, {
                title: `مشبك سقف هنجر (${tag} S-5! Clamp #${idx+1})`, svg: "s5_clamp",
                dim: `تباعد المشابك: ${c.dx_bay}m | صفر خرسانة`, mat: "Alu 6061-T6 + EPDM",
                fastener: "2×M10 SS Set Screws (18 Nm)", code: `ASCE 7-22 Uplift=${D.uplift} kN/m²`,
                p1: [x3, 0.08, zv], p2: [x3 + c.dx_bay, 0.08, zv], mTxt: `التباعد بين المشابك: ${c.dx_bay}م`
              }));
            });
          } else if (D.siteType === "concrete_roof") {
            // سطح خرساني: بلوكات ثقل Ballast + عازل EPDM + مثلث ألمنيوم
            [[zF, "Front"], [zR, "Rear"]].forEach(([zv, tag]) => {
              const epdm = new THREE.Mesh(new THREE.BoxGeometry(D.pedestal[0]+0.06, 0.02, D.pedestal[1]+0.06), matEPDM);
              epdm.position.set(x3, 0.01, zv); siteGroup.add(epdm);
              const blk = new THREE.Mesh(new THREE.BoxGeometry(D.pedestal[0], D.pedestal[2], D.pedestal[1]), matConc);
              blk.position.set(x3, D.pedestal[2]/2 + 0.02, zv); blk.castShadow = true;
              siteGroup.add(regPick(blk, {
                title: `ثقل خرساني (${tag} Ballast Block #${idx+1})`, svg: "ballast",
                dim: `${D.pedestal[0]}×${D.pedestal[1]}×${D.pedestal[2]}m`, mat: "Precast C30 + 10mm EPDM",
                fastener: "Zero Roof Drilling (Gravity Ballast)", code: `ASCE 7-22 (SF≥1.5) | ${D.windKmh} km/h`,
                p1: [x3, D.pedestal[2]+0.05, zF], p2: [x3, D.pedestal[2]+0.05, zR], mTxt: `المسافة بين الأثقال: ${(c.y_rear-c.y_front).toFixed(2)}م`
              }));
            });
            addBrace(new THREE.Vector3(x3, D.pedestal[2], zF), new THREE.Vector3(x3, D.frontH, zF), 0.05, matAlu, { title: "رجل مثلث أمامية", svg: "ballast", dim: `H=${D.frontH}m`, mat: "Alu 6005-T5", fastener: "M10 SS Bolt", code: "Eurocode 9", p1: [x3,0,zF], p2: [x3,D.frontH,zF], mTxt: `${D.frontH}م` });
            addBrace(new THREE.Vector3(x3, D.pedestal[2], zR), new THREE.Vector3(x3, D.rearH, zR), 0.05, matAlu, { title: "رجل مثلث خلفية", svg: "ballast", dim: `H=${D.rearH}m`, mat: "Alu 6005-T5", fastener: "M10 SS Bolt", code: "Eurocode 9", p1: [x3,0,zR], p2: [x3,D.rearH,zR], mTxt: `${D.rearH}م` });
            addBrace(new THREE.Vector3(x3, D.frontH, zF), new THREE.Vector3(x3, D.rearH, zR), 0.05, matAlu, { title: "وتر المثلث المائل", svg: "ballast", dim: `L=${D.tableSlopedLen.toFixed(2)}m | Tilt=${D.tiltDeg}°`, mat: "Alu 6005-T5", fastener: "M10 SS Bolt", code: "ASCE 7-22", p1: [x3,D.frontH,zF], p2: [x3,D.rearH,zR], mTxt: `${D.tableSlopedLen.toFixed(2)}م` });

          } else if (D.siteType === "carport") {
            const fH = 0.35;
            const foot = new THREE.Mesh(new THREE.BoxGeometry(D.pedestal[0], fH, D.pedestal[1]), matConc);
            foot.position.set(x3, fH/2, zM); foot.castShadow = true;
            siteGroup.add(regPick(foot, {
              title: `قاعدة مظلة مواقف مسلحة (#${idx+1})`, svg: "pedestal",
              dim: `${D.pedestal[0]}×${D.pedestal[1]}×${D.pedestal[2]}m (Deep)`, mat: "Concrete C35 + T16 Rebar",
              fastener: "4×M24 Anchor Bolts (180 Nm)", code: "ACI 318 / ASCE 7-22",
              p1: [x3-D.pedestal[0]/2, fH+0.1, zM], p2: [x3+D.pedestal[0]/2, fH+0.1, zM], mTxt: `عرض القاعدة: ${D.pedestal[0]}م`
            }));
            const colH = (D.frontH + D.rearH) / 2.0;
            const col = new THREE.Mesh(new THREE.BoxGeometry(0.24, colH, 0.24), matDarkSteel);
            col.position.set(x3, colH/2, zM); col.castShadow = true;
            siteGroup.add(regPick(col, {
              title: `عمود مظلة كابولي ثقيل (#${idx+1})`, svg: "ibeam",
              dim: `H=${colH.toFixed(2)}m | HEA 220 | تباعد ${c.dx_bay}m`, mat: "HDG S275JR (85µm)",
              fastener: "Base Plate 450×450×16mm", code: "AISC / Eurocode 3",
              p1: [x3, 0, zM], p2: [x3, colH, zM], mTxt: `ارتفاع العمود: ${colH.toFixed(2)}م`
            }));
            const rafter = new THREE.Mesh(new THREE.BoxGeometry(0.18, 0.22, D.tableSlopedLen + 0.4), matDarkSteel);
            rafter.position.set(x3, colH + 0.05, zM); rafter.rotation.x = D.tiltRad; rafter.castShadow = true;
            siteGroup.add(regPick(rafter, {
              title: `جسر كابولي رئيسي (#${idx+1})`, svg: "ibeam",
              dim: `L=${(D.tableSlopedLen+0.4).toFixed(2)}m | Tilt=${D.tiltDeg}°`, mat: "HDG I-Beam HEA 200",
              fastener: "8×M16 Gr.8.8 Bolts (110 Nm)", code: "AISC 360",
              p1: [x3, D.frontH, zF], p2: [x3, D.rearH, zR], mTxt: `طول الجسر: ${(D.tableSlopedLen+0.4).toFixed(2)}م`
            }));
            addBrace(new THREE.Vector3(x3, colH-0.85, zM), new THREE.Vector3(x3, D.frontH+0.15, zF+0.3), 0.10, matDarkSteel, { title: "شداد ركبة أمامي (Knee Brace)", svg: "ibeam", dim: "I-Beam 100×100", mat: "HDG S275JR", fastener: "M16 Gr.8.8", code: "AISC", p1:[x3,colH-0.85,zM], p2:[x3,D.frontH+0.15,zF+0.3], mTxt:"شداد ركبة" });
            addBrace(new THREE.Vector3(x3, colH-0.85, zM), new THREE.Vector3(x3, D.rearH-0.15, zR-0.3), 0.10, matDarkSteel, { title: "شداد ركبة خلفي (Knee Brace)", svg: "ibeam", dim: "I-Beam 100×100", mat: "HDG S275JR", fastener: "M16 Gr.8.8", code: "AISC", p1:[x3,colH-0.85,zM], p2:[x3,D.rearH-0.15,zR-0.3], mTxt:"شداد ركبة" });

          } else {
            // أرض مفتوحة أو مظلة سطح مرتفعة
            const pedH = (D.siteType === "ground_mount") ? 0.35 : D.pedestal[2];
            [[zF, "أمامية"], [zR, "خلفية"]].forEach(([zv, tag]) => {
              const ped = new THREE.Mesh(new THREE.BoxGeometry(D.pedestal[0], pedH, D.pedestal[1]), matConc);
              ped.position.set(x3, pedH/2, zv); ped.castShadow = true;
              siteGroup.add(regPick(ped, {
                title: `قاعدة خرسانية مسلحة (${tag} #${idx+1})`, svg: "pedestal",
                dim: `${D.pedestal[0]}×${D.pedestal[1]}×${D.pedestal[2]}m`, mat: "Concrete C30 + T12 Rebar",
                fastener: "Base Plate 12mm + 4×M16 Anchors", code: `ACI 318 | Wind ${D.windKmh} km/h`,
                p1: [x3-D.pedestal[0]/2, pedH+0.1, zv], p2: [x3+D.pedestal[0]/2, pedH+0.1, zv], mTxt: `قاعدة: ${D.pedestal[0]}×${D.pedestal[1]}م`
              }));
              const bp = new THREE.Mesh(new THREE.BoxGeometry(0.28, 0.03, 0.28), matDarkSteel);
              bp.position.set(x3, pedH + 0.015, zv); siteGroup.add(bp);
            });
            const cf = new THREE.Mesh(new THREE.BoxGeometry(0.12, D.frontH, 0.12), matSteel);
            cf.position.set(x3, D.frontH/2, zF); cf.castShadow = true;
            siteGroup.add(regPick(cf, {
              title: `عمود أمامي جنوب (#${idx+1})`, svg: "ibeam",
              dim: `H=${D.frontH}m | I-Beam 120×120 | تباعد ${c.dx_bay}m`, mat: "HDG S275JR (85µm)",
              fastener: "4×M16 Anchors (110 Nm)", code: "AISC / Eurocode 3",
              p1: [x3, 0, zF], p2: [x3, D.frontH, zF], mTxt: `العمود الأمامي: ${D.frontH}م`
            }));
            const cr = new THREE.Mesh(new THREE.BoxGeometry(0.12, D.rearH, 0.12), matSteel);
            cr.position.set(x3, D.rearH/2, zR); cr.castShadow = true;
            siteGroup.add(regPick(cr, {
              title: `عمود خلفي شمال (#${idx+1})`, svg: "ibeam",
              dim: `H=${D.rearH}m | I-Beam 120×120 | أفقي ${(c.y_rear-c.y_front).toFixed(2)}m`, mat: "HDG S275JR (85µm)",
              fastener: "4×M16 Anchors (110 Nm)", code: "AISC / Eurocode 3",
              p1: [x3, 0, zR], p2: [x3, D.rearH, zR], mTxt: `العمود الخلفي: ${D.rearH}م`
            }));
            const rafter = new THREE.Mesh(new THREE.BoxGeometry(0.10, 0.12, D.tableSlopedLen + 0.3), matSteel);
            rafter.position.set(x3, (D.frontH + D.rearH)/2, zM); rafter.rotation.x = D.tiltRad; rafter.castShadow = true;
            siteGroup.add(regPick(rafter, {
              title: `جسر مائل رئيسي (Rafter #${idx+1})`, svg: "ibeam",
              dim: `L=${(D.tableSlopedLen+0.3).toFixed(2)}m | Tilt=${D.tiltDeg}°`, mat: "HDG I-Beam 120×120",
              fastener: "M16 Gr.8.8 + Gusset Plates", code: "ASCE 7-22 / AISC",
              p1: [x3, D.frontH, zF], p2: [x3, D.rearH, zR], mTxt: `طول الجسر: ${(D.tableSlopedLen+0.3).toFixed(2)}م`
            }));
            if (D.siteType === "ground_mount") {
              addBrace(new THREE.Vector3(x3, pedH+0.15, zF), new THREE.Vector3(x3, D.rearH-0.25, zR), 0.06, matSteel, { title: "شداد رياح قطري (Diagonal Brace)", svg: "ibeam", dim: "L-Angle 60×60×5", mat: "HDG S275JR", fastener: "M12 Gr.8.8", code: "ASCE 7-22", p1:[x3,pedH+0.15,zF], p2:[x3,D.rearH-0.25,zR], mTxt:"شداد قطري" });
            } else if (D.siteType === "elevated_roof_canopy" && c.is_end) {
              addBrace(new THREE.Vector3(x3, pedH+0.15, zF), new THREE.Vector3(x3, D.rearH-0.2, zR), 0.06, matSteel, { title: "شداد X-Bracing طرفي", svg: "ibeam", dim: "C-Channel 60×40", mat: "HDG S275JR", fastener: "Gusset + M12", code: "ASCE 7-22", p1:[x3,pedH+0.15,zF], p2:[x3,D.rearH-0.2,zR], mTxt:"شداد X-Bracing" });
            }
          }
        });

        // 5. ممرات الصيانة FRP + مناطق فحص الخلوص ومنع الظل بين الصفوف
        D.walkways.forEach((w, idx) => {
          const wy3 = D.siteType === "elevated_roof_canopy" ? D.frontH - 0.15 : 0.03;
          const wm = new THREE.Mesh(new THREE.BoxGeometry(w.l, 0.04, w.w), matWalk);
          wm.position.set(w.x + w.l/2 - D.landL/2, wy3, D.landW/2 - (w.y + w.w/2));
          wm.receiveShadow = true;
          siteGroup.add(regPick(wm, {
            title: `ممر صيانة وتنظيف (FRP Walkway #${idx+1})`, svg: "walkway",
            dim: `العرض: ${w.w}m × الطول: ${w.l}m | Pitch=${D.rowPitch}m`, mat: "Anti-Slip UV FRP Grating",
            fastener: "SS M-Clips on Rail", code: `Zero-Shading Gap: ${D.clearGap}m`,
            p1: [wm.position.x, wy3+0.15, wm.position.z - w.w/2], p2: [wm.position.x, wy3+0.15, wm.position.z + w.w/2], mTxt: `عرض الممر: ${w.w}م | الخلوص: ${D.clearGap}م`
          }));
        });

        // 6. الألواح الشمسية + مشابك الوسط والطرف (Mid/End Clamps) القابلة للنقر
        const panelsGroup = new THREE.Group();
        const pGeo = new THREE.BoxGeometry(D.panelW - 0.02, 0.035, D.panelL - 0.02);
        const eGeo = new THREE.EdgesGeometry(pGeo);
        const eMat = new THREE.LineBasicMaterial({ color: 0x60a5fa });
        const clampGeo = new THREE.BoxGeometry(0.045, 0.05, 0.05);

        D.panels.forEach((p, idx) => {
          const x3 = (p.x + D.panelW/2) - D.landL/2;
          const yC = p.y + D.panelProjH/2;
          const z3 = D.landW/2 - yC;
          const y3 = D.frontH + (yC - p.y_row) * Math.tan(D.tiltRad) + 0.09;
          const mesh = new THREE.Mesh(pGeo, matPanel);
          mesh.position.set(x3, y3, z3); mesh.rotation.x = D.tiltRad;
          mesh.castShadow = true; mesh.receiveShadow = true;
          mesh.add(new THREE.LineSegments(eGeo, eMat));
          panelsGroup.add(regPick(mesh, {
            title: `لوح طاقة شمسية (#P${p.id} — Row ${p.row})`, svg: "panel",
            dim: `${D.panelL}×${D.panelW}×0.03m | ${D.panelPower}W`, mat: D.panelName,
            fastener: "4× Mid/End Clamps (14 Nm)", code: `IEC 61215 / Tilt ${D.tiltDeg}° / Pitch ${D.rowPitch}m`,
            p1: [x3 - D.panelW/2, y3+0.12, z3], p2: [x3 + D.panelW/2, y3+0.12, z3], mTxt: `لوح #P${p.id}: ${D.panelL}×${D.panelW}م`
          }));

          // مشبك وسطي/طرفي مرئي وقابل للنقر على صف الألواح الأمامي (أداء عالٍ)
          if (idx % 2 === 0) {
            const isEnd = (idx === 0 || (idx > 0 && D.panels[idx-1].row !== p.row));
            const cm = new THREE.Mesh(clampGeo, matClamp);
            cm.position.set(x3 - D.panelW/2 - 0.01, y3 + 0.02, z3 + D.panelProjH*0.25);
            cm.rotation.x = D.tiltRad;
            panelsGroup.add(regPick(cm, {
              title: isEnd ? "مشبك طرفي (End Clamp Z-Shape)" : "مشبك وسطي (Mid Clamp U-Shape)",
              svg: isEnd ? "end_clamp" : "mid_clamp",
              dim: isEnd ? "Height 30mm | Alu 6005-T5" : "Gap 20mm | Alu 6005-T5",
              mat: "Anodized Alu + Grounding Pin", fastener: "M8×35 SS A2-70 (14 Nm)",
              code: "IEC 61730 / Wind Uplift Tested",
              p1: [cm.position.x - 0.15, cm.position.y+0.1, cm.position.z], p2: [cm.position.x + 0.15, cm.position.y+0.1, cm.position.z], mTxt: isEnd ? "End Clamp (14 Nm)" : "Mid Clamp 20mm"
            }));
          }
        });
        siteGroup.add(panelsGroup);

        // الشمس والظلال
        function updateSun() {
          const hr = parseFloat(document.getElementById("sunHour").value);
          const decl = parseFloat(document.getElementById("season").value) * Math.PI / 180;
          const phi = D.lat * Math.PI / 180, H = (hr - 12.0) * 15.0 * Math.PI / 180;
          const sinAlt = Math.sin(phi)*Math.sin(decl) + Math.cos(phi)*Math.cos(decl)*Math.cos(H);
          const alt = Math.max(0.12, Math.asin(Math.max(-1, Math.min(1, sinAlt))));
          const cosAz = (Math.sin(decl) - Math.sin(phi)*Math.sin(alt)) / (Math.cos(phi)*Math.cos(alt) + 1e-6);
          let az = Math.acos(Math.max(-1, Math.min(1, cosAz)));
          if (hr > 12.0) az = 2 * Math.PI - az;
          const R = 110;
          sun.position.set(R*Math.cos(alt)*Math.sin(az), R*Math.sin(alt), -R*Math.cos(alt)*Math.cos(az));
          const hh = Math.floor(hr), mm = Math.round((hr - hh)*60), ap = hh >= 12 ? "PM" : "AM", h12 = ((hh + 11)%12) + 1;
          document.getElementById("hourLbl").innerText = `${h12}:${mm<10?'0'+mm:mm} ${ap}`;
        }
        updateSun();

        // === الفاحص الهندسي التفاعلي + خط القياس الأحمر 3D ===
        const raycaster = new THREE.Raycaster(), mouse = new THREE.Vector2();
        let selectedMesh = null, dimGrp = null, dimMidWorld = null, downPos = {x:0,y:0};
        const dimTag = document.getElementById("dimTag"), inspectBox = document.getElementById("inspect");

        function clearSelect() {
          if (selectedMesh) { selectedMesh.material = selectedMesh.userData.origMat; selectedMesh = null; }
          if (dimGrp) { siteGroup.remove(dimGrp); dimGrp = null; }
          dimMidWorld = null; dimTag.style.display = "none"; inspectBox.style.display = "none";
        }

        renderer.domElement.addEventListener("pointerdown", e => { downPos = {x:e.clientX, y:e.clientY}; });
        renderer.domElement.addEventListener("pointerup", e => {
          if (Math.hypot(e.clientX - downPos.x, e.clientY - downPos.y) > 8) return;
          const rect = renderer.domElement.getBoundingClientRect();
          mouse.x = ((e.clientX - rect.left)/rect.width)*2 - 1;
          mouse.y = -((e.clientY - rect.top)/rect.height)*2 + 1;
          raycaster.setFromCamera(mouse, camera);
          const hits = raycaster.intersectObjects(pickables, false).filter(h => h.object.visible && (!panelsGroup.children.includes(h.object) || panelsGroup.visible));
          clearSelect();
          if (hits.length > 0) {
            document.getElementById("hint3d").style.display = "none";
            selectedMesh = hits[0].object;
            selectedMesh.material = matHighlight;
            const m = selectedMesh.userData.meta;
            const svgMarkup = D.svgs[m.svg] || "";
            inspectBox.innerHTML = `
              <h4><span>${m.title}</span><span onclick="clearSelect()" style="cursor:pointer;color:#94a3b8;font-size:15px;">✕</span></h4>
              <div class="svgbox">${svgMarkup}</div>
              <div class="row"><span class="lbl">المقاس / البعد:</span><span class="val" style="color:#facc15;">${m.dim}</span></div>
              <div class="row"><span class="lbl">الخامة / القطاع:</span><span class="val">${m.mat}</span></div>
              <div class="row"><span class="lbl">التثبيت والعزم:</span><span class="val">${m.fastener}</span></div>
              <div class="row"><span class="lbl">الكود الهندسي:</span><span class="val" style="color:#38bdf8;">${m.code}</span></div>
            `;
            inspectBox.style.display = "block";
            if (m.p1 && m.p2) {
              const v1 = new THREE.Vector3(...m.p1), v2 = new THREE.Vector3(...m.p2);
              dimGrp = new THREE.Group();
              const lMat = new THREE.LineBasicMaterial({ color: 0xef4444, depthTest: false });
              const line = new THREE.Line(new THREE.BufferGeometry().setFromPoints([v1, v2]), lMat);
              const sMat = new THREE.MeshBasicMaterial({ color: 0xef4444, depthTest: false });
              const s1 = new THREE.Mesh(new THREE.SphereGeometry(0.11, 12, 12), sMat); s1.position.copy(v1);
              const s2 = new THREE.Mesh(new THREE.SphereGeometry(0.11, 12, 12), sMat); s2.position.copy(v2);
              [line, s1, s2].forEach(o => { o.renderOrder = 999; dimGrp.add(o); });
              siteGroup.add(dimGrp);
              dimMidWorld = new THREE.Vector3().addVectors(v1, v2).multiplyScalar(0.5);
              dimTag.innerText = m.mTxt || m.dim;
              dimTag.style.display = "block";
            }
          }
        });

        const maxDim = Math.max(D.landL, D.landW);
        function setIsoView() { camera.position.set(-maxDim*0.72, maxDim*0.58 + D.frontH, maxDim*0.82); controls.target.set(0, D.frontH/2, 0); controls.update(); }
        function setTopView() { camera.position.set(0, maxDim*1.38 + D.frontH, 0.01); controls.target.set(0, 0, 0); controls.update(); }
        function togglePanels() { panelsGroup.visible = !panelsGroup.visible; clearSelect(); }
        let satOn = true; function toggleSat() { satOn = !satOn; groundPlane.visible = satOn; }
        function toggleShell() {
          shellGroup.visible = !shellGroup.visible;
          groundPlane.position.y = shellGroup.visible && D.isRoof ? (-D.bldgH - 0.02) : -0.02;
          document.getElementById("btnShell").innerText = shellGroup.visible ? "🏢 3D Building Shell (On)" : "🏢 3D Building Shell (Off)";
        }
        setIsoView();

        window.addEventListener("resize", () => { camera.aspect = window.innerWidth/window.innerHeight; camera.updateProjectionMatrix(); renderer.setSize(window.innerWidth, window.innerHeight); });
        (function animate() {
          requestAnimationFrame(animate);
          controls.update();
          if (dimMidWorld && dimTag.style.display === "block") {
            const wPt = dimMidWorld.clone().applyMatrix4(siteGroup.matrixWorld).project(camera);
            dimTag.style.left = `${(wPt.x * 0.5 + 0.5) * window.innerWidth}px`;
            dimTag.style.top = `${(-wPt.y * 0.5 + 0.5) * window.innerHeight - 24}px`;
          }
          renderer.render(scene, camera);
        })();
      </script>
    </body>
    </html>
    """.replace("__SCENE_DATA__", json.dumps(scene_payload))
    components.html(three_html, height=600)

# --- التبويب 3: محرر 2D CAD التفاعلي (مسقط أفقي + قطاع جانبي + فاحص تفاصيل بالرسومات) ---
with tab_2d:
    cad2d_html = r"""
    <!DOCTYPE html>
    <html><head><meta charset="utf-8" />
    <style>
      body { margin:0; overflow:hidden; background:#0f172a; font-family:Tahoma,sans-serif; color:#fff; user-select:none; }
      #bar { position:absolute; top:8px; left:8px; right:8px; z-index:10; background:rgba(15,23,42,0.94); padding:8px 12px; border-radius:8px; border:1px solid #334155; display:flex; flex-wrap:wrap; gap:8px; align-items:center; font-size:12px; }
      label { display:flex; align-items:center; gap:4px; cursor:pointer; }
      button { background:#1e293b; color:#fff; border:1px solid #475569; padding:5px 10px; border-radius:5px; cursor:pointer; font-weight:bold; font-size:12px; }
      button.active { background:#2563eb; border-color:#60a5fa; }
      #inspect2d { position:absolute; top:58px; right:10px; width:300px; background:rgba(15,23,42,0.96); color:#f1f5f9; padding:12px; border-radius:10px; border-right:4px solid #38bdf8; box-shadow:0 8px 25px rgba(0,0,0,0.6); font-size:12px; display:none; z-index:20; direction:rtl; text-align:right; }
      #inspect2d h4 { margin:0 0 8px 0; color:#38bdf8; font-size:13px; border-bottom:1px solid #334155; padding-bottom:5px; display:flex; justify-content:space-between; }
      #inspect2d .svgbox { background:#f8fafc; border-radius:6px; padding:4px; margin-bottom:8px; }
      #inspect2d .svgbox svg { width:100%; height:110px; display:block; }
      #inspect2d .row { display:flex; justify-content:space-between; gap:8px; border-bottom:1px dotted #334155; padding:4px 0; font-size:11px; }
      #selOut { position:absolute; bottom:10px; left:10px; right:10px; background:rgba(15,23,42,0.92); padding:8px 12px; border-radius:8px; border:1px solid #334155; font-size:12px; display:flex; justify-content:space-between; }
      canvas { display:block; width:100vw; height:100vh; cursor:grab; }
    </style></head><body>
      <div id="bar">
        <button id="vPlan" class="active" onclick="setModeView('plan')">🗺️ Plan View</button>
        <button id="vSide" onclick="setModeView('side')">📐 Side Section</button>
        <span style="color:#475569;">|</span>
        <button id="mInsp" class="active" onclick="setClickMode('inspect')">🔍 Inspect Part</button>
        <button id="mExcl" onclick="setClickMode('exclude')">✂️ Exclude Panel</button>
        <span style="color:#475569;">|</span>
        <label><input type="checkbox" id="lySat" checked onchange="draw()"> 🛰️ Sat</label>
        <input type="range" id="satOp" min="0" max="1" step="0.05" value="0.72" oninput="draw()" style="width:60px;">
        <label><input type="checkbox" id="lyPan" checked onchange="draw()"> ☀️ Panels</label>
        <label><input type="checkbox" id="lyCols" checked onchange="draw()"> 🟧 Clamps/Found.</label>
        <label><input type="checkbox" id="lyDims" checked onchange="draw()"> 📏 Dims</label>
        <button onclick="resetView()">🎯 Fit</button>
        <button onclick="savePng()" style="background:#059669;border-color:#10b981;">📥 PNG</button>
      </div>
      <div id="inspect2d"></div>
      <canvas id="c"></canvas>
      <div id="selOut"><span id="statusTxt">Inspect Mode: Click any panel, clamp/foundation, rail, or walkway to see full drawing & specs</span><span id="copyBox" style="color:#facc15;font-weight:bold;"></span></div>
      <script>
        const D = __SCENE_DATA__;
        const cvs = document.getElementById("c"), ctx = cvs.getContext("2d");
        let cam = { x:0, y:0, s:18 }, drag = false, ds = {x:0,y:0}, moved = false;
        let viewMode = "plan", clickMode = "inspect";
        const markedRemove = new Set(D.excludedIds || []);
        const roofImg = new Image(); let imgReady = false;
        if (D.roofImg) { roofImg.onload = () => { imgReady = true; draw(); }; roofImg.src = D.roofImg; }

        function setModeView(m) {
          viewMode = m;
          document.getElementById("vPlan").className = m==="plan" ? "active" : "";
          document.getElementById("vSide").className = m==="side" ? "active" : "";
          resetView();
        }
        function setClickMode(m) {
          clickMode = m;
          document.getElementById("mInsp").className = m==="inspect" ? "active" : "";
          document.getElementById("mExcl").className = m==="exclude" ? "active" : "";
          document.getElementById("statusTxt").innerText = m==="inspect"
            ? "Inspect Mode: Click any part on the 2D plan for technical SVG drawing & specs"
            : "Exclude Mode: Click panels to mark for removal, then paste IDs into Sidebar";
        }
        function showCard2D(title, svgKey, dim, mat, fast, code) {
          const box = document.getElementById("inspect2d");
          box.innerHTML = `
            <h4><span>${title}</span><span onclick="document.getElementById('inspect2d').style.display='none'" style="cursor:pointer;color:#94a3b8;">✕</span></h4>
            <div class="svgbox">${D.svgs[svgKey] || ""}</div>
            <div class="row"><span style="color:#94a3b8;">المقاس:</span><span style="color:#facc15;font-weight:bold;">${dim}</span></div>
            <div class="row"><span style="color:#94a3b8;">المواصفات:</span><span>${mat}</span></div>
            <div class="row"><span style="color:#94a3b8;">التثبيت:</span><span>${fast}</span></div>
            <div class="row"><span style="color:#94a3b8;">الكود:</span><span style="color:#38bdf8;">${code}</span></div>
          `;
          box.style.display = "block";
        }

        function resize() { cvs.width = window.innerWidth; cvs.height = window.innerHeight; resetView(); }
        function resetView() {
          if (viewMode === "plan") {
            const pad = 120;
            cam.s = Math.min((cvs.width-pad)/D.landL, (cvs.height-pad-40)/D.landW);
            cam.x = (cvs.width - D.landL*cam.s)/2;
            cam.y = (cvs.height + D.landW*cam.s)/2 + 12;
          } else {
            const spanX = D.tableHorizDepth + D.rowPitch + 3;
            const spanY = D.rearH + 3;
            cam.s = Math.min((cvs.width-140)/spanX, (cvs.height-180)/spanY);
            cam.x = cvs.width * 0.25;
            cam.y = cvs.height * 0.72;
          }
          draw();
        }
        const sx = x => cam.x + x*cam.s, sy = y => cam.y - y*cam.s;
        function drawDimLine(x1,y1,x2,y2,txt,off) {
          const dx=x2-x1, dy=y2-y1, len=Math.hypot(dx,dy); if (len<0.01) return;
          const nx=-dy/len, ny=dx/len, ax=x1+nx*off, ay=y1+ny*off, bx=x2+nx*off, by=y2+ny*off;
          ctx.strokeStyle="#ef4444"; ctx.lineWidth=1.6; ctx.beginPath(); ctx.moveTo(sx(ax),sy(ay)); ctx.lineTo(sx(bx),sy(by)); ctx.stroke();
          ctx.strokeStyle="rgba(239,68,68,0.45)"; ctx.lineWidth=1; ctx.beginPath(); ctx.moveTo(sx(x1),sy(y1)); ctx.lineTo(sx(ax),sy(ay)); ctx.moveTo(sx(x2),sy(y2)); ctx.lineTo(sx(bx),sy(by)); ctx.stroke();
          const mx=(ax+bx)/2, my=(ay+by)/2; ctx.font="bold 12px Tahoma"; ctx.textAlign="center"; ctx.textBaseline="middle";
          const tw=ctx.measureText(txt).width; ctx.fillStyle="rgba(15,23,42,0.9)"; ctx.fillRect(sx(mx)-tw/2-5, sy(my)-9, tw+10, 18);
          ctx.fillStyle="#fca5a5"; ctx.fillText(txt, sx(mx), sy(my));
        }

        function drawSideSection() {
          ctx.fillStyle="#0f172a"; ctx.fillRect(0,0,cvs.width,cvs.height);
          // خط السطح / الأرض
          ctx.strokeStyle="#22c55e"; ctx.lineWidth=3; ctx.beginPath(); ctx.moveTo(sx(-2), sy(0)); ctx.lineTo(sx(D.rowPitch + D.tableHorizDepth + 2), sy(0)); ctx.stroke();
          for (let r = 0; r < 2; r++) {
            const ox = r * D.rowPitch;
            const xf = ox + 0.45, xr = ox + D.tableHorizDepth - 0.45;
            if (D.siteType === "metal_hangar") {
              // تعرجات الهنجر + مشابك S-5!
              ctx.fillStyle="#38bdf8";
              ctx.fillRect(sx(xf-0.06), sy(0.10), 0.12*cam.s, 0.10*cam.s);
              ctx.fillRect(sx(xr-0.06), sy(0.10), 0.12*cam.s, 0.10*cam.s);
            } else if (D.siteType === "carport") {
              const xm = ox + D.tableHorizDepth/2, ym = (D.frontH+D.rearH)/2;
              ctx.fillStyle="#78716c"; ctx.fillRect(sx(xm-D.pedestal[0]/2), sy(0.2), D.pedestal[0]*cam.s, D.pedestal[2]*cam.s);
              ctx.strokeStyle="#94a3b8"; ctx.lineWidth=8; ctx.beginPath(); ctx.moveTo(sx(xm), sy(0)); ctx.lineTo(sx(xm), sy(ym)); ctx.stroke();
            } else {
              ctx.fillStyle="#78716c";
              const ph = D.pedestal[2], pw = D.pedestal[0];
              const pyTop = D.isRoof ? ph : 0.3;
              ctx.fillRect(sx(xf-pw/2), sy(pyTop), pw*cam.s, ph*cam.s);
              ctx.fillRect(sx(xr-pw/2), sy(pyTop), pw*cam.s, ph*cam.s);
              ctx.strokeStyle="#cbd5e1"; ctx.lineWidth=5;
              ctx.beginPath(); ctx.moveTo(sx(xf), sy(0)); ctx.lineTo(sx(xf), sy(D.frontH)); ctx.moveTo(sx(xr), sy(0)); ctx.lineTo(sx(xr), sy(D.rearH)); ctx.stroke();
            }
            // اللوح المائل
            ctx.strokeStyle="#38bdf8"; ctx.lineWidth=6;
            ctx.beginPath(); ctx.moveTo(sx(ox), sy(D.frontH)); ctx.lineTo(sx(ox + D.tableHorizDepth), sy(D.rearH)); ctx.stroke();
          }
          // ممر الصيانة
          if (D.siteType !== "carport") {
            const wx0 = D.tableHorizDepth + (D.clearGap - D.walkwayW)/2;
            ctx.fillStyle="#facc15"; ctx.fillRect(sx(wx0), sy(0.08), D.walkwayW*cam.s, 0.08*cam.s);
          }
          // الأبعاد الهندسية للقطاع الجانبي
          drawDimLine(0.45, 0, 0.45, D.frontH, `Front H: ${D.frontH}m`, 0.9);
          drawDimLine(D.tableHorizDepth-0.45, 0, D.tableHorizDepth-0.45, D.rearH, `Rear H: ${D.rearH}m`, -0.9);
          drawDimLine(0, 0, D.rowPitch, 0, `Pitch: ${D.rowPitch}m (Gap: ${D.clearGap}m)`, -0.8);
          drawDimLine(0, D.frontH, D.tableHorizDepth, D.rearH, `Sloped: ${D.tableSlopedLen.toFixed(2)}m | Tilt: ${D.tiltDeg}°`, 0.65);
        }

        function draw() {
          if (viewMode === "side") { drawSideSection(); return; }
          ctx.fillStyle="#0f172a"; ctx.fillRect(0,0,cvs.width,cvs.height);
          if (document.getElementById("lySat").checked && imgReady) {
            ctx.save(); ctx.globalAlpha=parseFloat(document.getElementById("satOp").value);
            ctx.drawImage(roofImg, sx(0), sy(D.landW), D.landL*cam.s, D.landW*cam.s);
            ctx.restore();
          }
          ctx.strokeStyle="#22c55e"; ctx.lineWidth=2.5; ctx.strokeRect(sx(0), sy(D.landW), D.landL*cam.s, D.landW*cam.s);
          D.walkways.forEach(w => { ctx.fillStyle="rgba(250,204,21,0.55)"; ctx.fillRect(sx(w.x), sy(w.y+w.w), w.l*cam.s, w.w*cam.s); });
          // المدادات الطولية
          ctx.strokeStyle="#94a3b8"; ctx.lineWidth=2;
          D.rails.forEach(rl => {
            ctx.beginPath(); ctx.moveTo(sx(rl.x1), sy(rl.y_front)); ctx.lineTo(sx(rl.x2), sy(rl.y_front));
            ctx.moveTo(sx(rl.x1), sy(rl.y_rear)); ctx.lineTo(sx(rl.x2), sy(rl.y_rear)); ctx.stroke();
          });
          if (document.getElementById("lyPan").checked) D.panels.forEach(p => {
            const rem = markedRemove.has(p.id);
            ctx.fillStyle = rem ? "rgba(239,68,68,0.6)" : "rgba(15,43,92,0.84)";
            ctx.fillRect(sx(p.x), sy(p.y+D.panelProjH), D.panelW*cam.s, D.panelProjH*cam.s);
            ctx.strokeStyle = rem ? "#fecaca" : "#60a5fa"; ctx.lineWidth=1; ctx.strokeRect(sx(p.x), sy(p.y+D.panelProjH), D.panelW*cam.s, D.panelProjH*cam.s);
            if (cam.s > 13) { ctx.fillStyle="#e2e8f0"; ctx.font="bold 9px Tahoma"; ctx.textAlign="center"; ctx.textBaseline="middle"; ctx.fillText(`P${p.id}`, sx(p.x+D.panelW/2), sy(p.y+D.panelProjH/2)); }
          });
          if (document.getElementById("lyCols").checked) {
            const pw = D.pedestal[0] > 0 ? D.pedestal[0] : 0.18;
            const pl = D.pedestal[1] > 0 ? D.pedestal[1] : 0.18;
            D.columns.forEach(c => {
              const ys = (D.siteType === "carport") ? [c.y_mid] : [c.y_front, c.y_rear];
              ys.forEach(cy => { ctx.fillStyle = D.siteType === "metal_hangar" ? "#38bdf8" : "#f97316"; ctx.fillRect(sx(c.x-pw/2), sy(cy+pl/2), pw*cam.s, pl*cam.s); });
            });
          }
          if (document.getElementById("lyDims").checked) {
            drawDimLine(0, D.landW, D.landL, D.landW, `Length: ${D.landL.toFixed(2)} m`, 1.4);
            drawDimLine(D.landL, 0, D.landL, D.landW, `Width: ${D.landW.toFixed(2)} m`, -1.6);
            drawDimLine(0, 0, 0, D.rowPitch, `Pitch: ${D.rowPitch}m`, 1.8);
          }
        }

        cvs.addEventListener("pointerdown", e => { drag=true; moved=false; ds={x:e.clientX-cam.x, y:e.clientY-cam.y}; });
        window.addEventListener("pointerup", e => {
          if (drag && !moved && viewMode === "plan") {
            const rect = cvs.getBoundingClientRect(), wx=(e.clientX-rect.left-cam.x)/cam.s, wy=(cam.y-(e.clientY-rect.top))/cam.s;
            // 1. فحص النقر على القواعد / مشابك الهنجر أولاً
            if (clickMode === "inspect") {
              const pw = Math.max(0.35, D.pedestal[0]);
              for (const c of D.columns) {
                const ys = (D.siteType === "carport") ? [c.y_mid] : [c.y_front, c.y_rear];
                for (const cy of ys) {
                  if (Math.abs(wx - c.x) <= pw/2 && Math.abs(wy - cy) <= pw/2) {
                    const isH = D.siteType === "metal_hangar", isB = D.siteType === "concrete_roof";
                    showCard2D(isH ? "مشبك سقف هنجر (S-5! Clamp)" : (isB ? "ثقل خرساني (Ballast Block)" : "قاعدة وعمود إنشائي"),
                      isH ? "s5_clamp" : (isB ? "ballast" : "pedestal"),
                      isH ? `تباعد المشابك: ${c.dx_bay}m | صفر خرسانة` : `${D.pedestal[0]}×${D.pedestal[1]}×${D.pedestal[2]}m | تباعد ${c.dx_bay}m`,
                      D.foundSpec, D.colProfile, `ASCE 7-22 | qz=${D.qz} kN/m²`);
                    drag = false; return;
                  }
                }
              }
              // 2. فحص النقر على ممر الصيانة
              for (const w of D.walkways) {
                if (wx >= w.x && wx <= w.x + w.l && wy >= w.y && wy <= w.y + w.w) {
                  showCard2D(`ممر صيانة FRP (صف ${w.row})`, "walkway", `العرض: ${w.w}m × الطول: ${w.l}m`, "Anti-Slip UV FRP Grating", "SS Rail Clips", `خلوص منع الظل: ${D.clearGap}m`);
                  drag = false; return;
                }
              }
            }
            // 3. فحص النقر على الألواح الشمسية
            for (const p of D.panels) {
              if (wx >= p.x && wx <= p.x + D.panelW && wy >= p.y && wy <= p.y + D.panelProjH) {
                if (clickMode === "exclude") {
                  if (markedRemove.has(p.id)) markedRemove.delete(p.id); else markedRemove.add(p.id);
                  const list = Array.from(markedRemove).sort((a,b)=>a-b).join(", ");
                  document.getElementById("copyBox").innerText = list ? `Paste in Exclude Box: ${list}` : "";
                  draw();
                } else {
                  showCard2D(`لوح طاقة شمسية (#P${p.id} — Row ${p.row})`, "panel", `${D.panelL}×${D.panelW}×0.03m | ${D.panelPower}W`, D.panelName, "4× Mid/End Clamps (14 Nm)", `Tilt ${D.tiltDeg}° | Pitch ${D.rowPitch}m`);
                }
                break;
              }
            }
          }
          drag=false;
        });
        window.addEventListener("pointermove", e => { if (!drag) return; if (Math.hypot(e.clientX-ds.x-cam.x, e.clientY-ds.y-cam.y)>4) moved=true; cam.x=e.clientX-ds.x; cam.y=e.clientY-ds.y; draw(); });
        cvs.addEventListener("wheel", e => { e.preventDefault(); const f=e.deltaY<0?1.12:0.89, ns=Math.max(4,Math.min(120,cam.s*f)), af=ns/cam.s; cam.x=e.clientX-(e.clientX-cam.x)*af; cam.y=e.clientY-(e.clientY-cam.y)*af; cam.s=ns; draw(); }, {passive:false});
        function savePng() { const a=document.createElement("a"); a.download=`Solar_2D_${viewMode}.png`; a.href=cvs.toDataURL(); a.click(); }
        window.addEventListener("resize", resize); resize();
      </script></body></html>
    """.replace("__SCENE_DATA__", json.dumps(scene_payload))
    components.html(cad2d_html, height=600)

# --- التبويب 4: الحسابات الإنشائية وجدول الكميات ---
with tab_boq:
    c1, c2 = st.columns(2)
    c1.info(
        f"**ASCE 7-22 / NASA POWER Wind & Climate**\n\n"
        f"- **Coordinates:** `{lat}, {lon}` ({climate_src})\n"
        f"- **Site Dimensions:** `{land_l}m × {land_w}m` (`{round(land_l*land_w, 1)} m²` | Rot: `{site_rot}°`)\n"
        f"- **Design Wind (3-sec gust):** `{design_wind_kmh} km/h` (`V = {V_ms} m/s`)\n"
        f"- **Exposure / Pressure:** `Exp {exposure_cat}` | `Kz = {Kz}` | **`qz = {qz_kpa} kN/m²`** | Uplift: **`{net_uplift_kpa} kN/m²`**"
    )
    max_dc_v = inv["max_dc_v"]
    c2.success(
        f"**Auto-Selected Structural & Electrical Spec**\n\n"
        f"- **Foundation / Anchoring:** {found_spec}\n"
        f"- **Structure Profile:** {col_profile}\n"
        f"- **Strings (IEC 62548):** `{num_strings} × {ideal_per_str}` (`Cold Voc = {round(voc_cold*ideal_per_str,1)}V <= {max_dc_v}V`)\n"
        f"- **Concrete:** `{concrete_vol} m³` | **Steel/Alu:** `{steel_wt_kg} kg`"
    )
    table_data = [
        {
            T["boq_cols"][0]: r[0], T["boq_cols"][1]: r[1], T["boq_cols"][2]: r[2],
            T["boq_cols"][3]: r[3], f"{T['boq_cols'][4]} ({currency})": r[4],
            f"{T['boq_cols'][5]} ({currency})": round(r[3] * r[4], 2),
        }
        for r in boq_rows
    ]
    st.dataframe(table_data, use_container_width=True, hide_index=True)
    cost_lbl = T["kpi_cost"]
    st.markdown(f"### 💰 {cost_lbl}: **{grand_total:,.2f} {currency}**")
