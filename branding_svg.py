import base64
import html
import math


def build_logo_svg(
    ar_text: str = "م. عمرو محمد للهندسة والطاقة الشمسية",
    en_text: str = "AMR MOHAMMED FOR SOLAR ENGINEERING",
    ray_color: str = "#f5b800",
    bar_color: str = "#1e3a5f",
    text_color: str = "#1e293b",
    bg_transparent: bool = True,
    size_px: int = 180,
) -> str:
    """يولّد شعاراً متجهياً (SVG) بالشمس ذات الـ 12 شعاعاً و6 أعمدة متدرجة ونص مقوس ثنائي اللغة."""
    ar_safe = html.escape(ar_text.strip())
    en_safe = html.escape(en_text.strip().upper())

    cx, cy = 150.0, 150.0
    r_inner, r_outer = 58.0, 92.0
    rays_svg = []
    for i in range(12):
        ang = math.radians(i * 30.0 - 90.0)
        a_left = ang - math.radians(9.0)
        a_right = ang + math.radians(9.0)
        x1, y1 = cx + r_inner * math.cos(a_left), cy + r_inner * math.sin(a_left)
        x2, y2 = cx + r_outer * math.cos(ang), cy + r_outer * math.sin(ang)
        x3, y3 = cx + r_inner * math.cos(a_right), cy + r_inner * math.sin(a_right)
        rays_svg.append(
            f'<polygon points="{x1:.1f},{y1:.1f} {x2:.1f},{y2:.1f} {x3:.1f},{y3:.1f}" '
            f'fill="{ray_color}" stroke="#ffffff" stroke-width="1.2" stroke-linejoin="round"/>'
        )

    # 6 أعمدة عمودية متدرجة الارتفاع داخل قرص الشمس
    bar_heights = [22, 32, 42, 52, 62, 46]
    bar_w = 8.5
    gap = 4.0
    total_w = len(bar_heights) * bar_w + (len(bar_heights) - 1) * gap
    start_x = cx - total_w / 2.0
    base_y = cy + 32.0
    bars_svg = []
    for idx, bh in enumerate(bar_heights):
        bx = start_x + idx * (bar_w + gap)
        by = base_y - bh
        fill_c = bar_color if idx < 5 else ray_color
        bars_svg.append(
            f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" '
            f'rx="2.2" fill="{fill_c}"/>'
        )

    bg_rect = "" if bg_transparent else '<circle cx="150" cy="150" r="146" fill="#ffffff" fill-opacity="0.95"/>'
    rays_joined = "\n    ".join(rays_svg)
    bars_joined = "\n    ".join(bars_svg)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 300" width="{size_px}" height="{size_px}">
  <defs>
    <path id="topArc" d="M 38,150 A 112,112 0 1,1 262,150" />
    <path id="botArc" d="M 34,158 A 116,116 0 0,0 266,158" />
  </defs>
  {bg_rect}
  <circle cx="150" cy="150" r="144" fill="none" stroke="{ray_color}" stroke-width="2.5" stroke-opacity="0.55"/>
  <g>
    {rays_joined}
  </g>
  <circle cx="150" cy="150" r="56" fill="#ffffff" stroke="{ray_color}" stroke-width="3.5"/>
  <g>
    {bars_joined}
  </g>
  <line x1="108" y1="184" x2="192" y2="184" stroke="{bar_color}" stroke-width="2.5" stroke-linecap="round"/>
  <text fill="{text_color}" font-family="Tahoma, Arial, sans-serif" font-size="14.5" font-weight="bold">
    <textPath href="#topArc" startOffset="50%" text-anchor="middle">{ar_safe}</textPath>
  </text>
  <text fill="{bar_color}" font-family="Arial, sans-serif" font-size="11.5" font-weight="bold" letter-spacing="1.2">
    <textPath href="#botArc" startOffset="50%" text-anchor="middle">{en_safe}</textPath>
  </text>
</svg>"""


def get_logo_data_uri(brand_cfg: dict) -> str:
    """يعيد رابط Data URI للشعار (إما SVG الديناميكي أو الصورة المرفوعة من المستخدم، أو فارغ إذا تم حذفه)."""
    if not brand_cfg.get("enabled", True):
        return ""
    if brand_cfg.get("custom_logo_b64"):
        return brand_cfg["custom_logo_b64"]
    svg_str = build_logo_svg(
        ar_text=brand_cfg.get("ar_text", "م. عمرو محمد للهندسة والطاقة الشمسية"),
        en_text=brand_cfg.get("en_text", "AMR MOHAMMED FOR SOLAR ENGINEERING"),
        ray_color=brand_cfg.get("ray_color", "#f5b800"),
        bar_color=brand_cfg.get("bar_color", "#1e3a5f"),
        text_color=brand_cfg.get("text_color", "#1e293b"),
        bg_transparent=False,
        size_px=240,
    )
    b64 = base64.b64encode(svg_str.encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{b64}"
