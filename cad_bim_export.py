import io
import math
import uuid
import ezdxf
import openpyxl
from openpyxl.styles import Font, PatternFill


SVG_DETAILS = {
    "s5_clamp": "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 220 120'><rect width='220' height='120' fill='#f8fafc'/><path d='M10,100 L85,100 L85,55 L95,55 L95,100 L210,100' fill='none' stroke='#475569' stroke-width='4'/><rect x='74' y='44' width='32' height='36' rx='3' fill='#94a3b8' stroke='#1e293b' stroke-width='2'/><rect x='106' y='56' width='22' height='8' fill='#ef4444'/><rect x='65' y='28' width='80' height='16' fill='#cbd5e1' stroke='#0f172a' stroke-width='2'/><text x='110' y='18' font-family='Tahoma' font-size='10' font-weight='bold' text-anchor='middle' fill='#0f172a'>Alu Rail 40x45 + S-5! Standing Seam Clamp</text><text x='110' y='115' font-family='Tahoma' font-size='9' text-anchor='middle' fill='#dc2626'>Non-Penetrating (18 Nm) | Zero Concrete</text></svg>",
    "tracker_drive": "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 220 120'><rect width='220' height='120' fill='#f8fafc'/><rect x='96' y='62' width='28' height='50' fill='#475569'/><circle cx='110' cy='54' r='18' fill='#f59e0b' stroke='#0f172a' stroke-width='2.5'/><rect x='25' y='48' width='170' height='10' fill='#94a3b8' stroke='#1e293b' stroke-width='1.5'/><line x1='35' y1='42' x2='185' y2='22' stroke='#0f2b5c' stroke-width='7'/><text x='110' y='14' font-family='Tahoma' font-size='10' font-weight='bold' text-anchor='middle' fill='#0f172a'>24V Slew Drive + Torque Tube 120x120</text><text x='110' y='116' font-family='Tahoma' font-size='9' text-anchor='middle' fill='#dc2626'>±55° Backtracking | Auto Wind-Stow at 65 km/h</text></svg>",
    "alu_rail": "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 220 120'><rect width='220' height='120' fill='#f8fafc'/><rect x='75' y='25' width='70' height='70' fill='#cbd5e1' stroke='#0f172a' stroke-width='3'/><rect x='95' y='25' width='30' height='16' fill='#f8fafc' stroke='#0f172a' stroke-width='2'/><rect x='88' y='50' width='44' height='22' fill='#f8fafc' stroke='#0f172a' stroke-width='2'/><text x='110' y='15' font-family='Tahoma' font-size='10' font-weight='bold' text-anchor='middle' fill='#0f172a'>Structural Purlin / PV Rail Profile</text><text x='110' y='114' font-family='Tahoma' font-size='9' text-anchor='middle' fill='#dc2626'>Thermal Expansion Joints Verified</text></svg>",
    "mid_clamp": "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 220 120'><rect width='220' height='120' fill='#f8fafc'/><rect x='15' y='55' width='82' height='16' fill='#0f2b5c'/><rect x='123' y='55' width='82' height='16' fill='#0f2b5c'/><path d='M85,43 L135,43 L135,55 L117,55 L117,86 L103,86 L103,55 L85,55 Z' fill='#94a3b8' stroke='#0f172a' stroke-width='2'/><rect x='107' y='24' width='6' height='74' fill='#ef4444'/><rect x='40' y='71' width='140' height='22' fill='#cbd5e1' stroke='#334155' stroke-width='2'/><text x='110' y='15' font-family='Tahoma' font-size='10' font-weight='bold' text-anchor='middle' fill='#0f172a'>Mid Clamp (U-Shape) + M8 SS A4-70</text><text x='110' y='112' font-family='Tahoma' font-size='9' text-anchor='middle' fill='#dc2626'>Gap: 20mm | Torque: 14 Nm | Grounding Pin</text></svg>",
    "ballast": "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 220 120'><rect width='220' height='120' fill='#f8fafc'/><line x1='10' y1='102' x2='210' y2='102' stroke='#334155' stroke-width='3'/><rect x='30' y='94' width='160' height='8' fill='#18181b'/><rect x='40' y='66' width='140' height='28' fill='#9ca3af' stroke='#374151' stroke-width='2'/><polygon points='45,66 175,66 175,26' fill='none' stroke='#2563eb' stroke-width='3'/><line x1='40' y1='66' x2='180' y2='22' stroke='#0f2b5c' stroke-width='6'/><text x='110' y='15' font-family='Tahoma' font-size='10' font-weight='bold' text-anchor='middle' fill='#0f172a'>Precast Ballast Block + 10mm EPDM Mat</text><text x='110' y='116' font-family='Tahoma' font-size='9' text-anchor='middle' fill='#dc2626'>Zero Roof Drilling | ASCE 7-22 Verified</text></svg>",
    "pedestal": "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 220 120'><rect width='220' height='120' fill='#f8fafc'/><line x1='10' y1='75' x2='210' y2='75' stroke='#92400e' stroke-width='2' stroke-dasharray='5,3'/><rect x='55' y='52' width='110' height='58' fill='#9ca3af' stroke='#374151' stroke-width='2'/><rect x='75' y='44' width='70' height='8' fill='#475569'/><rect x='98' y='12' width='24' height='32' fill='#94a3b8' stroke='#1e293b' stroke-width='2'/><line x1='84' y1='40' x2='84' y2='96' stroke='#ef4444' stroke-width='3'/><line x1='136' y1='40' x2='136' y2='96' stroke='#ef4444' stroke-width='3'/><text x='110' y='118' font-family='Tahoma' font-size='9' font-weight='bold' text-anchor='middle' fill='#0f172a'>ACI 318 RC Pedestal + Base Plate + 4x Anchors</text></svg>",
    "ibeam": "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 220 120'><rect width='220' height='120' fill='#f8fafc'/><path d='M70,22 L150,22 L150,34 L117,34 L117,86 L150,86 L150,98 L70,98 L70,86 L103,86 L103,34 L70,34 Z' fill='#94a3b8' stroke='#0f172a' stroke-width='2.5'/><text x='110' y='14' font-family='Tahoma' font-size='10' font-weight='bold' text-anchor='middle' fill='#0f172a'>Structural Steel Profile (HDG / Magnelis)</text><text x='110' y='114' font-family='Tahoma' font-size='9' text-anchor='middle' fill='#dc2626'>ISO 9223 Corrosion Rated | Bolted Joints</text></svg>",
    "panel": "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 220 120'><rect width='220' height='120' fill='#f8fafc'/><rect x='30' y='20' width='160' height='74' rx='3' fill='#0f2b5c' stroke='#38bdf8' stroke-width='2.5'/><line x1='30' y1='45' x2='190' y2='45' stroke='#38bdf8' stroke-width='0.7'/><line x1='30' y1='70' x2='190' y2='70' stroke='#38bdf8' stroke-width='0.7'/><line x1='70' y1='20' x2='70' y2='94' stroke='#38bdf8' stroke-width='0.7'/><line x1='110' y1='20' x2='110' y2='94' stroke='#38bdf8' stroke-width='0.7'/><line x1='150' y1='20' x2='150' y2='94' stroke='#38bdf8' stroke-width='0.7'/><text x='110' y='13' font-family='Tahoma' font-size='10' font-weight='bold' text-anchor='middle' fill='#0f172a'>High-Efficiency PV Module (IEC 61215)</text><text x='110' y='112' font-family='Tahoma' font-size='9' text-anchor='middle' fill='#0f172a'>Optimal Clamping Zone: 1/4 L</text></svg>",
    "walkway": "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 220 120'><rect width='220' height='120' fill='#f8fafc'/><rect x='25' y='35' width='170' height='45' fill='#facc15' stroke='#a16207' stroke-width='2.5'/><path d='M45,35 L45,80 M75,35 L75,80 M105,35 L105,80 M135,35 L135,80 M165,35 L165,80 M25,50 L195,50 M25,65 L195,65' stroke='#854d0e' stroke-width='1.2'/><text x='110' y='22' font-family='Tahoma' font-size='10' font-weight='bold' text-anchor='middle' fill='#0f172a'>Anti-Slip FRP Maintenance Walkway</text><text x='110' y='102' font-family='Tahoma' font-size='9' text-anchor='middle' fill='#a16207'>UV-Resistant Fiberglass | 30mm Thick</text></svg>",
    "inverter_room": "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 220 120'><rect width='220' height='120' fill='#f8fafc'/><rect x='25' y='26' width='170' height='72' rx='4' fill='#cbd5e1' stroke='#1e293b' stroke-width='2.5'/><rect x='38' y='40' width='42' height='46' fill='#2563eb' rx='2'/><rect x='90' y='40' width='42' height='46' fill='#0f172a' rx='2'/><rect x='142' y='40' width='40' height='46' fill='#16a34a' rx='2'/><text x='59' y='66' font-family='Tahoma' font-size='9' fill='#fff' text-anchor='middle'>INV</text><text x='111' y='66' font-family='Tahoma' font-size='9' fill='#fff' text-anchor='middle'>BESS</text><text x='162' y='66' font-family='Tahoma' font-size='9' fill='#fff' text-anchor='middle'>AC DB</text><text x='110' y='16' font-family='Tahoma' font-size='10' font-weight='bold' text-anchor='middle' fill='#0f172a'>Inverter, LiFePO4 BESS & AC Switchgear Cabin</text><text x='110' y='113' font-family='Tahoma' font-size='9' text-anchor='middle' fill='#dc2626'>IP65 / HVAC Cooled | Earthing Grid <2 Ohm</text></svg>",
}


def build_dxf_bytes(project_name: str, cfg: dict, design: dict, poly_xy=None) -> bytes:
    doc = ezdxf.new("R2010")
    msp = doc.modelspace()
    for lname, col in [
        ("01_SITE_BOUNDARY", 3), ("02_SOLAR_PANELS", 5), ("03_FOUNDATIONS_CLAMPS", 1),
        ("04_RAILS_TRACKER_TUBE", 7), ("05_ANNOTATIONS", 2), ("06_WALKWAYS_FRP", 4), ("07_INVERTER_ROOM", 6),
    ]:
        doc.layers.add(lname, color=col)

    land_l, land_w = float(cfg["land_l"]), float(cfg["land_w"])
    if poly_xy and len(poly_xy) >= 3:
        msp.add_lwpolyline(poly_xy, close=True, dxfattribs={"layer": "01_SITE_BOUNDARY"})
    else:
        msp.add_lwpolyline([(0, 0), (land_l, 0), (land_l, land_w), (0, land_w)], close=True, dxfattribs={"layer": "01_SITE_BOUNDARY"})

    pw_m = design["panel"]["wid_m"]
    ph_m = design["p_h_proj"]
    for p in design["panels_geom"]:
        x0, y0 = p["x"], p["y"]
        msp.add_lwpolyline([(x0, y0), (x0 + pw_m, y0), (x0 + pw_m, y0 + ph_m), (x0, y0 + ph_m)], close=True, dxfattribs={"layer": "02_SOLAR_PANELS"})

    for rl in design["rails_geom"]:
        if design["is_tracker"]:
            msp.add_line((rl["x1"], rl["y_mid"]), (rl["x2"], rl["y_mid"]), dxfattribs={"layer": "04_RAILS_TRACKER_TUBE"})
        else:
            msp.add_line((rl["x1"], rl["y_front"]), (rl["x2"], rl["y_front"]), dxfattribs={"layer": "04_RAILS_TRACKER_TUBE"})
            msp.add_line((rl["x1"], rl["y_rear"]), (rl["x2"], rl["y_rear"]), dxfattribs={"layer": "04_RAILS_TRACKER_TUBE"})

    for w in design["walkways_geom"]:
        msp.add_lwpolyline([(w["x"], w["y"]), (w["x"] + w["l"], w["y"]), (w["x"] + w["l"], w["y"] + w["w"]), (w["x"], w["y"] + w["w"])], close=True, dxfattribs={"layer": "06_WALKWAYS_FRP"})

    ped = design["pedestal_dim"]
    fw = ped[0] if ped[0] > 0 else 0.16
    fl = ped[1] if ped[1] > 0 else 0.16
    for col in design["columns_geom"]:
        ys = [col["y_mid"]] if (design["site_type"] == "carport" or design["is_tracker"]) else [col["y_front"], col["y_rear"]]
        for cy in ys:
            cx = col["x"]
            msp.add_lwpolyline([(cx - fw / 2, cy - fl / 2), (cx + fw / 2, cy - fl / 2), (cx + fw / 2, cy + fl / 2), (cx - fw / 2, cy + fl / 2)], close=True, dxfattribs={"layer": "03_FOUNDATIONS_CLAMPS"})

    # غرفة الانفرتر والمحولات
    rx0, ry0 = land_l + 2.0, 1.0
    msp.add_lwpolyline([(rx0, ry0), (rx0 + 4.0, ry0), (rx0 + 4.0, ry0 + 2.6), (rx0, ry0 + 2.6)], close=True, dxfattribs={"layer": "07_INVERTER_ROOM"})
    msp.add_text("INVERTER & BESS CABIN", height=0.35, dxfattribs={"layer": "07_INVERTER_ROOM"}).set_placement((rx0 + 0.15, ry0 + 1.1))

    p_name = design["panel"]["name"]
    st_up = design["site_type"].upper()
    mm_up = design["mounting_mode"].upper()
    msp.add_text(f"PROJECT: {project_name} | {st_up} | {mm_up} | {design['actual_dc_kwp']} kWp ({design['total_panels']}x {p_name})", height=0.55, dxfattribs={"layer": "05_ANNOTATIONS"}).set_placement((0, -2.0))
    msp.add_text(f"COORDS: {cfg['lat']}, {cfg['lon']} | {design['code_summary']}", height=0.40, dxfattribs={"layer": "05_ANNOTATIONS"}).set_placement((0, -3.2))

    stream = io.StringIO()
    doc.write(stream)
    return stream.getvalue().encode("utf-8")


def build_ifc_bytes(project_name: str, cfg: dict, design: dict) -> bytes:
    """توليد ملف Revit BIM (IFC4 ISO-10303-21) نظيف تماماً بدون أي علامات هروب داخل f-string."""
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

    lat, lon = float(cfg["lat"]), float(cfg["lon"])
    bldg_h = float(cfg.get("bldg_h", 0.0))
    site_type = design["site_type"]
    tilt_rad = design["tilt_rad"]
    front_h, rear_h = design["front_h"], design["rear_h"]
    ped = design["pedestal_dim"]
    t_sloped = design["table_sloped_len"]

    p_org = add("IFCORGANIZATION($,'Amr Mohammed Solar AI Platform v5',$,$,$)")
    p_per = add("IFCPERSON($,'Mohammed','Amr',$,$,$,$,$)")
    p_po = add(f"IFCPERSONANDORGANIZATION({p_per},{p_org},$)")
    p_app = add(f"IFCAPPLICATION({p_org},'5.0','SolarAI','SolarAI')")
    oh = add(f"IFCOWNERHISTORY({p_po},{p_app},$,.ADDED.,$,$,$,0)")
    u_len = add("IFCSIUNIT(*,.LENGTHUNIT.,$,.METRE.)")
    u_area = add("IFCSIUNIT(*,.AREAUNIT.,$,.SQUARE_METRE.)")
    u_ass = add(f"IFCUNITASSIGNMENT(({u_len},{u_area}))")

    pt0 = add("IFCCARTESIANPOINT((0.,0.,0.))")
    dz = add("IFCDIRECTION((0.,0.,1.))")
    dx = add("IFCDIRECTION((1.,0.,0.))")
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

    for rl in design["rails_geom"]:
        rlen = max(0.5, rl["x2"] - rl["x1"])
        rxm = (rl["x1"] + rl["x2"]) / 2.0
        r_idx = rl["row"]
        if design["is_tracker"]:
            add_box("IFCBEAM", "BEAM", f"TorqueTube_R{r_idx}", rxm, rl["y_mid"], (front_h + rear_h) / 2.0, rlen, 0.12, 0.12)
        else:
            add_box("IFCBEAM", "BEAM", f"PV_Rail_F_R{r_idx}", rxm, rl["y_front"], front_h + 0.03, rlen, 0.045, 0.045)
            add_box("IFCBEAM", "BEAM", f"PV_Rail_R_R{r_idx}", rxm, rl["y_rear"], rear_h + 0.03, rlen, 0.045, 0.045)

    for i, c in enumerate(design["columns_geom"], 1):
        cx = c["x"]
        if site_type == "metal_hangar":
            add_box("IFCPLATE", "SHEET", f"S5_Clamp_F_{i}", cx, c["y_front"], 0.0, 0.08, 0.08, 0.07)
            add_box("IFCPLATE", "SHEET", f"S5_Clamp_R_{i}", cx, c["y_rear"], 0.0, 0.08, 0.08, 0.07)
        elif site_type == "carport" or design["is_tracker"]:
            add_box("IFCFOOTING", "PAD_FOOTING", f"Footing_{i}", cx, c["y_mid"], -ped[2], ped[0], ped[1], ped[2])
            col_w = 0.22 if site_type == "carport" else 0.16
            add_box("IFCCOLUMN", "COLUMN", f"Post_{i}", cx, c["y_mid"], 0.0, col_w, col_w, (front_h + rear_h) / 2.0)
            add_box("IFCBEAM", "BEAM", f"Rafter_{i}", cx, c["y_mid"], (front_h + rear_h) / 2.0, 0.14, t_sloped, 0.16, tilt=True)
        else:
            if ped[0] > 0:
                z0 = 0.0 if design["is_roof"] else -ped[2] * 0.65
                add_box("IFCFOOTING", "PAD_FOOTING", f"Found_F_{i}", cx, c["y_front"], z0, ped[0], ped[1], ped[2])
                add_box("IFCFOOTING", "PAD_FOOTING", f"Found_R_{i}", cx, c["y_rear"], z0, ped[0], ped[1], ped[2])
            add_box("IFCCOLUMN", "COLUMN", f"Col_F_{i}", cx, c["y_front"], 0.0, 0.12, 0.12, front_h)
            add_box("IFCCOLUMN", "COLUMN", f"Col_R_{i}", cx, c["y_rear"], 0.0, 0.12, 0.12, rear_h)
            add_box("IFCBEAM", "BEAM", f"Rafter_{i}", cx, c["y_mid"], (front_h + rear_h) / 2.0, 0.10, t_sloped, 0.12, tilt=True)

    pw, pl, ph = design["panel"]["wid_m"], design["panel"]["len_m"], design["p_h_proj"]
    for p in design["panels_geom"]:
        px, py = p["x"] + pw / 2.0, p["y"] + ph / 2.0
        pz = front_h + (py - p["y_row"]) * math.tan(tilt_rad) + 0.08
        pid_val = p["id"]
        add_box("IFCPLATE", "SHEET", f"PV_{pid_val}", px, py, pz, pw - 0.02, pl - 0.02, 0.035, tilt=True)

    if elems:
        elems_str = ",".join(elems)
        add(f"IFCRELCONTAINEDINSPATIALSTRUCTURE('{ifc_guid()}',{oh},'PV',$,({elems_str}),{storey})")

    hdr = (
        "ISO-10303-21;\nHEADER;\nFILE_DESCRIPTION(('ViewDefinition [CoordinationView]'),'2;1');\n"
        f"FILE_NAME('{project_name}.ifc','2026-12-28T00:00:00',('Amr Mohammed'),('Solar AI Platform'),'IFC4','SolarAI','');\n"
        "FILE_SCHEMA(('IFC4'));\nENDSEC;\nDATA;\n"
    )
    return (hdr + "\n".join(lines) + "\nENDSEC;\nEND-ISO-10303-21;\n").encode("utf-8")


def build_excel_bytes(project_name: str, cfg: dict, design: dict, climate: dict, lang: str = "en") -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Engineering_BOQ"
    is_ar = lang == "ar"
    if is_ar:
        ws.views.sheetView[0].rightToLeft = True
    hf, sf = PatternFill("solid", start_color="1E3A5F"), PatternFill("solid", start_color="E8F1F8")
    wb_f, bf = Font(color="FFFFFF", bold=True, size=11), Font(bold=True, size=11)

    title_txt = "التقرير الهندسي وجدول الكميات — م. عمرو محمد" if is_ar else "SOLAR PV ENGINEERING & BOQ REPORT — AMR MOHAMMED"
    ws.append([title_txt])
    ws["A1"].font, ws["A1"].fill = wb_f, hf
    ws.merge_cells("A1:F1")

    ws.append(["Project", project_name, "Coordinates", f"{cfg['lat']}, {cfg['lon']}"])
    ws.append(["Site / Mounting", f"{design['site_type']} / {design['mounting_mode']}", "Metal (ISO 9223)", design["metal"]["name_en"]])
    ws.append(["Installed DC", f"{design['actual_dc_kwp']} kWp ({design['total_panels']} pcs)", "Est. Annual Yield", f"{design['annual_yield_kwh']:,.0f} kWh/yr"])
    ws.append(["Code Summary", design["code_summary"], "Climate", f"PSH={climate['psh']} ({climate['source']})"])
    ws.append([])

    cols = ["البند", "المواصفات الفنية", "الوحدة", "الكمية", f"سعر الوحدة ({design['currency']})", f"الإجمالي ({design['currency']})"] if is_ar else ["Item", "Technical Specification", "Unit", "Qty", f"Unit Price ({design['currency']})", f"Total ({design['currency']})"]
    ws.append(cols)
    hr = ws.max_row
    for ci in range(1, 7):
        ws.cell(hr, ci).fill, ws.cell(hr, ci).font = hf, wb_f
    for r in design["boq_rows"]:
        ws.append([r[0], r[1], r[2], r[3], r[4], round(r[3] * r[4], 2)])
    ws.append(["الإجمالي التقديري" if is_ar else "ESTIMATED TURNKEY TOTAL", "", "", "", design["currency"], design["grand_total"]])
    tr = ws.max_row
    for ci in range(1, 7):
        ws.cell(tr, ci).fill, ws.cell(tr, ci).font = sf, bf
    for cl, w in zip(["A", "B", "C", "D", "E", "F"], [30, 56, 10, 12, 16, 18]):
        ws.column_dimensions[cl].width = w

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
