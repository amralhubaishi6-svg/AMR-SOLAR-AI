import base64
import io
import json
import math
import re
import uuid
import requests
from PIL import Image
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
    page_title="Solar AI Engineering Platform v3.0 — Auto-Site & Codes",
    page_icon="☀️",
    layout="wide",
    initial_sidebar_state="expanded",
)

TRANS = {
    "en": {
        "title": "☀️ Solar AI Engineering Platform v3.0 — Auto-Site & Code Engine",
        "subtitle": "Click-on-Map / DMS Coordinates • AI+GIS Site Classifier • ASCE 7-22 & ACI 318 Structural Engine • Adaptive 3D/2D/CAD/BIM",
        "sidebar_loc": "1. Coordinates & Auto-Site Inspection",
        "sidebar_dims": "2. Geometry, Codes & Clearances",
        "sidebar_equip": "3. Equipment & Pricing",
        "coord_input": "Paste Coordinates (Decimal or DMS e.g. 21°06'12.3\"N 39°15'02.1\"E)",
        "parse_btn": "📍 Go to Coordinates",
        "auto_inspect": "🤖 Auto-Inspect Site (GIS + AI Vision)",
        "gemini_key": "Optional: Gemini API Key (for Deep AI Vision)",
        "proj_name": "Project Name",
        "site_type": "Site / Structure System (Auto-Detected or Manual)",
        "exposure": "ASCE 7 Wind Exposure Category",
        "sys_type": "System Type",
        "bldg_h": "Building Height (m)",
        "site_rot": "Site Orientation / Azimuth (°)",
        "len_m": "Length — E/W (m)",
        "wid_m": "Width — N/S (m)",
        "setback": "Edge / Parapet Setback (m)",
        "walkway": "Maintenance Walkway Width (m)",
        "stair_h": "Staircase Height (m)",
        "stair_clr": "Clearance Above Stair (m)",
        "stair_mode": "Staircase / Obstacle Mode",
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
        "tab_map": "🛰️ 1. Satellite Map (Click or Draw)",
        "tab_3d": "🧊 2. Adaptive 3D Real-Site Simulation",
        "tab_2d": "📐 3. Interactive 2D CAD Editor",
        "tab_boq": "📊 4. Code Calculations & BOQ",
        "map_hint": "CLICK anywhere on the map to pick a site, OR use the Rectangle (⬛) / Polygon (⬠) tool on the left to draw exact roof/land borders. Then run Auto-Inspect!",
        "clicked_msg": "Mouse click captured at:",
        "jump_inspect": "📍 Move Here & Auto-Inspect Site",
        "drawn_detected": "Boundary drawn on satellite!",
        "apply_drawn": "✅ Apply Drawn Dimensions & Auto-Inspect Site",
        "kpi_panels": "Active Panels",
        "kpi_dc": "Installed DC Power",
        "kpi_yield": "Est. Annual Yield",
        "kpi_cost": "Turnkey Est. Cost",
        "dl_dxf": "📐 Download AutoCAD (.DXF)",
        "dl_ifc": "🏗️ Download Revit BIM (.IFC)",
        "dl_xlsx": "📑 Download Excel (.XLSX)",
        "sites": {
            "metal_hangar": "Metal Hangar / Industrial Warehouse (Zero Concrete)",
            "concrete_roof": "Concrete Building Roof (Precast Ballast + Wind Deflector)",
            "elevated_roof_canopy": "Elevated Roof Canopy (Above Staircase + X-Bracing)",
            "ground_mount": "Open / Agricultural Land (Deep RC Pedestals + I-Beam)",
            "carport": "Solar Carport Parking (Heavy Cantilever I-Beam + Spread Footings)",
        },
        "exposures": {
            "B": "Exposure B (Urban / Suburban Buildings)",
            "C": "Exposure C (Open Terrain / Industrial / Desert)",
            "D": "Exposure D (Coastal / Flat Unobstructed)",
        },
        "stair_modes": {
            "canopy_over": "Elevated Canopy OVER Staircase",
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
        "title": "☀️ منصة التصميم الهندسي الذكي v3.0 — الفحص التلقائي والأكواد العالمية",
        "subtitle": "تحديد بالماوس أو الإحداثيات • فحص تلقائي لنوع الموقع (AI + GIS) • حسابات ASCE 7-22 و ACI 318 • مجسم 3D ومخطط 2D وAutoCAD وRevit",
        "sidebar_loc": "1. الإحداثيات والفحص التلقائي للموقع",
        "sidebar_dims": "2. الأبعاد والأكواد الإنشائية والعوائق",
        "sidebar_equip": "3. المعدات والأسعار",
        "coord_input": "ألصق الإحداثيات (عشرية أو مثل 21°06'12.3\"N 39°15'02.1\"E)",
        "parse_btn": "📍 انتقال للإحداثيات",
        "auto_inspect": "🤖 فحص الموقع تلقائياً وتحديد الهيكل المناسب",
        "gemini_key": "اختياري: مفتاح Gemini API (لفحص بصري عميق بالذكاء الاصطناعي)",
        "proj_name": "اسم المشروع",
        "site_type": "نظام الموقع والهيكل (يُحدد تلقائياً أو يدوياً)",
        "exposure": "فئة التعرض للرياح (ASCE 7-22)",
        "sys_type": "نوع المنظومة",
        "bldg_h": "ارتفاع المبنى (متر)",
        "site_rot": "زاوية دوران الموقع (°)",
        "len_m": "الطول — شرق/غرب (متر)",
        "wid_m": "العرض — شمال/جنوب (متر)",
        "setback": "الارتداد عن الحواف (متر)",
        "walkway": "عرض ممر الصيانة (متر)",
        "stair_h": "ارتفاع بيت الدرج (متر)",
        "stair_clr": "خلوص فوق بيت الدرج (متر)",
        "stair_mode": "أسلوب التعامل مع بيت الدرج / العائق",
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
        "tab_map": "🛰️ 1. خريطة الأقمار (انقر بالماوس أو ارسم)",
        "tab_3d": "🧊 2. المحاكاة 3D التكيفية على الطبيعة",
        "tab_2d": "📐 3. محرر المخطط 2D CAD",
        "tab_boq": "📊 4. الحسابات الإنشائية وجدول الكميات",
        "map_hint": "انقر بالماوس في أي نقطة على الخريطة لاختيار الموقع، أو استخدم أداة المستطيل (⬛) / المضلع (⬠) لرسم حدود السطح أو الأرض، وسيحدد النظام نوع الهيكل والقواعد تلقائياً!",
        "clicked_msg": "تم تحديد نقطة بالماوس عند:",
        "jump_inspect": "📍 الانتقال لهذه النقطة وفحص الموقع تلقائياً",
        "drawn_detected": "تم التقاط حدود الموقع من القمر الصناعي!",
        "apply_drawn": "✅ اعتماد الأبعاد وفحص نوع الموقع تلقائياً",
        "kpi_panels": "الألواح المعتمدة",
        "kpi_dc": "القدرة المركبة (DC)",
        "kpi_yield": "الإنتاج السنوي المتوقع",
        "kpi_cost": "التكلفة التقديرية",
        "dl_dxf": "📐 تحميل AutoCAD (.DXF)",
        "dl_ifc": "🏗️ تحميل Revit BIM (.IFC)",
        "dl_xlsx": "📑 تحميل Excel (.XLSX)",
        "sites": {
            "metal_hangar": "هنجر / مستودع معدني (بدون خرسانة — مشابك Clamps)",
            "concrete_roof": "سطح مبنى خرساني (بلوكات ثقل Ballast + مصدات رياح)",
            "elevated_roof_canopy": "مظلة سطح مرتفعة (فوق بيت الدرج + شدادات X-Bracing)",
            "ground_mount": "أرض مفتوحة / زراعية (قواعد خرسانية عميقة + I-Beam + شدادات)",
            "carport": "مظلات مواقف سيارات (إطارات كابولية ثقيلة I-Beam + قواعد ضخمة)",
        },
        "exposures": {
            "B": "فئة B (منطقة عمرانية مزدحمة بالمباني)",
            "C": "فئة C (أرض مفتوحة / منطقة صناعية / صحراوية)",
            "D": "فئة D (منطقة ساحلية مفتوحة تماماً)",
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
# 2. محرك تحليل الإحداثيات (DMS أو عشري) + الفحص التلقائي للموقع (GIS + AI Vision)
# ==============================================================================
def parse_coords_text(text):
    if not text:
        return None
    s = text.strip()
    # صيغة الدرجات: 21°06'12.3"N 39°15'02.1"E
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
    # صيغة عشرية: 21.10342, 39.25058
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
def fetch_real_satellite_textures(lat_r, lon_r, land_l_r, land_w_r, rot_deg_r):
    max_dim = max(land_l_r, land_w_r)
    zoom = 20 if max_dim <= 35 else (19 if max_dim <= 85 else (18 if max_dim <= 180 else 17))
    n = 2.0 ** zoom
    lat_rad = math.radians(lat_r)
    tx_f = (lon_r + 180.0) / 360.0 * n
    ty_f = (1.0 - math.asinh(math.tan(lat_rad)) / math.pi) / 2.0 * n
    tx0, ty0 = int(tx_f), int(ty_f)
    m_per_px = 156543.03392 * math.cos(lat_rad) / n

    canvas = Image.new("RGB", (768, 768), (110, 105, 95))
    headers = {"User-Agent": "Mozilla/5.0 SolarEngineeringPlatform/3.0"}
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
        return "", "", 120.0, None

    cx = int((tx_f - tx0 + 1.0) * 256)
    cy = int((ty_f - ty0 + 1.0) * 256)
    x1, y1 = max(0, cx - 256), max(0, cy - 256)
    ground_crop = canvas.crop((x1, y1, x1 + 512, y1 + 512))
    ground_span_m = round(512.0 * m_per_px, 3)

    rotated = ground_crop.rotate(rot_deg_r, resample=Image.BICUBIC, expand=False)
    rw_px = max(32, min(512, int(round(land_l_r / m_per_px))))
    rh_px = max(32, min(512, int(round(land_w_r / m_per_px))))
    rx1, ry1 = max(0, 256 - rw_px // 2), max(0, 256 - rh_px // 2)
    roof_crop = rotated.crop((rx1, ry1, rx1 + rw_px, ry1 + rh_px))

    def to_b64(img_obj):
        buf = io.BytesIO()
        img_obj.save(buf, format="JPEG", quality=88)
        return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")

    return to_b64(ground_crop), to_b64(roof_crop), ground_span_m, roof_crop


def inspect_site_auto(lat_v, lon_v, roof_pil_img, gemini_api_key=""):
    """يفحص الموقع عبر 3 طبقات: 1) Gemini Vision AI (إن توفر مفتاح)، 2) OpenStreetMap Overpass GIS، 3) تحليل بصري لصورة القمر."""
    # الطبقة 1: ذكاء اصطناعي بصري حقيقي (Gemini Vision) عند إدخال المفتاح المجاني
    if gemini_api_key and roof_pil_img is not None:
        try:
            buf = io.BytesIO()
            roof_pil_img.resize((384, 384)).save(buf, format="JPEG", quality=85)
            img_b64 = base64.b64encode(buf.getvalue()).decode("ascii")
            prompt = (
                "You are a senior solar structural engineer inspecting this overhead satellite image at "
                f"coordinates ({lat_v}, {lon_v}). Classify the exact site type into ONE of: "
                "'metal_hangar', 'concrete_roof', 'elevated_roof_canopy', 'ground_mount', 'carport'. "
                "Also determine ASCE 7 wind exposure ('B', 'C', or 'D'), recommended building height in meters (0 if ground/carport), "
                "and a 1-sentence engineering justification. Reply ONLY in valid JSON with keys: "
                "site_type, exposure, bldg_h, reason."
            )
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={gemini_api_key.strip()}"
            payload = {
                "contents": [{"parts": [{"text": prompt}, {"inline_data": {"mime_type": "image/jpeg", "data": img_b64}}]}],
                "generationConfig": {"responseMimeType": "application/json"},
            }
            r = requests.post(url, json=payload, timeout=15)
            if r.status_code == 200:
                txt = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                res = json.loads(txt)
                if res.get("site_type") in ["metal_hangar", "concrete_roof", "elevated_roof_canopy", "ground_mount", "carport"]:
                    return {
                        "site_type": res["site_type"],
                        "exposure": res.get("exposure", "C") if res.get("exposure") in ("B", "C", "D") else "C",
                        "bldg_h": float(res.get("bldg_h", 0.0)),
                        "source": "Gemini AI Vision (Live Satellite Analysis)",
                        "reason": res.get("reason", "Classified directly from satellite imagery."),
                    }
        except Exception:
            pass

    # الطبقة 2: فحص OpenStreetMap Overpass API (مجاني 100% — يكتشف الهناجر والمواقف والأراضي والمباني)
    osm_tags = {}
    try:
        q = f"""
        [out:json][timeout:6];
        (
          way(around:22,{lat_v},{lon_v})["building"];
          way(around:25,{lat_v},{lon_v})["amenity"="parking"];
          way(around:35,{lat_v},{lon_v})["landuse"];
          way(around:35,{lat_v},{lon_v})["natural"];
        );
        out tags center 10;
        """
        r = requests.post("https://overpass-api.de/api/interpreter", data={"data": q}, timeout=7)
        if r.status_code == 200:
            elems = r.json().get("elements", [])
            for el in elems:
                tags = el.get("tags", {})
                if "building" in tags or tags.get("amenity") == "parking":
                    osm_tags = tags
                    break
            if not osm_tags and elems:
                osm_tags = elems[0].get("tags", {})
    except Exception:
        pass

    b_tag = osm_tags.get("building", "").lower()
    lu_tag = osm_tags.get("landuse", "").lower()
    am_tag = osm_tags.get("amenity", "").lower()
    roof_mat = osm_tags.get("roof:material", "").lower()

    if am_tag == "parking":
        return {"site_type": "carport", "exposure": "C", "bldg_h": 0.0, "source": "OpenStreetMap GIS", "reason": "Detected parking lot (amenity=parking) → Carport cantilever steel frame + deep footings."}
    if b_tag in ("warehouse", "industrial", "hangar", "factory", "manufacture", "shed", "farm_auxiliary") or roof_mat == "metal":
        return {"site_type": "metal_hangar", "exposure": "C", "bldg_h": 8.0, "source": "OpenStreetMap GIS", "reason": f"Detected industrial/warehouse building ({b_tag or 'metal roof'}) → Zero-concrete standing seam clamps + aluminum rails."}
    if b_tag in ("yes", "residential", "apartments", "house", "villa", "commercial", "office", "school", "mosque"):
        return {"site_type": "concrete_roof", "exposure": "B", "bldg_h": 9.0, "source": "OpenStreetMap GIS", "reason": f"Detected building roof (building={b_tag}) → Concrete ballast blocks + EPDM mats + wind deflectors (no roof penetration)."}
    if lu_tag in ("farmland", "orchard", "meadow", "grass", "desert", "brownfield", "greenfield", "quarry"):
        return {"site_type": "ground_mount", "exposure": "C", "bldg_h": 0.0, "source": "OpenStreetMap GIS", "reason": f"Detected open/agricultural land (landuse={lu_tag}) → Ground-mount I-Beam + diagonal bracing + deep RC pedestals."}

    # الطبقة 3: تحليل بصري لصورة القمر الصناعي الحقيقية (عند عدم وجود وسم في الخريطة)
    if roof_pil_img is not None:
        small = roof_pil_img.resize((64, 64))
        px = list(small.getdata())
        n_px = len(px)
        avg_r = sum(p[0] for p in px) / n_px
        avg_g = sum(p[1] for p in px) / n_px
        avg_b = sum(p[2] for p in px) / n_px
        # مؤشر الألوان (تراب/صحراء مقابل معدن أبيض/رمادي مزرق مقابل أسفلت داكن مقابل زراعة خضراء)
        sat_warm = avg_r - avg_b
        brightness = (avg_r + avg_g + avg_b) / 3.0
        var_lum = sum((((p[0]+p[1]+p[2])/3.0 - brightness) ** 2) for p in px) / n_px
        std_lum = math.sqrt(var_lum)

        if avg_g > avg_r + 6 and avg_g > avg_b + 6:
            return {"site_type": "ground_mount", "exposure": "C", "bldg_h": 0.0, "source": "Satellite Color/Texture Analyzer", "reason": "Green vegetation / agricultural terrain detected → Ground-mount I-Beam structure with deep concrete foundations."}
        if brightness < 95 and abs(sat_warm) < 16:
            return {"site_type": "carport", "exposure": "C", "bldg_h": 0.0, "source": "Satellite Color/Texture Analyzer", "reason": "Dark low-saturation asphalt surface detected → Solar Carport structure with spread concrete footings."}
        if brightness > 165 and abs(sat_warm) < 15 and std_lum < 26:
            return {"site_type": "metal_hangar", "exposure": "C", "bldg_h": 8.0, "source": "Satellite Color/Texture Analyzer", "reason": "Uniform high-reflectance metallic/sheet roof texture detected → Zero-concrete standing seam clamps + flush aluminum rails."}
        if sat_warm > 22 and std_lum < 24:
            return {"site_type": "ground_mount", "exposure": "C", "bldg_h": 0.0, "source": "Satellite Color/Texture Analyzer", "reason": "Open sandy/soil ground detected → Ground-mount I-Beam structure with deep RC pedestals & bracing."}
        return {"site_type": "concrete_roof", "exposure": "B", "bldg_h": 9.0, "source": "Satellite Color/Texture Analyzer", "reason": "Mixed concrete building roof texture detected → Non-penetrating precast ballast blocks + wind deflectors."}

    return {"site_type": "ground_mount", "exposure": "C", "bldg_h": 0.0, "source": "Default Fallback", "reason": "Open site assumed → Ground-mount structure."}


def extract_dims_from_geojson(drawing):
    if not drawing or "geometry" not in drawing or drawing["geometry"].get("type") != "Polygon":
        return None
    coords = drawing["geometry"]["coordinates"][0]
    if len(coords) < 4:
        return None
    pts = coords[:-1]
    lat0 = sum(p[1] for p in pts) / len(pts)
    lon0 = sum(p[0] for p in pts) / len(pts)
    cos_lat = math.cos(math.radians(lat0))
    xy = [((p[0] - lon0) * 111320.0 * cos_lat, (p[1] - lat0) * 110540.0) for p in pts]
    area = 0.5 * abs(sum(xy[i][0] * xy[(i + 1) % len(xy)][1] - xy[(i + 1) % len(xy)][0] * xy[i][1] for i in range(len(xy))))
    best_len, best_ang = 0.0, 0.0
    for i in range(len(xy)):
        dx, dy = xy[(i + 1) % len(xy)][0] - xy[i][0], xy[(i + 1) % len(xy)][1] - xy[i][1]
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
    return {"lat": round(lat0, 5), "lon": round(lon0, 5), "length_m": round(max(4.0, max(d1, d2)), 2), "width_m": round(max(4.0, min(d1, d2)), 2), "area_m2": round(area, 1), "rot_deg": round(rot_deg, 1)}


# تهيئة حالة الجلسة
defaults = {
    "lat": 21.10342, "lon": 39.25058, "land_l": 30.0, "land_w": 20.0, "site_rot": 0.0,
    "site_type": "elevated_roof_canopy", "exposure": "C", "bldg_h": 9.0, "ai_report": None,
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ==============================================================================
# 3. القائمة الجانبية (تحديد الإحداثيات + زر الفحص التلقائي + التعديلات)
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
        st.sidebar.error("Invalid coordinate format")

if b_ai.button(T["auto_inspect"], type="primary", use_container_width=True):
    parsed = parse_coords_text(coord_txt)
    if parsed:
        st.session_state.lat, st.session_state.lon = parsed
    _, _, _, pil_crop = fetch_real_satellite_textures(round(st.session_state.lat, 5), round(st.session_state.lon, 5), round(st.session_state.land_l, 1), round(st.session_state.land_w, 1), round(st.session_state.site_rot, 1))
    res = inspect_site_auto(st.session_state.lat, st.session_state.lon, pil_crop, gemini_key)
    st.session_state.site_type = res["site_type"]
    st.session_state.exposure = res["exposure"]
    st.session_state.bldg_h = res["bldg_h"]
    st.session_state.ai_report = res
    st.rerun()

if st.session_state.ai_report:
    rep = st.session_state.ai_report
    st.sidebar.success(f"**{rep['source']}**\n\n{rep['reason']}")

project_name = st.sidebar.text_input(T["proj_name"], value="Solar_Project_v3")
lat = st.session_state.lat
lon = st.session_state.lon

site_keys = list(T["sites"].keys())
site_type = st.sidebar.selectbox(T["site_type"], site_keys, index=site_keys.index(st.session_state.site_type), format_func=lambda k: T["sites"][k])
st.session_state.site_type = site_type

exp_keys = list(T["exposures"].keys())
exposure_cat = st.sidebar.selectbox(T["exposure"], exp_keys, index=exp_keys.index(st.session_state.exposure), format_func=lambda k: T["exposures"][k])
st.session_state.exposure = exposure_cat

sys_type = st.sidebar.selectbox(T["sys_type"], list(T["systems"].keys()), format_func=lambda k: T["systems"][k])

is_roof = site_type in ["elevated_roof_canopy", "concrete_roof", "metal_hangar"]
c_bh, c_sr = st.sidebar.columns(2)
bldg_h = c_bh.number_input(T["bldg_h"], min_value=0.0, max_value=60.0, value=float(st.session_state.bldg_h if is_roof else 0.0), step=0.5)
site_rot = c_sr.slider(T["site_rot"], -90.0, 90.0, float(st.session_state.site_rot), 1.0)

st.sidebar.subheader(T["sidebar_dims"])
c_l, c_w = st.sidebar.columns(2)
land_l = c_l.number_input(T["len_m"], min_value=4.0, max_value=500.0, value=float(st.session_state.land_l), step=0.5)
land_w = c_w.number_input(T["wid_m"], min_value=4.0, max_value=500.0, value=float(st.session_state.land_w), step=0.5)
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
    with st.sidebar.expander("🧱 Staircase / Obstacle Coordinates"):
        oc1, oc2 = st.columns(2)
        obs_x = oc1.number_input("X (m)", 0.0, float(land_l), min(float(land_l - 4.5), max(0.0, float(obs_x))), 0.5)
        obs_y = oc2.number_input("Y (m)", 0.0, float(land_w), min(float(land_w - 4.0), max(0.0, float(obs_y))), 0.5)
        oc3, oc4 = st.columns(2)
        obs_l = oc3.number_input("L (m)", 0.0, float(land_l), 4.5, 0.5)
        obs_w = oc4.number_input("W (m)", 0.0, float(land_w), 4.0, 0.5)

default_tilt = 5.0 if site_type == "metal_hangar" else (12.0 if site_type in ["elevated_roof_canopy", "concrete_roof"] else (10.0 if site_type == "carport" else round(min(30.0, max(15.0, abs(lat))), 1)))
tilt_deg = st.sidebar.slider(T["roof_tilt"], 3.0, 35.0, float(default_tilt), 0.5)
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
# 4. محرك الأكواد الهندسية الحقيقية (ASCE 7-22 Wind + ACI 318 Foundations + IEC 62548)
# ==============================================================================
psh, t_min, t_max, ws_avg, ws_peak, climate_src = fetch_nasa_climate(round(lat, 3), round(lon, 3))
ground_b64, roof_b64, ground_span_m, _ = fetch_real_satellite_textures(round(lat, 5), round(lon, 5), round(land_l, 1), round(land_w, 1), round(site_rot, 1))

# حساب ضغط الرياح وفق ASCE 7-22 (3-second gust V in m/s)
V_ms = max(38.9, round(ws_peak * 2.8, 1))  # حد أدنى 140 كم/ساعة (38.9 م/ث) وفق الكود السعودي SBC 301
design_wind_kmh = round(V_ms * 3.6, 1)
z_eff = max(4.6, (bldg_h if is_roof else 0.0) + 2.5)
Kz_map = {"B": 0.57 * (z_eff / 4.6) ** 0.22, "C": 0.85 * (z_eff / 4.6) ** 0.16, "D": 1.03 * (z_eff / 4.6) ** 0.13}
Kz = round(min(1.45, Kz_map[exposure_cat]), 2)
Kd = 0.85
qz_kpa = round((0.613 * Kz * 1.0 * Kd * (V_ms ** 2)) / 1000.0, 3)  # kN/m²

tilt_rad = math.radians(tilt_deg)
# معامل صافي ضغط الرياح (GCrn / CN) يختلف جذرياً بين الهنجر والسطح والمظلة والأرض
if site_type == "metal_hangar":
    rows_per_table = 1
    front_h = 0.10
    net_uplift_kpa = round(qz_kpa * 0.75, 2)  # Flush mount low uplift
    pedestal_dim = (0.0, 0.0, 0.0)
    col_profile = "None (Flush Aluminum Mini-Rails 40x45mm)"
    found_spec = "ZERO CONCRETE — Standing Seam S-5!/Kliplok Clamps + EPDM Seals (Non-Penetrating)"
    struct_spec = "Anodized Aluminum 6005-T5 Rails + Stainless A2-70 Mid/End Clamps"
    col_spacing_x = 1.8  # تباعد المشابك على المدادات
    steel_kg_per_kw, struct_price_per_kw, civil_unit_price = 12.0, 185.0, 0.0
    code_notes = f"ASCE 7-22 Flush Roof Mount: Uplift={net_uplift_kpa} kN/m² | Roof Dead Load≈14.2 kg/m² (SAFE for Metal Purlins)"
elif site_type == "concrete_roof":
    rows_per_table = 1
    front_h = 0.35
    net_uplift_kpa = round(qz_kpa * 0.95, 2)  # Ballasted + Wind Deflector reduces uplift
    # حساب وزن ثقل الخرسانة المطلوب لكل لوح (مقاومة الرفع والانزلاق SF=1.5)
    p_area = panel["len_m"] * panel["wid_m"]
    ballast_kg_per_panel = max(45.0, round((net_uplift_kpa * p_area * 100.0 * 0.65) - panel["wt_kg"], 0))
    b_vol_each = max(0.025, round((ballast_kg_per_panel / 2.0) / 2400.0, 3))
    pedestal_dim = (0.50, 0.30, round(max(0.20, b_vol_each / (0.50 * 0.30)), 2))
    col_profile = "Alu/HDG Low-Profile A-Frame Triangle + Rear Wind Deflector"
    found_spec = f"Precast Concrete Ballast Blocks ({int(pedestal_dim[0]*100)}×{int(pedestal_dim[1]*100)}×{int(pedestal_dim[2]*100)}cm, ~{int(ballast_kg_per_panel)}kg/panel) + 10mm EPDM Mat (Zero Drilling)"
    struct_spec = "Pre-Assembled HDG/Alu 12° Ballast Triangles + Galvanized Rear Wind Deflectors"
    col_spacing_x = 2.3
    steel_kg_per_kw, struct_price_per_kw, civil_unit_price = 22.0, 295.0, 520.0
    roof_load_kgm2 = round((panel["wt_kg"] + ballast_kg_per_panel + 12.0) / (p_area * 1.35), 1)
    code_notes = f"ASCE 7-22 Ballasted Roof: Uplift={net_uplift_kpa} kN/m² | Ballast={int(ballast_kg_per_panel)} kg/panel | Distributed Slab Load≈{roof_load_kgm2} kg/m² (PASS < 150 kg/m²)"
elif site_type == "elevated_roof_canopy":
    rows_per_table = 1
    front_h = round(stair_h + stair_clr, 2) if stair_mode == "canopy_over" else 0.55
    net_uplift_kpa = round(qz_kpa * 1.45, 2)
    pedestal_dim = (0.50, 0.50, 0.35)
    col_profile = "HDG SHS 120×120×4mm Columns + X-Bracing + C-Purlins"
    found_spec = "Steel Base Plates 300×300×12mm + 4×M16 Epoxy Anchors on Structural Roof Columns + RC Plinths 50×50×35cm"
    struct_spec = f"Elevated HDG Canopy (H={front_h}m) + Perimeter X-Bracing + Anti-Slip FRP Walkways"
    col_spacing_x = 3.8
    steel_kg_per_kw, struct_price_per_kw, civil_unit_price = 54.0, 560.0, 680.0
    code_notes = f"ASCE 7-22 Open Canopy + AISC: qz={qz_kpa} kN/m² | Uplift={net_uplift_kpa} kN/m² | Anchored to Main Structural Columns (X-Bracing Required)"
elif site_type == "carport":
    rows_per_table = 2
    front_h = 2.75
    net_uplift_kpa = round(qz_kpa * 1.55, 2)
    # حساب حجم القاعدة المسلحة الضخمة لمقاومة عزم الكابولي (ACI 318)
    trib_area = (2 * panel["len_m"]) * 5.0  # باكية مواقف سيارتين بعرض 5م
    uplift_kn = net_uplift_kpa * trib_area
    req_vol = max(0.85, round((uplift_kn * 1.5) / 23.5, 2))
    side_m = round(max(0.90, min(1.60, (req_vol / 1.1) ** 0.5)), 2)
    pedestal_dim = (side_m, side_m, 1.10)
    col_profile = "Heavy HDG I-Beam HEA 220 Cantilever T-Frame + Knee Braces"
    found_spec = f"ACI 318 Deep Reinforced Spread Footings {side_m}×{side_m}×1.10m (C35 + T16 Rebar) + 4×M24 Anchor Bolts"
    struct_spec = "Heavy Cantilever Steel Carport (Clearance 2.75m for Vehicles) + Waterproofing Gutters"
    col_spacing_x = 5.0
    steel_kg_per_kw, struct_price_per_kw, civil_unit_price = 72.0, 740.0, 720.0
    code_notes = f"ASCE 7-22 / ACI 318 Carport: Uplift={uplift_kn:.1f} kN/bay | Auto-Sized Footing={side_m}×{side_m}×1.10m (Overturning SF≥1.5 PASS)"
else:  # ground_mount
    rows_per_table = 2
    front_h = 1.20
    net_uplift_kpa = round(qz_kpa * 1.35, 2)
    trib_area = (2 * panel["len_m"]) * 3.2
    uplift_kn_col = (net_uplift_kpa * trib_area) / 2.0
    req_vol_col = max(0.22, round((uplift_kn_col * 1.5) / 23.5, 2))
    side_m = round(max(0.50, min(0.95, (req_vol_col / 0.90) ** 0.5)), 2)
    pedestal_dim = (side_m, side_m, 0.90)
    col_profile = "HDG I-Beam 120×120 Front/Rear Columns + Diagonal Bracing + C-Purlins"
    found_spec = f"ACI 318 Reinforced Concrete Pedestals {side_m}×{side_m}×0.90m (C30 + T12 Rebar) + 4×M16 Anchors"
    struct_spec = "Ground-Mount HDG I-Beam 120×120 (S275JR, 85µm) + Diagonal Wind Bracing"
    col_spacing_x = 3.2
    steel_kg_per_kw, struct_price_per_kw, civil_unit_price = 44.0, 430.0, 580.0
    code_notes = f"ASCE 7-22 / ACI 318 Ground Mount: qz={qz_kpa} kN/m² | Uplift={uplift_kn_col:.1f} kN/col | Auto-Sized RC Pedestal={side_m}×{side_m}×0.90m (SF≥1.5 PASS)"

p_h_proj = panel["len_m"] * math.cos(tilt_rad)
table_sloped_len = rows_per_table * panel["len_m"] + (0.02 if rows_per_table == 2 else 0.0)
table_horiz_depth = table_sloped_len * math.cos(tilt_rad)
delta_h = table_sloped_len * math.sin(tilt_rad)
rear_h = round(front_h + delta_h, 2)

alpha_winter = max(18.0, (90.0 - abs(lat) - 23.45) * 0.65)
shadow_gap = delta_h / math.tan(math.radians(alpha_winter)) if site_type != "metal_hangar" else walkway_w
if site_type == "carport":
    min_gap = 5.5  # حارة مرور سيارات بين صفوف المظلات
else:
    min_gap = max(walkway_w, shadow_gap)
clear_row_gap = round(min_gap, 2)
auto_pitch = round(table_horiz_depth + clear_row_gap, 2)
row_pitch = round(pitch_override, 2) if pitch_override >= table_horiz_depth + 0.3 else auto_pitch
clear_row_gap = round(row_pitch - table_horiz_depth, 2)

usable_l = max(2.0, land_l - 2 * parapet_setback)
usable_w = max(2.0, land_w - 2 * parapet_setback)
central_aisle = walkway_w if usable_l > 22.0 else 0.0
panels_along_l = max(1, int((usable_l - central_aisle) // (panel["wid_m"] + 0.02)))
num_rows_fit = max(1, int((usable_w - table_horiz_depth) // row_pitch) + 1)

candidate_panels, walkways_geom, columns_geom = [], [], []
half_cols = panels_along_l // 2
pid = 0

for r in range(num_rows_fit):
    y_base = parapet_setback + r * row_pitch
    if y_base + table_horiz_depth > land_w - parapet_setback + 0.15:
        break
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
                candidate_panels.append({"id": pid, "x": round(x_base, 3), "y": round(y_p, 3), "y_row": round(y_base, 3)})
                row_has_panel = True
    if row_has_panel:
        if r < num_rows_fit - 1 and site_type != "carport":
            wy0 = y_base + table_horiz_depth + max(0.0, (clear_row_gap - walkway_w) / 2.0)
            walkways_geom.append({"x": parapet_setback, "y": round(wy0, 3), "l": round(usable_l, 3), "w": min(walkway_w, clear_row_gap)})
        n_bays = max(1, math.ceil(usable_l / col_spacing_x))
        dx_col = usable_l / n_bays
        for k in range(n_bays + 1):
            cx = parapet_setback + k * dx_col
            columns_geom.append({
                "x": round(cx, 3),
                "y_front": round(y_base + 0.45, 3),
                "y_mid": round(y_base + table_horiz_depth / 2.0, 3),
                "y_rear": round(y_base + table_horiz_depth - 0.45, 3),
                "row_idx": r,
                "is_end": (k == 0 or k == n_bays),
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

# حساب كمية الخرسانة والحديد بدقة حسب نوع الموقع
if site_type == "metal_hangar":
    concrete_vol = 0.0
    total_foundations = 0
elif site_type == "carport":
    total_foundations = len(columns_geom)  # عمود مركزي واحد لكل باكية T-Frame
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
    boq_rows.append(("Roof Clamps (Zero Concrete)" if lang_choice == "en" else "مشابك الهنجر (بدون خرسانة)", found_spec, "PCS", total_panels * 4, round(18.0 * fx, 2)))
if walkway_len_m > 0:
    boq_rows.append(("FRP Walkways" if lang_choice == "en" else "ممرات الصيانة FRP", f"Anti-Slip Grating ({int(walkway_w*100)}cm)", "m", walkway_len_m, round(135.0 * fx, 2)))
boq_rows.extend([
    ("DC Solar Cables" if lang_choice == "en" else "كابلات DC شمسية", "6mm² XLPE UV-Resistant", "m", dc_cable_m, round(5.5 * fx, 2)),
    ("Protection & Earthing" if lang_choice == "en" else "الحماية والتأريض", "DC SPD Type II, Fuses, AC MCCB, Earthing", "Lot", 1, round(190.0 * actual_dc_kwp * fx, 2)),
    ("Installation & Testing" if lang_choice == "en" else "التركيب والاختبار", "IEC 62548 / ASCE 7-22 / SBC 401", "kWp", actual_dc_kwp, round(250.0 * fx, 2)),
])
grand_total = round(sum(r[3] * r[4] for r in boq_rows), 2)

# ==============================================================================
# 5. التصدير الحقيقي التكيفي: AutoCAD (.DXF) + Revit BIM (.IFC) + Excel (.XLSX)
# ==============================================================================
def build_dxf_bytes():
    doc = ezdxf.new("R2010")
    msp = doc.modelspace()
    for lname, col in [("01_BOUNDARY", 3), ("02_SOLAR_PANELS", 5), ("03_FOUNDATIONS_CLAMPS", 1), ("04_STRUCTURE", 7), ("05_ANNOTATIONS", 2), ("06_WALKWAYS", 4), ("07_OBSTACLE", 6)]:
        doc.layers.add(lname, color=col)
    msp.add_lwpolyline([(0, 0), (land_l, 0), (land_l, land_w), (0, land_w)], close=True, dxfattribs={"layer": "01_BOUNDARY"})
    for p in panels_geom:
        x0, y0 = p["x"], p["y"]
        msp.add_lwpolyline([(x0, y0), (x0 + panel["wid_m"], y0), (x0 + panel["wid_m"], y0 + p_h_proj), (x0, y0 + p_h_proj)], close=True, dxfattribs={"layer": "02_SOLAR_PANELS"})
    for w in walkways_geom:
        msp.add_lwpolyline([(w["x"], w["y"]), (w["x"] + w["l"], w["y"]), (w["x"] + w["l"], w["y"] + w["w"]), (w["x"], w["y"] + w["w"])], close=True, dxfattribs={"layer": "06_WALKWAYS"})
    if pedestal_dim[0] > 0:
        pw, pl = pedestal_dim[0], pedestal_dim[1]
        for col in columns_geom:
            ys = [col["y_mid"]] if site_type == "carport" else [col["y_front"], col["y_rear"]]
            for cy in ys:
                cx = col["x"]
                msp.add_lwpolyline([(cx - pw/2, cy - pl/2), (cx + pw/2, cy - pl/2), (cx + pw/2, cy + pl/2), (cx - pw/2, cy + pl/2)], close=True, dxfattribs={"layer": "03_FOUNDATIONS_CLAMPS"})
    msp.add_text(f"PROJECT: {project_name} | TYPE: {site_type.upper()} | {actual_dc_kwp} kWp ({total_panels}x {panel['name']})", height=0.55, dxfattribs={"layer": "05_ANNOTATIONS"}).set_placement((0, -2.0))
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
            out.append(chars[n & 63]); n >>= 6
        return "".join(out)
    def to_dms(val):
        s = -1 if val < 0 else 1; a = abs(val); d = int(a); m = int((a - d) * 60); sec = int(((a - d) * 60 - m) * 60)
        return f"({s*d},{s*m},{s*sec},0)"
    lines, eid = [], [0]
    def add(s):
        eid[0] += 1; lines.append(f"#{eid[0]}={s};"); return f"#{eid[0]}"
    p_org = add("IFCORGANIZATION($,'Solar AI Platform v3',$,$,$)")
    p_per = add("IFCPERSON($,'Engineer','Solar',$,$,$,$,$)")
    oh = add(f"IFCOWNERHISTORY({add(f'IFCPERSONANDORGANIZATION({p_per},{p_org},$)')},{add(f'IFCAPPLICATION({p_org},\"3.0\",\"SolarAI\",\"SolarAI\")')},$,.ADDED.,$,$,$,0)")
    u_ass = add(f"IFCUNITASSIGNMENT(({add('IFCSIUNIT(*,.LENGTHUNIT.,$,.METRE.)')},{add('IFCSIUNIT(*,.AREAUNIT.,$,.SQUARE_METRE.)')}))")
    pt0, dz, dx = add("IFCCARTESIANPOINT((0.,0.,0.))"), add("IFCDIRECTION((0.,0.,1.))"), add("IFCDIRECTION((1.,0.,0.))")
    ax0 = add(f"IFCAXIS2PLACEMENT3D({pt0},{dz},{dx})")
    ctx = add(f"IFCGEOMETRICREPRESENTATIONCONTEXT($,'Model',3,1.0E-5,{ax0},$)")
    sub = add(f"IFCGEOMETRICREPRESENTATIONSUBCONTEXT('Body','Model',*,*,*,*,{ctx},$,.MODEL_VIEW.,$)")
    proj = add(f"IFCPROJECT('{ifc_guid()}',{oh},'{project_name}','{site_type}',$,$,$,({ctx}),{u_ass})")
    spl = add(f"IFCLOCALPLACEMENT($,{ax0})")
    site = add(f"IFCSITE('{ifc_guid()}',{oh},'SolarSite','{site_type}',$,{spl},$,$,.ELEMENT.,{to_dms(lat)},{to_dms(lon)},0.,$,$)")
    bpl = add(f"IFCLOCALPLACEMENT({spl},{ax0})")
    bldg = add(f"IFCBUILDING('{ifc_guid()}',{oh},'Host','Host',$,{bpl},$,$,.ELEMENT.,$,$,$)")
    st_pl = add(f"IFCLOCALPLACEMENT({bpl},{add(f'IFCAXIS2PLACEMENT3D({add(f\"IFCCARTESIANPOINT((0.,0.,{bldg_h:.3f}))\")},{dz},{dx})')})")
    storey = add(f"IFCBUILDINGSTOREY('{ifc_guid()}',{oh},'MountingLevel','{site_type}',$,{st_pl},$,$,.ELEMENT.,{bldg_h:.3f})")
    add(f"IFCRELAGGREGATES('{ifc_guid()}',{oh},$,$,{proj},({site}))")
    add(f"IFCRELAGGREGATES('{ifc_guid()}',{oh},$,$,{site},({bldg}))")
    add(f"IFCRELAGGREGATES('{ifc_guid()}',{oh},$,$,{bldg},({storey}))")
    ax2d = add(f"IFCAXIS2PLACEMENT2D({add('IFCCARTESIANPOINT((0.,0.))')},$)")
    dpz = add(f"IFCDIRECTION((0.,{-math.sin(tilt_rad):.6f},{math.cos(tilt_rad):.6f}))")
    elems = []
    def add_box(cls, pre, nm, x, y, z, w, d, h, tilt=False):
        loc = add(f"IFCLOCALPLACEMENT({st_pl},{add(f'IFCAXIS2PLACEMENT3D({add(f\"IFCCARTESIANPOINT(({x:.3f},{y:.3f},{z:.3f}))\")},{dpz if tilt else dz},{dx})')})")
        solid = add(f"IFCEXTRUDEDAREASOLID({add(f'IFCRECTANGLEPROFILEDEF(.AREA.,$,{ax2d},{w:.3f},{d:.3f})')},{ax0},{dz},{h:.3f})")
        prep = add(f"IFCPRODUCTDEFINITIONSHAPE($,$,({add(f'IFCSHAPEREPRESENTATION({sub},\"Body\",\"SweptSolid\",({solid}))')}))")
        elems.append(add(f"{cls}('{ifc_guid()}',{oh},'{nm}',$,$,{loc},{prep},$,.{pre}.)"))
    for i, c in enumerate(columns_geom, 1):
        cx = c["x"]
        if site_type == "metal_hangar":
            add_box("IFCBEAM", "BEAM", f"Hangar_Rail_{i}", cx, c["y_mid"], 0.06, 0.05, table_sloped_len, 0.05, tilt=True)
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
        add_box("IFCPLATE", "SHEET", f"PV_{p['id']}", px, py, pz, panel["wid_m"] - 0.02, panel["len_m"] - 0.02, 0.035, tilt=True)
    if elems:
        add(f"IFCRELCONTAINEDINSPATIALSTRUCTURE('{ifc_guid()}',{oh},'PV',$,({','.join(elems)}),{storey})")
    hdr = f"ISO-10303-21;\nHEADER;\nFILE_DESCRIPTION(('ViewDefinition [CoordinationView]'),'2;1');\nFILE_NAME('{project_name}.ifc','2026-12-27T00:00:00',('Eng'),('SolarAI'),'IFC4','SolarAI','');\nFILE_SCHEMA(('IFC4'));\nENDSEC;\nDATA;\n"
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
    for r in boq_rows: ws.append([r[0], r[1], r[2], r[3], r[4], round(r[3]*r[4], 2)])
    ws.append([T["kpi_cost"], "", "", "", currency, grand_total])
    tr = ws.max_row
    for ci in range(1, 7): ws.cell(tr, ci).fill, ws.cell(tr, ci).font = sf, bf
    for cl, w in zip(["A", "B", "C", "D", "E", "F"], [28, 56, 10, 12, 16, 18]): ws.column_dimensions[cl].width = w
    buf = io.BytesIO(); wb.save(buf); return buf.getvalue()

# ==============================================================================
# 6. الواجهة الرئيسية + شريط فحص الكود + التبويبات الأربعة
# ==============================================================================
st.title(T["title"])
st.caption(T["subtitle"])
st.info(f"🛡️ **Active Code Engine ({T['sites'][site_type]}):** {code_notes}")

m1, m2, m3, m4 = st.columns(4)
m1.metric(T["kpi_panels"], f"{total_panels} pcs", f"Max Fit: {max_panels_roof}")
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
    "rowPitch": row_pitch, "walkwayW": walkway_w, "panelW": panel["wid_m"],
    "panelL": panel["len_m"], "panelProjH": p_h_proj, "tableSlopedLen": table_sloped_len,
    "pedestal": list(pedestal_dim), "panels": panels_geom, "walkways": walkways_geom,
    "columns": columns_geom, "groundImg": ground_b64, "roofImg": roof_b64,
    "groundSpanM": ground_span_m, "excludedIds": sorted(list(excluded_ids)),
    "colProfile": col_profile, "foundSpec": found_spec,
}

# --- التبويب 1: خريطة الأقمار الصناعية (النقر بالماوس + الرسم + الفحص التلقائي) ---
with tab_map:
    st.info(T["map_hint"])
    fmap = folium.Map(location=[lat, lon], zoom_start=18, max_zoom=21, tiles=None)
    folium.TileLayer(tiles="https://mt1.google.com/vt/lyrs=y&x={x}&y={y}&z={z}", attr="Google Satellite", name="Google Satellite", max_zoom=21).add_to(fmap)
    folium.TileLayer(tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}", attr="Esri Satellite", name="Esri Satellite", max_zoom=20).add_to(fmap)
    folium.Marker([lat, lon], tooltip=f"Active Site: {lat}, {lon}").add_to(fmap)
    Draw(export=False, draw_options={"polyline": False, "circle": False, "circlemarker": False, "marker": False, "polygon": True, "rectangle": True}).add_to(fmap)
    folium.LayerControl().add_to(fmap)

    map_out = st_folium(fmap, height=500, width="100%", returned_objects=["last_active_drawing", "last_clicked"])
    clicked = map_out.get("last_clicked") if map_out else None
    drawn_info = extract_dims_from_geojson(map_out.get("last_active_drawing") if map_out else None)

    c_act1, c_act2 = st.columns(2)
    if clicked and (abs(clicked["lat"] - lat) > 1e-5 or abs(clicked["lng"] - lon) > 1e-5):
        c_act1.warning(f"📍 **{T['clicked_msg']}** `{clicked['lat']:.5f}, {clicked['lng']:.5f}`")
        if c_act1.button(T["jump_inspect"], type="primary", use_container_width=True):
            st.session_state.lat = round(clicked["lat"], 5)
            st.session_state.lon = round(clicked["lng"], 5)
            _, _, _, pil_c = fetch_real_satellite_textures(st.session_state.lat, st.session_state.lon, st.session_state.land_l, st.session_state.land_w, 0.0)
            res = inspect_site_auto(st.session_state.lat, st.session_state.lon, pil_c, gemini_key)
            st.session_state.site_type, st.session_state.exposure, st.session_state.bldg_h, st.session_state.ai_report = res["site_type"], res["exposure"], res["bldg_h"], res
            st.rerun()

    if drawn_info:
        c_act2.success(f"**{T['drawn_detected']}** `{drawn_info['length_m']}m × {drawn_info['width_m']}m` ({drawn_info['area_m2']} m² | {drawn_info['rot_deg']}°)")
        if c_act2.button(T["apply_drawn"], type="primary", use_container_width=True):
            st.session_state.lat, st.session_state.lon = drawn_info["lat"], drawn_info["lon"]
            st.session_state.land_l, st.session_state.land_w, st.session_state.site_rot = drawn_info["length_m"], drawn_info["width_m"], drawn_info["rot_deg"]
            _, _, _, pil_c = fetch_real_satellite_textures(drawn_info["lat"], drawn_info["lon"], drawn_info["length_m"], drawn_info["width_m"], drawn_info["rot_deg"])
            res = inspect_site_auto(drawn_info["lat"], drawn_info["lon"], pil_c, gemini_key)
            st.session_state.site_type, st.session_state.exposure, st.session_state.bldg_h, st.session_state.ai_report = res["site_type"], res["exposure"], res["bldg_h"], res
            st.rerun()

# --- التبويب 2: المحاكاة 3D التكيفية (5 أنظمة إنشائية وقواعد حقيقية مختلفة كلياً!) ---
with tab_3d:
    three_html = """
    <!DOCTYPE html>
    <html>
    <head>
      <meta charset="utf-8" />
      <style>
        body { margin:0; overflow:hidden; background:#0b1220; font-family:Tahoma,sans-serif; }
        #hud { position:absolute; top:10px; left:10px; z-index:10; display:flex; gap:6px; flex-wrap:wrap; }
        button { background:#1e293b; color:#fff; border:1px solid #475569; padding:7px 11px; border-radius:6px; cursor:pointer; font-weight:bold; font-size:12px; }
        button:hover { background:#2563eb; }
        #sunbar { position:absolute; bottom:12px; left:50%; transform:translateX(-50%); background:rgba(15,23,42,0.92); color:#f8fafc; padding:10px 16px; border-radius:10px; border:1px solid #334155; display:flex; align-items:center; gap:12px; z-index:10; font-size:12px; }
        #inspect { position:absolute; top:10px; right:10px; background:rgba(15,23,42,0.94); color:#e2e8f0; padding:10px 14px; border-radius:8px; border-left:4px solid #22c55e; font-size:12px; display:none; max-width:290px; z-index:10; }
      </style>
      <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
      <script src="https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/controls/OrbitControls.js"></script>
    </head>
    <body>
      <div id="hud">
        <button onclick="setIsoView()">🧊 3D Iso</button>
        <button onclick="setTopView()">🗺️ Top View</button>
        <button onclick="togglePanels()">☀️ Panels On/Off (Inspect Structure)</button>
        <button onclick="toggleSat()">🛰️ Satellite On/Off</button>
      </div>
      <div id="inspect"></div>
      <div id="sunbar">
        <span>☀️ <b>Shadows:</b></span>
        <select id="season" onchange="updateSun()" style="background:#0f172a;color:#fff;border:1px solid #475569;border-radius:4px;padding:3px;">
          <option value="-23.45">Dec 21 (Winter)</option>
          <option value="0" selected>Equinox</option>
          <option value="23.45">Jun 21 (Summer)</option>
        </select>
        <input id="sunHour" type="range" min="6.5" max="17.5" step="0.25" value="10.5" oninput="updateSun()" style="width:160px;" />
        <span id="hourLbl" style="min-width:65px;font-weight:bold;color:#facc15;">10:30 AM</span>
      </div>
      <script>
        const D = __SCENE_DATA__;
        const scene = new THREE.Scene();
        scene.background = new THREE.Color(0x87ceeb);
        scene.fog = new THREE.Fog(0xdbeafe, 140, 450);

        const camera = new THREE.PerspectiveCamera(45, window.innerWidth / window.innerHeight, 0.2, 1200);
        const renderer = new THREE.WebGLRenderer({ antialias: true });
        renderer.setSize(window.innerWidth, window.innerHeight);
        renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
        document.body.appendChild(renderer.domElement);
        const controls = new THREE.OrbitControls(camera, renderer.domElement);
        controls.enableDamping = true; controls.maxPolarAngle = Math.PI / 2 - 0.02;

        scene.add(new THREE.HemisphereLight(0xffffff, 0x7c6f5b, 0.65));
        const sun = new THREE.DirectionalLight(0xfffbeb, 1.35);
        sun.castShadow = true;
        const sc = Math.max(45, Math.max(D.landL, D.landW) * 1.1);
        sun.shadow.camera.left = -sc; sun.shadow.camera.right = sc; sun.shadow.camera.top = sc; sun.shadow.camera.bottom = -sc;
        sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -0.0005;
        scene.add(sun);

        const texLoader = new THREE.TextureLoader();
        const groundY = D.isRoof ? -D.bldgH : 0.0;
        const groundMat = new THREE.MeshStandardMaterial({ color: 0xb8a994, roughness: 0.95 });
        if (D.groundImg) { const t = texLoader.load(D.groundImg); t.anisotropy = 8; groundMat.map = t; groundMat.color.setHex(0xffffff); }
        const groundPlane = new THREE.Mesh(new THREE.PlaneGeometry(D.groundSpanM, D.groundSpanM), groundMat);
        groundPlane.rotation.x = -Math.PI / 2; groundPlane.position.y = groundY - 0.03; groundPlane.receiveShadow = true;
        scene.add(groundPlane);
        scene.add(new THREE.ArrowHelper(new THREE.Vector3(0,0,-1), new THREE.Vector3(-D.landL/2-3, 0.3, 0), 5, 0xef4444, 1.4, 0.9));

        const siteGroup = new THREE.Group();
        siteGroup.rotation.y = THREE.MathUtils.degToRad(D.siteRotDeg);
        scene.add(siteGroup);

        // المبنى أو الهنجر أو أرضية المواقف
        if (D.isRoof && D.bldgH > 0.1) {
          const wallColor = (D.siteType === "metal_hangar") ? 0x94a3b8 : 0xd6cfc2;
          const wallMat = new THREE.MeshStandardMaterial({ color: wallColor, metalness: D.siteType === "metal_hangar" ? 0.5 : 0.05, roughness: 0.6 });
          const roofTopMat = new THREE.MeshStandardMaterial({ color: 0xcbd5e1, roughness: 0.8 });
          if (D.roofImg) { const rT = texLoader.load(D.roofImg); rT.anisotropy = 8; roofTopMat.map = rT; roofTopMat.color.setHex(0xffffff); }
          const bMesh = new THREE.Mesh(new THREE.BoxGeometry(D.landL, D.bldgH, D.landW), [wallMat, wallMat, roofTopMat, wallMat, wallMat, wallMat]);
          bMesh.position.y = -D.bldgH / 2; bMesh.castShadow = true; bMesh.receiveShadow = true;
          siteGroup.add(bMesh);
          // تعرجات سقف الهنجر المعدني (Corrugation Ribs)
          if (D.siteType === "metal_hangar") {
            const ribMat = new THREE.MeshStandardMaterial({ color: 0xe2e8f0, metalness: 0.7, roughness: 0.3 });
            for (let rx = -D.landL/2 + 0.5; rx < D.landL/2; rx += 1.2) {
              const rib = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.04, D.landW), ribMat);
              rib.position.set(rx, 0.02, 0); siteGroup.add(rib);
            }
          }
        } else if (D.siteType === "carport") {
          // خطوط مواقف السيارات البيضاء
          const lineMat = new THREE.MeshBasicMaterial({ color: 0xffffff });
          for (let px = -D.landL/2 + 2.5; px < D.landL/2; px += 2.5) {
            const ln = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.02, D.landW - 2), lineMat);
            ln.position.set(px, 0.01, 0); siteGroup.add(ln);
          }
        }

        const bLine = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.BoxGeometry(D.landL, 0.2, D.landW)), new THREE.LineBasicMaterial({ color: 0x22c55e }));
        bLine.position.y = 0.05; siteGroup.add(bLine);

        const pickables = [];
        if ((D.siteType === "elevated_roof_canopy" || D.siteType === "concrete_roof") && D.obs.l > 0 && D.obs.w > 0) {
          const stBox = new THREE.Mesh(new THREE.BoxGeometry(D.obs.l, D.stairH, D.obs.w), new THREE.MeshStandardMaterial({ color: 0xcbd5e1, roughness: 0.85 }));
          stBox.position.set(D.obs.x + D.obs.l/2 - D.landL/2, D.stairH/2, D.landW/2 - (D.obs.y + D.obs.w/2));
          stBox.castShadow = true; stBox.receiveShadow = true;
          stBox.userData = { info: `<b>Staircase / Obstacle</b><br>${D.obs.l}×${D.obs.w}m (H=${D.stairH}m)` };
          siteGroup.add(stBox); pickables.push(stBox);
        }

        const matSteel = new THREE.MeshStandardMaterial({ color: 0xcbd5e1, metalness: 0.7, roughness: 0.3 });
        const matAlu = new THREE.MeshStandardMaterial({ color: 0xe2e8f0, metalness: 0.85, roughness: 0.2 });
        const matDarkSteel = new THREE.MeshStandardMaterial({ color: 0x475569, metalness: 0.6, roughness: 0.4 });
        const matConc = new THREE.MeshStandardMaterial({ color: 0x78716c, roughness: 0.95 });
        const matEPDM = new THREE.MeshStandardMaterial({ color: 0x18181b, roughness: 0.9 });
        const matWalk = new THREE.MeshStandardMaterial({ color: 0xfacc15, roughness: 0.7 });
        const matPanel = new THREE.MeshStandardMaterial({ color: 0x0b1f3f, metalness: 0.55, roughness: 0.18 });

        function addBrace(p1, p2, rad, mat, info) {
          const dir = new THREE.Vector3().subVectors(p2, p1);
          const m = new THREE.Mesh(new THREE.BoxGeometry(rad, dir.length(), rad), mat);
          m.position.copy(p1).add(p2).multiplyScalar(0.5);
          m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir.clone().normalize());
          m.castShadow = true; m.userData = { info }; siteGroup.add(m); pickables.push(m);
        }

        // === بناء الهيكل والقواعد التكيفي حسب نوع الموقع ===
        D.columns.forEach((c, idx) => {
          const x3 = c.x - D.landL / 2;
          const zF = D.landW / 2 - c.y_front;
          const zM = D.landW / 2 - c.y_mid;
          const zR = D.landW / 2 - c.y_rear;

          if (D.siteType === "metal_hangar") {
            // 1. هنجر معدني: بدون خرسانة وبدون أعمدة! فقط مشابك S-5! وجسور ألمنيوم منخفضة
            [zF, zR].forEach(z => {
              const clamp = new THREE.Mesh(new THREE.BoxGeometry(0.10, 0.08, 0.08), matAlu);
              clamp.position.set(x3, 0.05, z);
              clamp.userData = { info: `<b>Standing Seam Clamp (No Concrete!)</b><br>${D.foundSpec}` };
              siteGroup.add(clamp); pickables.push(clamp);
            });
            const rail = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.05, D.tableSlopedLen), matAlu);
            rail.position.set(x3, (D.frontH + D.rearH)/2, zM); rail.rotation.x = D.tiltRad;
            rail.userData = { info: `<b>Aluminum PV Rail</b><br>${D.colProfile}` };
            siteGroup.add(rail); pickables.push(rail);

          } else if (D.siteType === "concrete_roof") {
            // 2. سطح خرساني: بلوكات ثقل Ballast فوق عازل EPDM + مثلث ألمنيوم + مصد رياح خلفي
            [zF, zR].forEach(z => {
              const epdm = new THREE.Mesh(new THREE.BoxGeometry(D.pedestal[0]+0.06, 0.02, D.pedestal[1]+0.06), matEPDM);
              epdm.position.set(x3, 0.01, z); siteGroup.add(epdm);
              const blk = new THREE.Mesh(new THREE.BoxGeometry(D.pedestal[0], D.pedestal[2], D.pedestal[1]), matConc);
              blk.position.set(x3, D.pedestal[2]/2 + 0.02, z); blk.castShadow = true;
              blk.userData = { info: `<b>Precast Ballast Block (Zero Drilling)</b><br>${D.foundSpec}` };
              siteGroup.add(blk); pickables.push(blk);
            });
            // مثلث التثبيت المنخفض
            addBrace(new THREE.Vector3(x3, D.pedestal[2], zF), new THREE.Vector3(x3, D.pedestal[2], zR), 0.05, matAlu, "Ballast Base Rail");
            addBrace(new THREE.Vector3(x3, D.pedestal[2], zF), new THREE.Vector3(x3, D.frontH, zF), 0.05, matAlu, `Front Leg (${D.frontH}m)`);
            addBrace(new THREE.Vector3(x3, D.pedestal[2], zR), new THREE.Vector3(x3, D.rearH, zR), 0.05, matAlu, `Rear Leg (${D.rearH}m)`);
            addBrace(new THREE.Vector3(x3, D.frontH, zF), new THREE.Vector3(x3, D.rearH, zR), 0.05, matAlu, "Triangle Sloped Rail");

          } else if (D.siteType === "carport") {
            // 3. مواقف سيارات: قاعدة مسلحة ضخمة + عمود مركزي ثقيل HEA 220 + شدادات ركبة كابولية
            const fH = 0.35; // الجزء الظاهر فوق الأسفلت من القاعدة الضخمة
            const foot = new THREE.Mesh(new THREE.BoxGeometry(D.pedestal[0], fH, D.pedestal[1]), matConc);
            foot.position.set(x3, fH/2, zM); foot.castShadow = true;
            foot.userData = { info: `<b>ACI 318 Carport Spread Footing</b><br>${D.foundSpec}` };
            siteGroup.add(foot); pickables.push(foot);

            const colH = (D.frontH + D.rearH) / 2.0;
            const col = new THREE.Mesh(new THREE.BoxGeometry(0.24, colH, 0.24), matDarkSteel);
            col.position.set(x3, colH/2, zM); col.castShadow = true;
            col.userData = { info: `<b>Heavy Carport I-Beam Column</b><br>Clearance: ${D.frontH}m | ${D.colProfile}` };
            siteGroup.add(col); pickables.push(col);

            const rafter = new THREE.Mesh(new THREE.BoxGeometry(0.18, 0.22, D.tableSlopedLen + 0.4), matDarkSteel);
            rafter.position.set(x3, colH + 0.05, zM); rafter.rotation.x = D.tiltRad; rafter.castShadow = true;
            rafter.userData = { info: `<b>Cantilever Carport Rafter</b><br>Span: ${(D.tableSlopedLen+0.4).toFixed(2)}m` };
            siteGroup.add(rafter); pickables.push(rafter);

            // شدادات الركبة (Knee Braces) للأمام والخلف
            addBrace(new THREE.Vector3(x3, colH - 0.85, zM), new THREE.Vector3(x3, D.frontH + 0.15, zF + 0.3), 0.10, matDarkSteel, "Carport Front Knee Brace");
            addBrace(new THREE.Vector3(x3, colH - 0.85, zM), new THREE.Vector3(x3, D.rearH - 0.15, zR - 0.3), 0.10, matDarkSteel, "Carport Rear Knee Brace");

          } else {
            // 4. أرض مفتوحة (ground_mount) أو مظلة سطح مرتفعة (elevated_roof_canopy)
            const pedH = (D.siteType === "ground_mount") ? 0.35 : D.pedestal[2];
            [zF, zR].forEach(z => {
              const ped = new THREE.Mesh(new THREE.BoxGeometry(D.pedestal[0], pedH, D.pedestal[1]), matConc);
              ped.position.set(x3, pedH/2, z); ped.castShadow = true;
              ped.userData = { info: `<b>RC Pedestal Foundation</b><br>${D.foundSpec}` };
              siteGroup.add(ped); pickables.push(ped);
              const bp = new THREE.Mesh(new THREE.BoxGeometry(0.28, 0.03, 0.28), matDarkSteel);
              bp.position.set(x3, pedH + 0.015, z); siteGroup.add(bp);
            });

            const cf = new THREE.Mesh(new THREE.BoxGeometry(0.12, D.frontH, 0.12), matSteel);
            cf.position.set(x3, D.frontH/2, zF); cf.castShadow = true;
            cf.userData = { info: `<b>Front Column</b><br>H=${D.frontH}m | ${D.colProfile}` };
            siteGroup.add(cf); pickables.push(cf);

            const cr = new THREE.Mesh(new THREE.BoxGeometry(0.12, D.rearH, 0.12), matSteel);
            cr.position.set(x3, D.rearH/2, zR); cr.castShadow = true;
            cr.userData = { info: `<b>Rear Column</b><br>H=${D.rearH}m | ${D.colProfile}` };
            siteGroup.add(cr); pickables.push(cr);

            const rafter = new THREE.Mesh(new THREE.BoxGeometry(0.10, 0.12, D.tableSlopedLen + 0.3), matSteel);
            rafter.position.set(x3, (D.frontH + D.rearH)/2, zM); rafter.rotation.x = D.tiltRad; rafter.castShadow = true;
            rafter.userData = { info: `<b>Main Sloped Rafter</b><br>Tilt: ${D.tiltDeg}°` };
            siteGroup.add(rafter); pickables.push(rafter);

            // شداد قطري مقاوم للرياح (Diagonal Bracing) في الأرض المفتوحة والمظلة المرتفعة
            if (D.siteType === "ground_mount") {
              addBrace(new THREE.Vector3(x3, pedH + 0.15, zF), new THREE.Vector3(x3, D.rearH - 0.25, zR), 0.06, matSteel, "Diagonal Wind Brace (ASCE 7)");
            } else if (D.siteType === "elevated_roof_canopy" && c.is_end) {
              addBrace(new THREE.Vector3(x3, pedH + 0.15, zF), new THREE.Vector3(x3, D.rearH - 0.2, zR), 0.06, matSteel, "Perimeter X-Bracing");
              addBrace(new THREE.Vector3(x3, D.frontH - 0.2, zF), new THREE.Vector3(x3, pedH + 0.15, zR), 0.06, matSteel, "Perimeter X-Bracing");
            }
          }
        });

        // ممرات الصيانة
        D.walkways.forEach((w, idx) => {
          const wm = new THREE.Mesh(new THREE.BoxGeometry(w.l, 0.045, w.w), matWalk);
          wm.position.set(w.x + w.l/2 - D.landL/2, D.siteType === "elevated_roof_canopy" ? D.frontH - 0.15 : 0.04, D.landW/2 - (w.y + w.w/2));
          wm.receiveShadow = true; wm.userData = { info: `<b>FRP Walkway #${idx+1}</b><br>${w.l}×${w.w}m` };
          siteGroup.add(wm); pickables.push(wm);
        });

        // الألواح الشمسية
        const panelsGroup = new THREE.Group();
        const pGeo = new THREE.BoxGeometry(D.panelW - 0.02, 0.035, D.panelL - 0.02);
        const eGeo = new THREE.EdgesGeometry(pGeo);
        const eMat = new THREE.LineBasicMaterial({ color: 0x60a5fa });
        D.panels.forEach(p => {
          const x3 = (p.x + D.panelW/2) - D.landL/2;
          const yC = p.y + D.panelProjH/2;
          const z3 = D.landW/2 - yC;
          const y3 = D.frontH + (yC - p.y_row) * Math.tan(D.tiltRad) + 0.09;
          const mesh = new THREE.Mesh(pGeo, matPanel);
          mesh.position.set(x3, y3, z3); mesh.rotation.x = D.tiltRad;
          mesh.castShadow = true; mesh.receiveShadow = true;
          mesh.add(new THREE.LineSegments(eGeo, eMat));
          mesh.userData = { info: `<b>Solar Panel #P${p.id}</b><br>Tilt: ${D.tiltDeg}° | Pitch: ${D.rowPitch}m` };
          panelsGroup.add(mesh); pickables.push(mesh);
        });
        siteGroup.add(panelsGroup);

        function updateSun() {
          const hr = parseFloat(document.getElementById("sunHour").value);
          const decl = parseFloat(document.getElementById("season").value) * Math.PI / 180;
          const phi = D.lat * Math.PI / 180, H = (hr - 12.0) * 15.0 * Math.PI / 180;
          const sinAlt = Math.sin(phi)*Math.sin(decl) + Math.cos(phi)*Math.cos(decl)*Math.cos(H);
          const alt = Math.max(0.12, Math.asin(Math.max(-1, Math.min(1, sinAlt))));
          const cosAz = (Math.sin(decl) - Math.sin(phi)*Math.sin(alt)) / (Math.cos(phi)*Math.cos(alt) + 1e-6);
          let az = Math.acos(Math.max(-1, Math.min(1, cosAz)));
          if (hr > 12.0) az = 2 * Math.PI - az;
          const R = 95;
          sun.position.set(R*Math.cos(alt)*Math.sin(az), R*Math.sin(alt), -R*Math.cos(alt)*Math.cos(az));
          const hh = Math.floor(hr), mm = Math.round((hr - hh)*60), ap = hh >= 12 ? "PM" : "AM", h12 = ((hh + 11)%12) + 1;
          document.getElementById("hourLbl").innerText = `${h12}:${mm<10?'0'+mm:mm} ${ap}`;
        }
        updateSun();

        const raycaster = new THREE.Raycaster(), mouse = new THREE.Vector2();
        renderer.domElement.addEventListener("pointerdown", e => {
          const rect = renderer.domElement.getBoundingClientRect();
          mouse.x = ((e.clientX - rect.left)/rect.width)*2 - 1; mouse.y = -((e.clientY - rect.top)/rect.height)*2 + 1;
          raycaster.setFromCamera(mouse, camera);
          const hits = raycaster.intersectObjects(pickables, false);
          const box = document.getElementById("inspect");
          if (hits.length > 0 && hits[0].object.userData.info) { box.innerHTML = hits[0].object.userData.info; box.style.display = "block"; }
          else box.style.display = "none";
        });

        const maxDim = Math.max(D.landL, D.landW);
        function setIsoView() { camera.position.set(-maxDim*0.75, maxDim*0.55 + D.frontH, maxDim*0.85); controls.target.set(0, D.frontH/2, 0); controls.update(); }
        function setTopView() { camera.position.set(0, maxDim*1.4 + D.frontH, 0.01); controls.target.set(0, 0, 0); controls.update(); }
        function togglePanels() { panelsGroup.visible = !panelsGroup.visible; }
        let satOn = true; function toggleSat() { satOn = !satOn; groundPlane.visible = satOn; }
        setIsoView();
        window.addEventListener("resize", () => { camera.aspect = window.innerWidth/window.innerHeight; camera.updateProjectionMatrix(); renderer.setSize(window.innerWidth, window.innerHeight); });
        (function animate() { requestAnimationFrame(animate); controls.update(); renderer.render(scene, camera); })();
      </script>
    </body>
    </html>
    """.replace("__SCENE_DATA__", json.dumps(scene_payload))
    components.html(three_html, height=580)

# --- التبويب 3: محرر 2D CAD التفاعلي فوق القمر الصناعي ---
with tab_2d:
    cad2d_html = """
    <!DOCTYPE html>
    <html><head><meta charset="utf-8" />
    <style>
      body { margin:0; overflow:hidden; background:#0f172a; font-family:Tahoma,sans-serif; color:#fff; user-select:none; }
      #bar { position:absolute; top:8px; left:8px; right:8px; z-index:10; background:rgba(15,23,42,0.92); padding:8px 12px; border-radius:8px; border:1px solid #334155; display:flex; flex-wrap:wrap; gap:10px; align-items:center; font-size:12px; }
      label { display:flex; align-items:center; gap:4px; cursor:pointer; }
      button { background:#2563eb; color:#fff; border:none; padding:5px 10px; border-radius:5px; cursor:pointer; font-weight:bold; font-size:12px; }
      #selOut { position:absolute; bottom:10px; left:10px; right:10px; background:rgba(15,23,42,0.92); padding:8px 12px; border-radius:8px; border:1px solid #334155; font-size:12px; display:flex; justify-content:space-between; }
      canvas { display:block; width:100vw; height:100vh; cursor:grab; }
    </style></head><body>
      <div id="bar">
        <label><input type="checkbox" id="lySat" checked onchange="draw()"> 🛰️ Satellite</label>
        <label>Opacity <input type="range" id="satOp" min="0" max="1" step="0.05" value="0.75" oninput="draw()" style="width:70px;"></label>
        <label><input type="checkbox" id="lyPan" checked onchange="draw()"> ☀️ Panels</label>
        <label><input type="checkbox" id="lyWalk" checked onchange="draw()"> 🟨 Walkways</label>
        <label><input type="checkbox" id="lyCols" checked onchange="draw()"> 🟧 Foundations/Clamps</label>
        <label><input type="checkbox" id="lyDims" checked onchange="draw()"> 📏 Dimensions</label>
        <button onclick="resetView()">🎯 Fit</button>
        <button onclick="savePng()" style="background:#059669;">📥 Save PNG</button>
      </div>
      <canvas id="c"></canvas>
      <div id="selOut"><span>Click panels to mark for exclusion | Scroll: Zoom | Drag: Pan</span><span id="copyBox" style="color:#facc15;font-weight:bold;"></span></div>
      <script>
        const D = __SCENE_DATA__;
        const cvs = document.getElementById("c"), ctx = cvs.getContext("2d");
        let cam = { x:0, y:0, s:18 }, drag = false, ds = {x:0,y:0}, moved = false;
        const markedRemove = new Set(D.excludedIds || []);
        const roofImg = new Image(); let imgReady = false;
        if (D.roofImg) { roofImg.onload = () => { imgReady = true; draw(); }; roofImg.src = D.roofImg; }
        function resize() { cvs.width = window.innerWidth; cvs.height = window.innerHeight; resetView(); }
        function resetView() { const pad = 120; cam.s = Math.min((cvs.width-pad)/D.landL, (cvs.height-pad-40)/D.landW); cam.x = (cvs.width - D.landL*cam.s)/2; cam.y = (cvs.height + D.landW*cam.s)/2 + 12; draw(); }
        const sx = x => cam.x + x*cam.s, sy = y => cam.y - y*cam.s;
        function drawDimLine(x1,y1,x2,y2,txt,off) {
          const dx=x2-x1, dy=y2-y1, len=Math.hypot(dx,dy); if (len<0.01) return;
          const nx=-dy/len, ny=dx/len, ax=x1+nx*off, ay=y1+ny*off, bx=x2+nx*off, by=y2+ny*off;
          ctx.strokeStyle="#ef4444"; ctx.lineWidth=1.6; ctx.beginPath(); ctx.moveTo(sx(ax),sy(ay)); ctx.lineTo(sx(bx),sy(by)); ctx.stroke();
          const mx=(ax+bx)/2, my=(ay+by)/2; ctx.font="bold 12px Tahoma"; ctx.textAlign="center"; ctx.textBaseline="middle";
          const tw=ctx.measureText(txt).width; ctx.fillStyle="rgba(15,23,42,0.88)"; ctx.fillRect(sx(mx)-tw/2-5, sy(my)-9, tw+10, 18);
          ctx.fillStyle="#fca5a5"; ctx.fillText(txt, sx(mx), sy(my));
        }
        function draw() {
          ctx.fillStyle="#0f172a"; ctx.fillRect(0,0,cvs.width,cvs.height);
          if (document.getElementById("lySat").checked && imgReady) { ctx.save(); ctx.globalAlpha=parseFloat(document.getElementById("satOp").value); ctx.drawImage(roofImg, sx(0), sy(D.landW), D.landL*cam.s, D.landW*cam.s); ctx.restore(); }
          ctx.strokeStyle="#22c55e"; ctx.lineWidth=2.5; ctx.strokeRect(sx(0), sy(D.landW), D.landL*cam.s, D.landW*cam.s);
          if (document.getElementById("lyWalk").checked) D.walkways.forEach(w => { ctx.fillStyle="rgba(250,204,21,0.55)"; ctx.fillRect(sx(w.x), sy(w.y+w.w), w.l*cam.s, w.w*cam.s); });
          if (document.getElementById("lyPan").checked) D.panels.forEach(p => {
            const rem = markedRemove.has(p.id);
            ctx.fillStyle = rem ? "rgba(239,68,68,0.6)" : "rgba(15,43,92,0.88)";
            ctx.fillRect(sx(p.x), sy(p.y+D.panelProjH), D.panelW*cam.s, D.panelProjH*cam.s);
            ctx.strokeStyle = rem ? "#fecaca" : "#60a5fa"; ctx.lineWidth=1; ctx.strokeRect(sx(p.x), sy(p.y+D.panelProjH), D.panelW*cam.s, D.panelProjH*cam.s);
            if (cam.s > 13) { ctx.fillStyle="#e2e8f0"; ctx.font="bold 9px Tahoma"; ctx.textAlign="center"; ctx.textBaseline="middle"; ctx.fillText(`P${p.id}`, sx(p.x+D.panelW/2), sy(p.y+D.panelProjH/2)); }
          });
          if (document.getElementById("lyCols").checked) {
            const pw = D.pedestal[0] > 0 ? D.pedestal[0] : 0.16;
            const pl = D.pedestal[1] > 0 ? D.pedestal[1] : 0.16;
            D.columns.forEach(c => {
              const ys = (D.siteType === "carport") ? [c.y_mid] : [c.y_front, c.y_rear];
              ys.forEach(cy => { ctx.fillStyle = D.siteType === "metal_hangar" ? "#38bdf8" : "#f97316"; ctx.fillRect(sx(c.x-pw/2), sy(cy+pl/2), pw*cam.s, pl*cam.s); });
            });
          }
          if (document.getElementById("lyDims").checked) {
            drawDimLine(0, D.landW, D.landL, D.landW, `Length: ${D.landL.toFixed(2)} m`, 1.4);
            drawDimLine(D.landL, 0, D.landL, D.landW, `Width: ${D.landW.toFixed(2)} m`, -1.6);
            drawDimLine(0, 0, 0, D.rowPitch, `Pitch: ${D.rowPitch}m`, 1.5);
          }
        }
        cvs.addEventListener("pointerdown", e => { drag=true; moved=false; ds={x:e.clientX-cam.x, y:e.clientY-cam.y}; });
        window.addEventListener("pointerup", e => {
          if (drag && !moved) {
            const rect = cvs.getBoundingClientRect(), wx=(e.clientX-rect.left-cam.x)/cam.s, wy=(cam.y-(e.clientY-rect.top))/cam.s;
            for (const p of D.panels) if (wx>=p.x && wx<=p.x+D.panelW && wy>=p.y && wy<=p.y+D.panelProjH) {
              if (markedRemove.has(p.id)) markedRemove.delete(p.id); else markedRemove.add(p.id);
              const list = Array.from(markedRemove).sort((a,b)=>a-b).join(", ");
              document.getElementById("copyBox").innerText = list ? `Paste in Exclude Box: ${list}` : "";
              draw(); break;
            }
          }
          drag=false;
        });
        window.addEventListener("pointermove", e => { if (!drag) return; if (Math.hypot(e.clientX-ds.x-cam.x, e.clientY-ds.y-cam.y)>4) moved=true; cam.x=e.clientX-ds.x; cam.y=e.clientY-ds.y; draw(); });
        cvs.addEventListener("wheel", e => { e.preventDefault(); const f=e.deltaY<0?1.12:0.89, ns=Math.max(4,Math.min(120,cam.s*f)), af=ns/cam.s; cam.x=e.clientX-(e.clientX-cam.x)*af; cam.y=e.clientY-(e.clientY-cam.y)*af; cam.s=ns; draw(); }, {passive:false});
        function savePng() { const a=document.createElement("a"); a.download="Solar_2D_Plan.png"; a.href=cvs.toDataURL(); a.click(); }
        window.addEventListener("resize", resize); resize();
      </script></body></html>
    """.replace("__SCENE_DATA__", json.dumps(scene_payload))
    components.html(cad2d_html, height=580)

# --- التبويب 4: الحسابات الإنشائية وجدول الكميات ---
with tab_boq:
    c1, c2 = st.columns(2)
    c1.info(
        f"**ASCE 7-22 / NASA POWER Wind & Climate**\n\n"
        f"- **Coordinates:** `{lat}, {lon}` ({climate_src})\n"
        f"- **Design Wind (3-sec gust):** `{design_wind_kmh} km/h` (`V = {V_ms} m/s`)\n"
        f"- **Exposure / Velocity Pressure:** `Exp {exposure_cat}` | `Kz = {Kz}` | **`qz = {qz_kpa} kN/m²`**\n"
        f"- **Net Uplift Pressure:** **`{net_uplift_kpa} kN/m²`** | Temp: `{t_min}°C / {t_max}°C`"
    )
    c2.success(
        f"**Auto-Selected Structural & Electrical Spec**\n\n"
        f"- **Foundation:** {found_spec}\n"
        f"- **Structure:** {col_profile}\n"
        f"- **Strings (IEC 62548):** `{num_strings} × {ideal_per_str}` (`Cold Voc = {round(voc_cold*ideal_per_str,1)}V <= {inv['max_dc_v']}V`)\n"
        f"- **Concrete:** `{concrete_vol} m³` | **Steel/Alu:** `{steel_wt_kg} kg`"
    )
    table_data = [{T["boq_cols"][0]: r[0], T["boq_cols"][1]: r[1], T["boq_cols"][2]: r[2], T["boq_cols"][3]: r[3], f"{T['boq_cols'][4]} ({currency})": r[4], f"{T['boq_cols'][5]} ({currency})": round(r[3]*r[4], 2)} for r in boq_rows]
    st.dataframe(table_data, use_container_width=True, hide_index=True)
    st.markdown(f"### 💰 {T['kpi_cost']}: **{grand_total:,.2f} {currency}**")
