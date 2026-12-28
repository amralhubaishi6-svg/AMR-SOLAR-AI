import base64
import json
import streamlit as st
import streamlit.components.v1 as components
import folium
from folium.plugins import Draw
from streamlit_folium import st_folium

from branding_svg import build_logo_svg, get_logo_data_uri
from pdf_intake_engine import generate_client_intake_pdf, analyze_uploaded_pdf
from codes_engine import PANELS_DB, INVERTERS_DB, METALS_DB, MOUNTING_MODES, run_engineering_design
from context_1000m import parse_coords_text, fetch_nasa_climate, fetch_dual_satellite, fetch_context_1000m, compute_polygon_metrics
from ai_architect import auto_inspect_site, apply_natural_language_prompt, run_code_audit
from cad_bim_export import SVG_DETAILS, build_dxf_bytes, build_ifc_bytes, build_excel_bytes

st.set_page_config(page_title="Amr Mohammed — Solar AI Engineering Platform v5.0", page_icon="☀️", layout="wide")

# ==============================================================================
# 1. القاموس ثنائي اللغة (EN افتراضي / AR اختياري)
# ==============================================================================
TRANS = {
    "en": {
        "title": "Solar AI Engineering Platform v5.0",
        "subtitle": "1000m Real-World 3D Context • AI Prompt-to-Design • Trackers & Fixed • Thermal Splits • PDF Intake & Analyzer • AutoCAD & Revit",
        "prompt_lbl": "💬 AI Design Consultant Command (Arabic or English — e.g. '150 kWp hybrid, Magnelis, split into 3 blocks, 1P tracker')",
        "prompt_btn": "✨ Apply AI Design Modification",
        "tab_map": "🛰️ 1. Satellite Map (Click / Draw)",
        "tab_3d": "🧊 2. 3D Site (1000m Surroundings & Inspector)",
        "tab_2d": "📐 3. 2D CAD Editor & Section",
        "tab_pdf": "📄 4. PDF Project Analyzer & Client Intake Form",
        "tab_boq": "📊 5. Code Audit Report & BOQ",
        "sites": {
            "ground_mount": "Open / Agricultural Land (Default 100 kWp On-Grid)",
            "metal_hangar": "Metal Hangar / Warehouse (Zero Concrete — S-5! Clamps)",
            "concrete_roof": "Concrete Building Roof (Precast Ballast + EPDM)",
            "elevated_roof_canopy": "Elevated Roof Canopy (Above Staircase + X-Bracing)",
            "carport": "Solar Carport Parking (Heavy Cantilever + Footings)",
        },
        "systems": {"on_grid": "On-Grid (Grid-Tied)", "hybrid": "Hybrid HV (Grid + LiFePO4)", "off_grid": "Off-Grid Standalone", "solar_pumping": "Solar Water Pumping"},
        "fill_modes": {"auto_baseline": "Auto Baseline (100 kWp Land / Max Roof)", "fill_max_roof": "Fill Maximum Site Area", "target_capacity": "Fixed Target Capacity (kWp)"},
        "dl_dxf": "📐 AutoCAD (.DXF)", "dl_ifc": "🏗️ Revit BIM (.IFC)", "dl_xlsx": "📑 Excel BOQ (.XLSX)",
    },
    "ar": {
        "title": "منصة التصميم الهندسي الذكي للطاقة الشمسية v5.0",
        "subtitle": "محاكاة 3D بمحيط 1000م حقيقي • تعديل بالوصف النصي (عربي/إنجليزي) • متتبع شمسي وثابت • تحليل واستمارات PDF • AutoCAD وRevit",
        "prompt_lbl": "💬 وجّه المهندس الذكي بالوصف (عربي أو إنجليزي — مثلاً: 'اجعلها 150 كيلووات هجين، معدن ماجنيليس، جزئها إلى 3 بلوكات، متتبع 1P')",
        "prompt_btn": "✨ تنفيذ التعديل بالذكاء الاصطناعي",
        "tab_map": "🛰️ 1. خريطة الأقمار (انقر أو ارسم)",
        "tab_3d": "🧊 2. المحاكاة 3D بمحيط 1000م وفحص الأجزاء",
        "tab_2d": "📐 3. محرر 2D CAD والقطاع الجانبي",
        "tab_pdf": "📄 4. تحليل ملفات PDF واستمارة العميل",
        "tab_boq": "📊 5. تقرير تدقيق الأكواد وجدول الكميات",
        "sites": {
            "ground_mount": "أرض مفتوحة / زراعية (نموذج أولي 100 كيلووات أون جريد)",
            "metal_hangar": "هنجر / مستودع معدني (بدون خرسانة — مشابك S-5!)",
            "concrete_roof": "سطح مبنى خرساني (بلوكات ثقل Ballast + EPDM)",
            "elevated_roof_canopy": "مظلة سطح مرتفعة (فوق بيت الدرج + شدادات X-Bracing)",
            "carport": "مظلات مواقف سيارات (إطارات كابولية ثقيلة + قواعد ضخمة)",
        },
        "systems": {"on_grid": "مرتبط بالشبكة (On-Grid)", "hybrid": "هجين عالي الجهد (شبكة + بطاريات)", "off_grid": "منفصل عن الشبكة (Off-Grid)", "solar_pumping": "محطة ضخ مياه شمسية"},
        "fill_modes": {"auto_baseline": "نموذج أولي ذكي (100kW للأرض / ملء السطح)", "fill_max_roof": "ملء كامل مساحة الموقع", "target_capacity": "قدرة محددة (kWp)"},
        "dl_dxf": "📐 تحميل AutoCAD (.DXF)", "dl_ifc": "🏗️ تحميل Revit (.IFC)", "dl_xlsx": "📑 تحميل Excel (.XLSX)",
    },
}

# ==============================================================================
# 2. تهيئة حالة الجلسة (Session State)
# ==============================================================================
DEFAULTS = {
    "lat": 21.10317, "lon": 39.24950, "land_l": 50.0, "land_w": 32.0, "site_rot": 0.0,
    "site_type": "ground_mount", "system_type": "on_grid", "mounting_mode": "fixed_optimal",
    "metal_type": "magnelis_zm310", "exposure": "C", "bldg_h": 0.0, "stair_h": 3.0, "stair_clr": 0.3,
    "stair_mode": "canopy_over", "fill_mode": "auto_baseline", "target_kwp": 100.0, "battery_kwh": 0.0,
    "design_mode": "auto_best", "panel_key": "AIKO_665W_MDE72Dw", "inverter_key": "Sungrow_110kW_OnGrid",
    "split_blocks_x": 1, "split_blocks_y": 1, "block_gap_m": 2.5, "manual_tilt_deg": None,
    "pitch_override": 0.0, "walkway_w": 0.70, "setback": 1.5, "project_name": "Solar_Plant_Amr_v5",
    "poly_local_xy": None, "ai_report": None, "prompt_msg": None, "auto_force_ongrid": True,
    "brand_enabled": True, "brand_ar": "م. عمرو محمد للهندسة والطاقة الشمسية",
    "brand_en": "AMR MOHAMMED FOR SOLAR ENGINEERING", "brand_ray": "#f5b800", "brand_bar": "#1e3a5f",
    "custom_logo_b64": "", "show_1000m": True,
}
for k, v in DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ==============================================================================
# 3. القائمة الجانبية (اللغة + الشعار + الموقع + التجزئة/المعدن/التتبع + المعدات)
# ==============================================================================
lang = st.sidebar.radio("Language / اللغة", ["en", "ar"], format_func=lambda x: "English" if x == "en" else "العربية", horizontal=True)
T = TRANS[lang]
is_ar = lang == "ar"
if is_ar:
    st.markdown("<style>.stApp, .stSidebar { direction: rtl; text-align: right; } iframe { direction: ltr !important; }</style>", unsafe_allow_html=True)

# قسم الشعار والهوية القابل للتعديل والحذف
with st.sidebar.expander("🎨 Brand Logo / تعديل أو حذف الشعار", expanded=False):
    st.session_state.brand_enabled = st.checkbox("Show Logo & Watermark / إظهار الشعار", value=st.session_state.brand_enabled)
    st.session_state.brand_ar = st.text_input("Arabic Title / النص العربي", value=st.session_state.brand_ar)
    st.session_state.brand_en = st.text_input("English Title / النص الإنجليزي", value=st.session_state.brand_en)
    bc1, bc2 = st.columns(2)
    st.session_state.brand_ray = bc1.color_picker("Sun Color", value=st.session_state.brand_ray)
    st.session_state.brand_bar = bc2.color_picker("Bars Color", value=st.session_state.brand_bar)
    up_logo = st.file_uploader("Upload Custom Logo (PNG/SVG)", type=["png", "jpg", "svg"])
    if up_logo is not None:
        mime = "image/svg+xml" if up_logo.name.lower().endswith(".svg") else "image/png"
        st.session_state.custom_logo_b64 = f"data:{mime};base64," + base64.b64encode(up_logo.getvalue()).decode("ascii")
    if st.button("🗑️ Reset / Remove Uploaded Logo"):
        st.session_state.custom_logo_b64 = ""
        st.rerun()

brand_cfg = {
    "enabled": st.session_state.brand_enabled, "ar_text": st.session_state.brand_ar,
    "en_text": st.session_state.brand_en, "ray_color": st.session_state.brand_ray,
    "bar_color": st.session_state.brand_bar, "custom_logo_b64": st.session_state.custom_logo_b64,
}
logo_uri = get_logo_data_uri(brand_cfg)

# 1. الإحداثيات والكشف التلقائي
st.sidebar.subheader("1. Site & AI Inspection" if not is_ar else "1. الإحداثيات والفحص التلقائي")
coord_txt = st.sidebar.text_input("GPS (Decimal / DMS)", value=f"{st.session_state.lat}, {st.session_state.lon}")
gemini_key = st.sidebar.text_input("Optional: Gemini API Key (AI Vision & PDF OCR)", type="password", placeholder="AIza...")

c_go, c_ai = st.sidebar.columns(2)
if c_go.button("📍 Go" if not is_ar else "📍 انتقال", use_container_width=True):
    parsed = parse_coords_text(coord_txt)
    if parsed:
        st.session_state.lat, st.session_state.lon = parsed
        st.session_state.poly_local_xy = None
        st.rerun()
if c_ai.button("🤖 Auto-Inspect" if not is_ar else "🤖 فحص تلقائي", type="primary", use_container_width=True):
    parsed = parse_coords_text(coord_txt)
    if parsed:
        st.session_state.lat, st.session_state.lon = parsed
    sat_tmp = fetch_dual_satellite(round(st.session_state.lat, 5), round(st.session_state.lon, 5), 60.0, 40.0, 0.0)
    res = auto_inspect_site(st.session_state.lat, st.session_state.lon, sat_tmp["near_bytes"], sat_tmp["m_per_px"], keep_dims=False, gemini_api_key=gemini_key)
    st.session_state.site_type = res["site_type"]
    st.session_state.metal_type = res["metal_type"]
    st.session_state.mounting_mode = res["mounting_mode"]
    st.session_state.exposure = res["exposure"]
    st.session_state.bldg_h = res["bldg_h"]
    st.session_state.ai_report = res
    if res.get("measured"):
        m = res["measured"]
        st.session_state.lat, st.session_state.lon = m["lat"], m["lon"]
        st.session_state.land_l, st.session_state.land_w, st.session_state.site_rot = m["length_m"], m["width_m"], m["rot_deg"]
        st.session_state.poly_local_xy = m.get("local_poly_xy")
    st.rerun()

if st.session_state.ai_report:
    rep = st.session_state.ai_report
    st.sidebar.success(f"**{rep['source']}**\n\n{rep['reason_ar'] if is_ar else rep['reason_en']}")

st.session_state.project_name = st.sidebar.text_input("Project Name" if not is_ar else "اسم المشروع", value=st.session_state.project_name)
st_keys = list(T["sites"].keys())
st.session_state.site_type = st.sidebar.selectbox("Site Type" if not is_ar else "نوع الموقع", st_keys, index=st_keys.index(st.session_state.site_type), format_func=lambda k: T["sites"][k])
sys_keys = list(T["systems"].keys())
st.session_state.system_type = st.sidebar.selectbox("System Type" if not is_ar else "نوع المنظومة", sys_keys, index=sys_keys.index(st.session_state.system_type), format_func=lambda k: T["systems"][k])

# 2. نظام التتبع/الثابت والمعدن والتجزئة
st.sidebar.subheader("2. Tracking, Metal & Splitting" if not is_ar else "2. التتبع، المعدن والتجزئة")
mm_keys = list(MOUNTING_MODES.keys())
st.session_state.mounting_mode = st.sidebar.selectbox(
    "Mounting / Tracking" if not is_ar else "نظام الهيكل / التتبع",
    mm_keys, index=mm_keys.index(st.session_state.mounting_mode),
    format_func=lambda k: MOUNTING_MODES[k]["name_ar" if is_ar else "name_en"],
)
mt_keys = list(METALS_DB.keys())
st.session_state.metal_type = st.sidebar.selectbox(
    "Structural Metal (ISO 9223)" if not is_ar else "نوع المعدن (ISO 9223)",
    mt_keys, index=mt_keys.index(st.session_state.metal_type),
    format_func=lambda k: METALS_DB[k]["name_ar" if is_ar else "name_en"],
)
exp_keys = ["B", "C", "D"]
st.session_state.exposure = st.sidebar.selectbox("ASCE 7-22 Wind Exposure", exp_keys, index=exp_keys.index(st.session_state.exposure))

c_l, c_w = st.sidebar.columns(2)
st.session_state.land_l = c_l.number_input("Length (m)" if not is_ar else "الطول (م)", 4.0, 600.0, float(st.session_state.land_l), 1.0)
st.session_state.land_w = c_w.number_input("Width (m)" if not is_ar else "العرض (م)", 4.0, 600.0, float(st.session_state.land_w), 1.0)

c_sx, c_sy, c_bg = st.sidebar.columns(3)
st.session_state.split_blocks_x = c_sx.number_input("Split X", 1, 6, int(st.session_state.split_blocks_x))
st.session_state.split_blocks_y = c_sy.number_input("Split Y", 1, 6, int(st.session_state.split_blocks_y))
st.session_state.block_gap_m = c_bg.number_input("Gap(m)", 1.0, 10.0, float(st.session_state.block_gap_m), 0.5)

with st.sidebar.expander("⚙️ Fine Geometry & Clearances" if not is_ar else "⚙️ إعدادات الأبعاد والميل وبيت الدرج"):
    st.session_state.site_rot = st.slider("Site Rotation (°)", -90.0, 90.0, float(st.session_state.site_rot), 1.0)
    st.session_state.setback = st.slider("Setback (m)", 0.3, 5.0, float(st.session_state.setback), 0.1)
    st.session_state.walkway_w = st.slider("Walkway (m)", 0.4, 2.0, float(st.session_state.walkway_w), 0.05)
    st.session_state.bldg_h = st.number_input("Building Height (m)", 0.0, 60.0, float(st.session_state.bldg_h), 0.5)
    st.session_state.stair_h = st.number_input("Staircase Height (m)", 1.5, 6.0, float(st.session_state.stair_h), 0.1)
    use_man_tilt = st.checkbox("Override Tilt Angle", value=(st.session_state.manual_tilt_deg is not None))
    st.session_state.manual_tilt_deg = st.slider("Tilt (°)", 2.0, 35.0, float(st.session_state.manual_tilt_deg or 12.0), 0.5) if use_man_tilt else None
    st.session_state.pitch_override = st.number_input("Row Pitch Override (0=Auto)", 0.0, 18.0, float(st.session_state.pitch_override), 0.1)
    exclude_str = st.text_input("Exclude Panel IDs", value="")
    st.session_state.show_1000m = st.checkbox("Load 1000m 3D Surroundings (OSM)", value=st.session_state.show_1000m)

# 3. القدرة والمعدات
st.sidebar.subheader("3. Capacity & Equipment" if not is_ar else "3. القدرة والمعدات والأسعار")
fm_keys = list(T["fill_modes"].keys())
st.session_state.fill_mode = st.sidebar.selectbox("Sizing Mode" if not is_ar else "أسلوب التحجيم", fm_keys, index=fm_keys.index(st.session_state.fill_mode), format_func=lambda k: T["fill_modes"][k])
if st.session_state.fill_mode == "target_capacity":
    st.session_state.target_kwp = st.sidebar.number_input("Target kWp", 3.0, 10000.0, float(st.session_state.target_kwp), 5.0)
if st.session_state.system_type in ("hybrid", "off_grid"):
    st.session_state.battery_kwh = st.sidebar.number_input("LiFePO4 Battery (kWh, 0=Auto)", 0.0, 10000.0, float(st.session_state.battery_kwh), 10.0)

st.session_state.design_mode = st.sidebar.radio("Equipment" if not is_ar else "المعدات", ["auto_best", "custom"], index=0 if st.session_state.design_mode == "auto_best" else 1, horizontal=True)
if st.session_state.design_mode == "custom":
    pk_list = list(PANELS_DB.keys())
    ik_list = list(INVERTERS_DB.keys())
    st.session_state.panel_key = st.sidebar.selectbox("Panel", pk_list, index=pk_list.index(st.session_state.panel_key), format_func=lambda k: PANELS_DB[k]["name"])
    st.session_state.inverter_key = st.sidebar.selectbox("Inverter", ik_list, index=ik_list.index(st.session_state.inverter_key), format_func=lambda k: INVERTERS_DB[k]["name"])

currency = st.sidebar.radio("Currency", ["SAR", "USD"], horizontal=True)
excluded_ids = [int(t.strip()) for t in exclude_str.replace("،", ",").split(",") if t.strip().isdigit()]

# ==============================================================================
# 4. الترويسة مع الشعار الديناميكي + شريط التعديل بالوصف النصي (AI Prompt Bar)
# ==============================================================================
hdr_col1, hdr_col2 = st.columns([1.2, 6.8]) if brand_cfg["enabled"] else st.columns([0.01, 7.99])
if brand_cfg["enabled"]:
    if brand_cfg["custom_logo_b64"]:
        hdr_col1.markdown(f'<img src="{brand_cfg["custom_logo_b64"]}" style="width:110px;border-radius:10px;"/>', unsafe_allow_html=True)
    else:
        hdr_col1.markdown(build_logo_svg(brand_cfg["ar_text"], brand_cfg["en_text"], brand_cfg["ray_color"], brand_cfg["bar_color"], size_px=115), unsafe_allow_html=True)
hdr_col2.title(T["title"])
hdr_col2.caption(T["subtitle"])

# شريط الوصف النصي للذكاء الاصطناعي (عربي / إنجليزي)
pr1, pr2 = st.columns([5.5, 1.5])
prompt_txt = pr1.text_input(T["prompt_lbl"], key="ai_prompt_box", label_visibility="collapsed", placeholder=T["prompt_lbl"])
if pr2.button(T["prompt_btn"], type="primary", use_container_width=True):
    cur_cfg_snapshot = {k: st.session_state[k] for k in ["site_type", "system_type", "mounting_mode", "metal_type", "fill_mode", "target_kwp", "battery_kwh", "split_blocks_x", "split_blocks_y", "block_gap_m", "panel_key", "inverter_key", "exposure"]}
    out_p = apply_natural_language_prompt(prompt_txt, cur_cfg_snapshot, gemini_key)
    for uk, uv in out_p.get("updates", {}).items():
        if uk in st.session_state:
            st.session_state[uk] = uv
    st.session_state.prompt_msg = out_p["reply_ar"] if is_ar else out_p["reply_en"]
    st.rerun()

if st.session_state.prompt_msg:
    st.success(f"🤖 {st.session_state.prompt_msg}")

# ==============================================================================
# 5. تشغيل المحرك الهندسي + جلب صور القمر الصناعي ومحيط 1000م
# ==============================================================================
cfg = {
    "lat": st.session_state.lat, "lon": st.session_state.lon, "site_type": st.session_state.site_type,
    "system_type": st.session_state.system_type, "mounting_mode": st.session_state.mounting_mode,
    "metal_type": st.session_state.metal_type, "exposure": st.session_state.exposure,
    "land_l": st.session_state.land_l, "land_w": st.session_state.land_w, "bldg_h": st.session_state.bldg_h,
    "setback": st.session_state.setback, "walkway_w": st.session_state.walkway_w,
    "stair_h": st.session_state.stair_h, "stair_clr": st.session_state.stair_clr, "stair_mode": st.session_state.stair_mode,
    "fill_mode": st.session_state.fill_mode, "target_kwp": st.session_state.target_kwp,
    "auto_force_ongrid": st.session_state.auto_force_ongrid, "battery_kwh": st.session_state.battery_kwh,
    "currency": currency, "excluded_ids": excluded_ids, "split_blocks_x": st.session_state.split_blocks_x,
    "split_blocks_y": st.session_state.split_blocks_y, "block_gap_m": st.session_state.block_gap_m,
    "design_mode": st.session_state.design_mode, "panel_key": st.session_state.panel_key,
    "inverter_key": st.session_state.inverter_key, "manual_tilt_deg": st.session_state.manual_tilt_deg,
    "pitch_override": st.session_state.pitch_override,
}

climate = fetch_nasa_climate(round(cfg["lat"], 3), round(cfg["lon"], 3))
design = run_engineering_design(cfg, climate, polygon_local_xy=st.session_state.poly_local_xy)
sat = fetch_dual_satellite(round(cfg["lat"], 5), round(cfg["lon"], 5), round(cfg["land_l"], 1), round(cfg["land_w"], 1), round(st.session_state.site_rot, 1))
ctx_1000m = fetch_context_1000m(round(cfg["lat"], 4), round(cfg["lon"], 4), 1000) if st.session_state.show_1000m else {"buildings": [], "roads": [], "trees": [], "count_b": 0, "count_r": 0}
audit_notes = run_code_audit(design, lang)

st.info(f"🛡️ **{design['code_summary']}**")

m1, m2, m3, m4 = st.columns(4)
m1.metric("Active Panels" if not is_ar else "الألواح المعتمدة", f"{design['total_panels']} pcs", f"Blocks: {design['splits_xy'][0]}×{design['splits_xy'][1]}")
m2.metric("Installed DC" if not is_ar else "القدرة المركبة", f"{design['actual_dc_kwp']} kWp", f"DC/AC: {design['dc_ac_ratio']} ({design['num_inverters']}x Inv)")
m3.metric("Annual Yield" if not is_ar else "الإنتاج السنوي", f"{design['annual_yield_kwh']:,.0f} kWh/yr", f"Concrete: {design['concrete_vol']} m³")
m4.metric("Est. Turnkey Cost" if not is_ar else "التكلفة التقديرية", f"{design['grand_total']:,.0f} {currency}", f"Tilt: {design['tilt_deg']}° | Pitch: {design['row_pitch']}m")

dl1, dl2, dl3 = st.columns(3)
dl1.download_button(T["dl_dxf"], data=build_dxf_bytes(st.session_state.project_name, cfg, design, st.session_state.poly_local_xy), file_name=f"{st.session_state.project_name}.dxf", mime="application/dxf", use_container_width=True)
dl2.download_button(T["dl_ifc"], data=build_ifc_bytes(st.session_state.project_name, cfg, design), file_name=f"{st.session_state.project_name}_Revit.ifc", mime="application/octet-stream", use_container_width=True)
dl3.download_button(T["dl_xlsx"], data=build_excel_bytes(st.session_state.project_name, cfg, design, climate, lang), file_name=f"{st.session_state.project_name}_BOQ.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True)

tab_map, tab_3d, tab_2d, tab_pdf, tab_boq = st.tabs([T["tab_map"], T["tab_3d"], T["tab_2d"], T["tab_pdf"], T["tab_boq"]])

scene_payload = {
    "lat": cfg["lat"], "lon": cfg["lon"], "landL": cfg["land_l"], "landW": cfg["land_w"],
    "siteType": design["site_type"], "mountingMode": design["mounting_mode"], "isTracker": design["is_tracker"],
    "isRoof": design["is_roof"], "bldgH": cfg["bldg_h"], "siteRotDeg": st.session_state.site_rot,
    "frontH": design["front_h"], "rearH": design["rear_h"], "tiltDeg": design["tilt_deg"], "tiltRad": design["tilt_rad"],
    "rowPitch": design["row_pitch"], "clearGap": design["clear_gap"], "walkwayW": cfg["walkway_w"],
    "panelW": design["panel"]["wid_m"], "panelL": design["panel"]["len_m"], "panelName": design["panel"]["name"],
    "panelPower": design["panel"]["power_w"], "panelProjH": design["p_h_proj"],
    "tableSlopedLen": design["table_sloped_len"], "tableHorizDepth": design["table_horiz_depth"],
    "pedestal": list(design["pedestal_dim"]), "panels": design["panels_geom"],
    "walkways": design["walkways_geom"], "columns": design["columns_geom"], "rails": design["rails_geom"],
    "metalName": design["metal"]["name_en"], "colProfile": design["col_profile"], "foundSpec": design["found_spec"],
    "qz": design["qz_kpa"], "uplift": design["net_uplift_kpa"], "windKmh": design["design_wind_kmh"],
    "nearImg": sat["near_b64"], "roofImg": sat["roof_b64"], "wideImg": sat["wide_b64"],
    "nearSpanM": sat["near_span_m"], "wideSpanM": sat["wide_span_m"],
    "ctx1000": ctx_1000m, "polyXY": st.session_state.poly_local_xy, "excludedIds": excluded_ids,
    "svgs": SVG_DETAILS, "logoUri": logo_uri,
}

# --- التبويب 1: خريطة الأقمار الصناعية ---
with tab_map:
    fmap = folium.Map(location=[cfg["lat"], cfg["lon"]], zoom_start=18, max_zoom=21, tiles=None)
    folium.TileLayer(tiles="https://mt1.google.com/vt/lyrs=y&x={x}&y={y}&z={z}", attr="Google Satellite", name="Google Satellite", max_zoom=21).add_to(fmap)
    folium.TileLayer(tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}", attr="Esri Satellite", name="Esri Satellite", max_zoom=20).add_to(fmap)
    folium.Marker([cfg["lat"], cfg["lon"]], tooltip=f"Site: {cfg['lat']}, {cfg['lon']}").add_to(fmap)
    folium.Circle([cfg["lat"], cfg["lon"]], radius=1000, color="#38bdf8", weight=1.2, fill=False, tooltip="1000m 3D Context Radius").add_to(fmap)
    Draw(export=False, draw_options={"polyline": False, "circle": False, "circlemarker": False, "marker": False, "polygon": True, "rectangle": True}).add_to(fmap)
    folium.LayerControl().add_to(fmap)

    map_out = st_folium(fmap, height=500, width="100%", returned_objects=["last_active_drawing", "last_clicked"])
    clicked = map_out.get("last_clicked") if map_out else None
    raw_draw = map_out.get("last_active_drawing") if map_out else None
    drawn_info = compute_polygon_metrics([(p[0], p[1]) for p in raw_draw["geometry"]["coordinates"][0][:-1]]) if (raw_draw and raw_draw.get("geometry", {}).get("type") == "Polygon") else None

    ca1, ca2 = st.columns(2)
    if clicked and (abs(clicked["lat"] - cfg["lat"]) > 1e-5 or abs(clicked["lng"] - cfg["lon"]) > 1e-5):
        cl_la, cl_lo = round(clicked["lat"], 5), round(clicked["lng"], 5)
        ca1.warning(f"📍 `{cl_la}, {cl_lo}`")
        if ca1.button("🤖 Move Here & Auto-Design" if not is_ar else "🤖 الانتقال هنا والكشف والتصميم التلقائي", type="primary", use_container_width=True):
            sat_t = fetch_dual_satellite(cl_la, cl_lo, 60.0, 40.0, 0.0)
            res = auto_inspect_site(cl_la, cl_lo, sat_t["near_bytes"], sat_t["m_per_px"], keep_dims=False, gemini_api_key=gemini_key)
            st.session_state.lat, st.session_state.lon = cl_la, cl_lo
            st.session_state.site_type, st.session_state.metal_type, st.session_state.mounting_mode = res["site_type"], res["metal_type"], res["mounting_mode"]
            st.session_state.exposure, st.session_state.bldg_h, st.session_state.ai_report = res["exposure"], res["bldg_h"], res
            if res.get("measured"):
                mm = res["measured"]
                st.session_state.lat, st.session_state.lon = mm["lat"], mm["lon"]
                st.session_state.land_l, st.session_state.land_w, st.session_state.site_rot = mm["length_m"], mm["width_m"], mm["rot_deg"]
                st.session_state.poly_local_xy = mm.get("local_poly_xy")
            else:
                st.session_state.poly_local_xy = None
            st.rerun()

    if drawn_info:
        ca2.success(f"📐 `{drawn_info['length_m']}m × {drawn_info['width_m']}m` ({drawn_info['area_m2']} m² | {drawn_info['rot_deg']}°)")
        if ca2.button("✅ Apply Drawn Polygon & Auto-Design" if not is_ar else "✅ اعتماد المضلع المرسوم والتصميم التلقائي", type="primary", use_container_width=True):
            st.session_state.lat, st.session_state.lon = drawn_info["lat"], drawn_info["lon"]
            st.session_state.land_l, st.session_state.land_w, st.session_state.site_rot = drawn_info["length_m"], drawn_info["width_m"], drawn_info["rot_deg"]
            st.session_state.poly_local_xy = drawn_info["local_poly_xy"]
            sat_t = fetch_dual_satellite(drawn_info["lat"], drawn_info["lon"], drawn_info["length_m"], drawn_info["width_m"], drawn_info["rot_deg"])
            res = auto_inspect_site(drawn_info["lat"], drawn_info["lon"], sat_t["near_bytes"], sat_t["m_per_px"], keep_dims=True, gemini_api_key=gemini_key)
            st.session_state.site_type, st.session_state.metal_type, st.session_state.mounting_mode = res["site_type"], res["metal_type"], res["mounting_mode"]
            st.session_state.exposure, st.session_state.bldg_h, st.session_state.ai_report = res["exposure"], res["bldg_h"], res
            st.rerun()

# --- التبويب 2: المحاكاة 3D بمحيط 1000م + غرفة الانفرتر + متتبع الشمس + الشعار + الفاحص ---
with tab_3d:
    three_html = r"""
    <!DOCTYPE html><html><head><meta charset="utf-8" />
    <style>
      body { margin:0; overflow:hidden; background:#0b1220; font-family:Tahoma,sans-serif; user-select:none; }
      #hud { position:absolute; top:10px; left:10px; z-index:10; display:flex; gap:6px; flex-wrap:wrap; max-width:65vw; }
      button { background:#1e293b; color:#fff; border:1px solid #475569; padding:6px 10px; border-radius:6px; cursor:pointer; font-weight:bold; font-size:12px; }
      button:hover { background:#2563eb; }
      #wm { position:absolute; bottom:56px; right:14px; width:96px; opacity:0.9; pointer-events:none; z-index:12; border-radius:50%; box-shadow:0 4px 12px rgba(0,0,0,0.4); }
      #sunbar { position:absolute; bottom:10px; left:50%; transform:translateX(-50%); background:rgba(15,23,42,0.92); color:#f8fafc; padding:8px 14px; border-radius:10px; border:1px solid #334155; display:flex; align-items:center; gap:10px; z-index:10; font-size:12px; }
      #inspect { position:absolute; top:10px; right:10px; width:305px; max-height:80vh; overflow-y:auto; background:rgba(15,23,42,0.96); color:#f1f5f9; padding:12px; border-radius:10px; border-right:4px solid #22c55e; font-size:12px; display:none; z-index:20; direction:rtl; text-align:right; }
      #inspect h4 { margin:0 0 8px 0; color:#4ade80; font-size:13px; border-bottom:1px solid #334155; padding-bottom:5px; display:flex; justify-content:space-between; }
      #inspect .svgbox { background:#f8fafc; border-radius:6px; padding:4px; margin-bottom:8px; }
      #inspect .svgbox svg { width:100%; height:112px; display:block; }
      #inspect .row { display:flex; justify-content:space-between; gap:8px; border-bottom:1px dotted #334155; padding:4px 0; font-size:11px; }
      #dimTag { position:absolute; background:#dc2626; color:#fff; padding:4px 8px; border-radius:5px; font-size:12px; font-weight:bold; pointer-events:none; display:none; transform:translate(-50%,-50%); border:1.5px solid #fff; z-index:15; white-space:nowrap; }
    </style>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/controls/OrbitControls.js"></script>
    </head><body>
      <div id="hud">
        <button onclick="setIsoView()">🧊 3D Iso</button>
        <button onclick="setTopView()">🗺️ Top View</button>
        <button onclick="setWideView()">🌍 1000m Surroundings</button>
        <button onclick="togglePanels()">☀️ Panels On/Off</button>
        <button id="btnCtx" onclick="toggleCtx()">🏙️ Buildings (1000m)</button>
      </div>
      <img id="wm" style="display:none;" />
      <div id="dimTag"></div>
      <div id="inspect"></div>
      <div id="sunbar">
        <span>☀️ <b>Sun & Tracker Sim:</b></span>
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
        if (D.logoUri) { const wm = document.getElementById("wm"); wm.src = D.logoUri; wm.style.display = "block"; }
        const scene = new THREE.Scene();
        scene.background = new THREE.Color(0x93c5fd);
        scene.fog = new THREE.Fog(0xdbeafe, 450, 1850);

        const camera = new THREE.PerspectiveCamera(45, window.innerWidth/window.innerHeight, 0.3, 3500);
        const renderer = new THREE.WebGLRenderer({ antialias: true });
        renderer.setSize(window.innerWidth, window.innerHeight);
        renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
        document.body.appendChild(renderer.domElement);
        const controls = new THREE.OrbitControls(camera, renderer.domElement);
        controls.enableDamping = true; controls.maxPolarAngle = Math.PI/2 - 0.02;

        scene.add(new THREE.HemisphereLight(0xffffff, 0x7c6f5b, 0.72));
        const sun = new THREE.DirectionalLight(0xfffbeb, 1.3);
        sun.castShadow = true;
        const sc = Math.max(65, Math.max(D.landL, D.landW) * 1.25);
        sun.shadow.camera.left = -sc; sun.shadow.camera.right = sc; sun.shadow.camera.top = sc; sun.shadow.camera.bottom = -sc;
        sun.shadow.camera.far = 500; sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -0.0005;
        scene.add(sun);

        // 1. طبقتا القمر الصناعي: واسعة 2000م×2000م + عالية الدقة للموقع المباشر
        const texLoader = new THREE.TextureLoader();
        const wideMat = new THREE.MeshStandardMaterial({ color: 0xb8a994, roughness: 0.96 });
        if (D.wideImg) { const wt = texLoader.load(D.wideImg); wt.anisotropy = 8; wideMat.map = wt; wideMat.color.setHex(0xffffff); }
        const widePlane = new THREE.Mesh(new THREE.PlaneGeometry(D.wideSpanM, D.wideSpanM), wideMat);
        widePlane.rotation.x = -Math.PI/2; widePlane.position.y = -0.12; widePlane.receiveShadow = true;
        scene.add(widePlane);

        const nearMat = new THREE.MeshStandardMaterial({ color: 0xb8a994, roughness: 0.94 });
        if (D.nearImg) { const nt = texLoader.load(D.nearImg); nt.anisotropy = 8; nearMat.map = nt; nearMat.color.setHex(0xffffff); }
        const nearPlane = new THREE.Mesh(new THREE.PlaneGeometry(D.nearSpanM, D.nearSpanM), nearMat);
        nearPlane.rotation.x = -Math.PI/2; nearPlane.position.y = -0.02; nearPlane.receiveShadow = true;
        scene.add(nearPlane);

        scene.add(new THREE.ArrowHelper(new THREE.Vector3(0,0,-1), new THREE.Vector3(-D.landL/2-4, 0.5, 0), 6, 0xef4444, 1.5, 1.0));

        // 2. المباني والطرق والأشجار المحيطة ضمن 1000 متر (Dual-Zone LOD)
        const ctxGroup = new THREE.Group();
        const bldgNearMat = new THREE.MeshStandardMaterial({ color: 0xe2ddd5, roughness: 0.85 });
        const bldgFarMat = new THREE.MeshStandardMaterial({ color: 0xcbd5e1, roughness: 0.9 });
        const roadMat = new THREE.MeshStandardMaterial({ color: 0x334155, roughness: 0.95 });
        const treeTopMat = new THREE.MeshStandardMaterial({ color: 0x15803d, roughness: 0.9 });
        const trunkMat = new THREE.MeshStandardMaterial({ color: 0x78350f });

        (D.ctx1000.buildings || []).forEach(b => {
          const m = new THREE.Mesh(new THREE.BoxGeometry(b.w, b.h, b.d), b.near ? bldgNearMat : bldgFarMat);
          m.position.set(b.cx, b.h/2 - 0.05, b.cz);
          if (b.near) { m.castShadow = true; m.receiveShadow = true; }
          ctxGroup.add(m);
        });
        (D.ctx1000.roads || []).forEach(rd => {
          for (let i = 0; i < rd.pts.length - 1; i++) {
            const p1 = rd.pts[i], p2 = rd.pts[i+1];
            const dx = p2[0]-p1[0], dz = p2[1]-p1[1], len = Math.hypot(dx, dz);
            if (len < 1.0) continue;
            const seg = new THREE.Mesh(new THREE.PlaneGeometry(len, rd.w), roadMat);
            seg.rotation.x = -Math.PI/2; seg.rotation.z = -Math.atan2(dz, dx);
            seg.position.set((p1[0]+p2[0])/2, -0.06, (p1[1]+p2[1])/2);
            ctxGroup.add(seg);
          }
        });
        (D.ctx1000.trees || []).forEach(tr => {
          const t1 = new THREE.Mesh(new THREE.CylinderGeometry(0.25, 0.35, 2.2, 6), trunkMat);
          t1.position.set(tr[0], 1.1, tr[1]);
          const t2 = new THREE.Mesh(new THREE.SphereGeometry(1.7, 7, 6), treeTopMat);
          t2.position.set(tr[0], 3.2, tr[1]); t2.castShadow = true;
          ctxGroup.add(t1); ctxGroup.add(t2);
        });
        scene.add(ctxGroup);

        // 3. مجموعة الموقع الهندسي
        const siteGroup = new THREE.Group();
        siteGroup.rotation.y = THREE.MathUtils.degToRad(D.siteRotDeg);
        scene.add(siteGroup);

        // رسم المضلع الأخضر الحقيقي للموقع
        if (D.polyXY && D.polyXY.length >= 3) {
          const pts3 = D.polyXY.map(p => new THREE.Vector3(p[0]-D.landL/2, 0.06, D.landW/2-p[1]));
          pts3.push(pts3[0].clone());
          siteGroup.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts3), new THREE.LineBasicMaterial({ color: 0x22c55e })));
        } else {
          const bLine = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.BoxGeometry(D.landL, 0.08, D.landW)), new THREE.LineBasicMaterial({ color: 0x22c55e }));
          bLine.position.y = 0.05; siteGroup.add(bLine);
        }

        const matSteel = new THREE.MeshStandardMaterial({ color: 0xcbd5e1, metalness: 0.7, roughness: 0.3 });
        const matAlu = new THREE.MeshStandardMaterial({ color: 0xe2e8f0, metalness: 0.85, roughness: 0.2 });
        const matDrive = new THREE.MeshStandardMaterial({ color: 0xf59e0b, metalness: 0.6, roughness: 0.3 });
        const matDark = new THREE.MeshStandardMaterial({ color: 0x334155, metalness: 0.6, roughness: 0.4 });
        const matConc = new THREE.MeshStandardMaterial({ color: 0x78716c, roughness: 0.95 });
        const matWalk = new THREE.MeshStandardMaterial({ color: 0xfacc15, roughness: 0.7 });
        const matPanel = new THREE.MeshStandardMaterial({ color: 0x0b1f3f, metalness: 0.55, roughness: 0.18 });
        const matHighlight = new THREE.MeshStandardMaterial({ color: 0x22c55e, emissive: 0x15803d });

        const pickables = [];
        function regPick(mesh, meta) { mesh.userData = { meta, origMat: mesh.material }; pickables.push(mesh); return mesh; }

        // غرفة الانفرتر والبطاريات (مطابقة لأسلوب الحاوية في الفيديو)
        const cabin = new THREE.Mesh(new THREE.BoxGeometry(4.0, 2.7, 2.6), new THREE.MeshStandardMaterial({ color: 0xe2e8f0, roughness: 0.6 }));
        cabin.position.set(D.landL/2 + 3.5, 1.35, D.landW/2 - 2.3); cabin.castShadow = true; cabin.receiveShadow = true;
        siteGroup.add(regPick(cabin, {
          title: "غرفة الانفرتر والبطاريات ولوحة AC", svg: "inverter_room",
          dim: "4.0m × 2.6m × H=2.7m", mat: "Insulated Steel Cabin IP65",
          fastener: "Concrete Pad + Earthing Grid <2Ω", code: "IEC 62548 / SBC 401",
          p1: [cabin.position.x-2, 2.8, cabin.position.z], p2: [cabin.position.x+2, 2.8, cabin.position.z], mTxt: "غرفة المحولات 4.0×2.6م"
        }));

        // المدادات أو أنبوب العزم للمتتبع (Torque Tube)
        D.rails.forEach(rl => {
          const rLen = Math.max(0.5, rl.x2 - rl.x1), xMid = (rl.x1+rl.x2)/2 - D.landL/2;
          if (D.isTracker) {
            const zm = D.landW/2 - rl.y_mid, ym = (D.frontH+D.rearH)/2;
            const tt = new THREE.Mesh(new THREE.BoxGeometry(rLen, 0.12, 0.12), matSteel);
            tt.position.set(xMid, ym, zm); tt.castShadow = true;
            siteGroup.add(regPick(tt, {
              title: `أنبوب عزم المتتبع (Torque Tube R${rl.row})`, svg: "tracker_drive",
              dim: `L=${rLen.toFixed(2)}m | 120×120mm`, mat: D.metalName,
              fastener: "Slew Drive 24V + Wind Stow 65km/h", code: `ASCE 7-22 | ${D.mountingMode}`,
              p1: [rl.x1-D.landL/2, ym+0.2, zm], p2: [rl.x2-D.landL/2, ym+0.2, zm], mTxt: `أنبوب العزم: ${rLen.toFixed(2)}م`
            }));
          } else {
            [[D.landW/2 - rl.y_front, D.frontH+0.04], [D.landW/2 - rl.y_rear, D.rearH+0.04]].forEach(([zv, yv]) => {
              const rm = new THREE.Mesh(new THREE.BoxGeometry(rLen, 0.045, 0.045), matAlu);
              rm.position.set(xMid, yv, zv);
              siteGroup.add(regPick(rm, {
                title: `مداد هيكلي (Rail R${rl.row} — ${rl.block})`, svg: "alu_rail",
                dim: `L=${rLen.toFixed(2)}m`, mat: D.metalName,
                fastener: "Thermal Expansion Verified", code: "Eurocode / ASCE 7-22",
                p1: [rl.x1-D.landL/2, yv+0.1, zv], p2: [rl.x2-D.landL/2, yv+0.1, zv], mTxt: `طول المداد: ${rLen.toFixed(2)}م`
              }));
            });
          }
        });

        // الأعمدة، القواعد، مشابك الهنجر، ومحركات التتبع
        D.columns.forEach((c, idx) => {
          const x3 = c.x - D.landL/2, zF = D.landW/2 - c.y_front, zM = D.landW/2 - c.y_mid, zR = D.landW/2 - c.y_rear;
          if (D.siteType === "metal_hangar") {
            [zF, zR].forEach(zv => {
              const cl = new THREE.Mesh(new THREE.BoxGeometry(0.10, 0.08, 0.09), matAlu);
              cl.position.set(x3, 0.04, zv);
              siteGroup.add(regPick(cl, {
                title: `مشبك هنجر S-5! (#${idx+1})`, svg: "s5_clamp",
                dim: `تباعد ${c.dx_bay}m | صفر خرسانة`, mat: D.metalName,
                fastener: "2×M10 SS Set Screws (18 Nm)", code: `ASCE 7-22 Uplift=${D.uplift} kN/m²`,
                p1: [x3, 0.1, zv], p2: [x3+c.dx_bay, 0.1, zv], mTxt: `تباعد المشابك: ${c.dx_bay}م`
              }));
            });
          } else if (D.isTracker || D.siteType === "carport") {
            const fH = 0.35;
            const foot = new THREE.Mesh(new THREE.BoxGeometry(D.pedestal[0], fH, D.pedestal[1]), matConc);
            foot.position.set(x3, fH/2, zM); foot.castShadow = true;
            siteGroup.add(regPick(foot, {
              title: D.isTracker ? `قاعدة متتبع شمسي (#${idx+1})` : `قاعدة مظلة مواقف (#${idx+1})`, svg: "pedestal",
              dim: `${D.pedestal[0]}×${D.pedestal[1]}×${D.pedestal[2]}m`, mat: "ACI 318 C35 Concrete",
              fastener: D.foundSpec, code: `ASCE 7-22 | ${D.windKmh} km/h`,
              p1: [x3-D.pedestal[0]/2, fH+0.1, zM], p2: [x3+D.pedestal[0]/2, fH+0.1, zM], mTxt: `قاعدة: ${D.pedestal[0]}×${D.pedestal[1]}م`
            }));
            const colH = (D.frontH+D.rearH)/2, cw = D.siteType==="carport" ? 0.24 : 0.16;
            const col = new THREE.Mesh(new THREE.BoxGeometry(cw, colH, cw), matDark);
            col.position.set(x3, colH/2, zM); col.castShadow = true;
            siteGroup.add(regPick(col, {
              title: D.isTracker ? `عمود متتبع (#${idx+1})` : `عمود كابولي (#${idx+1})`, svg: D.isTracker ? "tracker_drive" : "ibeam",
              dim: `H=${colH.toFixed(2)}m | تباعد ${c.dx_bay}m`, mat: D.metalName,
              fastener: D.colProfile, code: "AISC / ASCE 7-22",
              p1: [x3, 0, zM], p2: [x3, colH, zM], mTxt: `ارتفاع: ${colH.toFixed(2)}م`
            }));
            if (c.is_drive) {
              const drv = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.22, 0.35, 12), matDrive);
              drv.rotation.z = Math.PI/2; drv.position.set(x3, colH + 0.05, zM);
              siteGroup.add(regPick(drv, {
                title: "محرك التتبع الشمسي (24V Slew Drive + TCU)", svg: "tracker_drive",
                dim: "±55° Backtracking | IP65", mat: "Self-Locking Worm Gear",
                fastener: "Wind Anemometer Stow @ 65 km/h", code: "UL 3703 / IEC 62817",
                p1: [x3, colH, zM], p2: [x3, colH+0.6, zM], mTxt: "Slew Drive + TCU"
              }));
            }
          } else {
            const pedH = D.siteType === "ground_mount" ? 0.35 : D.pedestal[2];
            [zF, zR].forEach(zv => {
              const ped = new THREE.Mesh(new THREE.BoxGeometry(D.pedestal[0], pedH, D.pedestal[1]), matConc);
              ped.position.set(x3, pedH/2, zv); ped.castShadow = true;
              siteGroup.add(regPick(ped, {
                title: D.siteType==="concrete_roof" ? "بلوك ثقل Ballast + EPDM" : `قاعدة خرسانية مسلحة (#${idx+1})`,
                svg: D.siteType==="concrete_roof" ? "ballast" : "pedestal",
                dim: `${D.pedestal[0]}×${D.pedestal[1]}×${D.pedestal[2]}m`, mat: D.foundSpec,
                fastener: D.colProfile, code: `ASCE 7-22 / ACI 318 | qz=${D.qz} kN/m²`,
                p1: [x3, pedH+0.1, zF], p2: [x3, pedH+0.1, zR], mTxt: `تباعد أمامي/خلفي: ${(c.y_rear-c.y_front).toFixed(2)}م`
              }));
            });
            const cf = new THREE.Mesh(new THREE.BoxGeometry(0.12, D.frontH, 0.12), matSteel);
            cf.position.set(x3, D.frontH/2, zF); cf.castShadow = true;
            siteGroup.add(regPick(cf, { title: `عمود أمامي (#${idx+1})`, svg: "ibeam", dim: `H=${D.frontH}m`, mat: D.metalName, fastener: "4×M16 Anchors", code: "AISC", p1:[x3,0,zF], p2:[x3,D.frontH,zF], mTxt:`${D.frontH}م` }));
            const cr = new THREE.Mesh(new THREE.BoxGeometry(0.12, D.rearH, 0.12), matSteel);
            cr.position.set(x3, D.rearH/2, zR); cr.castShadow = true;
            siteGroup.add(regPick(cr, { title: `عمود خلفي (#${idx+1})`, svg: "ibeam", dim: `H=${D.rearH}m`, mat: D.metalName, fastener: "4×M16 Anchors", code: "AISC", p1:[x3,0,zR], p2:[x3,D.rearH,zR], mTxt:`${D.rearH}م` }));
            const raf = new THREE.Mesh(new THREE.BoxGeometry(0.10, 0.12, D.tableSlopedLen+0.25), matSteel);
            raf.position.set(x3, (D.frontH+D.rearH)/2, zM); raf.rotation.x = D.tiltRad; raf.castShadow = true;
            siteGroup.add(regPick(raf, { title: `جسر مائل Rafter (#${idx+1})`, svg: "ibeam", dim: `L=${(D.tableSlopedLen+0.25).toFixed(2)}m | ${D.tiltDeg}°`, mat: D.metalName, fastener: "Bolted M16", code: "ASCE 7-22", p1:[x3,D.frontH,zF], p2:[x3,D.rearH,zR], mTxt:`${(D.tableSlopedLen+0.25).toFixed(2)}م` }));
          }
        });

        // ممرات الصيانة FRP
        D.walkways.forEach((w, idx) => {
          const wy3 = D.siteType === "elevated_roof_canopy" ? D.frontH - 0.15 : 0.03;
          const wm = new THREE.Mesh(new THREE.BoxGeometry(w.l, 0.04, w.w), matWalk);
          wm.position.set(w.x + w.l/2 - D.landL/2, wy3, D.landW/2 - (w.y + w.w/2));
          siteGroup.add(regPick(wm, {
            title: `ممر صيانة FRP (#${idx+1})`, svg: "walkway",
            dim: `${w.w}m × ${w.l}m | Pitch=${D.rowPitch}m`, mat: "Anti-Slip UV FRP",
            fastener: "SS Rail Clips", code: `Zero-Shading Gap=${D.clearGap}m`,
            p1: [wm.position.x, wy3+0.15, wm.position.z-w.w/2], p2: [wm.position.x, wy3+0.15, wm.position.z+w.w/2], mTxt: `عرض الممر: ${w.w}م`
          }));
        });

        // الألواح الشمسية (تدور تلقائياً مع الشمس إذا كان النظام متتبعاً!)
        const panelsGroup = new THREE.Group();
        const trackerMeshes = [];
        const pGeo = new THREE.BoxGeometry(D.panelW - 0.02, 0.035, D.panelL - 0.02);
        const eGeo = new THREE.EdgesGeometry(pGeo), eMat = new THREE.LineBasicMaterial({ color: 0x60a5fa });
        D.panels.forEach(p => {
          const x3 = (p.x + D.panelW/2) - D.landL/2, yC = p.y + D.panelProjH/2, z3 = D.landW/2 - yC;
          const y3 = D.isTracker ? ((D.frontH+D.rearH)/2 + 0.14) : (D.frontH + (yC - p.y_row)*Math.tan(D.tiltRad) + 0.09);
          const mesh = new THREE.Mesh(pGeo, matPanel);
          mesh.position.set(x3, y3, z3);
          mesh.rotation.x = D.isTracker ? 0 : (D.tiltRad * (p.orient || 1));
          mesh.castShadow = true; mesh.receiveShadow = true;
          mesh.add(new THREE.LineSegments(eGeo, eMat));
          panelsGroup.add(regPick(mesh, {
            title: `لوح #P${p.id} (Row ${p.row} — ${p.block})`, svg: "panel",
            dim: `${D.panelL}×${D.panelW}m | ${D.panelPower}W`, mat: D.panelName,
            fastener: "4× Mid/End Clamps (14 Nm)", code: `Tilt ${D.tiltDeg}° | Pitch ${D.rowPitch}m`,
            p1: [x3-D.panelW/2, y3+0.14, z3], p2: [x3+D.panelW/2, y3+0.14, z3], mTxt: `لوح #P${p.id}`
          }));
          if (D.isTracker) trackerMeshes.push(mesh);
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
          const R = 140;
          sun.position.set(R*Math.cos(alt)*Math.sin(az), R*Math.sin(alt), -R*Math.cos(alt)*Math.cos(az));
          // تحريك ألواح المتتبع الشمسي مع حركة الشمس!
          if (D.isTracker) {
            const trackRad = Math.max(-0.95, Math.min(0.95, -(hr - 12.0) * 0.18));
            trackerMeshes.forEach(m => { m.rotation.z = trackRad; });
          }
          const hh = Math.floor(hr), mm = Math.round((hr - hh)*60), ap = hh >= 12 ? "PM" : "AM", h12 = ((hh + 11)%12) + 1;
          document.getElementById("hourLbl").innerText = `${h12}:${mm<10?'0'+mm:mm} ${ap}`;
        }
        updateSun();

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
          if (Math.hypot(e.clientX-downPos.x, e.clientY-downPos.y) > 8) return;
          const rect = renderer.domElement.getBoundingClientRect();
          mouse.x = ((e.clientX-rect.left)/rect.width)*2 - 1; mouse.y = -((e.clientY-rect.top)/rect.height)*2 + 1;
          raycaster.setFromCamera(mouse, camera);
          const hits = raycaster.intersectObjects(pickables, false).filter(h => h.object.visible && (!panelsGroup.children.includes(h.object) || panelsGroup.visible));
          clearSelect();
          if (hits.length > 0) {
            selectedMesh = hits[0].object; selectedMesh.material = matHighlight;
            const m = selectedMesh.userData.meta;
            inspectBox.innerHTML = `
              <h4><span>${m.title}</span><span onclick="clearSelect()" style="cursor:pointer;color:#94a3b8;">✕</span></h4>
              <div class="svgbox">${D.svgs[m.svg] || ""}</div>
              <div class="row"><span style="color:#94a3b8;">المقاس:</span><span style="color:#facc15;font-weight:bold;">${m.dim}</span></div>
              <div class="row"><span style="color:#94a3b8;">المعدن/الخامة:</span><span>${m.mat}</span></div>
              <div class="row"><span style="color:#94a3b8;">التثبيت:</span><span>${m.fastener}</span></div>
              <div class="row"><span style="color:#94a3b8;">الكود:</span><span style="color:#38bdf8;">${m.code}</span></div>`;
            inspectBox.style.display = "block";
            if (m.p1 && m.p2) {
              const v1 = new THREE.Vector3(...m.p1), v2 = new THREE.Vector3(...m.p2);
              dimGrp = new THREE.Group();
              const line = new THREE.Line(new THREE.BufferGeometry().setFromPoints([v1,v2]), new THREE.LineBasicMaterial({ color: 0xef4444, depthTest: false }));
              const sm = new THREE.MeshBasicMaterial({ color: 0xef4444, depthTest: false });
              const s1 = new THREE.Mesh(new THREE.SphereGeometry(0.12,10,10), sm); s1.position.copy(v1);
              const s2 = new THREE.Mesh(new THREE.SphereGeometry(0.12,10,10), sm); s2.position.copy(v2);
              [line, s1, s2].forEach(o => { o.renderOrder = 999; dimGrp.add(o); });
              siteGroup.add(dimGrp); dimMidWorld = new THREE.Vector3().addVectors(v1, v2).multiplyScalar(0.5);
              dimTag.innerText = m.mTxt || m.dim; dimTag.style.display = "block";
            }
          }
        });

        const maxDim = Math.max(D.landL, D.landW);
        function setIsoView() { camera.position.set(-maxDim*0.75, maxDim*0.58 + D.frontH, maxDim*0.85); controls.target.set(0, D.frontH/2, 0); controls.update(); }
        function setTopView() { camera.position.set(0, maxDim*1.45, 0.01); controls.target.set(0, 0, 0); controls.update(); }
        function setWideView() { camera.position.set(-280, 260, 320); controls.target.set(0, 0, 0); controls.update(); }
        function togglePanels() { panelsGroup.visible = !panelsGroup.visible; clearSelect(); }
        function toggleCtx() { ctxGroup.visible = !ctxGroup.visible; }
        setIsoView();
        window.addEventListener("resize", () => { camera.aspect = window.innerWidth/window.innerHeight; camera.updateProjectionMatrix(); renderer.setSize(window.innerWidth, window.innerHeight); });
        (function animate() {
          requestAnimationFrame(animate); controls.update();
          if (dimMidWorld && dimTag.style.display === "block") {
            const wPt = dimMidWorld.clone().applyMatrix4(siteGroup.matrixWorld).project(camera);
            dimTag.style.left = `${(wPt.x*0.5+0.5)*window.innerWidth}px`;
            dimTag.style.top = `${(-wPt.y*0.5+0.5)*window.innerHeight - 24}px`;
          }
          renderer.render(scene, camera);
        })();
      </script></body></html>
    """.replace("__SCENE_DATA__", json.dumps(scene_payload))
    components.html(three_html, height=610)
    st.caption(f"🏙️ 1000m Context Loaded: **{ctx_1000m['count_b']}** surrounding buildings & **{ctx_1000m['count_r']}** road segments from OpenStreetMap.")

# --- التبويب 3: محرر 2D CAD والقطاع الجانبي ---
with tab_2d:
    cad2d_html = r"""
    <!DOCTYPE html><html><head><meta charset="utf-8" />
    <style>
      body { margin:0; overflow:hidden; background:#0f172a; font-family:Tahoma,sans-serif; color:#fff; user-select:none; }
      #bar { position:absolute; top:8px; left:8px; right:8px; z-index:10; background:rgba(15,23,42,0.94); padding:8px 12px; border-radius:8px; border:1px solid #334155; display:flex; flex-wrap:wrap; gap:8px; align-items:center; font-size:12px; }
      button { background:#1e293b; color:#fff; border:1px solid #475569; padding:5px 10px; border-radius:5px; cursor:pointer; font-weight:bold; font-size:12px; }
      button.active { background:#2563eb; border-color:#60a5fa; }
      #wm2 { position:absolute; bottom:46px; right:14px; width:82px; opacity:0.88; pointer-events:none; border-radius:50%; }
      #inspect2d { position:absolute; top:56px; right:10px; width:295px; background:rgba(15,23,42,0.96); padding:12px; border-radius:10px; border-right:4px solid #38bdf8; font-size:12px; display:none; z-index:20; direction:rtl; text-align:right; }
      #inspect2d .svgbox { background:#f8fafc; border-radius:6px; padding:4px; margin-bottom:6px; }
      #inspect2d .svgbox svg { width:100%; height:105px; display:block; }
      #selOut { position:absolute; bottom:8px; left:8px; right:8px; background:rgba(15,23,42,0.9); padding:7px 12px; border-radius:6px; border:1px solid #334155; font-size:12px; display:flex; justify-content:space-between; }
      canvas { display:block; width:100vw; height:100vh; cursor:grab; }
    </style></head><body>
      <div id="bar">
        <button id="vPlan" class="active" onclick="setModeView('plan')">🗺️ Plan View</button>
        <button id="vSide" onclick="setModeView('side')">📐 Side Section</button>
        <label><input type="checkbox" id="lySat" checked onchange="draw()"> 🛰️ Sat</label>
        <input type="range" id="satOp" min="0" max="1" step="0.05" value="0.7" oninput="draw()" style="width:60px;">
        <label><input type="checkbox" id="lyDims" checked onchange="draw()"> 📏 Dims</label>
        <button onclick="resetView()">🎯 Fit</button>
        <button onclick="savePng()" style="background:#059669;">📥 Save PNG</button>
      </div>
      <img id="wm2" style="display:none;" />
      <div id="inspect2d"></div>
      <canvas id="c"></canvas>
      <div id="selOut"><span>Click any panel or foundation to inspect engineering details & SVG | Scroll: Zoom | Drag: Pan</span><span></span></div>
      <script>
        const D = __SCENE_DATA__;
        if (D.logoUri) { const w2 = document.getElementById("wm2"); w2.src = D.logoUri; w2.style.display = "block"; }
        const cvs = document.getElementById("c"), ctx = cvs.getContext("2d");
        let cam = {x:0,y:0,s:16}, drag=false, ds={x:0,y:0}, moved=false, viewMode="plan";
        const roofImg = new Image(); let imgReady = false;
        if (D.roofImg) { roofImg.onload = () => { imgReady = true; draw(); }; roofImg.src = D.roofImg; }
        function setModeView(m) { viewMode = m; document.getElementById("vPlan").className=m==="plan"?"active":""; document.getElementById("vSide").className=m==="side"?"active":""; resetView(); }
        function resize() { cvs.width = window.innerWidth; cvs.height = window.innerHeight; resetView(); }
        function resetView() {
          if (viewMode === "plan") {
            cam.s = Math.min((cvs.width-120)/D.landL, (cvs.height-160)/D.landW);
            cam.x = (cvs.width - D.landL*cam.s)/2; cam.y = (cvs.height + D.landW*cam.s)/2 + 10;
          } else {
            cam.s = Math.min((cvs.width-140)/(D.tableHorizDepth+D.rowPitch+3), (cvs.height-180)/(D.rearH+3));
            cam.x = cvs.width*0.24; cam.y = cvs.height*0.72;
          }
          draw();
        }
        const sx = x => cam.x + x*cam.s, sy = y => cam.y - y*cam.s;
        function drawDim(x1,y1,x2,y2,txt,off) {
          const dx=x2-x1, dy=y2-y1, len=Math.hypot(dx,dy); if (len<0.01) return;
          const nx=-dy/len, ny=dx/len, ax=x1+nx*off, ay=y1+ny*off, bx=x2+nx*off, by=y2+ny*off;
          ctx.strokeStyle="#ef4444"; ctx.lineWidth=1.5; ctx.beginPath(); ctx.moveTo(sx(ax),sy(ay)); ctx.lineTo(sx(bx),sy(by)); ctx.stroke();
          const mx=(ax+bx)/2, my=(ay+by)/2; ctx.font="bold 12px Tahoma"; ctx.textAlign="center"; ctx.textBaseline="middle";
          const tw=ctx.measureText(txt).width; ctx.fillStyle="rgba(15,23,42,0.9)"; ctx.fillRect(sx(mx)-tw/2-5, sy(my)-9, tw+10, 18);
          ctx.fillStyle="#fca5a5"; ctx.fillText(txt, sx(mx), sy(my));
        }
        function draw() {
          ctx.fillStyle="#0f172a"; ctx.fillRect(0,0,cvs.width,cvs.height);
          if (viewMode === "side") {
            ctx.strokeStyle="#22c55e"; ctx.lineWidth=3; ctx.beginPath(); ctx.moveTo(sx(-2),sy(0)); ctx.lineTo(sx(D.rowPitch+D.tableHorizDepth+2),sy(0)); ctx.stroke();
            for (let r=0; r<2; r++) {
              const ox = r*D.rowPitch, xf=ox+0.45, xr=ox+D.tableHorizDepth-0.45, xm=ox+D.tableHorizDepth/2;
              if (D.siteType==="metal_hangar") { ctx.fillStyle="#38bdf8"; ctx.fillRect(sx(xf-0.06),sy(0.1),0.12*cam.s,0.1*cam.s); ctx.fillRect(sx(xr-0.06),sy(0.1),0.12*cam.s,0.1*cam.s); }
              else if (D.isTracker || D.siteType==="carport") {
                ctx.fillStyle="#78716c"; ctx.fillRect(sx(xm-D.pedestal[0]/2),sy(0.2),D.pedestal[0]*cam.s,D.pedestal[2]*cam.s);
                ctx.strokeStyle="#cbd5e1"; ctx.lineWidth=7; ctx.beginPath(); ctx.moveTo(sx(xm),sy(0)); ctx.lineTo(sx(xm),sy((D.frontH+D.rearH)/2)); ctx.stroke();
              } else {
                ctx.fillStyle="#78716c"; ctx.fillRect(sx(xf-D.pedestal[0]/2),sy(0.3),D.pedestal[0]*cam.s,D.pedestal[2]*cam.s); ctx.fillRect(sx(xr-D.pedestal[0]/2),sy(0.3),D.pedestal[0]*cam.s,D.pedestal[2]*cam.s);
                ctx.strokeStyle="#cbd5e1"; ctx.lineWidth=5; ctx.beginPath(); ctx.moveTo(sx(xf),sy(0)); ctx.lineTo(sx(xf),sy(D.frontH)); ctx.moveTo(sx(xr),sy(0)); ctx.lineTo(sx(xr),sy(D.rearH)); ctx.stroke();
              }
              ctx.strokeStyle="#38bdf8"; ctx.lineWidth=6; ctx.beginPath(); ctx.moveTo(sx(ox),sy(D.frontH)); ctx.lineTo(sx(ox+D.tableHorizDepth),sy(D.rearH)); ctx.stroke();
            }
            drawDim(0.45,0,0.45,D.frontH,`Front H: ${D.frontH}m`,0.9);
            drawDim(D.tableHorizDepth-0.45,0,D.tableHorizDepth-0.45,D.rearH,`Rear H: ${D.rearH}m`,-0.9);
            drawDim(0,0,D.rowPitch,0,`Pitch: ${D.rowPitch}m (Gap: ${D.clearGap}m)`,-0.8);
            return;
          }
          if (document.getElementById("lySat").checked && imgReady) { ctx.save(); ctx.globalAlpha=parseFloat(document.getElementById("satOp").value); ctx.drawImage(roofImg, sx(0), sy(D.landW), D.landL*cam.s, D.landW*cam.s); ctx.restore(); }
          ctx.strokeStyle="#22c55e"; ctx.lineWidth=2.5;
          if (D.polyXY && D.polyXY.length >= 3) {
            ctx.beginPath(); ctx.moveTo(sx(D.polyXY[0][0]), sy(D.polyXY[0][1]));
            D.polyXY.slice(1).forEach(p => ctx.lineTo(sx(p[0]), sy(p[1]))); ctx.closePath(); ctx.stroke();
          } else { ctx.strokeRect(sx(0), sy(D.landW), D.landL*cam.s, D.landW*cam.s); }
          D.walkways.forEach(w => { ctx.fillStyle="rgba(250,204,21,0.55)"; ctx.fillRect(sx(w.x), sy(w.y+w.w), w.l*cam.s, w.w*cam.s); });
          D.panels.forEach(p => {
            ctx.fillStyle="rgba(15,43,92,0.85)"; ctx.fillRect(sx(p.x), sy(p.y+D.panelProjH), D.panelW*cam.s, D.panelProjH*cam.s);
            ctx.strokeStyle="#60a5fa"; ctx.lineWidth=1; ctx.strokeRect(sx(p.x), sy(p.y+D.panelProjH), D.panelW*cam.s, D.panelProjH*cam.s);
          });
          const fw = D.pedestal[0] > 0 ? D.pedestal[0] : 0.18;
          D.columns.forEach(c => {
            const ys = (D.isTracker || D.siteType==="carport") ? [c.y_mid] : [c.y_front, c.y_rear];
            ys.forEach(cy => { ctx.fillStyle = D.siteType==="metal_hangar" ? "#38bdf8" : "#f97316"; ctx.fillRect(sx(c.x-fw/2), sy(cy+fw/2), fw*cam.s, fw*cam.s); });
          });
          if (document.getElementById("lyDims").checked) {
            drawDim(0, D.landW, D.landL, D.landW, `Length: ${D.landL.toFixed(1)}m`, 1.4);
            drawDim(D.landL, 0, D.landL, D.landW, `Width: ${D.landW.toFixed(1)}m`, -1.6);
          }
        }
        cvs.addEventListener("pointerdown", e => { drag=true; moved=false; ds={x:e.clientX-cam.x, y:e.clientY-cam.y}; });
        window.addEventListener("pointerup", e => {
          if (drag && !moved && viewMode==="plan") {
            const r = cvs.getBoundingClientRect(), wx=(e.clientX-r.left-cam.x)/cam.s, wy=(cam.y-(e.clientY-r.top))/cam.s;
            for (const p of D.panels) if (wx>=p.x && wx<=p.x+D.panelW && wy>=p.y && wy<=p.y+D.panelProjH) {
              const box = document.getElementById("inspect2d");
              box.innerHTML = `<div style="display:flex;justify-content:space-between;color:#38bdf8;font-weight:bold;margin-bottom:6px;"><span>لوح #P${p.id} (${p.block})</span><span onclick="document.getElementById('inspect2d').style.display='none'" style="cursor:pointer;">✕</span></div><div class="svgbox">${D.svgs.panel}</div><div><b>${D.panelName}</b> — ${D.panelPower}W<br>Tilt: ${D.tiltDeg}° | Pitch: ${D.rowPitch}m<br>Metal: ${D.metalName}</div>`;
              box.style.display = "block"; break;
            }
          }
          drag=false;
        });
        window.addEventListener("pointermove", e => { if (!drag) return; if (Math.hypot(e.clientX-ds.x-cam.x, e.clientY-ds.y-cam.y)>4) moved=true; cam.x=e.clientX-ds.x; cam.y=e.clientY-ds.y; draw(); });
        cvs.addEventListener("wheel", e => { e.preventDefault(); const f=e.deltaY<0?1.12:0.89, ns=Math.max(3,Math.min(120,cam.s*f)), af=ns/cam.s; cam.x=e.clientX-(e.clientX-cam.x)*af; cam.y=e.clientY-(e.clientY-cam.y)*af; cam.s=ns; draw(); }, {passive:false});
        function savePng() { const a=document.createElement("a"); a.download=`Solar_2D_${viewMode}.png`; a.href=cvs.toDataURL(); a.click(); }
        window.addEventListener("resize", resize); resize();
      </script></body></html>
    """.replace("__SCENE_DATA__", json.dumps(scene_payload))
    components.html(cad2d_html, height=580)

# --- التبويب 4: محلل ملفات PDF العربية/الإنجليزية + مولّد استمارة العميل ---
with tab_pdf:
    pcol1, pcol2 = st.columns(2)
    with pcol1:
        st.subheader("📤 Upload & Analyze Project PDF (AR / EN)" if not is_ar else "📤 رفع وتحليل ملف مشروع PDF (عربي / إنجليزي)")
        up_pdf = st.file_uploader("Upload RFP, Utility Bill, Study, or Client Intake PDF" if not is_ar else "ارفع ملف دراسة أو فاتورة كهرباء أو استمارة عميل PDF", type=["pdf"])
        if up_pdf is not None and st.button("🤖 Analyze PDF & Extract Engineering Data" if not is_ar else "🤖 تحليل ملف PDF واستخراج بيانات المشروع", type="primary", use_container_width=True):
            res_pdf = analyze_uploaded_pdf(up_pdf.getvalue(), gemini_key)
            st.session_state["last_pdf_res"] = res_pdf
        if "last_pdf_res" in st.session_state:
            rp = st.session_state["last_pdf_res"]
            st.info(f"**{rp['method']}**\n\n{rp['summary_ar'] if is_ar else rp['summary_en']}")
            if rp.get("data"):
                st.json(rp["data"])
                if st.button("✅ Apply Extracted PDF Data & Build Full 3D/2D Design" if not is_ar else "✅ اعتماد بيانات ملف PDF وبناء التصميم 3D و2D بالكامل", type="primary", use_container_width=True):
                    d_pdf = rp["data"]
                    for fk in ["project_name", "lat", "lon", "site_type", "system_type", "mounting_mode", "metal_type", "target_kwp", "battery_kwh", "land_l", "land_w", "bldg_h", "stair_h", "panel_key", "inverter_key", "exposure"]:
                        if fk in d_pdf and d_pdf[fk] is not None and fk in st.session_state:
                            st.session_state[fk] = d_pdf[fk]
                    if d_pdf.get("target_kwp"):
                        st.session_state.fill_mode = "target_capacity"
                        st.session_state.auto_force_ongrid = False
                    if d_pdf.get("panel_key") or d_pdf.get("inverter_key"):
                        st.session_state.design_mode = "custom"
                    st.rerun()

    with pcol2:
        st.subheader("📝 Client Solar Project Intake Form (PDF Generator)" if not is_ar else "📝 نموذج استمارة بيانات العميل (توليد PDF)")
        with st.form("intake_form"):
            f_lang = st.radio("Form PDF Language / لغة الاستمارة", ["en", "ar"], index=1 if is_ar else 0, horizontal=True)
            f_proj = st.text_input("Project Name / اسم المشروع", value=st.session_state.project_name)
            f_client = st.text_input("Client Name / اسم العميل", value="")
            f_contact = st.text_input("Phone / Email / التواصل", value="")
            f_city = st.text_input("City / المدينة", value="Jeddah, KSA")
            fc1, fc2 = st.columns(2)
            f_kwh = fc1.number_input("Monthly Consumption (kWh)", 0.0, 500000.0, 15000.0, 500.0)
            f_bill = fc2.number_input("Monthly Bill (SAR/USD)", 0.0, 500000.0, 4500.0, 100.0)
            f_notes = st.text_area("Obstacles / Special Requirements / ملاحظات", value="")
            gen_ok = st.form_submit_button("📄 Generate Client Intake PDF" if not is_ar else "📄 إنشاء استمارة العميل PDF", type="primary", use_container_width=True)
        if gen_ok:
            form_payload = {
                "project_name": f_proj, "client_name": f_client, "contact": f_contact, "city": f_city,
                "lat": st.session_state.lat, "lon": st.session_state.lon, "site_type": st.session_state.site_type,
                "land_l": st.session_state.land_l, "land_w": st.session_state.land_w, "bldg_h": st.session_state.bldg_h,
                "stair_h": st.session_state.stair_h, "exposure": st.session_state.exposure, "system_type": st.session_state.system_type,
                "target_kwp": st.session_state.target_kwp, "monthly_kwh": f_kwh, "monthly_bill": f_bill,
                "battery_kwh": st.session_state.battery_kwh, "mounting_mode": st.session_state.mounting_mode,
                "metal_type": st.session_state.metal_type, "panel_key": st.session_state.panel_key,
                "inverter_key": st.session_state.inverter_key, "notes": f_notes,
            }
            pdf_bytes = generate_client_intake_pdf(form_payload, lang=f_lang, brand_name=st.session_state.brand_ar if f_lang == "ar" else st.session_state.brand_en)
            st.download_button(
                "⬇️ Download Ready Intake Form PDF" if not is_ar else "⬇️ تحميل استمارة العميل PDF (قابلة لإعادة الرفع والتحليل)",
                data=pdf_bytes, file_name=f"Solar_Intake_{f_proj}_{f_lang.upper()}.pdf", mime="application/pdf", use_container_width=True,
            )

# --- التبويب 5: تقرير تدقيق الأكواد وجدول الكميات ---
with tab_boq:
    st.subheader("🛡️ Automated Engineering Code Audit" if not is_ar else "🛡️ تقرير تدقيق الأكواد والمواصفات العالمية")
    for note in audit_notes:
        st.write(note)
    cols_boq = ["البند", "المواصفات الفنية", "الوحدة", "الكمية", f"سعر الوحدة ({currency})", f"الإجمالي ({currency})"] if is_ar else ["Item", "Technical Specification", "Unit", "Qty", f"Unit Price ({currency})", f"Total ({currency})"]
    table_data = [{cols_boq[0]: r[0], cols_boq[1]: r[1], cols_boq[2]: r[2], cols_boq[3]: r[3], cols_boq[4]: r[4], cols_boq[5]: round(r[3] * r[4], 2)} for r in design["boq_rows"]]
    st.dataframe(table_data, use_container_width=True, hide_index=True)
    st.markdown(f"### 💰 {'التكلفة التقديرية للمشروع' if is_ar else 'Estimated Turnkey Total'}: **{design['grand_total']:,.2f} {currency}**")
