import html
import io
import ezdxf


def build_sld_svg(project_name: str, cfg: dict, design: dict) -> str:
    """يولّد مخطط الخط الأحادي الهندسي (SLD) بصيغة SVG عالية الوضوح وفق IEC 62548 و SBC 401."""
    el = design["electrical"]
    p_name = html.escape(design["panel"]["name"])
    inv_name = html.escape(design["inv"]["name"])
    proj_safe = html.escape(project_name)
    has_batt = el["battery_kwh"] > 0

    batt_svg = ""
    if has_batt:
        batt_svg = f"""
        <line x1="520" y1="215" x2="520" y2="270" stroke="#0f766e" stroke-width="2.5"/>
        <rect x="445" y="270" width="150" height="68" rx="6" fill="#f0fdfa" stroke="#0f766e" stroke-width="2"/>
        <text x="520" y="292" font-size="11" font-weight="bold" fill="#0f766e" text-anchor="middle">LiFePO4 HV BESS</text>
        <text x="520" y="309" font-size="10" fill="#1e293b" text-anchor="middle">{el['battery_kwh']} kWh + BMS</text>
        <text x="520" y="325" font-size="9" fill="#475569" text-anchor="middle">DC Breaker + Fuse</text>
        """

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1060 390" style="width:100%;height:auto;background:#ffffff;border:1px solid #cbd5e1;border-radius:8px;font-family:Tahoma,Arial,sans-serif;">
      <rect x="0" y="0" width="1060" height="44" fill="#1e3a5f"/>
      <text x="20" y="27" font-size="14" font-weight="bold" fill="#ffffff">SINGLE LINE DIAGRAM (SLD) — {proj_safe} | {design['actual_dc_kwp']} kWp ({design['system_type'].upper()})</text>
      <text x="1040" y="27" font-size="11" fill="#facc15" text-anchor="end">IEC 62548 / IEC 60364 / SBC 401</text>

      <!-- 1. PV ARRAY BLOCK -->
      <rect x="20" y="85" width="210" height="130" rx="6" fill="#eff6ff" stroke="#1d4ed8" stroke-width="2"/>
      <text x="125" y="108" font-size="12" font-weight="bold" fill="#1e3a8a" text-anchor="middle">PV GENERATOR ARRAY</text>
      <text x="125" y="128" font-size="10" fill="#0f172a" text-anchor="middle">{design['total_panels']} × {p_name}</text>
      <text x="125" y="146" font-size="10" font-weight="bold" fill="#1d4ed8" text-anchor="middle">{el['num_strings']} Strings × {el['panels_per_string']} Modules</text>
      <text x="125" y="164" font-size="10" fill="#334155" text-anchor="middle">Vmp: {el['v_str_vmp']}V | Imp: {el['i_str_imp']}A/str</text>
      <text x="125" y="182" font-size="10" fill="#dc2626" text-anchor="middle">Cold Voc: {el['v_str_voc_cold']}V ≤ {design['inv']['max_dc_v']}V</text>
      <text x="125" y="200" font-size="9.5" fill="#475569" text-anchor="middle">Tilt: {design['tilt_deg']}° | DC: {design['actual_dc_kwp']} kWp</text>

      <!-- DC CABLE LINE -->
      <line x1="230" y1="150" x2="290" y2="150" stroke="#dc2626" stroke-width="3"/>
      <text x="260" y="138" font-size="9" font-weight="bold" fill="#dc2626" text-anchor="middle">{el['dc_cable_mm2']}mm² XLPE</text>
      <text x="260" y="166" font-size="8.5" fill="#475569" text-anchor="middle">ΔV={el['dc_vdrop_pct']}%</text>

      <!-- 2. DC PROTECTION & COMBINER -->
      <rect x="290" y="95" width="135" height="110" rx="6" fill="#fef2f2" stroke="#dc2626" stroke-width="2"/>
      <text x="357" y="116" font-size="11" font-weight="bold" fill="#991b1b" text-anchor="middle">DC PROTECTION</text>
      <text x="357" y="136" font-size="9.5" fill="#1e293b" text-anchor="middle">{el['num_strings']*2}× {el['dc_fuse_a']}A gPV Fuses</text>
      <text x="357" y="154" font-size="9.5" fill="#1e293b" text-anchor="middle">DC Isolator 1000V</text>
      <text x="357" y="172" font-size="9.5" fill="#b91c1c" text-anchor="middle">DC SPD Type II</text>
      <text x="357" y="190" font-size="9" fill="#475569" text-anchor="middle">({design['inv']['max_dc_v']}V / 40kA)</text>

      <!-- LINE TO INVERTER -->
      <line x1="425" y1="150" x2="455" y2="150" stroke="#dc2626" stroke-width="3"/>

      <!-- 3. INVERTER BLOCK -->
      <rect x="455" y="85" width="175" height="130" rx="6" fill="#f0fdf4" stroke="#15803d" stroke-width="2.2"/>
      <text x="542" y="108" font-size="12" font-weight="bold" fill="#166534" text-anchor="middle">INVERTER UNIT(S)</text>
      <text x="542" y="128" font-size="9.5" fill="#0f172a" text-anchor="middle">{design['num_inverters']} × {inv_name[:26]}</text>
      <text x="542" y="147" font-size="10.5" font-weight="bold" fill="#15803d" text-anchor="middle">AC Rated: {el['total_ac_kw']} kW (3Φ 400V)</text>
      <text x="542" y="166" font-size="10" fill="#334155" text-anchor="middle">DC/AC Ratio: {design['dc_ac_ratio']}</text>
      <text x="542" y="184" font-size="10" fill="#334155" text-anchor="middle">Total MPPTs: {el['mppt_total']}</text>
      <text x="542" y="202" font-size="9.5" fill="#475569" text-anchor="middle">I_ac = {el['ac_current_a']} A</text>
      {batt_svg}

      <!-- AC CABLE LINE -->
      <line x1="630" y1="150" x2="725" y2="150" stroke="#0f172a" stroke-width="3.2"/>
      <text x="677" y="136" font-size="8.8" font-weight="bold" fill="#0f172a" text-anchor="middle">{el['ac_cable_spec']}</text>
      <text x="677" y="166" font-size="8.8" fill="#475569" text-anchor="middle">L={el['ac_run_m']}m | ΔV={el['ac_vdrop_pct']}%</text>

      <!-- 4. AC SWITCHGEAR / DB -->
      <rect x="725" y="95" width="150" height="110" rx="6" fill="#fffbeb" stroke="#d97706" stroke-width="2"/>
      <text x="800" y="116" font-size="11" font-weight="bold" fill="#92400e" text-anchor="middle">AC COMBINER / MDB</text>
      <text x="800" y="136" font-size="10" font-weight="bold" fill="#0f172a" text-anchor="middle">MCCB: {el['ac_mccb_a']}A (4P)</text>
      <text x="800" y="154" font-size="9.5" fill="#1e293b" text-anchor="middle">AC SPD Type I+II</text>
      <text x="800" y="172" font-size="9.5" fill="#1e293b" text-anchor="middle">Derating: {el['derating_factor']}</text>
      <text x="800" y="190" font-size="9" fill="#475569" text-anchor="middle">3-Phase + N + PE</text>

      <!-- LINE TO GRID / LOAD -->
      <line x1="875" y1="150" x2="915" y2="150" stroke="#0f172a" stroke-width="3.2"/>

      <!-- 5. GRID / FACILITY MDP -->
      <rect x="915" y="100" width="125" height="100" rx="6" fill="#f1f5f9" stroke="#334155" stroke-width="2"/>
      <text x="977" y="126" font-size="11" font-weight="bold" fill="#0f172a" text-anchor="middle">MAIN MDP / GRID</text>
      <text x="977" y="148" font-size="10" fill="#334155" text-anchor="middle">400V / 230V</text>
      <text x="977" y="166" font-size="9.5" fill="#334155" text-anchor="middle">Bi-Dir. Meter</text>
      <text x="977" y="184" font-size="9" fill="#15803d" text-anchor="middle">SEC / SBC 401</text>

      <!-- EARTHING BUSBAR -->
      <line x1="125" y1="215" x2="125" y2="352" stroke="#16a34a" stroke-width="2" stroke-dasharray="5,3"/>
      <line x1="357" y1="205" x2="357" y2="352" stroke="#16a34a" stroke-width="2" stroke-dasharray="5,3"/>
      <line x1="800" y1="205" x2="800" y2="352" stroke="#16a34a" stroke-width="2" stroke-dasharray="5,3"/>
      <line x1="80" y1="352" x2="960" y2="352" stroke="#16a34a" stroke-width="3"/>
      <text x="520" y="374" font-size="10.5" font-weight="bold" fill="#15803d" text-anchor="middle">PROTECTIVE EARTHING BUSBAR: {html.escape(el['earthing_spec'])}</text>
    </svg>"""


def build_sld_dxf_bytes(project_name: str, cfg: dict, design: dict) -> bytes:
    """يصدّر مخطط الخط الأحادي (SLD) كملف AutoCAD (.DXF) جاهز للتعديل والطباعة."""
    el = design["electrical"]
    doc = ezdxf.new("R2010")
    msp = doc.modelspace()
    for lname, col in [
        ("01_SLD_FRAME", 7), ("02_DC_CIRCUIT", 1), ("03_AC_CIRCUIT", 5),
        ("04_EQUIPMENT", 3), ("05_EARTHING", 3), ("06_TEXT", 2),
    ]:
        doc.layers.add(lname, color=col)

    msp.add_lwpolyline([(0, 0), (120, 0), (120, 50), (0, 50)], close=True, dxfattribs={"layer": "01_SLD_FRAME"})
    msp.add_text(f"SINGLE LINE DIAGRAM (SLD) - {project_name} ({design['actual_dc_kwp']} kWp)", height=1.8, dxfattribs={"layer": "06_TEXT"}).set_placement((3, 46))

    boxes = [
        (4, 22, 24, 16, f"PV ARRAY\n{design['total_panels']}x {design['panel']['power_w']}W\n{el['num_strings']} Str x {el['panels_per_string']}\nCold Voc={el['v_str_voc_cold']}V"),
        (35, 24, 18, 12, f"DC PROT.\n{el['dc_fuse_a']}A Fuses\nDC SPD II\n{el['dc_cable_mm2']}mm2 XLPE"),
        (60, 22, 22, 16, f"INVERTER(S)\n{design['num_inverters']}x {design['inv']['power_kw']}kW\nAC={el['total_ac_kw']}kW\nIac={el['ac_current_a']}A"),
        (90, 24, 24, 12, f"AC MDB / GRID\nMCCB {el['ac_mccb_a']}A\n{el['ac_cable_spec']}\nVdrop={el['ac_vdrop_pct']}%"),
    ]
    for x, y, w, h, txt in boxes:
        msp.add_lwpolyline([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], close=True, dxfattribs={"layer": "04_EQUIPMENT"})
        for idx, line in enumerate(txt.split("\n")):
            msp.add_text(line, height=1.1, dxfattribs={"layer": "06_TEXT"}).set_placement((x + 1.0, y + h - 3.0 - idx * 2.8))

    msp.add_line((28, 30), (35, 30), dxfattribs={"layer": "02_DC_CIRCUIT"})
    msp.add_line((53, 30), (60, 30), dxfattribs={"layer": "02_DC_CIRCUIT"})
    msp.add_line((82, 30), (90, 30), dxfattribs={"layer": "03_AC_CIRCUIT"})
    msp.add_line((10, 8), (110, 8), dxfattribs={"layer": "05_EARTHING"})
    msp.add_text(f"EARTHING: {el['earthing_spec']}", height=1.0, dxfattribs={"layer": "05_EARTHING"}).set_placement((12, 4.5))

    stream = io.StringIO()
    doc.write(stream)
    return stream.getvalue().encode("utf-8")
