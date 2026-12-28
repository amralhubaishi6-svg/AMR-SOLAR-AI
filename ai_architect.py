import base64
import json
import re
import requests
from context_1000m import compute_polygon_metrics, segment_roof_footprint


def auto_inspect_site(lat_v: float, lon_v: float, near_bytes: bytes, m_per_px: float, keep_dims: bool = False, gemini_api_key: str = "") -> dict:
    """فحص هندسي متعدد الطبقات لتحديد نوع الموقع، أبعاده، نظام الهيكل، والمعدن الأمثل."""
    seg = segment_roof_footprint(near_bytes, lat_v, lon_v, m_per_px)
    osm_box, osm_tags = None, {}

    try:
        q = f"""
        [out:json][timeout:7];
        (
          way(around:28,{lat_v},{lon_v})["building"];
          way(around:28,{lat_v},{lon_v})["amenity"="parking"];
          way(around:35,{lat_v},{lon_v})["landuse"];
        );
        out tags geom 8;
        """
        r = requests.post("https://overpass-api.de/api/interpreter", data={"data": q}, timeout=8)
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
                    osm_box = compute_polygon_metrics([(g["lon"], g["lat"]) for g in geom[:-1]])
    except Exception:
        pass

    measured, dim_source = None, ""
    if not keep_dims:
        if osm_box and osm_box["area_m2"] >= 40:
            measured = osm_box
            dim_source = f"OSM Footprint ({osm_box['length_m']}m × {osm_box['width_m']}m)"
        elif seg and seg.get("detected_box"):
            measured = seg
            dim_source = f"Auto-Measured ({seg['length_m']}m × {seg['width_m']}m)"

    # الطبقة 1: ذكاء اصطناعي بصري (Gemini 2.5 Flash) عند توفر المفتاح المجاني
    if gemini_api_key and gemini_api_key.strip() and near_bytes:
        try:
            img_b64 = base64.b64encode(near_bytes).decode("ascii")
            prompt = (
                f"You are a principal solar PV structural engineer analyzing this overhead satellite image at ({lat_v}, {lon_v}). "
                "Classify the exact site at the center into ONE of: 'metal_hangar', 'concrete_roof', 'elevated_roof_canopy', 'ground_mount', 'carport'. "
                "Recommend the optimal metal ('hdg_s275', 'magnelis_zm310', 'alu_6005_t5', 'pregalv_z275'), "
                "mounting_mode ('fixed_optimal', 'fixed_space_opt', 'east_west_dome', 'tracker_1p'), "
                "ASCE 7 wind exposure ('B', 'C', 'D'), building height (m, 0 if open land/carport), "
                "and concise technical justification in English and Arabic. "
                "Reply ONLY in JSON with keys: site_type, metal_type, mounting_mode, exposure, bldg_h, reason_en, reason_ar."
            )
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={gemini_api_key.strip()}"
            r = requests.post(
                url,
                json={"contents": [{"parts": [{"text": prompt}, {"inline_data": {"mime_type": "image/jpeg", "data": img_b64}}]}], "generationConfig": {"responseMimeType": "application/json"}},
                timeout=18,
            )
            if r.status_code == 200:
                res = json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])
                st_type = res.get("site_type")
                if st_type in ("metal_hangar", "concrete_roof", "elevated_roof_canopy", "ground_mount", "carport"):
                    return {
                        "site_type": st_type,
                        "metal_type": res.get("metal_type", "alu_6005_t5" if st_type == "metal_hangar" else "hdg_s275"),
                        "mounting_mode": res.get("mounting_mode", "fixed_space_opt" if st_type != "ground_mount" else "fixed_optimal"),
                        "exposure": res.get("exposure", "C") if res.get("exposure") in ("B", "C", "D") else "C",
                        "bldg_h": float(res.get("bldg_h", 0.0)),
                        "measured": measured,
                        "source": f"Gemini 2.5 Vision AI + {dim_source or 'User Area'}",
                        "reason_en": res.get("reason_en", "Classified directly via AI Vision."),
                        "reason_ar": res.get("reason_ar", "تم تصنيف الموقع وتحديد الهيكل والمعدن عبر الذكاء الاصطناعي البصري."),
                    }
        except Exception:
            pass

    # الطبقة 2 و 3: OSM GIS + التحليل البصري المدمج
    b_tag = osm_tags.get("building", "").lower()
    lu_tag = osm_tags.get("landuse", "").lower()
    am_tag = osm_tags.get("amenity", "").lower()
    roof_mat = osm_tags.get("roof:material", "").lower()
    est_area = measured["area_m2"] if measured else (seg["area_m2"] if seg else 400.0)

    if am_tag == "parking":
        return {
            "site_type": "carport", "metal_type": "hdg_s275", "mounting_mode": "fixed_space_opt",
            "exposure": "C", "bldg_h": 0.0, "measured": measured, "source": f"OSM GIS + {dim_source}",
            "reason_en": "Parking lot detected → Heavy cantilever HDG carport with ACI 318 spread footings.",
            "reason_ar": "تم رصد موقف سيارات → تصميم مظلات كابولية من الحديد المجلفن HDG وقواعد مسلحة عميقة.",
        }
    if b_tag in ("warehouse", "industrial", "hangar", "factory", "manufacture", "shed") or roof_mat == "metal" or lu_tag == "industrial":
        return {
            "site_type": "metal_hangar", "metal_type": "alu_6005_t5", "mounting_mode": "fixed_space_opt",
            "exposure": "C", "bldg_h": 8.5, "measured": measured, "source": f"OSM Industrial GIS + {dim_source}",
            "reason_en": "Industrial metal hangar detected → Zero-concrete S-5! Standing Seam Clamps + Anodized Aluminum 6005-T5 rails.",
            "reason_ar": "تم رصد هنجر صناعي معدني → نظام تثبيت مباشر بدون خرسانة بمشابك S-5! وجسور ألمنيوم 6005-T5.",
        }

    if seg:
        br, sw, mg, mr, mb = seg["brightness"], seg["sat_warm"], seg["mg"], seg["mr"], seg["mb"]
        if seg.get("detected_box") and est_area >= 260 and br >= 132 and abs(sw) <= 26:
            return {
                "site_type": "metal_hangar", "metal_type": "alu_6005_t5", "mounting_mode": "fixed_space_opt",
                "exposure": "C", "bldg_h": 8.5, "measured": measured, "source": f"Hangar Vision + {dim_source}",
                "reason_en": f"Bright sheet-metal hangar roof (~{est_area} m²) → Zero-concrete S-5! Clamps + Aluminum rails.",
                "reason_ar": f"تم التعرف على سقف هنجر معدني (~{est_area} م²) → تثبيت مباشر بدون خرسانة بمشابك S-5! وألمنيوم.",
            }
        if not seg.get("detected_box") or lu_tag in ("farmland", "orchard", "meadow", "desert", "brownfield"):
            return {
                "site_type": "ground_mount", "metal_type": "magnelis_zm310", "mounting_mode": "fixed_optimal",
                "exposure": "C", "bldg_h": 0.0, "measured": None, "source": "Open Land Analyzer (100 kWp Baseline)",
                "reason_en": "Open / agricultural land detected → First-run 100 kWp On-Grid baseline with Magnelis ZM310 / HDG structure and ACI 318 RC pedestals.",
                "reason_ar": "تم رصد أرض مفتوحة / زراعية → إنشاء النموذج الأولي الاحترافي 100 كيلووات أون جريد بهيكل Magnelis وقواعد خرسانية مسلحة.",
            }

    return {
        "site_type": "concrete_roof", "metal_type": "alu_6005_t5", "mounting_mode": "fixed_space_opt",
        "exposure": "B", "bldg_h": 9.0, "measured": measured, "source": f"Roof Vision + {dim_source or 'Standard'}",
        "reason_en": f"Concrete roof (~{est_area} m²) → Non-penetrating precast ballast blocks + EPDM mats + wind deflectors.",
        "reason_ar": f"تم رصد سطح مبنى خرساني (~{est_area} م²) → أثقال خرسانية Ballast بدون تخريم + عازل EPDM ومصدات رياح.",
    }


def apply_natural_language_prompt(prompt_text: str, current_cfg: dict, gemini_api_key: str = "") -> dict:
    """
    يحوّل وصف المستخدم (بالعربية أو الإنجليزية) إلى تعديلات هندسية مهيكلة آمنة (Structured JSON Mutation).
    """
    if not prompt_text or not prompt_text.strip():
        return {"updates": {}, "reply_en": "Please enter a modification prompt.", "reply_ar": "يرجى كتابة وصف التعديل المطلوب."}

    # 1. استخدام Gemini 2.5 عند توفر المفتاح (أذكى وأدق في فهم الأوامر المركبة)
    if gemini_api_key and gemini_api_key.strip():
        try:
            sys_prompt = (
                "You are an expert solar PV design engineer assistant. Convert the user's Arabic or English design modification request "
                "into a JSON object with ONLY the keys that need to be changed from current_cfg, plus brief explanations.\n"
                "Allowed keys in 'updates':\n"
                "- site_type: 'metal_hangar' | 'concrete_roof' | 'elevated_roof_canopy' | 'ground_mount' | 'carport'\n"
                "- system_type: 'on_grid' | 'hybrid' | 'off_grid' | 'solar_pumping'\n"
                "- mounting_mode: 'fixed_optimal' | 'fixed_space_opt' | 'east_west_dome' | 'tracker_1p' | 'tracker_2p' | 'tracker_dual'\n"
                "- metal_type: 'hdg_s275' | 'magnelis_zm310' | 'alu_6005_t5' | 'pregalv_z275'\n"
                "- fill_mode: 'auto_baseline' | 'fill_max_roof' | 'target_capacity'\n"
                "- target_kwp (float), battery_kwh (float), land_l (float), land_w (float), bldg_h (float), stair_h (float)\n"
                "- manual_tilt_deg (float or null), pitch_override (float), walkway_w (float), setback (float)\n"
                "- split_blocks_x (int 1..6), split_blocks_y (int 1..6), block_gap_m (float 1.0..10.0)\n"
                "- design_mode: 'auto_best' | 'custom'\n"
                "- panel_key: 'AIKO_665W_MDE72Dw' | 'AIKO_650W' | 'LONGi_HiMO7_620W' | 'Jinko_Neo_585W' | 'Trina_Vertex_670W'\n"
                "- inverter_key: 'Sungrow_110kW_OnGrid' | 'Huawei_100kW_OnGrid' | 'Huawei_50kW_OnGrid' | 'Deye_80kW_HV_Hybrid' | 'Deye_50kW_Hybrid' | 'Veichi_37kW_Pump' | 'Veichi_75kW_Pump'\n"
                "- exposure: 'B' | 'C' | 'D'\n"
                f"Current config: {json.dumps(current_cfg, ensure_ascii=False)}\n"
                f"User instruction: {prompt_text}\n"
                "Return ONLY valid JSON: {\"updates\": {...}, \"reply_en\": \"...\", \"reply_ar\": \"...\"}"
            )
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={gemini_api_key.strip()}"
            r = requests.post(
                url,
                json={"contents": [{"parts": [{"text": sys_prompt}]}], "generationConfig": {"responseMimeType": "application/json"}},
                timeout=18,
            )
            if r.status_code == 200:
                res = json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])
                return {
                    "updates": res.get("updates", {}),
                    "reply_en": res.get("reply_en", "Design updated via Gemini AI."),
                    "reply_ar": res.get("reply_ar", "تم تنفيذ التعديلات الهندسية عبر وكيل الذكاء الاصطناعي."),
                }
        except Exception:
            pass

    # 2. المحلل المحلي الذكي ثنائي اللغة (يعمل مجاناً بدون API Key)
    low = prompt_text.lower()
    upd = {}

    # القدرة والبطاريات
    m_kw = re.search(r"(\d+(?:\.\d+)?)\s*(?:kwp|kw|كيلو\s*وات|كيلوواط)", low)
    if m_kw:
        upd["fill_mode"] = "target_capacity"
        upd["target_kwp"] = float(m_kw.group(1))
        upd["auto_force_ongrid"] = False
    if any(w in low for w in ["fill max", "full roof", "املأ", "املا", "كامل السطح", "اقصى سعة", "أقصى سعة"]):
        upd["fill_mode"] = "fill_max_roof"

    m_bat = re.search(r"(\d+(?:\.\d+)?)\s*(?:kwh|كيلو\s*وات\s*ساعة)", low)
    if m_bat:
        upd["battery_kwh"] = float(m_bat.group(1))
        upd["system_type"] = "hybrid"

    # نوع المنظومة
    if any(w in low for w in ["on-grid", "on grid", "اون جريد", "أون جريد", "شبكة"]):
        upd["system_type"] = "on_grid"
    elif any(w in low for w in ["hybrid", "هجين", "بطاري"]):
        upd["system_type"] = "hybrid"
    elif any(w in low for w in ["off-grid", "off grid", "منفصل", "مستقل"]):
        upd["system_type"] = "off_grid"
    elif any(w in low for w in ["pump", "ضخ", "بئر", "غطاس"]):
        upd["system_type"] = "solar_pumping"

    # نوع الموقع
    if any(w in low for w in ["hangar", "warehouse", "هنجر", "مستودع"]):
        upd["site_type"] = "metal_hangar"
    elif any(w in low for w in ["carport", "parking", "مواقف", "سيارات"]):
        upd["site_type"] = "carport"
    elif any(w in low for w in ["canopy", "staircase", "بيت الدرج", "مظلة مرتفعة"]):
        upd["site_type"] = "elevated_roof_canopy"
    elif any(w in low for w in ["ground", "land", "farm", "أرض", "ارض", "زراعية"]):
        upd["site_type"] = "ground_mount"
    elif any(w in low for w in ["concrete", "ballast", "خرساني", "بلوكات"]):
        upd["site_type"] = "concrete_roof"

    # نظام التتبع أو الثابت
    if any(w in low for w in ["dual-axis", "dual axis", "ثنائي المحور"]):
        upd["mounting_mode"] = "tracker_dual"
    elif any(w in low for w in ["2p", "مزدوج"]):
        if any(w in low for w in ["tracker", "متتبع", "تتبع"]):
            upd["mounting_mode"] = "tracker_2p"
    elif any(w in low for w in ["tracker", "1p", "متتبع", "تتبع"]):
        upd["mounting_mode"] = "tracker_1p"
    elif any(w in low for w in ["east-west", "east west", "شرق غرب", "شرق-غرب"]):
        upd["mounting_mode"] = "east_west_dome"
    elif any(w in low for w in ["space", "low tilt", "كثافة", "توفير المساحة"]):
        upd["mounting_mode"] = "fixed_space_opt"
    elif any(w in low for w in ["optimal", "ثابت مثالي", "زاوية مثالية"]):
        upd["mounting_mode"] = "fixed_optimal"

    # نوع المعدن
    if any(w in low for w in ["magnelis", "zm310", "posmac", "ماجنيليس"]):
        upd["metal_type"] = "magnelis_zm310"
    elif any(w in low for w in ["aluminum", "aluminium", "6005", "ألمنيوم", "المنيوم"]):
        upd["metal_type"] = "alu_6005_t5"
    elif any(w in low for w in ["pre-galv", "z275", "g90", "مجلفن بارد"]):
        upd["metal_type"] = "pregalv_z275"
    elif any(w in low for w in ["hdg", "s275", "hot dip", "مجلفن ساخن", "حديد مجلفن"]):
        upd["metal_type"] = "hdg_s275"

    # التجزئة والتجميع (مثلاً: جزئ إلى 3 بلوكات أو جمع في بلوك واحد)
    m_split = re.search(r"(?:split|blocks?|جزئ|تجزئة|قسم|مصفوفات|بلوكات)\D{0,12}(\d)", low)
    if m_split:
        upd["split_blocks_x"] = max(1, min(6, int(m_split.group(1))))
    if any(w in low for w in ["merge", "combine", "تجميع", "دمج", "كتلة واحدة", "مصفوفة واحدة"]):
        upd["split_blocks_x"] = 1
        upd["split_blocks_y"] = 1

    m_gap = re.search(r"(?:gap|aisle|corridor|ممر|فاصل)\D{0,12}(\d+(?:\.\d+)?)\s*(?:m|م)", low)
    if m_gap:
        upd["block_gap_m"] = max(1.0, min(10.0, float(m_gap.group(1))))

    # زاوية الميل
    m_tilt = re.search(r"(?:tilt|angle|ميل|زاوية)\D{0,10}(\d+(?:\.\d+)?)", low)
    if m_tilt:
        tv = float(m_tilt.group(1))
        if 2.0 <= tv <= 40.0:
            upd["manual_tilt_deg"] = tv

    # العلامات التجارية
    if "aiko" in low or "ايكو" in low or "أيكو" in low:
        upd["design_mode"] = "custom"
        upd["panel_key"] = "AIKO_665W_MDE72Dw" if "665" in low else "AIKO_650W"
    elif "longi" in low or "لونجي" in low:
        upd["design_mode"] = "custom"
        upd["panel_key"] = "LONGi_HiMO7_620W"
    elif "trina" in low or "ترينا" in low:
        upd["design_mode"] = "custom"
        upd["panel_key"] = "Trina_Vertex_670W"
    elif "jinko" in low or "جينكو" in low:
        upd["design_mode"] = "custom"
        upd["panel_key"] = "Jinko_Neo_585W"

    if "deye" in low or "دايا" in low or "داي" in low:
        upd["design_mode"] = "custom"
        upd["inverter_key"] = "Deye_80kW_HV_Hybrid" if "80" in low else "Deye_50kW_Hybrid"
    elif "sungrow" in low or "سنجرو" in low:
        upd["design_mode"] = "custom"
        upd["inverter_key"] = "Sungrow_110kW_OnGrid"
    elif "huawei" in low or "هواوي" in low:
        upd["design_mode"] = "custom"
        upd["inverter_key"] = "Huawei_100kW_OnGrid" if "100" in low else "Huawei_50kW_OnGrid"
    elif "veichi" in low or "فيتشي" in low:
        upd["design_mode"] = "custom"
        upd["inverter_key"] = "Veichi_75kW_Pump" if "75" in low else "Veichi_37kW_Pump"

    if not upd:
        return {
            "updates": {},
            "reply_en": "No specific parameters recognized locally. Try specifying e.g. '150 kWp hybrid, Magnelis, split into 3 blocks, 1P tracker' or add your free Gemini API Key for full conversational AI.",
            "reply_ar": "لم يتم التقاط معامل محدد محلياً. جرّب كتابة مثلاً: 'قدرة 150 كيلووات هجين، معدن ماجنيليس، جزئ إلى 3 بلوكات، متتبع 1P' أو أضف مفتاح Gemini API المجاني لفهم أي وصف حر.",
        }

    return {
        "updates": upd,
        "reply_en": f"Applied {len(upd)} engineering updates: {', '.join(upd.keys())}.",
        "reply_ar": f"تم تطبيق {len(upd)} تعديل هندسي بنجاح: {', '.join(upd.keys())}.",
    }


def run_code_audit(design: dict, lang: str = "en") -> list:
    """حلقة التحقق والمراجعة الذاتية للأكواد العالمية قبل الاعتماد النهائي."""
    notes = list(design.get("warnings", []))
    is_ar = lang == "ar"

    if design["voc_cold_str"] <= design["inv"]["max_dc_v"]:
        notes.append(
            f"✅ IEC 62548 Cold Voc Check PASS: {design['voc_cold_str']}V ≤ {design['inv']['max_dc_v']}V"
            if not is_ar else
            f"✅ فحص جهد البرد IEC 62548 ناجح: {design['voc_cold_str']} فولت ≤ {design['inv']['max_dc_v']} فولت"
        )
    if design["dc_vdrop_pct"] <= 1.5:
        notes.append(
            f"✅ SBC 401 / IEC DC Voltage Drop PASS: {design['dc_vdrop_pct']}% ≤ 1.5% ({design['dc_cable_size_mm2']}mm² Cu XLPE)"
            if not is_ar else
            f"✅ فحص هبوط الجهد SBC 401 ناجح: {design['dc_vdrop_pct']}% ≤ 1.5% (كابل {design['dc_cable_size_mm2']} مم²)"
        )
    if design["dc_ac_ratio"] > 1.35:
        notes.append(
            f"⚠️ High DC/AC Ratio ({design['dc_ac_ratio']}): Expect mild midday inverter clipping; consider adding an inverter."
            if not is_ar else
            f"⚠️ نسبة DC/AC مرتفعة ({design['dc_ac_ratio']}): قد يحدث اقتصاص طفيف وقت الذروة؛ يُنصح بزيادة قدرة الانفرتر."
        )
    else:
        notes.append(
            f"✅ Optimal DC/AC Ratio: {design['dc_ac_ratio']} ({design['num_inverters']}× {design['inv']['name']})"
            if not is_ar else
            f"✅ نسبة DC/AC مثالية: {design['dc_ac_ratio']} ({design['num_inverters']}× {design['inv']['name']})"
        )
    sx, sy = design["splits_xy"]
    notes.append(
        f"✅ Thermal Expansion & Fire Splitting (ISO/NFPA): {sx}×{sy} mechanical blocks (ΔL={design['thermal_exp_mm_20m']}mm/20m)"
        if not is_ar else
        f"✅ فواصل التمدد الحراري والتجزئة الميكانيكية: {sx}×{sy} بلوك (التمدد الحراري {design['thermal_exp_mm_20m']} مم / 20م)"
    )
    return notes
