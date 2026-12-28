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
from ai_architect import auto_inspect_site, run_code_audit
from cad_bim_export import SVG_DETAILS, build_dxf_bytes, build_ifc_bytes, build_excel_bytes
from solar_agent import run_solar_agent_turn, build_cfg_from_state

st.set_page_config(page_title="Amr Mohammed — AI Solar Engineer Consultant", page_icon="☀️", layout="wide")


def get_saved_api_key() -> str:
    try:
        return str(st.secrets.get("GEMINI_API_KEY", "")).strip()
    except Exception:
        return ""


TRANS = {
    "en": {
        "title": "AI Solar Engineering Consultant — Phase 1 Live",
        "subtitle": "Conversational AI Solar Engineer (Function Calling) • Multi-Scenario Roof Optimization • 1000m 3D Context • AutoCAD & Revit",
        "tab_chat": "🤖 1. AI Solar Engineer (Chat & Design)",
        "tab_map": "🛰️ 2. Satellite Map (Draw Roof)",
        "tab_3d": "🧊 3. 3D Simulation (1000m)",
        "tab_2d": "📐 4. 2D CAD & Section",
        "tab_pdf": "📄 5. PDF Intake & Analyzer",
        "tab_boq": "📊 6. Code Audit & BOQ",
        "chat_placeholder": "Talk to your AI Solar Engineer (e.g. 'Inspect 21°06'12.3\"N 39°15'02.1\"E, compare roof orientations for max annual kWh, use AIKO 665W + Deye 80kW HV')",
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
        "title": "المهندس الاستشاري الذكي للطاقة الشمسية — المرحلة 1",
        "subtitle": "مهندس AI محادثي يستدعي أدوات التصميم تلقائياً • مقارنة سيناريوهات استغلال كامل السطح • محيط 3D بمدى 1000م • AutoCAD وRevit",
        "tab_chat": "🤖 1. المهندس الذكي (محادثة وتصميم)",
        "tab_map": "🛰️ 2. خريطة الأقمار (حدد السطح)",
        "tab_3d": "🧊 3. المحاكاة 3D (محيط 1000م)",
        "tab_2d": "📐 4. محرر 2D CAD والقطاع",
        "tab_pdf": "📄 5. استمارات وتحليل PDF",
        "tab_boq": "📊 6. تدقيق الأكواد وجدول الكميات",
        "chat_placeholder": "تحدث مع المهندس الذكي (مثلاً: 'ادرس الإحداثية 21°06'12.3\"N 39°15'02.1\"E وقارن أفضل توجيه لملء السطح بألواح AIKO 665W وانفرتر Deye 80kW')",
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

DEFAULTS = {
    "lat": 21.10342, "lon": 39.25058, "land_l": 35.0, "land_w": 22.0, "site_rot": 0.0,
    "site_type": "concrete_roof", "system_type": "hybrid", "mounting_mode": "fixed_space_opt",
    "metal_type": "alu_6005_t5", "exposure": "C", "bldg_h": 9.0, "stair_h": 3.0, "stair_clr": 0.3,
    "stair_mode": "canopy_over", "fill_mode": "fill_max_roof", "target_kwp": 100.0, "battery_kwh": 0.0,
    "design_mode": "custom", "panel_key": "AIKO_665W_MDE72Dw", "inverter_key": "Deye_80kW_HV_Hybrid",
    "split_blocks_x": 1, "split_blocks_y": 1, "block_gap_m": 2.5, "manual_tilt_deg": None,
    "pitch_override": 0.0, "walkway_w": 0.70, "setback": 1.0, "project_name": "Solar_Plant_Amr_AI",
    "poly_local_xy": None, "ai_report": None, "auto_force_ongrid": True, "currency": "SAR",
    "excluded_ids": [], "brand_enabled": True,
    "brand_ar": "م. عمرو محمد للهندسة والطاقة الشمسية",
    "brand_en": "AMR MOHAMMED FOR SOLAR ENGINEERING",
    "brand_ray": "#f5b800", "brand_bar": "#1e3a5f", "custom_logo_b64": "", "show_1000m": True,
    "chat_messages": [],
}
for k, v in DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ==============================================================================
# 1. القائمة الجانبية (اللغة + حالة مفتاح AI + التحكم اليدوي الكامل)
# ==============================================================================
lang = st.sidebar.radio("Language / اللغة", ["ar", "en"], format_func=lambda x: "العربية" if x == "ar" else "English", horizontal=True)
T = TRANS[lang]
is_ar = lang == "ar"
if is_ar:
    st.markdown("<style>.stApp, .stSidebar { direction: rtl; text-align: right; } iframe { direction: ltr !important; }</style>", unsafe_allow_html=True)

saved_key = get_saved_api_key()
if saved_key:
    gemini_key = saved_key
    st.sidebar.success("🟢 AI Engineer Connected (Secrets)" if not is_ar else "🟢 المهندس الذكي متصل (مفتاح Secrets محفوظ)")
else:
    gemini_key = st.sidebar.text_input("🔑 Gemini API Key", type="password", placeholder="AIza... (or save in Streamlit Secrets)")
    if not gemini_key:
        st.sidebar.warning("Add `GEMINI_API_KEY` in Streamlit Secrets" if not is_ar else "أضف `GEMINI_API_KEY` في Streamlit Secrets لتفعيل المحادثة")

with st.sidebar.expander("🎨 Brand Logo / تعديل أو حذف الشعار", expanded=False):
    st.session_state.brand_enabled = st.checkbox("Show Logo / إظهار الشعار", value=st.session_state.brand_enabled)
    st.session_state.brand_ar = st.text_input("Arabic Title", value=st.session_state.brand_ar)
    st.session_state.brand_en = st.text_input("English Title", value=st.session_state.brand_en)
    bc1, bc2 = st.columns(2)
    st.session_state.brand_ray = bc1.color_picker("Sun", value=st.session_state.brand_ray)
    st.session_state.brand_bar = bc2.color_picker("Bars", value=st.session_state.brand_bar)
    up_logo = st.file_uploader("Upload Logo (PNG/SVG)", type=["png", "jpg", "svg"])
    if up_logo is not None:
        mime = "image/svg+xml" if up_logo.name.lower().endswith(".svg") else "image/png"
        st.session_state.custom_logo_b64 = f"data:{mime};base64," + base64.b64encode(up_logo.getvalue()).decode("ascii")
    if st.button("🗑️ Reset Logo"):
        st.session_state.custom_logo_b64 = ""
        st.rerun()

brand_cfg = {
    "enabled": st.session_state.brand_enabled, "ar_text": st.session_state.brand_ar,
    "en_text": st.session_state.brand_en, "ray_color": st.session_state.brand_ray,
    "bar_color": st.session_state.brand_bar, "custom_logo_b64": st.session_state.custom_logo_b64,
}
logo_uri = get_logo_data_uri(brand_cfg)

st.sidebar.subheader("Manual Controls / التحكم اليدوي")
coord_txt = st.sidebar.text_input("GPS (Decimal / DMS)", value=f"{st.session_state.lat}, {st.session_state.lon}")
if st.sidebar.button("📍 Move to GPS" if not is_ar else "📍 انتقال للإحداثية", use_container_width=True):
    parsed = parse_coords_text(coord_txt)
    if parsed:
        st.session_state.lat, st.session_state.lon = parsed
        st.session_state.poly_local_xy = None
        st.rerun()

st.session_state.project_name = st.sidebar.text_input("Project Name" if not is_ar else "اسم المشروع", value=st.session_state.project_name)
st_keys = list(T["sites"].keys())
st.session_state.site_type = st.sidebar.selectbox("Site Type" if not is_ar else "نوع الموقع", st_keys, index=st_keys.index(st.session_state.site_type), format_func=lambda k: T["sites"][k])
sys_keys = list(T["systems"].keys())
st.session_state.system_type = st.sidebar.selectbox("System Type" if not is_ar else "نوع المنظومة", sys_keys, index=sys_keys.index(st.session_state.system_type), format_func=lambda k: T["systems"][k])

mm_keys = list(MOUNTING_MODES.keys())
st.session_state.mounting_mode = st.sidebar.selectbox(
    "Mounting / Tracking" if not is_ar else "نظام الهيكل / التتبع",
    mm_keys, index=mm_keys.index(st.session_state.mounting_mode),
    format_func=lambda k: MOUNTING_MODES[k]["name_ar" if is_ar else "name_en"],
)
mt_keys = list(METALS_DB.keys())
st.session_state.metal_type = st.sidebar.selectbox(
    "Structural Metal" if not is_ar else "نوع المعدن (ISO 9223)",
    mt_keys, index=mt_keys.index(st.session_state.metal_type),
    format_func=lambda k: METALS_DB[k]["name_ar" if is_ar else "name_en"],
)

c_l, c_w = st.sidebar.columns(2)
st.session_state.land_l = c_l.number_input("Length (m)" if not is_ar else "الطول (م)", 4.0, 600.0, float(st.session_state.land_l), 1.0)
st.session_state.land_w = c_w.number_input("Width (m)" if not is_ar else "العرض (م)", 4.0, 600.0, float(st.session_state.land_w), 1.0)

with st.sidebar.expander("⚙️ Advanced Engineering Settings" if not is_ar else "⚙️ إعدادات التجزئة والمعدات والأكواد"):
    st.session_state.exposure = st.selectbox("ASCE 7-22 Wind Exposure", ["B", "C", "D"], index=["B", "C", "D"].index(st.session_state.exposure))
    c_sx, c_sy, c_bg = st.columns(3)
    st.session_state.split_blocks_x = c_sx.number_input("Split X", 1, 6, int(st.session_state.split_blocks_x))
    st.session_state.split_blocks_y = c_sy.number_input("Split Y", 1, 6, int(st.session_state.split_blocks_y))
    st.session_state.block_gap_m = c_bg.number_input("Gap(m)", 1.0, 10.0, float(st.session_state.block_gap_m), 0.5)
    st.session_state.site_rot = st.slider("Site Rotation (°)", -90.0, 90.0, float(st.session_state.site_rot), 1.0)
    st.session_state.setback = st.slider("Setback (m)", 0.3, 5.0, float(st.session_state.setback), 0.1)
    st.session_state.walkway_w = st.slider("Walkway (m)", 0.4, 2.0, float(st.session_state.walkway_w), 0.05)
    fm_keys = list(T["fill_modes"].keys())
    st.session_state.fill_mode = st.selectbox("Sizing Mode", fm_keys, index=fm_keys.index(st.session_state.fill_mode), format_func=lambda k: T["fill_modes"][k])
    if st.session_state.fill_mode == "target_capacity":
        st.session_state.target_kwp = st.number_input("Target kWp", 3.0, 10000.0, float(st.session_state.target_kwp), 5.0)
    st.session_state.design_mode = st.radio("Equipment", ["auto_best", "custom"], index=0 if st.session_state.design_mode == "auto_best" else 1, horizontal=True)
    if st.session_state.design_mode == "custom":
        pk_l, ik_l = list(PANELS_DB.keys()), list(INVERTERS_DB.keys())
        st.session_state.panel_key = st.selectbox("Panel", pk_l, index=pk_l.index(st.session_state.panel_key), format_func=lambda k: PANELS_DB[k]["name"])
        st.session_state.inverter_key = st.selectbox("Inverter", ik_l, index=ik_l.index(st.session_state.inverter_key), format_func=lambda k: INVERTERS_DB[k]["name"])
    st.session_state.currency = st.radio("Currency", ["SAR", "USD"], index=0 if st.session_state.currency == "SAR" else 1, horizontal=True)
    st.session_state.show_1000m = st.checkbox("Load 1000m 3D Surroundings", value=st.session_state.show_1000m)

# ==============================================================================
# 2. الترويسة + تشغيل المحرك الهندسي الحي
# ==============================================================================
hdr1, hdr2 = st.columns([1.2, 6.8]) if brand_cfg["enabled"] else st.columns([0.01, 7.99])
if brand_cfg["enabled"]:
    if brand_cfg["custom_logo_b64"]:
        hdr1.markdown(f'<img src="{brand_cfg["custom_logo_b64"]}" style="width:105px;border-radius:10px;"/>', unsafe_allow_html=True)
    else:
        hdr1.markdown(build_logo_svg(brand_cfg["ar_text"], brand_cfg["en_text"], brand_cfg["ray_color"], brand_cfg["bar_color"], size_px=110), unsafe_allow_html=True)
hdr2.title(T["title"])
hdr2.caption(T["subtitle"])

cfg = build_cfg_from_state(st.session_state)
currency = cfg["currency"]
climate = fetch_nasa_climate(round(cfg["lat"], 3), round(cfg["lon"], 3))
design = run_engineering_design(cfg, climate, polygon_local_xy=st.session_state.poly_local_xy)
audit_notes = run_code_audit(design, lang)

m1, m2, m3, m4 = st.columns(4)
m1.metric("Active Panels" if not is_ar else "الألواح المعتمدة", f"{design['total_panels']} pcs", f"{design['mounting_mode']} | {design['splits_xy'][0]}×{design['splits_xy'][1]}")
m2.metric("Installed DC" if not is_ar else "القدرة المركبة", f"{design['actual_dc_kwp']} kWp", f"DC/AC: {design['dc_ac_ratio']} ({design['num_inverters']}x Inv)")
m3.metric("Annual Yield" if not is_ar else "الإنتاج السنوي", f"{design['annual_yield_kwh']:,.0f} kWh/yr", f"Concrete: {design['concrete_vol']} m³")
m4.metric("Est. Cost" if not is_ar else "التكلفة التقديرية", f"{design['grand_total']:,.0f} {currency}", f"Tilt: {design['tilt_deg']}° | Pitch: {design['row_pitch']}m")

dl1, dl2, dl3 = st.columns(3)
dl1.download_button(T["dl_dxf"], data=build_dxf_bytes(st.session_state.project_name, cfg, design, st.session_state.poly_local_xy), file_name=f"{st.session_state.project_name}.dxf", mime="application/dxf", use_container_width=True)
dl2.download_button(T["dl_ifc"], data=build_ifc_bytes(st.session_state.project_name, cfg, design), file_name=f"{st.session_state.project_name}_Revit.ifc", mime="application/octet-stream", use_container_width=True)
dl3.download_button(T["dl_xlsx"], data=build_excel_bytes(st.session_state.project_name, cfg, design, climate, lang), file_name=f"{st.session_state.project_name}_BOQ.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True)

tab_chat, tab_map, tab_3d, tab_2d, tab_pdf, tab_boq = st.tabs([T["tab_chat"], T["tab_map"], T["tab_3d"], T["tab_2d"], T["tab_pdf"], T["tab_boq"]])

# ==============================================================================
# 3. التبويب 1: المهندس الاستشاري الذكي (محادثة حقيقية + مرفقات + استدعاء أدوات)
# ==============================================================================
with tab_chat:
    # أزرار مهام هندسية جاهزة بضغطة زر لتجربة قوة المهندس الذكي
    qb1, qb2, qb3, qb4 = st.columns(4)
    quick_prompt = None
    if qb1.button("🏆 قارن أفضل توجيه لملء السطح" if is_ar else "🏆 Compare Roof Orientations", use_container_width=True):
        quick_prompt = "قارن لي جميع خيارات التوجيه والهيكل المتاحة لهذا الموقع (ثابت مثالي، ثابت منخفض، شرق-غرب، أو متتبع) بجدول واضح بالأرقام، واختر وطبق الأفضل لأعلى إنتاجية سنوية." if is_ar else "Compare all structural/orientation scenarios for this site in a clear table, recommend the best option for maximum annual kWh yield, and apply it."
    if qb2.button("⚡ تدقيق السلاسل والكابلات والحماية" if is_ar else "⚡ Electrical & IEC 62548 Audit", use_container_width=True):
        quick_prompt = "راجع التصميم الكهربائي الحالي بالكامل (السلاسل، جهد البرد IEC 62548، هبوط الجهد SBC 401، الحماية والتأريض) وأعطني توصياتك الاستشارية." if is_ar else "Audit the current electrical design (strings, IEC 62548 cold Voc, SBC 401 voltage drop, protection & earthing) and provide engineering recommendations."
    if qb3.button("🔩 خطة التركيب وعزوم المسامير IEC 62446" if is_ar else "🔩 Torques & IEC 62446 Plan", use_container_width=True):
        quick_prompt = "أعطني جدول عزوم شد المسامير وخطة الاختبار والتشغيل والتسليم الميداني وفق IEC 62446 لهذا المشروع تحديداً." if is_ar else "Generate the fastener torque table and IEC 62446 commissioning test plan for this exact design."
    if qb4.button("🗑️ مسح المحادثة" if is_ar else "🗑️ Clear Chat", use_container_width=True):
        st.session_state.chat_messages = []
        st.rerun()

    # مرفق اختياري للمحادثة (صورة موقع أو فاتورة كهرباء أو ملف PDF)
    chat_file = st.file_uploader(
        "📎 أرفق صورة موقع، مخطط، فاتورة كهرباء، أو ملف PDF ليحلله المهندس الذكي مع رسالتك (اختياري)" if is_ar else "📎 Attach site photo, sketch, utility bill, or PDF for the AI Engineer (Optional)",
        type=["png", "jpg", "jpeg", "pdf"],
        key="chat_attach",
    )

    if not st.session_state.chat_messages:
        welcome = (
            "أهلاً بك يا مهندس عمرو. أنا **المهندس الاستشاري الذكي للطاقة الشمسية**.\n\n"
            "يمكنك التعامل معي بالمحادثة الطبيعية تماماً: أعطني إحداثيات موقعك أو ارفع صورة السطح أو ملف PDF للمشروع، وسأقوم بدراسة المناخ والرياح، مقارنة أفضل خيارات التوجيه والهيكل لملء كامل المساحة بأعلى إنتاجية، وتحديث المخطط 3D و2D وملفات AutoCAD وRevit وجدول الكميات تلقائياً."
            if is_ar
            else "Welcome! I am your **AI Solar Engineering Consultant**. Share any GPS coordinates, upload a site photo or project PDF, or describe your requirements—I will analyze the climate, compare optimal layouts, verify ASCE 7-22 / IEC 62548 / SBC 401 compliance, and build the live 3D, 2D, AutoCAD, Revit, and BOQ outputs automatically."
        )
        with st.chat_message("assistant"):
            st.markdown(welcome)

    for m in st.session_state.chat_messages:
        with st.chat_message(m["role"]):
            if m.get("trace"):
                with st.expander("⚙️ الخطوات والأدوات الهندسية المنفّذة" if is_ar else "⚙️ Executed Engineering Tools"):
                    for step in m["trace"]:
                        st.markdown(f"- {step}")
            st.markdown(m["content"])

    typed_prompt = st.chat_input(T["chat_placeholder"])
    active_prompt = quick_prompt or typed_prompt

    if active_prompt:
        with st.chat_message("user"):
            st.markdown(active_prompt)
            if chat_file is not None:
                st.caption(f"📎 {chat_file.name}")

        att_bytes = chat_file.getvalue() if chat_file is not None else None
        att_mime = chat_file.type if chat_file is not None else None
        att_name = chat_file.name if chat_file is not None else None

        with st.chat_message("assistant"):
            with st.status("🧠 المهندس الذكي يدرس الموقع ويشغّل المحركات الهندسية..." if is_ar else "🧠 AI Solar Engineer analyzing site & running engineering tools...", expanded=True) as status_box:
                res = run_solar_agent_turn(
                    user_text=active_prompt,
                    state=st.session_state,
                    api_key=gemini_key,
                    lang=lang,
                    attached_bytes=att_bytes,
                    attached_mime=att_mime,
                    attached_name=att_name,
                )
                for step in res["tool_trace"]:
                    st.markdown(f"- {step}")
                status_box.update(
                    label="✅ اكتمل التحليل والتصميم الهندسي" if is_ar else "✅ Engineering Analysis & Design Complete",
                    state="complete",
                    expanded=False,
                )
            st.markdown(res["reply"])

        st.session_state.chat_messages.append({"role": "user", "content": active_prompt})
        st.session_state.chat_messages.append({"role": "assistant", "content": res["reply"], "trace": res["tool_trace"]})
        if res["design_changed"]:
            st.rerun()

# تجهيز صور القمر والمحيط للتبويبات الهندسية
sat = fetch_dual_satellite(round(cfg["lat"], 5), round(cfg["lon"], 5), round(cfg["land_l"], 1), round(cfg["land_w"], 1), round(st.session_state.site_rot, 1))
ctx_1000m = fetch_context_1000m(round(cfg["lat"], 4), round(cfg["lon"], 4), 1000) if st.session_state.show_1000m else {"buildings": [], "roads": [], "trees": [], "count_b": 0, "count_r": 0}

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
    "ctx1000": ctx_1000m, "polyXY": st.session_state.poly_local_xy, "excludedIds": cfg["excluded_ids"],
    "svgs": SVG_DETAILS, "logoUri": logo_uri,
}

# ==============================================================================
# 4. التبويب 2: خريطة الأقمار الصناعية
# ==============================================================================
with tab_map:
    fmap = folium.Map(location=[cfg["lat"], cfg["lon"]], zoom_start=18, max_zoom=21, tiles=None)
    folium.TileLayer(tiles="https://mt1.google.com/vt/lyrs=y&x={x}&y={y}&z={z}", attr="Google Satellite", name="Google Satellite", max_zoom=21).add_to(fmap)
    folium.TileLayer(tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}", attr="Esri Satellite", name="Esri Satellite", max_zoom=20).add_to(fmap)
    folium.Marker([cfg["lat"], cfg["lon"]], tooltip=f"Site: {cfg['lat']}, {cfg['lon']}").add_to(fmap)
    folium.Circle([cfg["lat"], cfg["lon"]], radius=1000, color="#38bdf8", weight=1.2, fill=False).add_to(fmap)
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
        if ca1.button("🤖 Move Here & Auto-Inspect" if not is_ar else "🤖 الانتقال هنا وفحص الموقع", type="primary", use_container_width=True):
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
        if ca2.button("✅ Apply Exact Polygon" if not is_ar else "✅ اعتماد حدود السطح المرسومة بدقة", type="primary", use_container_width=True):
            st.session_state.lat, st.session_state.lon = drawn_info["lat"], drawn_info["lon"]
            st.session_state.land_l, st.session_state.land_w, st.session_state.site_rot = drawn_info["length_m"], drawn_info["width_m"], drawn_info["rot_deg"]
            st.session_state.poly_local_xy = drawn_info["local_poly_xy"]
            sat_t = fetch_dual_satellite(drawn_info["lat"], drawn_info["lon"], drawn_info["length_m"], drawn_info["width_m"], drawn_info["rot_deg"])
            res = auto_inspect_site(drawn_info["lat"], drawn_info["lon"], sat_t["near_bytes"], sat_t["m_per_px"], keep_dims=True, gemini_api_key=gemini_key)
            st.session_state.site_type, st.session_state.metal_type, st.session_state.mounting_mode = res["site_type"], res["metal_type"], res["mounting_mode"]
            st.session_state.exposure, st.session_state.bldg_h, st.session_state.ai_report = res["exposure"], res["bldg_h"], res
            st.rerun()

# ==============================================================================
# 5. التبويب 3: المحاكاة 3D بمحيط 1000م
# ==============================================================================
with tab_3d:
    three_html = r"""
    <!DOCTYPE html><html><head><meta charset="utf-8" />
    <style>
      body { margin:0; overflow:hidden; background:#0b1220; font-family:Tahoma,sans-serif; user-select:none; }
      #hud { position:absolute; top:10px; left:10px; z-index:10; display:flex; gap:6px; flex-wrap:wrap; }
      button { background:#1e293b; color:#fff; border:1px solid #475569; padding:6px 10px; border-radius:6px; cursor:pointer; font-weight:bold; font-size:12px; }
      button:hover { background:#2563eb; }
      #wm { position:absolute; bottom:56px; right:14px; width:92px; opacity:0.9; pointer-events:none; z-index:12; border-radius:50%; }
      #sunbar { position:absolute; bottom:10px; left:50%; transform:translateX(-50%); background:rgba(15,23,42,0.92); color:#f8fafc; padding:8px 14px; border-radius:10px; border:1px solid #334155; display:flex; align-items:center; gap:10px; z-index:10; font-size:12px; }
      #inspect { position:absolute; top:10px; right:10px; width:300px; max-height:80vh; overflow-y:auto; background:rgba(15,23,42,0.96); color:#f1f5f9; padding:12px; border-radius:10px; border-right:4px solid #22c55e; font-size:12px; display:none; z-index:20; direction:rtl; text-align:right; }
      #inspect .svgbox { background:#f8fafc; border-radius:6px; padding:4px; margin-bottom:8px; }
      #inspect .svgbox svg { width:100%; height:110px; display:block; }
    </style>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/controls/OrbitControls.js"></script>
    </head><body>
      <div id="hud">
        <button onclick="setIsoView()">🧊 3D Iso</button>
        <button onclick="setTopView()">🗺️ Top View</button>
        <button onclick="setWideView()">🌍 1000m Context</button>
        <button onclick="togglePanels()">☀️ Panels On/Off</button>
        <button onclick="toggleCtx()">🏙️ Buildings On/Off</button>
      </div>
      <img id="wm" style="display:none;" />
      <div id="inspect"></div>
      <div id="sunbar">
        <span>☀️ <b>Sun:</b></span>
        <select id="season" onchange="updateSun()" style="background:#0f172a;color:#fff;border:1px solid #475569;border-radius:4px;padding:3px;">
          <option value="-23.45">Dec 21</option><option value="0" selected>Equinox</option><option value="23.45">Jun 21</option>
        </select>
        <input id="sunHour" type="range" min="6.5" max="17.5" step="0.25" value="10.5" oninput="updateSun()" style="width:150px;" />
        <span id="hourLbl" style="min-width:65px;font-weight:bold;color:#facc15;">10:30 AM</span>
      </div>
      <script>
        const D = __SCENE_DATA__;
        if (D.logoUri) { const wm = document.getElementById("wm"); wm.src = D.logoUri; wm.style.display = "block"; }
        const scene = new THREE.Scene(); scene.background = new THREE.Color(0x93c5fd); scene.fog = new THREE.Fog(0xdbeafe, 450, 1850);
        const camera = new THREE.PerspectiveCamera(45, window.innerWidth/window.innerHeight, 0.3, 3500);
        const renderer = new THREE.WebGLRenderer({ antialias: true }); renderer.setSize(window.innerWidth, window.innerHeight); renderer.shadowMap.enabled = true;
        document.body.appendChild(renderer.domElement);
        const controls = new THREE.OrbitControls(camera, renderer.domElement); controls.enableDamping = true; controls.maxPolarAngle = Math.PI/2 - 0.02;
        scene.add(new THREE.HemisphereLight(0xffffff, 0x7c6f5b, 0.72));
        const sun = new THREE.DirectionalLight(0xfffbeb, 1.3); sun.castShadow = true;
        const sc = Math.max(65, Math.max(D.landL, D.landW)*1.25);
        sun.shadow.camera.left=-sc; sun.shadow.camera.right=sc; sun.shadow.camera.top=sc; sun.shadow.camera.bottom=-sc; sun.shadow.mapSize.set(2048,2048); scene.add(sun);

        const texLoader = new THREE.TextureLoader();
        const wideMat = new THREE.MeshStandardMaterial({ color: 0xb8a994, roughness: 0.96 });
        if (D.wideImg) { wideMat.map = texLoader.load(D.wideImg); wideMat.color.setHex(0xffffff); }
        const widePlane = new THREE.Mesh(new THREE.PlaneGeometry(D.wideSpanM, D.wideSpanM), wideMat); widePlane.rotation.x=-Math.PI/2; widePlane.position.y=-0.12; widePlane.receiveShadow=true; scene.add(widePlane);
        const nearMat = new THREE.MeshStandardMaterial({ color: 0xb8a994, roughness: 0.94 });
        if (D.nearImg) { nearMat.map = texLoader.load(D.nearImg); nearMat.color.setHex(0xffffff); }
        const nearPlane = new THREE.Mesh(new THREE.PlaneGeometry(D.nearSpanM, D.nearSpanM), nearMat); nearPlane.rotation.x=-Math.PI/2; nearPlane.position.y=-0.02; nearPlane.receiveShadow=true; scene.add(nearPlane);
        scene.add(new THREE.ArrowHelper(new THREE.Vector3(0,0,-1), new THREE.Vector3(-D.landL/2-4, 0.5, 0), 6, 0xef4444, 1.5, 1.0));

        const ctxGroup = new THREE.Group();
        const bMat = new THREE.MeshStandardMaterial({ color: 0xe2ddd5, roughness: 0.85 });
        const rMat = new THREE.MeshStandardMaterial({ color: 0x334155, roughness: 0.95 });
        (D.ctx1000.buildings || []).forEach(b => {
          const m = new THREE.Mesh(new THREE.BoxGeometry(b.w, b.h, b.d), bMat); m.position.set(b.cx, b.h/2-0.05, b.cz);
          if (b.near) { m.castShadow=true; m.receiveShadow=true; } ctxGroup.add(m);
        });
        (D.ctx1000.roads || []).forEach(rd => {
          for (let i=0; i<rd.pts.length-1; i++) {
            const p1=rd.pts[i], p2=rd.pts[i+1], dx=p2[0]-p1[0], dz=p2[1]-p1[1], len=Math.hypot(dx,dz);
            if (len<1) continue;
            const seg = new THREE.Mesh(new THREE.PlaneGeometry(len, rd.w), rMat);
            seg.rotation.x=-Math.PI/2; seg.rotation.z=-Math.atan2(dz,dx); seg.position.set((p1[0]+p2[0])/2,-0.06,(p1[1]+p2[1])/2); ctxGroup.add(seg);
          }
        });
        scene.add(ctxGroup);

        const siteGroup = new THREE.Group(); siteGroup.rotation.y = THREE.MathUtils.degToRad(D.siteRotDeg); scene.add(siteGroup);
        const bLine = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.BoxGeometry(D.landL, 0.08, D.landW)), new THREE.LineBasicMaterial({ color: 0x22c55e })); bLine.position.y=0.05; siteGroup.add(bLine);

        const matSteel = new THREE.MeshStandardMaterial({ color: 0xcbd5e1, metalness: 0.7, roughness: 0.3 });
        const matDark = new THREE.MeshStandardMaterial({ color: 0x334155, metalness: 0.6, roughness: 0.4 });
        const matConc = new THREE.MeshStandardMaterial({ color: 0x78716c, roughness: 0.95 });
        const matWalk = new THREE.MeshStandardMaterial({ color: 0xfacc15, roughness: 0.7 });
        const matPanel = new THREE.MeshStandardMaterial({ color: 0x0b1f3f, metalness: 0.55, roughness: 0.18 });
        const pickables = [];
        function regPick(m, meta) { m.userData = { meta }; pickables.push(m); return m; }

        D.rails.forEach(rl => {
          const rLen = Math.max(0.5, rl.x2-rl.x1), xMid=(rl.x1+rl.x2)/2 - D.landL/2;
          [[D.landW/2-rl.y_front, D.frontH+0.04], [D.landW/2-rl.y_rear, D.rearH+0.04]].forEach(([zv, yv]) => {
            const rm = new THREE.Mesh(new THREE.BoxGeometry(rLen, 0.05, 0.05), matSteel); rm.position.set(xMid, yv, zv); siteGroup.add(rm);
          });
        });
        D.columns.forEach((c, idx) => {
          const x3=c.x-D.landL/2, zF=D.landW/2-c.y_front, zM=D.landW/2-c.y_mid, zR=D.landW/2-c.y_rear;
          if (D.siteType==="metal_hangar") {
            [zF, zR].forEach(zv => { const cl = new THREE.Mesh(new THREE.BoxGeometry(0.1,0.08,0.09), matSteel); cl.position.set(x3,0.04,zv); siteGroup.add(regPick(cl, {title:`S-5! Clamp #${idx+1}`, svg:"s5_clamp", info:D.foundSpec})); });
          } else if (D.isTracker || D.siteType==="carport") {
            const colH=(D.frontH+D.rearH)/2;
            const ft = new THREE.Mesh(new THREE.BoxGeometry(D.pedestal[0],0.35,D.pedestal[1]), matConc); ft.position.set(x3,0.17,zM); siteGroup.add(regPick(ft, {title:`Footing #${idx+1}`, svg:"pedestal", info:D.foundSpec}));
            const cl = new THREE.Mesh(new THREE.BoxGeometry(0.18,colH,0.18), matDark); cl.position.set(x3,colH/2,zM); cl.castShadow=true; siteGroup.add(regPick(cl, {title:`Post #${idx+1}`, svg:D.isTracker?"tracker_drive":"ibeam", info:D.colProfile}));
          } else {
            const pedH = D.siteType==="ground_mount" ? 0.35 : D.pedestal[2];
            [zF, zR].forEach(zv => { const pd = new THREE.Mesh(new THREE.BoxGeometry(D.pedestal[0],pedH,D.pedestal[1]), matConc); pd.position.set(x3,pedH/2,zv); siteGroup.add(regPick(pd, {title:`Foundation #${idx+1}`, svg:D.siteType==="concrete_roof"?"ballast":"pedestal", info:D.foundSpec})); });
            const cf = new THREE.Mesh(new THREE.BoxGeometry(0.11,D.frontH,0.11), matSteel); cf.position.set(x3,D.frontH/2,zF); siteGroup.add(cf);
            const cr = new THREE.Mesh(new THREE.BoxGeometry(0.11,D.rearH,0.11), matSteel); cr.position.set(x3,D.rearH/2,zR); siteGroup.add(cr);
            const rf = new THREE.Mesh(new THREE.BoxGeometry(0.09,0.11,D.tableSlopedLen+0.2), matSteel); rf.position.set(x3,(D.frontH+D.rearH)/2,zM); rf.rotation.x=D.tiltRad; siteGroup.add(rf);
          }
        });
        D.walkways.forEach(w => { const wm = new THREE.Mesh(new THREE.BoxGeometry(w.l,0.04,w.w), matWalk); wm.position.set(w.x+w.l/2-D.landL/2, 0.03, D.landW/2-(w.y+w.w/2)); siteGroup.add(wm); });

        const panelsGroup = new THREE.Group(), trackerMeshes = [];
        const pGeo = new THREE.BoxGeometry(D.panelW-0.02, 0.035, D.panelL-0.02), eGeo = new THREE.EdgesGeometry(pGeo), eMat = new THREE.LineBasicMaterial({ color: 0x60a5fa });
        D.panels.forEach(p => {
          const x3=(p.x+D.panelW/2)-D.landL/2, yC=p.y+D.panelProjH/2, z3=D.landW/2-yC;
          const y3 = D.isTracker ? ((D.frontH+D.rearH)/2+0.14) : (D.frontH + (yC-p.y_row)*Math.tan(D.tiltRad) + 0.09);
          const m = new THREE.Mesh(pGeo, matPanel); m.position.set(x3,y3,z3); m.rotation.x = D.isTracker ? 0 : (D.tiltRad*(p.orient||1)); m.castShadow=true; m.add(new THREE.LineSegments(eGeo,eMat));
          panelsGroup.add(regPick(m, {title:`Panel #P${p.id} (${p.block})`, svg:"panel", info:`${D.panelName} | Tilt: ${D.tiltDeg}° | Pitch: ${D.rowPitch}m`}));
          if (D.isTracker) trackerMeshes.push(m);
        });
        siteGroup.add(panelsGroup);

        function updateSun() {
          const hr=parseFloat(document.getElementById("sunHour").value), decl=parseFloat(document.getElementById("season").value)*Math.PI/180;
          const phi=D.lat*Math.PI/180, H=(hr-12)*15*Math.PI/180;
          const alt=Math.max(0.12, Math.asin(Math.max(-1,Math.min(1, Math.sin(phi)*Math.sin(decl)+Math.cos(phi)*Math.cos(decl)*Math.cos(H)))));
          let az=Math.acos(Math.max(-1,Math.min(1, (Math.sin(decl)-Math.sin(phi)*Math.sin(alt))/(Math.cos(phi)*Math.cos(alt)+1e-6))));
          if (hr>12) az=2*Math.PI-az;
          sun.position.set(140*Math.cos(alt)*Math.sin(az), 140*Math.sin(alt), -140*Math.cos(alt)*Math.cos(az));
          if (D.isTracker) trackerMeshes.forEach(m => { m.rotation.z = Math.max(-0.95, Math.min(0.95, -(hr-12)*0.18)); });
          const hh=Math.floor(hr), mm=Math.round((hr-hh)*60), ap=hh>=12?"PM":"AM", h12=((hh+11)%12)+1;
          document.getElementById("hourLbl").innerText=`${h12}:${mm<10?'0'+mm:mm} ${ap}`;
        }
        updateSun();

        const rc = new THREE.Raycaster(), ms = new THREE.Vector2();
        renderer.domElement.addEventListener("pointerup", e => {
          const r = renderer.domElement.getBoundingClientRect();
          ms.x=((e.clientX-r.left)/r.width)*2-1; ms.y=-((e.clientY-r.top)/r.height)*2+1;
          rc.setFromCamera(ms, camera);
          const hits = rc.intersectObjects(pickables, false);
          const box = document.getElementById("inspect");
          if (hits.length>0) {
            const mt = hits[0].object.userData.meta;
            box.innerHTML = `<div style="display:flex;justify-content:space-between;color:#4ade80;font-weight:bold;margin-bottom:6px;"><span>${mt.title}</span><span onclick="document.getElementById('inspect').style.display='none'" style="cursor:pointer;">✕</span></div><div class="svgbox">${D.svgs[mt.svg]||""}</div><div>${mt.info}</div>`;
            box.style.display="block";
          }
        });
        const maxD=Math.max(D.landL,D.landW);
        function setIsoView(){ camera.position.set(-maxD*0.75,maxD*0.6+D.frontH,maxD*0.85); controls.target.set(0,D.frontH/2,0); controls.update(); }
        function setTopView(){ camera.position.set(0,maxD*1.45,0.01); controls.target.set(0,0,0); controls.update(); }
        function setWideView(){ camera.position.set(-280,260,320); controls.target.set(0,0,0); controls.update(); }
        function togglePanels(){ panelsGroup.visible=!panelsGroup.visible; }
        function toggleCtx(){ ctxGroup.visible=!ctxGroup.visible; }
        setIsoView();
        window.addEventListener("resize", ()=>{ camera.aspect=window.innerWidth/window.innerHeight; camera.updateProjectionMatrix(); renderer.setSize(window.innerWidth,window.innerHeight); });
        (function anim(){ requestAnimationFrame(anim); controls.update(); renderer.render(scene,camera); })();
      </script></body></html>
    """.replace("__SCENE_DATA__", json.dumps(scene_payload))
    components.html(three_html, height=580)

# ==============================================================================
# 6. التبويب 4: محرر 2D CAD والقطاع الجانبي
# ==============================================================================
with tab_2d:
    cad2d_html = r"""
    <!DOCTYPE html><html><head><meta charset="utf-8" />
    <style>
      body { margin:0; overflow:hidden; background:#0f172a; font-family:Tahoma,sans-serif; color:#fff; user-select:none; }
      #bar { position:absolute; top:8px; left:8px; right:8px; z-index:10; background:rgba(15,23,42,0.94); padding:8px 12px; border-radius:8px; border:1px solid #334155; display:flex; flex-wrap:wrap; gap:8px; align-items:center; font-size:12px; }
      button { background:#1e293b; color:#fff; border:1px solid #475569; padding:5px 10px; border-radius:5px; cursor:pointer; font-weight:bold; font-size:12px; }
      button.active { background:#2563eb; }
      canvas { display:block; width:100vw; height:100vh; cursor:grab; }
    </style></head><body>
      <div id="bar">
        <button id="vPlan" class="active" onclick="setModeView('plan')">🗺️ Plan View</button>
        <button id="vSide" onclick="setModeView('side')">📐 Side Section</button>
        <label><input type="checkbox" id="lySat" checked onchange="draw()"> 🛰️ Sat</label>
        <input type="range" id="satOp" min="0" max="1" step="0.05" value="0.7" oninput="draw()" style="width:60px;">
        <button onclick="resetView()">🎯 Fit</button>
        <button onclick="savePng()" style="background:#059669;">📥 PNG</button>
      </div>
      <canvas id="c"></canvas>
      <script>
        const D = __SCENE_DATA__, cvs = document.getElementById("c"), ctx = cvs.getContext("2d");
        let cam={x:0,y:0,s:16}, drag=false, ds={x:0,y:0}, viewMode="plan";
        const roofImg = new Image(); let imgReady = false;
        if (D.roofImg) { roofImg.onload=()=>{imgReady=true; draw();}; roofImg.src=D.roofImg; }
        function setModeView(m){ viewMode=m; document.getElementById("vPlan").className=m==="plan"?"active":""; document.getElementById("vSide").className=m==="side"?"active":""; resetView(); }
        function resize(){ cvs.width=window.innerWidth; cvs.height=window.innerHeight; resetView(); }
        function resetView(){
          if (viewMode==="plan") { cam.s=Math.min((cvs.width-120)/D.landL,(cvs.height-140)/D.landW); cam.x=(cvs.width-D.landL*cam.s)/2; cam.y=(cvs.height+D.landW*cam.s)/2+10; }
          else { cam.s=Math.min((cvs.width-140)/(D.tableHorizDepth+D.rowPitch+3),(cvs.height-180)/(D.rearH+3)); cam.x=cvs.width*0.24; cam.y=cvs.height*0.72; }
          draw();
        }
        const sx=x=>cam.x+x*cam.s, sy=y=>cam.y-y*cam.s;
        function draw(){
          ctx.fillStyle="#0f172a"; ctx.fillRect(0,0,cvs.width,cvs.height);
          if (viewMode==="side") {
            ctx.strokeStyle="#22c55e"; ctx.lineWidth=3; ctx.beginPath(); ctx.moveTo(sx(-2),sy(0)); ctx.lineTo(sx(D.rowPitch+D.tableHorizDepth+2),sy(0)); ctx.stroke();
            for (let r=0; r<2; r++) {
              const ox=r*D.rowPitch;
              ctx.strokeStyle="#38bdf8"; ctx.lineWidth=6; ctx.beginPath(); ctx.moveTo(sx(ox),sy(D.frontH)); ctx.lineTo(sx(ox+D.tableHorizDepth),sy(D.rearH)); ctx.stroke();
            }
            return;
          }
          if (document.getElementById("lySat").checked && imgReady) { ctx.save(); ctx.globalAlpha=parseFloat(document.getElementById("satOp").value); ctx.drawImage(roofImg, sx(0), sy(D.landW), D.landL*cam.s, D.landW*cam.s); ctx.restore(); }
          ctx.strokeStyle="#22c55e"; ctx.lineWidth=2.5; ctx.strokeRect(sx(0), sy(D.landW), D.landL*cam.s, D.landW*cam.s);
          D.walkways.forEach(w=>{ ctx.fillStyle="rgba(250,204,21,0.55)"; ctx.fillRect(sx(w.x), sy(w.y+w.w), w.l*cam.s, w.w*cam.s); });
          D.panels.forEach(p=>{ ctx.fillStyle="rgba(15,43,92,0.85)"; ctx.fillRect(sx(p.x), sy(p.y+D.panelProjH), D.panelW*cam.s, D.panelProjH*cam.s); ctx.strokeStyle="#60a5fa"; ctx.strokeRect(sx(p.x), sy(p.y+D.panelProjH), D.panelW*cam.s, D.panelProjH*cam.s); });
        }
        cvs.addEventListener("pointerdown", e=>{ drag=true; ds={x:e.clientX-cam.x,y:e.clientY-cam.y}; });
        window.addEventListener("pointerup", ()=>{ drag=false; });
        window.addEventListener("pointermove", e=>{ if(!drag)return; cam.x=e.clientX-ds.x; cam.y=e.clientY-ds.y; draw(); });
        cvs.addEventListener("wheel", e=>{ e.preventDefault(); const f=e.deltaY<0?1.12:0.89, ns=Math.max(3,Math.min(120,cam.s*f)), af=ns/cam.s; cam.x=e.clientX-(e.clientX-cam.x)*af; cam.y=e.clientY-(e.clientY-cam.y)*af; cam.s=ns; draw(); }, {passive:false});
        function savePng(){ const a=document.createElement("a"); a.download=`Solar_2D_${viewMode}.png`; a.href=cvs.toDataURL(); a.click(); }
        window.addEventListener("resize", resize); resize();
      </script></body></html>
    """.replace("__SCENE_DATA__", json.dumps(scene_payload))
    components.html(cad2d_html, height=560)

# ==============================================================================
# 7. التبويب 5: استمارات العميل وتحليل ملفات PDF
# ==============================================================================
with tab_pdf:
    pcol1, pcol2 = st.columns(2)
    with pcol1:
        st.subheader("📤 Upload Project PDF (AR / EN)" if not is_ar else "📤 رفع وتحليل ملف مشروع PDF")
        up_pdf = st.file_uploader("Upload PDF", type=["pdf"])
        if up_pdf is not None and st.button("🤖 Analyze PDF" if not is_ar else "🤖 تحليل الملف واستخراج البيانات", type="primary", use_container_width=True):
            st.session_state["last_pdf_res"] = analyze_uploaded_pdf(up_pdf.getvalue(), gemini_key)
        if "last_pdf_res" in st.session_state:
            rp = st.session_state["last_pdf_res"]
            st.info(f"**{rp['method']}**\n\n{rp['summary_ar'] if is_ar else rp['summary_en']}")
            if rp.get("data"):
                st.json(rp["data"])
                if st.button("✅ Apply PDF Data" if not is_ar else "✅ اعتماد البيانات وبناء التصميم", type="primary", use_container_width=True):
                    for fk, fv in rp["data"].items():
                        if fk in st.session_state and fv is not None:
                            st.session_state[fk] = fv
                    st.rerun()
    with pcol2:
        st.subheader("📝 Client Intake Form PDF" if not is_ar else "📝 توليد استمارة عميل PDF")
        with st.form("intake_form_v6"):
            f_lang = st.radio("PDF Language", ["ar", "en"], horizontal=True)
            f_client = st.text_input("Client Name / اسم العميل")
            f_contact = st.text_input("Phone / Email")
            f_kwh = st.number_input("Monthly kWh", 0.0, 500000.0, 15000.0, 500.0)
            f_notes = st.text_area("Notes / ملاحظات")
            gen_ok = st.form_submit_button("📄 Generate PDF" if not is_ar else "📄 إنشاء الاستمارة PDF", type="primary", use_container_width=True)
        if gen_ok:
            fp = {
                "project_name": st.session_state.project_name, "client_name": f_client, "contact": f_contact,
                "lat": cfg["lat"], "lon": cfg["lon"], "site_type": cfg["site_type"],
                "land_l": cfg["land_l"], "land_w": cfg["land_w"], "system_type": cfg["system_type"],
                "target_kwp": cfg["target_kwp"], "monthly_kwh": f_kwh, "mounting_mode": cfg["mounting_mode"],
                "metal_type": cfg["metal_type"], "panel_key": cfg["panel_key"], "inverter_key": cfg["inverter_key"],
                "notes": f_notes,
            }
            pdf_b = generate_client_intake_pdf(fp, lang=f_lang, brand_name=st.session_state.brand_ar if f_lang == "ar" else st.session_state.brand_en)
            st.download_button("⬇️ Download Intake PDF", data=pdf_b, file_name=f"Intake_{st.session_state.project_name}_{f_lang}.pdf", mime="application/pdf", use_container_width=True)

# ==============================================================================
# 8. التبويب 6: تدقيق الأكواد وجدول الكميات
# ==============================================================================
with tab_boq:
    for note in audit_notes:
        st.write(note)
    cols_boq = ["البند", "المواصفات الفنية", "الوحدة", "الكمية", f"سعر الوحدة ({currency})", f"الإجمالي ({currency})"] if is_ar else ["Item", "Technical Specification", "Unit", "Qty", f"Unit Price ({currency})", f"Total ({currency})"]
    st.dataframe([{cols_boq[0]: r[0], cols_boq[1]: r[1], cols_boq[2]: r[2], cols_boq[3]: r[3], cols_boq[4]: r[4], cols_boq[5]: round(r[3]*r[4], 2)} for r in design["boq_rows"]], use_container_width=True, hide_index=True)
    st.markdown(f"### 💰 {'التكلفة التقديرية للمشروع' if is_ar else 'Estimated Turnkey Total'}: **{design['grand_total']:,.2f} {currency}**")
