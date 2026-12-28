"""
build_v2_modular_greybox.py — NUST Technovation Centre + Pedestrian Boulevard + Unfinished NUST Library
Reality & Dimensions First (1:1 Metric Architectural Greybox, 10 Modular GLBs + Master .blend).

Coordinate System (Calibrated directly to Google Earth 2025-03-21, rotated -15.5 deg):
  Blender X (East+)  : 0.0m = Pedestrian Boulevard Centerline
                       Technovation Centre sits in X = -98m .. -10.5m
                       Unfinished NUST Library sits in X = +11.0m .. +106m
  Blender Y (North+) : -1.0m = Main Front Steps & Breezeway Centerline
                       Courtyard spans X = -63.5m .. -43.5m, Y = -10.5m .. +10.5m
                       South Roundabout centered at (X = +1.5m, Y = -88.0m)
  Blender Z (Up+)    : 0.00m = Boulevard / Plaza
                      -0.15m = Sunken Lower Courtyard (Chessboard)
                      +0.85m = Raised Courtyard Stage Plaza
                      +1.20m = Ground Floor & Overlook Veranda (+2.15m Short Brick Wall top)
                      +5.20m = Upper Floor Gallery
                      +9.20m = Concrete Roof Eave Slab
                     +11.40m = Elevated Steel Truss Canopy & Barrel Vault

Run via:
  /home/mphatic/development/blender/blender --background --python scripts/build_v2_modular_greybox.py
"""

import hashlib
import json
import math
import os
import time
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT       = Path(__file__).resolve().parent.parent
MOD_DIR    = ROOT / "exports" / "modules"
TEX_BLVD   = ROOT / "textures_v2" / "boulevard"
BLEND_OUT  = ROOT / "blender" / "technovation_v2_master.blend"
REF_DIR    = ROOT / "reference"
MOD_DIR.mkdir(parents=True, exist_ok=True)
BLEND_OUT.parent.mkdir(parents=True, exist_ok=True)
REF_DIR.mkdir(parents=True, exist_ok=True)


# ── Clean Scene & Semantic Architectural Greybox Palette (NO ugly photo-paste!) ──
MATS = {}
COLS = {}


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = 'METRIC'
    sc.unit_settings.scale_length = 1.0
    MATS.clear()
    COLS.clear()


def get_col(name: str):
    if name in COLS:
        return COLS[name]
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    COLS[name] = c
    return c


def link(obj, col_name: str):
    c = get_col(col_name)
    for old in list(obj.users_collection):
        old.objects.unlink(obj)
    c.objects.link(obj)
    return obj


def mat(name: str, rgba, roughness=0.68, metallic=0.0, alpha=1.0):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if alpha < 0.99:
        bsdf.inputs["Alpha"].default_value = alpha
        if hasattr(m, "blend_method"):
            m.blend_method = 'BLEND'
    MATS[name] = m
    return m


def make_pbr_mat(name: str, alb_file: str, nrm_file=None, rgh_file=None, base_rough=0.82, nrm_strength=0.85):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nodes, links = nt.nodes, nt.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = base_rough

    tc = nodes.new("ShaderNodeTexCoord")
    ta = nodes.new("ShaderNodeTexImage")
    ta.image = bpy.data.images.load(str(TEX_BLVD / alb_file), check_existing=True)
    ta.image.colorspace_settings.name = "sRGB"
    links.new(tc.outputs["UV"], ta.inputs["Vector"])
    links.new(ta.outputs["Color"], bsdf.inputs["Base Color"])

    if rgh_file and (TEX_BLVD / rgh_file).exists():
        tr = nodes.new("ShaderNodeTexImage")
        tr.image = bpy.data.images.load(str(TEX_BLVD / rgh_file), check_existing=True)
        tr.image.colorspace_settings.name = "Non-Color"
        links.new(tc.outputs["UV"], tr.inputs["Vector"])
        links.new(tr.outputs["Color"], bsdf.inputs["Roughness"])

    if nrm_file and (TEX_BLVD / nrm_file).exists():
        tn = nodes.new("ShaderNodeTexImage")
        tn.image = bpy.data.images.load(str(TEX_BLVD / nrm_file), check_existing=True)
        tn.image.colorspace_settings.name = "Non-Color"
        nmap = nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = nrm_strength
        links.new(tc.outputs["UV"], tn.inputs["Vector"])
        links.new(tn.outputs["Color"], nmap.inputs["Color"])
        links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    MATS[name] = m
    return m


def init_greybox_materials():
    # Step-by-step PBR Phase A: Pedestrian Boulevard ONLY (1:1 metric photo-sampled herringbone & curbs!)
    if (TEX_BLVD / "blvd_paver_grey_albedo.jpg").exists():
        make_pbr_mat("PBR_Blvd_Grey",  "blvd_paver_grey_albedo.jpg", "blvd_paver_grey_normal.jpg", "blvd_paver_grey_roughness.jpg", 0.80, 0.90)
        make_pbr_mat("PBR_Blvd_Red",   "blvd_paver_red_albedo.jpg",  "blvd_paver_red_normal.jpg",  "blvd_paver_red_roughness.jpg",  0.80, 0.90)
        make_pbr_mat("PBR_Blvd_Curb",  "blvd_curb_albedo.jpg",       "blvd_curb_normal.jpg",       None,                            0.74, 0.75)
        make_pbr_mat("PBR_Blvd_Lawn",  "blvd_lawn_albedo.jpg",       None,                         "blvd_lawn_roughness.jpg",       0.92, 0.0)
        make_pbr_mat("PBR_Blvd_Verge", "blvd_verge_albedo.jpg",      None,                         "blvd_verge_roughness.jpg",      0.94, 0.0)

    # Refined Architectural Scale-Model Semantic Tones (Modules 02..10 stay clean greybox until their turn!)
    mat("GB_SiteGround",    (0.68, 0.65, 0.60, 1.0), roughness=0.92)
    mat("GB_Asphalt",       (0.20, 0.21, 0.23, 1.0), roughness=0.88)
    mat("GB_BoulevardGrey", (0.58, 0.56, 0.54, 1.0), roughness=0.82)
    mat("GB_BoulevardRed",  (0.56, 0.34, 0.28, 1.0), roughness=0.84)
    mat("GB_Lawn",          (0.32, 0.44, 0.28, 1.0), roughness=0.92)
    mat("GB_Turf",          (0.16, 0.44, 0.20, 1.0), roughness=0.88)
    mat("GB_Gravel",        (0.76, 0.72, 0.64, 1.0), roughness=0.90)
    mat("GB_WhiteSphere",   (0.92, 0.91, 0.88, 1.0), roughness=0.55)

    # Architectural Structure (Clean muted realism — distinguishes structure at a glance)
    mat("GB_Plaster",       (0.86, 0.84, 0.79, 1.0), roughness=0.72)
    mat("GB_Concrete",      (0.66, 0.66, 0.65, 1.0), roughness=0.78)
    mat("GB_ConcreteDark",  (0.42, 0.43, 0.44, 1.0), roughness=0.82)
    mat("GB_TileFloor",     (0.75, 0.75, 0.73, 1.0), roughness=0.45)
    mat("GB_PaverLower",    (0.56, 0.57, 0.59, 1.0), roughness=0.80)
    mat("GB_BrickWall",     (0.62, 0.34, 0.24, 1.0), roughness=0.82)
    mat("GB_BlackPlinth",   (0.11, 0.12, 0.13, 1.0), roughness=0.28, metallic=0.12)
    mat("GB_YellowAccent",  (0.84, 0.62, 0.14, 1.0), roughness=0.52)
    mat("GB_TealFrame",     (0.06, 0.44, 0.45, 1.0), roughness=0.35, metallic=0.55)
    mat("GB_Glass",         (0.16, 0.38, 0.42, 1.0), roughness=0.12, metallic=0.10, alpha=0.46)
    mat("GB_RoofSilver",    (0.74, 0.77, 0.80, 1.0), roughness=0.38, metallic=0.55)
    mat("GB_RoofBlue",      (0.12, 0.26, 0.52, 1.0), roughness=0.42, metallic=0.35)
    mat("GB_Steel",         (0.32, 0.35, 0.38, 1.0), roughness=0.35, metallic=0.72)
    mat("GB_SteelBright",   (0.78, 0.80, 0.82, 1.0), roughness=0.22, metallic=0.88)
    mat("GB_ChessWhite",    (0.88, 0.87, 0.84, 1.0), roughness=0.65)
    mat("GB_ChessDark",     (0.24, 0.26, 0.28, 1.0), roughness=0.65)
    mat("GB_PlaquePale",    (0.84, 0.82, 0.78, 1.0), roughness=0.45)
    mat("GB_CrestBlue",     (0.16, 0.46, 0.72, 1.0), roughness=0.35)
    mat("GB_LibConcrete",   (0.48, 0.49, 0.47, 1.0), roughness=0.88)
    mat("GB_LibBrick",      (0.50, 0.27, 0.20, 1.0), roughness=0.90)
    mat("GB_LibShadowVoid", (0.14, 0.15, 0.16, 1.0), roughness=0.95)
    mat("GB_TreeFoliage",   (0.14, 0.30, 0.15, 1.0), roughness=0.92)
    mat("GB_TreeTrunk",     (0.32, 0.24, 0.18, 1.0), roughness=0.90)
    mat("GB_DrainGrate",    (0.42, 0.24, 0.18, 1.0), roughness=0.72)


# ── Clean Metric Geometry Primitives ─────────────────────────────────────────────
def add_box(name, center, size, mname, col, rot=(0.0, 0.0, 0.0), uv_scale: float = 0.0):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = size
    for v in bm.verts:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz
    if uv_scale > 0.0:
        uv_layer = bm.loops.layers.uv.new("UVMap")
        cx, cy, cz = center
        for f in bm.faces:
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            for loop in f.loops:
                co = loop.vert.co
                # World-anchored metric UVs so adjacent red & grey herringbone strips align brick-for-brick!
                if az >= ax and az >= ay:
                    u, v = (cx + co.x) / uv_scale, (cy + co.y) / uv_scale
                elif ax >= ay:
                    u, v = (cy + co.y) / uv_scale, (cz + co.z) / uv_scale
                else:
                    u, v = (cx + co.x) / uv_scale, (cz + co.z) / uv_scale
                loop[uv_layer].uv = (u, v)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = center
    obj.rotation_euler = rot
    obj.data.materials.append(MATS[mname])
    return link(obj, col)


def add_cyl(name, center, r1, r2, h, mname, col, segs=20, rot=(0.0, 0.0, 0.0)):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=h)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = center
    obj.rotation_euler = rot
    obj.data.materials.append(MATS[mname])
    return link(obj, col)


def add_ico(name, center, radius, mname, col, subdiv=2):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = center
    obj.data.materials.append(MATS[mname])
    return link(obj, col)


def add_poly_extrude(name, pts_2d, z_bot, z_top, mname, col):
    """Create a clean manifold extruded 2D polygon from z_bot to z_top."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bot_v = [bm.verts.new((x, y, z_bot)) for (x, y) in pts_2d]
    top_v = [bm.verts.new((x, y, z_top)) for (x, y) in pts_2d]
    bm.verts.ensure_lookup_table()
    # Bottom face (reversed) & top face
    bm.faces.new(list(reversed(bot_v)))
    bm.faces.new(top_v)
    n = len(pts_2d)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bot_v[i], bot_v[j], top_v[j], top_v[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(MATS[mname])
    return link(obj, col)


def add_ring_sector(name, cx, cy, r_in, r_out, a_start_deg, a_end_deg, z_bot, z_top, segs, mname, col):
    """Build a crisp manifold curved arc/sector block between r_in..r_out and a_start..a_end."""
    pts = []
    for i in range(segs + 1):
        a = math.radians(a_start_deg + (a_end_deg - a_start_deg) * (i / segs))
        pts.append((cx + math.cos(a) * r_out, cy + math.sin(a) * r_out))
    for i in range(segs, -1, -1):
        a = math.radians(a_start_deg + (a_end_deg - a_start_deg) * (i / segs))
        pts.append((cx + math.cos(a) * r_in, cy + math.sin(a) * r_in))
    return add_poly_extrude(name, pts, z_bot, z_top, mname, col)


def add_column(prefix, x, y, z_bot, height, col, black_plinth=True, w=0.52):
    add_box(f"{prefix}_Shaft", (x, y, z_bot + height * 0.5), (w, w, height), "GB_Plaster", col)
    if black_plinth:
        add_box(f"{prefix}_Plinth", (x, y, z_bot + 0.55), (w + 0.06, w + 0.06, 1.10), "GB_BlackPlinth", col)


def add_glass_bay(prefix, p1, p2, z_bot, height, mullions, col, transom_z=2.35):
    x1, y1 = p1
    x2, y2 = p2
    dx, dy = x2 - x1, y2 - y1
    L = math.hypot(dx, dy)
    ang = math.atan2(dy, dx)
    cx, cy = (x1 + x2) * 0.5, (y1 + y2) * 0.5
    add_box(f"{prefix}_Glass", (cx, cy, z_bot + height * 0.5), (L - 0.08, 0.04, height - 0.08), "GB_Glass", col, (0, 0, ang))
    for tag, zh in [("Bot", 0.04), ("Mid", transom_z), ("Top", height - 0.04)]:
        if zh < height - 0.15 or tag != "Mid":
            add_box(f"{prefix}_Rail_{tag}", (cx, cy, z_bot + zh), (L, 0.09, 0.09), "GB_TealFrame", col, (0, 0, ang))
    if height > 5.0:
        add_box(f"{prefix}_Rail_Upper", (cx, cy, z_bot + 4.35), (L, 0.10, 0.10), "GB_TealFrame", col, (0, 0, ang))
        add_box(f"{prefix}_Rail_Upper2", (cx, cy, z_bot + 6.35), (L, 0.10, 0.10), "GB_TealFrame", col, (0, 0, ang))
    for i in range(mullions + 1):
        t = i / max(1, mullions)
        add_box(f"{prefix}_Mul_{i}", (x1 + dx * t, y1 + dy * t, z_bot + height * 0.5),
                (0.08, 0.10, height + 0.01), "GB_TealFrame", col, (0, 0, ang))


def add_teal_railing(prefix, p1, p2, z_bot, col, height=1.05):
    x1, y1 = p1
    x2, y2 = p2
    dx, dy = x2 - x1, y2 - y1
    L = math.hypot(dx, dy)
    ang = math.atan2(dy, dx)
    cx, cy = (x1 + x2) * 0.5, (y1 + y2) * 0.5
    add_box(f"{prefix}_Top", (cx, cy, z_bot + height), (L, 0.055, 0.055), "GB_SteelBright", col, (0, 0, ang))
    for idx, f in enumerate([0.22, 0.42, 0.62, 0.82]):
        add_box(f"{prefix}_Bar_{idx}", (cx, cy, z_bot + height * f), (L, 0.026, 0.026), "GB_TealFrame", col, (0, 0, ang))
    posts = max(2, int(round(L / 2.2)) + 1)
    for i in range(posts):
        t = i / (posts - 1)
        add_box(f"{prefix}_Post_{i}", (x1 + dx * t, y1 + dy * t, z_bot + height * 0.5),
                (0.045, 0.045, height), "GB_TealFrame", col, (0, 0, ang))


# ── Constants (Verified from Google Earth + Photo Tile Counts!) ──────────────────
Z_PLAZA   =  0.00
Z_SUNKEN  = -0.55  # Sunken North front lightwell veranda (134922 / 134926!)
Z_LOWER   = -0.15  # Sunken Chessboard Courtyard level
Z_STAGE   =  0.85  # Raised Concrete Stage Plaza (+1.00m above chessboard via 5 steps)
Z_GROUND  =  1.20  # Main Ground Floor, Breezeway & East Overlook Veranda
Z_UPPER   =  5.00  # Upper 1st Floor Gallery
Z_THIRD   =  8.60  # 3rd-Floor Attic Wall Band on East Main Frontage (135012!)
Z_ROOF    =  9.20  # Courtyard Concrete Roof Eave Slab
Z_EAST_TOP= 12.20  # Top of 3-Storey East Main Frontage + Clerestory Strip (135012!)
Z_CANOPY  = 11.40  # Elevated Open-Air Steel Truss Canopy

Y_ENTRY   = -1.00  # Exact centerline of 7.21m Front Steps & 5.2m Breezeway!


def add_campus_tree(prefix, x, y, col, trunk_h=2.8, crown_r=3.2):
    add_cyl(f"{prefix}_Trunk", (x, y, trunk_h * 0.5), 0.24, 0.16, trunk_h, "GB_TreeTrunk", col, segs=8)
    add_ico(f"{prefix}_CrownA", (x, y, trunk_h + crown_r * 0.65), crown_r, "GB_TreeFoliage", col, subdiv=1)
    add_ico(f"{prefix}_CrownB", (x + crown_r * 0.45, y - crown_r * 0.3, trunk_h + crown_r * 0.42), crown_r * 0.72, "GB_TreeFoliage", col, subdiv=1)
    add_ico(f"{prefix}_CrownC", (x - crown_r * 0.42, y + crown_r * 0.35, trunk_h + crown_r * 0.50), crown_r * 0.68, "GB_TreeFoliage", col, subdiv=1)


# ── MODULE 01: Site, Pedestrian Boulevard, Roundabout & White-Sphere Garden ──────
def build_mod_01():
    col = "01_site_boulevard_roundabout"
    # Clean calibrated base ground slab (sits slightly below Z=0 so satellite overlay can toggle cleanly at Z=0.015!)
    add_box("Site_Base_Ground", (0.0, -8.0, -0.30), (250.0, 210.0, 0.48), "GB_SiteGround", col)

    # ── PEDESTRIAN BOULEVARD: REAL 1:1 PBR COFFERED HERRINGBONE PAVERS & PRECAST CURBS (135020 / 135005(1)!) ──
    # Tile scale = 1.60m exact -> every brick is literally 20cm x 10cm, world-UV aligned across grey/red borders!
    m_grey  = "PBR_Blvd_Grey"  if "PBR_Blvd_Grey"  in MATS else "GB_BoulevardGrey"
    m_red   = "PBR_Blvd_Red"   if "PBR_Blvd_Red"   in MATS else "GB_BoulevardRed"
    m_curb  = "PBR_Blvd_Curb"  if "PBR_Blvd_Curb"  in MATS else "GB_Concrete"
    m_lawn  = "PBR_Blvd_Lawn"  if "PBR_Blvd_Lawn"  in MATS else "GB_Lawn"
    m_verge = "PBR_Blvd_Verge" if "PBR_Blvd_Verge" in MATS else "GB_Gravel"

    # Outer narrow light-grey herringbone sidewalk edges (0.95m each side) + central grey herringbone spine (5.0m)
    add_box("Ped_Boulevard_EdgeW",   (-2.60, 8.5, -0.020), (0.96, 125.0, 0.06), m_grey, col, uv_scale=1.60)
    add_box("Ped_Boulevard_EdgeE",   ( 5.60, 8.5, -0.020), (0.96, 125.0, 0.06), m_grey, col, uv_scale=1.60)
    add_box("Ped_Boulevard_Center",  ( 1.50, 8.5, -0.020), (5.16, 125.0, 0.06), m_grey, col, uv_scale=1.60)

    # Longitudinal dusty terracotta-red herringbone border bands (1.06m wide each side)
    add_box("Ped_Boulevard_RedL",    (-1.60, 8.5, -0.016), (1.06, 125.0, 0.06), m_red, col, uv_scale=1.60)
    add_box("Ped_Boulevard_RedR",    ( 4.60, 8.5, -0.016), (1.06, 125.0, 0.06), m_red, col, uv_scale=1.60)

    # Transverse red-paver cross-bands every 6.40m (exact coffered rectangle rhythm from 135005(1) & 135803!)
    for ci, cy in enumerate([round(-51.4 + k * 6.4, 2) for k in range(19)]):
        add_box(f"Ped_Boulevard_Cross_{ci:02d}", (1.50, cy, -0.014), (5.20, 1.04, 0.06), m_red, col, uv_scale=1.60)

    # 3D Precast Notched White-Grey Concrete Curb Stones lining BOTH sides of Pedestrian Boulevard (135020 / 135005!)
    add_box("Ped_Boulevard_CurbE",   ( 6.18, 8.5,  0.040), (0.20, 125.0, 0.14), m_curb, col, uv_scale=1.60)
    add_box("Ped_Boulevard_CurbWN",  (-3.18, 37.5, 0.040), (0.20,  66.5, 0.14), m_curb, col, uv_scale=1.60)
    add_box("Ped_Boulevard_CurbWS",  (-3.18,-29.5, 0.040), (0.20,  49.5, 0.14), m_curb, col, uv_scale=1.60)

    # Weathered Bulawayo grass & dry-earth roadside verge on the Unfinished Library side (135005(1)!)
    add_box("Ped_Boulevard_VergeE",  ( 8.60, 4.0, -0.025), (4.6, 114.0, 0.05), m_verge, col, uv_scale=4.50)

    # Front Entrance 7.21m Red-Framed Herringbone Approach Walkway (exact match to 135012 & 134958!)
    add_box("Entrance_Walk_Center",  (-6.8, Y_ENTRY,       -0.016), (7.5, 5.20, 0.06), m_grey, col, uv_scale=1.60)
    add_box("Entrance_Walk_RedN",    (-6.8, Y_ENTRY + 3.10,-0.012), (7.5, 1.00, 0.06), m_red,  col, uv_scale=1.60)
    add_box("Entrance_Walk_RedS",    (-6.8, Y_ENTRY - 3.10,-0.012), (7.5, 1.00, 0.06), m_red,  col, uv_scale=1.60)
    add_box("Entrance_Walk_RedMid",  (-5.2, Y_ENTRY,       -0.011), (1.05,5.20, 0.06), m_red,  col, uv_scale=1.60)

    # North & South Front Green Lawn Strips w/ Real Bulawayo Lawn PBR & Concrete Curbs!
    add_box("Front_Lawn_North",      (-6.2,  22.8, 0.02), (5.8, 27.0, 0.08), m_lawn, col, uv_scale=4.20)
    add_box("Front_Lawn_NorthCurbS", (-6.2,   9.2, 0.05), (5.9, 0.18, 0.14), m_curb, col, uv_scale=1.60)
    add_box("Front_Lawn_South",      (-6.4, -17.5, 0.02), (6.0, 22.0, 0.08), m_lawn, col, uv_scale=4.20)
    add_box("Front_Lawn_SouthCurbN", (-6.4,  -6.4, 0.05), (6.1, 0.18, 0.14), m_curb, col, uv_scale=1.60)
    add_box("Front_Walk_NorthLink",  (-6.4,  41.5,-0.018),(6.4, 11.0, 0.06), m_grey, col, uv_scale=1.60)

    # Iconic North-End Cream Breeze-Block Screen Wall ('TOILETS' zone), Utility Kiosk, Curved Lawn Island & Trees (135128 / 135803!)
    wx_s, wy_s = -8.6, 48.2
    add_box("North_ScreenWall_Main",   (wx_s, wy_s, 1.38), (6.8, 0.28, 2.76), "GB_Plaster", col)
    add_box("North_ScreenWall_Yellow", (wx_s, wy_s, 0.20), (6.86, 0.34, 0.40), "GB_YellowAccent", col)
    add_box("North_ScreenWall_Cap",    (wx_s, wy_s, 2.80), (7.0, 0.42, 0.10), "GB_Concrete", col)
    for row_i, bz in enumerate([1.72, 2.16]):
        n_cuts = 10 if row_i == 0 else 9
        for ci in range(n_cuts):
            bx = wx_s - 2.6 + (ci + (0.5 if row_i == 1 else 0.0)) * 0.56
            add_box(f"ScreenWall_Cut_{row_i}_{ci}", (bx, wy_s, bz), (0.24, 0.32, 0.24), "GB_LibShadowVoid", col, (0, math.radians(45), 0))
    add_box("North_UtilityBox_Body",   (-4.4, 45.8, 0.78), (1.35, 1.15, 1.56), "GB_Plaster", col)
    add_box("North_UtilityBox_Yellow", (-4.4, 45.8, 0.18), (1.40, 1.20, 0.36), "GB_YellowAccent", col)
    add_box("North_UtilityBox_Door",   (-3.70, 45.8, 0.74), (0.06, 0.65, 1.15), "GB_Concrete", col)
    add_box("North_Boulevard_Island",  (-7.4, 57.5, 0.04), (6.2, 13.0, 0.10), m_lawn, col, uv_scale=4.20)
    add_cyl("North_Island_Nose",       (-7.4, 51.0, 0.036), 3.1, 3.1, 0.092, m_lawn, col, segs=18)
    add_campus_tree("NorthBlvd_Tree_1", -6.2, 54.5, col, trunk_h=3.2, crown_r=4.2)
    add_campus_tree("NorthBlvd_Tree_2", -8.8, 60.5, col, trunk_h=3.0, crown_r=3.8)
    add_campus_tree("NorthBlvd_Tree_3", 12.0, 52.0, col, trunk_h=2.8, crown_r=3.4)
    for si, (sx, sy, sr) in enumerate([(-8.6, 3.2, 0.65), (-9.6, 3.5, 0.78), (-7.8, 3.4, 0.52)]):
        add_ico(f"Entry_Shrub_N_{si}", (sx, sy, sr * 0.7), sr, "GB_TreeFoliage", col, subdiv=1)

    # South Circular NUST Roundabout (Center X=+1.5m, Y=-88.0m, R_out=30.5m, R_in=21.5m!)
    add_ring_sector("Roundabout_RoadRing", 1.5, -88.0, 21.2, 30.5, 0, 359.5, -0.03, 0.03, 40, "GB_Asphalt", col)
    add_cyl("Roundabout_Island", (1.5, -88.0, 0.04), 20.8, 20.8, 0.12, "GB_BoulevardRed", col, segs=36)
    for k in range(4):
        a0 = k * 90 + 18
        add_ring_sector(f"Roundabout_GreenWedge_{k}", 1.5, -88.0, 5.5, 19.6, a0, a0 + 36, 0.08, 0.12, 8, "GB_Lawn", col)
    add_cyl("Roundabout_CenterHub", (1.5, -88.0, 0.09), 5.6, 5.6, 0.10, "GB_Concrete", col, segs=24)

    # Southern Campus Road (Library Crescent sweeping WNW past SW Technovation wing!)
    add_box("Road_Library_Crescent", (-62.0, -51.0, -0.01), (102.0, 11.0, 0.06), "GB_Asphalt", col, (0, 0, math.radians(-30.0)))
    add_box("Road_Roundabout_Stem",  (  1.5, -56.5, -0.01), (  8.5, 12.0, 0.06), "GB_Asphalt", col)

    # SE Triangular White-Sphere Garden (Exact match to 132543..132853 upper balcony photos!)
    add_poly_extrude("WhiteSphere_Garden_Pad", [
        (-31.0, -58.5), (-3.5, -57.5), (-3.5, -31.5), (-13.0, -33.0), (-26.5, -45.0)
    ], -0.01, 0.06, "GB_Gravel", col)
    # Iconic ornamental white stone spheres dotted across the triangular garden!
    spheres = [
        (-7.5, -36), (-11.5, -38), (-15.5, -41), (-8.0, -42), (-12.5, -44), (-18.0, -45),
        (-22.5, -48), (-9.0, -48), (-14.5, -49), (-20.0, -51), (-26.0, -52), (-7.0, -53),
        (-12.5, -54), (-18.5, -55), (-24.5, -56), (-29.0, -56), (-16.0, -46), (-10.5, -51),
    ]
    for i, (sx, sy) in enumerate(spheres):
        add_ico(f"Garden_WhiteSphere_{i:02d}", (sx, sy, 0.44), 0.44, "GB_WhiteSphere", col, subdiv=1)


# ── MODULE 02: Technovation 3-Storey East Entrance Wing, Sunken North Veranda & Short Wall ──
def build_mod_02():
    col = "02_tech_east_entrance_wing"

    # 1. 7.21m Wide Flush Front Terrazzo Entrance Steps (X = -11.0 .. -7.2m, Y = -4.6 .. +2.6m, 9 steps -> Z=1.20m)
    # Exact match to 135012 & 134934: NO bulky brick cheek walls! Steps sit cleanly flush with cream podium & plaque!
    n_steps = 9
    x_bot, x_top = -7.2, -11.0
    for i in range(n_steps):
        frac = (i + 1) / n_steps
        step_z = Z_GROUND * frac
        dx = (x_bot - x_top) / n_steps
        xc = x_bot - (i + 0.5) * dx
        add_box(f"Front_Step_{i+1:02d}", (xc, Y_ENTRY, step_z * 0.5), (dx + 0.03, 7.21, step_z), "GB_TileFloor", col)

    # Center stainless handrail up the front steps
    r_len = math.hypot(x_bot - x_top, Z_GROUND)
    r_pitch = math.atan2(Z_GROUND, x_bot - x_top)
    add_cyl("Front_Step_Handrail", (-9.1, Y_ENTRY, Z_GROUND * 0.5 + 0.92), 0.028, 0.028, r_len,
            "GB_SteelBright", col, segs=10, rot=(0.0, math.pi * 0.5 + r_pitch, 0.0))
    for idx, rx in enumerate([-7.3, -9.1, -10.8]):
        rz = Z_GROUND * ((x_bot - rx) / (x_bot - x_top))
        add_cyl(f"Front_Rail_Post_{idx}", (rx, Y_ENTRY, rz + 0.46), 0.024, 0.024, 0.92, "GB_SteelBright", col, segs=8)

    # Low Brick Commemorative Granite Opening Plaque Pedestal nestled cleanly at South-left corner of steps (134934 & 135012!)
    add_box("Opening_Plaque_Base", (-8.1, Y_ENTRY - 4.18, 0.50), (0.95, 1.10, 1.00), "GB_BrickWall", col)
    add_box("Opening_Plaque_Cap",  (-8.1, Y_ENTRY - 4.18, 1.04), (1.04, 1.18, 0.08), "GB_Concrete", col)
    add_box("Opening_Plaque_Stone",(-8.1, Y_ENTRY - 4.18, 1.14), (0.62, 0.86, 0.05), "GB_BlackPlinth", col, (0.0, math.radians(-20), 0.0))

    # 2. East Front Colonnade SPLIT REALITY (South Raised Veranda +1.20m vs Sunken North Lower Veranda -0.55m! 134922/134926!)
    # A) Raised Entry Landing + South Front Veranda (Y = -28.0 .. +2.8m, Z = +1.20m)
    add_box("East_Podium_South",    (-12.4, -12.6, Z_GROUND * 0.5), (3.8, 30.8, Z_GROUND), "GB_Plaster", col)
    add_box("East_Colonnade_South", (-12.4, -12.6, Z_GROUND - 0.04), (3.8, 30.8, 0.08), "GB_TileFloor", col)
    add_box("East_YellowPlinth_S",  (-10.46, -16.4, 0.30), (0.10, 23.6, 0.60), "GB_YellowAccent", col)
    add_teal_railing("EastGround_Rail_S", (-10.9, -27.0), (-10.9, -4.7), Z_GROUND, col)

    # B) Short Red-Brick Overlook Parapet on North Side of Entrance Porch (134922 & 134926 foreground!)
    add_box("NorthPorch_ShortBrick",  (-12.5, 2.75, Z_GROUND + 0.44), (3.4, 0.28, 0.88), "GB_BrickWall", col)
    add_box("NorthPorch_ShortCoping", (-12.5, 2.75, Z_GROUND + 0.92), (3.5, 0.36, 0.10), "GB_Concrete", col)
    add_box("NorthPorch_DropWall",    (-12.5, 2.82, (Z_SUNKEN + Z_GROUND) * 0.5), (3.6, 0.24, Z_GROUND - Z_SUNKEN), "GB_Plaster", col)

    # C) SUNKEN NORTH LOWER VERANDA & SECONDARY 8-STEP STAIRCASE (Y = +2.8 .. +38.0m, Z = -0.55m! Exact 134922/134926!)
    add_box("East_SunkenVeranda_Floor", (-12.4, 20.4, Z_SUNKEN - 0.10), (4.2, 35.4, 0.20), "GB_TileFloor", col)
    add_box("East_SunkenDrain_Grate",   (-11.45, 20.4, Z_SUNKEN + 0.01), (0.38, 35.0, 0.03), "GB_DrainGrate", col)
    add_box("East_NorthLawn_RetWall",   (-9.95, 23.6, (Z_SUNKEN + 0.55) * 0.5), (0.32, 28.8, 0.55 - Z_SUNKEN), "GB_ConcreteDark", col)
    add_box("East_NorthLawn_RetCap",    (-9.95, 23.6, 0.58), (0.40, 29.0, 0.08), "GB_Concrete", col)
    for si in range(8):
        u = (si + 1) / 8.0
        sx = -8.2 - si * 0.36
        sz = 0.0 - u * (0.0 - Z_SUNKEN)
        add_box(f"NorthSunken_Step_{si+1}", (sx, 6.4, (Z_SUNKEN + sz) * 0.5), (0.38, 5.2, max(0.06, sz - Z_SUNKEN + 0.06)), "GB_TileFloor", col)

    # 3. MONUMENTAL 2-STOREY CREAM COLONNADE PIERS + SOLID 3RD-FLOOR PAIRED-WINDOW ATTIC BAND (Exact 135012.jpg!)
    col_ys = [-27.0, -20.5, -14.0, -7.5, -4.6, 2.7, 9.2, 15.6, 22.0, 28.4, 34.8]
    for i, cy in enumerate(col_ys):
        if cy > 3.0:
            add_box(f"EastFront_ColN_{i:02d}_Yellow", (-10.9, cy, Z_SUNKEN + 0.24), (0.70, 0.70, 0.48), "GB_YellowAccent", col)
            add_box(f"EastFront_ColN_{i:02d}_Shaft",  (-10.9, cy, (Z_SUNKEN + Z_THIRD) * 0.5), (0.64, 0.64, Z_THIRD - Z_SUNKEN), "GB_Plaster", col)
            add_box(f"EastFront_ColN_{i:02d}_Black",  (-10.9, cy, Z_SUNKEN + 1.55), (0.70, 0.70, 1.15), "GB_BlackPlinth", col)
        else:
            add_column(f"EastFront_Col_{i:02d}", -10.9, cy, Z_GROUND, Z_THIRD - Z_GROUND, col, black_plinth=True, w=0.64)

    # Solid Cream 3rd-Floor Attic Facade Wall (Z = 8.6m -> 11.45m, X = -10.9m) + Paired Square Turquoise Windows (135012!)
    add_box("EastFacade_3rdFloor_Wall", (-10.9, 5.5, (Z_THIRD + 11.45) * 0.5), (0.64, 68.0, 11.45 - Z_THIRD), "GB_Plaster", col)
    add_box("EastFacade_Clerestory",    (-11.1, 5.5, 11.85), (0.36, 67.6, 0.80), "GB_Glass", col)
    add_box("EastFacade_ClerestoryTop", (-10.9, 5.5, 12.26), (0.68, 68.2, 0.14), "GB_TealFrame", col)
    for i in range(len(col_ys) - 1):
        y1, y2 = col_ys[i], col_ys[i + 1]
        if (y2 - y1) < 4.5:
            continue
        ym = (y1 + y2) * 0.5
        for side_s, dy in [("A", -1.25), ("B", 1.25)]:
            wy = ym + dy
            add_glass_bay(f"East3rd_Win_{i}_{side_s}", (-10.56, wy - 0.85), (-10.56, wy + 0.85), 9.25, 1.65, 2, col, transom_z=0.82)

    # 4. OPEN 3-STOREY YELLOW-CROWNED NORTH GABLE PORTAL FRAME (Y = +38.0 .. +44.5m! Exact match to 135803 @13s!)
    for ci, gx in enumerate([-10.9, -16.8, -22.8, -29.8]):
        add_box(f"NorthGable_Pier_{ci}", (gx, 43.2, (Z_SUNKEN + Z_EAST_TOP) * 0.5), (0.72, 0.72, Z_EAST_TOP - Z_SUNKEN), "GB_Plaster", col)
    add_box("NorthGable_YellowCrown",   (-20.3, 43.2, Z_EAST_TOP - 0.32), (19.8, 0.82, 0.68), "GB_YellowAccent", col)
    add_box("NorthGable_YellowSideE",   (-10.9, 40.5, Z_EAST_TOP - 0.32), (0.82, 6.2, 0.68), "GB_YellowAccent", col)
    add_box("NorthGable_Slab_G",        (-20.3, 40.5, Z_GROUND - 0.12),   (19.4, 5.8, 0.24), "GB_Plaster", col)
    add_box("NorthGable_Slab_U",        (-20.3, 40.5, Z_UPPER  - 0.12),   (19.4, 5.8, 0.24), "GB_Plaster", col)
    add_box("NorthGable_Slab_3",        (-20.3, 40.5, Z_THIRD  - 0.12),   (19.4, 5.8, 0.24), "GB_Plaster", col)
    add_box("NorthGable_YellowBand_U",  (-20.3, 43.35, Z_UPPER - 0.12),   (19.2, 0.12, 0.28), "GB_YellowAccent", col)
    add_box("NorthGable_YellowBand_3",  (-20.3, 43.35, Z_THIRD - 0.12),   (19.2, 0.12, 0.28), "GB_YellowAccent", col)
    add_box("NorthGable_RecessedBrick", (-20.3, 38.2, Z_EAST_TOP * 0.5),  (18.6, 0.45, Z_EAST_TOP), "GB_BrickWall", col)
    add_teal_railing("NorthGable_Rail_G", (-29.4, 43.0), (-11.3, 43.0), Z_GROUND, col)
    add_teal_railing("NorthGable_Rail_U", (-29.4, 43.0), (-11.3, 43.0), Z_UPPER,  col)
    add_teal_railing("NorthGable_Rail_3", (-29.4, 43.0), (-11.3, 43.0), Z_THIRD,  col)

    # 5. Main Double-Height Entrance Breezeway (X = -39.5 .. -14.2m, Y = -3.6 .. +1.6m -> 5.2m clear width!)
    add_box("Breezeway_Floor", (-26.85, Y_ENTRY, Z_GROUND * 0.5), (25.6, 5.4, Z_GROUND), "GB_TileFloor", col)
    add_box("Breezeway_SlopedCeiling", (-26.85, Y_ENTRY, 7.55), (25.8, 5.6, 0.24), "GB_Plaster", col, (0.0, math.radians(4.8), 0.0))

    wall_h = Z_ROOF - Z_GROUND
    add_box("Breezeway_Wall_N_Main", (-26.85, Y_ENTRY + 2.80, Z_GROUND + wall_h * 0.5), (25.4, 0.36, wall_h), "GB_BrickWall", col)
    for bi, bz in enumerate([2.45, 3.65, 4.85]):
        add_box(f"Breezeway_Band_N_{bi}", (-26.85, Y_ENTRY + 2.60, bz), (25.2, 0.06, 0.14), "GB_Concrete", col)
    add_glass_bay("Breezeway_Win_NE", (-18.4, Y_ENTRY + 2.58), (-14.8, Y_ENTRY + 2.58), Z_GROUND, 3.45, 3, col)

    # 100% REAL 3D 'TECHNOVATION CENTRE' MONUMENT WALL (X = -26.5 .. -21.0m on North Breezeway Wall!)
    for ri in range(16):
        rx = -25.4 + ri * 0.27
        bot_z = Z_GROUND + 0.35 + max(0, ri - 2) * 0.105
        top_z = Z_GROUND + 2.68
        h_rib = max(0.45, top_z - bot_z)
        add_box(f"Monument_Rib_{ri:02d}", (rx, Y_ENTRY + 2.52, bot_z + h_rib * 0.5), (0.10, 0.12, h_rib), "GB_Steel", col)
    add_box("Monument_TitleSlab", (-26.05, Y_ENTRY + 2.48, Z_GROUND + 1.50), (1.05, 0.08, 2.38), "GB_ConcreteDark", col)
    add_box("Monument_DiagBar1",  (-26.05, Y_ENTRY + 2.43, Z_GROUND + 1.45), (0.98, 0.03, 0.06), "GB_Plaster", col, (0, math.radians(52), 0))
    add_box("Monument_DiagBar2",  (-26.05, Y_ENTRY + 2.43, Z_GROUND + 1.15), (0.82, 0.03, 0.06), "GB_Plaster", col, (0, math.radians(-46), 0))
    add_box("Monument_CenterPlaque", (-23.45, Y_ENTRY + 2.44, Z_GROUND + 1.92), (1.85, 0.05, 1.05), "GB_PlaquePale", col)
    add_box("Monument_NUSTCrest", (-21.65, Y_ENTRY + 2.44, Z_GROUND + 2.02), (0.72, 0.06, 0.92), "GB_CrestBlue", col)

    add_glass_bay("VRLab_Breezeway_Win", (-38.8, Y_ENTRY + 2.58), (-35.0, Y_ENTRY + 2.58), Z_GROUND, 3.45, 3, col)
    add_box("VRLab_Poster_Panel", (-36.9, Y_ENTRY + 2.66, Z_GROUND + 1.65), (0.85, 0.03, 1.18), "GB_Plaster", col)

    add_box("Breezeway_Wall_S_Main", (-26.85, Y_ENTRY - 2.80, Z_GROUND + wall_h * 0.5), (25.4, 0.36, wall_h), "GB_BrickWall", col)
    for bi, bz in enumerate([2.45, 3.65, 4.85]):
        add_box(f"Breezeway_Band_S_{bi}", (-26.85, Y_ENTRY - 2.60, bz), (25.2, 0.06, 0.14), "GB_Concrete", col)
    add_box("Breezeway_TealDoor_S1", (-20.0, Y_ENTRY - 2.59, Z_GROUND + 1.25), (1.10, 0.06, 2.50), "GB_TealFrame", col)
    add_box("Breezeway_TealDoor_S2", (-29.5, Y_ENTRY - 2.59, Z_GROUND + 1.25), (1.10, 0.06, 2.50), "GB_TealFrame", col)

    # 6. Closed Ground & Upper Office/Lab Enclosures North & South of Breezeway (Up to Y=+38m, leaving North Gable open!)
    add_box("EastWing_NorthBlock_G", (-26.85,  20.00, (Z_SUNKEN + Z_UPPER) * 0.5), (25.3, 36.4, Z_UPPER - Z_SUNKEN), "GB_BrickWall", col)
    add_box("EastWing_NorthBlock_U", (-26.85,  20.00, (Z_UPPER  + Z_THIRD) * 0.5), (25.3, 36.4, Z_THIRD - Z_UPPER),  "GB_BrickWall", col)
    add_box("EastWing_SouthBlock_G", (-26.85, -15.90, (Z_GROUND + Z_UPPER) * 0.5), (25.3, 24.2, Z_UPPER - Z_GROUND), "GB_BrickWall", col)
    add_box("EastWing_SouthBlock_U", (-26.85, -15.90, (Z_UPPER  + Z_THIRD) * 0.5), (25.3, 24.2, Z_THIRD - Z_UPPER),  "GB_BrickWall", col)
    add_box("EastWing_3rdFloor_Core",(-20.6, 5.0, (Z_THIRD + Z_EAST_TOP) * 0.5), (18.8, 66.0, Z_EAST_TOP - Z_THIRD), "GB_Plaster", col)

    for i, (y1, y2) in enumerate([(4.0, 14.0), (15.5, 25.5), (27.0, 36.5)]):
        add_glass_bay(f"EastFacade_GlassN_G_{i}", (-14.18, y1), (-14.18, y2), Z_SUNKEN, Z_UPPER - Z_SUNKEN - 0.25, 4, col)
        add_glass_bay(f"EastFacade_GlassN_U_{i}", (-14.18, y1), (-14.18, y2), Z_UPPER,  Z_THIRD - Z_UPPER  - 0.25, 4, col)
    for i, (y1, y2) in enumerate([(-14.5, -5.0), (-25.0, -16.0)]):
        add_glass_bay(f"EastFacade_GlassS_G_{i}", (-14.18, y1), (-14.18, y2), Z_GROUND, Z_UPPER - Z_GROUND - 0.25, 4, col)
        add_glass_bay(f"EastFacade_GlassS_U_{i}", (-14.18, y1), (-14.18, y2), Z_UPPER,  Z_THIRD - Z_UPPER  - 0.25, 4, col)

    add_glass_bay("VRLab_Veranda_Doors", (-39.52, Y_ENTRY + 3.2), (-39.52, Y_ENTRY + 7.2), Z_GROUND, 3.45, 4, col)
    add_glass_bay("South_Veranda_Doors", (-39.52, Y_ENTRY - 7.4), (-39.52, Y_ENTRY - 3.6), Z_GROUND, 3.45, 4, col)

    # 7. EAST COURTYARD OVERLOOK VERANDA & THE ICONIC 0.95m BLOCKING SHORT BRICK WALL! (X = -43.5 .. -39.5m)
    add_box("Overlook_Veranda_Base",  (-41.5, 0.0, (Z_LOWER + Z_GROUND) * 0.5), (4.2, 23.0, Z_GROUND - Z_LOWER), "GB_Concrete", col)
    add_box("Overlook_Veranda_Floor", (-41.5, 0.0, Z_GROUND - 0.04), (4.2, 23.0, 0.08), "GB_TileFloor", col)
    add_box("Overlook_YellowPlinth",  (-43.62, 0.0, Z_LOWER + 0.32), (0.08, 22.8, 0.64), "GB_YellowAccent", col)
    add_box("ShortWall_Brick",  (-43.45, 0.0, Z_GROUND + 0.43), (0.28, 21.8, 0.86), "GB_BrickWall", col)
    add_box("ShortWall_Coping", (-43.45, 0.0, Z_GROUND + 0.91), (0.36, 22.0, 0.10), "GB_Concrete", col)
    for i, cy in enumerate([-10.5, -4.0, 2.5, 9.5]):
        add_column(f"Overlook_Col_{i}", -43.45, cy, Z_GROUND, Z_ROOF - Z_GROUND, col, black_plinth=True, w=0.56)


# ── MODULE 03: Lower Courtyard, Giant Outdoor Chessboard & South 7-Bench Wing ────
def build_mod_03():
    col = "03_tech_courtyard_lower_chess"
    # Sunken Lower Courtyard Floor (3D tumbling-block paver zone, X = -63.5 .. -43.5m, Y = -11.5 .. +11.0m, Z = -0.15m)
    add_box("Courtyard_Lower_Pavers", (-53.5, -0.5, Z_LOWER - 0.10), (20.8, 23.5, 0.20), "GB_PaverLower", col)

    # GIANT OUTDOOR CHESSBOARD COMPLEX (Exact Satellite Position: X = -53.2 .. -45.4m, Y = -8.6 .. -0.8m!)
    cx, cy = -49.3, -4.7
    # Outer white tiled diamond/square apron
    add_box("Chess_OuterTileApron", (cx, cy, Z_LOWER + 0.025), (9.6, 9.6, 0.05), "GB_TileFloor", col)
    # Flat green astroturf frame around chessboard
    add_box("Chess_TurfBorder", (cx, cy, Z_LOWER + 0.045), (7.6, 7.6, 0.04), "GB_Turf", col)
    # Crisp 8x8 Giant Chessboard (4.0m x 4.0m = 0.50m squares!)
    add_box("Chess_BoardFrame", (cx, cy, Z_LOWER + 0.06), (4.4, 4.4, 0.04), "GB_TileFloor", col)
    sq = 0.48
    for r in range(8):
        for c in range(8):
            mx = cx - 1.68 + c * sq
            my = cy - 1.68 + r * sq
            m = "GB_ChessWhite" if (r + c) % 2 == 0 else "GB_ChessDark"
            add_box(f"Chess_Sq_{r}_{c}", (mx, my, Z_LOWER + 0.085), (sq - 0.01, sq - 0.01, 0.03), m, col)

    # Raised mini-turf seat benches & stainless rope stanchions around chessboard (exact match to 134643/134640!)
    add_box("Chess_SeatPad_E", (cx + 2.4, cy, Z_LOWER + 0.16), (0.95, 2.2, 0.28), "GB_Turf", col)
    add_box("Chess_SeatPad_W", (cx - 2.4, cy, Z_LOWER + 0.16), (0.95, 2.2, 0.28), "GB_Turf", col)
    for idx, (px, py) in enumerate([(cx-2.6, cy-2.6), (cx+2.6, cy-2.6), (cx-2.6, cy+2.6), (cx+2.6, cy+2.6)]):
        add_cyl(f"Chess_Stanchion_{idx}", (px, py, Z_LOWER + 0.48), 0.03, 0.03, 0.92, "GB_SteelBright", col, segs=8)

    # Signature Triangular Green Turf Wedges flanking the chessboard walkways (exact match to 134617/134643!)
    add_poly_extrude("Turf_Triangle_NE", [(-45.2, -0.4), (-45.2, 1.4), (-47.6, -0.4)], Z_LOWER, Z_LOWER + 0.06, "GB_Turf", col)
    add_poly_extrude("Turf_Triangle_SE", [(-44.6, -9.2), (-46.8, -9.2), (-44.6, -6.8)], Z_LOWER, Z_LOWER + 0.06, "GB_Turf", col)
    add_poly_extrude("Turf_Triangle_SW", [(-54.8, -9.2), (-52.4, -9.2), (-54.8, -6.8)], Z_LOWER, Z_LOWER + 0.06, "GB_Turf", col)

    # SOUTH COURTYARD WING FACADE (Left side of 134617 / Straight ahead in 134643!):
    # Cream plaster gallery wall + Yellow base plinth + 7 Concrete Benches + Open Ground & Upper Teal Railings!
    y_s = -11.2
    add_box("SouthWing_YellowPlinth", (-53.5, y_s, Z_LOWER + 0.48), (21.0, 0.40, 0.96), "GB_YellowAccent", col)
    add_box("SouthWing_GalleryFloorG",(-53.5, y_s - 2.0, Z_GROUND - 0.10), (21.0, 4.2, 0.20), "GB_TileFloor", col)
    add_box("SouthWing_BackWallG",    (-53.5, y_s - 4.0, Z_GROUND + 2.0), (21.0, 0.35, 4.0), "GB_Plaster", col)
    add_box("SouthWing_BackWallU",    (-53.5, y_s - 4.0, Z_UPPER  + 2.0), (21.0, 0.35, 4.0), "GB_Plaster", col)
    # 7 Concrete Courtyard Benches lined cleanly along the yellow plinth (exact match to 134643.jpg!)
    for bi in range(7):
        bx = -61.5 + bi * 2.65
        add_box(f"Court_Bench_Top_{bi}",  (bx, y_s + 0.58, Z_LOWER + 0.48), (1.55, 0.48, 0.08), "GB_Concrete", col)
        add_box(f"Court_Bench_LegL_{bi}", (bx - 0.56, y_s + 0.58, Z_LOWER + 0.22), (0.14, 0.42, 0.44), "GB_ConcreteDark", col)
        add_box(f"Court_Bench_LegR_{bi}", (bx + 0.56, y_s + 0.58, Z_LOWER + 0.22), (0.14, 0.42, 0.44), "GB_ConcreteDark", col)
    # Ground & Upper Teal Railings + Cream Structural Piers along South Courtyard Edge
    add_teal_railing("SouthWing_Rail_G", (-63.2, y_s - 0.15), (-43.8, y_s - 0.15), Z_GROUND, col)
    for ci, cx_c in enumerate([-63.0, -56.5, -50.0, -43.5]):
        add_column(f"SouthWing_Col_{ci}", cx_c, y_s - 0.15, Z_GROUND, Z_ROOF - Z_GROUND, col, black_plinth=True, w=0.56)


# ── MODULE 04: Raised Courtyard Stage Plaza & Circular Turf Drum ─────────────────
def build_mod_04():
    col = "04_tech_courtyard_upper_stage"
    # Raised Concrete/Tiled Stage Plaza occupying the North-West / North half of courtyard (Z = +0.85m!)
    # Exact match to 134617, 134620, 134648 & Google Earth!
    add_poly_extrude("Stage_RetainingBody", [
        (-63.4,  1.2), (-46.5,  1.2), (-46.5,  3.2), (-44.0,  3.2),
        (-44.0, 10.6), (-63.4, 10.6)
    ], Z_LOWER, Z_STAGE - 0.05, "GB_ConcreteDark", col)
    add_poly_extrude("Stage_TopTiles", [
        (-63.4,  1.2), (-46.5,  1.2), (-46.5,  3.2), (-44.0,  3.2),
        (-44.0, 10.6), (-63.4, 10.6)
    ], Z_STAGE - 0.05, Z_STAGE, "GB_TileFloor", col)

    # West Retaining Planter Terrace Extension behind chessboard (visible center-left in 134640!)
    add_box("Stage_West_WallTerrace", (-61.6, -4.5, (Z_LOWER + Z_STAGE) * 0.5), (3.4, 11.4, Z_STAGE - Z_LOWER), "GB_ConcreteDark", col)

    # 5 Concrete Steps climbing from Lower Chessboard (-0.15m) up to Raised Stage (+0.85m, exact match to 134617/134648!)
    for i in range(5):
        sz = Z_LOWER + ((i + 1) / 5.0) * (Z_STAGE - Z_LOWER)
        sy = -0.3 + i * 0.34
        add_box(f"Stage_Step_{i+1}", (-54.2, sy, (Z_LOWER + sz) * 0.5), (2.4, 0.36, sz - Z_LOWER), "GB_Concrete", col)

    # Iconic Circular Stone-Clad Raised Green Turf Drum (NE corner right beside East Short Wall — 134620/134648!)
    add_cyl("Circular_TurfDrum_Base", (-45.6, 5.2, (Z_LOWER + Z_STAGE + 0.12) * 0.5), 2.35, 2.35, Z_STAGE - Z_LOWER + 0.12, "GB_ConcreteDark", col, segs=24)
    add_cyl("Circular_TurfDrum_Top",  (-45.6, 5.2, Z_STAGE + 0.16), 2.26, 2.26, 0.08, "GB_Turf", col, segs=24)


# ── MODULE 05: Double-Height Turquoise Glass Atrium (North) & West Brick Wing ────
def build_mod_05():
    col = "05_tech_courtyard_glass_atrium"
    # NORTH COURTYARD WING (Right side of 134617 / 134648):
    # Soaring 3-Bay Double-Height Turquoise Glass Curtain Wall Atrium (Y = +10.8m, X = -63.5 .. -43.5m)!
    y_n = 10.8
    # Ceremonial 3-step entrance + accessibility ramp from Stage Plaza (+0.85m) up to Atrium (+1.20m)
    for i in range(3):
        sz = Z_STAGE + ((i + 1) / 3.0) * (Z_GROUND - Z_STAGE)
        add_box(f"Atrium_Step_{i+1}", (-50.5, y_n - 1.35 + i * 0.35, (Z_STAGE + sz) * 0.5), (6.5, 0.38, sz - Z_STAGE), "GB_Concrete", col)
    add_box("Atrium_Ramp", (-55.4, y_n - 1.0, (Z_STAGE + Z_GROUND) * 0.5 - 0.04), (3.0, 1.8, 0.14), "GB_Concrete", col, (math.radians(11), 0, 0))

    # 3 Massive Cream-Plaster Structural Piers framing the Double-Height Turquoise Glass Curtain Wall!
    pier_xs = [-63.4, -56.8, -50.2, -43.5]
    for i, px in enumerate(pier_xs):
        add_column(f"Atrium_Pier_{i}", px, y_n, Z_GROUND, Z_ROOF - Z_GROUND, col, black_plinth=True, w=0.68)
    # 3 Huge 2-Storey Glass Curtain Wall Bays (Z = 1.20 -> 8.85m = 7.65m soaring glass!)
    for i in range(3):
        add_glass_bay(f"Atrium_GlassBay_{i}", (pier_xs[i] + 0.35, y_n + 0.15), (pier_xs[i + 1] - 0.35, y_n + 0.15),
                      Z_GROUND, 7.65, mullions=4, col=col, transom_z=2.40)
    # Interior Atrium mezzanine slab & back wall visible cleanly through translucent turquoise glass!
    add_box("Atrium_Interior_Floor", (-53.5, y_n + 4.0, Z_GROUND - 0.08), (20.2, 8.0, 0.16), "GB_TileFloor", col)
    add_box("Atrium_Interior_Mezz",  (-53.5, y_n + 5.2, Z_UPPER  - 0.12), (20.2, 5.0, 0.24), "GB_Plaster", col)
    add_box("Atrium_Interior_Back",  (-53.5, y_n + 7.8, Z_GROUND + 4.0),  (20.2, 0.35, 8.0), "GB_Concrete", col)
    # Spandrel header beam across top of the 3 atrium bays
    add_box("Atrium_TopBeam", (-53.5, y_n, Z_ROOF - 0.30), (20.6, 0.72, 0.65), "GB_Plaster", col)

    # WEST COURTYARD WING (Straight ahead across courtyard in 134617 & 134640, X = -63.5m, Y = -11.2 .. +10.8m):
    # 3 Cream Structural Bays with recessed red-brick walls, teal windows & upper balcony gallery!
    x_w = -63.5
    bay_ys = [-11.2, -3.8, 3.5, 10.8]
    for i, by in enumerate(bay_ys):
        add_column(f"WestWing_Pier_{i}", x_w, by, Z_GROUND, Z_ROOF - Z_GROUND, col, black_plinth=True, w=0.62)
    add_box("WestWing_FloorG", (-65.6, -0.2, Z_GROUND - 0.10), (4.4, 22.4, 0.20), "GB_TileFloor", col)
    add_box("WestWing_BrickBack", (-67.6, -0.2, Z_GROUND + 4.0), (0.38, 22.4, 8.0), "GB_BrickWall", col)
    for i in range(3):
        yc = (bay_ys[i] + bay_ys[i + 1]) * 0.5
        add_glass_bay(f"WestWing_WinG_{i}", (-67.4, yc - 1.6), (-67.4, yc + 1.6), Z_GROUND, 3.3, 2, col)
        add_glass_bay(f"WestWing_WinU_{i}", (-67.4, yc - 1.6), (-67.4, yc + 1.6), Z_UPPER,  3.2, 2, col)
    add_box("WestWing_MidBeam", (x_w, -0.2, Z_UPPER - 0.18), (0.68, 22.6, 0.42), "GB_Plaster", col)
    add_box("WestWing_TopBeam", (x_w, -0.2, Z_ROOF  - 0.28), (0.68, 22.6, 0.58), "GB_Plaster", col)


# ── MODULE 06: Iconic 105m Sweeping NW Curved Arc Wing & Silver Wedge ────────────
def build_mod_06():
    col = "06_tech_nw_curved_arc_wing"
    # Sweeping circular outer arc wrapping from West apex (-94, +4) through (-62, +28) to NE tip (-11, +44)!
    # Mathematically fit circle passing through (-94, 4), (-58, 30), (-11, 44):
    #   Center ≈ (-12.0, -96.0), Radius ≈ 140.0m, Angles: 130.5 deg (West) -> 89.5 deg (North-East)!
    cx, cy = -12.0, -96.0
    add_ring_sector("NW_CurvedArc_MainMass", cx, cy, 132.5, 141.0, 90.0, 129.0, 0.0, Z_ROOF, 18, "GB_Plaster", col)
    add_ring_sector("NW_CurvedArc_RoofBand", cx, cy, 131.8, 141.6, 90.0, 129.0, Z_ROOF, Z_ROOF + 0.45, 18, "GB_ConcreteDark", col)
    # Recessed dark facade strip / colonnade rhythm along the outer curved arc
    for k in range(12):
        a = math.radians(92.0 + k * 3.1)
        px = cx + math.cos(a) * 141.1
        py = cy + math.sin(a) * 141.1
        add_box(f"NW_Arc_Fin_{k:02d}", (px, py, Z_GROUND + 4.0), (0.45, 0.85, 7.8), "GB_Plaster", col, (0, 0, a))

    # Inner Triangular Silver-Roofed Wedge tucked cleanly between NW Curved Arc & North Glass Atrium!
    # Verified on nust_tech_zoom_5m.jpg: (-76, +15) -> (-33, +15) -> (-33, +36)
    wedge_pts = [(-76.0, 15.2), (-31.0, 15.2), (-31.0, 35.8), (-55.0, 27.5)]
    add_poly_extrude("NW_SilverWedge_Mass", wedge_pts, 0.0, Z_ROOF, "GB_Concrete", col)
    add_poly_extrude("NW_SilverWedge_Roof", wedge_pts, Z_ROOF, Z_ROOF + 0.55, "GB_RoofSilver", col)


# ── MODULE 07: SW Wing (-30 deg), 3x2 Skylight Hall & SE Roundabout Balcony ──────
def build_mod_07():
    col = "07_tech_sw_wing_and_skylight_hall"
    ang = math.radians(-30.0)
    ca, sa = math.cos(ang), math.sin(ang)

    def sw_pt(lx, ly):
        # Local frame centered at (-64.0, -21.0) rotated -30 deg
        return (-64.0 + lx * ca - ly * sa, -21.0 + lx * sa + ly * ca)

    # 1. Long 68m x 16m SW Wing (Silver roof section on West end -> Blue section toward SE)
    add_box("SW_LongWing_Mass", (-65.5, -18.5, Z_ROOF * 0.5), (68.0, 15.6, Z_ROOF), "GB_Plaster", col, (0, 0, ang))
    add_box("SW_LongWing_Roof", (-68.5, -16.8, Z_ROOF + 0.35), (56.0, 15.8, 0.65), "GB_RoofSilver", col, (0, 0, ang))
    # Window rhythm along SW outer campus-road facade
    for k in range(8):
        wx, wy = sw_pt(-28.0 + k * 7.8, -7.88)
        add_box(f"SW_Facade_GlassG_{k}", (wx, wy, Z_GROUND + 1.8), (5.6, 0.14, 3.0), "GB_Glass", col, (0, 0, ang))
        add_box(f"SW_Facade_GlassU_{k}", (wx, wy, Z_UPPER  + 1.8), (5.6, 0.14, 3.0), "GB_Glass", col, (0, 0, ang))

    # 2. Iconic SE 3x2 Skylight Grid Exhibition Hall (Centered around X=-42m, Y=-38m, rotated -30 deg!)
    hx, hy = -42.5, -38.5
    add_box("SE_SkylightHall_Mass", (hx, hy, Z_ROOF * 0.5), (27.0, 26.0, Z_ROOF), "GB_Plaster", col, (0, 0, ang))
    add_box("SE_SkylightHall_BlueRim", (hx, hy, Z_ROOF + 0.25), (27.6, 26.6, 0.50), "GB_RoofBlue", col, (0, 0, ang))
    # Crisp 3 x 2 Grid of 6 Square Translucent Skylights right on top (exact match to Google Earth!)
    for r in range(2):
        for c in range(3):
            lx = -6.8 + c * 6.8
            ly = -4.2 + r * 8.4
            sx = hx + lx * ca - ly * sa
            sy = hy + lx * sa + ly * ca
            add_box(f"SE_SkylightFrame_{r}_{c}", (sx, sy, Z_ROOF + 0.62), (6.2, 7.6, 0.28), "GB_ConcreteDark", col, (0, 0, ang))
            add_box(f"SE_SkylightGlass_{r}_{c}", (sx, sy, Z_ROOF + 0.72), (5.5, 6.9, 0.14), "GB_Glass", col, (0, 0, ang))

    # 3. SE Angled Upper Overlook Balcony (Exact spot where user stood in 132543..132853 overlooking White-Sphere Garden!)
    bx, by = -28.0, -34.0
    add_poly_extrude("SE_OverlookBalcony_Deck", [
        (-33.5, -28.0), (-21.0, -32.0), (-26.5, -42.5), (-35.5, -36.5)
    ], Z_UPPER - 0.25, Z_UPPER, "GB_TileFloor", col)
    add_teal_railing("SE_Balcony_Rail1", (-21.2, -32.2), (-26.5, -42.2), Z_UPPER, col)
    add_teal_railing("SE_Balcony_Rail2", (-26.5, -42.2), (-35.2, -36.5), Z_UPPER, col)


# ── MODULE 08: Upper Courtyard Galleries, Teal Railings & Stair Cores ────────────
def build_mod_08():
    col = "08_tech_stairs_and_upper_galleries"
    # Upper Floor Slabs (+5.20m) wrapping East Overlook, West Wing & South Wing
    add_box("UpperSlab_EastOverlook", (-41.5, 0.0, Z_UPPER - 0.14), (4.4, 22.8, 0.28), "GB_Plaster", col)
    add_box("UpperSlab_WestGallery",  (-65.6, -0.2, Z_UPPER - 0.14), (4.6, 22.4, 0.28), "GB_Plaster", col)
    add_box("UpperSlab_SouthGallery", (-53.5, -13.2, Z_UPPER - 0.14), (21.6, 4.4, 0.28), "GB_Plaster", col)
    add_box("UpperSlab_EastFront",    (-12.7, 5.2, Z_UPPER - 0.14), (3.4, 66.0, 0.28), "GB_Plaster", col)
    add_box("UpperFascia_YellowFront",(-11.08, 5.2, Z_UPPER - 0.10), (0.14, 66.0, 0.34), "GB_YellowAccent", col)

    # Signature NUST Turquoise Horizontal-Bar Upper Balcony Railings (recessed cleanly INSIDE the monumental piers! 135012!)
    add_teal_railing("UpperRail_EastFront_N", (-11.2,  2.8), (-11.2, 37.8), Z_UPPER, col)
    add_teal_railing("UpperRail_EastFront_S", (-11.2, -27.0),(-11.2, -4.6), Z_UPPER, col)
    add_teal_railing("UpperRail_EastFront_M", (-11.2, -4.5), (-11.2,  2.7), Z_UPPER, col)
    add_teal_railing("UpperRail_Court_E",     (-43.4, -10.8),(-43.4, 10.6), Z_UPPER, col)
    add_teal_railing("UpperRail_Court_W",     (-63.4, -10.8),(-63.4, 10.6), Z_UPPER, col)
    add_teal_railing("UpperRail_Court_S",     (-63.2, -11.3),(-43.6, -11.3),Z_UPPER, col)

    # Open Stair Core inside South-West Courtyard Gallery (visible clearly in 134643.jpg background!)
    for i in range(16):
        sh = (Z_UPPER - Z_GROUND) / 16.0
        sx = -59.5 + i * 0.28
        sz = Z_GROUND + (i + 0.5) * sh
        add_box(f"Gallery_StairStep_{i:02d}", (sx, -13.4, sz), (0.30, 1.8, sh), "GB_Concrete", col)


# ── MODULE 09: Silver Barrel Roof & Elevated Blue Steel-Truss Canopies ───────────
def build_mod_09():
    col = "09_tech_elevated_truss_roofs"
    # 1. Iconic 68m x 22m Silver-Grey Overhanging Arched Barrel-Vault Roof crowning the 3-Storey East Spine (Z_EAST_TOP = 12.2m! 135012!)
    segs = 10
    pts_x = [-31.0 + 21.8 * (i / segs) for i in range(segs + 1)]
    for i in range(segs):
        x1, x2 = pts_x[i], pts_x[i + 1]
        xm = (x1 + x2) * 0.5
        u1 = (x1 + 20.1) / 10.9
        u2 = (x2 + 20.1) / 10.9
        z1 = Z_EAST_TOP + 0.18 + 1.55 * (1.0 - u1 * u1)
        z2 = Z_EAST_TOP + 0.18 + 1.55 * (1.0 - u2 * u2)
        seg_w = math.hypot(x2 - x1, z2 - z1)
        pitch = math.atan2(z2 - z1, x2 - x1)
        add_box(f"East_SilverBarrel_{i}", (xm, 5.2, (z1 + z2) * 0.5), (seg_w + 0.06, 68.5, 0.24),
                "GB_RoofSilver", col, (0.0, -pitch, 0.0))

    # 2. U-Shaped Elevated Blue Steel-Truss Courtyard Canopies (Exact Google Earth blue roof band!)
    # East Inner Blue Canopy (X = -43.8 .. -30.5m, Y = -14.5 .. +15.0m)
    add_box("Canopy_Blue_East",  (-37.1,  0.2, Z_CANOPY), (13.6, 29.8, 0.26), "GB_RoofBlue", col, (0, math.radians(-4), 0))
    # North Courtyard Blue Canopy over Glass Atrium (X = -68.5 .. -30.5m, Y = +10.2 .. +16.2m)
    add_box("Canopy_Blue_North", (-49.5, 13.2, Z_CANOPY), (38.2,  6.4, 0.26), "GB_RoofBlue", col, (math.radians(5), 0, 0))
    # West Courtyard Blue Canopy (X = -77.0 .. -62.5m, Y = -12.0 .. +16.2m)
    add_box("Canopy_Blue_West",  (-69.8,  2.1, Z_CANOPY), (14.8, 28.4, 0.26), "GB_RoofBlue", col, (0, math.radians(5), 0))
    # South Courtyard Elevated Truss & Barrel-Vault Roof (matching 134643.jpg skyline!)
    add_box("Canopy_Blue_South", (-53.5, -14.2, Z_CANOPY), (22.0,  6.2, 0.26), "GB_RoofBlue", col, (math.radians(-5), 0, 0))

    # Open Steel Truss Posts supporting the floating canopies above the Z=9.2m roof deck (exact 134643/134648 silhouette!)
    post_coords = [
        (-43.4, -10.5), (-43.4, -3.5), (-43.4, 3.5), (-43.4, 10.5),
        (-50.0,  10.5), (-56.8, 10.5), (-63.4, 10.5),
        (-63.4,   3.5), (-63.4, -3.5), (-63.4, -10.5),
        (-56.5, -11.2), (-50.0, -11.2),
    ]
    for i, (px, py) in enumerate(post_coords):
        add_cyl(f"Canopy_SteelPost_{i:02d}", (px, py, (Z_ROOF + Z_CANOPY) * 0.5), 0.14, 0.14, Z_CANOPY - Z_ROOF, "GB_TealFrame", col, segs=8)


# ── MODULE 10: Unfinished NUST Library (Visual Backdrop Across Pedestrian Blvd!) ─
def build_mod_10():
    col = "10_unfinished_nust_library"
    # Calibrated directly to Google Earth Image 6 (11,449 m²) + videos 135524 / 135543 / 135803 & 134847!
    # 1. Stepped 3-4 Storey Raw Concrete & Red-Brick West Facade facing Pedestrian Boulevard (X = +11.0 .. +34.0m, Y = -48 .. +44m)
    # Dark interior core creating realistic deep unglazed window shadow voids!
    add_box("Lib_WestSpine_Core", (21.5, -1.0, 6.2), (18.5, 86.0, 12.2), "GB_LibShadowVoid", col)

    # Exposed horizontal concrete floor slabs (4 levels: Z = 0.4, 4.2, 8.0, 12.2m — exact match to 134847.jpg!)
    for fi, fz in enumerate([0.35, 4.2, 8.0, 12.2]):
        add_box(f"Lib_WestSlab_{fi}", (20.2, -1.0, fz), (20.5, 88.0, 0.48), "GB_LibConcrete", col)

    # Vertical concrete frame piers along Pedestrian Boulevard face (X = +10.6m, every 8.0m!)
    for i in range(12):
        ly = -44.0 + i * 8.0
        add_box(f"Lib_WestPier_{i:02d}", (10.6, ly, 6.2), (0.85, 0.85, 12.4), "GB_LibConcrete", col)
        # Unfinished terracotta red-brick infill walls on alternating mid/lower bays (exact match to 134847 & 135524!)
        if i < 11 and i % 3 != 1:
            add_box(f"Lib_BrickInfill_L1_{i:02d}", (11.1, ly + 4.0, 6.1), (0.45, 7.2, 3.4), "GB_LibBrick", col)
        if i < 11 and i % 2 == 0:
            add_box(f"Lib_BrickInfill_L2_{i:02d}", (11.1, ly + 4.0, 9.8), (0.45, 7.2, 2.8), "GB_LibBrick", col)

    # Prominent Iconic NW Raw-Concrete Tower with 4 Open Horizontal Shadow Slots + Soaring Angled Sail-Fin (Exact 135803 @4.0s!)
    add_box("Lib_NWTower_DarkCore",  (16.6, 37.8, 7.2), (9.8, 12.2, 14.2), "GB_LibShadowVoid", col)
    for fi, fz in enumerate([0.4, 4.1, 7.8, 11.4, 14.4]):
        add_box(f"Lib_NWTower_Slab_{fi}", (16.4, 37.8, fz), (11.4, 13.6, 0.58), "GB_LibConcrete", col)
    add_box("Lib_NWTower_ShearW",    (11.4, 43.8, 7.4), (2.2, 1.6, 14.8), "GB_LibConcrete", col)
    add_box("Lib_NWTower_ShearN",    (19.6, 43.8, 7.4), (5.2, 1.4, 14.8), "GB_LibConcrete", col)
    add_box("Lib_NWTower_ShearS",    (11.4, 31.6, 7.4), (2.4, 1.6, 14.8), "GB_LibConcrete", col)
    add_poly_extrude("Lib_NW_SailFin", [
        (11.2, 43.2), (21.6, 43.2), (21.6, 44.0), (11.2, 44.0)
    ], 14.4, 17.5, "GB_LibConcrete", col)
    add_box("Lib_NW_SailCrest",      (13.8, 43.6, 18.2), (5.4, 0.72, 6.6), "GB_LibConcrete", col, (0.0, math.radians(-14), 0.0))

    # Red-Brick Wing running South from NW Tower along Pedestrian Boulevard with crisp unglazed square window bands (135803 @7.5s!)
    for bi in range(4):
        by = 28.0 - bi * 7.2
        add_box(f"Lib_BrickBay_Wall_{bi}", (11.2, by, 7.8), (0.55, 6.6, 7.6), "GB_LibBrick", col)
        for wi in range(3):
            wy = by - 2.0 + wi * 2.0
            add_box(f"Lib_BrickWin1_{bi}_{wi}", (10.95, wy, 6.2), (0.35, 1.15, 1.55), "GB_LibShadowVoid", col)
            add_box(f"Lib_BrickWin2_{bi}_{wi}", (10.95, wy, 9.8), (0.35, 1.15, 1.55), "GB_LibShadowVoid", col)

    add_box("Lib_ConcreteTower_Mid",(26.0,  22.0, 7.4), (9.0, 26.0, 14.8), "GB_LibConcrete", col)
    add_box("Lib_ConcreteTower_SW", (16.5, -43.0, 6.5), (10.0, 12.0, 13.0), "GB_LibConcrete", col)

    # 2. Iconic Giant Open Circular Central Rotunda Drum (Center X = +48.0m, Y = -18.0m, Diameter = 30.0m!)
    rcx, rcy = 48.0, -18.0
    add_ring_sector("Lib_Rotunda_OuterDrum", rcx, rcy, 13.2, 15.2, 0, 359.5, 0.0, 14.8, 32, "GB_LibConcrete", col)
    add_cyl("Lib_Rotunda_PitFloor", (rcx, rcy, 0.25), 13.4, 13.4, 0.5, "GB_LibShadowVoid", col, segs=24)
    # Stepped interior circular gallery ring inside the rotunda
    add_ring_sector("Lib_Rotunda_InnerRing", rcx, rcy, 10.6, 13.2, 40, 290, 4.0, 4.6, 20, "GB_LibConcrete", col)

    # 3. Sweeping Radial Concrete Fan Roof Wedges radiating East around the Rotunda (radius 15.5m -> 56.0m!)
    wedges = [
        ("Wedge_NE",  24,  68, 12.4),
        ("Wedge_E1", -16,  20, 12.0),
        ("Wedge_E2", -58, -20, 12.0),
        ("Wedge_SE", -96, -64, 11.4),
    ]
    for wname, a0, a1, wh in wedges:
        add_ring_sector(f"Lib_{wname}_Mass", rcx, rcy, 15.8, 54.0, a0, a1, 0.0, wh - 0.5, 10, "GB_LibShadowVoid", col)
        add_ring_sector(f"Lib_{wname}_Slab", rcx, rcy, 15.4, 55.2, a0, a1, wh - 0.5, wh, 10, "GB_LibConcrete", col)

    # Curved North-East Perimeter Concrete Ramp Arc & Outer Ring Wall (clearly visible on Google Earth Image 6!)
    add_ring_sector("Lib_OuterCurvedWall_NE", rcx, rcy, 55.5, 58.2, -5, 86, 0.0, 11.2, 18, "GB_LibConcrete", col)
    add_ring_sector("Lib_InnerCurvedRamp_N",  rcx, rcy, 25.0, 32.0, 52, 102, 0.0, 10.8, 12, "GB_LibConcrete", col)


# ── Export Each Module Independently + Master .blend + 4 Inspection Renders ─────
MODULE_SPECS = [
    ("01_site_boulevard_roundabout",       build_mod_01),
    ("02_tech_east_entrance_wing",         build_mod_02),
    ("03_tech_courtyard_lower_chess",      build_mod_03),
    ("04_tech_courtyard_upper_stage",      build_mod_04),
    ("05_tech_courtyard_glass_atrium",     build_mod_05),
    ("06_tech_nw_curved_arc_wing",         build_mod_06),
    ("07_tech_sw_wing_and_skylight_hall",  build_mod_07),
    ("08_tech_stairs_and_upper_galleries", build_mod_08),
    ("09_tech_elevated_truss_roofs",       build_mod_09),
    ("10_unfinished_nust_library",         build_mod_10),
]


def count_col_tris(col_name: str):
    c = COLS.get(col_name)
    if not c:
        return 0, 0
    tris, objs = 0, 0
    for o in c.objects:
        if o.type == 'MESH' and o.data:
            objs += 1
            o.data.calc_loop_triangles()
            tris += len(o.data.loop_triangles)
    return tris, objs


def export_collection_glb(col_name: str, out_path: Path):
    bpy.ops.object.select_all(action='DESELECT')
    c = COLS[col_name]
    for o in c.objects:
        o.select_set(True)
    has_pbr = (col_name == "01_site_boulevard_roundabout")
    bpy.ops.export_scene.gltf(
        filepath=str(out_path),
        export_format='GLB',
        use_selection=True,
        export_texcoords=has_pbr,
        export_normals=True,
        export_materials='EXPORT',
        export_image_format='JPEG',
        export_image_quality=88,
        export_lights=False,
        export_cameras=False,
        export_yup=True,
    )


def setup_lighting_and_cameras():
    c = "11_lighting_and_cameras"
    world = bpy.data.worlds.new("Greybox_Studio_Sky")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.76, 0.85, 0.94, 1.0)
    bg.inputs["Strength"].default_value = 0.65

    sun = bpy.data.lights.new("Bulawayo_Sun", type='SUN')
    sun.energy = 3.2
    sun.color = (1.0, 0.97, 0.92)
    sun.angle = math.radians(1.5)
    so = bpy.data.objects.new("Bulawayo_Sun", sun)
    so.rotation_euler = (math.radians(42), math.radians(18), math.radians(-32))
    link(so, c)

    # Soft interior breezeway fill so 3D Monument Wall reads cleanly in preview renders
    bl = bpy.data.lights.new("Breezeway_Fill", type='AREA')
    bl.energy = 260.0
    bl.size = 4.2
    bl.color = (1.0, 0.98, 0.95)
    blo = bpy.data.objects.new("Breezeway_Fill", bl)
    blo.location = (-24.5, Y_ENTRY - 0.4, 5.4)
    blo.rotation_euler = (math.radians(-28), 0.0, 0.0)
    link(blo, c)

    cams = [
        ("v2_cam_06_boulevard_pbr_closeup", ( 1.8, -10.5, 1.85), ( -1.8,  2.5, 0.25), 24.0),
        ("v2_cam_05_north_gable_library",   ( 2.2,  62.0, 2.20), ( -3.5, 34.0, 7.50), 21.0),
    ]
    out_cams = []
    for cname, loc, tgt, lens in cams:
        cd = bpy.data.cameras.new(cname)
        cd.lens = lens
        cd.clip_end = 500.0
        co = bpy.data.objects.new(cname, cd)
        co.location = loc
        co.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        link(co, c)
        out_cams.append((cname, co))
    return out_cams


def main():
    reset_scene()
    init_greybox_materials()

    manifest = {
        "version": 2,
        "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "modules": {},
    }
    total_tris, total_objs = 0, 0
    for col_name, fn in MODULE_SPECS:
        fn()
        glb_path = MOD_DIR / f"{col_name}.glb"
        export_collection_glb(col_name, glb_path)
        tris, objs = count_col_tris(col_name)
        total_tris += tris
        total_objs += objs
        sha10 = hashlib.sha1(glb_path.read_bytes()).hexdigest()[:10]
        kb = round(glb_path.stat().st_size / 1024.0, 1)
        manifest["modules"][f"{col_name}.glb"] = {
            "hash": sha10,
            "size_kb": kb,
            "tris": tris,
            "objects": objs,
            "status": "draft",
            "note": "",
        }
        print(f"  EXPORTED {col_name}.glb | {tris:5d} tris | {objs:3d} objs | {kb:6.1f} KB | sha={sha10}")

    print(f"\n[TOTAL v2 MODULAR GREYBOX] 10 GLBs | {total_tris:,} tris | {total_objs:,} objects")

    # Preserve existing reviews/notes if manifest already exists, update hashes cleanly
    man_path = MOD_DIR / "manifest.json"
    if man_path.exists():
        try:
            old = json.loads(man_path.read_text(encoding="utf-8"))
            for k, v in manifest["modules"].items():
                prev = (old.get("modules") or {}).get(k, {})
                if prev.get("status"):
                    v["status"] = prev["status"]
                if prev.get("note"):
                    v["note"] = prev["note"]
        except Exception:
            pass
    man_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    # Ensure clean overrides.json exists
    ov_path = MOD_DIR / "overrides.json"
    if not ov_path.exists():
        ov_path.write_text(json.dumps({"version": 2, "modules": {}}, indent=2) + "\n", encoding="utf-8")

    cams = setup_lighting_and_cameras()
    bpy.context.scene.camera = cams[0][1]
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT))
    print(f"[SAVED] Master editable Blender file -> {BLEND_OUT}")

    if os.environ.get("SKIP_RENDERS") == "1":
        return

    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = 12
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 3
    sc.render.resolution_x = 960
    sc.render.resolution_y = 540
    sc.render.image_settings.file_format = 'PNG'
    sc.view_settings.view_transform = 'AgX'

    for cname, co in cams:
        sc.camera = co
        out_png = REF_DIR / f"{cname}.png"
        sc.render.filepath = str(out_png)
        bpy.ops.render.render(write_still=True)
        print(f"  RENDERED -> {out_png}")


if __name__ == "__main__":
    main()
