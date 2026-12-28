#!/usr/bin/env python3
"""
Phase 1: Extract real NUST Technovation Centre PBR textures, signage, VR Lab poster,
caution tape, and build the 1:1 metric architectural blueprint + top-down floorplan preview.
"""
import json
import subprocess
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageEnhance, ImageFilter

ROOT     = Path("/home/mphatic/Desktop/gnresearch/tehcnovation i see nust 5d")
RAW      = ROOT / "the technovation centre"
TEX_DIR  = ROOT / "textures"
REF_DIR  = ROOT / "reference"
TEX_DIR.mkdir(parents=True, exist_ok=True)
REF_DIR.mkdir(parents=True, exist_ok=True)

FONT_BOLD = "/home/mphatic/.local/share/fonts/Inter/InterDisplay-Bold.otf"
FONT_MED  = "/home/mphatic/.local/share/fonts/Inter/Inter-Medium.otf"
FONT_REG  = "/home/mphatic/.local/share/fonts/Inter/Inter-Regular.otf"


def make_seamless(img: Image.Image, size: int = 1024, blend_frac: float = 0.14) -> Image.Image:
    """Create a clean seamless tileable texture using mirrored/feathered edge cross-blend."""
    im = img.convert("RGB").resize((size, size), Image.Resampling.LANCZOS)
    arr = np.asarray(im, dtype=np.float32)

    # Subtle 2D illumination flattening (removes uneven phone shadow gradients across tile)
    blurred = np.asarray(im.filter(ImageFilter.GaussianBlur(size // 8)), dtype=np.float32)
    mean_rgb = arr.mean(axis=(0, 1), keepdims=True)
    arr = np.clip(arr - 0.55 * (blurred - mean_rgb), 0, 255)

    # Half-shift + cosine feather across center seam so edges wrap seamlessly 100%
    h, w, _ = arr.shape
    bw = max(16, int(size * blend_frac))

    # Horizontal seamless blend
    shifted_x = np.roll(arr, w // 2, axis=1)
    mask_x = np.ones((h, w, 1), dtype=np.float32)
    ramp = 0.5 * (1 - np.cos(np.linspace(0, np.pi, bw)))
    c = w // 2
    mask_x[:, c - bw // 2 : c - bw // 2 + bw, 0] = np.minimum(ramp, ramp[::-1]) * 2.0
    # Easier exact approach: alpha blend shifted seam strip with original interior
    alpha_x = np.zeros((1, w, 1), dtype=np.float32)
    dist_edge_x = np.minimum(np.arange(w), w - 1 - np.arange(w))
    t_x = np.clip(dist_edge_x / bw, 0.0, 1.0)
    w_x = 0.5 - 0.5 * np.cos(np.pi * t_x)  # 0 at edges, 1 in interior
    # Roll original by half so edges become center, then restore interior from shifted
    roll_x = np.roll(arr, w // 2, axis=1)
    blend_x = arr * w_x[None, :, None] + roll_x * (1.0 - w_x[None, :, None])

    dist_edge_y = np.minimum(np.arange(h), h - 1 - np.arange(h))
    t_y = np.clip(dist_edge_y / bw, 0.0, 1.0)
    w_y = 0.5 - 0.5 * np.cos(np.pi * t_y)
    roll_y = np.roll(blend_x, h // 2, axis=0)
    out = blend_x * w_y[:, None, None] + roll_y * (1.0 - w_y[:, None, None])
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB")


def generate_normal_and_roughness(albedo: Image.Image, strength: float = 2.6, base_rough: float = 0.78):
    """Derive fast Sobel normal map + roughness map from a real photo texture."""
    gray = np.asarray(albedo.convert("L"), dtype=np.float32) / 255.0
    # Wrapped gradients so normal map is also 100% seamless!
    gx = (np.roll(gray, -1, axis=1) - np.roll(gray, 1, axis=1)) * strength
    gy = (np.roll(gray, -1, axis=0) - np.roll(gray, 1, axis=0)) * strength
    gz = np.ones_like(gray)
    norm = np.sqrt(gx * gx + gy * gy + gz * gz) + 1e-6
    nx = (-gx / norm) * 0.5 + 0.5
    ny = (-gy / norm) * 0.5 + 0.5
    nz = (gz / norm) * 0.5 + 0.5
    normal_rgb = np.stack([nx, ny, nz], axis=-1)
    normal_img = Image.fromarray(np.clip(normal_rgb * 255.0, 0, 255).astype(np.uint8), "RGB")

    # Roughness: darker mortar/crevices are rougher, brighter smooth faces slightly shinier
    rough = np.clip(base_rough + (0.5 - gray) * 0.25, 0.25, 0.98)
    rough_img = Image.fromarray((rough * 255.0).astype(np.uint8), "L")
    return normal_img, rough_img


def load_photo(name: str) -> Image.Image:
    im = Image.open(RAW / name)
    return ImageOps.exif_transpose(im).convert("RGB")


def extract_textures():
    print("[1/3] Extracting real NUST Technovation Centre PBR textures...")

    # 1. Real NUST Terracotta Red Face-Brick (levelled horizontally so brick courses align cleanly!)
    im_brick = load_photo("20261207_134600.jpg").rotate(7.5, resample=Image.Resampling.BICUBIC)
    bw, bh = im_brick.size
    brick_crop = im_brick.crop((int(bw * 0.16), int(bh * 0.14), int(bw * 0.80), int(bh * 0.56)))
    brick_albedo = make_seamless(brick_crop, size=1024, blend_frac=0.14)
    brick_norm, brick_rough = generate_normal_and_roughness(brick_albedo, strength=3.4, base_rough=0.82)
    brick_albedo.save(TEX_DIR / "nust_brick_albedo.jpg", quality=92)
    brick_norm.save(TEX_DIR / "nust_brick_normal.png")
    brick_rough.save(TEX_DIR / "nust_brick_roughness.jpg", quality=90)

    # 2. Real Courtyard 3D Tumbling-Block Grey Pavers (exact straight-down paver shot from 134113.mp4 @ 116.2s)
    paver_raw = REF_DIR / "_tmp_courtyard_pavers.jpg"
    subprocess.run([
        "ffmpeg", "-y", "-ss", "116.2", "-i", str(RAW / "20261207_134113.mp4"),
        "-frames:v", "1", str(paver_raw)
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    im_cp = Image.open(paver_raw).convert("RGB")
    cw, ch = im_cp.size
    cp_crop = im_cp.crop((int(cw * 0.22), int(ch * 0.20), int(cw * 0.80), int(ch * 0.82)))
    cp_albedo = make_seamless(cp_crop, size=1024, blend_frac=0.14)
    cp_norm, cp_rough = generate_normal_and_roughness(cp_albedo, strength=3.0, base_rough=0.84)
    cp_albedo.save(TEX_DIR / "courtyard_pavers_albedo.jpg", quality=92)
    cp_norm.save(TEX_DIR / "courtyard_pavers_normal.png")
    cp_rough.save(TEX_DIR / "courtyard_pavers_roughness.jpg", quality=90)
    paver_raw.unlink(missing_ok=True)

    # 3. Real Front Exterior Interlocking Pavers (from 20261207_134958(0).jpg)
    im_fp = load_photo("20261207_134958(0).jpg")
    fw, fh = im_fp.size
    fp_crop = im_fp.crop((int(fw * 0.12), int(fh * 0.12), int(fw * 0.88), int(fh * 0.88)))
    fp_albedo = make_seamless(fp_crop, size=1024, blend_frac=0.14)
    fp_norm, _ = generate_normal_and_roughness(fp_albedo, strength=2.5, base_rough=0.85)
    fp_albedo.save(TEX_DIR / "front_pavers_albedo.jpg", quality=92)
    fp_norm.save(TEX_DIR / "front_pavers_normal.png")

    # 4. Real Terrazzo Staircase Stone (from 20261207_134952.jpg clean center)
    im_tz = load_photo("20261207_134952.jpg")
    tw, th = im_tz.size
    tz_crop = im_tz.crop((int(tw * 0.25), int(th * 0.22), int(tw * 0.78), int(th * 0.75)))
    tz_albedo = make_seamless(tz_crop, size=512, blend_frac=0.16)
    tz_albedo.save(TEX_DIR / "terrazzo_steps_albedo.jpg", quality=92)

    # 5. Real TECHNOVATION CENTRE Monument Wall & NUST Crest (from 20261207_134818.jpg — full clean straight shot!)
    im_mon = load_photo("20261207_134818.jpg")
    mw, mh = im_mon.size
    mon_crop = im_mon.crop((int(mw * 0.14), int(mh * 0.26), int(mw * 0.98), int(mh * 0.99)))
    mon_crop = ImageEnhance.Contrast(mon_crop).enhance(1.06)
    mon_crop = ImageEnhance.Sharpness(mon_crop).enhance(1.15)
    mon_crop.thumbnail((1600, 1024), Image.Resampling.LANCZOS)
    mon_crop.save(TEX_DIR / "technovation_monument_wall.jpg", quality=94)

    # 6. Real NUST Coat of Arms Close-Up Crest (from 20261207_134838.jpg)
    im_crest = load_photo("20261207_134838.jpg")
    crw, crh = im_crest.size
    crest_crop = im_crest.crop((int(crw * 0.44), int(crh * 0.08), int(crw * 0.90), int(crh * 0.88)))
    crest_crop = ImageEnhance.Color(crest_crop).enhance(1.08)
    crest_crop.thumbnail((768, 1024), Image.Resampling.LANCZOS)
    crest_crop.save(TEX_DIR / "nust_crest_plaque.jpg", quality=94)

    # 7. Real TECHNOVATION CENTRE — VIRTUAL REALITY LAB Poster (from 20261207_134736.jpg!)
    im_vr = load_photo("20261207_134736.jpg")
    vw, vh = im_vr.size
    vr_crop = im_vr.crop((int(vw * 0.34), int(vh * 0.08), int(vw * 0.85), int(vh * 0.94)))
    vr_crop = ImageEnhance.Contrast(vr_crop).enhance(1.08)
    vr_crop = ImageEnhance.Sharpness(vr_crop).enhance(1.15)
    vr_crop.thumbnail((768, 1024), Image.Resampling.LANCZOS)
    vr_crop.save(TEX_DIR / "vr_lab_poster.jpg", quality=94)

    # 8. Custom Seamless Hazard Caution Tape Texture ("CONSTRUCTION IN PROGRESS • NUST 3D/VR CLUB")
    tape_w, tape_h = 2048, 256
    tape = Image.new("RGB", (tape_w, tape_h), (245, 196, 18))
    dr = ImageDraw.Draw(tape)
    # Top & bottom bold black hazard diagonal stripe borders
    stripe_h = 46
    for x in range(-tape_h, tape_w + tape_h, 76):
        dr.polygon([(x, 0), (x + 36, 0), (x + 12, stripe_h), (x - 24, stripe_h)], fill=(18, 20, 24))
        dr.polygon([(x, tape_h - stripe_h), (x + 36, tape_h - stripe_h), (x + 12, tape_h), (x - 24, tape_h)], fill=(18, 20, 24))
    dr.rectangle([0, stripe_h, tape_w, stripe_h + 6], fill=(18, 20, 24))
    dr.rectangle([0, tape_h - stripe_h - 6, tape_w, tape_h - stripe_h], fill=(18, 20, 24))
    f_tape = ImageFont.truetype(FONT_BOLD, 66)
    msg = "CONSTRUCTION IN PROGRESS   •   NUST 3D / VR CLUB   •   "
    # Tile text cleanly twice across 2048px
    dr.text((34, 88), "CONSTRUCTION IN PROGRESS  •  NUST 3D/VR CLUB EXPANSION", font=f_tape, fill=(14, 16, 20))
    tape.save(TEX_DIR / "caution_tape_albedo.png")

    # 9. Standalone Construction Barrier Sign Board (for placing beside taped corridors)
    sw, sh = 1024, 512
    sign = Image.new("RGB", (sw, sh), (18, 22, 30))
    sdr = ImageDraw.Draw(sign)
    # Yellow hazard header bar
    sdr.rectangle([0, 0, sw, 118], fill=(245, 196, 18))
    for x in range(-120, sw + 120, 80):
        sdr.polygon([(x, 0), (x + 32, 0), (x + 12, 26), (x - 20, 26)], fill=(18, 20, 24))
    sdr.rectangle([16, 16, sw - 16, sh - 16], outline=(245, 196, 18), width=4)
    f_sh = ImageFont.truetype(FONT_BOLD, 56)
    f_sm = ImageFont.truetype(FONT_BOLD, 42)
    f_ss = ImageFont.truetype(FONT_MED, 28)
    sdr.text((130, 42), "CONSTRUCTION IN PROGRESS", font=f_sh, fill=(14, 16, 20))
    sdr.text((112, 180), "NUST 3D & VR CLUB — PHASE 2 ZONE", font=f_sm, fill=(248, 250, 252))
    sdr.text((140, 262), "This wing unlocks next as our club expands", font=f_ss, fill=(148, 163, 184))
    sdr.text((185, 310), "the NUST Technovation Centre 3D twin.", font=f_ss, fill=(148, 163, 184))
    sdr.rounded_rectangle([290, 386, 734, 446], radius=28, fill=(0, 158, 154))
    sdr.text((348, 398), "THINK IN OTHER TERMS", font=ImageFont.truetype(FONT_BOLD, 30), fill=(4, 16, 18))
    sign.save(TEX_DIR / "construction_sign.png")

    # Build Texture Kit visual preview sheet
    previews = [
        ("Brick Albedo (Real Photo)", TEX_DIR / "nust_brick_albedo.jpg"),
        ("Brick Normal Map", TEX_DIR / "nust_brick_normal.png"),
        ("Courtyard 3D Pavers", TEX_DIR / "courtyard_pavers_albedo.jpg"),
        ("Front Walkway Pavers", TEX_DIR / "front_pavers_albedo.jpg"),
        ("Terrazzo Steps", TEX_DIR / "terrazzo_steps_albedo.jpg"),
        ("Monument Wall (Real)", TEX_DIR / "technovation_monument_wall.jpg"),
        ("NUST Crest (Real)", TEX_DIR / "nust_crest_plaque.jpg"),
        ("VR Lab Poster (Real)", TEX_DIR / "vr_lab_poster.jpg"),
        ("Caution Tape + Sign", TEX_DIR / "construction_sign.png"),
    ]
    tw_p, th_p = 360, 240
    sheet = Image.new("RGB", (3 * tw_p, 3 * th_p), (10, 14, 22))
    pdr = ImageDraw.Draw(sheet)
    f_lbl = ImageFont.truetype(FONT_BOLD, 16)
    for i, (lbl, path) in enumerate(previews):
        im = Image.open(path).convert("RGB")
        im.thumbnail((tw_p - 16, th_p - 38))
        r, c = divmod(i, 3)
        x0 = c * tw_p + (tw_p - im.width) // 2
        y0 = r * th_p + 32 + (th_p - 38 - im.height) // 2
        sheet.paste(im, (x0, y0))
        pdr.rectangle([c * tw_p, r * th_p, (c + 1) * tw_p, r * th_p + 28], fill=(18, 26, 38))
        pdr.text((c * tw_p + 10, r * th_p + 5), lbl, font=f_lbl, fill=(52, 211, 153))
    sheet.save(REF_DIR / "texture_kit_preview.jpg", quality=90)
    print("  -> Saved 13 texture files + reference/texture_kit_preview.jpg")


def build_blueprint():
    print("[2/3] Generating 1:1 metric architectural blueprint & floorplan...")
    # Coordinate convention (Blender Right-Handed Meters):
    #   X: Left (-) to Right (+) across building width (-15m .. +15m = 30m wide)
    #   Y: Front Approach (-14m) -> Entrance Steps (-4m..0m) -> Breezeway (0m..10m)
    #      -> Courtyard South Veranda (10m..13.2m) -> Courtyard Open Plaza (13.2m..30.8m)
    #      -> Courtyard North Veranda (30.8m..34.0m) -> Far Exit / Stairwell (34.0m..42.0m)
    #   Z: Ground Plaza = 0.0m, Ground Floor Slab = +1.20m (9 steps), 1st Floor = +4.80m, Roof = +8.40m
    bp = {
        "building_name": "NUST Technovation Centre (5D Hero Walkthrough)",
        "scale_unit": "meters (1 Blender unit = 1.0 m)",
        "vr_eye_height_m": 1.65,
        "levels": {
            "exterior_plaza_z": 0.0,
            "ground_floor_z": 1.20,
            "upper_floor_z": 4.80,
            "roof_eave_z": 8.40,
            "canopy_peak_z": 9.80
        },
        "palette": {
            "nust_teal": "#009996",
            "nust_yellow": "#EAB308",
            "cream_plaster": "#ECE6D8",
            "gloss_black_plinth": "#141619",
            "coping_grey": "#7A7E82",
            "terracotta_brick": "#A8563C",
            "turf_green": "#2E7D32"
        },
        "zones": [
            {"id": "front_plaza",     "label": "Front Approach Plaza & Granite Opening Plaque", "x": [-15, 15], "y": [-14, 0],   "status": "hero_open"},
            {"id": "entry_steps",     "label": "Terrazzo Entrance Staircase (9 steps + rail)",  "x": [-2.6, 2.6], "y": [-4.2, 0], "status": "hero_open"},
            {"id": "front_colonnade", "label": "Front 2-Storey Colonnade Veranda",              "x": [-15, 15], "y": [0, 3.2],    "status": "hero_open"},
            {"id": "breezeway",       "label": "Main Breezeway & Technovation Monument Wall",   "x": [-2.6, 2.6], "y": [3.2, 11.2], "status": "hero_open"},
            {"id": "courtyard_arcade","label": "4-Sided Courtyard Veranda Arcade",              "x": [-12.0, 12.0], "y": [11.2, 34.0], "status": "hero_open"},
            {"id": "courtyard_plaza", "label": "Open Central Courtyard (3D Pavers + Turf Pads)","x": [-8.8, 8.8], "y": [14.4, 30.8], "status": "hero_open"},
            {"id": "far_exit_stairs", "label": "Far-Side Breezeway & Open Teal Stairwell",      "x": [-12.0, 12.0], "y": [34.0, 41.0], "status": "hero_open"},
            {"id": "west_labs_wing",  "label": "West Offices & Labs Wing",                      "x": [-15.0, -12.0], "y": [3.2, 34.0], "status": "caution_taped"},
            {"id": "east_labs_wing",  "label": "East VR Lab & Studios Wing (Glass + Poster)",   "x": [12.0, 15.0], "y": [3.2, 34.0],  "status": "caution_taped"}
        ],
        "hero_walkthrough_path": [
            {"stop": 1, "name": "Front Boulevard & Steps",     "pos": [0.0, -9.0, 0.0]},
            {"stop": 2, "name": "Top of Steps & Colonnade",    "pos": [0.0,  1.6, 1.2]},
            {"stop": 3, "name": "Technovation Monument Wall",  "pos": [0.0,  7.2, 1.2]},
            {"stop": 4, "name": "Central Courtyard Overview",  "pos": [0.0, 12.8, 1.2]},
            {"stop": 5, "name": "Inside Courtyard Turf Plaza", "pos": [0.0, 22.6, 0.75]},
            {"stop": 6, "name": "VR Lab Glass Entrance",       "pos": [10.4, 22.6, 1.2]},
            {"stop": 7, "name": "Far-Side Exit & Stairwell",   "pos": [0.0, 35.8, 1.2]}
        ],
        "caution_tape_barriers": [
            {"id": "tape_front_left",  "label": "Front Colonnade Left Wing",  "p1": [-5.2, 0.2], "p2": [-5.2, 3.0]},
            {"id": "tape_front_right", "label": "Front Colonnade Right Wing", "p1": [ 5.2, 0.2], "p2": [ 5.2, 3.0]},
            {"id": "tape_west_door",   "label": "West Side Corridor Doors",   "p1": [-11.8, 20.8], "p2": [-11.8, 24.4]},
            {"id": "tape_vr_lab_door", "label": "VR Lab Interior (Unlocking)", "p1": [11.8, 20.8], "p2": [11.8, 24.4]},
            {"id": "tape_stairs_top",  "label": "Upper West Wing (Phase 2)",  "p1": [-8.8, 33.8], "p2": [-5.2, 33.8]}
        ]
    }
    (REF_DIR / "blueprint.json").write_text(json.dumps(bp, indent=2), encoding="utf-8")

    # Draw a crisp top-down architectural floorplan preview (1400x1050)
    W, H = 1400, 1050
    im = Image.new("RGB", (W, H), (10, 14, 24))
    dr = ImageDraw.Draw(im)

    # Map meters X [-18..18], Y [-16..44] -> screen coords (Y goes bottom->top so user walks UP the page!)
    scale = 16.5
    ox = 520  # center X
    oy = 760  # Y=0 position

    def to_px(x, y):
        return (int(ox + x * scale), int(oy - y * scale))

    # Subtle 2m grid
    for gx in range(-18, 20, 2):
        p1, p2 = to_px(gx, -16), to_px(gx, 44)
        dr.line([p1, p2], fill=(18, 25, 40), width=1)
    for gy in range(-16, 46, 2):
        p1, p2 = to_px(-18, gy), to_px(18, gy)
        dr.line([p1, p2], fill=(18, 25, 40), width=1)

    def rect_m(x1, y1, x2, y2, fill=None, outline=None, width=2):
        ax, ay = to_px(x1, y2)
        bx, by = to_px(x2, y1)
        dr.rectangle([ax, ay, bx, by], fill=fill, outline=outline, width=width)

    # Front Plaza & Lawns
    rect_m(-15, -14, 15, 0, fill=(38, 42, 48), outline=(90, 95, 105))
    rect_m(-14.5, -12, -4.5, -1.5, fill=(35, 92, 48), outline=(56, 130, 70))
    rect_m(4.5, -12, 14.5, -1.5, fill=(35, 92, 48), outline=(56, 130, 70))
    # Front red-brick framed walkway + steps
    rect_m(-3.4, -14, 3.4, -4.2, fill=(118, 72, 62), outline=(168, 92, 74))
    rect_m(-2.6, -4.2, 2.6, 0.0, fill=(185, 178, 165), outline=(220, 215, 205))
    for sy in np.linspace(-4.0, -0.3, 8):
        dr.line([to_px(-2.6, sy), to_px(2.6, sy)], fill=(120, 115, 108), width=1)

    # Outer building footprint (red brick masonry walls)
    rect_m(-15, 0, 15, 39, fill=(72, 46, 40), outline=(176, 94, 66), width=3)

    # Closed side lab wings (Phase 2 Construction zones)
    rect_m(-14.8, 3.2, -12.0, 34.0, fill=(46, 36, 38), outline=(120, 80, 70))
    rect_m(12.0, 3.2, 14.8, 34.0, fill=(46, 36, 38), outline=(120, 80, 70))

    # Front Colonnade & Main Breezeway
    rect_m(-14.8, 0.0, 14.8, 3.2, fill=(135, 140, 148), outline=(220, 212, 195), width=2)
    rect_m(-2.6, 3.2, 2.6, 11.2, fill=(150, 154, 162), outline=(180, 96, 68), width=3)

    # 4-Sided Courtyard Veranda Arcade
    rect_m(-12.0, 11.2, 12.0, 34.0, fill=(142, 146, 154), outline=(176, 94, 66), width=3)

    # Open Central Courtyard Plaza (3D Pavers + Geometric Green Turf Pads!)
    rect_m(-8.8, 14.4, 8.8, 30.8, fill=(96, 102, 112), outline=(165, 90, 65), width=3)
    # Central square turf frame + inner pad (matches photo 134646!)
    rect_m(-4.6, 18.4, 4.6, 26.8, fill=(42, 128, 56), outline=(230, 232, 235), width=3)
    rect_m(-2.6, 20.4, 2.6, 24.8, fill=(96, 102, 112), outline=(230, 232, 235), width=2)
    rect_m(-1.1, 21.8, 1.1, 23.4, fill=(42, 128, 56), outline=(230, 232, 235), width=2)
    # Corner curved green turf feature pad (matches photo 134648!)
    ax, ay = to_px(4.5, 18.2)
    bx, by = to_px(8.5, 14.7)
    dr.ellipse([ax, ay, bx, by], fill=(42, 128, 56), outline=(230, 232, 235), width=3)

    # Far-side exit breezeway & open stairwell
    rect_m(-2.6, 34.0, 2.6, 40.5, fill=(150, 154, 162), outline=(176, 94, 66), width=3)
    rect_m(3.0, 34.0, 8.8, 38.8, fill=(125, 132, 140), outline=(0, 175, 170), width=3)

    # Monument Wall Highlight (East side of main breezeway)
    dr.line([to_px(2.55, 4.8), to_px(2.55, 9.8)], fill=(52, 211, 153), width=6)
    # VR Lab Glass Door Highlight
    dr.line([to_px(11.95, 20.6), to_px(11.95, 24.6)], fill=(0, 210, 205), width=6)

    # Colonnade Pillars (black-plinth white columns around courtyard & front)
    for cx in [-12, -8, -4, 4, 8, 12]:
        px, py = to_px(cx, 0.4)
        dr.rectangle([px - 5, py - 5, px + 5, py + 5], fill=(248, 250, 252), outline=(16, 18, 22), width=2)
    for cx in [-8.8, -4.4, 0, 4.4, 8.8]:
        for cy in [14.4, 30.8]:
            px, py = to_px(cx, cy)
            dr.rectangle([px - 5, py - 5, px + 5, py + 5], fill=(248, 250, 252), outline=(16, 18, 22), width=2)
    for cy in [18.5, 22.6, 26.7]:
        for cx in [-8.8, 8.8]:
            px, py = to_px(cx, cy)
            dr.rectangle([px - 5, py - 5, px + 5, py + 5], fill=(248, 250, 252), outline=(16, 18, 22), width=2)

    # Draw Yellow/Black Caution Tape Barriers!
    for bar in bp["caution_tape_barriers"]:
        p1 = to_px(*bar["p1"])
        p2 = to_px(*bar["p2"])
        dr.line([p1, p2], fill=(245, 196, 18), width=7)
        dr.line([p1, p2], fill=(20, 20, 20), width=2)

    # Draw Hero Walkthrough Path & Numbered Stops!
    pts = [to_px(s["pos"][0], s["pos"][1]) for s in bp["hero_walkthrough_path"]]
    dr.line(pts, fill=(16, 185, 129), width=4)
    f_num = ImageFont.truetype(FONT_BOLD, 15)
    for s in bp["hero_walkthrough_path"]:
        px, py = to_px(s["pos"][0], s["pos"][1])
        dr.ellipse([px - 13, py - 13, px + 13, py + 13], fill=(16, 185, 129), outline=(4, 16, 11), width=2)
        dr.text((px - 5, py - 9), str(s["stop"]), font=f_num, fill=(4, 16, 11))

    # Right-Side Legend & Architectural Specs Panel
    lx = 860
    dr.rounded_rectangle([lx, 36, W - 36, H - 36], radius=18, fill=(14, 20, 34), outline=(42, 56, 82), width=2)
    f_h1 = ImageFont.truetype(FONT_BOLD, 28)
    f_h2 = ImageFont.truetype(FONT_BOLD, 17)
    f_tx = ImageFont.truetype(FONT_REG, 16)
    f_sm = ImageFont.truetype(FONT_MED, 14)

    dr.text((lx + 28, 62), "NUST TECHNOVATION CENTRE", font=f_h1, fill=(248, 250, 252))
    dr.text((lx + 28, 100), "1:1 METRIC BLUEPRINT  •  PHASE 1 HERO WALKTHROUGH", font=f_sm, fill=(52, 211, 153))
    dr.line([(lx + 28, 130), (W - 64, 130)], fill=(36, 48, 70), width=1)

    y = 152
    dr.text((lx + 28, y), "HERO WALKTHROUGH STOPS (OUTSIDE → THROUGH)", font=f_h2, fill=(248, 250, 252))
    y += 32
    for s in bp["hero_walkthrough_path"]:
        dr.ellipse([lx + 30, y + 1, lx + 52, y + 23], fill=(16, 185, 129))
        dr.text((lx + 37, y + 3), str(s["stop"]), font=f_sm, fill=(4, 16, 11))
        dr.text((lx + 64, y + 2), s["name"], font=f_tx, fill=(226, 232, 240))
        y += 34

    y += 18
    dr.line([(lx + 28, y), (W - 64, y)], fill=(36, 48, 70), width=1)
    y += 22
    dr.text((lx + 28, y), "KEY ARCHITECTURAL LANDMARKS", font=f_h2, fill=(248, 250, 252))
    y += 30
    landmarks = [
        ((52, 211, 153), "Green Wall Line: Real TECHNOVATION Monument + NUST Crest"),
        ((0, 210, 205),  "Teal Line: Virtual Reality Lab Glass Doors + Real Poster"),
        ((245, 196, 18), "Yellow/Black Bars: Construction-in-Progress Caution Tape"),
        ((42, 128, 56),  "Green Pads: Raised White-Curbed Courtyard Turf Features"),
        ((176, 94, 66),  "Terracotta Lines: Real NUST Face-Brick Masonry Walls"),
    ]
    for col, txt in landmarks:
        dr.rectangle([lx + 30, y + 4, lx + 48, y + 18], fill=col)
        dr.text((lx + 60, y), txt, font=f_sm, fill=(203, 213, 225))
        y += 30

    y += 18
    dr.line([(lx + 28, y), (W - 64, y)], fill=(36, 48, 70), width=1)
    y += 22
    dr.text((lx + 28, y), "1:1 VR SCALE & HARDWARE BUDGET", font=f_h2, fill=(248, 250, 252))
    y += 30
    specs = [
        "• Footprint: 30m wide × 42m deep (Courtyard: 17.6m × 16.4m)",
        "• Floor Elevations: Plaza 0.0m | Ground +1.2m | Upper +4.8m",
        "• VR Camera Eye-Height: 1.65m (true human scale)",
        "• Target Polygon Budget: < 50,000 triangles (72-90 FPS VR)",
        "• Target Export Size: < 15 MB GLB (runs on Intel UHD 620)"
    ]
    for sp in specs:
        dr.text((lx + 30, y), sp, font=f_sm, fill=(148, 163, 184))
        y += 28

    im.save(REF_DIR / "floorplan_preview.png")
    print("  -> Saved reference/blueprint.json + reference/floorplan_preview.png")


if __name__ == "__main__":
    extract_textures()
    build_blueprint()
    print("[3/3] Phase 1 Texture Kit & Blueprint complete!")
