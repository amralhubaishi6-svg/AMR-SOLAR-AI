import math
from shapely.geometry import Polygon, box as shapely_box

# ==============================================================================
# 1. قواعد البيانات الهندسية (ألواح، انفرترات، معادن ISO 9223، أنظمة تثبيت وتتبع)
# ==============================================================================
PANELS_DB = {
    "AIKO_665W_MDE72Dw": {"name": "AIKO ABC N-Type 665W (MDE72Dw)", "power_w": 665, "len_m": 2.382, "wid_m": 1.134, "wt_kg": 33.5, "voc": 54.40, "vmp": 45.60, "imp": 14.59, "coeff_voc": -0.22, "price_sar": 475},
    "AIKO_650W": {"name": "AIKO ABC N-Type 650W", "power_w": 650, "len_m": 2.382, "wid_m": 1.134, "wt_kg": 33.0, "voc": 54.00, "vmp": 45.30, "imp": 14.35, "coeff_voc": -0.22, "price_sar": 455},
    "LONGi_HiMO7_620W": {"name": "LONGi Hi-MO 7 620W", "power_w": 620, "len_m": 2.382, "wid_m": 1.134, "wt_kg": 33.5, "voc": 52.80, "vmp": 44.10, "imp": 14.06, "coeff_voc": -0.23, "price_sar": 415},
    "Jinko_Neo_585W": {"name": "Jinko Tiger Neo 585W", "power_w": 585, "len_m": 2.278, "wid_m": 1.134, "wt_kg": 32.0, "voc": 52.70, "vmp": 43.90, "imp": 13.33, "coeff_voc": -0.25, "price_sar": 385},
    "Trina_Vertex_670W": {"name": "Trina Vertex N 670W", "power_w": 670, "len_m": 2.384, "wid_m": 1.303, "wt_kg": 38.7, "voc": 46.10, "vmp": 38.20, "imp": 17.54, "coeff_voc": -0.24, "price_sar": 460},
}

INVERTERS_DB = {
    "Sungrow_110kW_OnGrid": {"name": "Sungrow SG110CX (110kW On-Grid)", "type": "on_grid", "power_kw": 110, "max_pv_kw": 150, "max_dc_v": 1100, "nom_v": 600, "mppt_min": 200, "mppts": 9, "strings_per_mppt": 2, "max_imp_mppt": 30.0, "price_sar": 21500},
    "Huawei_100kW_OnGrid": {"name": "Huawei SUN2000-100KTL-M2 (100kW)", "type": "on_grid", "power_kw": 100, "max_pv_kw": 145, "max_dc_v": 1100, "nom_v": 600, "mppt_min": 200, "mppts": 10, "strings_per_mppt": 2, "max_imp_mppt": 30.0, "price_sar": 23500},
    "Huawei_50kW_OnGrid": {"name": "Huawei SUN2000-50KTL (50kW)", "type": "on_grid", "power_kw": 50, "max_pv_kw": 75, "max_dc_v": 1100, "nom_v": 600, "mppt_min": 200, "mppts": 4, "strings_per_mppt": 2, "max_imp_mppt": 30.0, "price_sar": 13500},
    "Deye_80kW_HV_Hybrid": {"name": "Deye SUN-80K-SG02HP3-EU-EM6 (80kW HV)", "type": "hybrid", "power_kw": 80, "max_pv_kw": 128, "max_dc_v": 1000, "nom_v": 650, "mppt_min": 150, "mppts": 6, "strings_per_mppt": 2, "max_imp_mppt": 36.0, "price_sar": 28500},
    "Deye_50kW_Hybrid": {"name": "Deye SUN-50K-SG01HP3 (50kW HV)", "type": "hybrid", "power_kw": 50, "max_pv_kw": 65, "max_dc_v": 1000, "nom_v": 600, "mppt_min": 150, "mppts": 4, "strings_per_mppt": 2, "max_imp_mppt": 36.0, "price_sar": 22500},
    "Veichi_37kW_Pump": {"name": "Veichi SI30-37kW Solar Pump", "type": "solar_pumping", "power_kw": 37, "max_pv_kw": 48, "max_dc_v": 850, "nom_v": 540, "mppt_min": 250, "mppts": 1, "strings_per_mppt": 6, "max_imp_mppt": 90.0, "price_sar": 7800},
    "Veichi_75kW_Pump": {"name": "Veichi SI30-75kW Solar Pump", "type": "solar_pumping", "power_kw": 75, "max_pv_kw": 98, "max_dc_v": 850, "nom_v": 540, "mppt_min": 250, "mppts": 1, "strings_per_mppt": 10, "max_imp_mppt": 165.0, "price_sar": 14800},
}

METALS_DB = {
    "hdg_s275": {
        "name_en": "Hot-Dip Galvanized Steel S275JR (≥85µm)",
        "name_ar": "حديد مجلفن بالغمس الساخن S275JR (≥85 ميكرون)",
        "fy_mpa": 275, "alpha": 11.7e-6, "max_run_m": 38.0, "cost_mult": 1.00,
        "fastener": "SS 304 (A2-70) Inland / SS 316 (A4-70) Coastal",
        "iso_env": "ISO 9223 C3–C4 (Heavy Frames, Ground, Carports)",
    },
    "magnelis_zm310": {
        "name_en": "Magnelis ZM310 / PosMAC (Zn-Al-Mg Self-Healing)",
        "name_ar": "فولاذ ماجنيليس ZM310 مقاوم للتآكل الساحلي والصحراوي",
        "fy_mpa": 320, "alpha": 11.7e-6, "max_run_m": 42.0, "cost_mult": 1.12,
        "fastener": "SS 316 (A4-70) Marine Grade",
        "iso_env": "ISO 9223 C4–C5 (Coastal, Desert, Solar Trackers)",
    },
    "alu_6005_t5": {
        "name_en": "Anodized Aluminum 6005-T5 (Lightweight Roof/Coastal)",
        "name_ar": "ألمنيوم مؤكسد 6005-T5 (خفيف الوزن للأسطح والسواحل)",
        "fy_mpa": 215, "alpha": 23.1e-6, "max_run_m": 20.0, "cost_mult": 1.18,
        "fastener": "SS 316 (A4-70) + EPDM Galvanic Isolation",
        "iso_env": "ISO 9223 C4–C5 (Hangars, Concrete Roofs, Low Dead Load)",
    },
    "pregalv_z275": {
        "name_en": "Pre-Galvanized Steel Z275 / G90 (Economical Dry Inland)",
        "name_ar": "حديد مجلفن بارد Z275 (اقتصادي للمناطق الداخلية الجافة)",
        "fy_mpa": 250, "alpha": 11.7e-6, "max_run_m": 36.0, "cost_mult": 0.88,
        "fastener": "SS 304 (A2-70)",
        "iso_env": "ISO 9223 C2–C3 (Dry Inland Only — Not for Coastal C5)",
    },
}

MOUNTING_MODES = {
    "fixed_optimal": {"name_en": "Fixed-Tilt (Optimal Annual Angle)", "name_ar": "هيكل ثابت (زاوية مثلى سنوياً)", "yield_mult": 1.00, "extra_sar_kw": 0.0, "is_tracker": False},
    "fixed_space_opt": {"name_en": "Fixed-Tilt (Space-Optimized Low Angle 8–10°)", "name_ar": "هيكل ثابت عالي الكثافة (زاوية منخفضة لتوفير المساحة)", "yield_mult": 0.96, "extra_sar_kw": -15.0, "is_tracker": False},
    "east_west_dome": {"name_en": "East-West 10° Dual-Pitch Dome (Max Density)", "name_ar": "ثابت شرق–غرب 10° (أقصى استغلال للمساحة بدون ظل)", "yield_mult": 0.93, "extra_sar_kw": 25.0, "is_tracker": False},
    "tracker_1p": {"name_en": "1P Single-Axis Solar Tracker (±55° Backtracking)", "name_ar": "متتبع شمسي أحادي المحور 1P (مع Backtracking وحساس رياح)", "yield_mult": 1.21, "extra_sar_kw": 290.0, "is_tracker": True},
    "tracker_2p": {"name_en": "2P Single-Axis Solar Tracker (Heavy Torque Tube)", "name_ar": "متتبع شمسي أحادي المحور 2P (أنبوب عزم مزدوج)", "yield_mult": 1.22, "extra_sar_kw": 320.0, "is_tracker": True},
    "tracker_dual": {"name_en": "Dual-Axis Solar Tracker (Azimuth + Elevation)", "name_ar": "متتبع شمسي ثنائي المحور (أقصى إنتاجية للّوح)", "yield_mult": 1.31, "extra_sar_kw": 650.0, "is_tracker": True},
}


def run_engineering_design(cfg: dict, climate: dict, polygon_local_xy=None, obstacles_xy=None) -> dict:
    """
    المحرك الهندسي المركزي الحتمي (ASCE 7-22 + ACI 318 + AISC/EC3 + IEC 62548 + ISO 9223 + Shapely).
    """
    lat = float(cfg.get("lat", 21.10342))
    lon = float(cfg.get("lon", 39.25058))
    site_type = cfg.get("site_type", "ground_mount")
    sys_type = cfg.get("system_type", "on_grid")
    mounting_mode = cfg.get("mounting_mode", "fixed_optimal")
    metal_key = cfg.get("metal_type", "hdg_s275")
    exposure = cfg.get("exposure", "C")
    land_l = max(4.0, float(cfg.get("land_l", 60.0)))
    land_w = max(4.0, float(cfg.get("land_w", 40.0)))
    bldg_h = float(cfg.get("bldg_h", 0.0))
    setback = float(cfg.get("setback", 1.0 if site_type != "ground_mount" else 2.0))
    walkway_w = float(cfg.get("walkway_w", 0.70))
    stair_h = float(cfg.get("stair_h", 3.0))
    stair_clr = float(cfg.get("stair_clr", 0.30))
    stair_mode = cfg.get("stair_mode", "canopy_over")
    fill_mode = cfg.get("fill_mode", "auto_baseline")
    target_kwp = float(cfg.get("target_kwp", 100.0))
    battery_kwh = float(cfg.get("battery_kwh", 0.0))
    currency = cfg.get("currency", "SAR")
    fx = 1.0 if currency == "SAR" else 1.0 / 3.75
    excluded_ids = set(cfg.get("excluded_ids", []))
    split_blocks_x = max(1, int(cfg.get("split_blocks_x", 1)))
    split_blocks_y = max(1, int(cfg.get("split_blocks_y", 1)))
    block_gap_m = float(cfg.get("block_gap_m", 2.5))

    is_roof = site_type in ("metal_hangar", "concrete_roof", "elevated_roof_canopy")
    warnings = []

    # 1. قاعدة النموذج الأولي التلقائي: الأرض المفتوحة تبدأ بنموذج مثالي 100 kWp On-Grid
    if fill_mode == "auto_baseline":
        if site_type == "ground_mount":
            effective_fill = "target_capacity"
            target_kwp = 100.0
            if cfg.get("auto_force_ongrid", True):
                sys_type = "on_grid"
        else:
            effective_fill = "fill_max_roof"
    else:
        effective_fill = fill_mode

    # 2. فحص التوافق الهندسي بين نوع الموقع ونظام التتبع والمعدن
    mount_meta = MOUNTING_MODES.get(mounting_mode, MOUNTING_MODES["fixed_optimal"])
    if mount_meta["is_tracker"] and is_roof:
        warnings.append("CODE ALERT: Solar Trackers are structurally unsuitable for building roofs/hangars due to dynamic torsion; auto-switched to Space-Optimized Fixed Tilt.")
        mounting_mode = "fixed_space_opt"
        mount_meta = MOUNTING_MODES[mounting_mode]

    if exposure == "D" and metal_key == "pregalv_z275":
        warnings.append("CORROSION ALERT (ISO 9223 C5): Pre-Galvanized Z275 is not recommended for coastal Exposure D; upgrade to Magnelis ZM310 or Aluminum 6005-T5.")

    metal = METALS_DB.get(metal_key, METALS_DB["hdg_s275"])

    # اختيار المعدات (تلقائي أو مخصص)
    if cfg.get("design_mode", "auto_best") == "auto_best":
        panel_key = min(PANELS_DB.keys(), key=lambda k: PANELS_DB[k]["price_sar"] / PANELS_DB[k]["power_w"])
        match_invs = [k for k, v in INVERTERS_DB.items() if v["type"] == sys_type] or list(INVERTERS_DB.keys())
        inv_key = min(match_invs, key=lambda k: abs(INVERTERS_DB[k]["power_kw"] - target_kwp))
    else:
        panel_key = cfg.get("panel_key", "AIKO_665W_MDE72Dw")
        inv_key = cfg.get("inverter_key", "Sungrow_110kW_OnGrid")

    panel = dict(PANELS_DB[panel_key])
    inv = dict(INVERTERS_DB[inv_key])
    if cfg.get("custom_panel_price"):
        panel["price_sar"] = float(cfg["custom_panel_price"])
    if cfg.get("custom_inv_price"):
        inv["price_sar"] = float(cfg["custom_inv_price"])

    # 3. بيانات الطقس وضغط الرياح (ASCE 7-22) والتمدد الحراري
    psh = float(climate.get("psh", 5.95))
    t_min = float(climate.get("t_min", 13.0))
    t_max = float(climate.get("t_max", 45.0))
    ws_peak = float(climate.get("ws_peak", 12.0))

    V_ms = max(38.9, round(ws_peak * 2.8, 1))
    design_wind_kmh = round(V_ms * 3.6, 1)
    z_eff = max(4.6, (bldg_h if is_roof else 0.0) + 2.5)
    Kz = round(min(1.45, {"B": 0.57 * (z_eff / 4.6) ** 0.22, "C": 0.85 * (z_eff / 4.6) ** 0.16, "D": 1.03 * (z_eff / 4.6) ** 0.13}[exposure]), 2)
    qz_kpa = round((0.613 * Kz * 1.0 * 0.85 * (V_ms ** 2)) / 1000.0, 3)

    # حساب التمدد الحراري الأقصى للهيكل: ΔL = α * L * ΔT (ΔT يشمل تسخين المعدن +25°C)
    delta_t_metal = (t_max + 25.0) - t_min
    thermal_exp_mm_per_20m = round(metal["alpha"] * 20000.0 * delta_t_metal, 1)
    max_continuous_run_m = metal["max_run_m"]

    # 4. تحديد زاوية الميل وارتفاع الأعمدة ونوع القواعد حسب الموقع ونظام التتبع
    manual_tilt = cfg.get("manual_tilt_deg")
    if mounting_mode == "east_west_dome":
        tilt_deg = 10.0
    elif mounting_mode == "fixed_space_opt":
        tilt_deg = float(manual_tilt) if manual_tilt else (5.0 if site_type == "metal_hangar" else 10.0)
    elif mounting_mode in ("tracker_1p", "tracker_2p"):
        tilt_deg = 22.0  # زاوية عرض محاكاة (التتبع الحقيقي ±55°)
    elif mounting_mode == "tracker_dual":
        tilt_deg = 28.0
    else:  # fixed_optimal
        opt_ang = round(min(30.0, max(12.0, abs(lat) * 0.88)), 1)
        tilt_deg = float(manual_tilt) if manual_tilt else (5.0 if site_type == "metal_hangar" else (12.0 if is_roof else opt_ang))

    tilt_rad = math.radians(tilt_deg)
    rows_per_table = 2 if (site_type in ("ground_mount", "carport") and mounting_mode not in ("tracker_1p",)) else 1
    if mounting_mode == "tracker_2p":
        rows_per_table = 2
    elif mounting_mode == "tracker_1p":
        rows_per_table = 1

    # خصائص الهيكل والقواعد وفق الكود
    tracker_bom = []
    if site_type == "metal_hangar":
        front_h = 0.10
        net_uplift_kpa = round(qz_kpa * 0.72, 2)
        pedestal_dim = (0.0, 0.0, 0.0)
        col_profile = f"Flush Mini-Rails 40×45mm ({metal['name_en']})"
        found_spec = "ZERO CONCRETE — Standing Seam S-5!/Kliplok Clamps + EPDM Seals (Non-Penetrating)"
        col_spacing_x = 1.6
        steel_kg_kw, struct_sar_kw, civil_sar_m3 = 11.5, 185.0 * metal["cost_mult"], 0.0
    elif site_type == "concrete_roof":
        front_h = 0.35
        net_uplift_kpa = round(qz_kpa * 0.92, 2)
        p_area = panel["len_m"] * panel["wid_m"]
        ballast_kg = max(45.0, round((net_uplift_kpa * p_area * 100.0 * 0.65) - panel["wt_kg"], 0))
        b_h = round(max(0.20, ((ballast_kg / 2.0) / 2400.0) / (0.50 * 0.30)), 2)
        pedestal_dim = (0.50, 0.30, b_h)
        col_profile = f"Low-Profile A-Frame + Wind Deflector ({metal['name_en']})"
        found_spec = f"Precast Ballast Blocks 50×30×{int(b_h*100)}cm (~{int(ballast_kg)}kg/panel) + 10mm EPDM Mat (Zero Drilling)"
        col_spacing_x = 2.3
        steel_kg_kw, struct_sar_kw, civil_sar_m3 = 22.0, 295.0 * metal["cost_mult"], 520.0
    elif site_type == "elevated_roof_canopy":
        front_h = round(stair_h + stair_clr, 2) if stair_mode == "canopy_over" else 0.55
        net_uplift_kpa = round(qz_kpa * 1.45, 2)
        pedestal_dim = (0.50, 0.50, 0.35)
        col_profile = f"Elevated SHS 120×120 / Truss Canopy + X-Bracing ({metal['name_en']})"
        found_spec = "Steel Base Plate 300×300×12mm + 4×M16 Epoxy Anchors on Main Roof Columns + RC Plinth 50×50×35cm"
        col_spacing_x = 3.8
        steel_kg_kw, struct_sar_kw, civil_sar_m3 = 54.0, 560.0 * metal["cost_mult"], 680.0
    elif site_type == "carport":
        front_h = 2.75
        net_uplift_kpa = round(qz_kpa * 1.55, 2)
        uplift_kn = net_uplift_kpa * (2 * panel["len_m"] * 5.0)
        req_vol = max(0.85, round((uplift_kn * 1.5) / 23.5, 2))
        s_m = round(max(0.90, min(1.60, (req_vol / 1.1) ** 0.5)), 2)
        pedestal_dim = (s_m, s_m, 1.10)
        col_profile = f"Cantilever HEA 220 T-Frame + Knee Braces ({metal['name_en']})"
        found_spec = f"ACI 318 Deep Reinforced Footings {s_m}×{s_m}×1.10m (C35 + T16) + 4×M24 Anchor Bolts"
        col_spacing_x = 5.0
        steel_kg_kw, struct_sar_kw, civil_sar_m3 = 72.0, 740.0 * metal["cost_mult"], 720.0
    else:  # ground_mount (ثابت أو متتبع)
        if mount_meta["is_tracker"]:
            front_h = 1.45 if mounting_mode == "tracker_1p" else (1.85 if mounting_mode == "tracker_2p" else 2.20)
            net_uplift_kpa = round(qz_kpa * 1.50, 2)
            col_spacing_x = 6.0 if mounting_mode != "tracker_dual" else 8.0
            uplift_post = net_uplift_kpa * (rows_per_table * panel["len_m"] * col_spacing_x)
            req_vol = max(0.45, round((uplift_post * 1.5) / 23.5, 2))
            s_m = round(max(0.60, min(1.30, (req_vol / 1.2) ** 0.5)), 2)
            pedestal_dim = (s_m, s_m, 1.20)
            col_profile = f"Tracker Torque Tube 120×120 + W6x15 Driven Piles ({metal['name_en']})"
            found_spec = f"ACI 318 Driven Piles / Drilled Concrete Piers {s_m}×{s_m}×1.20m (C35) + Wind Stow Anchor"
            steel_kg_kw = 56.0 if mounting_mode != "tracker_dual" else 88.0
            struct_sar_kw = (450.0 + mount_meta["extra_sar_kw"]) * metal["cost_mult"]
            civil_sar_m3 = 620.0
        else:
            front_h = 1.20
            net_uplift_kpa = round(qz_kpa * 1.35, 2)
            col_spacing_x = 3.2
            uplift_col = (net_uplift_kpa * (rows_per_table * panel["len_m"] * col_spacing_x)) / 2.0
            req_vol = max(0.22, round((uplift_col * 1.5) / 23.5, 2))
            s_m = round(max(0.50, min(0.95, (req_vol / 0.90) ** 0.5)), 2)
            pedestal_dim = (s_m, s_m, 0.90)
            col_profile = f"I-Beam 120×120 Front/Rear + Diagonal Bracing ({metal['name_en']})"
            found_spec = f"ACI 318 RC Pedestals {s_m}×{s_m}×0.90m (C30 + T12) + 4×M16 Anchors"
            steel_kg_kw = 44.0
            struct_sar_kw = (420.0 + mount_meta["extra_sar_kw"]) * metal["cost_mult"]
            civil_sar_m3 = 580.0

    # حساب العمق والمسافة البينية (Pitch)
    p_h_proj = panel["len_m"] * math.cos(tilt_rad)
    table_sloped_len = rows_per_table * panel["len_m"] + (0.02 if rows_per_table == 2 else 0.0)
    table_horiz_depth = table_sloped_len * math.cos(tilt_rad)
    delta_h = table_sloped_len * math.sin(tilt_rad)
    rear_h = round(front_h + delta_h, 2)

    alpha_winter = max(18.0, (90.0 - abs(lat) - 23.45) * 0.65)
    if mounting_mode == "east_west_dome":
        clear_row_gap = walkway_w  # لا يوجد تظليل بيني في نظام شرق-غرب، فقط ممر صيانة
    elif mounting_mode in ("tracker_1p", "tracker_2p"):
        # GCR ≈ 0.38 لمنع التظليل وتمكين Backtracking
        clear_row_gap = round(max(2.2, table_sloped_len * 1.55), 2)
    elif mounting_mode == "tracker_dual":
        clear_row_gap = round(max(4.0, table_sloped_len * 2.1), 2)
    elif site_type == "carport":
        clear_row_gap = 5.5
    elif site_type == "metal_hangar":
        clear_row_gap = walkway_w
    else:
        shadow_gap = delta_h / math.tan(math.radians(alpha_winter))
        clear_row_gap = round(max(walkway_w, shadow_gap), 2)

    auto_pitch = round(table_horiz_depth + clear_row_gap, 2)
    pitch_override = float(cfg.get("pitch_override", 0.0))
    row_pitch = round(pitch_override, 2) if pitch_override >= table_horiz_depth + 0.3 else auto_pitch
    clear_row_gap = round(row_pitch - table_horiz_depth, 2)

    # 5. بناء المضلع الصالح باستخدام Shapely + طرح العوائق
    if polygon_local_xy and len(polygon_local_xy) >= 3:
        raw_poly = Polygon(polygon_local_xy)
        if not raw_poly.is_valid:
            raw_poly = raw_poly.buffer(0)
    else:
        raw_poly = shapely_box(0.0, 0.0, land_l, land_w)

    usable_poly = raw_poly.buffer(-setback)
    if usable_poly.is_empty:
        usable_poly = raw_poly

    if obstacles_xy:
        for obs_pts in obstacles_xy:
            if len(obs_pts) >= 3:
                ob_p = Polygon(obs_pts).buffer(0.3)
                usable_poly = usable_poly.difference(ob_p)

    minx, miny, maxx, maxy = usable_poly.bounds
    span_x = max(1.0, maxx - minx)
    span_y = max(1.0, maxy - miny)

    # حساب التجزئة التلقائية (Thermal Expansion + Fire Aisles) واليدوية (split_blocks_x / y)
    auto_splits_x = max(1, math.ceil(span_x / max_continuous_run_m))
    eff_splits_x = max(split_blocks_x, auto_splits_x)
    eff_splits_y = max(split_blocks_y, max(1, math.ceil(span_y / 45.0)))
    x_gap = block_gap_m if eff_splits_x > 1 else 0.0
    y_gap = block_gap_m if eff_splits_y > 1 else 0.0

    # توليد شبكة الألواح المرشحة مع التحقق الصارم بـ Shapely.contains()
    p_step_x = panel["wid_m"] + 0.02
    candidate_panels = []
    walkways_geom = []
    columns_geom = []
    row_rails_geom = []
    pid = 0

    block_len_x = (span_x - (eff_splits_x - 1) * x_gap) / eff_splits_x
    block_len_y = (span_y - (eff_splits_y - 1) * y_gap) / eff_splits_y

    row_counter = 0
    for by in range(eff_splits_y):
        by0 = miny + by * (block_len_y + y_gap)
        by1 = by0 + block_len_y
        y_curr = by0
        while y_curr + table_horiz_depth <= by1 + 0.15:
            row_counter += 1
            for bx in range(eff_splits_x):
                bx0 = minx + bx * (block_len_x + x_gap)
                bx1 = bx0 + block_len_x
                x_curr = bx0
                seg_xmin, seg_xmax = 1e9, -1e9
                seg_has_panel = False

                while x_curr + panel["wid_m"] <= bx1 + 0.05:
                    for sub_r in range(rows_per_table):
                        y_p = y_curr + sub_r * (p_h_proj + 0.02)
                        p_box = shapely_box(x_curr, y_p, x_curr + panel["wid_m"], y_p + p_h_proj)
                        if usable_poly.contains(p_box):
                            pid += 1
                            if pid not in excluded_ids:
                                orient = (1 if (sub_r % 2 == 0) else -1) if mounting_mode == "east_west_dome" else 1
                                candidate_panels.append({
                                    "id": pid, "x": round(x_curr, 3), "y": round(y_p, 3),
                                    "y_row": round(y_curr, 3), "row": row_counter,
                                    "block": f"B{bx+1}-{by+1}", "orient": orient,
                                })
                                seg_xmin = min(seg_xmin, x_curr)
                                seg_xmax = max(seg_xmax, x_curr + panel["wid_m"])
                                seg_has_panel = True
                    x_curr += p_step_x

                if seg_has_panel:
                    seg_len = max(1.0, seg_xmax - seg_xmin)
                    row_rails_geom.append({
                        "row": row_counter, "block": f"B{bx+1}-{by+1}",
                        "x1": round(seg_xmin, 3), "x2": round(seg_xmax, 3),
                        "y_front": round(y_curr + 0.45, 3),
                        "y_mid": round(y_curr + table_horiz_depth / 2.0, 3),
                        "y_rear": round(y_curr + table_horiz_depth - 0.45, 3),
                    })
                    n_bays = max(1, math.ceil(seg_len / col_spacing_x))
                    dx_col = seg_len / n_bays
                    for k in range(n_bays + 1):
                        cx = seg_xmin + k * dx_col
                        columns_geom.append({
                            "x": round(cx, 3), "dx_bay": round(dx_col, 2),
                            "y_front": round(y_curr + 0.45, 3),
                            "y_mid": round(y_curr + table_horiz_depth / 2.0, 3),
                            "y_rear": round(y_curr + table_horiz_depth - 0.45, 3),
                            "row_idx": row_counter, "is_end": (k == 0 or k == n_bays),
                            "is_drive": (mount_meta["is_tracker"] and k == n_bays // 2),
                        })
            if y_curr + row_pitch + table_horiz_depth <= by1 + 0.15 and site_type != "carport" and not mount_meta["is_tracker"]:
                wy0 = y_curr + table_horiz_depth + max(0.0, (clear_row_gap - walkway_w) / 2.0)
                walkways_geom.append({"x": round(minx, 3), "y": round(wy0, 3), "l": round(span_x, 3), "w": min(walkway_w, clear_row_gap), "row": row_counter})
            y_curr += row_pitch

    # 6. التحجيم الكهربائي (IEC 62548 Cold Voc + MPPT + DC/AC Cable Voltage Drop SBC 401)
    max_panels_site = len(candidate_panels)
    voc_cold = panel["voc"] * (1.0 + (panel["coeff_voc"] / 100.0) * (t_min - 25.0))
    max_per_str = max(1, int((inv["max_dc_v"] * 0.98) // voc_cold))
    min_per_str = max(6, math.ceil((inv["mppt_min"] + 50.0) / (panel["vmp"] * 0.85)))
    target_str_len = min(max_per_str, max(min_per_str, int(round(inv["nom_v"] / panel["vmp"]))))

    raw_target = max_panels_site if effective_fill == "fill_max_roof" else min(max_panels_site, math.ceil((target_kwp * 1000.0) / panel["power_w"]))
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
    annual_yield_kwh = round(actual_dc_kwp * psh * 365.0 * 0.81 * mount_meta["yield_mult"], 0)

    # فحص هبوط الجهد لكابل DC (6mm² نحاس rho=0.0185 Ω·mm²/m عند 50°C)
    avg_dc_run_m = round(land_l * 0.55 + land_w * 0.45 + 15.0, 1)
    v_str_mp = ideal_per_str * panel["vmp"]
    dc_vdrop_pct = round((2.0 * avg_dc_run_m * panel["imp"] * 0.0185 / 6.0) / max(1.0, v_str_mp) * 100.0, 2)
    dc_cable_size_mm2 = 6 if dc_vdrop_pct <= 1.5 else 10
    if dc_cable_size_mm2 == 10:
        dc_vdrop_pct = round(dc_vdrop_pct * 6.0 / 10.0, 2)

    # كميات الخرسانة والحديد وأدوات التتبع
    if site_type == "metal_hangar":
        total_foundations, concrete_vol = 0, 0.0
    elif site_type == "carport" or mount_meta["is_tracker"]:
        total_foundations = len(columns_geom)
        concrete_vol = round(total_foundations * pedestal_dim[0] * pedestal_dim[1] * pedestal_dim[2], 2)
    else:
        total_foundations = len(columns_geom) * 2
        concrete_vol = round(total_foundations * pedestal_dim[0] * pedestal_dim[1] * pedestal_dim[2], 2)

    steel_wt_kg = round(actual_dc_kwp * steel_kg_kw, 1)
    walkway_len_m = round(sum(w["l"] for w in walkways_geom), 1)
    dc_cable_m = round(num_strings * avg_dc_run_m * 2.0, 0)

    # أدوات التتبع الميكانيكية (عند اختيار متتبع شمسي)
    num_tracker_rows = len(row_rails_geom) if mount_meta["is_tracker"] else 0
    if mount_meta["is_tracker"] and num_tracker_rows > 0:
        tracker_bom = [
            ("Slew Drives / Linear Actuators (24V DC)", f"IP65 Self-Locking Worm Gear ({mounting_mode.upper()})", "PCS", num_tracker_rows, round(1850.0 * fx, 2)),
            ("Tracker Control Unit (TCU) + Backtracking", "Astronomical Algorithm + Self-Powered 30W PV + LiFePO4", "PCS", num_tracker_rows, round(920.0 * fx, 2)),
            ("Wind Anemometer & Stow Station (NCU)", "Auto Wind-Stow to 0°/5° at 65 km/h (ASCE 7-22)", "Set", max(1, math.ceil(num_tracker_rows / 12)), round(2400.0 * fx, 2)),
        ]

    # بناء جدول الكميات الكامل
    boq_rows = [
        ("Solar Modules", panel["name"], "PCS", total_panels, round(panel["price_sar"] * fx, 2)),
        ("Inverter(s)", inv["name"], "Unit", num_inverters, round(inv["price_sar"] * fx, 2)),
        ("Mounting Structure", f"{col_profile} | Metal: {metal['name_en']} ({steel_wt_kg} kg)", "kWp", actual_dc_kwp, round(struct_sar_kw * fx, 2)),
    ]
    boq_rows.extend(tracker_bom)
    if battery_kwh > 0 or sys_type in ("hybrid", "off_grid"):
        eff_batt = battery_kwh if battery_kwh > 0 else round(actual_dc_kwp * 1.5, 0)
        boq_rows.append(("LiFePO4 HV Battery Bank", f"Rack-Mount SASO/IEC LiFePO4 ({eff_batt} kWh) + BMS", "kWh", eff_batt, round(840.0 * fx, 2)))
    if concrete_vol > 0:
        boq_rows.append(("Foundations / Ballast", f"{found_spec} ({total_foundations} pcs)", "m³", concrete_vol, round(civil_sar_m3 * fx, 2)))
    else:
        boq_rows.append(("Hangar Clamps (Zero Concrete)", found_spec, "PCS", len(columns_geom) * 2, round(24.0 * fx, 2)))
    if walkway_len_m > 0:
        boq_rows.append(("FRP Maintenance Walkways", f"Anti-Slip UV Grating ({int(walkway_w*100)}cm)", "m", walkway_len_m, round(135.0 * fx, 2)))
    boq_rows.extend([
        (f"DC Solar Cables ({dc_cable_size_mm2}mm²)", f"{dc_cable_size_mm2}mm² XLPE UV-Resistant (ΔV={dc_vdrop_pct}% ≤ 1.5%)", "m", dc_cable_m, round((5.5 if dc_cable_size_mm2 == 6 else 8.5) * fx, 2)),
        ("AC/DC Protection, Earthing & Inverter Room", "DC SPD Type II (1000V), MCCB, Earthing Grid <2Ω, Skid/Cabin", "Lot", 1, round(210.0 * actual_dc_kwp * fx, 2)),
        ("Installation, Testing & Commissioning", "IEC 62548 / ASCE 7-22 / ACI 318 / SBC 401", "kWp", actual_dc_kwp, round(250.0 * fx, 2)),
    ])
    grand_total = round(sum(r[3] * r[4] for r in boq_rows), 2)

    code_summary = (
        f"ASCE 7-22 (V={design_wind_kmh}km/h, Exp {exposure}, qz={qz_kpa}kN/m², Uplift={net_uplift_kpa}kN/m²) | "
        f"Metal: {metal['name_en']} (ΔL={thermal_exp_mm_per_20m}mm/20m, Splits={eff_splits_x}×{eff_splits_y}) | "
        f"IEC 62548 ({num_strings}×{ideal_per_str}, Cold Voc={round(voc_cold*ideal_per_str,1)}V, DC ΔV={dc_vdrop_pct}%)"
    )

    return {
        "site_type": site_type,
        "system_type": sys_type,
        "mounting_mode": mounting_mode,
        "is_tracker": mount_meta["is_tracker"],
        "metal_key": metal_key,
        "metal": metal,
        "panel_key": panel_key,
        "panel": panel,
        "inv_key": inv_key,
        "inv": inv,
        "is_roof": is_roof,
        "tilt_deg": tilt_deg,
        "tilt_rad": tilt_rad,
        "front_h": front_h,
        "rear_h": rear_h,
        "row_pitch": row_pitch,
        "clear_gap": clear_row_gap,
        "table_sloped_len": round(table_sloped_len, 2),
        "table_horiz_depth": round(table_horiz_depth, 2),
        "p_h_proj": round(p_h_proj, 3),
        "pedestal_dim": pedestal_dim,
        "col_profile": col_profile,
        "found_spec": found_spec,
        "total_panels": total_panels,
        "max_panels_site": max_panels_site,
        "actual_dc_kwp": actual_dc_kwp,
        "num_strings": num_strings,
        "ideal_per_str": ideal_per_str,
        "voc_cold_str": round(voc_cold * ideal_per_str, 1),
        "num_inverters": num_inverters,
        "dc_ac_ratio": dc_ac_ratio,
        "annual_yield_kwh": annual_yield_kwh,
        "dc_cable_size_mm2": dc_cable_size_mm2,
        "dc_vdrop_pct": dc_vdrop_pct,
        "concrete_vol": concrete_vol,
        "total_foundations": total_foundations,
        "steel_wt_kg": steel_wt_kg,
        "design_wind_kmh": design_wind_kmh,
        "qz_kpa": qz_kpa,
        "net_uplift_kpa": net_uplift_kpa,
        "thermal_exp_mm_20m": thermal_exp_mm_per_20m,
        "splits_xy": (eff_splits_x, eff_splits_y),
        "panels_geom": panels_geom,
        "walkways_geom": walkways_geom,
        "columns_geom": columns_geom,
        "rails_geom": row_rails_geom,
        "boq_rows": boq_rows,
        "grand_total": grand_total,
        "currency": currency,
        "code_summary": code_summary,
        "warnings": warnings,
        "tracker_rows": num_tracker_rows,
    }
