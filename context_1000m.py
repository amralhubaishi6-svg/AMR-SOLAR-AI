import base64
import collections
import io
import math
import re
import requests
from PIL import Image, ImageFilter
import streamlit as st


def parse_coords_text(text: str):
    if not text:
        return None
    s = text.strip()
    dms_pat = r"(\d+(?:\.\d+)?)\s*[°d]\s*(\d+(?:\.\d+)?)\s*['′m]\s*(\d+(?:\.\d+)?)\s*[\"″s]?\s*([NSEWnsew])"
    matches = re.findall(dms_pat, s)
    if len(matches) >= 2:
        vals = {}
        for d, m, sec, hemi in matches[:2]:
            dec = float(d) + float(m) / 60.0 + float(sec) / 3600.0
            if hemi.upper() in ("S", "W"):
                dec = -dec
            vals["lat" if hemi.upper() in ("N", "S") else "lon"] = round(dec, 6)
        if "lat" in vals and "lon" in vals:
            return vals["lat"], vals["lon"]
    nums = re.findall(r"[-+]?\d+\.\d+", s)
    if len(nums) >= 2:
        la, lo = float(nums[0]), float(nums[1])
        if -90 <= la <= 90 and -180 <= lo <= 180:
            return round(la, 6), round(lo, 6)
    return None


@st.cache_data(ttl=86400)
def fetch_nasa_climate(lat_r: float, lon_r: float) -> dict:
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
        return {"psh": psh, "t_min": t_min, "t_max": t_max, "ws_avg": ws_avg, "ws_peak": ws_peak, "source": "NASA POWER Live"}
    except Exception:
        return {"psh": 5.95, "t_min": 13.0, "t_max": 45.0, "ws_avg": 4.2, "ws_peak": 12.0, "source": "Regional Default"}


def _fetch_tile_grid(lat_r: float, lon_r: float, zoom: int, grid_r: int = 1):
    n = 2.0 ** zoom
    lat_rad = math.radians(lat_r)
    tx_f = (lon_r + 180.0) / 360.0 * n
    ty_f = (1.0 - math.asinh(math.tan(lat_rad)) / math.pi) / 2.0 * n
    tx0, ty0 = int(tx_f), int(ty_f)
    m_per_px = 156543.03392 * math.cos(lat_rad) / n
    dim = (2 * grid_r + 1) * 256
    canvas = Image.new("RGB", (dim, dim), (112, 106, 96))
    headers = {"User-Agent": "Mozilla/5.0 SolarEngineeringPlatform/5.0"}
    ok = 0
    for dx in range(-grid_r, grid_r + 1):
        for dy in range(-grid_r, grid_r + 1):
            for u in (
                f"https://mt1.google.com/vt/lyrs=s&x={tx0 + dx}&y={ty0 + dy}&z={zoom}",
                f"https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{zoom}/{ty0 + dy}/{tx0 + dx}",
            ):
                try:
                    resp = requests.get(u, headers=headers, timeout=6)
                    if resp.status_code == 200 and len(resp.content) > 1000:
                        canvas.paste(Image.open(io.BytesIO(resp.content)).convert("RGB"), ((dx + grid_r) * 256, (dy + grid_r) * 256))
                        ok += 1
                        break
                except Exception:
                    continue
    if ok == 0:
        return None, m_per_px
    cx = int((tx_f - tx0 + grid_r) * 256)
    cy = int((ty_f - ty0 + grid_r) * 256)
    half = 256
    x1, y1 = max(0, min(dim - 512, cx - half)), max(0, min(dim - 512, cy - half))
    return canvas.crop((x1, y1, x1 + 512, y1 + 512)), m_per_px


@st.cache_data(ttl=86400)
def fetch_dual_satellite(lat_r: float, lon_r: float, land_l_r: float, land_w_r: float, rot_deg_r: float):
    """
    يجلب طبقتين من صور الأقمار الصناعية الحقيقية:
    1) طبقة عالية الدقة للموقع المباشر (Zoom 18–19)
    2) طبقة محيطية واسعة تغطي 2000م × 2000م (1000م من كل اتجاه حول الموقع)
    """
    max_dim = max(land_l_r, land_w_r, 45.0)
    z_near = 19 if max_dim <= 95 else (18 if max_dim <= 195 else 17)
    near_img, m_near = _fetch_tile_grid(lat_r, lon_r, z_near, grid_r=1)
    wide_img, m_wide = _fetch_tile_grid(lat_r, lon_r, 15, grid_r=1)

    def to_b64(img_obj, q=86):
        if img_obj is None:
            return "", b""
        buf = io.BytesIO()
        img_obj.save(buf, format="JPEG", quality=q)
        raw = buf.getvalue()
        return "data:image/jpeg;base64," + base64.b64encode(raw).decode("ascii"), raw

    near_b64, near_bytes = to_b64(near_img, 88)
    wide_b64, _ = to_b64(wide_img, 80)

    roof_b64 = ""
    if near_img is not None:
        rotated = near_img.rotate(-rot_deg_r, resample=Image.BICUBIC, expand=False)
        rw_px = max(32, min(512, int(round(land_l_r / m_near))))
        rh_px = max(32, min(512, int(round(land_w_r / m_near))))
        rx1, ry1 = max(0, 256 - rw_px // 2), max(0, 256 - rh_px // 2)
        roof_crop = rotated.crop((rx1, ry1, rx1 + rw_px, ry1 + rh_px))
        roof_b64, _ = to_b64(roof_crop, 88)

    return {
        "near_b64": near_b64,
        "roof_b64": roof_b64,
        "wide_b64": wide_b64,
        "near_span_m": round(512.0 * m_near, 2),
        "wide_span_m": round(512.0 * m_wide, 2),
        "near_bytes": near_bytes,
        "m_per_px": m_near,
    }


@st.cache_data(ttl=86400)
def fetch_context_1000m(lat_r: float, lon_r: float, radius_m: int = 1000) -> dict:
    """
    يجلب المباني والطرق والأشجار المحيطة بالموقع ضمن مدى 1000 متر من كل اتجاه (OpenStreetMap Overpass)
    ويحوّلها لإحداثيات مترية (x شرق، z جنوب) جاهزة للرسم السريع في Three.js بـ Dual-Zone LOD.
    """
    cos_lat = math.cos(math.radians(lat_r))
    buildings, roads, trees = [], [], []
    query = f"""
    [out:json][timeout:14];
    (
      way(around:{radius_m},{lat_r},{lon_r})["building"];
      way(around:{radius_m},{lat_r},{lon_r})["highway"~"^(motorway|trunk|primary|secondary|tertiary|residential|service|unclassified)$"];
      node(around:350,{lat_r},{lon_r})["natural"="tree"];
    );
    out tags geom 700;
    """
    try:
        r = requests.post("https://overpass-api.de/api/interpreter", data={"data": query}, timeout=16)
        if r.status_code != 200:
            return {"buildings": [], "roads": [], "trees": [], "count_b": 0, "count_r": 0}
        elems = r.json().get("elements", [])
        for el in elems:
            etype = el.get("type")
            tags = el.get("tags", {})
            if etype == "node" and tags.get("natural") == "tree":
                x = round((el["lon"] - lon_r) * 111320.0 * cos_lat, 1)
                z = round(-(el["lat"] - lat_r) * 110540.0, 1)
                trees.append([x, z])
                continue
            geom = el.get("geometry", [])
            if len(geom) < 2:
                continue
            pts = [[round((g["lon"] - lon_r) * 111320.0 * cos_lat, 1), round(-(g["lat"] - lat_r) * 110540.0, 1)] for g in geom]
            if "building" in tags and len(pts) >= 4:
                xs = [p[0] for p in pts]
                zs = [p[1] for p in pts]
                cx, cz = sum(xs) / len(xs), sum(zs) / len(zs)
                dist_c = math.hypot(cx, cz)
                # استبعاد المبنى الموجود تماماً في مركز التصميم (لئلا يتداخل مع الهيكل المصمم)
                if dist_c < 8.0:
                    continue
                h = 8.0
                if "height" in tags:
                    m_h = re.search(r"(\d+(?:\.\d+)?)", str(tags["height"]))
                    if m_h:
                        h = max(3.0, min(65.0, float(m_h.group(1))))
                elif "building:levels" in tags:
                    m_l = re.search(r"(\d+(?:\.\d+)?)", str(tags["building:levels"]))
                    if m_l:
                        h = max(3.2, min(60.0, float(m_l.group(1)) * 3.2))
                else:
                    btype = tags.get("building", "").lower()
                    h = 9.0 if btype in ("warehouse", "industrial", "hangar") else 7.5
                buildings.append({
                    "cx": round(cx, 1), "cz": round(cz, 1),
                    "w": round(max(3.0, max(xs) - min(xs)), 1),
                    "d": round(max(3.0, max(zs) - min(zs)), 1),
                    "h": round(h, 1),
                    "near": dist_c <= 180.0,
                    "dist": dist_c,
                })
            elif "highway" in tags:
                hw = tags.get("highway", "")
                rw = 11.0 if hw in ("motorway", "trunk", "primary") else (7.5 if hw in ("secondary", "tertiary") else 5.0)
                # تبسيط نقاط الطريق للحفاظ على 60 إطار/ثانية
                step = max(1, len(pts) // 10)
                roads.append({"pts": pts[::step] + ([pts[-1]] if pts[-1] != pts[::step][-1] else []), "w": rw})

        # ترتيب المباني حسب الأقرب للموقع (نحتفظ بـ 450 مبنى قريب ومحيط للأداء الفائق)
        buildings.sort(key=lambda b: b["dist"])
        buildings = [{k: v for k, v in b.items() if k != "dist"} for b in buildings[:450]]
        roads = roads[:180]
        return {"buildings": buildings, "roads": roads, "trees": trees[:120], "count_b": len(buildings), "count_r": len(roads)}
    except Exception:
        return {"buildings": [], "roads": [], "trees": [], "count_b": 0, "count_r": 0}


def compute_polygon_metrics(pts_lonlat: list):
    """يحسب الطول والعرض والمساحة وزاوية الدوران والمضلع المحلي (local_poly_xy) لمكتبة Shapely."""
    if len(pts_lonlat) < 3:
        return None
    lat0 = sum(p[1] for p in pts_lonlat) / len(pts_lonlat)
    lon0 = sum(p[0] for p in pts_lonlat) / len(pts_lonlat)
    cos_lat = math.cos(math.radians(lat0))
    xy = [((p[0] - lon0) * 111320.0 * cos_lat, (p[1] - lat0) * 110540.0) for p in pts_lonlat]
    area = 0.5 * abs(sum(xy[i][0] * xy[(i + 1) % len(xy)][1] - xy[(i + 1) % len(xy)][0] * xy[i][1] for i in range(len(xy))))
    best_len, best_ang = 0.0, 0.0
    for i in range(len(xy)):
        dx = xy[(i + 1) % len(xy)][0] - xy[i][0]
        dy = xy[(i + 1) % len(xy)][1] - xy[i][1]
        d = math.hypot(dx, dy)
        if d > best_len:
            best_len, best_ang = d, math.atan2(dy, dx)
    ca, sa = math.cos(-best_ang), math.sin(-best_ang)
    rot = [(x * ca - y * sa, x * sa + y * ca) for x, y in xy]
    xs, ys = [p[0] for p in rot], [p[1] for p in rot]
    minx, maxx, miny, maxy = min(xs), max(xs), min(ys), max(ys)
    d1, d2 = maxx - minx, maxy - miny

    if d2 > d1:
        # تدوير 90° إضافية ليكون الطول الأكبر على محور X
        local_poly = [(round(y - miny, 3), round(maxx - x, 3)) for x, y in rot]
        length_m, width_m = d2, d1
        rot_deg = math.degrees(best_ang) + 90.0
    else:
        local_poly = [(round(x - minx, 3), round(y - miny, 3)) for x, y in rot]
        length_m, width_m = d1, d2
        rot_deg = math.degrees(best_ang)

    while rot_deg > 90:
        rot_deg -= 180
    while rot_deg < -90:
        rot_deg += 180

    return {
        "lat": round(lat0, 5),
        "lon": round(lon0, 5),
        "length_m": round(max(4.0, length_m), 2),
        "width_m": round(max(4.0, width_m), 2),
        "area_m2": round(area, 1),
        "rot_deg": round(rot_deg, 1),
        "local_poly_xy": local_poly,
    }


def segment_roof_footprint(near_bytes: bytes, lat_v: float, lon_v: float, m_per_px: float):
    """تجزئة بصرية ذكية لعزل حدود السطح أو الهنجر حول النقطة المختارة."""
    if not near_bytes:
        return None
    img = Image.open(io.BytesIO(near_bytes)).convert("RGB")
    img_sm = img.resize((128, 128), Image.BILINEAR).filter(ImageFilter.BoxBlur(1.5))
    px = img_sm.load()
    step_m = m_per_px * 4.0

    sr = sg = sb = 0.0
    for ix in range(62, 67):
        for iy in range(62, 67):
            r, g, b = px[ix, iy]
            sr += r; sg += g; sb += b
    sr /= 25.0; sg /= 25.0; sb /= 25.0
    seed_lum = (sr + sg + sb) / 3.0

    visited = {(64, 64)}
    q = collections.deque([(64, 64)])
    pts = []
    while q:
        x, y = q.popleft()
        pts.append((x, y))
        if len(pts) > 11000:
            break
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < 128 and 0 <= ny < 128 and (nx, ny) not in visited:
                r, g, b = px[nx, ny]
                dist = math.sqrt((r - sr) ** 2 + (g - sg) ** 2 + (b - sb) ** 2)
                lum = (r + g + b) / 3.0
                if dist <= 36.0 and abs(lum - seed_lum) <= 30.0:
                    visited.add((nx, ny))
                    q.append((nx, ny))

    n_pts = len(pts)
    area_m2 = round(n_pts * (step_m ** 2), 1)
    mr = sum(px[x, y][0] for x, y in pts) / n_pts
    mg = sum(px[x, y][1] for x, y in pts) / n_pts
    mb = sum(px[x, y][2] for x, y in pts) / n_pts
    brightness = (mr + mg + mb) / 3.0
    sat_warm = mr - mb

    if n_pts < 25 or n_pts > 9500:
        return {"detected_box": False, "area_m2": area_m2, "brightness": brightness, "sat_warm": sat_warm, "mr": mr, "mg": mg, "mb": mb}

    mx = sum(x for x, _ in pts) / n_pts
    my = sum(y for _, y in pts) / n_pts
    cxx = sum((x - mx) ** 2 for x, _ in pts) / n_pts
    cyy = sum((y - my) ** 2 for _, y in pts) / n_pts
    cxy = sum((x - mx) * (y - my) for x, y in pts) / n_pts
    theta = 0.5 * math.atan2(2.0 * cxy, cxx - cyy)
    ca, sa = math.cos(-theta), math.sin(-theta)
    u_vals, v_vals = [], []
    for x, y in pts:
        dx, dy = x - mx, y - my
        u_vals.append(dx * ca - dy * sa)
        v_vals.append(dx * sa + dy * ca)
    u_vals.sort(); v_vals.sort()
    lo_i, hi_i = int(0.02 * n_pts), max(1, int(0.98 * n_pts) - 1)
    d1 = (u_vals[hi_i] - u_vals[lo_i]) * step_m
    d2 = (v_vals[hi_i] - v_vals[lo_i]) * step_m
    shift_e_m = (mx - 64.0) * step_m
    shift_n_m = (64.0 - my) * step_m
    new_lat = round(lat_v + shift_n_m / 110540.0, 5)
    new_lon = round(lon_v + shift_e_m / (111320.0 * math.cos(math.radians(lat_v))), 5)
    rot_deg = -math.degrees(theta)
    if d2 > d1:
        rot_deg += 90.0
    while rot_deg > 90:
        rot_deg -= 180
    while rot_deg < -90:
        rot_deg += 180

    return {
        "detected_box": True,
        "lat": new_lat, "lon": new_lon,
        "length_m": round(max(8.0, min(220.0, max(d1, d2))), 1),
        "width_m": round(max(6.0, min(140.0, min(d1, d2))), 1),
        "area_m2": area_m2, "rot_deg": round(rot_deg, 1),
        "brightness": brightness, "sat_warm": sat_warm, "mr": mr, "mg": mg, "mb": mb,
    }
