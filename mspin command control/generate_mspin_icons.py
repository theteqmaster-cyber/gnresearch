#!/usr/bin/env python3
"""
generate_mspin_icons.py — Generates crisp 4x supersampled Android launcher icons
(legacy mipmaps + Android 8+ adaptive icon foreground) for MSpin.
"""

import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter


def lerp_color(c1, c2, t):
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(len(c1)))


def draw_mspin_emblem(size: int, include_bg: bool = True, content_scale: float = 1.0) -> Image.Image:
    ss = 4  # 4x supersampling for ultra-clean vector-sharp edges
    S = size * ss
    cx = S / 2.0
    cy = S / 2.0

    if include_bg:
        img = Image.new("RGBA", (S, S), (7, 11, 19, 255))
        # Subtle obsidian diagonal gradient + radial cyan/mint ambient glow
        px = img.load()
        for y in range(S):
            ny = y / S
            for x in range(S):
                nx = x / S
                g = 0.55 * nx + 0.45 * ny
                r = int(13 - 7 * g)
                gr = int(23 - 13 * g)
                b = int(38 - 20 * g)
                # Center radial glow
                dx = (x - cx) / (S * 0.46)
                dy = (y - cy) / (S * 0.46)
                d2 = dx * dx + dy * dy
                if d2 < 1.0:
                    glow = (1.0 - d2) ** 2
                    r = min(255, int(r + 18 * glow))
                    gr = min(255, int(gr + 58 * glow))
                    b = min(255, int(b + 82 * glow))
                px[x, y] = (r, gr, b, 255)
    else:
        img = Image.new("RGBA", (S, S), (0, 0, 0, 0))

    # Scale box for the emblem (Android adaptive safe zone = ~64% of 108dp canvas)
    box = S * (0.76 if include_bg else 0.58) * content_scale
    half = box / 2.0

    # 1. Soft cyan/mint ambient glow behind the M
    glow_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow_layer)
    gr_rad = box * 0.44
    gd.ellipse(
        [cx - gr_rad, cy - gr_rad, cx + gr_rad, cy + gr_rad],
        fill=(56, 189, 248, 70 if include_bg else 58),
    )
    glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(radius=S * 0.065))
    img = Image.alpha_composite(img, glow_layer)

    # 2. Sleek dual orbital spin arcs framing the M (cyan -> mint)
    arc_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ad = ImageDraw.Draw(arc_layer)
    ring_r = half * 0.96
    ring_w = max(2, int(box * 0.048))
    bbox = [cx - ring_r, cy - ring_r, cx + ring_r, cy + ring_r]
    # Top-left to top-right cyan arc + bottom-right to bottom-left mint arc
    ad.arc(bbox, start=205, end=335, fill=(56, 189, 248, 220), width=ring_w)
    ad.arc(bbox, start=25, end=155, fill=(52, 211, 153, 220), width=ring_w)

    # Small glowing orbital node dots at leading ends of each arc
    for deg, col in [(335, (56, 189, 248, 255)), (155, (52, 211, 153, 255))]:
        rad = math.radians(deg)
        nx = cx + (ring_r - ring_w * 0.45) * math.cos(rad)
        ny = cy + (ring_r - ring_w * 0.45) * math.sin(rad)
        dot_r = ring_w * 0.78
        ad.ellipse([nx - dot_r, ny - dot_r, nx + dot_r, ny + dot_r], fill=col)

    img = Image.alpha_composite(img, arc_layer)

    # 3. Bold 4-piece geometric "M" (crisp mitered shards matching splash animation!)
    # Coordinates in normalized [-1, 1] box
    mw = box * 0.62
    mh = box * 0.56
    t = box * 0.125  # stroke thickness

    xL = cx - mw * 0.50
    xR = cx + mw * 0.50
    yT = cy - mh * 0.48
    yB = cy + mh * 0.50
    yMid = cy + mh * 0.14  # center V valley

    # Drop shadow for crisp elevation
    sh_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh_layer)
    dy_sh = S * 0.015

    # Piece polygons
    # Left pillar (sharp vertical bar)
    p1 = [
        (xL, yB),
        (xL, yT),
        (xL + t, yT),
        (xL + t, yB),
    ]
    # Right pillar
    p4 = [
        (xR - t, yB),
        (xR - t, yT),
        (xR, yT),
        (xR, yB),
    ]
    # Left diagonal (top-left inner bevel down to center vertex)
    p2 = [
        (xL, yT),
        (xL + t * 1.15, yT),
        (cx, yMid - t * 0.20),
        (cx, yMid + t * 0.92),
        (xL + t * 0.25, yT + t * 1.10),
    ]
    # Right diagonal (center vertex up to top-right inner bevel)
    p3 = [
        (xR - t * 1.15, yT),
        (xR, yT),
        (xR - t * 0.25, yT + t * 1.10),
        (cx, yMid + t * 0.92),
        (cx, yMid - t * 0.20),
    ]

    for poly in (p1, p4, p2, p3):
        sd.polygon([(x, y + dy_sh) for (x, y) in poly], fill=(0, 0, 0, 145))
    sh_layer = sh_layer.filter(ImageFilter.GaussianBlur(radius=S * 0.018))
    img = Image.alpha_composite(img, sh_layer)

    # Render sharp foreground M pieces
    fg = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fg)
    # Pillars in crisp luminous white
    fd.polygon(p1, fill=(248, 250, 252, 255))
    fd.polygon(p4, fill=(248, 250, 252, 255))
    # Diagonals in crisp luminous white with a subtle cyan/mint sheen
    fd.polygon(p2, fill=(224, 244, 255, 255))
    fd.polygon(p3, fill=(224, 253, 244, 255))

    # Crisp cyan-to-mint diamond keystone seated cleanly at the V-junction
    ks = t * 0.50
    ky = yMid + t * 0.36
    keystone_left = [
        (cx, ky - ks),
        (cx, ky + ks),
        (cx - ks * 0.82, ky),
    ]
    keystone_right = [
        (cx, ky - ks),
        (cx + ks * 0.82, ky),
        (cx, ky + ks),
    ]
    fd.polygon(keystone_left, fill=(56, 189, 248, 255))
    fd.polygon(keystone_right, fill=(52, 211, 153, 255))

    img = Image.alpha_composite(img, fg)
    return img.resize((size, size), Image.Resampling.LANCZOS)


def main():
    res_dir = Path("/var/www/html/mspin_flutter/android/app/src/main/res")

    # 1. Legacy launcher icons across all 5 densities
    legacy_sizes = {
        "mipmap-mdpi": 48,
        "mipmap-hdpi": 72,
        "mipmap-xhdpi": 96,
        "mipmap-xxhdpi": 144,
        "mipmap-xxxhdpi": 192,
    }
    for folder, sz in legacy_sizes.items():
        out = res_dir / folder / "ic_launcher.png"
        out.parent.mkdir(parents=True, exist_ok=True)
        draw_mspin_emblem(sz, include_bg=True).save(out, "PNG", optimize=True)
        print(f"Wrote legacy icon {out} ({sz}x{sz})")

    # 2. Android 8+ Adaptive Icon foregrounds (108dp canvas)
    adaptive_sizes = {
        "drawable-mdpi": 108,
        "drawable-hdpi": 162,
        "drawable-xhdpi": 216,
        "drawable-xxhdpi": 324,
        "drawable-xxxhdpi": 432,
    }
    for folder, sz in adaptive_sizes.items():
        out = res_dir / folder / "ic_launcher_foreground.png"
        out.parent.mkdir(parents=True, exist_ok=True)
        draw_mspin_emblem(sz, include_bg=False).save(out, "PNG", optimize=True)
        print(f"Wrote adaptive foreground {out} ({sz}x{sz})")

    # 3. Preview copy in scratch dir for visual verification
    preview = Path("/home/mphatic/.gemini/antigravity/brain/8f088d1a-f51e-4fd2-a1e2-13ccc273db22/scratch/mspin_icon_512.png")
    preview.parent.mkdir(parents=True, exist_ok=True)
    draw_mspin_emblem(512, include_bg=True).save(preview, "PNG", optimize=True)
    print(f"Wrote preview {preview}")


if __name__ == "__main__":
    main()

