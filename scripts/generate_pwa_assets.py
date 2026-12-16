"""Generate crisp, supersampled PNG PWA icons and iOS splash screen for OasisGuard AI v0.8.0.

Produces:
- backend/app/static/icons/icon-192.png (192x192, Android Chrome standard)
- backend/app/static/icons/icon-512.png (512x512, Android Chrome high-res)
- backend/app/static/icons/icon-maskable-512.png (512x512, safe-zone padded for Android adaptive icons)
- backend/app/static/icons/apple-touch-icon-180.png (180x180, opaque iOS Safari home screen)
- backend/app/static/icons/splash-1170x2532.png (1170x2532, iOS standalone launch splash screen)
"""

from __future__ import annotations

import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parents[1]
ICONS_DIR = REPO_ROOT / "backend" / "app" / "static" / "icons"

FOREST = (18, 55, 42)          # #12372A
FOREST_MID = (29, 86, 65)      # #1D5641
SAGE_LIGHT = (211, 228, 204)   # #D3E4CC
SAGE_ACCENT = (149, 213, 178)  # #95D5B2
WATER_BLUE = (56, 189, 248)    # #38BDF8
WHITE = (255, 255, 255)


def _draw_emblem(draw: ImageDraw.ImageDraw, cx: float, cy: float, r: float) -> None:
    """Draw the OasisGuard AI date palm + water droplet emblem centered at (cx, cy) with radius r."""
    # Soft circular halo behind emblem
    draw.ellipse((cx - r * 0.92, cy - r * 0.92, cx + r * 0.92, cy + r * 0.92), fill=FOREST_MID)

    # Curved ground / oasis horizon arc
    lw_base = max(2, int(r * 0.085))
    pts_arc = []
    for i in range(25):
        t = i / 24.0
        ang = math.radians(205 + t * 130)
        x = cx + math.cos(ang) * r * 0.52
        y = cy + r * 0.66 + math.sin(ang) * r * 0.14
        pts_arc.append((x, y))
    draw.line(pts_arc, fill=SAGE_ACCENT, width=lw_base, joint="curve")

    # Palm trunk (tapered clean silhouette)
    trunk_top = cy - r * 0.06
    trunk_bot = cy + r * 0.56
    trunk_w_top = r * 0.065
    trunk_w_bot = r * 0.105
    draw.polygon(
        [
            (cx - trunk_w_top, trunk_top),
            (cx + trunk_w_top, trunk_top),
            (cx + trunk_w_bot, trunk_bot),
            (cx - trunk_w_bot, trunk_bot),
        ],
        fill=WHITE,
    )

    # Six graceful arched palm fronds (quadratic Bezier polylines)
    fronds = [
        ((-0.58, 0.10), (-0.30, -0.22), WHITE, 0.085),
        ((0.58, 0.10), (0.30, -0.22), WHITE, 0.085),
        ((-0.54, -0.26), (-0.26, -0.40), SAGE_LIGHT, 0.08),
        ((0.54, -0.26), (0.26, -0.40), SAGE_LIGHT, 0.08),
        ((-0.30, -0.52), (-0.16, -0.44), SAGE_ACCENT, 0.07),
        ((0.30, -0.52), (0.16, -0.44), SAGE_ACCENT, 0.07),
    ]
    origin_y = cy - r * 0.04
    for (ex, ey), (ctrl_x, ctrl_y), col, w_fac in fronds:
        pts = []
        p0 = (cx, origin_y)
        p1 = (cx + ctrl_x * r, origin_y + ctrl_y * r)
        p2 = (cx + ex * r, origin_y + ey * r)
        for i in range(21):
            t = i / 20.0
            mt = 1.0 - t
            x = mt * mt * p0[0] + 2 * mt * t * p1[0] + t * t * p2[0]
            y = mt * mt * p0[1] + 2 * mt * t * p1[1] + t * t * p2[1]
            pts.append((x, y))
        w = max(2, int(r * w_fac))
        draw.line(pts, fill=col, width=w, joint="curve")
        draw.ellipse((p2[0] - w / 2, p2[1] - w / 2, p2[0] + w / 2, p2[1] + w / 2), fill=col)

    # Crisp water droplet above palm crown
    drop_top_y = cy - r * 0.64
    drop_bot_y = cy - r * 0.20
    drop_r = r * 0.145
    drop_cy = drop_bot_y - drop_r
    draw.ellipse((cx - drop_r, drop_cy - drop_r, cx + drop_r, drop_cy + drop_r), fill=WATER_BLUE)
    draw.polygon(
        [
            (cx, drop_top_y),
            (cx - drop_r * 0.92, drop_cy - drop_r * 0.15),
            (cx + drop_r * 0.92, drop_cy - drop_r * 0.15),
        ],
        fill=WATER_BLUE,
    )


def _render_square_icon(size: int, *, maskable: bool = False, rounded: bool = True) -> Image.Image:
    ss = 4
    w = size * ss
    im = Image.new("RGB", (w, w), FOREST)
    draw = ImageDraw.Draw(im)
    if rounded and not maskable:
        # Subtle inner border highlight on forest-green canvas
        pad = int(w * 0.04)
        draw.rounded_rectangle(
            (pad, pad, w - pad, w - pad),
            radius=int(w * 0.20),
            outline=(45, 106, 79),
            width=max(2, int(w * 0.012)),
        )
    # Maskable icons keep artwork strictly inside central 64% safe zone
    emblem_r = w * (0.31 if maskable else 0.40)
    _draw_emblem(draw, w / 2.0, w / 2.0, emblem_r)
    return im.resize((size, size), Image.Resampling.LANCZOS)


def _load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"]
        if bold
        else ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"]
    )
    for fp in candidates:
        if Path(fp).exists():
            try:
                return ImageFont.truetype(fp, size)
            except OSError:
                pass
    return ImageFont.load_default()


def _render_splash(width: int = 1170, height: int = 2532) -> Image.Image:
    im = Image.new("RGB", (width, height), FOREST)
    draw = ImageDraw.Draw(im)

    # Subtle decorative sage horizon glow at bottom
    draw.ellipse(
        (-width * 0.3, height * 0.78, width * 1.3, height * 1.18),
        fill=(22, 68, 52),
    )

    # Centered palm emblem
    cx, cy = width / 2.0, height * 0.42
    _draw_emblem(draw, cx, cy, width * 0.21)

    title_font = _load_font(74, bold=True)
    sub_font = _load_font(34, bold=False)
    foot_font = _load_font(26, bold=False)

    title = "OasisGuard AI"
    sub = "Date Palm Irrigation & Salinity Advisor"
    foot = "Al Dhafra · v0.8.0"

    for txt, font, col, y_pos in (
        (title, title_font, WHITE, int(height * 0.555)),
        (sub, sub_font, SAGE_LIGHT, int(height * 0.605)),
        (foot, foot_font, SAGE_ACCENT, int(height * 0.90)),
    ):
        bbox = draw.textbbox((0, 0), txt, font=font)
        tw = bbox[2] - bbox[0]
        draw.text(((width - tw) / 2.0, y_pos), txt, fill=col, font=font)

    return im


def main() -> None:
    ICONS_DIR.mkdir(parents=True, exist_ok=True)
    _render_square_icon(192, maskable=False, rounded=True).save(ICONS_DIR / "icon-192.png", optimize=True)
    _render_square_icon(512, maskable=False, rounded=True).save(ICONS_DIR / "icon-512.png", optimize=True)
    _render_square_icon(512, maskable=True, rounded=False).save(ICONS_DIR / "icon-maskable-512.png", optimize=True)
    _render_square_icon(180, maskable=False, rounded=False).save(ICONS_DIR / "apple-touch-icon-180.png", optimize=True)
    _render_splash(1170, 2532).save(ICONS_DIR / "splash-1170x2532.png", optimize=True)
    for f in sorted(ICONS_DIR.glob("*.png")):
        print(f"Generated {f.name}: {f.stat().st_size / 1024:.1f} KB")


if __name__ == "__main__":
    main()
