#!/usr/bin/env python3
"""
gen_boulevard_pbr.py — Photo-Sampled, Mathematically Seamless 1:1 Metric PBR Texture Kit
for ONLY the NUST Pedestrian Boulevard (Module 01).

Technique:
  - Samples real Bulawayo RGB distributions directly from 20261207_135020.jpg (grey & red pavers)
    and 20261207_135005(1).jpg (campus verge grass).
  - Synthesizes 100% periodic, zero-keystone, zero-seam 90-deg 2:1 interlocking herringbone pavers
    (1 tile = 1.60m x 1.60m -> exact 20cm x 10cm real bricks!), beveled Sobel normal maps,
    and physical roughness maps (smooth worn brick centers vs rough sandy mortar joints).
  - Also builds precast notched concrete curb maps & weathered Bulawayo lawn/verge maps.
"""

from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageOps, ImageFilter

PROJ = Path("/home/mphatic/Desktop/gnresearch/tehcnovation i see nust 5d")
RAW  = PROJ / "the technovation centre"
TEX  = PROJ / "textures_v2" / "boulevard"
REF  = PROJ / "reference"
ANCH = REF / "anchors"
TEX.mkdir(parents=True, exist_ok=True)
ANCH.mkdir(parents=True, exist_ok=True)


def periodic_fbm(size: int, freqs=(2, 4, 8, 16, 32), weights=(0.35, 0.28, 0.18, 0.12, 0.07), seed=42):
    """Exact 2D periodic fractal noise via FFT / tiled cosines (100% seamless wrap!)."""
    rng = np.random.default_rng(seed)
    y = np.linspace(0, 2 * np.pi, size, endpoint=False)
    x = np.linspace(0, 2 * np.pi, size, endpoint=False)
    X, Y = np.meshgrid(x, y)
    acc = np.zeros((size, size), dtype=np.float32)
    for f, w in zip(freqs, weights):
        # Combine 4 random-phase wave directions per frequency octave
        layer = np.zeros((size, size), dtype=np.float32)
        for _ in range(4):
            kx = int(rng.integers(-f, f + 1))
            ky = int(rng.integers(-f, f + 1))
            if kx == 0 and ky == 0:
                kx = f
            ph = float(rng.uniform(0, 2 * np.pi))
            layer += np.cos(kx * X + ky * Y + ph)
        layer /= 4.0
        acc += w * layer
    # Normalize to [0, 1]
    acc = (acc - acc.min()) / (acc.max() - acc.min() + 1e-6)
    return acc


def height_to_normal(height: np.ndarray, strength: float = 3.2) -> Image.Image:
    """Convert periodic [0..1] heightfield to clean tangent-space RGB normal map."""
    # Wrapped central differences -> 100% seamless normal map!
    gx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * strength
    gy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * strength
    gz = np.ones_like(height, dtype=np.float32)
    inv = 1.0 / np.sqrt(gx * gx + gy * gy + gz * gz + 1e-8)
    nx = (-gx * inv) * 0.5 + 0.5
    ny = ( gy * inv) * 0.5 + 0.5  # OpenGL / Three.js +Y up green channel!
    nz = ( gz * inv) * 0.5 + 0.5
    rgb = np.stack([nx, ny, nz], axis=-1)
    return Image.fromarray(np.clip(rgb * 255.0, 0, 255).astype(np.uint8), "RGB")


def sample_real_palette():
    """Extract true RGB mean & std from real Pedestrian Boulevard photos."""
    im20 = ImageOps.exif_transpose(Image.open(RAW / "20261207_135020.jpg")).convert("RGB")
    # Also save crisp Studio reference anchor from 135020!
    anc = im20.copy()
    anc.thumbnail((960, 720), Image.Resampling.LANCZOS)
    anc.save(ANCH / "anchor_12_boulevard_pavers.jpg", quality=88)

    arr20 = np.asarray(im20, dtype=np.float32)
    h, w, _ = arr20.shape
    # Grey interlocking pavers (left-mid clean patch, avoiding shoe)
    grey_patch = arr20[int(h*0.30):int(h*0.75), int(w*0.08):int(w*0.42)]
    # Terracotta red pavers (center-right clean patch, above shoe)
    red_patch  = arr20[int(h*0.25):int(h*0.72), int(w*0.52):int(w*0.74)]

    # Slightly lift exposure cleanly to neutral albedo & warm terracotta tone to match real Bulawayo sunlight
    grey_rgb = np.percentile(grey_patch.reshape(-1, 3), 58, axis=0)
    red_raw  = np.percentile(red_patch.reshape(-1, 3), 56, axis=0)
    red_rgb  = np.array([red_raw[0] * 0.96, red_raw[1] * 0.80, red_raw[2] * 0.72], dtype=np.float32)

    # Sample verge grass from 135005(1)
    im05 = ImageOps.exif_transpose(Image.open(RAW / "20261207_135005(1).jpg")).convert("RGB")
    arr05 = np.asarray(im05, dtype=np.float32)
    gh, gw, _ = arr05.shape
    grass_patch = arr05[int(gh*0.36):int(gh*0.43), int(gw*0.08):int(gw*0.45)]
    # Pick greenish pixels for pure lawn tone & brownish-tan for dry Bulawayo earth
    g_flat = grass_patch.reshape(-1, 3)
    green_mask = (g_flat[:, 1] > g_flat[:, 0] * 1.05) & (g_flat[:, 1] > g_flat[:, 2] * 1.15)
    lawn_rgb = np.median(g_flat[green_mask], axis=0) if green_mask.sum() > 50 else np.array([78.0, 118.0, 62.0])

    print(f"Sampled real NUST Boulevard colors:")
    print(f"  Grey Paver RGB : {grey_rgb.round(1)}")
    print(f"  Red Paver RGB  : {red_rgb.round(1)}")
    print(f"  Lawn Grass RGB : {lawn_rgb.round(1)}")
    return grey_rgb, red_rgb, lawn_rgb


def build_herringbone_pbr(base_rgb: np.ndarray, mortar_rgb: np.ndarray, prefix: str, seed: int = 101,
                          size: int = 1024, norm_size: int = 512, red_mode: bool = False):
    """
    Exact 90-degree 2:1 Interlocking Herringbone Bond (matches 20261207_135020.jpg!).
    Grid N=16 cells across 1.60m -> each cell = 10cm, each brick = 20cm x 10cm (128 bricks/tile!).
    Period = 4 cells -> 16 = 4 full periods -> 100.0% seamless wrap in X and Y!
    """
    rng = np.random.default_rng(seed)
    N = 16
    cell_px = size // N  # 64 px per 10cm -> 128px x 64px per brick!

    yy, xx = np.mgrid[0:size, 0:size]
    c = (xx // cell_px) % N
    r = (yy // cell_px) % N
    fx = (xx % cell_px) / float(cell_px)  # 0..1 within cell
    fy = (yy % cell_px) / float(cell_px)

    s = (c + r) % 4
    # Exact brick origin (bx, by) & normalized local brick coords (u in [0..2], v in [0..1])!
    # s==0: H left half  -> origin (c, r),           u = fx,       v = fy
    # s==1: H right half -> origin ((c-1)%N, r),     u = 1 + fx,   v = fy
    # s==2: V bot half   -> origin (c, r),           u = fy,       v = fx
    # s==3: V top half   -> origin (c, (r-1)%N),     u = 1 + fy,   v = fx
    bx = np.where(s == 1, (c - 1) % N, c)
    by = np.where(s == 3, (r - 1) % N, r)
    u = np.where(s == 0, fx, np.where(s == 1, 1.0 + fx, np.where(s == 2, fy, 1.0 + fy)))
    v = np.where((s == 0) | (s == 1), fy, fx)

    # Distance to nearest brick edge in meters-normalized units (u in [0..2], v in [0..1])
    du = np.minimum(u, 2.0 - u)
    dv = np.minimum(v, 1.0 - v)
    edge_d = np.minimum(du, dv)  # 0 at exact mortar line, up to 0.5 at brick center

    # Mortar groove + chamfered concrete paver bevel profile!
    joint_half = 0.036   # ~3.6mm half-joint -> ~7mm sandy gap between pavers
    bevel_w    = 0.095   # crisp ~6mm chamfered edge catching Bulawayo sunlight!
    # Smooth brick elevation (0.0 in sandy joint -> 1.0 on flat brick top)
    brick_h = np.clip((edge_d - joint_half) / (bevel_w - joint_half), 0.0, 1.0)
    brick_h = brick_h * brick_h * (3.0 - 2.0 * brick_h)  # smoothstep bevel
    is_mortar = (edge_d < joint_half + 0.012).astype(np.float32)

    # Per-brick deterministic color variation (warmth, lightness, occasional darker weathered paver!)
    brick_id = by * N + bx
    n_ids = N * N
    val_jitter = rng.normal(1.0, 0.055, size=n_ids).astype(np.float32)
    # ~14% noticeably darker/aged pavers just like 135020.jpg!
    aged_mask = rng.random(size=n_ids) < 0.14
    val_jitter[aged_mask] *= rng.uniform(0.80, 0.90, size=aged_mask.sum())
    tint_r = rng.normal(1.0, 0.028 if red_mode else 0.016, size=n_ids).astype(np.float32)
    tint_g = rng.normal(1.0, 0.022 if red_mode else 0.014, size=n_ids).astype(np.float32)
    tint_b = rng.normal(1.0, 0.026 if red_mode else 0.018, size=n_ids).astype(np.float32)

    br_val = val_jitter[brick_id]
    br_rgb = np.stack([
        base_rgb[0] * br_val * tint_r[brick_id],
        base_rgb[1] * br_val * tint_g[brick_id],
        base_rgb[2] * br_val * tint_b[brick_id],
    ], axis=-1)

    # Multi-scale seamless concrete grain + subtle macro weathering mottling
    macro_noise = periodic_fbm(size, freqs=(1, 2, 4, 8), weights=(0.35, 0.30, 0.22, 0.13), seed=seed + 1)
    fine_grain  = periodic_fbm(size, freqs=(16, 32, 64), weights=(0.45, 0.35, 0.20), seed=seed + 2)
    speckle     = rng.normal(0.0, 1.0, size=(size, size)).astype(np.float32)

    # Combine brick surface + subtle aggregate speckle + slight macro dusty mottle + sandy joint fill
    weather = (0.91 + 0.18 * macro_noise) * (0.94 + 0.12 * fine_grain)
    albedo = br_rgb * weather[:, :, None] + speckle[:, :, None] * 4.5

    # Slight edge dust highlight/darkening along bevel + warm sandy mortar in joints
    mortar_layer = mortar_rgb[None, None, :] * (0.85 + 0.30 * fine_grain[:, :, None])
    joint_blend = np.clip(1.0 - brick_h * 1.15, 0.0, 1.0)[:, :, None]
    albedo = albedo * (1.0 - joint_blend) + mortar_layer * joint_blend
    albedo = np.clip(albedo, 0, 255).astype(np.uint8)

    # Heightfield for crisp normal map (beveled brick + fine concrete micro-pits)
    height = brick_h * (0.88 + 0.09 * fine_grain + 0.03 * np.clip(speckle * 0.3 + 0.5, 0, 1))
    # Roughness: worn paver faces (~0.74-0.84), rough sandy joints (~0.96)
    rough = 0.74 + 0.10 * (1.0 - macro_noise) + 0.06 * fine_grain
    rough = rough * brick_h + 0.96 * (1.0 - brick_h)
    rough = np.clip(rough * 255.0, 0, 255).astype(np.uint8)

    # Save crisp 1024px JPEG Albedo + lean 512px Normal & Roughness maps (tiny GLB, razor sharp!)
    alb_img = Image.fromarray(albedo, "RGB")
    alb_img.save(TEX / f"{prefix}_albedo.jpg", quality=90, optimize=True)

    nrm_img = height_to_normal(height, strength=4.2).resize((norm_size, norm_size), Image.Resampling.LANCZOS)
    nrm_img.save(TEX / f"{prefix}_normal.jpg", quality=92, optimize=True)

    rgh_img = Image.fromarray(rough, "L").resize((norm_size, norm_size), Image.Resampling.LANCZOS)
    rgh_img.save(TEX / f"{prefix}_roughness.jpg", quality=88, optimize=True)
    return alb_img, nrm_img, rgh_img


def build_curb_pbr(size: int = 512):
    """Precast white-grey concrete curb blocks (0.80m block joints + drainage notches from 135020/135005!)."""
    rng = np.random.default_rng(303)
    noise = periodic_fbm(size, freqs=(2, 6, 16, 32), weights=(0.3, 0.3, 0.25, 0.15), seed=304)
    # 2 curb blocks per 1.60m tile -> seams at x = 0 and x = size//2
    xx = np.arange(size)[None, :]
    yy = np.arange(size)[:, None]
    d_seam = np.minimum(xx % (size // 2), (size // 2) - (xx % (size // 2)))
    h_seam = np.clip((d_seam - 2.0) / 5.0, 0.0, 1.0)
    # Signature recessed drainage notch pocket centered along top face of each curb block!
    cx_loc = (xx % (size // 2)) / float(size // 2)
    cy_loc = yy / float(size)
    notch = ((cx_loc > 0.28) & (cx_loc < 0.72) & (cy_loc > 0.36) & (cy_loc < 0.64)).astype(np.float32)
    height = h_seam * (1.0 - 0.32 * notch) * (0.92 + 0.08 * noise)

    base = np.array([204.0, 200.0, 192.0], dtype=np.float32)
    albedo = base[None, None, :] * (0.88 + 0.18 * noise[:, :, None]) * (0.76 + 0.24 * h_seam[:, :, None])
    albedo *= (1.0 - 0.14 * notch[:, :, None])
    albedo += rng.normal(0, 3.0, size=(size, size, 3))
    alb_img = Image.fromarray(np.clip(albedo, 0, 255).astype(np.uint8), "RGB")
    nrm_img = height_to_normal(height, strength=3.6)
    alb_img.save(TEX / "blvd_curb_albedo.jpg", quality=90, optimize=True)
    nrm_img.save(TEX / "blvd_curb_normal.jpg", quality=90, optimize=True)
    return alb_img, nrm_img


def build_grass_pbr(lawn_rgb: np.ndarray, prefix: str, dry_mix: float = 0.15, size: int = 512, seed: int = 404):
    """Natural Bulawayo kikuyu lawn / weathered roadside grass verge (zero flat plastic green!)."""
    rng = np.random.default_rng(seed)
    macro = periodic_fbm(size, freqs=(1, 2, 4, 8), weights=(0.38, 0.28, 0.20, 0.14), seed=seed)
    blades = periodic_fbm(size, freqs=(16, 32, 64), weights=(0.40, 0.35, 0.25), seed=seed + 1)
    speck = rng.normal(0, 5.0, size=(size, size, 3)).astype(np.float32)

    earth_rgb = np.array([138.0, 118.0, 92.0], dtype=np.float32)
    # Blend lush lawn green with realistic sun-dried grass & dusty Bulawayo earth patches!
    patch = np.clip((macro - (0.68 - dry_mix * 0.7)) * 3.0, 0.0, 1.0) * dry_mix * 2.2
    patch = np.clip(patch, 0.0, 0.85)[:, :, None]

    grass = lawn_rgb[None, None, :] * (0.78 + 0.42 * blades[:, :, None]) * (0.86 + 0.26 * macro[:, :, None])
    earth = earth_rgb[None, None, :] * (0.85 + 0.28 * blades[:, :, None])
    albedo = grass * (1.0 - patch) + earth * patch + speck
    alb_img = Image.fromarray(np.clip(albedo, 0, 255).astype(np.uint8), "RGB")
    alb_img.save(TEX / f"{prefix}_albedo.jpg", quality=88, optimize=True)

    rough = np.clip((0.86 + 0.10 * blades) * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(rough, "L").save(TEX / f"{prefix}_roughness.jpg", quality=85, optimize=True)
    return alb_img


def main():
    grey_rgb, red_rgb, lawn_rgb = sample_real_palette()
    mortar_grey = np.array([112.0, 106.0, 96.0], dtype=np.float32)
    mortar_red  = np.array([104.0, 90.0, 82.0], dtype=np.float32)

    g_alb, g_nrm, g_rgh = build_herringbone_pbr(grey_rgb, mortar_grey, "blvd_paver_grey", seed=101, red_mode=False)
    r_alb, r_nrm, r_rgh = build_herringbone_pbr(red_rgb,  mortar_red,  "blvd_paver_red",  seed=202, red_mode=True)
    c_alb, c_nrm        = build_curb_pbr(size=512)
    l_alb               = build_grass_pbr(lawn_rgb, "blvd_lawn",  dry_mix=0.14, seed=404)
    v_alb               = build_grass_pbr(lawn_rgb, "blvd_verge", dry_mix=0.52, seed=505)

    # Create clean 3x2 visual preview sheet for immediate inspection!
    tiles = [
        ("Grey Herringbone (20x10cm)", g_alb),
        ("Grey Paver Normal Map",      g_nrm),
        ("Red Border Herringbone",     r_alb),
        ("Precast Notched Curb",       c_alb),
        ("Front Campus Lawn",          l_alb),
        ("Library Roadside Verge",     v_alb),
    ]
    tw, th = 360, 280
    sheet = Image.new("RGB", (3 * tw, 2 * th), (12, 16, 24))
    dr = ImageDraw.Draw(sheet)
    for i, (lbl, im) in enumerate(tiles):
        r, c = divmod(i, 3)
        crop = im.resize((tw - 10, th - 32), Image.Resampling.LANCZOS)
        sheet.paste(crop, (c * tw + 5, r * th + 28))
        dr.rectangle([c*tw, r*th, (c+1)*tw, r*th + 24], fill=(18, 26, 38))
        dr.text((c*tw + 10, r*th + 6), lbl, fill=(94, 234, 212))
    out_sheet = REF / "boulevard_pbr_preview.jpg"
    sheet.save(out_sheet, quality=92)

    total_kb = sum(p.stat().st_size for p in TEX.glob("*.jpg")) / 1024.0
    print(f"Saved {len(list(TEX.glob('*.jpg')))} seamless Boulevard PBR maps ({total_kb:.1f} KB total) -> {TEX}")
    print(f"Saved preview sheet -> {out_sheet}")


if __name__ == "__main__":
    main()
