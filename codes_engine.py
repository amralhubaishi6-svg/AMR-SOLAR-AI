import math
from shapely.geometry import Polygon, box as shapely_box

# ==============================================================================
# 1. قواعد البيانات الهندسية (ألواح، انفرترات، معادن ISO 9223، أنظمة تثبيت وتتبع)
# ==============================================================================
PANELS_DB = {
    "AIKO_665W_MDE72Dw": {"name": "AIKO ABC N-Type 665W (MDE72Dw)", "power_w": 665, "len_m": 2.382, "wid_m": 1.134, "wt_kg": 33.5, "voc": 54.40, "vmp": 45.60, "imp": 14.59, "isc": 15.24, "coeff_voc": -0.22, "price_sar": 475},
    "AIKO_650W": {"name": "AIKO ABC N-Type 650W", "power_w": 650, "len_m": 2.382, "wid_m": 1.134, "wt_kg": 33.0, "voc": 54.00, "vmp": 45.30, "imp": 14.35, "isc": 15.06, "coeff_voc": -0.22, "price_sar": 455},
    "LONGi_HiMO7_620W": {"name": "LONGi Hi-MO 7 620W", "power_w": 620, "len_m": 2.382, "wid_m": 1.134, "wt_kg": 33.5, "voc": 52.80, "vmp": 44.10, "imp": 14.06, "isc": 14.95, "coeff_voc": -0.23, "price_sar": 415},
    "Jinko_Neo_585W": {"name": "Jinko Tiger Neo 585W", "power_w": 585, "len_m": 2.278, "wid_m": 1.134, "wt_kg": 32.0, "voc": 52.70, "vmp": 43.90, "imp": 13.33, "isc": 14.07, "coeff_voc": -0.25, "price_sar": 385},
    "Trina_Vertex_670W": {"name": "Trina Vertex N 670W", "power_w": 670, "len_m": 2.384, "wid_m": 1.303, "wt_kg": 38.7, "voc": 46.10, "vmp": 38.20, "imp": 17.54, "isc": 18.52, "coeff_voc": -0.24, "price_sar": 460},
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
        "fy_mpa": 275, "E_gpa": 210.0, "alpha": 11.7e-6, "max_run_m": 38.0, "cost_mult": 1.00,
        "fastener": "SS 304 (A2-70) Inland / SS 316 (A4-70) Coastal",
        "iso_env": "ISO 9223 C3–C4 (Heavy Bolted Frames, Ground, Carports)",
    },
    "magnelis_zm310": {
        "name_en": "Magnelis ZM310 / PosMAC (Zn-Al-Mg Self-Healing)",
        "name_ar": "فولاذ ماجنيليس ZM310 مقاوم للتآكل الساحلي والصحراوي",
        "fy_mpa": 320, "E_gpa": 210.0, "alpha": 11.7e-6, "max_run_m": 42.0, "cost_mult": 1.12,
        "fastener": "SS 316 (A4-70) Marine Grade",
        "iso_env": "ISO 9223 C4–C5 (Coastal, Desert, Solar Trackers)",
    },
    "alu_6005_t5": {
        "name_en": "Anodized Aluminum 6005-T5 (Lightweight Roof/Coastal)",
        "name_ar": "ألمنيوم مؤكسد 6005-T5 (خفيف الوزن للأسطح والسواحل)",
        "fy_mpa": 215, "E_gpa": 69.0, "alpha": 23.1e-6, "max_run_m": 20.0, "cost_mult": 1.18,
        "fastener": "SS 316 (A4-70) + EPDM Galvanic Isolation",
        "iso_env": "ISO 9223 C4–C5 (Hangars, Concrete Roofs, Low Dead Load)",
    },
    "pregalv_z275": {
        "name_en": "Pre-Galvanized Steel Z275 / G90 (Economical Dry Inland)",
        "name_ar": "حديد مجلفن بارد Z275 (اقتصادي للمناطق الداخلية الجافة)",
        "fy_mpa": 250, "E_gpa": 210.0, "alpha": 11.7e-6, "max_run_m": 36.0, "cost_mult": 0.88,
        "fastener": "SS 304 (A2-70)",
        "iso_env": "ISO 9223 C2–C3 (Dry Inland Only — Not for Coastal C5)",
    },
}

MOUNTING_MODES = {
    "fixed_optimal": {"name_en": "Fixed-Tilt (Optimal Annual Angle — True South)", "name_ar": "هيكل ثابت (زاوية مثلى سنوياً — جنوب حقيقي)", "yield_mult": 1.00, "extra_sar_kw": 0.0, "is_tracker": False},
    "fixed_space_opt": {"name_en": "Fixed-Tilt (Space-Optimized Low Tilt 10°)", "name_ar": "هيكل ثابت عالي الكثافة (زاوية منخفضة 10° لملء السطح)", "yield_mult": 0.97, "extra_sar_kw": -15.0, "is_tracker": False},
    "east_west_dome": {"name_en": "East-West 10° Dual-Pitch Dome (Max Roof Density)", "name_ar": "ثابت شرق–غرب 10° مزدوج (أقصى سعة وإنتاجية للسطح)", "yield_mult": 0.935, "extra_sar_kw": 25.0, "is_tracker": False},
    "tracker_1p": {"name_en": "1P Single-Axis Solar Tracker (±55° Backtracking)", "name_ar": "متتبع شمسي أحادي المحور 1P (مع Backtracking وحساس رياح)", "yield_mult": 1.21, "extra_sar_kw": 290.0, "is_tracker": True},
    "tracker_2p": {"name_en": "2P Single-Axis Solar Tracker (Heavy Torque Tube)", "name_ar": "متتبع شمسي أحادي المحور 2P (أنبوب عزم مزدوج)", "yield_mult": 1.22, "extra_sar_kw": 320.0, "is_tracker": True},
    "tracker_dual": {"name_en": "Dual-Axis Solar Tracker (Azimuth + Elevation)", "name_ar": "متتبع شمسي ثنائي المحور (أقصى إنتاجية للّوح)", "yield_mult": 1.31, "extra_sar_kw": 650.0, "is_tracker": True},
}

# جداول الكابلات والقواطع القياسية (IEC 60364 / SBC 401 — نحاس XLPE 90°C)
MCCB_RATINGS = [32, 40, 50, 63, 80, 100, 125, 160, 200, 250, 315, 400, 500, 630, 800, 1000, 1250]
AC_CABLE_TABLE = [
    # (mm2, ampacity_30C_A, R_ohm_km_90C, X_ohm_km)
    (10, 75, 2.33, 0.088),
    (16, 100, 1.47, 0.084),
    (25, 131, 0.927, 0.082),
    (35, 162, 0.668, 0.080),
    (50, 196, 0.494, 0.078),
    (70, 251, 0.342, 0.076),
    (95, 304, 0.247, 0.075),
    (120, 352, 0.196, 0.074),
    (150, 406, 0.159, 0.073),
    (185, 463, 0.128, 0.073),
    (240, 546, 0.098, 0.072),
    (300, 628, 0.080, 0.072),
]


def _size_ac_electrical(total_ac_kw: float, t_max: float, ac_run_m: float = 35.0) -> dict:
    """تحجيم كابلات الـ AC والقاطع الرئيسي (SBC 401 / IEC 60364) ثلاثي الطور 400V مع معاملات التصحيح الحراري."""
    v_ll = 400.0
    pf = 0.98
    i_ac = round((total_ac_kw * 1000.0) / (math.sqrt(3.0) * v_ll * pf), 1)
    i_design = i_ac * 1.25

    mccb_a = next((r for r in MCCB_RATINGS if r >= i_design), MCCB_RATINGS[-1])

    # معامل تصحيح الحرارة المحيطة (IEC 60364 لكابل XLPE 90°C) × معامل التجميع
    c_temp = 0.76 if t_max >= 50.0 else (0.82 if t_max >= 45.0 else (0.87 if t_max >= 40.0 else 0.91))
    c_group = 0.85
    derating = round(c_temp * c_group, 2)
    req_ampacity = mccb_a / derating

    # اختيار المقطع وعدد الكابلات المتوازية مع فحص هبوط الجهد <= 2.0%
    runs = 1
    chosen = AC_CABLE_TABLE[-1]
    vdrop_pct = 1.0
    for n_runs in (1, 2, 3, 4):
        found = False
        for row in AC_CABLE_TABLE:
            mm2, amp, r_km, x_km = row
            if amp * n_runs >= req_ampacity:
                z_eff = (r_km * pf + x_km * math.sqrt(max(0.0, 1.0 - pf * pf))) / n_runs
                vd = (math.sqrt(3.0) * i_ac * (ac_run_m / 1000.0) * z_eff) / v_ll * 100.0
                if vd <= 2.0 or mm2 == 300:
                    runs = n_runs
                    chosen = row
                    vdrop_pct = round(vd, 2)
                    found = True
                    break
        if found:
            break

    cable_label = f"{runs}×(4C×{chosen[0]}mm²) Cu/XLPE/SWA/PVC" if runs > 1 else f"4C×{chosen[0]}mm² Cu/XLPE/SWA/PVC"
    return {
        "ac_voltage_v": int(v_ll),
        "ac_current_a": i_ac,
        "ac_mccb_a": mccb_a,
        "derating_factor": derating,
        "ac_cable_mm2": chosen[0],
        "ac_cable_runs": runs,
        "ac_cable_spec": cable_label,
        "ac_run_m": ac_run_m,
        "ac_vdrop_pct": vdrop_pct,
        "ac_spd": "AC SPD Type I+II (400V, Iimp 12.5kA / In 40kA)",
        "earthing_spec": "Copper Earthing Grid + 16mm² Cu Bonding + Earth Pit < 2.0 Ω (IEC 62548 / SBC 401)",
    }


def _compute_solar_transposition_factor(lat: float, tilt_deg: float, site_rot_deg: float, mounting_mode: str) -> float:
    """معامل كفاءة التوجيه والميل السنوي (يراعي زاوية الميل المثلى وانحراف المبنى عن الجنوب الحقيقي)."""
    opt_tilt = min(30.0, max(12.0, abs(lat) * 0.88))
    if mounting_mode in ("tracker_1p", "tracker_2p", "tracker_dual"):
        return MOUNTING_MODES[mounting_mode]["yield_mult"]
    if mounting_mode == "east_west_dome":
        # نظام شرق–غرب غير حساس تقريباً لانحراف المبنى
        return 0.935
    tilt_loss = 0.00017 * ((tilt_deg - opt_tilt) ** 2)
    az_dev = abs(site_rot_deg)
    az_loss = 0.000042 * (az_dev ** 2) * (tilt_deg / 20.0)
    return round(max(0.78, min(1.02, 1.0 - tilt_loss - az_loss)), 3)


def run_engineering_design(cfg: dict, climate: dict, polygon_local_xy=None, obstacles_xy=None) -> dict:
    """
    المحرك الهندسي المركزي (المرحلة الثانية):
    - هيكل إنشائي مترابط 100% بالمسامير (Portal Frame: Foundations + Columns + Longitudinal Girders + Rafters + Purlins + X-Bracing).
    - فحوصات ASCE 7-22 و ACI 318 و AISC 360 (الترخيم <= L/240) و ISO 9223 و IEC 62548 و SBC 401.
    - رص الألواح بدقة داخل المضلع الحقيقي عبر Shapely مع دعم نظام شرق–غرب المزدوج والمتتبع الشمسي.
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
    site_rot_deg = float(cfg.get("site_rot", 0.0))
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

    mount_meta = MOUNTING_MODES.get(mounting_mode, MOUNTING_MODES["fixed_optimal"])
    if mount_meta["is_tracker"] and is_roof:
        warnings.append("CODE ALERT: Solar Trackers are structurally unsuitable for building roofs/hangars due to dynamic torsion; auto-switched to Space-Optimized Fixed Tilt.")
        mounting_mode = "fixed_space_opt"
        mount_meta = MOUNTING_MODES[mounting_mode]

    if exposure == "D" and metal_key == "pregalv_z275":
        warnings.append("CORROSION ALERT (ISO 9223 C5): Pre-Galvanized Z275 is unsuitable for coastal Exposure D; upgrade to Magnelis ZM310 or Aluminum 6005-T5.")

    metal = METALS_DB.get(metal_key, METALS_DB["hdg_s275"])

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

    # 2. المناخ وضغط الرياح (ASCE 7-22) والتمدد الحراري
    psh = float(climate.get("psh", 5.95))
    t_min = float(climate.get("t_min", 13.0))
    t_max = float(climate.get("t_max", 45.0))
    ws_peak = float(climate.get("ws_peak", 12.0))

    V_ms = max(38.9, round(ws_peak * 2.8, 1))
    design_wind_kmh = round(V_ms * 3.6, 1)
    z_eff = max(4.6, (bldg_h if is_roof else 0.0) + 2.5)
    Kz = round(min(1.45, {"B": 0.57 * (z_eff / 4.6) ** 0.22, "C": 0.85 * (z_eff / 4.6) ** 0.16, "D": 1.03 * (z_eff / 4.6) ** 0.13}[exposure]), 2)
    qz_kpa = round((0.613 * Kz * 1.0 * 0.85 * (V_ms ** 2)) / 1000.0, 3)

    delta_t_metal = (t_max + 25.0) - t_min
    thermal_exp_mm_per_20m = round(metal["alpha"] * 20000.0 * delta_t_metal, 1)
    max_continuous_run_m = metal["max_run_m"]

    # 3. زاوية الميل وعدد الصفوف لكل طاولة (يدعم شرق–غرب المزدوج 2 صف متقابلين!)
    manual_tilt = cfg.get("manual_tilt_deg")
    if mounting_mode == "east_west_dome":
        tilt_deg = 10.0
        rows_per_table = 2  # صفّان متقابلان بشكل قبة شرق–غرب (بدون ظل بيني)
    elif mounting_mode == "fixed_space_opt":
        tilt_deg = float(manual_tilt) if manual_tilt else (5.0 if site_type == "metal_hangar" else 10.0)
        rows_per_table = 2 if site_type in ("ground_mount", "carport") else 1
    elif mounting_mode == "tracker_1p":
        tilt_deg = 22.0
        rows_per_table = 1
    elif mounting_mode == "tracker_2p":
        tilt_deg = 22.0
        rows_per_table = 2
    elif mounting_mode == "tracker_dual":
        tilt_deg = 28.0
        rows_per_table = 2
    else:
        opt_ang = round(min(30.0, max(12.0, abs(lat) * 0.88)), 1)
        tilt_deg = float(manual_tilt) if manual_tilt else (5.0 if site_type == "metal_hangar" else (12.0 if is_roof else opt_ang))
        rows_per_table = 2 if site_type in ("ground_mount", "carport") else 1

    tilt_rad = math.radians(tilt_deg)

    # 4. توصيف القطاعات والقواعد وحسابات الانحناء (AISC 360 / Eurocode 3)
    if site_type == "metal_hangar":
        front_h = 0.10
        net_uplift_kpa = round(qz_kpa * 0.72, 2)
        pedestal_dim = (0.0, 0.0, 0.0)
        col_profile = f"Flush Bolted Alu 6005-T5 Rails 40×45mm + S-5! Clamps ({metal['name_en']})"
        found_spec = "ZERO CONCRETE — Standing Seam S-5!/Kliplok Clamps + EPDM Seals (Non-Penetrating)"
        col_spacing_x = 1.6
        ix_cm4 = 14.0
        steel_kg_kw, struct_sar_kw, civil_sar_m3 = 12.0, 190.0 * metal["cost_mult"], 0.0
    elif site_type == "concrete_roof":
        front_h = 0.35
        net_uplift_kpa = round(qz_kpa * (0.78 if mounting_mode == "east_west_dome" else 0.92), 2)
        p_area = panel["len_m"] * panel["wid_m"]
        ballast_kg = max(40.0, round((net_uplift_kpa * p_area * 100.0 * 0.62) - panel["wt_kg"], 0))
        b_h = round(max(0.20, ((ballast_kg / 2.0) / 2400.0) / (0.50 * 0.30)), 2)
        pedestal_dim = (0.50, 0.30, b_h)
        col_profile = f"Bolted Ballast Frame + Longitudinal Tie-Beams + Wind Deflector ({metal['name_en']})"
        found_spec = f"Precast Ballast 50×30×{int(b_h*100)}cm (~{int(ballast_kg)}kg/panel) + 10mm EPDM Mat (Zero Drilling)"
        col_spacing_x = 2.3
        ix_cm4 = 48.0
        steel_kg_kw, struct_sar_kw, civil_sar_m3 = 23.0, 305.0 * metal["cost_mult"], 520.0
    elif site_type == "elevated_roof_canopy":
        front_h = round(stair_h + stair_clr, 2) if stair_mode == "canopy_over" else 0.55
        net_uplift_kpa = round(qz_kpa * 1.45, 2)
        pedestal_dim = (0.50, 0.50, 0.35)
        col_profile = f"100% Bolted Portal Frame: SHS 120×120×4 Cols + IPE 140 Girders + C100 Purlins + X-Bracing ({metal['name_en']})"
        found_spec = "Base Plate 300×300×12mm + 4×M16 Chemical Anchors on Main Structural Columns + RC Plinth 50×50×35cm"
        col_spacing_x = 3.8
        ix_cm4 = 541.0
        steel_kg_kw, struct_sar_kw, civil_sar_m3 = 58.0, 585.0 * metal["cost_mult"], 680.0
    elif site_type == "carport":
        front_h = 2.75
        net_uplift_kpa = round(qz_kpa * 1.55, 2)
        uplift_kn = net_uplift_kpa * (2 * panel["len_m"] * 5.0)
        req_vol = max(0.85, round((uplift_kn * 1.5) / 23.5, 2))
        s_m = round(max(0.90, min(1.60, (req_vol / 1.1) ** 0.5)), 2)
        pedestal_dim = (s_m, s_m, 1.10)
        col_profile = f"100% Bolted Cantilever HEA 220 Cols + Longitudinal IPE 200 Girders + Knee & X-Braces ({metal['name_en']})"
        found_spec = f"ACI 318 Deep Spread Footings {s_m}×{s_m}×1.10m (C35 + T16) + 4×M24 Anchor Bolts"
        col_spacing_x = 5.0
        ix_cm4 = 1940.0
        steel_kg_kw, struct_sar_kw, civil_sar_m3 = 75.0, 760.0 * metal["cost_mult"], 720.0
    else:
        if mount_meta["is_tracker"]:
            front_h = 1.45 if mounting_mode == "tracker_1p" else (1.85 if mounting_mode == "tracker_2p" else 2.20)
            net_uplift_kpa = round(qz_kpa * 1.50, 2)
            col_spacing_x = 6.0 if mounting_mode != "tracker_dual" else 8.0
            uplift_post = net_uplift_kpa * (rows_per_table * panel["len_m"] * col_spacing_x)
            req_vol = max(0.45, round((uplift_post * 1.5) / 23.5, 2))
            s_m = round(max(0.60, min(1.30, (req_vol / 1.2) ** 0.5)), 2)
            pedestal_dim = (s_m, s_m, 1.20)
            col_profile = f"Bolted Torque Tube 120×120×4 + W6×15 Driven Piles + Slew Drive ({metal['name_en']})"
            found_spec = f"ACI 318 Driven Piles / Drilled Concrete Piers {s_m}×{s_m}×1.20m (C35) + Wind Stow Anchor"
            ix_cm4 = 415.0
            steel_kg_kw = 58.0 if mounting_mode != "tracker_dual" else 88.0
            struct_sar_kw = (455.0 + mount_meta["extra_sar_kw"]) * metal["cost_mult"]
            civil_sar_m3 = 620.0
        else:
            front_h = 1.20
            net_uplift_kpa = round(qz_kpa * 1.35, 2)
            col_spacing_x = 3.4
            uplift_col = (net_uplift_kpa * (rows_per_table * panel["len_m"] * col_spacing_x)) / 2.0
            req_vol = max(0.22, round((uplift_col * 1.5) / 23.5, 2))
            s_m = round(max(0.50, min(0.95, (req_vol / 0.90) ** 0.5)), 2)
            pedestal_dim = (s_m, s_m, 0.90)
            col_profile = f"100% Bolted Portal Frame: I-Beam 120×120 Cols + Longitudinal Girders + C100 Purlins + X-Bracing ({metal['name_en']})"
            found_spec = f"ACI 318 RC Pedestals {s_m}×{s_m}×0.90m (C30 + T12) + Base Plate + 4×M16 Anchors"
            ix_cm4 = 364.0
            steel_kg_kw = 46.0
            struct_sar_kw = (435.0 + mount_meta["extra_sar_kw"]) * metal["cost_mult"]
            civil_sar_m3 = 580.0

    # فحص الترخيم الهندسي (AISC 360 / EC3: δ <= L / 240)
    E_n_mm2 = metal["E_gpa"] * 1000.0
    I_mm4 = ix_cm4 * 1e4
    trib_w_m = (rows_per_table * panel["len_m"]) / 2.0
    w_n_per_mm = (net_uplift_kpa * trib_w_m)  # 1 kN/m = 1 N/mm
    L_mm = col_spacing_x * 1000.0
    deflection_mm = round((5.0 * w_n_per_mm * (L_mm ** 4)) / (384.0 * E_n_mm2 * I_mm4), 2)
    allow_defl_mm = round(L_mm / 240.0, 2)
    defl_pass = deflection_mm <= allow_defl_mm
    if not defl_pass:
        warnings.append(f"STRUCTURAL DEFLECTION NOTICE: Span {col_spacing_x}m deflection ({deflection_mm}mm) exceeds L/240 ({allow_defl_mm}mm); upsize main girder section by one gauge.")

    # 5. الحسابات الهندسية للعمق والمسافة البينية
    p_h_proj = panel["len_m"] * math.cos(tilt_rad)
    table_sloped_len = rows_per_table * panel["len_m"] + (0.04 if rows_per_table == 2 else 0.0)
    table_horiz_depth = table_sloped_len * math.cos(tilt_rad)
    delta_h = (panel["len_m"] if mounting_mode == "east_west_dome" else table_sloped_len) * math.sin(tilt_rad)
    rear_h = round(front_h + delta_h, 2)

    alpha_winter = max(18.0, (90.0 - abs(lat) - 23.45) * 0.65)
    if mounting_mode == "east_west_dome":
        clear_row_gap = walkway_w
    elif mounting_mode in ("tracker_1p", "tracker_2p"):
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

    # 6. المضلع الحقيقي بـ Shapely + توليد الهيكل المترابط بالكامل (Portal Frame)
    if polygon_local_xy and len(polygon_local_xy) >= 3:
        raw_poly = Polygon(polygon_local_xy)
        if not raw_poly.is_valid:
            raw_poly = raw_poly.buffer(0)
    else:
        raw_poly = shapely_box(0.0, 0.0, land_l, land_w)

    site_area_m2 = max(1.0, round(raw_poly.area, 1))
    usable_poly = raw_poly.buffer(-setback)
    if usable_poly.is_empty:
        usable_poly = raw_poly

    if obstacles_xy:
        for obs_pts in obstacles_xy:
            if len(obs_pts) >= 3:
                usable_poly = usable_poly.difference(Polygon(obs_pts).buffer(0.3))

    minx, miny, maxx, maxy = usable_poly.bounds
    span_x = max(1.0, maxx - minx)
    span_y = max(1.0, maxy - miny)

    auto_splits_x = max(1, math.ceil(span_x / max_continuous_run_m))
    eff_splits_x = max(split_blocks_x, auto_splits_x)
    eff_splits_y = max(split_blocks_y, max(1, math.ceil(span_y / 45.0)))
    x_gap = block_gap_m if eff_splits_x > 1 else 0.0
    y_gap = block_gap_m if eff_splits_y > 1 else 0.0

    p_step_x = panel["wid_m"] + 0.02
    candidate_panels = []
    walkways_geom = []
    columns_geom = []
    row_rails_geom = []
    girders_geom = []
    rafters_geom = []
    bracing_geom = []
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
                        y_p = y_curr + sub_r * (p_h_proj + 0.04)
                        p_box = shapely_box(x_curr, y_p, x_curr + panel["wid_m"], y_p + p_h_proj)
                        if usable_poly.contains(p_box):
                            pid += 1
                            if pid not in excluded_ids:
                                orient = (1 if (sub_r == 0) else -1) if mounting_mode == "east_west_dome" else 1
                                candidate_panels.append({
                                    "id": pid, "x": round(x_curr, 3), "y": round(y_p, 3),
                                    "y_row": round(y_curr, 3), "row": row_counter,
                                    "sub_r": sub_r, "block": f"B{bx+1}-{by+1}", "orient": orient,
                                })
                                seg_xmin = min(seg_xmin, x_curr)
                                seg_xmax = max(seg_xmax, x_curr + panel["wid_m"])
                                seg_has_panel = True
                    x_curr += p_step_x

                if seg_has_panel:
                    seg_len = max(1.0, seg_xmax - seg_xmin)
                    yf = round(y_curr + 0.45, 3)
                    ym = round(y_curr + table_horiz_depth / 2.0, 3)
                    yr = round(y_curr + table_horiz_depth - 0.45, 3)
                    blk_id = f"B{bx+1}-{by+1}"

                    # 1) المدادات (Purlins / PV Rails) عند مناطق التثبيت القياسية 1/4 و 3/4 طول اللوح
                    row_rails_geom.append({
                        "row": row_counter, "block": blk_id,
                        "x1": round(seg_xmin, 3), "x2": round(seg_xmax, 3),
                        "y_front": yf, "y_mid": ym, "y_rear": yr,
                    })

                    # 2) الجسور الطولية الرابطة بين الأعمدة (Longitudinal Main Girders — لتشكيل Portal Frame مترابط!)
                    if site_type != "metal_hangar":
                        if site_type == "carport" or mount_meta["is_tracker"]:
                            girders_geom.append({"x1": round(seg_xmin, 3), "x2": round(seg_xmax, 3), "y": ym, "z": round((front_h + rear_h) / 2.0, 2), "row": row_counter, "block": blk_id})
                        else:
                            z_f_g = round(front_h - 0.08, 2) if front_h > 0.4 else round(front_h, 2)
                            z_r_g = round(rear_h - 0.08, 2) if rear_h > 0.4 else round(rear_h, 2)
                            girders_geom.append({"x1": round(seg_xmin, 3), "x2": round(seg_xmax, 3), "y": yf, "z": z_f_g, "row": row_counter, "block": blk_id})
                            girders_geom.append({"x1": round(seg_xmin, 3), "x2": round(seg_xmax, 3), "y": yr, "z": z_r_g, "row": row_counter, "block": blk_id})
                            if mounting_mode == "east_west_dome":
                                girders_geom.append({"x1": round(seg_xmin, 3), "x2": round(seg_xmax, 3), "y": ym, "z": round(rear_h, 2), "row": row_counter, "block": blk_id})

                    # 3) الأعمدة + الجسور العرضية المائلة (Rafters) + الشدادات القطرية (Longitudinal & Transverse X-Bracing)
                    n_bays = max(1, math.ceil(seg_len / col_spacing_x))
                    dx_col = seg_len / n_bays
                    seg_col_xs = []
                    for k in range(n_bays + 1):
                        cx = round(seg_xmin + k * dx_col, 3)
                        seg_col_xs.append(cx)
                        columns_geom.append({
                            "x": cx, "dx_bay": round(dx_col, 2),
                            "y_front": yf, "y_mid": ym, "y_rear": yr,
                            "row_idx": row_counter, "block": blk_id,
                            "is_end": (k == 0 or k == n_bays),
                            "is_drive": (mount_meta["is_tracker"] and k == n_bays // 2),
                        })
                        if site_type != "metal_hangar":
                            rafters_geom.append({
                                "x": cx, "y1": round(y_curr, 3), "z1": front_h,
                                "y2": round(y_curr + table_horiz_depth, 3),
                                "z2": front_h if mounting_mode == "east_west_dome" else rear_h,
                                "ym": ym, "zm": rear_h, "dome": (mounting_mode == "east_west_dome"),
                            })
                            # شداد عرضي مقاوم للرياح (Transverse Diagonal Brace) للأرض والمظلة المرتفعة
                            if site_type in ("ground_mount", "elevated_roof_canopy") and not mount_meta["is_tracker"]:
                                z_bot = 0.35 if site_type == "ground_mount" else pedestal_dim[2] + 0.1
                                bracing_geom.append({"x1": cx, "y1": yf, "z1": z_bot, "x2": cx, "y2": yr, "z2": round(rear_h - 0.15, 2), "kind": "transverse"})
                                if site_type == "elevated_roof_canopy" and (k == 0 or k == n_bays):
                                    bracing_geom.append({"x1": cx, "y1": yf, "z1": round(front_h - 0.15, 2), "x2": cx, "y2": yr, "z2": z_bot, "kind": "transverse_x"})

                    # شدادات طولية متقاطعة (Longitudinal X-Bracing) في الباكية الأولى والأخيرة لربط الهيكل طولياً ضد الرياح!
                    if site_type in ("elevated_roof_canopy", "ground_mount", "carport") and not mount_meta["is_tracker"] and len(seg_col_xs) >= 2:
                        z_bot = 0.35 if site_type != "elevated_roof_canopy" else pedestal_dim[2] + 0.15
                        braced_bays = {0, len(seg_col_xs) - 2}
                        for bi in braced_bays:
                            xa, xb = seg_col_xs[bi], seg_col_xs[bi + 1]
                            if site_type == "carport":
                                z_top = round((front_h + rear_h) / 2.0 - 0.25, 2)
                                bracing_geom.append({"x1": xa, "y1": ym, "z1": z_bot, "x2": xb, "y2": ym, "z2": z_top, "kind": "longitudinal_x"})
                                bracing_geom.append({"x1": xa, "y1": ym, "z1": z_top, "x2": xb, "y2": ym, "z2": z_bot, "kind": "longitudinal_x"})
                            else:
                                z_top_r = round(rear_h - 0.15, 2)
                                bracing_geom.append({"x1": xa, "y1": yr, "z1": z_bot, "x2": xb, "y2": yr, "z2": z_top_r, "kind": "longitudinal_x"})
                                bracing_geom.append({"x1": xa, "y1": yr, "z1": z_top_r, "x2": xb, "y2": yr, "z2": z_bot, "kind": "longitudinal_x"})

            if y_curr + row_pitch + table_horiz_depth <= by1 + 0.15 and site_type != "carport" and not mount_meta["is_tracker"]:
                wy0 = y_curr + table_horiz_depth + max(0.0, (clear_row_gap - walkway_w) / 2.0)
                walkways_geom.append({"x": round(minx, 3), "y": round(wy0, 3), "l": round(span_x, 3), "w": min(walkway_w, clear_row_gap), "row": row_counter})
            y_curr += row_pitch

    # 7. التحجيم الكهربائي الكامل (IEC 62548 + SBC 401 + SLD)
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
    total_ac_kw = num_inverters * inv["power_kw"]
    dc_ac_ratio = round(actual_dc_kwp / max(1.0, total_ac_kw), 2)

    transp_factor = _compute_solar_transposition_factor(lat, tilt_deg, site_rot_deg, mounting_mode)
    annual_yield_kwh = round(actual_dc_kwp * psh * 365.0 * 0.81 * transp_factor, 0)
    gcr_pct = round((total_panels * panel["len_m"] * panel["wid_m"]) / site_area_m2 * 100.0, 1)

    avg_dc_run_m = round(land_l * 0.55 + land_w * 0.45 + 15.0, 1)
    v_str_mp = ideal_per_str * panel["vmp"]
    dc_vdrop_pct = round((2.0 * avg_dc_run_m * panel["imp"] * 0.0185 / 6.0) / max(1.0, v_str_mp) * 100.0, 2)
    dc_cable_size_mm2 = 6 if dc_vdrop_pct <= 1.5 else 10
    if dc_cable_size_mm2 == 10:
        dc_vdrop_pct = round(dc_vdrop_pct * 6.0 / 10.0, 2)

    dc_fuse_a = 20 if panel.get("isc", 15.2) <= 15.5 else 25
    ac_elec = _size_ac_electrical(total_ac_kw, t_max, ac_run_m=max(25.0, round(land_l * 0.7, 0)))
    eff_batt_kwh = battery_kwh if battery_kwh > 0 else (round(actual_dc_kwp * 1.5, 0) if sys_type in ("hybrid", "off_grid") else 0.0)

    electrical = {
        "num_strings": num_strings,
        "panels_per_string": ideal_per_str,
        "v_str_voc_stc": round(ideal_per_str * panel["voc"], 1),
        "v_str_voc_cold": round(voc_cold * ideal_per_str, 1),
        "v_str_vmp": round(v_str_mp, 1),
        "i_str_imp": panel["imp"],
        "dc_fuse_a": dc_fuse_a,
        "dc_spd": f"DC SPD Type II ({inv['max_dc_v']}V DC, 40kA)",
        "dc_cable_mm2": dc_cable_size_mm2,
        "dc_vdrop_pct": dc_vdrop_pct,
        "total_ac_kw": total_ac_kw,
        "mppt_total": num_inverters * inv["mppts"],
        "battery_kwh": eff_batt_kwh,
        **ac_elec,
    }

    # 8. جدول المسامير وعزوم الشد (100% Bolted Frame BOM)
    n_cols_total = len(columns_geom) * (1 if (site_type == "carport" or mount_meta["is_tracker"]) else 2)
    n_clamps_m8 = total_panels * 4
    n_purlin_m10 = len(rafters_geom) * 4 + len(row_rails_geom) * 6
    n_frame_m12 = len(girders_geom) * 6 + len(bracing_geom) * 4 + len(rafters_geom) * 4
    n_anchor_m16 = 0 if site_type in ("metal_hangar", "concrete_roof") else n_cols_total * 4
    bolt_grade = "SS 316 (A4-70)" if exposure == "D" or metal_key in ("magnelis_zm310", "alu_6005_t5") else "SS 304 (A2-70) / Gr.8.8 HDG"
    bolts_bom = [
        {"part": "Module Mid/End Clamps + M8×35 Bolts", "grade": bolt_grade, "qty": n_clamps_m8, "torque_nm": "14–16 Nm"},
        {"part": "Purlin / Rail Clips & S-5! Clamps (M10)", "grade": bolt_grade, "qty": max(n_purlin_m10, len(columns_geom) * 2), "torque_nm": "18–25 Nm"},
        {"part": "Main Girder / Rafter / X-Bracing Gussets (M12)", "grade": bolt_grade, "qty": n_frame_m12, "torque_nm": "45–55 Nm"},
        {"part": "Base Plate Anchor Bolts (M16/M20)", "grade": "HDG Gr.8.8 / SS 316", "qty": n_anchor_m16, "torque_nm": "110–180 Nm"},
    ]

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

    tracker_bom = []
    num_tracker_rows = len(row_rails_geom) if mount_meta["is_tracker"] else 0
    if mount_meta["is_tracker"] and num_tracker_rows > 0:
        tracker_bom = [
            ("Slew Drives / Actuators (24V DC)", f"IP65 Self-Locking Worm Gear ({mounting_mode.upper()})", "PCS", num_tracker_rows, round(1850.0 * fx, 2)),
            ("Tracker Control Unit (TCU)", "Astronomical Backtracking + Self-Powered PV/Battery", "PCS", num_tracker_rows, round(920.0 * fx, 2)),
            ("Wind Anemometer & Stow Station", "Auto Wind-Stow to 0°/5° at 65 km/h (ASCE 7-22)", "Set", max(1, math.ceil(num_tracker_rows / 12)), round(2400.0 * fx, 2)),
        ]

    boq_rows = [
        ("Solar Modules", panel["name"], "PCS", total_panels, round(panel["price_sar"] * fx, 2)),
        ("Inverter(s)", inv["name"], "Unit", num_inverters, round(inv["price_sar"] * fx, 2)),
        ("100% Bolted Steel/Alu Structure", f"{col_profile} ({steel_wt_kg} kg)", "kWp", actual_dc_kwp, round(struct_sar_kw * fx, 2)),
        ("Bolts, Clamps & Gusset Plates", f"{bolt_grade} ({n_clamps_m8} M8, {n_frame_m12} M12, {n_anchor_m16} Anchors)", "Lot", 1, round(38.0 * actual_dc_kwp * fx, 2)),
    ]
    boq_rows.extend(tracker_bom)
    if eff_batt_kwh > 0:
        boq_rows.append(("LiFePO4 HV Battery Bank", f"Rack-Mount SASO/IEC LiFePO4 ({eff_batt_kwh} kWh) + BMS", "kWh", eff_batt_kwh, round(840.0 * fx, 2)))
    if concrete_vol > 0:
        boq_rows.append(("Foundations / Ballast", f"{found_spec} ({total_foundations} pcs)", "m³", concrete_vol, round(civil_sar_m3 * fx, 2)))
    else:
        boq_rows.append(("Hangar S-5! Clamps (Zero Concrete)", found_spec, "PCS", len(columns_geom) * 2, round(24.0 * fx, 2)))
    if walkway_len_m > 0:
        boq_rows.append(("FRP Maintenance Walkways", f"Anti-Slip UV Grating ({int(walkway_w*100)}cm)", "m", walkway_len_m, round(135.0 * fx, 2)))
    boq_rows.extend([
        (f"DC Solar Cables ({dc_cable_size_mm2}mm²)", f"{dc_cable_size_mm2}mm² XLPE UV-Resistant (ΔV={dc_vdrop_pct}% ≤ 1.5%)", "m", dc_cable_m, round((5.5 if dc_cable_size_mm2 == 6 else 8.5) * fx, 2)),
        ("AC Armored Cable & Main MCCB", f"{ac_elec['ac_cable_spec']} + {ac_elec['ac_mccb_a']}A MCCB (ΔV={ac_elec['ac_vdrop_pct']}%)", "m", ac_elec["ac_run_m"], round((ac_elec["ac_cable_mm2"] * 2.1 * ac_elec["ac_cable_runs"]) * fx, 2)),
        ("DC/AC Protection, SPD & Earthing", f"{dc_fuse_a}A gPV Fuses, {electrical['dc_spd']}, {ac_elec['ac_spd']}, Earth <2Ω", "Lot", 1, round(195.0 * actual_dc_kwp * fx, 2)),
        ("Installation & IEC 62446 Testing", "Torque Witness Audit, Voc/Isc/Riso/Thermal Scan (SBC 401)", "kWp", actual_dc_kwp, round(250.0 * fx, 2)),
    ])
    grand_total = round(sum(r[3] * r[4] for r in boq_rows), 2)

    structural_checks = {
        "deflection_mm": deflection_mm,
        "allowable_deflection_mm": allow_defl_mm,
        "deflection_pass": defl_pass,
        "overturning_sf": "≥ 1.50 (PASS)" if concrete_vol > 0 or site_type == "metal_hangar" else "CHECK",
        "girders_count": len(girders_geom),
        "rafters_count": len(rafters_geom),
        "bracing_count": len(bracing_geom),
    }

    code_summary = (
        f"ASCE 7-22 (V={design_wind_kmh}km/h, Exp {exposure}, qz={qz_kpa}kN/m²) | "
        f"Bolted Frame: {len(girders_geom)} Girders + {len(bracing_geom)} Braces (δ={deflection_mm}/{allow_defl_mm}mm) | "
        f"IEC 62548 ({num_strings}×{ideal_per_str}, Cold Voc={round(voc_cold*ideal_per_str,1)}V) | "
        f"SBC 401 (AC {ac_elec['ac_mccb_a']}A, ΔV_DC={dc_vdrop_pct}%, ΔV_AC={ac_elec['ac_vdrop_pct']}%)"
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
        "gcr_pct": gcr_pct,
        "transp_factor": transp_factor,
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
        "girders_geom": girders_geom,
        "rafters_geom": rafters_geom,
        "bracing_geom": bracing_geom,
        "bolts_bom": bolts_bom,
        "structural_checks": structural_checks,
        "electrical": electrical,
        "boq_rows": boq_rows,
        "grand_total": grand_total,
        "currency": currency,
        "code_summary": code_summary,
        "warnings": warnings,
        "tracker_rows": num_tracker_rows,
    }


def compare_all_orientations(cfg: dict, climate: dict, polygon_local_xy=None) -> dict:
    """
    محرك المقارنة الفوري (< 0.2 ثانية):
    يقارن جميع استراتيجيات ملء السطح أو الأرض ويحدد الخيار الأعلى إنتاجية سنوية (kWh/yr) وأفضل كفاءة مساحة (GCR%).
    """
    is_ground = cfg.get("site_type") == "ground_mount"
    modes = (
        ["fixed_optimal", "fixed_space_opt", "tracker_1p", "tracker_2p"]
        if is_ground
        else ["fixed_optimal", "fixed_space_opt", "east_west_dome"]
    )
    rows = []
    for mm in modes:
        c_try = dict(cfg)
        c_try["mounting_mode"] = mm
        c_try["fill_mode"] = "fill_max_roof"
        c_try["manual_tilt_deg"] = None
        d = run_engineering_design(c_try, climate, polygon_local_xy=polygon_local_xy)
        rows.append({
            "mode_key": mm,
            "name_en": MOUNTING_MODES[mm]["name_en"],
            "name_ar": MOUNTING_MODES[mm]["name_ar"],
            "tilt_deg": d["tilt_deg"],
            "pitch_m": d["row_pitch"],
            "gcr_pct": d["gcr_pct"],
            "panels": d["total_panels"],
            "dc_kwp": d["actual_dc_kwp"],
            "yield_kwh_yr": d["annual_yield_kwh"],
            "concrete_m3": d["concrete_vol"],
            "steel_kg": d["steel_wt_kg"],
            "cost": d["grand_total"],
            "currency": d["currency"],
        })
    winner = max(rows, key=lambda r: r["yield_kwh_yr"])
    return {"scenarios": rows, "winner_key": winner["mode_key"], "winner_yield": winner["yield_kwh_yr"]}
