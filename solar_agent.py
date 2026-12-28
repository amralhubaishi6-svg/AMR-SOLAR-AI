import base64
import json
import requests

from codes_engine import (
    PANELS_DB,
    INVERTERS_DB,
    METALS_DB,
    MOUNTING_MODES,
    run_engineering_design,
)
from context_1000m import (
    parse_coords_text,
    fetch_nasa_climate,
    fetch_dual_satellite,
)
from ai_architect import auto_inspect_site, run_code_audit
from pdf_intake_engine import analyze_uploaded_pdf


SYSTEM_INSTRUCTION = """You are Eng. Amr Mohammed's Principal Solar PV, Structural & Electrical Consultant AI.
You act as a real, thorough, world-class solar engineering consultant covering the full project lifecycle from initial site study to final commissioning.

STRICT ENGINEERING RULES:
1. Language: Reply in the exact language the user writes in (Arabic or English). When replying in Arabic, use precise, natural professional engineering terminology alongside standard English technical terms (e.g., MPPT, Voc, Pitch, Ballast, S-5! Clamps, HDG, Magnelis, ASCE 7-22, IEC 62548, SBC 401).
2. NEVER guess, invent, or estimate engineering numbers in your head. ALWAYS call the provided Python tools to inspect coordinates, compare orientation/layout scenarios, build or update the plant design, and verify code compliance.
3. Full-Roof Optimization First: Whenever a user gives a site/building/roof and asks for the best utilization or highest annual yield, call `compare_site_strategies` FIRST to evaluate all engineering options (True South Optimal, Space-Optimized Low-Tilt, East-West 10° Dome, or Trackers for open land), present a clear comparison table with kWp, panels, annual kWh/yr, and cost, recommend the best strategy, and call `update_plant_design` to apply it so the 3D/2D/AutoCAD/Revit files update live.
4. Open Land Baseline Rule: If the site is open/agricultural land and no specific capacity is requested, default to a complete 100 kWp On-Grid baseline design first, then offer customization.
5. Code Grounding: Always verify and report:
   - Wind & Structural (ASCE 7-22, ACI 318, AISC 360 / Eurocode 3, ISO 9223 corrosion class, thermal expansion joints).
   - Electrical (IEC 62548 cold Voc safety, MPPT matching, DC/AC ratio, SBC 401 cable sizing & voltage drop <= 1.5%).
   - Commissioning & Execution (IEC 62446 tests, fastener torque specs) when asked.
6. Honesty & Transparency: Clearly state if the user should draw the exact roof polygon on the Satellite Map tab for millimeter accuracy, and proactively point out structural risks (e.g., roof dead load, wind uplift on canopies, coastal corrosion).
"""

TOOLS_SCHEMA = [
    {
        "functionDeclarations": [
            {
                "name": "inspect_and_set_location",
                "description": "Move the platform to GPS coordinates (decimal or DMS like 21°06'12.3\"N 39°15'02.1\"E), fetch NASA POWER climate/wind data, inspect satellite imagery to detect site type and dimensions, and update the active project location.",
                "parameters": {
                    "type": "OBJECT",
                    "properties": {
                        "coordinates_text": {
                            "type": "STRING",
                            "description": "GPS coordinates in decimal (e.g. '21.10342, 39.25058') or DMS format.",
                        },
                        "auto_detect_site": {
                            "type": "BOOLEAN",
                            "description": "Set true to auto-detect site type, roof dimensions, and recommended metal.",
                        },
                    },
                    "required": ["coordinates_text"],
                },
            },
            {
                "name": "compare_site_strategies",
                "description": "Run deterministic engineering simulations comparing multiple layout strategies on the current site (e.g. Fixed Optimal Tilt vs Space-Optimized Low-Tilt vs East-West 10° Dome vs 1P Tracker for land) to find maximum capacity, highest annual kWh/year yield, and best cost.",
                "parameters": {
                    "type": "OBJECT",
                    "properties": {
                        "site_type": {
                            "type": "STRING",
                            "description": "Site type: ground_mount, metal_hangar, concrete_roof, elevated_roof_canopy, or carport.",
                        },
                        "land_l": {"type": "NUMBER", "description": "Optional site length in meters."},
                        "land_w": {"type": "NUMBER", "description": "Optional site width in meters."},
                    },
                },
            },
            {
                "name": "update_plant_design",
                "description": "Configure and rebuild the live solar plant design (updates 3D simulation, 2D CAD, AutoCAD DXF, Revit IFC, and Excel BOQ immediately) and return exact code-verified engineering results.",
                "parameters": {
                    "type": "OBJECT",
                    "properties": {
                        "project_name": {"type": "STRING"},
                        "site_type": {
                            "type": "STRING",
                            "description": "One of: ground_mount, metal_hangar, concrete_roof, elevated_roof_canopy, carport",
                        },
                        "system_type": {
                            "type": "STRING",
                            "description": "One of: on_grid, hybrid, off_grid, solar_pumping",
                        },
                        "mounting_mode": {
                            "type": "STRING",
                            "description": "One of: fixed_optimal, fixed_space_opt, east_west_dome, tracker_1p, tracker_2p, tracker_dual",
                        },
                        "metal_type": {
                            "type": "STRING",
                            "description": "One of: hdg_s275, magnelis_zm310, alu_6005_t5, pregalv_z275",
                        },
                        "fill_mode": {
                            "type": "STRING",
                            "description": "One of: auto_baseline, fill_max_roof, target_capacity",
                        },
                        "target_kwp": {"type": "NUMBER"},
                        "battery_kwh": {"type": "NUMBER"},
                        "land_l": {"type": "NUMBER"},
                        "land_w": {"type": "NUMBER"},
                        "bldg_h": {"type": "NUMBER"},
                        "stair_h": {"type": "NUMBER"},
                        "stair_mode": {"type": "STRING", "description": "canopy_over or cutout_around"},
                        "exposure": {"type": "STRING", "description": "ASCE 7 wind exposure: B, C, or D"},
                        "manual_tilt_deg": {"type": "NUMBER"},
                        "walkway_w": {"type": "NUMBER"},
                        "setback": {"type": "NUMBER"},
                        "split_blocks_x": {"type": "INTEGER"},
                        "split_blocks_y": {"type": "INTEGER"},
                        "block_gap_m": {"type": "NUMBER"},
                        "design_mode": {"type": "STRING", "description": "auto_best or custom"},
                        "panel_key": {
                            "type": "STRING",
                            "description": "One of: AIKO_665W_MDE72Dw, AIKO_650W, LONGi_HiMO7_620W, Jinko_Neo_585W, Trina_Vertex_670W",
                        },
                        "inverter_key": {
                            "type": "STRING",
                            "description": "One of: Sungrow_110kW_OnGrid, Huawei_100kW_OnGrid, Huawei_50kW_OnGrid, Deye_80kW_HV_Hybrid, Deye_50kW_Hybrid, Veichi_37kW_Pump, Veichi_75kW_Pump",
                        },
                    },
                },
            },
            {
                "name": "get_execution_and_commissioning_plan",
                "description": "Generate a tailored installation method statement, fastener torque table, and IEC 62446 / SBC 401 commissioning & testing checklist for the currently active solar design.",
                "parameters": {
                    "type": "OBJECT",
                    "properties": {
                        "include_torque_table": {"type": "BOOLEAN"},
                    },
                },
            },
        ]
    }
]


def build_cfg_from_state(state: dict) -> dict:
    return {
        "lat": state["lat"],
        "lon": state["lon"],
        "site_type": state["site_type"],
        "system_type": state["system_type"],
        "mounting_mode": state["mounting_mode"],
        "metal_type": state["metal_type"],
        "exposure": state["exposure"],
        "land_l": state["land_l"],
        "land_w": state["land_w"],
        "bldg_h": state["bldg_h"],
        "setback": state["setback"],
        "walkway_w": state["walkway_w"],
        "stair_h": state["stair_h"],
        "stair_clr": state["stair_clr"],
        "stair_mode": state["stair_mode"],
        "fill_mode": state["fill_mode"],
        "target_kwp": state["target_kwp"],
        "auto_force_ongrid": state["auto_force_ongrid"],
        "battery_kwh": state["battery_kwh"],
        "currency": state.get("currency", "SAR"),
        "excluded_ids": state.get("excluded_ids", []),
        "split_blocks_x": state["split_blocks_x"],
        "split_blocks_y": state["split_blocks_y"],
        "block_gap_m": state["block_gap_m"],
        "design_mode": state["design_mode"],
        "panel_key": state["panel_key"],
        "inverter_key": state["inverter_key"],
        "manual_tilt_deg": state["manual_tilt_deg"],
        "pitch_override": state["pitch_override"],
    }


def _execute_tool(fn_name: str, args: dict, state: dict, api_key: str, lang: str) -> dict:
    """ينفّذ الأداة الهندسية المطلوبة على محركات Python الحقيقية ويعيد نتائج رقمية دقيقة للوكيل."""
    if fn_name == "inspect_and_set_location":
        parsed = parse_coords_text(str(args.get("coordinates_text", "")))
        if not parsed:
            return {"status": "error", "message": "Could not parse coordinates. Ask user for valid Lat, Lon or DMS."}
        la, lo = parsed
        state["lat"], state["lon"] = la, lo
        climate = fetch_nasa_climate(round(la, 3), round(lo, 3))
        result = {"status": "ok", "lat": la, "lon": lo, "climate": climate}
        if args.get("auto_detect_site", True):
            sat_t = fetch_dual_satellite(round(la, 5), round(lo, 5), 60.0, 40.0, 0.0)
            rep = auto_inspect_site(la, lo, sat_t["near_bytes"], sat_t["m_per_px"], keep_dims=False, gemini_api_key=api_key)
            state["site_type"] = rep["site_type"]
            state["metal_type"] = rep["metal_type"]
            state["mounting_mode"] = rep["mounting_mode"]
            state["exposure"] = rep["exposure"]
            state["bldg_h"] = rep["bldg_h"]
            state["ai_report"] = rep
            if rep.get("measured"):
                mm = rep["measured"]
                state["lat"], state["lon"] = mm["lat"], mm["lon"]
                state["land_l"], state["land_w"], state["site_rot"] = mm["length_m"], mm["width_m"], mm["rot_deg"]
                state["poly_local_xy"] = mm.get("local_poly_xy")
            else:
                state["poly_local_xy"] = None
            result["site_inspection"] = {
                "site_type": state["site_type"],
                "metal_type": state["metal_type"],
                "mounting_mode": state["mounting_mode"],
                "exposure": state["exposure"],
                "land_l_m": state["land_l"],
                "land_w_m": state["land_w"],
                "bldg_h_m": state["bldg_h"],
                "source": rep["source"],
                "reason": rep["reason_ar"] if lang == "ar" else rep["reason_en"],
            }
        return result

    if fn_name == "compare_site_strategies":
        cfg_base = build_cfg_from_state(state)
        if args.get("site_type") in ("ground_mount", "metal_hangar", "concrete_roof", "elevated_roof_canopy", "carport"):
            cfg_base["site_type"] = args["site_type"]
        if args.get("land_l"):
            cfg_base["land_l"] = float(args["land_l"])
        if args.get("land_w"):
            cfg_base["land_w"] = float(args["land_w"])
        cfg_base["fill_mode"] = "fill_max_roof"
        cfg_base["manual_tilt_deg"] = None

        climate = fetch_nasa_climate(round(cfg_base["lat"], 3), round(cfg_base["lon"], 3))
        is_ground = cfg_base["site_type"] == "ground_mount"
        modes_to_test = (
            ["fixed_optimal", "fixed_space_opt", "tracker_1p", "tracker_2p"]
            if is_ground
            else ["fixed_optimal", "fixed_space_opt", "east_west_dome"]
        )
        scenarios = []
        for mm in modes_to_test:
            c_try = dict(cfg_base)
            c_try["mounting_mode"] = mm
            d = run_engineering_design(c_try, climate, polygon_local_xy=state.get("poly_local_xy"))
            scenarios.append({
                "mounting_mode": mm,
                "label": MOUNTING_MODES[mm]["name_en"],
                "tilt_deg": d["tilt_deg"],
                "row_pitch_m": d["row_pitch"],
                "total_panels": d["total_panels"],
                "dc_kwp": d["actual_dc_kwp"],
                "annual_yield_kwh": d["annual_yield_kwh"],
                "concrete_m3": d["concrete_vol"],
                "steel_kg": d["steel_wt_kg"],
                "total_cost": d["grand_total"],
                "currency": d["currency"],
                "cost_per_kwh_yr": round(d["grand_total"] / max(1.0, d["annual_yield_kwh"]), 3),
            })
        best_yield = max(scenarios, key=lambda x: x["annual_yield_kwh"])
        return {
            "status": "ok",
            "site_dimensions": f"{cfg_base['land_l']}m x {cfg_base['land_w']}m",
            "site_type": cfg_base["site_type"],
            "climate_psh": climate["psh"],
            "scenarios": scenarios,
            "recommended_for_max_yield": best_yield["mounting_mode"],
        }

    if fn_name == "update_plant_design":
        valid_keys = {
            "project_name", "site_type", "system_type", "mounting_mode", "metal_type",
            "fill_mode", "target_kwp", "battery_kwh", "land_l", "land_w", "bldg_h",
            "stair_h", "stair_mode", "exposure", "manual_tilt_deg", "walkway_w",
            "setback", "split_blocks_x", "split_blocks_y", "block_gap_m",
            "design_mode", "panel_key", "inverter_key",
        }
        for k, v in args.items():
            if k not in valid_keys or v is None:
                continue
            if k == "panel_key" and v not in PANELS_DB:
                continue
            if k == "inverter_key" and v not in INVERTERS_DB:
                continue
            if k == "metal_type" and v not in METALS_DB:
                continue
            if k == "mounting_mode" and v not in MOUNTING_MODES:
                continue
            state[k] = v

        if args.get("target_kwp") is not None:
            state["fill_mode"] = "target_capacity"
            state["auto_force_ongrid"] = False
        if args.get("panel_key") or args.get("inverter_key"):
            state["design_mode"] = "custom"

        cfg = build_cfg_from_state(state)
        climate = fetch_nasa_climate(round(cfg["lat"], 3), round(cfg["lon"], 3))
        d = run_engineering_design(cfg, climate, polygon_local_xy=state.get("poly_local_xy"))
        audit = run_code_audit(d, lang)
        return {
            "status": "ok",
            "applied_config": {
                "site_type": d["site_type"],
                "system_type": d["system_type"],
                "mounting_mode": d["mounting_mode"],
                "metal": d["metal"]["name_en"],
                "dimensions_m": f"{cfg['land_l']} x {cfg['land_w']}",
            },
            "engineering_results": {
                "panel": d["panel"]["name"],
                "inverter": f"{d['num_inverters']}x {d['inv']['name']}",
                "total_panels": d["total_panels"],
                "actual_dc_kwp": d["actual_dc_kwp"],
                "dc_ac_ratio": d["dc_ac_ratio"],
                "strings": f"{d['num_strings']} strings x {d['ideal_per_str']} panels",
                "cold_voc_v": d["voc_cold_str"],
                "max_inv_dc_v": d["inv"]["max_dc_v"],
                "dc_cable_mm2": d["dc_cable_size_mm2"],
                "dc_vdrop_pct": d["dc_vdrop_pct"],
                "tilt_deg": d["tilt_deg"],
                "row_pitch_m": d["row_pitch"],
                "front_rear_h_m": f"{d['front_h']}m / {d['rear_h']}m",
                "pedestal_dim_m": list(d["pedestal_dim"]),
                "foundation_spec": d["found_spec"],
                "structure_profile": d["col_profile"],
                "concrete_vol_m3": d["concrete_vol"],
                "steel_wt_kg": d["steel_wt_kg"],
                "design_wind_kmh": d["design_wind_kmh"],
                "wind_qz_kpa": d["qz_kpa"],
                "wind_uplift_kpa": d["net_uplift_kpa"],
                "thermal_splits_xy": list(d["splits_xy"]),
                "annual_yield_kwh": d["annual_yield_kwh"],
                "grand_total": d["grand_total"],
                "currency": d["currency"],
            },
            "code_audit": audit,
        }

    if fn_name == "get_execution_and_commissioning_plan":
        cfg = build_cfg_from_state(state)
        climate = fetch_nasa_climate(round(cfg["lat"], 3), round(cfg["lon"], 3))
        d = run_engineering_design(cfg, climate, polygon_local_xy=state.get("poly_local_xy"))
        expected_stc_voc = round(d["ideal_per_str"] * d["panel"]["voc"], 1)
        max_cold_voc = d["voc_cold_str"]
        return {
            "status": "ok",
            "site_type": d["site_type"],
            "fasteners_and_torques": [
                {"joint": "Module Mid / End Clamps (M8 SS A4-70)", "torque_nm": "14 - 16 Nm"},
                {"joint": "Rail-to-Bracket / S-5! Standing Seam (M10 SS)", "torque_nm": "18 - 25 Nm"},
                {"joint": "Main Steel Frame / Rafter Splice (M12 Gr.8.8 / A4-70)", "torque_nm": "45 - 55 Nm"},
                {"joint": "Base Plate Anchor Bolts (M16 / M20)", "torque_nm": "110 - 180 Nm"},
            ],
            "iec_62446_commissioning_tests": [
                "Visual & Mechanical Torque Witness Check (10% random torque wrench audit)",
                f"String Open-Circuit Voltage (Voc) verification per string (Expected STC: {expected_stc_voc}V, max cold: {max_cold_voc}V)",
                "Short-Circuit Current (Isc) & Polarity Check before closing DC isolators",
                "DC Insulation Resistance Test (Riso >= 1 MOhm at 1000V DC test voltage)",
                "Protective Earthing & Equipotential Bonding Continuity (< 2 Ohm earth pit resistance)",
                "IR Thermal Imaging Camera scan under >= 600 W/m2 irradiance to detect hot spots",
            ],
        }

    return {"status": "error", "message": f"Unknown tool: {fn_name}"}


def _discover_chat_models(api_key: str) -> list:
    """يجلب النماذج النصية الفعّالة على الحساب ويرتّبها من الأحدث للأقدم مع استبعاد نماذج الصور والصوت."""
    bad_tokens = (
        "image", "tts", "audio", "video", "veo", "imagen", "embedding",
        "aqa", "robotics", "computer-use", "live", "transcribe", "lyria",
        "deep-research", "2.0", "1.5", "1.0",
    )

    def model_rank(mname: str):
        m = mname.lower()
        ver = 0.0
        parts = m.replace("gemini-", "").split("-")
        try:
            ver = float(parts[0])
        except Exception:
            ver = 2.9 if "latest" in m else 0.0
        is_flash = 1 if ("flash" in m and "lite" not in m) else 0
        is_lite = 1 if "lite" in m else 0
        is_pro = 1 if "pro" in m else 0
        is_stable = 0 if ("preview" in m or "exp" in m) else 1
        return (ver, is_flash, is_lite, is_pro, is_stable, m)

    found = []
    try:
        r = requests.get(
            f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key.strip()}",
            timeout=15,
        )
        if r.status_code == 200:
            for item in r.json().get("models", []):
                methods = item.get("supportedGenerationMethods", [])
                mname = item.get("name", "").replace("models/", "")
                low = mname.lower()
                if "generateContent" not in methods or not low.startswith("gemini-"):
                    continue
                if any(tok in low for tok in bad_tokens):
                    continue
                found.append(mname)
            found.sort(key=model_rank, reverse=True)
    except Exception:
        pass

    if "gemini-flash-latest" not in found:
        found.append("gemini-flash-latest")
    return found[:6]


def run_solar_agent_turn(
    user_text: str,
    state: dict,
    api_key: str,
    lang: str = "ar",
    attached_bytes: bytes = None,
    attached_mime: str = None,
    attached_name: str = None,
) -> dict:
    """
    يدير دورة محادثة كاملة مع مهندس الذكاء الاصطناعي عبر Gemini Function Calling:
    - يقرأ النص + أي صورة موقع أو ملف PDF مرفق.
    - يستدعي أدوات الهندسة تلقائياً في حلقة حتى يكتمل التحليل والتصميم.
    - يكتشف أحدث نموذج نصي فعّال على الحساب تلقائياً بدون تخمين.
    """
    if not api_key or not api_key.strip():
        return {
            "reply": (
                "⚠️ مفتاح الذكاء الاصطناعي (`GEMINI_API_KEY`) غير مُضاف بعد.\n\n"
                "أضفه مرة واحدة في **Streamlit Settings → Secrets** (أو في القائمة الجانبية) ليبدأ المهندس الذكي بالتحليل والمحادثة فوراً."
                if lang == "ar"
                else "⚠️ `GEMINI_API_KEY` is not configured yet. Add it once in **Streamlit Settings → Secrets** (or the sidebar) to activate the AI Solar Engineer."
            ),
            "tool_trace": [],
            "design_changed": False,
        }

    cur_cfg = build_cfg_from_state(state)
    context_snapshot = (
        f"[ACTIVE PROJECT STATE] Project={state['project_name']}, Coords=({cur_cfg['lat']}, {cur_cfg['lon']}), "
        f"Site={cur_cfg['site_type']}, Dims={cur_cfg['land_l']}m x {cur_cfg['land_w']}m, "
        f"System={cur_cfg['system_type']}, Mounting={cur_cfg['mounting_mode']}, Metal={cur_cfg['metal_type']}, "
        f"FillMode={cur_cfg['fill_mode']}, Target={cur_cfg['target_kwp']}kWp, "
        f"Panel={cur_cfg['panel_key']}, Inverter={cur_cfg['inverter_key']}, UI_Lang={lang}."
    )

    user_parts = [{"text": f"{context_snapshot}\n\nUser Message: {user_text}"}]
    tool_trace = []
    design_changed = False

    if attached_bytes and attached_mime:
        if attached_mime == "application/pdf":
            pdf_res = analyze_uploaded_pdf(attached_bytes, api_key)
            tool_trace.append(f"📄 PDF Analyzed ({attached_name}): {pdf_res.get('method', '')}")
            user_parts.append({"text": f"\n[ATTACHED PDF EXTRACTED DATA]: {json.dumps(pdf_res, ensure_ascii=False)}"})
            if len(attached_bytes) <= 8_000_000:
                user_parts.append({
                    "inline_data": {
                        "mime_type": "application/pdf",
                        "data": base64.b64encode(attached_bytes).decode("ascii"),
                    }
                })
        elif attached_mime.startswith("image/"):
            tool_trace.append(f"🖼️ Image Attached for Engineering Inspection: {attached_name}")
            user_parts.append({
                "inline_data": {
                    "mime_type": attached_mime,
                    "data": base64.b64encode(attached_bytes).decode("ascii"),
                }
            })

    contents = []
    for msg in state.get("chat_messages", [])[-8:]:
        role = "user" if msg["role"] == "user" else "model"
        contents.append({"role": role, "parts": [{"text": msg["content"]}]})
    contents.append({"role": "user", "parts": user_parts})

    # اكتشاف النماذج الفعّالة على الحساب مرة واحدة وحفظها في الجلسة
    if not state.get("_live_gemini_models"):
        state["_live_gemini_models"] = _discover_chat_models(api_key)

    candidate_models = list(state["_live_gemini_models"])
    saved_active = state.get("_active_gemini_model")
    if saved_active and saved_active in candidate_models:
        candidate_models = [saved_active] + [m for m in candidate_models if m != saved_active]

    def call_gemini(curr_contents):
        errs = []
        for mdl in candidate_models:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{mdl}:generateContent?key={api_key.strip()}"
            payload = {
                "systemInstruction": {"parts": [{"text": SYSTEM_INSTRUCTION}]},
                "contents": curr_contents,
                "tools": TOOLS_SCHEMA,
                "generationConfig": {"temperature": 0.25},
            }
            try:
                resp = requests.post(url, json=payload, timeout=90)
                if resp.status_code == 200:
                    state["_active_gemini_model"] = mdl
                    return resp.json(), mdl, None
                errs.append(f"HTTP {resp.status_code} ({mdl}): {resp.text[:160]}")
            except Exception as ex:
                errs.append(f"ERR ({mdl}): {ex}")
        # إعادة الفحص مرة واحدة في حال تغيّرت القائمة
        state["_live_gemini_models"] = []
        return None, None, f"Models tried: {candidate_models} | " + " | ".join(errs)

    for _ in range(5):
        data, used_model, err = call_gemini(contents)
        if err or not data or not data.get("candidates"):
            return {
                "reply": (
                    f"❌ تعذّر الاتصال بنموذج Gemini API.\n\nالتفاصيل: `{err}`"
                    if lang == "ar"
                    else f"❌ Failed to reach Gemini API.\n\nDetails: `{err}`"
                ),
                "tool_trace": tool_trace,
                "design_changed": design_changed,
            }

        if used_model and f"🤖 Model: `{used_model}`" not in tool_trace:
            tool_trace.insert(0, f"🤖 Model: `{used_model}`")

        cand_content = data["candidates"][0].get("content", {})
        parts = cand_content.get("parts", [])
        fn_calls = [p["functionCall"] for p in parts if "functionCall" in p]

        if not fn_calls:
            final_text = "\n".join(p.get("text", "") for p in parts if p.get("text")).strip()
            return {
                "reply": final_text or ("تم تحديث التصميم بنجاح." if lang == "ar" else "Design updated successfully."),
                "tool_trace": tool_trace,
                "design_changed": design_changed,
            }

        contents.append(cand_content)
        fn_response_parts = []
        for fc in fn_calls:
            fname = fc["name"]
            fargs = fc.get("args", {}) or {}
            tool_trace.append(f"⚙️ `{fname}({json.dumps(fargs, ensure_ascii=False)})`")
            out_dict = _execute_tool(fname, fargs, state, api_key, lang)
            if fname in ("inspect_and_set_location", "update_plant_design"):
                design_changed = True
            fn_response_parts.append({
                "functionResponse": {
                    "name": fname,
                    "response": {"result": out_dict},
                }
            })
        contents.append({"role": "user", "parts": fn_response_parts})

    return {
        "reply": "تم تنفيذ الحسابات وتحديث المشروع في التبويبات الهندسية." if lang == "ar" else "Calculations executed and project updated.",
        "tool_trace": tool_trace,
        "design_changed": design_changed,
    }
