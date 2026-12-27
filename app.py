import base64
import io
import json
import math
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
    page_title="Solar AI Engineering Platform — 2D/3D CAD & BIM",
    page_icon="☀️",
    layout="wide",
    initial_sidebar_state="expanded",
)

TRANS = {
    "en": {
        "title": "☀️ Solar AI Engineering Platform — Real-Site 2D/3D & BIM",
        "subtitle": "Live Satellite 3D Simulation • Interactive 2D CAD Editor • AutoCAD (.DXF) • Revit BIM (.IFC) • Excel BOQ",
        "sidebar_loc": "1. Location & Building",
        "sidebar_dims": "2. Dimensions, Obstacles & Editing",
        "sidebar_equip": "3. Equipment & Pricing",
        "lat": "Latitude",
        "lon": "Longitude",
        "proj_name": "Project Name",
        "site_type": "Site / Structure Type",
        "sys_type": "System Type",
        "bldg_h": "Building Height (m)",
        "site_rot": "Roof / Land Azimuth (°)",
        "len_m": "Length — E/W (m)",
        "wid_m": "Width — N/S (m)",
        "setback": "Parapet Setback (m)",
        "walkway": "FRP Walkway Width (m)",
        "stair_h": "Staircase Height (m)",
        "stair_clr": "Clearance Above Stair (m)",
        "stair_mode": "Staircase / Obstacle Handling",
        "obs_x": "Obstacle X from Left (m)",
        "obs_y": "Obstacle Y from South (m)",
        "obs_l": "Obstacle Length (m)",
        "obs_w": "Obstacle Width (m)",
        "roof_tilt": "Panel Tilt Angle (°)",
        "pitch_override": "Manual Row Pitch Override (0 = Auto)",
        "exclude_ids": "Exclude Panel IDs (e.g. 1, 2, 15)",
        "fill_mode": "Capacity Mode",
        "target_kwp": "Target Capacity (kWp)",
        "design_mode": "Equipment Selection",
        "panel": "Solar Module",
        "inverter": "Inverter",
        "currency": "Currency",
        "custom_prices": "Customize Market Unit Prices",
        "panel_price": "Module Price (SAR/pc)",
        "inv_price": "Inverter Price (SAR/unit)",
        "tab_map": "🛰️ 1. Satellite Map (Draw)",
        "tab_3d": "🧊 2. 3D Real-Site Simulation (Live)",
        "tab_2d": "📐 3. Interactive 2D CAD Editor",
        "tab_boq": "📊 4. Engineering Report & BOQ",
        "map_hint": "Draw a Rectangle (⬛) or Polygon (⬠) directly over your roof/land on the satellite map, then click Apply to sync exact dimensions, bearing, and real satellite imagery into both 3D & 2D!",
        "drawn_detected": "Satellite boundary captured!",
        "area": "Measured Area",
        "bearing": "Site Orientation",
        "apply_drawn": "✅ Apply Measured Dimensions & Orientation to 2D/3D",
        "kpi_panels": "Active Panels",
        "kpi_dc": "Installed DC Power",
        "kpi_yield": "Est. Annual Yield",
        "kpi_cost": "Turnkey Est. Cost",
        "dl_dxf": "📐 Download AutoCAD (.DXF)",
        "dl_ifc": "🏗️ Download Revit BIM (.IFC)",
        "dl_xlsx": "📑 Download Excel (.XLSX)",
        "climate_box": "NASA POWER Live Climate Data",
        "edit_hint_2d": "Click any solar panel on the 2D CAD plan to mark/unmark it for removal, adjust satellite transparency, or toggle engineering layers. Copy excluded panel numbers into the sidebar 'Exclude Panel IDs' box to sync with 3D, AutoCAD, Revit & BOQ.",
        "sites": {
            "elevated_roof_canopy": "Elevated Roof Canopy (Above Staircase)",
            "concrete_roof": "Standard Concrete Building Roof",
            "metal_hangar": "Metal Hangar / Warehouse",
            "ground_mount": "Open / Agricultural Land",
            "carport": "Solar Carport Parking",
        },
        "stair_modes": {
            "canopy_over": "Build Elevated Canopy OVER Staircase",
            "cutout_around": "Exclude Panels AROUND Staircase / Obstacle",
        },
        "systems": {
            "hybrid": "Hybrid HV (Grid + LiFePO4)",
            "on_grid": "On-Grid (Grid-Tied)",
            "off_grid": "Off-Grid Standalone",
            "solar_pumping": "Solar Water Pumping",
        },
        "fill_modes": {
            "fill_max_roof": "Fill Maximum Roof/Land Area",
            "target_capacity": "Fixed Target Capacity (kWp)",
        },
        "design_modes": {
            "auto_best": "Auto-Optimize Best System",
            "custom": "Custom Equipment Selection",
        },
        "boq_cols": ["Item", "Technical Specification", "Unit", "Qty", "Unit Price", "Total"],
    },
    "ar": {
        "title": "☀️ منصة التصميم الهندسي الذكي — محاكاة 3D/2D على الطبيعة وCAD/BIM",
        "subtitle": "محاكاة 3D على صورة القمر الحقيقية • محرر 2D CAD تفاعلي • تصدير AutoCAD (.DXF) • تصدير Revit (.IFC) • Excel",
        "sidebar_loc": "1. الموقع والمبنى الحقيقي",
        "sidebar_dims": "2. الأبعاد والتعديل المباشر والعوائق",
        "sidebar_equip": "3. المعدات والأسعار",
        "lat": "خط العرض (Latitude)",
        "lon": "خط الطول (Longitude)",
        "proj_name": "اسم المشروع",
        "site_type": "نوع الموقع والهيكل",
        "sys_type": "نوع المنظومة",
        "bldg_h": "ارتفاع المبنى عن الأرض (متر)",
        "site_rot": "زاوية دوران السطح (°)",
        "len_m": "الطول — شرق/غرب (متر)",
        "wid_m": "العرض — شمال/جنوب (متر)",
        "setback": "ارتداد السترة (متر)",
        "walkway": "عرض ممر الصيانة FRP (متر)",
        "stair_h": "ارتفاع بيت الدرج (متر)",
        "stair_clr": "خلوص فوق بيت الدرج (متر)",
        "stair_mode": "أسلوب التعامل مع بيت الدرج / العائق",
        "obs_x": "موقع العائق أفقياً X (متر)",
        "obs_y": "موقع العائق من الجنوب Y (متر)",
        "obs_l": "طول العائق (متر)",
        "obs_w": "عرض العائق (متر)",
        "roof_tilt": "زاوية ميل الألواح (°)",
        "pitch_override": "تعديل المسافة بين الصفوف يدوياً (0 = تلقائي)",
        "exclude_ids": "حذف ألواح محددة بأرقامها (مثلاً: 1, 2, 15)",
        "fill_mode": "أسلوب حساب القدرة",
        "target_kwp": "القدرة المستهدفة (kWp)",
        "design_mode": "اختيار المعدات",
        "panel": "موديل الألواح الشمسية",
        "inverter": "موديل الانفرتر",
        "currency": "العملة",
        "custom_prices": "تخصيص أسعار السوق",
        "panel_price": "سعر اللوح (ريال)",
        "inv_price": "سعر الانفرتر (ريال)",
        "tab_map": "🛰️ 1. خريطة الأقمار (حدد السطح)",
        "tab_3d": "🧊 2. المحاكاة 3D على الطبيعة",
        "tab_2d": "📐 3. محرر المخطط 2D CAD",
        "tab_boq": "📊 4. التقرير وجدول الكميات",
        "map_hint": "ارسم مستطيلاً (⬛) أو مضلعاً (⬠) فوق السطح أو الأرض على صورة القمر الصناعي، ثم اضغط اعتماد ليتم إسقاط صورة موقعك الحقيقية وأبعاده تلقائياً داخل عارض 3D ومحرر 2D!",
        "drawn_detected": "تم التقاط حدود الموقع من القمر الصناعي!",
        "area": "المساحة المقاسة",
        "bearing": "زاوية ميل السطح",
        "apply_drawn": "✅ اعتماد المقاسات وصورة الموقع في 2D و 3D",
        "kpi_panels": "الألواح المعتمدة",
        "kpi_dc": "القدرة المركبة (DC)",
        "kpi_yield": "الإنتاج السنوي المتوقع",
        "kpi_cost": "التكلفة التقديرية",
        "dl_dxf": "📐 تحميل AutoCAD (.DXF)",
        "dl_ifc": "🏗️ تحميل Revit BIM (.IFC)",
        "dl_xlsx": "📑 تحميل Excel (.XLSX)",
        "climate_box": "بيانات المناخ والإشعاع (NASA POWER)",
        "edit_hint_2d": "اضغط على أي لوح داخل مخطط 2D لتحديده أو إخفائه، وتحكم بشفافية صورة القمر الصناعي والطبقات الهندسية. انسخ أرقام الألواح المستبعدة إلى خانة (حذف ألواح محددة) بالقائمة الجانبية لمزامنتها مع الـ 3D وAutoCAD وRevit.",
        "sites": {
            "elevated_roof_canopy": "مظلة سطح مرتفعة فوق بيت الدرج",
            "concrete_roof": "سطح مبنى خرساني قياسي",
            "metal_hangar": "سطح هنجر / مستودع معدني",
            "ground_mount": "أرض مفتوحة / زراعية",
            "carport": "مظلات مواقف سيارات شمسية",
        },
        "stair_modes": {
            "canopy_over": "بناء مظلة مرتفعة فوق بيت الدرج",
            "cutout_around": "تفريغ وحذف الألواح حول بيت الدرج / العائق",
        },
        "systems": {
            "hybrid": "هجين عالي الجهد (شبكة + بطاريات)",
            "on_grid": "مرتبط بالشبكة (On-Grid)",
            "off_grid": "منفصل عن الشبكة (Off-Grid)",
            "solar_pumping": "محطة ضخ مياه شمسية",
        },
        "fill_modes": {
            "fill_max_roof": "ملء كامل مساحة السطح / الأرض",
            "target_capacity": "تحديد قدرة معينة (kWp)",
        },
        "design_modes": {
            "auto_best": "تلقائي (أفضل منظومة ممكنة)",
            "custom": "اختيار يدوي للمعدات",
        },
        "boq_cols": ["البند", "المواصفات الفنية", "الوحدة", "الكمية", "سعر الوحدة", "الإجمالي"],
    },
}

# ==============================================================================
# 2. قاعدة بيانات المعدات العالمية
# ==============================================================================
PANELS_DB = {
    "AIKO_665W_MDE72Dw": {"name": "AIKO ABC N-Type 665W (MDE72Dw)", "power_w": 665, "len_m": 2.382, "wid_m": 1.134, "voc": 54.40, "vmp": 45.60, "imp": 14.59, "coeff_voc": -0.22, "price_sar": 475},
    "AIKO_650W": {"name": "AIKO ABC N-Type 650W", "power_w": 650, "len_m": 2.382, "wid_m": 1.134, "voc": 54.00, "vmp": 45.30, "imp": 14.35, "coeff_voc": -0.22, "price_sar": 455},
    "LONGi_HiMO7_620W": {"name": "LONGi Hi-MO 7 620W", "power_w": 620, "len_m": 2.382, "wid_m": 1.134, "voc": 52.80, "vmp": 44.10, "imp": 14.06, "coeff_voc": -0.23, "price_sar": 415},
    "Jinko_Neo_585W": {"name": "Jinko Tiger Neo 585W", "power_w": 585, "len_m": 2.278, "wid_m": 1.134, "voc": 52.70, "vmp": 43.90, "imp": 13.33, "coeff_voc": -0.25, "price_sar": 385},
    "Trina_Vertex_670W": {"name": "Trina Vertex N 670W", "power_w": 670, "len_m": 2.384, "wid_m": 1.303, "voc": 46.10, "vmp": 38.20, "imp": 17.54, "coeff_voc": -0.24, "price_sar": 460},
}

INVERTERS_DB = {
    "Deye_80kW_HV_Hybrid": {"name": "Deye SUN-80K-SG02HP3-EU-EM6 (80kW HV)", "type": "hybrid", "power_kw": 80, "max_pv_kw": 128, "max_dc_v": 1000, "nom_v": 650, "mppt_min": 150, "mppts": 6, "strings_per_mppt": 2, "max_imp_mppt": 36.0, "price_sar": 28500},
    "Deye_50kW_Hybrid": {"name": "Deye SUN-50K-SG01HP3 (50kW HV)", "type": "hybrid", "power_kw": 50, "max_pv_kw": 65, "max_dc_v": 1000, "nom_v": 600, "mppt_min": 150, "mppts": 4, "strings_per_mppt": 2, "max_imp_mppt": 36.0, "price_sar": 22500},
    "Sungrow_110kW_OnGrid": {"name": "Sungrow SG110CX (110kW)", "type": "on_grid", "power_kw": 110, "max_pv_kw": 150, "max_dc_v": 1100, "nom_v": 600, "mppt_min": 200, "mppts": 9, "strings_per_mppt": 2, "max_imp_mppt": 30.0, "price_sar": 21500},
    "Huawei_50kW_OnGrid": {"name": "Huawei SUN2000-50KTL (50kW)", "type": "on_grid", "power_kw": 50, "max_pv_kw": 75, "max_dc_v": 1100, "nom_v": 600, "mppt_min": 200, "mppts": 4, "strings_per_mppt": 2, "max_imp_mppt": 30.0, "price_sar": 13500},
    "Veichi_37kW_Pump": {"name": "Veichi SI30-37kW Solar Pump", "type": "solar_pumping", "power_kw": 37, "max_pv_kw": 48, "max_dc_v": 850, "nom_v": 540, "mppt_min": 250, "mppts": 1, "strings_per_mppt": 6, "max_imp_mppt": 90.0, "price_sar": 7800},
}

# ==============================================================================
# 3. جلب صورة القمر الصناعي الحقيقية (مقياس 1:1 بالمتر) + بيانات NASA POWER
# ==============================================================================
@st.cache_data(ttl=86400)
def fetch_nasa_climate(lat_r, lon_r):
    url = (
        f"https://power.larc.nasa.gov/api/temporal/climatology/point?"
        f"parameters=ALLSKY_SFC_SW_DWN,T2M_MIN,T2M_MAX,WS10M"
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
        return psh, t_min, t_max, ws_avg, "NASA POWER Live"
    except Exception:
        return 5.95, 13.0, 45.0, 4.2, "Regional Default"


@st.cache_data(ttl=86400)
def fetch_real_satellite_textures(lat_r, lon_r, land_l_r, land_w_r, rot_deg_r):
    """يجلب شبكة 3x3 من بلاطات القمر الصناعي الحقيقية ويحسب المقياس المتري الدقيق لها."""
    max_dim = max(land_l_r, land_w_r)
    zoom = 20 if max_dim <= 35 else (19 if max_dim <= 85 else (18 if max_dim <= 180 else 17))
    n = 2.0 ** zoom
    lat_rad = math.radians(lat_r)
    tx_f = (lon_r + 180.0) / 360.0 * n
    ty_f = (1.0 - math.asinh(math.tan(lat_rad)) / math.pi) / 2.0 * n
    tx0, ty0 = int(tx_f), int(ty_f)
    m_per_px = 156543.03392 * math.cos(lat_rad) / n

    canvas = Image.new("RGB", (768, 768), (110, 105, 95))
    headers = {"User-Agent": "Mozilla/5.0 SolarEngineeringPlatform/2.0"}
    success_tiles = 0
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            urls = [
                f"https://mt1.google.com/vt/lyrs=s&x={tx0 + dx}&y={ty0 + dy}&z={zoom}",
                f"https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{zoom}/{ty0 + dy}/{tx0 + dx}",
            ]
            for u in urls:
                try:
                    resp = requests.get(u, headers=headers, timeout=6)
                    if resp.status_code == 200 and len(resp.content) > 1000:
                        tile = Image.open(io.BytesIO(resp.content)).convert("RGB")
                        canvas.paste(tile, ((dx + 1) * 256, (dy + 1) * 256))
                        success_tiles += 1
                        break
                except Exception:
                    continue

    if success_tiles == 0:
        return "", "", 120.0

    # قص صورة متمركزة بدقة على الإحداثيات (512x512 بكسل للأرض المحيطة)
    cx = int((tx_f - tx0 + 1.0) * 256)
    cy = int((ty_f - ty0 + 1.0) * 256)
    half = 256
    x1, y1 = max(0, cx - half), max(0, cy - half)
    ground_crop = canvas.crop((x1, y1, x1 + 512, y1 + 512))
    ground_span_m = round(512.0 * m_per_px, 3)

    # قص وتدوير صورة السطح بدقة 1:1 لتطابق مخطط 2D CAD وسطح المبنى 3D
    rotated = ground_crop.rotate(rot_deg_r, resample=Image.BICUBIC, expand=False)
    rw_px = max(32, min(512, int(round(land_l_r / m_per_px))))
    rh_px = max(32, min(512, int(round(land_w_r / m_per_px))))
    rx1 = max(0, 256 - rw_px // 2)
    ry1 = max(0, 256 - rh_px // 2)
    roof_crop = rotated.crop((rx1, ry1, rx1 + rw_px, ry1 + rh_px))

    def to_b64(img_obj):
        buf = io.BytesIO()
        img_obj.save(buf, format="JPEG", quality=88)
        return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")

    return to_b64(ground_crop), to_b64(roof_crop), ground_span_m


def extract_dims_from_geojson(drawing):
    if not drawing or "geometry" not in drawing:
        return None
    geom = drawing["geometry"]
    if geom.get("type") != "Polygon":
        return None
    coords = geom["coordinates"][0]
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
        dx = xy[(i + 1) % len(xy)][0] - xy[i][0]
        dy = xy[(i + 1) % len(xy)][1] - xy[i][1]
        d = math.hypot(dx, dy)
        if d > best_len:
            best_len = d
            best_ang = math.atan2(dy, dx)
    ca, sa = math.cos(-best_ang), math.sin(-best_ang)
    rot = [(x * ca - y * sa, x * sa + y * ca) for x, y in xy]
    xs, ys = [p[0] for p in rot], [p[1] for p in rot]
    d1, d2 = max(xs) - min(xs), max(ys) - min(ys)
    # زاوية دوران الضلع الأطول عن محور شرق-غرب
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


# تهيئة حالة الجلسة
for k, v in [("lat", 21.10342), ("lon", 39.25058), ("land_l", 30.0), ("land_w", 20.0), ("site_rot", 0.0)]:
    if k not in st.session_state:
        st.session_state[k] = v

# ==============================================================================
# 4. القائمة الجانبية التفاعلية للتحكم والتعديل اللحظي
# ==============================================================================
lang_choice = st.sidebar.radio(
    "Language / اللغة",
    options=["en", "ar"],
    format_func=lambda x: "English" if x == "en" else "العربية",
    horizontal=True,
)
T = TRANS[lang_choice]

if lang_choice == "ar":
    st.markdown(
        "<style>.stApp, .stSidebar { direction: rtl; text-align: right; } iframe { direction: ltr !important; }</style>",
        unsafe_allow_html=True,
    )

st.sidebar.subheader(T["sidebar_loc"])
project_name = st.sidebar.text_input(T["proj_name"], value="Roof_AIKO665_Deye80kW")
c_lat, c_lon = st.sidebar.columns(2)
lat = c_lat.number_input(T["lat"], value=float(st.session_state.lat), format="%.5f", step=0.0002)
lon = c_lon.number_input(T["lon"], value=float(st.session_state.lon), format="%.5f", step=0.0002)

site_type = st.sidebar.selectbox(T["site_type"], list(T["sites"].keys()), format_func=lambda k: T["sites"][k])
sys_type = st.sidebar.selectbox(T["sys_type"], list(T["systems"].keys()), format_func=lambda k: T["systems"][k])

is_roof = site_type in ["elevated_roof_canopy", "concrete_roof", "metal_hangar"]
c_bh, c_sr = st.sidebar.columns(2)
bldg_h = c_bh.number_input(T["bldg_h"], min_value=0.0, max_value=60.0, value=9.0 if is_roof else 0.0, step=0.5)
site_rot = c_sr.slider(T["site_rot"], -90.0, 90.0, float(st.session_state.site_rot), 1.0)

st.sidebar.subheader(T["sidebar_dims"])
c_l, c_w = st.sidebar.columns(2)
land_l = c_l.number_input(T["len_m"], min_value=4.0, max_value=500.0, value=float(st.session_state.land_l), step=0.5)
land_w = c_w.number_input(T["wid_m"], min_value=4.0, max_value=500.0, value=float(st.session_state.land_w), step=0.5)

c_sb, c_ww = st.sidebar.columns(2)
parapet_setback = c_sb.slider(T["setback"], 0.3, 3.0, 1.0, 0.1)
walkway_w = c_ww.slider(T["walkway"], 0.4, 1.5, 0.70, 0.05)

stair_h, stair_clr = 3.0, 0.3
stair_mode = "canopy_over"
obs_x, obs_y, obs_l, obs_w = round(land_l - 6.0, 1), round(land_w * 0.35, 1), 4.5, 4.0

if is_roof:
    stair_mode = st.sidebar.selectbox(T["stair_mode"], list(T["stair_modes"].keys()), format_func=lambda k: T["stair_modes"][k])
    c_sh, c_sc = st.sidebar.columns(2)
    stair_h = c_sh.number_input(T["stair_h"], min_value=1.5, max_value=6.0, value=3.0, step=0.1)
    stair_clr = c_sc.number_input(T["stair_clr"], min_value=0.1, max_value=1.5, value=0.3, step=0.05)
    with st.sidebar.expander("🧱 Obstacle / Staircase Position | موقع بيت الدرج"):
        oc1, oc2 = st.columns(2)
        obs_x = oc1.number_input(T["obs_x"], 0.0, float(land_l), min(float(land_l - 4.5), max(0.0, float(obs_x))), 0.5)
        obs_y = oc2.number_input(T["obs_y"], 0.0, float(land_w), min(float(land_w - 4.0), max(0.0, float(obs_y))), 0.5)
        oc3, oc4 = st.columns(2)
        obs_l = oc3.number_input(T["obs_l"], 0.0, float(land_l), 4.5, 0.5)
        obs_w = oc4.number_input(T["obs_w"], 0.0, float(land_w), 4.0, 0.5)

default_tilt = 5.0 if site_type == "metal_hangar" else (12.0 if is_roof else (10.0 if site_type == "carport" else round(min(30.0, max(15.0, abs(lat))), 1)))
tilt_deg = st.sidebar.slider(T["roof_tilt"], 3.0, 35.0, float(default_tilt), 0.5)
pitch_override = st.sidebar.number_input(T["pitch_override"], min_value=0.0, max_value=15.0, value=0.0, step=0.1)
exclude_str = st.sidebar.text_input(T["exclude_ids"], value="")

st.sidebar.subheader(T["sidebar_equip"])
fill_mode = st.sidebar.selectbox(T["fill_mode"], list(T["fill_modes"].keys()), format_func=lambda k: T["fill_modes"][k])
target_kwp = 100.0
if fill_mode == "target_capacity":
    target_kwp = st.sidebar.number_input(T["target_kwp"], min_value=3.0, max_value=5000.0, value=100.0, step=5.0)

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

panel = dict(PANELS_DB[panel_key])
inv = dict(INVERTERS_DB[inv_key])
with st.sidebar.expander(T["custom_prices"]):
    panel["price_sar"] = st.number_input(T["panel_price"], value=float(panel["price_sar"]), step=5.0)
    inv["price_sar"] = st.number_input(T["inv_price"], value=float(inv["price_sar"]), step=500.0)

# استخراج أرقام الألواح المستبعدة يدوياً
excluded_ids = set()
for tok in exclude_str.replace("،", ",").split(","):
    tok = tok.strip()
    if tok.isdigit():
        excluded_ids.add(int(tok))

# ==============================================================================
# 5. المحرك الهندسي والإنشائي والكهربائي (مع استثناء العوائق والألواح المحذوفة)
# ==============================================================================
psh, t_min, t_max, ws_avg, climate_src = fetch_nasa_climate(round(lat, 3), round(lon, 3))
ground_b64, roof_b64, ground_span_m = fetch_real_satellite_textures(round(lat, 5), round(lon, 5), round(land_l, 1), round(land_w, 1), round(site_rot, 1))
design_wind_kmh = max(140.0, round(ws_avg * 3.6 * 6.5, 0))

if site_type == "elevated_roof_canopy":
    rows_per_table = 1
    front_h = round(stair_h + stair_clr, 2) if stair_mode == "canopy_over" else 0.50
    struct_spec = f"Elevated HDG SHS 120x120 / I-Beam Canopy + X-Bracing (H={front_h}m) + FRP Walkways"
    found_spec = "Base Plates 300x300x12mm + M16 Chemical Anchors / RC Pedestals 50x50x30cm"
    pedestal_dim = (0.50, 0.50, 0.30)
    steel_kg_per_kw, struct_price_per_kw = 52.0, 540.0
elif site_type == "metal_hangar":
    rows_per_table = 1
    front_h = 0.15
    struct_spec = "Aluminum PV Rails 40x40 + Standing Seam Clamps (Flush Mount)"
    found_spec = "Direct Metal Clamping (Zero Penetration)"
    pedestal_dim = (0.0, 0.0, 0.0)
    steel_kg_per_kw, struct_price_per_kw = 14.0, 190.0
elif site_type == "concrete_roof":
    rows_per_table = 1
    front_h = 0.45
    struct_spec = "HDG C-Channel 80x40x2.5mm + FRP Walkways"
    found_spec = "Concrete Pedestals 40x40x30cm (C30) + Chemical Anchors"
    pedestal_dim = (0.40, 0.40, 0.30)
    steel_kg_per_kw, struct_price_per_kw = 28.0, 320.0
elif site_type == "carport":
    rows_per_table = 2
    front_h = 2.60
    struct_spec = "Heavy HDG I-Beam 200x200mm + C-Purlins (ASCE 7)"
    found_spec = "RC Footings 80x80x100cm + 4xM20 Anchor Bolts"
    pedestal_dim = (0.80, 0.80, 1.00)
    steel_kg_per_kw, struct_price_per_kw = 65.0, 680.0
else:
    rows_per_table = 2
    front_h = 1.20
    struct_spec = "HDG I-Beam 120x120mm Columns/Rafters + C-Purlins"
    found_spec = "RC Pedestals 50x50x80cm (C30) + M16 Anchors"
    pedestal_dim = (0.50, 0.50, 0.80)
    steel_kg_per_kw, struct_price_per_kw = 42.0, 420.0

tilt_rad = math.radians(tilt_deg)
p_h_proj = panel["len_m"] * math.cos(tilt_rad)
table_sloped_len = rows_per_table * panel["len_m"] + (0.02 if rows_per_table == 2 else 0.0)
table_horiz_depth = table_sloped_len * math.cos(tilt_rad)
delta_h = table_sloped_len * math.sin(tilt_rad)
rear_h = round(front_h + delta_h, 2)

alpha_winter = max(18.0, (90.0 - abs(lat) - 23.45) * 0.65)
shadow_gap = delta_h / math.tan(math.radians(alpha_winter)) if site_type != "metal_hangar" else walkway_w
clear_row_gap = round(max(walkway_w, shadow_gap), 2)
auto_pitch = round(table_horiz_depth + clear_row_gap, 2)
row_pitch = round(pitch_override, 2) if pitch_override >= table_horiz_depth + 0.3 else auto_pitch
clear_row_gap = round(row_pitch - table_horiz_depth, 2)

usable_l = max(2.0, land_l - 2 * parapet_setback)
usable_w = max(2.0, land_w - 2 * parapet_setback)
central_aisle = walkway_w if usable_l > 22.0 else 0.0
panels_along_l = max(1, int((usable_l - central_aisle) // (panel["wid_m"] + 0.02)))
num_rows_fit = max(1, int((usable_w - table_horiz_depth) // row_pitch) + 1)

# توليد شبكة الألواح المرشحة مع فحص التداخل مع العائق واستبعادات المستخدم
candidate_panels = []
walkways_geom = []
columns_geom = []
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
            # فحص تصادم اللوح مع بيت الدرج عند اختيار تفريغ العائق
            hits_obs = False
            if is_roof and stair_mode == "cutout_around" and obs_l > 0 and obs_w > 0:
                if not (x_base + panel["wid_m"] <= obs_x - 0.3 or x_base >= obs_x + obs_l + 0.3 or y_p + p_h_proj <= obs_y - 0.3 or y_p >= obs_y + obs_w + 0.3):
                    hits_obs = True
            if not hits_obs and pid not in excluded_ids:
                candidate_panels.append({"id": pid, "x": round(x_base, 3), "y": round(y_p, 3), "y_row": round(y_base, 3)})
                row_has_panel = True
    if row_has_panel:
        if r < num_rows_fit - 1:
            wy0 = y_base + table_horiz_depth + max(0.0, (clear_row_gap - walkway_w) / 2.0)
            walkways_geom.append({"x": parapet_setback, "y": round(wy0, 3), "l": round(usable_l, 3), "w": min(walkway_w, clear_row_gap)})
        n_bays = max(1, math.ceil(usable_l / 3.8))
        dx_col = usable_l / n_bays
        for k in range(n_bays + 1):
            cx = parapet_setback + k * dx_col
            columns_geom.append({
                "x": round(cx, 3),
                "y_front": round(y_base + 0.45, 3),
                "y_rear": round(y_base + table_horiz_depth - 0.45, 3),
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
    if n_str < 1:
        continue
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

total_columns = len(columns_geom) * 2
concrete_vol = round(total_columns * pedestal_dim[0] * pedestal_dim[1] * pedestal_dim[2], 2)
steel_wt_kg = round(actual_dc_kwp * steel_kg_per_kw, 1)
walkway_len_m = round(sum(w["l"] for w in walkways_geom), 1)
dc_cable_m = round(num_strings * (land_l * 0.9 + land_w * 0.6 + 25.0) * 2, 0)

boq_rows = [
    ("Solar Modules" if lang_choice == "en" else "الألواح الشمسية", panel["name"], "PCS", total_panels, round(panel["price_sar"] * fx, 2)),
    ("Inverter(s)" if lang_choice == "en" else "الانفرترات", inv["name"], "Unit", num_inverters, round(inv["price_sar"] * fx, 2)),
    ("Mounting Structure" if lang_choice == "en" else "الهيكل المعدني المجلفن", struct_spec, "kWp", actual_dc_kwp, round(struct_price_per_kw * fx, 2)),
    ("FRP Walkways" if lang_choice == "en" else "ممرات الصيانة FRP", f"Anti-Slip Grating ({int(walkway_w*100)}cm)", "m", walkway_len_m, round(135.0 * fx, 2)),
    ("Civil / Concrete" if lang_choice == "en" else "الأعمال المدنية والخرسانة", found_spec, "m³", concrete_vol, round(650.0 * fx, 2)),
    ("DC Solar Cables" if lang_choice == "en" else "كابلات DC شمسية", "6mm² XLPE UV-Resistant", "m", dc_cable_m, round(5.5 * fx, 2)),
    ("Protection & Earthing" if lang_choice == "en" else "لوحات الحماية والتأريض", "DC SPD Type II, Fuses, AC MCCB, Earthing", "Lot", 1, round(190.0 * actual_dc_kwp * fx, 2)),
    ("Installation & Testing" if lang_choice == "en" else "التركيب والاختبار والتشغيل", "IEC 62548 / SBC 401 Turnkey", "kWp", actual_dc_kwp, round(260.0 * fx, 2)),
]
grand_total = round(sum(r[3] * r[4] for r in boq_rows), 2)

# ==============================================================================
# 6. التصدير الحقيقي: AutoCAD (.DXF) + Revit BIM (.IFC) + Excel (.XLSX)
# ==============================================================================
def build_dxf_bytes():
    doc = ezdxf.new("R2010")
    msp = doc.modelspace()
    for lname, col in [
        ("01_ROOF_BOUNDARY", 3), ("02_SOLAR_PANELS", 5), ("03_FOUNDATIONS_COLS", 1),
        ("04_STEEL_STRUCTURE", 7), ("05_ANNOTATIONS_DIMS", 2), ("06_WALKWAYS_FRP", 4), ("07_STAIRCASE_OBSTACLE", 6)
    ]:
        doc.layers.add(lname, color=col)

    msp.add_lwpolyline([(0, 0), (land_l, 0), (land_l, land_w), (0, land_w)], close=True, dxfattribs={"layer": "01_ROOF_BOUNDARY"})
    msp.add_lwpolyline([(parapet_setback, parapet_setback), (land_l - parapet_setback, parapet_setback), (land_l - parapet_setback, land_w - parapet_setback), (parapet_setback, land_w - parapet_setback)], close=True, dxfattribs={"layer": "05_ANNOTATIONS_DIMS"})

    if is_roof and obs_l > 0 and obs_w > 0:
        msp.add_lwpolyline([(obs_x, obs_y), (obs_x + obs_l, obs_y), (obs_x + obs_l, obs_y + obs_w), (obs_x, obs_y + obs_w)], close=True, dxfattribs={"layer": "07_STAIRCASE_OBSTACLE"})
        msp.add_text("STAIRCASE / OBSTACLE", height=0.32, dxfattribs={"layer": "07_STAIRCASE_OBSTACLE"}).set_placement((obs_x + 0.2, obs_y + obs_w / 2))

    for p in panels_geom:
        x0, y0 = p["x"], p["y"]
        msp.add_lwpolyline([(x0, y0), (x0 + panel["wid_m"], y0), (x0 + panel["wid_m"], y0 + p_h_proj), (x0, y0 + p_h_proj)], close=True, dxfattribs={"layer": "02_SOLAR_PANELS"})
    for w in walkways_geom:
        msp.add_lwpolyline([(w["x"], w["y"]), (w["x"] + w["l"], w["y"]), (w["x"] + w["l"], w["y"] + w["w"]), (w["x"], w["y"] + w["w"])], close=True, dxfattribs={"layer": "06_WALKWAYS_FRP"})
    if pedestal_dim[0] > 0:
        pw, pl = pedestal_dim[0], pedestal_dim[1]
        for col in columns_geom:
            for cy in [col["y_front"], col["y_rear"]]:
                cx = col["x"]
                msp.add_lwpolyline([(cx - pw/2, cy - pl/2), (cx + pw/2, cy - pl/2), (cx + pw/2, cy + pl/2), (cx - pw/2, cy + pl/2)], close=True, dxfattribs={"layer": "03_FOUNDATIONS_COLS"})

    # القطاع الجانبي
    ex0 = land_l + 6.0
    msp.add_line((ex0 - 1.5, 0), (ex0 + table_horiz_depth + 3.0, 0), dxfattribs={"layer": "01_ROOF_BOUNDARY"})
    if is_roof:
        msp.add_lwpolyline([(ex0 + 0.2, 0), (ex0 + table_horiz_depth - 0.2, 0), (ex0 + table_horiz_depth - 0.2, stair_h), (ex0 + 0.2, stair_h)], close=True, dxfattribs={"layer": "07_STAIRCASE_OBSTACLE"})
    msp.add_line((ex0 + 0.45, 0), (ex0 + 0.45, front_h), dxfattribs={"layer": "04_STEEL_STRUCTURE"})
    msp.add_line((ex0 + table_horiz_depth - 0.45, 0), (ex0 + table_horiz_depth - 0.45, rear_h), dxfattribs={"layer": "04_STEEL_STRUCTURE"})
    msp.add_line((ex0, front_h), (ex0 + table_horiz_depth, rear_h), dxfattribs={"layer": "02_SOLAR_PANELS"})

    msp.add_text(f"PROJECT: {project_name} | {actual_dc_kwp} kWp ({total_panels}x {panel['name']}) | ROT: {site_rot} deg", height=0.55, dxfattribs={"layer": "05_ANNOTATIONS_DIMS"}).set_placement((0, -2.0))
    msp.add_text(f"GEO COORDS: {lat}, {lon} | TILT: {tilt_deg} deg | PITCH: {row_pitch}m | FRONT/REAR H: {front_h}m / {rear_h}m", height=0.45, dxfattribs={"layer": "05_ANNOTATIONS_DIMS"}).set_placement((0, -3.2))

    stream = io.StringIO()
    doc.write(stream)
    return stream.getvalue().encode("utf-8")


def build_ifc_bytes():
    """توليد ملف Revit BIM حقيقي بصيغة IFC4 ISO-10303-21 يحمل الإحداثيات الجغرافية وكامل العناصر الإنشائية."""
    chars = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_$"
    def ifc_guid():
        n = uuid.uuid4().int
        out = []
        for _ in range(22):
            out.append(chars[n & 63])
            n >>= 6
        return "".join(out)

    def to_dms(val):
        sign = -1 if val < 0 else 1
        a = abs(val)
        d = int(a)
        m = int((a - d) * 60)
        s = int(((a - d) * 60 - m) * 60)
        rem = int((((a - d) * 60 - m) * 60 - s) * 1_000_000)
        return f"({sign*d},{sign*m},{sign*s},{sign*rem})"

    lines = []
    eid = [0]
    def add(s):
        eid[0] += 1
        lines.append(f"#{eid[0]}={s};")
        return f"#{eid[0]}"

    p_org = add("IFCORGANIZATION($,'Solar AI Engineering Platform',$,$,$)")
    p_per = add("IFCPERSON($,'Engineer','Solar',$,$,$,$,$)")
    p_po = add(f"IFCPERSONANDORGANIZATION({p_per},{p_org},$)")
    p_app = add(f"IFCAPPLICATION({p_org},'2.0','Solar AI BIM Exporter','SolarAI')")
    oh = add(f"IFCOWNERHISTORY({p_po},{p_app},$,.ADDED.,$,$,$,0)")

    u_len = add("IFCSIUNIT(*,.LENGTHUNIT.,$,.METRE.)")
    u_area = add("IFCSIUNIT(*,.AREAUNIT.,$,.SQUARE_METRE.)")
    u_vol = add("IFCSIUNIT(*,.VOLUMEUNIT.,$,.CUBIC_METRE.)")
    u_ang = add("IFCSIUNIT(*,.PLANEANGLEUNIT.,$,.RADIAN.)")
    u_ass = add(f"IFCUNITASSIGNMENT(({u_len},{u_area},{u_vol},{u_ang}))")

    pt0 = add("IFCCARTESIANPOINT((0.,0.,0.))")
    dir_z = add("IFCDIRECTION((0.,0.,1.))")
    dir_x = add("IFCDIRECTION((1.,0.,0.))")
    ax0 = add(f"IFCAXIS2PLACEMENT3D({pt0},{dir_z},{dir_x})")
    ctx = add(f"IFCGEOMETRICREPRESENTATIONCONTEXT($,'Model',3,1.0E-5,{ax0},$)")
    sub_ctx = add(f"IFCGEOMETRICREPRESENTATIONSUBCONTEXT('Body','Model',*,*,*,*,{ctx},$,.MODEL_VIEW.,$)")

    proj = add(f"IFCPROJECT('{ifc_guid()}',{oh},'{project_name}','Solar PV Structure BIM',$,$,$,({ctx}),{u_ass})")
    site_pl = add(f"IFCLOCALPLACEMENT($,{ax0})")
    site = add(f"IFCSITE('{ifc_guid()}',{oh},'SolarSite','Real-World Georeferenced Site',$,{site_pl},$,$,.ELEMENT.,{to_dms(lat)},{to_dms(lon)},0.,$,$)")
    bldg_pl = add(f"IFCLOCALPLACEMENT({site_pl},{ax0})")
    bldg = add(f"IFCBUILDING('{ifc_guid()}',{oh},'Building','Host Building',$,{bldg_pl},$,$,.ELEMENT.,$,$,$)")
    st_pt = add(f"IFCCARTESIANPOINT((0.,0.,{bldg_h:.3f}))")
    st_ax = add(f"IFCAXIS2PLACEMENT3D({st_pt},{dir_z},{dir_x})")
    storey_pl = add(f"IFCLOCALPLACEMENT({bldg_pl},{st_ax})")
    storey = add(f"IFCBUILDINGSTOREY('{ifc_guid()}',{oh},'RoofLevel','PV Mounting Level',$,{storey_pl},$,$,.ELEMENT.,{bldg_h:.3f})")

    add(f"IFCRELAGGREGATES('{ifc_guid()}',{oh},$,$,{proj},({site}))")
    add(f"IFCRELAGGREGATES('{ifc_guid()}',{oh},$,$,{site},({bldg}))")
    add(f"IFCRELAGGREGATES('{ifc_guid()}',{oh},$,$,{bldg},({storey}))")

    dir_extrude = add("IFCDIRECTION((0.,0.,1.))")
    pt2d = add("IFCCARTESIANPOINT((0.,0.))")
    ax2d = add(f"IFCAXIS2PLACEMENT2D({pt2d},$)")
    # متجهات الميل لـ Revit (الميل حول محور X: الشمال هو +Y في IFC، السطح يرتفع باتجاه +Y)
    sin_t, cos_t = math.sin(tilt_rad), math.cos(tilt_rad)
    dir_panel_z = add(f"IFCDIRECTION((0.,{-sin_t:.6f},{cos_t:.6f}))")

    elements = []
    def add_box_elem(ifc_cls, predefined, name, x, y, z, dx, dy, dz, tilted=False):
        p_pt = add(f"IFCCARTESIANPOINT(({x:.3f},{y:.3f},{z:.3f}))")
        p_ax = add(f"IFCAXIS2PLACEMENT3D({p_pt},{dir_panel_z if tilted else dir_z},{dir_x})")
        loc = add(f"IFCLOCALPLACEMENT({storey_pl},{p_ax})")
        prof = add(f"IFCRECTANGLEPROFILEDEF(.AREA.,$,{ax2d},{dx:.3f},{dy:.3f})")
        solid = add(f"IFCEXTRUDEDAREASOLID({prof},{ax0},{dir_extrude},{dz:.3f})")
        srep = add(f"IFCSHAPEREPRESENTATION({sub_ctx},'Body','SweptSolid',({solid}))")
        prep = add(f"IFCPRODUCTDEFINITIONSHAPE($,$,({srep}))")
        el = add(f"{ifc_cls}('{ifc_guid()}',{oh},'{name}',$,$,{loc},{prep},$,.{predefined}.)")
        elements.append(el)

    # الأعمدة والقواعد والجسور المائلة
    for idx, col in enumerate(columns_geom, 1):
        cx, yf, yr = col["x"], col["y_front"], col["y_rear"]
        if pedestal_dim[0] > 0:
            add_box_elem("IFCFOOTING", "PAD_FOOTING", f"Pedestal_F_{idx}", cx, yf, 0.0, pedestal_dim[0], pedestal_dim[1], pedestal_dim[2])
            add_box_elem("IFCFOOTING", "PAD_FOOTING", f"Pedestal_R_{idx}", cx, yr, 0.0, pedestal_dim[0], pedestal_dim[1], pedestal_dim[2])
        add_box_elem("IFCCOLUMN", "COLUMN", f"Col_Front_{idx}", cx, yf, 0.0, 0.12, 0.12, front_h)
        add_box_elem("IFCCOLUMN", "COLUMN", f"Col_Rear_{idx}", cx, yr, 0.0, 0.12, 0.12, rear_h)
        add_box_elem("IFCBEAM", "BEAM", f"Rafter_{idx}", cx, (yf + yr) / 2.0, (front_h + rear_h) / 2.0 - 0.06, 0.10, table_sloped_len, 0.12, tilted=True)

    # الألواح الشمسية
    for p in panels_geom:
        px = p["x"] + panel["wid_m"] / 2.0
        py = p["y"] + p_h_proj / 2.0
        pz = front_h + (py - p["y_row"]) * math.tan(tilt_rad) + 0.08
        add_box_elem("IFCPLATE", "SHEET", f"PV_Panel_{p['id']}", px, py, pz, panel["wid_m"] - 0.02, panel["len_m"] - 0.02, 0.035, tilted=True)

    # ممرات الصيانة FRP
    for idx, w in enumerate(walkways_geom, 1):
        wz = front_h - 0.15 if site_type == "elevated_roof_canopy" else 0.02
        add_box_elem("IFCPLATE", "SHEET", f"FRP_Walkway_{idx}", w["x"] + w["l"] / 2.0, w["y"] + w["w"] / 2.0, wz, w["l"], w["w"], 0.04)

    if elements:
        add(f"IFCRELCONTAINEDINSPATIALSTRUCTURE('{ifc_guid()}',{oh},'PVElements',$,({','.join(elements)}),{storey})")

    header = (
        "ISO-10303-21;\n"
        "HEADER;\n"
        "FILE_DESCRIPTION(('ViewDefinition [CoordinationView]'),'2;1');\n"
        f"FILE_NAME('{project_name}.ifc','2026-12-27T00:00:00',('Engineer'),('Solar AI Platform'),'Python IFC4','SolarAI','');\n"
        "FILE_SCHEMA(('IFC4'));\n"
        "ENDSEC;\n"
        "DATA;\n"
    )
    return (header + "\n".join(lines) + "\nENDSEC;\nEND-ISO-10303-21;\n").encode("utf-8")


def build_excel_bytes():
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Engineering_BOQ"
    if lang_choice == "ar":
        ws.views.sheetView[0].rightToLeft = True
    hdr_fill = PatternFill(start_color="1E3A5F", end_color="1E3A5F", fill_type="solid")
    sub_fill = PatternFill(start_color="E8F1F8", end_color="E8F1F8", fill_type="solid")
    w_bold, bold = Font(color="FFFFFF", bold=True, size=11), Font(bold=True, size=11)

    ws.append([T["title"]])
    ws["A1"].font, ws["A1"].fill = w_bold, hdr_fill
    ws.merge_cells("A1:F1")
    ws.append([T["proj_name"], project_name, f"{T['lat']}, {T['lon']}", f"{lat}, {lon}"])
    ws.append([T["site_type"], T["sites"][site_type], T["sys_type"], T["systems"][sys_type]])
    ws.append([T["panel"], panel["name"], T["inverter"], f"{num_inverters}x {inv['name']}"])
    ws.append([T["kpi_dc"], f"{actual_dc_kwp} kWp ({total_panels} panels)", "Strings (IEC 62548)", f"{num_strings} x {ideal_per_str} (Voc_cold={round(voc_cold*ideal_per_str,1)}V)"])
    ws.append([])
    ws.append(T["boq_cols"])
    hr = ws.max_row
    for ci in range(1, 7):
        ws.cell(hr, ci).fill, ws.cell(hr, ci).font = hdr_fill, w_bold
    for r in boq_rows:
        ws.append([r[0], r[1], r[2], r[3], r[4], round(r[3] * r[4], 2)])
    ws.append([T["kpi_cost"], "", "", "", currency, grand_total])
    tr = ws.max_row
    for ci in range(1, 7):
        ws.cell(tr, ci).fill, ws.cell(tr, ci).font = sub_fill, bold
    for col_l, w in zip(["A", "B", "C", "D", "E", "F"], [26, 48, 10, 12, 16, 18]):
        ws.column_dimensions[col_l].width = w
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


# ==============================================================================
# 7. الواجهة الرئيسية + أزرار التحميل الثلاثة (AutoCAD / Revit / Excel)
# ==============================================================================
st.title(T["title"])
st.caption(T["subtitle"])

m1, m2, m3, m4 = st.columns(4)
m1.metric(T["kpi_panels"], f"{total_panels} pcs", f"Max Fit: {max_panels_roof}")
m2.metric(T["kpi_dc"], f"{actual_dc_kwp} kWp", f"DC/AC: {dc_ac_ratio} ({num_inverters}x Inv)")
m3.metric(T["kpi_yield"], f"{annual_yield_kwh:,.0f} kWh/yr", f"PSH: {psh} ({climate_src})")
m4.metric(T["kpi_cost"], f"{grand_total:,.0f} {currency}", f"Tilt: {tilt_deg}° | Pitch: {row_pitch}m")

dl1, dl2, dl3 = st.columns(3)
dl1.download_button(T["dl_dxf"], data=build_dxf_bytes(), file_name=f"{project_name}_AutoCAD.dxf", mime="application/dxf", use_container_width=True)
dl2.download_button(T["dl_ifc"], data=build_ifc_bytes(), file_name=f"{project_name}_Revit_BIM.ifc", mime="application/octet-stream", use_container_width=True)
dl3.download_button(T["dl_xlsx"], data=build_excel_bytes(), file_name=f"{project_name}_BOQ_{lang_choice.upper()}.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True)

tab_map, tab_3d, tab_2d, tab_boq = st.tabs([T["tab_map"], T["tab_3d"], T["tab_2d"], T["tab_boq"]])

# الحمولة المشتركة للـ 3D والـ 2D (مع صور القمر الصناعي الحقيقية للموقع)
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
}

# --- التبويب 1: خريطة الأقمار الصناعية ---
with tab_map:
    st.info(T["map_hint"])
    fmap = folium.Map(location=[lat, lon], zoom_start=19, max_zoom=21, tiles=None)
    folium.TileLayer(tiles="https://mt1.google.com/vt/lyrs=y&x={x}&y={y}&z={z}", attr="Google Satellite", name="Google Satellite", max_zoom=21).add_to(fmap)
    folium.TileLayer(tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}", attr="Esri", name="Esri Satellite", max_zoom=20).add_to(fmap)
    folium.Marker([lat, lon], tooltip=f"{lat}, {lon}").add_to(fmap)
    Draw(export=False, draw_options={"polyline": False, "circle": False, "circlemarker": False, "marker": False, "polygon": True, "rectangle": True}).add_to(fmap)
    folium.LayerControl().add_to(fmap)

    map_out = st_folium(fmap, height=500, width="100%", returned_objects=["last_active_drawing"])
    drawn_info = extract_dims_from_geojson(map_out.get("last_active_drawing") if map_out else None)
    if drawn_info:
        st.success(
            f"**{T['drawn_detected']}** — {T['len_m']}: **{drawn_info['length_m']} m** | "
            f"{T['wid_m']}: **{drawn_info['width_m']} m** | {T['area']}: **{drawn_info['area_m2']} m²** | "
            f"{T['bearing']}: **{drawn_info['rot_deg']}°**"
        )
        if st.button(T["apply_drawn"], type="primary"):
            st.session_state.lat = drawn_info["lat"]
            st.session_state.lon = drawn_info["lon"]
            st.session_state.land_l = drawn_info["length_m"]
            st.session_state.land_w = drawn_info["width_m"]
            st.session_state.site_rot = drawn_info["rot_deg"]
            st.rerun()

# --- التبويب 2: المحاكاة 3D على الطبيعة فوق صورة القمر الصناعي الحقيقية + محاكي الظلال ---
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
        button:hover { background:#2563eb; border-color:#3b82f6; }
        #sunbar { position:absolute; bottom:12px; left:50%; transform:translateX(-50%); background:rgba(15,23,42,0.92); color:#f8fafc; padding:10px 16px; border-radius:10px; border:1px solid #334155; display:flex; align-items:center; gap:12px; z-index:10; font-size:12px; flex-wrap:wrap; }
        #inspect { position:absolute; top:10px; right:10px; background:rgba(15,23,42,0.92); color:#e2e8f0; padding:10px 14px; border-radius:8px; border-left:4px solid #22c55e; font-size:12px; display:none; max-width:260px; z-index:10; }
      </style>
      <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
      <script src="https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/controls/OrbitControls.js"></script>
    </head>
    <body>
      <div id="hud">
        <button onclick="setIsoView()">🧊 3D Iso</button>
        <button onclick="setTopView()">🗺️ Top View</button>
        <button onclick="togglePanels()">☀️ Panels On/Off</button>
        <button onclick="toggleSat()">🛰️ Real Satellite On/Off</button>
      </div>
      <div id="inspect"></div>
      <div id="sunbar">
        <span>☀️ <b>Sun Shadow Simulation:</b></span>
        <select id="season" onchange="updateSun()" style="background:#0f172a;color:#fff;border:1px solid #475569;border-radius:4px;padding:3px;">
          <option value="-23.45">Winter Solstice (Dec 21 - Worst Shadow)</option>
          <option value="0" selected>Equinox (Mar/Sep 21)</option>
          <option value="23.45">Summer Solstice (Jun 21)</option>
        </select>
        <input id="sunHour" type="range" min="6.5" max="17.5" step="0.25" value="10.5" oninput="updateSun()" style="width:170px;" />
        <span id="hourLbl" style="min-width:65px;font-weight:bold;color:#facc15;">10:30 AM</span>
      </div>
      <script>
        const D = __SCENE_DATA__;
        const scene = new THREE.Scene();
        scene.background = new THREE.Color(0x87ceeb);
        scene.fog = new THREE.Fog(0xdbeafe, 120, 420);

        const camera = new THREE.PerspectiveCamera(45, window.innerWidth / window.innerHeight, 0.2, 1200);
        const renderer = new THREE.WebGLRenderer({ antialias: true });
        renderer.setSize(window.innerWidth, window.innerHeight);
        renderer.shadowMap.enabled = true;
        renderer.shadowMap.type = THREE.PCFSoftShadowMap;
        document.body.appendChild(renderer.domElement);

        const controls = new THREE.OrbitControls(camera, renderer.domElement);
        controls.enableDamping = true;
        controls.maxPolarAngle = Math.PI / 2 - 0.02;

        scene.add(new THREE.HemisphereLight(0xffffff, 0x7c6f5b, 0.65));
        const sun = new THREE.DirectionalLight(0xfffbeb, 1.35);
        sun.castShadow = true;
        const sc = Math.max(45, Math.max(D.landL, D.landW) * 1.1);
        sun.shadow.camera.left = -sc; sun.shadow.camera.right = sc;
        sun.shadow.camera.top = sc; sun.shadow.camera.bottom = -sc;
        sun.shadow.camera.near = 1; sun.shadow.camera.far = 300;
        sun.shadow.mapSize.set(2048, 2048);
        sun.shadow.bias = -0.0005;
        scene.add(sun);

        // 1. الأرض المحيطة بصورة القمر الصناعي الحقيقية للموقع (1:1 بالمتر)
        const texLoader = new THREE.TextureLoader();
        const groundY = D.isRoof ? -D.bldgH : 0.0;
        const groundMat = new THREE.MeshStandardMaterial({ color: 0xb8a994, roughness: 0.95 });
        let satTexLoaded = null;
        if (D.groundImg) {
          satTexLoaded = texLoader.load(D.groundImg);
          satTexLoaded.anisotropy = 8;
          groundMat.map = satTexLoaded;
          groundMat.color.setHex(0xffffff);
        }
        const groundPlane = new THREE.Mesh(new THREE.PlaneGeometry(D.groundSpanM, D.groundSpanM), groundMat);
        groundPlane.rotation.x = -Math.PI / 2;
        groundPlane.position.y = groundY - 0.03;
        groundPlane.receiveShadow = true;
        scene.add(groundPlane);

        // سهم الشمال الجغرافي (-Z)
        scene.add(new THREE.ArrowHelper(new THREE.Vector3(0, 0, -1), new THREE.Vector3(-D.landL/2 - 3, 0.3, 0), 5, 0xef4444, 1.4, 0.9));

        // مجموعة الموقع (تأخذ دوران السطح الحقيقي فوق صورة القمر)
        const siteGroup = new THREE.Group();
        siteGroup.rotation.y = THREE.MathUtils.degToRad(D.siteRotDeg);
        scene.add(siteGroup);

        // 2. المبنى الحقيقي المجسم (عند العمل على سطح مبنى) مكسو بصورة سطحه الفعلية من القمر الصناعي
        if (D.isRoof && D.bldgH > 0.1) {
          const wallMat = new THREE.MeshStandardMaterial({ color: 0xd6cfc2, roughness: 0.9 });
          const roofTopMat = new THREE.MeshStandardMaterial({ color: 0xcbd5e1, roughness: 0.9 });
          if (D.roofImg) {
            const rTex = texLoader.load(D.roofImg);
            rTex.anisotropy = 8;
            roofTopMat.map = rTex;
            roofTopMat.color.setHex(0xffffff);
          }
          const bldgMesh = new THREE.Mesh(
            new THREE.BoxGeometry(D.landL, D.bldgH, D.landW),
            [wallMat, wallMat, roofTopMat, wallMat, wallMat, wallMat]
          );
          bldgMesh.position.y = -D.bldgH / 2;
          bldgMesh.castShadow = true;
          bldgMesh.receiveShadow = true;
          siteGroup.add(bldgMesh);
        }

        // إطار السطح الأخضر
        const bLine = new THREE.LineSegments(
          new THREE.EdgesGeometry(new THREE.BoxGeometry(D.landL, 0.25, D.landW)),
          new THREE.LineBasicMaterial({ color: 0x22c55e })
        );
        bLine.position.y = 0.05;
        siteGroup.add(bLine);

        // غرفة بيت الدرج / العائق
        const pickables = [];
        if (D.isRoof && D.obs.l > 0 && D.obs.w > 0) {
          const stBox = new THREE.Mesh(
            new THREE.BoxGeometry(D.obs.l, D.stairH, D.obs.w),
            new THREE.MeshStandardMaterial({ color: 0xcbd5e1, roughness: 0.85 })
          );
          stBox.position.set(D.obs.x + D.obs.l/2 - D.landL/2, D.stairH/2, D.landW/2 - (D.obs.y + D.obs.w/2));
          stBox.castShadow = true; stBox.receiveShadow = true;
          stBox.userData = { info: `<b>Staircase / Obstacle</b><br>Size: ${D.obs.l}m × ${D.obs.w}m<br>Height: ${D.stairH}m` };
          siteGroup.add(stBox);
          pickables.push(stBox);
        }

        const matSteel = new THREE.MeshStandardMaterial({ color: 0xcbd5e1, metalness: 0.65, roughness: 0.35 });
        const matConc = new THREE.MeshStandardMaterial({ color: 0x64748b, roughness: 0.9 });
        const matWalk = new THREE.MeshStandardMaterial({ color: 0xfacc15, roughness: 0.7 });
        const matPanel = new THREE.MeshStandardMaterial({ color: 0x0b1f3f, metalness: 0.55, roughness: 0.18 });

        // 3. الأعمدة والقواعد والجسور
        D.columns.forEach((c, idx) => {
          const x3 = c.x - D.landL / 2;
          const zF = D.landW / 2 - c.y_front;
          const zR = D.landW / 2 - c.y_rear;

          if (D.pedestal[0] > 0) {
            const pGeo = new THREE.BoxGeometry(D.pedestal[0], D.pedestal[2], D.pedestal[1]);
            [zF, zR].forEach(z => {
              const pm = new THREE.Mesh(pGeo, matConc);
              pm.position.set(x3, D.pedestal[2]/2, z);
              pm.castShadow = true; pm.receiveShadow = true;
              pm.userData = { info: `<b>Concrete Pedestal #${idx+1}</b><br>Dim: ${D.pedestal[0]}×${D.pedestal[1]}×${D.pedestal[2]}m` };
              siteGroup.add(pm); pickables.push(pm);
            });
          }

          const cf = new THREE.Mesh(new THREE.BoxGeometry(0.12, D.frontH, 0.12), matSteel);
          cf.position.set(x3, D.frontH/2, zF); cf.castShadow = true;
          cf.userData = { info: `<b>Front Column #${idx+1}</b><br>Height: ${D.frontH}m<br>Profile: HDG 120×120` };
          siteGroup.add(cf); pickables.push(cf);

          const cr = new THREE.Mesh(new THREE.BoxGeometry(0.12, D.rearH, 0.12), matSteel);
          cr.position.set(x3, D.rearH/2, zR); cr.castShadow = true;
          cr.userData = { info: `<b>Rear Column #${idx+1}</b><br>Height: ${D.rearH}m<br>Profile: HDG 120×120` };
          siteGroup.add(cr); pickables.push(cr);

          const rafter = new THREE.Mesh(new THREE.BoxGeometry(0.10, 0.12, D.tableSlopedLen), matSteel);
          rafter.position.set(x3, (D.frontH + D.rearH)/2, (zF + zR)/2);
          rafter.rotation.x = D.tiltRad; rafter.castShadow = true;
          rafter.userData = { info: `<b>Main Rafter #${idx+1}</b><br>Sloped Len: ${D.tableSlopedLen.toFixed(2)}m<br>Tilt: ${D.tiltDeg}°` };
          siteGroup.add(rafter); pickables.push(rafter);
        });

        // 4. ممرات الصيانة FRP
        D.walkways.forEach((w, idx) => {
          const wm = new THREE.Mesh(new THREE.BoxGeometry(w.l, 0.045, w.w), matWalk);
          wm.position.set(w.x + w.l/2 - D.landL/2, D.siteType === "elevated_roof_canopy" ? D.frontH - 0.15 : 0.04, D.landW/2 - (w.y + w.w/2));
          wm.receiveShadow = true;
          wm.userData = { info: `<b>FRP Walkway #${idx+1}</b><br>Length: ${w.l}m × Width: ${w.w}m` };
          siteGroup.add(wm); pickables.push(wm);
        });

        // 5. الألواح الشمسية
        const panelsGroup = new THREE.Group();
        const pGeo = new THREE.BoxGeometry(D.panelW - 0.02, 0.035, D.panelL - 0.02);
        const eGeo = new THREE.EdgesGeometry(pGeo);
        const eMat = new THREE.LineBasicMaterial({ color: 0x60a5fa });
        D.panels.forEach(p => {
          const x3 = (p.x + D.panelW/2) - D.landL/2;
          const yCenter2D = p.y + D.panelProjH/2;
          const z3 = D.landW/2 - yCenter2D;
          const y3 = D.frontH + (yCenter2D - p.y_row) * Math.tan(D.tiltRad) + 0.09;
          const mesh = new THREE.Mesh(pGeo, matPanel);
          mesh.position.set(x3, y3, z3);
          mesh.rotation.x = D.tiltRad;
          mesh.castShadow = true; mesh.receiveShadow = true;
          mesh.add(new THREE.LineSegments(eGeo, eMat));
          mesh.userData = { info: `<b>Solar Panel #P${p.id}</b><br>Size: ${D.panelL}×${D.panelW}m<br>Tilt: ${D.tiltDeg}° | Pitch: ${D.rowPitch}m` };
          panelsGroup.add(mesh); pickables.push(mesh);
        });
        siteGroup.add(panelsGroup);

        // محاكاة موقع الشمس والظلال الفعلية حسب خط العرض والساعة والفصل
        function updateSun() {
          const hr = parseFloat(document.getElementById("sunHour").value);
          const decl = parseFloat(document.getElementById("season").value) * Math.PI / 180;
          const phi = D.lat * Math.PI / 180;
          const H = (hr - 12.0) * 15.0 * Math.PI / 180;
          const sinAlt = Math.sin(phi)*Math.sin(decl) + Math.cos(phi)*Math.cos(decl)*Math.cos(H);
          const alt = Math.max(0.12, Math.asin(Math.max(-1, Math.min(1, sinAlt))));
          const cosAz = (Math.sin(decl) - Math.sin(phi)*Math.sin(alt)) / (Math.cos(phi)*Math.cos(alt) + 1e-6);
          let az = Math.acos(Math.max(-1, Math.min(1, cosAz)));
          if (hr > 12.0) az = 2 * Math.PI - az;
          const R = 95;
          sun.position.set(R * Math.cos(alt) * Math.sin(az), R * Math.sin(alt), -R * Math.cos(alt) * Math.cos(az));
          const hh = Math.floor(hr), mm = Math.round((hr - hh) * 60);
          const ap = hh >= 12 ? "PM" : "AM";
          const h12 = ((hh + 11) % 12) + 1;
          document.getElementById("hourLbl").innerText = `${h12}:${mm < 10 ? '0'+mm : mm} ${ap}`;
        }
        updateSun();

        // النقر على أي عنصر لفحص مقاساته
        const raycaster = new THREE.Raycaster(), mouse = new THREE.Vector2();
        renderer.domElement.addEventListener("pointerdown", e => {
          const rect = renderer.domElement.getBoundingClientRect();
          mouse.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
          mouse.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
          raycaster.setFromCamera(mouse, camera);
          const hits = raycaster.intersectObjects(pickables, false);
          const box = document.getElementById("inspect");
          if (hits.length > 0 && hits[0].object.userData.info) {
            box.innerHTML = hits[0].object.userData.info;
            box.style.display = "block";
          } else {
            box.style.display = "none";
          }
        });

        const maxDim = Math.max(D.landL, D.landW);
        function setIsoView() { camera.position.set(-maxDim*0.75, maxDim*0.6 + D.frontH, maxDim*0.85); controls.target.set(0, D.frontH/2, 0); controls.update(); }
        function setTopView() { camera.position.set(0, maxDim*1.4 + D.frontH, 0.01); controls.target.set(0, 0, 0); controls.update(); }
        function togglePanels() { panelsGroup.visible = !panelsGroup.visible; }
        let satOn = true;
        function toggleSat() { satOn = !satOn; groundPlane.visible = satOn; }
        setIsoView();

        window.addEventListener("resize", () => {
          camera.aspect = window.innerWidth / window.innerHeight;
          camera.updateProjectionMatrix();
          renderer.setSize(window.innerWidth, window.innerHeight);
        });
        (function animate() { requestAnimationFrame(animate); controls.update(); renderer.render(scene, camera); })();
      </script>
    </body>
    </html>
    """.replace("__SCENE_DATA__", json.dumps(scene_payload))
    components.html(three_html, height=580)

# --- التبويب 3: محرر المخطط 2D CAD التفاعلي فوق صورة القمر الصناعي الحقيقية ---
with tab_2d:
    st.info(T["edit_hint_2d"])
    cad2d_html = """
    <!DOCTYPE html>
    <html>
    <head>
      <meta charset="utf-8" />
      <style>
        body { margin:0; overflow:hidden; background:#0f172a; font-family:Tahoma,sans-serif; color:#fff; user-select:none; }
        #bar { position:absolute; top:8px; left:8px; right:8px; z-index:10; background:rgba(15,23,42,0.92); padding:8px 12px; border-radius:8px; border:1px solid #334155; display:flex; flex-wrap:wrap; gap:10px; align-items:center; font-size:12px; }
        label { display:flex; align-items:center; gap:4px; cursor:pointer; }
        button { background:#2563eb; color:#fff; border:none; padding:5px 10px; border-radius:5px; cursor:pointer; font-weight:bold; font-size:12px; }
        #selOut { position:absolute; bottom:10px; left:10px; right:10px; background:rgba(15,23,42,0.92); padding:8px 12px; border-radius:8px; border:1px solid #334155; font-size:12px; display:flex; justify-content:space-between; align-items:center; gap:10px; }
        canvas { display:block; width:100vw; height:100vh; cursor:grab; }
      </style>
    </head>
    <body>
      <div id="bar">
        <label><input type="checkbox" id="lySat" checked onchange="draw()"> 🛰️ Satellite</label>
        <label>Opacity <input type="range" id="satOp" min="0" max="1" step="0.05" value="0.75" oninput="draw()" style="width:70px;"></label>
        <label><input type="checkbox" id="lyPan" checked onchange="draw()"> ☀️ Panels</label>
        <label><input type="checkbox" id="lyWalk" checked onchange="draw()"> 🟨 Walkways</label>
        <label><input type="checkbox" id="lyCols" checked onchange="draw()"> ⬛ Columns</label>
        <label><input type="checkbox" id="lyObs" checked onchange="draw()"> 🟥 Obstacle</label>
        <label><input type="checkbox" id="lyDims" checked onchange="draw()"> 📏 Dimensions</label>
        <button onclick="resetView()">🎯 Fit</button>
        <button onclick="savePng()" style="background:#059669;">📥 Save PNG</button>
      </div>
      <canvas id="c"></canvas>
      <div id="selOut">
        <span id="clickedInfo">Click any panel to mark for removal | Scroll: Zoom | Drag: Pan</span>
        <span id="copyBox" style="color:#facc15;font-weight:bold;"></span>
      </div>
      <script>
        const D = __SCENE_DATA__;
        const cvs = document.getElementById("c"), ctx = cvs.getContext("2d");
        let cam = { x: 0, y: 0, s: 18 };
        let drag = false, ds = { x: 0, y: 0 }, moved = false;
        const markedRemove = new Set(D.excludedIds || []);
        const roofImg = new Image();
        let imgReady = false;
        if (D.roofImg) { roofImg.onload = () => { imgReady = true; draw(); }; roofImg.src = D.roofImg; }

        function resize() { cvs.width = window.innerWidth; cvs.height = window.innerHeight; resetView(); }
        function resetView() {
          const pad = 120;
          cam.s = Math.min((cvs.width - pad) / D.landL, (cvs.height - pad - 40) / D.landW);
          cam.x = (cvs.width - D.landL * cam.s) / 2;
          cam.y = (cvs.height + D.landW * cam.s) / 2 + 12;
          draw();
        }
        const sx = x => cam.x + x * cam.s;
        const sy = y => cam.y - y * cam.s;

        function drawDimLine(x1, y1, x2, y2, txt, off) {
          const dx = x2 - x1, dy = y2 - y1, len = Math.hypot(dx, dy);
          if (len < 0.01) return;
          const nx = -dy / len, ny = dx / len;
          const ax = x1 + nx * off, ay = y1 + ny * off, bx = x2 + nx * off, by = y2 + ny * off;
          ctx.strokeStyle = "#ef4444"; ctx.lineWidth = 1.6;
          ctx.beginPath(); ctx.moveTo(sx(ax), sy(ay)); ctx.lineTo(sx(bx), sy(by)); ctx.stroke();
          ctx.strokeStyle = "rgba(239,68,68,0.5)"; ctx.lineWidth = 1;
          ctx.beginPath(); ctx.moveTo(sx(x1), sy(y1)); ctx.lineTo(sx(ax), sy(ay)); ctx.moveTo(sx(x2), sy(y2)); ctx.lineTo(sx(bx), sy(by)); ctx.stroke();
          const mx = (ax + bx) / 2, my = (ay + by) / 2;
          ctx.font = "bold 12px Tahoma"; ctx.textAlign = "center"; ctx.textBaseline = "middle";
          const tw = ctx.measureText(txt).width;
          ctx.fillStyle = "rgba(15,23,42,0.88)"; ctx.fillRect(sx(mx) - tw/2 - 5, sy(my) - 9, tw + 10, 18);
          ctx.fillStyle = "#fca5a5"; ctx.fillText(txt, sx(mx), sy(my));
        }

        function draw() {
          ctx.fillStyle = "#0f172a"; ctx.fillRect(0, 0, cvs.width, cvs.height);
          // 1. صورة القمر الصناعي الحقيقية للسطح
          if (document.getElementById("lySat").checked && imgReady) {
            ctx.save();
            ctx.globalAlpha = parseFloat(document.getElementById("satOp").value);
            ctx.drawImage(roofImg, sx(0), sy(D.landW), D.landL * cam.s, D.landW * cam.s);
            ctx.restore();
          }
          // حدود السطح والارتداد
          ctx.strokeStyle = "#22c55e"; ctx.lineWidth = 2.5;
          ctx.strokeRect(sx(0), sy(D.landW), D.landL * cam.s, D.landW * cam.s);
          ctx.setLineDash([6, 4]); ctx.strokeStyle = "#94a3b8"; ctx.lineWidth = 1.2;
          ctx.strokeRect(sx(D.setback), sy(D.landW - D.setback), (D.landL - 2*D.setback)*cam.s, (D.landW - 2*D.setback)*cam.s);
          ctx.setLineDash([]);

          // العائق / بيت الدرج
          if (document.getElementById("lyObs").checked && D.isRoof && D.obs.l > 0 && D.obs.w > 0) {
            ctx.fillStyle = "rgba(239,68,68,0.42)";
            ctx.fillRect(sx(D.obs.x), sy(D.obs.y + D.obs.w), D.obs.l * cam.s, D.obs.w * cam.s);
            ctx.strokeStyle = "#ef4444"; ctx.lineWidth = 2;
            ctx.strokeRect(sx(D.obs.x), sy(D.obs.y + D.obs.w), D.obs.l * cam.s, D.obs.w * cam.s);
            ctx.fillStyle = "#fff"; ctx.font = "bold 11px Tahoma"; ctx.textAlign = "center";
            ctx.fillText(`Staircase (${D.obs.l}×${D.obs.w}m)`, sx(D.obs.x + D.obs.l/2), sy(D.obs.y + D.obs.w/2));
          }

          // ممرات الصيانة
          if (document.getElementById("lyWalk").checked) {
            D.walkways.forEach(w => {
              ctx.fillStyle = "rgba(250,204,21,0.55)";
              ctx.fillRect(sx(w.x), sy(w.y + w.w), w.l * cam.s, w.w * cam.s);
              ctx.strokeStyle = "#eab308"; ctx.lineWidth = 1;
              ctx.strokeRect(sx(w.x), sy(w.y + w.w), w.l * cam.s, w.w * cam.s);
            });
          }

          // الألواح الشمسية (قابلة للنقر)
          if (document.getElementById("lyPan").checked) {
            D.panels.forEach(p => {
              const removed = markedRemove.has(p.id);
              ctx.fillStyle = removed ? "rgba(239,68,68,0.6)" : "rgba(15,43,92,0.88)";
              ctx.fillRect(sx(p.x), sy(p.y + D.panelProjH), D.panelW * cam.s, D.panelProjH * cam.s);
              ctx.strokeStyle = removed ? "#fecaca" : "#60a5fa"; ctx.lineWidth = 1;
              ctx.strokeRect(sx(p.x), sy(p.y + D.panelProjH), D.panelW * cam.s, D.panelProjH * cam.s);
              if (cam.s > 13) {
                ctx.fillStyle = "#e2e8f0"; ctx.font = "bold 9px Tahoma"; ctx.textAlign = "center"; ctx.textBaseline = "middle";
                ctx.fillText(`P${p.id}`, sx(p.x + D.panelW/2), sy(p.y + D.panelProjH/2));
              }
            });
          }

          // القواعد والأعمدة
          if (document.getElementById("lyCols").checked) {
            const pw = Math.max(0.25, D.pedestal[0]);
            D.columns.forEach(c => {
              [c.y_front, c.y_rear].forEach(cy => {
                ctx.fillStyle = "#f97316";
                ctx.fillRect(sx(c.x - pw/2), sy(cy + pw/2), pw * cam.s, pw * cam.s);
              });
            });
          }

          // الأبعاد الهندسية
          if (document.getElementById("lyDims").checked) {
            drawDimLine(0, D.landW, D.landL, D.landW, `Length: ${D.landL.toFixed(2)} m`, 1.4);
            drawDimLine(D.landL, 0, D.landL, D.landW, `Width: ${D.landW.toFixed(2)} m`, -1.6);
            drawDimLine(0, 0, D.setback, 0, `Setback ${D.setback}m`, -1.1);
            if (D.walkways.length > 0) {
              const w0 = D.walkways[0];
              drawDimLine(0, w0.y, 0, w0.y + w0.w, `Walkway: ${D.walkwayW}m`, 2.0);
            }
            if (D.columns.length > 1) {
              drawDimLine(D.columns[0].x, 0, D.columns[0].x, D.rowPitch, `Pitch: ${D.rowPitch}m`, -1.2);
            }
          }
        }

        cvs.addEventListener("pointerdown", e => { drag = true; moved = false; ds = { x: e.clientX - cam.x, y: e.clientY - cam.y }; });
        window.addEventListener("pointerup", e => {
          if (drag && !moved) {
            const rect = cvs.getBoundingClientRect();
            const wx = (e.clientX - rect.left - cam.x) / cam.s;
            const wy = (cam.y - (e.clientY - rect.top)) / cam.s;
            for (const p of D.panels) {
              if (wx >= p.x && wx <= p.x + D.panelW && wy >= p.y && wy <= p.y + D.panelProjH) {
                if (markedRemove.has(p.id)) markedRemove.delete(p.id); else markedRemove.add(p.id);
                const list = Array.from(markedRemove).sort((a,b)=>a-b).join(", ");
                document.getElementById("copyBox").innerText = list ? `Paste in Sidebar Exclude Box: ${list}` : "";
                draw(); break;
              }
            }
          }
          drag = false;
        });
        window.addEventListener("pointermove", e => {
          if (!drag) return;
          if (Math.hypot(e.clientX - ds.x - cam.x, e.clientY - ds.y - cam.y) > 4) moved = true;
          cam.x = e.clientX - ds.x; cam.y = e.clientY - ds.y; draw();
        });
        cvs.addEventListener("wheel", e => {
          e.preventDefault();
          const f = e.deltaY < 0 ? 1.12 : 0.89;
          const ns = Math.max(4, Math.min(120, cam.s * f));
          const af = ns / cam.s;
          cam.x = e.clientX - (e.clientX - cam.x) * af;
          cam.y = e.clientY - (e.clientY - cam.y) * af;
          cam.s = ns; draw();
        }, { passive: false });

        function savePng() { const a = document.createElement("a"); a.download = "Solar_2D_CAD_Plan.png"; a.href = cvs.toDataURL(); a.click(); }
        window.addEventListener("resize", resize);
        resize();
      </script>
    </body>
    </html>
    """.replace("__SCENE_DATA__", json.dumps(scene_payload))
    components.html(cad2d_html, height=580)

# --- التبويب 4: التقرير الهندسي وجدول الكميات ---
with tab_boq:
    c1, c2 = st.columns(2)
    c1.info(f"**{T['climate_box']}**\n\n- **Coords:** `{lat}, {lon}` ({climate_src})\n- **PSH:** `{psh} kWh/m²/day`\n- **Temp (Min/Max):** `{t_min}°C / {t_max}°C`\n- **Design Wind:** `{design_wind_kmh} km/h`")
    c2.success(f"**Electrical & Structural Summary**\n\n- **Strings:** `{num_strings} × {ideal_per_str} panels` (`Voc_cold = {round(voc_cold*ideal_per_str,1)}V <= {inv['max_dc_v']}V`)\n- **Heights:** Front `{front_h}m` / Rear `{rear_h}m` | Pitch `{row_pitch}m`\n- **Concrete:** `{concrete_vol} m³` | **Steel:** `{steel_wt_kg} kg`")

    table_data = [{T["boq_cols"][0]: r[0], T["boq_cols"][1]: r[1], T["boq_cols"][2]: r[2], T["boq_cols"][3]: r[3], f"{T['boq_cols'][4]} ({currency})": r[4], f"{T['boq_cols'][5]} ({currency})": round(r[3]*r[4], 2)} for r in boq_rows]
    st.dataframe(table_data, use_container_width=True, hide_index=True)
    st.markdown(f"### 💰 {T['kpi_cost']}: **{grand_total:,.2f} {currency}**")
