#!/usr/bin/env python3
"""Build the OasisGuard AI multi-device responsive showcase image.

Composites verified live screenshots from https://oasisguard-ai-demo.onrender.com/
into a side-by-side hardware mockup trio:
  Left:   Smartphone (390x844)
  Center: Tablet     (768x1024)
  Right:  Laptop     (1440x900)

Usage:
  uv run --offline --no-project --with pillow python researches/scripts/build_device_showcase.py
"""

from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[2]
SHOTS_DIR = ROOT / "researches" / "docs" / "demo_screenshots"
OUT_PATH = SHOTS_DIR / "device_trio_showcase.png"

FONT_BOLD = "/usr/share/fonts/TTF/FiraSans-Bold.ttf"
FONT_SEMIBOLD = "/usr/share/fonts/TTF/FiraSans-SemiBold.ttf"
FONT_MEDIUM = "/usr/share/fonts/TTF/FiraSans-Medium.ttf"
FONT_REGULAR = "/usr/share/fonts/TTF/FiraSans-Regular.ttf"


def load_font(path: str, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    p = Path(path)
    if p.exists():
        return ImageFont.truetype(str(p), size=size)
    return ImageFont.load_default()


def make_studio_background(width: int, height: int) -> Image.Image:
    """Create a subtle botanical/sandstone studio backdrop with a grounded desk plane."""
    bg = Image.new("RGBA", (width, height), (245, 248, 244, 255))
    draw = ImageDraw.Draw(bg)

    # Vertical soft gradient from warm off-white (#F7F9F6) to soft sage-sand (#E8EFE9)
    top_rgb = (247, 249, 246)
    mid_rgb = (237, 243, 238)
    desk_top_y = 995

    for y in range(desk_top_y):
        t = y / max(1, desk_top_y - 1)
        r = int(top_rgb[0] + (mid_rgb[0] - top_rgb[0]) * t)
        g = int(top_rgb[1] + (mid_rgb[1] - top_rgb[1]) * t)
        b = int(top_rgb[2] + (mid_rgb[2] - top_rgb[2]) * t)
        draw.line([(0, y), (width, y)], fill=(r, g, b, 255))

    # Subtle studio surface / desk horizon below devices
    desk_top = (227, 235, 229)
    desk_bot = (239, 244, 240)
    for y in range(desk_top_y, height):
        t = (y - desk_top_y) / max(1, height - desk_top_y - 1)
        r = int(desk_top[0] + (desk_bot[0] - desk_top[0]) * t)
        g = int(desk_top[1] + (desk_bot[1] - desk_top[1]) * t)
        b = int(desk_top[2] + (desk_bot[2] - desk_top[2]) * t)
        draw.line([(0, y), (width, y)], fill=(r, g, b, 255))

    # Subtle horizon hairline
    draw.line([(0, desk_top_y), (width, desk_top_y)], fill=(210, 222, 213, 255), width=2)
    return bg


def rounded_mask(size: tuple[int, int], radius: int) -> Image.Image:
    """Create a 4x supersampled anti-aliased rounded-rectangle alpha mask."""
    scale = 4
    w, h = size
    hi = Image.new("L", (w * scale, h * scale), 0)
    d = ImageDraw.Draw(hi)
    d.rounded_rectangle(
        [0, 0, w * scale - 1, h * scale - 1],
        radius=radius * scale,
        fill=255,
    )
    return hi.resize((w, h), Image.Resampling.LANCZOS)


def add_drop_shadow(
    canvas: Image.Image,
    bbox: tuple[int, int, int, int],
    radius: int,
    blur: int = 28,
    offset_y: int = 16,
    alpha: int = 58,
) -> None:
    """Render a soft elevation shadow + crisp contact shadow under a device."""
    x0, y0, x1, y1 = bbox
    pad = blur * 3
    sw = (x1 - x0) + pad * 2
    sh = (y1 - y0) + pad * 2

    shadow = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle(
        [pad, pad, pad + (x1 - x0), pad + (y1 - y0)],
        radius=radius,
        fill=(15, 32, 24, alpha),
    )
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=blur))
    canvas.alpha_composite(shadow, (x0 - pad, y0 - pad + offset_y))

    # Contact shadow right along the desk surface
    cw = (x1 - x0) + 40
    ch = 36
    contact = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    cd = ImageDraw.Draw(contact)
    cd.ellipse([12, 10, cw - 12, ch - 10], fill=(14, 30, 22, 85))
    contact = contact.filter(ImageFilter.GaussianBlur(radius=9))
    canvas.alpha_composite(contact, (x0 - 20, y1 - 14))


def paste_rounded_screen(
    canvas: Image.Image,
    shot_path: Path,
    target_box: tuple[int, int, int, int],
    corner_radius: int,
) -> None:
    """Resize screenshot smoothly without aspect distortion and paste with rounded corners."""
    x0, y0, x1, y1 = target_box
    tw, th = x1 - x0, y1 - y0
    img = Image.open(shot_path).convert("RGBA")

    # Crop or fit strictly proportionally if minor 1px rounding exists
    src_ratio = img.width / img.height
    dst_ratio = tw / th
    if abs(src_ratio - dst_ratio) > 0.005:
        if src_ratio > dst_ratio:
            new_w = int(round(img.height * dst_ratio))
            img = img.crop((0, 0, new_w, img.height))
        else:
            new_h = int(round(img.width / dst_ratio))
            img = img.crop((0, 0, img.width, new_h))

    resized = img.resize((tw, th), Image.Resampling.LANCZOS)
    mask = rounded_mask((tw, th), corner_radius)
    clipped = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    clipped.paste(resized, (0, 0), mask)
    canvas.alpha_composite(clipped, (x0, y0))


def draw_supersampled_chassis(
    canvas: Image.Image,
    pos: tuple[int, int],
    size: tuple[int, int],
    draw_fn,
) -> None:
    """Draw a 3x supersampled hardware chassis layer for razor-sharp bezels."""
    scale = 3
    w, h = size
    hi = Image.new("RGBA", (w * scale, h * scale), (0, 0, 0, 0))
    d = ImageDraw.Draw(hi)
    draw_fn(d, scale)
    lo = hi.resize((w, h), Image.Resampling.LANCZOS)
    canvas.alpha_composite(lo, pos)


def render_phone(canvas: Image.Image, x0: int, y_bottom: int, shot_path: Path) -> tuple[int, int, int, int]:
    """Render left-hand Smartphone mockup framing 390x844 screenshot."""
    screen_w = 252
    screen_h = int(round(screen_w * (844 / 390)))  # 545
    bezel_x = 14
    bezel_top = 24
    bezel_bot = 20

    outer_w = screen_w + bezel_x * 2  # 280
    outer_h = screen_h + bezel_top + bezel_bot  # 589
    y0 = y_bottom - outer_h

    add_drop_shadow(canvas, (x0, y0, x0 + outer_w, y_bottom), radius=40, blur=24, offset_y=14, alpha=60)

    # Include 4px side margin for hardware buttons
    layer_w = outer_w + 8
    layer_x = x0 - 4

    def _draw_phone(d: ImageDraw.ImageDraw, s: int) -> None:
        ox = 4 * s
        # Left volume buttons & mute switch
        for by, bh in [(115, 22), (152, 42), (204, 42)]:
            d.rounded_rectangle(
                [ox - 3 * s, by * s, ox + 2 * s, (by + bh) * s],
                radius=2 * s,
                fill=(66, 76, 71, 255),
            )
        # Right power button
        d.rounded_rectangle(
            [ox + (outer_w - 2) * s, 162 * s, ox + (outer_w + 3) * s, 218 * s],
            radius=2 * s,
            fill=(66, 76, 71, 255),
        )
        # Titanium outer metallic rim
        d.rounded_rectangle(
            [ox, 0, ox + outer_w * s - 1, outer_h * s - 1],
            radius=40 * s,
            fill=(74, 85, 80, 255),
            outline=(118, 130, 124, 255),
            width=2 * s,
        )
        # Inner dark glass bezel
        pad = 3 * s
        d.rounded_rectangle(
            [ox + pad, pad, ox + outer_w * s - 1 - pad, outer_h * s - 1 - pad],
            radius=37 * s,
            fill=(17, 22, 20, 255),
        )
        # Top speaker slit + front camera lens inside top bezel
        cx = ox + (outer_w * s) // 2
        d.rounded_rectangle(
            [cx - 22 * s, 10 * s, cx + 12 * s, 14 * s],
            radius=2 * s,
            fill=(42, 50, 46, 255),
        )
        d.ellipse(
            [cx + 20 * s, 9 * s, cx + 26 * s, 15 * s],
            fill=(32, 48, 58, 255),
            outline=(58, 70, 66, 255),
            width=1 * s,
        )

    draw_supersampled_chassis(canvas, (layer_x, y0), (layer_w, outer_h), _draw_phone)

    sx0 = x0 + bezel_x
    sy0 = y0 + bezel_top
    paste_rounded_screen(canvas, shot_path, (sx0, sy0, sx0 + screen_w, sy0 + screen_h), corner_radius=24)

    # Subtle home indicator pill on bottom bezel
    draw = ImageDraw.Draw(canvas)
    cx = x0 + outer_w // 2
    draw.rounded_rectangle(
        [cx - 42, y_bottom - 11, cx + 42, y_bottom - 7],
        radius=2,
        fill=(88, 98, 93, 220),
    )
    return (x0, y0, x0 + outer_w, y_bottom)


def render_tablet(canvas: Image.Image, x0: int, y_bottom: int, shot_path: Path) -> tuple[int, int, int, int]:
    """Render center Tablet mockup framing 768x1024 screenshot."""
    screen_w = 504
    screen_h = int(round(screen_w * (1024 / 768)))  # 672
    bezel = 22

    outer_w = screen_w + bezel * 2  # 548
    outer_h = screen_h + bezel * 2  # 716
    y0 = y_bottom - outer_h

    add_drop_shadow(canvas, (x0, y0, x0 + outer_w, y_bottom), radius=32, blur=28, offset_y=16, alpha=60)

    layer_w = outer_w + 6
    layer_h = outer_h + 4

    def _draw_tablet(d: ImageDraw.ImageDraw, s: int) -> None:
        oy = 4 * s
        # Top power button
        d.rounded_rectangle(
            [(outer_w - 66) * s, oy - 3 * s, (outer_w - 30) * s, oy + 2 * s],
            radius=2 * s,
            fill=(82, 92, 87, 255),
        )
        # Right upper volume buttons
        for by in [74, 116]:
            d.rounded_rectangle(
                [(outer_w - 2) * s, (by + 4) * s, (outer_w + 3) * s, (by + 34) * s],
                radius=2 * s,
                fill=(82, 92, 87, 255),
            )
        # Space-slate aluminum outer rim
        d.rounded_rectangle(
            [0, oy, outer_w * s - 1, oy + outer_h * s - 1],
            radius=32 * s,
            fill=(84, 95, 90, 255),
            outline=(132, 144, 138, 255),
            width=2 * s,
        )
        # Black glass bezel
        pad = 3 * s
        d.rounded_rectangle(
            [pad, oy + pad, outer_w * s - 1 - pad, oy + outer_h * s - 1 - pad],
            radius=29 * s,
            fill=(18, 23, 21, 255),
        )
        # Front camera lens centered in top bezel
        cx = (outer_w * s) // 2
        d.ellipse(
            [cx - 4 * s, oy + 8 * s, cx + 4 * s, oy + 16 * s],
            fill=(30, 44, 54, 255),
            outline=(62, 74, 69, 255),
            width=1 * s,
        )

    draw_supersampled_chassis(canvas, (x0, y0 - 4), (layer_w, layer_h), _draw_tablet)

    sx0 = x0 + bezel
    sy0 = y0 + bezel
    paste_rounded_screen(canvas, shot_path, (sx0, sy0, sx0 + screen_w, sy0 + screen_h), corner_radius=14)
    return (x0, y0, x0 + outer_w, y_bottom)


def render_laptop(canvas: Image.Image, deck_x0: int, y_bottom: int, shot_path: Path) -> tuple[int, int, int, int]:
    """Render right-hand Laptop mockup framing 1440x900 screenshot."""
    screen_w = 1168
    screen_h = int(round(screen_w * (900 / 1440)))  # 730
    bezel_x = 20
    bezel_top = 26
    bezel_bot = 26

    lid_w = screen_w + bezel_x * 2  # 1208
    lid_h = screen_h + bezel_top + bezel_bot  # 782
    deck_h = 30
    deck_w = lid_w + 116  # 1324

    total_h = lid_h + deck_h
    y0 = y_bottom - total_h
    lid_x0 = deck_x0 + (deck_w - lid_w) // 2

    # Elevation shadow for lid + base deck
    add_drop_shadow(
        canvas,
        (lid_x0, y0, lid_x0 + lid_w, y_bottom - deck_h + 6),
        radius=24,
        blur=30,
        offset_y=18,
        alpha=52,
    )
    add_drop_shadow(
        canvas,
        (deck_x0, y_bottom - deck_h, deck_x0 + deck_w, y_bottom),
        radius=14,
        blur=18,
        offset_y=10,
        alpha=72,
    )

    def _draw_laptop(d: ImageDraw.ImageDraw, s: int) -> None:
        lx = ((deck_w - lid_w) // 2) * s
        # Lid metallic outer shell
        d.rounded_rectangle(
            [lx, 0, lx + lid_w * s - 1, (lid_h + 6) * s],
            radius=24 * s,
            fill=(76, 86, 82, 255),
            outline=(128, 140, 134, 255),
            width=2 * s,
        )
        # Lid inner black glass bezel
        pad = 3 * s
        d.rounded_rectangle(
            [lx + pad, pad, lx + lid_w * s - 1 - pad, lid_h * s],
            radius=21 * s,
            fill=(17, 22, 20, 255),
        )
        # Chin subtle brand bar
        d.rectangle(
            [lx + pad, (lid_h - bezel_bot) * s, lx + lid_w * s - 1 - pad, lid_h * s],
            fill=(22, 28, 25, 255),
        )
        # Webcam lens + soft green active dot in top bezel
        cx = lx + (lid_w * s) // 2
        d.ellipse(
            [cx - 4 * s, 9 * s, cx + 4 * s, 17 * s],
            fill=(30, 44, 54, 255),
            outline=(64, 74, 70, 255),
            width=1 * s,
        )
        d.ellipse([cx + 9 * s, 12 * s, cx + 12 * s, 15 * s], fill=(64, 196, 120, 210))

        # Hinge dark recess
        hy = lid_h * s
        d.rectangle(
            [lx + 24 * s, hy - 3 * s, lx + (lid_w - 24) * s, hy + 3 * s],
            fill=(10, 14, 12, 255),
        )

        # Brushed aluminum keyboard base deck
        dy0 = lid_h * s
        dy1 = (lid_h + deck_h) * s - 1
        # Upper metallic deck lip
        d.rounded_rectangle(
            [0, dy0, deck_w * s - 1, dy0 + 18 * s],
            radius=5 * s,
            fill=(196, 204, 199, 255),
            outline=(220, 227, 222, 255),
            width=1 * s,
        )
        # Chamfered lower aluminum belly
        d.polygon(
            [
                (4 * s, dy0 + 15 * s),
                ((deck_w - 4) * s, dy0 + 15 * s),
                ((deck_w - 34) * s, dy1),
                (34 * s, dy1),
            ],
            fill=(146, 156, 150, 255),
        )
        # Highlight line along deck edge
        d.line(
            [(2 * s, dy0 + 2 * s), ((deck_w - 2) * s, dy0 + 2 * s)],
            fill=(234, 239, 236, 255),
            width=2 * s,
        )
        # Centered thumb-opener notch
        ncx = (deck_w * s) // 2
        d.rounded_rectangle(
            [ncx - 56 * s, dy0, ncx + 56 * s, dy0 + 9 * s],
            radius=4 * s,
            fill=(128, 138, 133, 255),
        )

    draw_supersampled_chassis(canvas, (deck_x0, y0), (deck_w, total_h), _draw_laptop)

    sx0 = lid_x0 + bezel_x
    sy0 = y0 + bezel_top
    paste_rounded_screen(canvas, shot_path, (sx0, sy0, sx0 + screen_w, sy0 + screen_h), corner_radius=8)
    return (deck_x0, y0, deck_x0 + deck_w, y_bottom)


def draw_header_and_labels(
    canvas: Image.Image,
    phone_box: tuple[int, int, int, int],
    tablet_box: tuple[int, int, int, int],
    laptop_box: tuple[int, int, int, int],
) -> None:
    """Draw clean top header and centered device caption badges underneath each device."""
    draw = ImageDraw.Draw(canvas)
    f_kicker = load_font(FONT_BOLD, 18)
    f_title = load_font(FONT_BOLD, 36)
    f_sub = load_font(FONT_REGULAR, 21)
    f_label_bold = load_font(FONT_BOLD, 22)
    f_label_sub = load_font(FONT_MEDIUM, 17)

    # Top-left title block (plenty of room above phone & tablet!)
    hx = phone_box[0]
    hy = 48

    # Kicker pill
    kicker_text = "LIVE DEPLOYMENT  ·  OASISGUARD AI v0.8.1"
    kb = draw.textbbox((0, 0), kicker_text, font=f_kicker)
    kw = (kb[2] - kb[0]) + 32
    kh = 36
    draw.rounded_rectangle([hx, hy, hx + kw, hy + kh], radius=18, fill=(23, 58, 43, 255))
    draw.text((hx + 16, hy + 8), kicker_text, font=f_kicker, fill=(234, 245, 238, 255))

    draw.text(
        (hx, hy + 50),
        "Responsive Multi-Device Experience",
        font=f_title,
        fill=(19, 46, 34, 255),
    )
    draw.text(
        (hx, hy + 98),
        "Adaptive PWA layout across Mobile (390×844), Tablet (768×1024), and Desktop/Laptop (1440×900)",
        font=f_sub,
        fill=(72, 92, 82, 255),
    )

    # Device caption cards below the desk horizon
    specs = [
        (phone_box, "Mobile Phone", "390 × 844  ·  Bottom Nav Reflow"),
        (tablet_box, "Tablet", "768 × 1024  ·  2-Column Touch Grid"),
        (laptop_box, "Laptop / Desktop", "1440 × 900  ·  Full Dual-Pane Workspace"),
    ]

    pill_y = 1028
    for box, title, meta in specs:
        cx = (box[0] + box[2]) // 2
        tb = draw.textbbox((0, 0), title, font=f_label_bold)
        mb = draw.textbbox((0, 0), meta, font=f_label_sub)
        card_w = max(tb[2] - tb[0], mb[2] - mb[0]) + 52
        card_h = 74
        cx0 = cx - card_w // 2
        cx1 = cx + card_w // 2

        draw.rounded_rectangle(
            [cx0, pill_y, cx1, pill_y + card_h],
            radius=18,
            fill=(255, 255, 255, 235),
            outline=(203, 216, 207, 255),
            width=2,
        )
        tw = tb[2] - tb[0]
        mw = mb[2] - mb[0]
        draw.text((cx - tw // 2, pill_y + 11), title, font=f_label_bold, fill=(21, 52, 38, 255))
        draw.text((cx - mw // 2, pill_y + 42), meta, font=f_label_sub, fill=(84, 104, 94, 255))


def main() -> None:
    mobile_shot = SHOTS_DIR / "mobile_home_en.png"
    tablet_shot = SHOTS_DIR / "tablet_home_en.png"
    laptop_shot = SHOTS_DIR / "laptop_home_en.png"

    for p in (mobile_shot, tablet_shot, laptop_shot):
        if not p.exists():
            raise FileNotFoundError(f"Missing screenshot: {p}")

    canvas_w = 2560
    canvas_h = 1140
    desk_y = 995

    canvas = make_studio_background(canvas_w, canvas_h)

    # Outer widths: phone=280, tablet=548, laptop_deck=1324; gaps=88, 88 -> total=2328
    # Left/right margin = (2560 - 2328) // 2 = 116
    phone_x = 116
    tablet_x = phone_x + 280 + 88
    laptop_x = tablet_x + 548 + 88

    phone_box = render_phone(canvas, phone_x, desk_y, mobile_shot)
    tablet_box = render_tablet(canvas, tablet_x, desk_y, tablet_shot)
    laptop_box = render_laptop(canvas, laptop_x, desk_y, laptop_shot)

    draw_header_and_labels(canvas, phone_box, tablet_box, laptop_box)

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(OUT_PATH, format="PNG", optimize=True)
    print(f"Saved multi-device showcase: {OUT_PATH} ({canvas_w}x{canvas_h})")


if __name__ == "__main__":
    main()
