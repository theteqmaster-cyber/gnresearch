"""
Phase 2: Reproducible, Modular 1:1 Blender 4.2 LTS Builder for the NUST Technovation Centre.
Run via:
    blender --background --python scripts/phase2_build_technovation.py

Every architectural component is placed into clean Outliner Collections (01..08)
so club members can open blender/technovation_centre.blend in Blender and edit anything manually.
"""
import math
import os
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector, Euler

ROOT     = Path(__file__).resolve().parent.parent
TEX_DIR  = ROOT / "textures"
BLEND_OUT = ROOT / "blender" / "technovation_centre.blend"
GLB_OUT   = ROOT / "exports" / "technovation_centre.glb"
REF_DIR   = ROOT / "reference"

BLEND_OUT.parent.mkdir(parents=True, exist_ok=True)
GLB_OUT.parent.mkdir(parents=True, exist_ok=True)
REF_DIR.mkdir(parents=True, exist_ok=True)


# ── Scene Reset & Collection Helpers ──────────────────────────────────────────────
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0


COLLECTIONS = {}


def get_col(name: str):
    if name in COLLECTIONS:
        return COLLECTIONS[name]
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    COLLECTIONS[name] = col
    return col


def link_obj(obj, col_name: str):
    col = get_col(col_name)
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    return obj


# ── PBR Material Library (Real Extracted NUST Photos + Exact Signature Colors) ───
MATS = {}


def load_img(filename: str, colorspace: str = "sRGB"):
    p = str(TEX_DIR / filename)
    img = bpy.data.images.load(p, check_existing=True)
    try:
        img.colorspace_settings.name = colorspace
    except Exception:
        pass
    return img


def make_solid_mat(name: str, hex_rgba, roughness=0.55, metallic=0.0, alpha=1.0, emission=None):
    if name in MATS:
        return MATS[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = hex_rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if alpha < 0.99:
        bsdf.inputs["Alpha"].default_value = alpha
        if hasattr(mat, "blend_method"):
            mat.blend_method = 'BLEND'
    if emission is not None:
        bsdf.inputs["Emission Color"].default_value = emission[0]
        bsdf.inputs["Emission Strength"].default_value = emission[1]
    MATS[name] = mat
    return mat


def make_tex_mat(name: str, albedo_file: str, normal_file=None, rough_file=None,
                 tile_uv=(1.0, 1.0), base_rough=0.78, normal_strength=0.65, emission_strength=0.0):
    if name in MATS:
        return MATS[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = base_rough

    tc = nodes.new("ShaderNodeTexCoord")
    mp = nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (tile_uv[0], tile_uv[1], 1.0)
    links.new(tc.outputs["UV"], mp.inputs["Vector"])

    tex_a = nodes.new("ShaderNodeTexImage")
    tex_a.image = load_img(albedo_file, "sRGB")
    links.new(mp.outputs["Vector"], tex_a.inputs["Vector"])
    links.new(tex_a.outputs["Color"], bsdf.inputs["Base Color"])

    if emission_strength > 0.0:
        links.new(tex_a.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emission_strength

    if rough_file and (TEX_DIR / rough_file).exists():
        tex_r = nodes.new("ShaderNodeTexImage")
        tex_r.image = load_img(rough_file, "Non-Color")
        links.new(mp.outputs["Vector"], tex_r.inputs["Vector"])
        links.new(tex_r.outputs["Color"], bsdf.inputs["Roughness"])

    if normal_file and (TEX_DIR / normal_file).exists():
        tex_n = nodes.new("ShaderNodeTexImage")
        tex_n.image = load_img(normal_file, "Non-Color")
        nmap = nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = normal_strength
        links.new(mp.outputs["Vector"], tex_n.inputs["Vector"])
        links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
        links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    MATS[name] = mat
    return mat


def init_materials():
    # Real photo-derived seamless PBR textures
    make_tex_mat("NUST_Red_Brick", "nust_brick_albedo.jpg", "nust_brick_normal.png", "nust_brick_roughness.jpg",
                 tile_uv=(1.0, 1.0), base_rough=0.82, normal_strength=0.75)
    make_tex_mat("Courtyard_3D_Pavers", "courtyard_pavers_albedo.jpg", "courtyard_pavers_normal.png", "courtyard_pavers_roughness.jpg",
                 tile_uv=(1.0, 1.0), base_rough=0.84, normal_strength=0.65)
    make_tex_mat("Front_Walkway_Pavers", "front_pavers_albedo.jpg", "front_pavers_normal.png", None,
                 tile_uv=(1.0, 1.0), base_rough=0.86, normal_strength=0.55)
    make_tex_mat("Terrazzo_Steps", "terrazzo_steps_albedo.jpg", None, None,
                 tile_uv=(1.0, 1.0), base_rough=0.62)

    # Real NUST Signage & Posters (1:1 planar UV mapped)
    make_tex_mat("Sign_Monument_Wall", "technovation_monument_wall.jpg", None, None,
                 tile_uv=(1.0, 1.0), base_rough=0.45, emission_strength=0.14)
    make_tex_mat("Sign_VR_Lab_Poster", "vr_lab_poster.jpg", None, None,
                 tile_uv=(1.0, 1.0), base_rough=0.35, emission_strength=0.18)
    make_tex_mat("Sign_NUST_Crest", "nust_crest_plaque.jpg", None, None,
                 tile_uv=(1.0, 1.0), base_rough=0.35, emission_strength=0.22)
    make_tex_mat("Caution_Tape", "caution_tape_albedo.png", None, None,
                 tile_uv=(1.0, 1.0), base_rough=0.42, emission_strength=0.10)
    make_tex_mat("Caution_Stand_Sign", "construction_sign.png", None, None,
                 tile_uv=(1.0, 1.0), base_rough=0.38, emission_strength=0.16)

    # Exact NUST Architectural Palette
    make_solid_mat("NUST_Teal_Metal",    (0.008, 0.34, 0.34, 1.0), roughness=0.28, metallic=0.65)
    make_solid_mat("NUST_Yellow_Trim",   (0.86, 0.56, 0.02, 1.0),  roughness=0.48, metallic=0.0)
    make_solid_mat("Cream_Plaster",      (0.84, 0.80, 0.72, 1.0),  roughness=0.72, metallic=0.0)
    make_solid_mat("Ceiling_White",      (0.90, 0.89, 0.86, 1.0),  roughness=0.80, metallic=0.0)
    make_solid_mat("Gloss_Black_Plinth", (0.025, 0.028, 0.032, 1.0), roughness=0.14, metallic=0.15)
    make_solid_mat("Coping_Stone_Grey",  (0.32, 0.33, 0.35, 1.0),  roughness=0.74, metallic=0.0)
    make_solid_mat("Veranda_Tile_Grey",  (0.46, 0.48, 0.51, 1.0),  roughness=0.26, metallic=0.05)
    make_solid_mat("Red_Paver_Border",   (0.38, 0.14, 0.10, 1.0),  roughness=0.82, metallic=0.0)
    make_solid_mat("Turf_Green",         (0.035, 0.22, 0.045, 1.0), roughness=0.92, metallic=0.0)
    make_solid_mat("Lawn_Grass",         (0.045, 0.20, 0.038, 1.0), roughness=0.95, metallic=0.0)
    make_solid_mat("White_Curb_Stone",   (0.86, 0.85, 0.82, 1.0),  roughness=0.65, metallic=0.0)
    make_solid_mat("Stainless_Steel",    (0.75, 0.77, 0.80, 1.0),  roughness=0.20, metallic=0.92)
    make_solid_mat("Dark_Steel_Slat",    (0.11, 0.12, 0.14, 1.0),  roughness=0.35, metallic=0.80)
    make_solid_mat("Glass_Architectural",(0.08, 0.24, 0.26, 1.0),  roughness=0.08, metallic=0.10, alpha=0.42)
    make_solid_mat("Canopy_Skylight",    (0.55, 0.74, 0.78, 1.0),  roughness=0.22, metallic=0.05, alpha=0.55)
    make_solid_mat("Asphalt_Road",       (0.11, 0.12, 0.13, 1.0),  roughness=0.88, metallic=0.0)


# ── Clean Box & Planar Mesh Builders With Accurate Metric UVs ────────────────────
def add_box(name: str, center, size, mat_name: str, col_name: str, uv_scale: float = 1.0, rot_z: float = 0.0):
    """Create a clean box mesh with metric world-scale box-projected UVs (zero texture stretching)."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = size
    for v in bm.verts:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz

    uv_layer = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in f.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                u, v = (co.x + sx * 0.5) / uv_scale, (co.y + sy * 0.5) / uv_scale
            elif ax >= ay:
                u, v = (co.y + sy * 0.5) / uv_scale, (co.z + sz * 0.5) / uv_scale
            else:
                u, v = (co.x + sx * 0.5) / uv_scale, (co.z + sz * 0.5) / uv_scale
            loop[uv_layer].uv = (u, v)

    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = center
    obj.rotation_euler = (0.0, 0.0, rot_z)
    if mat_name in MATS:
        obj.data.materials.append(MATS[mat_name])
    return link_obj(obj, col_name)


def add_cylinder(name: str, center, radius: float, height: float, mat_name: str, col_name: str,
                 segments: int = 24, rot=(0.0, 0.0, 0.0)):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segments,
                          radius1=radius, radius2=radius, depth=height)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = center
    obj.rotation_euler = rot
    if mat_name in MATS:
        obj.data.materials.append(MATS[mat_name])
    return link_obj(obj, col_name)


def add_image_panel(name: str, center, width: float, height: float, mat_name: str, col_name: str,
                    facing: str = "-X", tilt_x: float = 0.0):
    """Create a crisp 1:1 UV-mapped vertical/tilted signage quad facing +X, -X, +Y, or -Y."""
    mesh = bpy.data.meshes.new(name)
    hw, hh = width * 0.5, height * 0.5
    # Local plane facing -Y initially (X right, Z up)
    verts = [(-hw, 0, -hh), (hw, 0, -hh), (hw, 0, hh), (-hw, 0, hh)]
    faces = [(0, 1, 2, 3)]
    mesh.from_pydata(verts, [], faces)
    uv = mesh.uv_layers.new(name="UVMap")
    uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]
    for i, loop in enumerate(mesh.loops):
        uv.data[i].uv = uvs[i]
    mesh.update()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = center
    rot_map = {
        "-Y": 0.0,
        "+X": math.pi * 0.5,
        "+Y": math.pi,
        "-X": -math.pi * 0.5,
    }
    obj.rotation_euler = (tilt_x, 0.0, rot_map.get(facing, 0.0))
    if mat_name in MATS:
        obj.data.materials.append(MATS[mat_name])
    return link_obj(obj, col_name)


# ── Architectural Component Generators ───────────────────────────────────────────
def add_nust_column(prefix: str, x: float, y: float, z_base: float, height: float,
                    has_black_plinth: bool = True, col_name: str = "02_Colonnade_And_Structure"):
    """Signature NUST Technovation cream square column with glossy black square base."""
    add_box(f"{prefix}_Shaft", (x, y, z_base + height * 0.5), (0.42, 0.42, height), "Cream_Plaster", col_name)
    if has_black_plinth:
        add_box(f"{prefix}_BlackPlinth", (x, y, z_base + 0.55), (0.48, 0.48, 1.10), "Gloss_Black_Plinth", col_name)


def add_teal_glass_bay(prefix: str, p1, p2, z_base: float, height: float, mullions: int = 4,
                       col_name: str = "04_Teal_Glass_And_Railings"):
    """Floor-to-ceiling NUST turquoise aluminum framed glass bay between p1(x,y) and p2(x,y)."""
    x1, y1 = p1
    x2, y2 = p2
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy)
    ang = math.atan2(dy, dx)
    cx, cy = (x1 + x2) * 0.5, (y1 + y2) * 0.5

    # Translucent architectural glass pane
    add_box(f"{prefix}_Glass", (cx, cy, z_base + height * 0.5), (length - 0.08, 0.03, height - 0.08),
            "Glass_Architectural", col_name, rot_z=ang)
    # Top, transom (at 2.15m door height), and bottom teal aluminum rails
    for tag, z_off in [("Bottom", 0.04), ("Transom", 2.15), ("Top", height - 0.04)]:
        if z_off < height:
            add_box(f"{prefix}_Frame_{tag}", (cx, cy, z_base + z_off), (length, 0.08, 0.08),
                    "NUST_Teal_Metal", col_name, rot_z=ang)
    # Vertical teal mullions (slightly thicker +0.008m so zero Z-fighting where rails cross!)
    for i in range(mullions + 1):
        t = i / max(1, mullions)
        mx = x1 + dx * t
        my = y1 + dy * t
        add_box(f"{prefix}_Mullion_{i}", (mx, my, z_base + height * 0.5), (0.072, 0.088, height + 0.004),
                "NUST_Teal_Metal", col_name, rot_z=ang)


def add_teal_railing(prefix: str, p1, p2, z_base: float, height: float = 1.05,
                     col_name: str = "04_Teal_Glass_And_Railings"):
    """Signature NUST turquoise horizontal-bar balcony railing with stainless top rail."""
    x1, y1 = p1
    x2, y2 = p2
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy)
    ang = math.atan2(dy, dx)
    cx, cy = (x1 + x2) * 0.5, (y1 + y2) * 0.5

    # Top brushed stainless handrail
    add_box(f"{prefix}_TopRail", (cx, cy, z_base + height), (length, 0.05, 0.05), "Stainless_Steel", col_name, rot_z=ang)
    # 4 turquoise horizontal bars
    for i, frac in enumerate([0.22, 0.42, 0.62, 0.82]):
        add_box(f"{prefix}_Bar_{i}", (cx, cy, z_base + height * frac), (length, 0.025, 0.025),
                "NUST_Teal_Metal", col_name, rot_z=ang)
    # Vertical stanchion posts every ~1.6m
    n_posts = max(2, int(round(length / 1.6)) + 1)
    for i in range(n_posts):
        t = i / (n_posts - 1)
        add_box(f"{prefix}_Post_{i}", (x1 + dx * t, y1 + dy * t, z_base + height * 0.5), (0.04, 0.04, height),
                "NUST_Teal_Metal", col_name, rot_z=ang)


def add_brick_parapet(prefix: str, p1, p2, z_base: float, height: float = 0.96,
                      col_name: str = "03_Masonry_Walls_And_Breezeway"):
    """Low terracotta face-brick courtyard parapet wall topped with dark-grey stone coping."""
    x1, y1 = p1
    x2, y2 = p2
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy)
    ang = math.atan2(dy, dx)
    cx, cy = (x1 + x2) * 0.5, (y1 + y2) * 0.5

    add_box(f"{prefix}_Wall", (cx, cy, z_base + (height - 0.08) * 0.5), (length, 0.24, height - 0.08),
            "NUST_Red_Brick", col_name, uv_scale=0.72, rot_z=ang)
    add_box(f"{prefix}_Coping", (cx, cy, z_base + height - 0.04), (length + 0.04, 0.30, 0.08),
            "Coping_Stone_Grey", col_name, rot_z=ang)


def add_caution_tape_barrier(prefix: str, p1, p2, z_base: float, facing: str = "-Y", include_sign: bool = True):
    """
    Signature Phase-2 Construction-in-Progress Barrier:
    2 dark stanchion posts + dual drooping yellow/black caution-tape ribbons + info stand sign!
    """
    col = "07_Caution_Tape_Barriers"
    x1, y1 = p1
    x2, y2 = p2
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy)
    ang = math.atan2(dy, dx)
    cx, cy = (x1 + x2) * 0.5, (y1 + y2) * 0.5

    # Two stanchion posts with weighted bases & yellow caps
    for tag, (px, py) in [("L", p1), ("R", p2)]:
        add_cylinder(f"{prefix}_Base_{tag}", (px, py, z_base + 0.03), 0.16, 0.06, "Gloss_Black_Plinth", col, segments=16)
        add_cylinder(f"{prefix}_Post_{tag}", (px, py, z_base + 0.56), 0.03, 1.06, "Dark_Steel_Slat", col, segments=14)
        add_cylinder(f"{prefix}_Cap_{tag}",  (px, py, z_base + 1.11), 0.038, 0.06, "NUST_Yellow_Trim", col, segments=14)

    # Dual yellow/black hazard caution-tape ribbons with slight sag & clean 2mm-offset front/back faces (100% manifold glTF!)
    # Front face normal is (+dy, -dx, 0) / length; offset front along +N_front and back along -N_front so both sides read upright L->R!
    nx_off, ny_off = (dy / (length + 1e-6)) * 0.002, (-dx / (length + 1e-6)) * 0.002
    for r_idx, z_h in enumerate([0.92, 0.56]):
        segs = 10
        tape_h = 0.11
        mesh = bpy.data.meshes.new(f"{prefix}_Tape_{r_idx}")
        verts = []
        faces = []
        # Front strip vertices (0 .. 2*segs+1)
        for s in range(segs + 1):
            t = s / segs
            sag = -0.055 * math.sin(math.pi * t)
            x, y, z = x1 + dx * t + nx_off, y1 + dy * t + ny_off, z_base + z_h + sag
            verts.append((x, y, z - tape_h * 0.5))
            verts.append((x, y, z + tape_h * 0.5))
        base_b = len(verts)
        # Back strip vertices offset -2mm (100% clean separate manifold faces!)
        for s in range(segs + 1):
            t = s / segs
            sag = -0.055 * math.sin(math.pi * t)
            x, y, z = x1 + dx * t - nx_off, y1 + dy * t - ny_off, z_base + z_h + sag
            verts.append((x, y, z - tape_h * 0.5))
            verts.append((x, y, z + tape_h * 0.5))
        for s in range(segs):
            i0 = s * 2
            j0 = base_b + s * 2
            faces.append((i0, i0 + 2, i0 + 3, i0 + 1))
            faces.append((j0 + 2, j0, j0 + 1, j0 + 3))
        mesh.from_pydata(verts, [], faces)
        uv = mesh.uv_layers.new(name="UVMap")
        repeats = max(1.0, length / 2.2)
        for fi, poly in enumerate(mesh.polygons):
            s = fi // 2
            u0 = (s / segs) * repeats
            u1 = ((s + 1) / segs) * repeats
            if fi % 2 == 0:
                coords = [(u0, 0), (u1, 0), (u1, 1), (u0, 1)]
            else:
                # Back face verts: (j0+2=left-bot, j0=right-bot, j0+1=right-top, j0+3=left-top) -> upright L->R!
                coords = [(repeats - u1, 0), (repeats - u0, 0), (repeats - u0, 1), (repeats - u1, 1)]
            for li, c_uv in zip(poly.loop_indices, coords):
                uv.data[li].uv = c_uv
        mesh.update()
        obj = bpy.data.objects.new(f"{prefix}_Tape_{r_idx}", mesh)
        obj.data.materials.append(MATS["Caution_Tape"])
        link_obj(obj, col)

    # Freestanding 'CONSTRUCTION IN PROGRESS' display sign placed slightly off-center (35%) so doors/posters stay clear
    if include_sign:
        sx = x1 + dx * 0.34
        sy = y1 + dy * 0.34
        add_box(f"{prefix}_SignBack", (sx, sy, z_base + 0.72), (0.94, 0.04, 0.48), "Dark_Steel_Slat", col, rot_z=ang)
        add_box(f"{prefix}_SignLeg",  (sx, sy, z_base + 0.26), (0.06, 0.06, 0.52), "Dark_Steel_Slat", col, rot_z=ang)
        add_box(f"{prefix}_SignFoot", (sx, sy, z_base + 0.02), (0.44, 0.34, 0.04), "Gloss_Black_Plinth", col, rot_z=ang)
        # Front & back readable sign faces offset by 0.024m
        off_x, off_y = math.sin(ang) * 0.024, -math.cos(ang) * 0.024
        p_front = add_image_panel(f"{prefix}_SignFront", (sx + off_x, sy + off_y, z_base + 0.72), 0.90, 0.45,
                                  "Caution_Stand_Sign", col, facing="-Y")
        p_front.rotation_euler = (0.0, 0.0, ang)
        p_back = add_image_panel(f"{prefix}_SignBackFace", (sx - off_x, sy - off_y, z_base + 0.72), 0.90, 0.45,
                                 "Caution_Stand_Sign", col, facing="-Y")
        p_back.rotation_euler = (0.0, 0.0, ang + math.pi)


# ── Build Complete NUST Technovation Centre (1:1 Metric Scale) ───────────────────
def build_building():
    ZG = 1.20   # Ground Floor slab elevation
    ZU = 4.80   # Upper 1st Floor slab elevation
    ZR = 8.40   # Roof eave elevation

    # ── 01. FRONT APPROACH PLAZA, LAWNS, GRANITE OPENING PLAQUE & TERRAZZO STEPS ─
    c1 = "01_Front_Plaza_And_Steps"
    # Outer campus boulevard & main front paved apron
    add_box("Campus_Boulevard_Road", (0, -18.5, -0.06), (48.0, 8.0, 0.12), "Asphalt_Road", c1, uv_scale=4.0)
    add_box("Front_Plaza_Paving", (0, -7.2, -0.05), (36.0, 14.8, 0.10), "Front_Walkway_Pavers", c1, uv_scale=2.2)
    # Signature red-brick bordered central front promenade
    add_box("Front_Promenade_Border", (0, -9.2, 0.01), (6.8, 10.4, 0.025), "Red_Paver_Border", c1, uv_scale=1.5)
    add_box("Front_Promenade_Inner",  (0, -9.2, 0.015), (5.2, 9.6, 0.025), "Front_Walkway_Pavers", c1, uv_scale=2.0)

    # Manicured green lawns left & right of front walkway
    for side, sx in [("West", -9.6), ("East", 9.6)]:
        add_box(f"Front_Lawn_{side}", (sx, -6.8, 0.03), (10.6, 10.6, 0.06), "Lawn_Grass", c1)
        add_box(f"Front_Lawn_Curb_{side}", (sx, -1.45, 0.09), (10.8, 0.18, 0.18), "White_Curb_Stone", c1)

    # 9-Step Wide Terrazzo Entrance Staircase (-2.6..+2.6, y = -4.2..0.0, z = 0..1.20)
    n_steps = 9
    for i in range(n_steps):
        step_h = ZG / n_steps
        step_d = 4.2 / n_steps
        z_top = (i + 1) * step_h
        y_ctr = -4.2 + (i + 0.5) * step_d
        add_box(f"Entry_Step_{i+1:02d}", (0.0, y_ctr, z_top * 0.5), (5.2, step_d + 0.02, z_top),
                "Terrazzo_Steps", c1, uv_scale=1.5)

    # Center stainless handrail up the entrance steps
    rail_len = math.hypot(4.2, ZG)
    rail_pitch = math.atan2(ZG, 4.2)
    add_cylinder("Entry_Center_Handrail", (0.0, -2.1, ZG * 0.5 + 0.90), 0.026, rail_len,
                 "Stainless_Steel", c1, segments=12, rot=(math.pi * 0.5 - rail_pitch, 0.0, 0.0))
    for i, ry in enumerate([-4.0, -2.1, -0.2]):
        rz = ZG * ((ry + 4.2) / 4.2)
        add_cylinder(f"Entry_Rail_Post_{i}", (0.0, ry, rz + 0.45), 0.022, 0.90, "Stainless_Steel", c1, segments=10)

    # Flanking brick step cheek walls & greenery planters
    for side, sx in [("West", -2.95), ("East", 2.95)]:
        add_box(f"Step_Cheek_Wall_{side}", (sx, -2.1, 0.65), (0.65, 4.3, 1.30), "NUST_Red_Brick", c1, uv_scale=1.2)
        add_box(f"Step_Cheek_Cap_{side}",  (sx, -2.1, 1.33), (0.72, 4.38, 0.08), "White_Curb_Stone", c1)

    # Exterior Commemorative Granite Opening Pedestal (left of steps, straight from 134113 @40s!)
    add_box("Opening_Pedestal_Brick", (-4.1, -2.6, 0.52), (1.15, 0.85, 1.04), "NUST_Red_Brick", c1, uv_scale=1.0)
    add_box("Opening_Pedestal_Cap",   (-4.1, -2.6, 1.08), (1.24, 0.94, 0.09), "White_Curb_Stone", c1)
    p_granite = add_box("Opening_Granite_Plaque", (-4.1, -2.6, 1.20), (0.86, 0.58, 0.06), "Gloss_Black_Plinth", c1)
    p_granite.rotation_euler = (math.radians(22), 0.0, 0.0)

    # ── 02. MAIN STRUCTURAL SLABS, FRONT COLONNADE & SIGNATURE NUST TRIM ────────
    c2 = "02_Colonnade_And_Structure"
    # Base podium skirt + Signature NUST Yellow plinth band across front & courtyard base!
    add_box("Building_Base_Podium_Front", (0, 1.6, ZG * 0.5), (30.2, 3.3, ZG), "Cream_Plaster", c2)
    add_box("Front_Yellow_Plinth_West", (-9.0, -0.06, 0.28), (12.2, 0.08, 0.56), "NUST_Yellow_Trim", c2)
    add_box("Front_Yellow_Plinth_East", ( 9.0, -0.06, 0.28), (12.2, 0.08, 0.56), "NUST_Yellow_Trim", c2)

    # Ground-floor veranda tiles (Front Colonnade + Breezeway + 4 Courtyard Arcades + Far Exit)
    add_box("Slab_Front_Colonnade", (0, 1.6, ZG - 0.06), (30.0, 3.2, 0.12), "Veranda_Tile_Grey", c2, uv_scale=2.0)
    add_box("Slab_Main_Breezeway",  (0, 7.2, ZG - 0.06), (5.4, 8.2, 0.12), "Veranda_Tile_Grey", c2, uv_scale=2.0)
    add_box("Slab_Arcade_South",    (0, 12.8, ZG - 0.06), (24.0, 3.2, 0.12), "Veranda_Tile_Grey", c2, uv_scale=2.0)
    add_box("Slab_Arcade_North",    (0, 32.4, ZG - 0.06), (24.0, 3.2, 0.12), "Veranda_Tile_Grey", c2, uv_scale=2.0)
    add_box("Slab_Arcade_West",     (-10.4, 22.6, ZG - 0.06), (3.2, 16.4, 0.12), "Veranda_Tile_Grey", c2, uv_scale=2.0)
    add_box("Slab_Arcade_East",     ( 10.4, 22.6, ZG - 0.06), (3.2, 16.4, 0.12), "Veranda_Tile_Grey", c2, uv_scale=2.0)
    add_box("Slab_Far_Exit",        (0, 37.4, ZG - 0.06), (24.0, 7.2, 0.12), "Veranda_Tile_Grey", c2, uv_scale=2.0)

    # Side building structural bases (West & East wings behind brick walls)
    add_box("Wing_Slab_West", (-13.5, 21.0, ZG * 0.5), (3.2, 36.0, ZG), "Cream_Plaster", c2)
    add_box("Wing_Slab_East", ( 13.5, 21.0, ZG * 0.5), (3.2, 36.0, ZG), "Cream_Plaster", c2)
    add_box("Wing_Front_Left_Block",  (-8.8, 7.2, ZG * 0.5), (12.4, 8.2, ZG), "Cream_Plaster", c2)
    add_box("Wing_Front_Right_Block", ( 8.8, 7.2, ZG * 0.5), (12.4, 8.2, ZG), "Cream_Plaster", c2)

    # Upper 1st-Floor Slabs (leaving open central courtyard & soaring double-height breezeway!)
    add_box("Upper_Slab_Front_West", (-8.8, 5.6, ZU - 0.15), (12.4, 11.2, 0.30), "Cream_Plaster", c2)
    add_box("Upper_Slab_Front_East", ( 8.8, 5.6, ZU - 0.15), (12.4, 11.2, 0.30), "Cream_Plaster", c2)
    # Thin walkway bridge at very front edge above colonnade + yellow fascia trim
    add_box("Upper_Front_Fascia_Yellow", (0, -0.05, ZU - 0.12), (30.1, 0.12, 0.24), "NUST_Yellow_Trim", c2)
    add_box("Upper_Slab_Arcade_South", (0, 12.8, ZU - 0.15), (24.0, 3.2, 0.30), "Cream_Plaster", c2)
    add_box("Upper_Slab_Arcade_North", (0, 32.4, ZU - 0.15), (24.0, 3.2, 0.30), "Cream_Plaster", c2)
    add_box("Upper_Slab_Arcade_West",  (-12.0, 22.6, ZU - 0.15), (6.0, 16.4, 0.30), "Cream_Plaster", c2)
    add_box("Upper_Slab_Arcade_East",  ( 12.0, 22.6, ZU - 0.15), (6.0, 16.4, 0.30), "Cream_Plaster", c2)
    add_box("Upper_Slab_North_Rear",   (0, 37.4, ZU - 0.15), (30.0, 7.0, 0.30), "Cream_Plaster", c2)

    # Roof Eave Slabs (around perimeter, open above central courtyard)
    add_box("Roof_Slab_South", (0, 7.2, ZR + 0.15), (30.4, 14.8, 0.30), "Ceiling_White", c2)
    add_box("Roof_Slab_North", (0, 35.8, ZR + 0.15), (30.4, 10.4, 0.30), "Ceiling_White", c2)
    add_box("Roof_Slab_West",  (-12.0, 22.6, ZR + 0.15), (6.4, 16.4, 0.30), "Ceiling_White", c2)
    add_box("Roof_Slab_East",  ( 12.0, 22.6, ZR + 0.15), (6.4, 16.4, 0.30), "Ceiling_White", c2)

    # Front Colonnade Columns (Ground + Upper, black plinth bases on Ground!)
    for idx, cx in enumerate([-13.5, -9.6, -5.6, -2.6, 2.6, 5.6, 9.6, 13.5]):
        add_nust_column(f"FrontCol_G_{idx}", cx, 0.32, ZG, ZU - ZG, has_black_plinth=True, col_name=c2)
        add_nust_column(f"FrontCol_U_{idx}", cx, 0.32, ZU, ZR - ZU, has_black_plinth=False, col_name=c2)

    # Courtyard Ring Colonnade Columns (open center breezeway sightline at x = ±2.4 instead of blocking x=0!)
    cy_cols_x = [-8.8, -5.4, -2.4, 2.4, 5.4, 8.8]
    for i, cx in enumerate(cy_cols_x):
        for tag, cy in [("S", 14.2), ("N", 31.0)]:
            add_nust_column(f"CourtCol_{tag}_G_{i}", cx, cy, ZG, ZU - ZG, has_black_plinth=True, col_name=c2)
            add_nust_column(f"CourtCol_{tag}_U_{i}", cx, cy, ZU, ZR - ZU, has_black_plinth=False, col_name=c2)
    for i, cy in enumerate([18.4, 22.6, 26.8]):
        for tag, cx in [("W", -8.8), ("E", 8.8)]:
            add_nust_column(f"CourtCol_{tag}_G_{i}", cx, cy, ZG, ZU - ZG, has_black_plinth=True, col_name=c2)
            add_nust_column(f"CourtCol_{tag}_U_{i}", cx, cy, ZU, ZR - ZU, has_black_plinth=False, col_name=c2)

    # ── 03. TERRACOTTA FACE-BRICK MASONRY WALLS & COURTYARD PARAPETS ────────────
    c3 = "03_Masonry_Walls_And_Breezeway"
    wall_h = ZR - ZG  # full 2-storey height = 7.2m

    # Main Breezeway Double-Height Brick Walls (Left & Right of entrance passage!)
    add_box("Breezeway_Brick_West", (-2.75, 7.2, ZG + wall_h * 0.5), (0.30, 8.2, wall_h), "NUST_Red_Brick", c3, uv_scale=0.72)
    add_box("Breezeway_Brick_East", ( 2.75, 7.2, ZG + wall_h * 0.5), (0.30, 8.2, wall_h), "NUST_Red_Brick", c3, uv_scale=0.72)

    # Front Facade Brick Piers flanking glass bays
    for tag, fx in [("W1", -14.8), ("W2", -4.0), ("E1", 4.0), ("E2", 14.8)]:
        add_box(f"Front_Brick_Pier_{tag}", (fx, 3.2, ZG + wall_h * 0.5), (1.6, 0.30, wall_h), "NUST_Red_Brick", c3, uv_scale=0.72)

    # Courtyard Inner Brick Perimeter Walls (behind the 3.2m arcade, framing glass bays!)
    add_box("CourtWall_South_West", (-7.4, 11.2, ZG + wall_h * 0.5), (9.2, 0.30, wall_h), "NUST_Red_Brick", c3, uv_scale=0.72)
    add_box("CourtWall_South_East", ( 7.4, 11.2, ZG + wall_h * 0.5), (9.2, 0.30, wall_h), "NUST_Red_Brick", c3, uv_scale=0.72)

    # West & East courtyard arcade brick walls (leaving center glass bays for VR Lab & West Corridor!)
    for side, wx in [("West", -12.0), ("East", 12.0)]:
        add_box(f"CourtWall_{side}_South", (wx, 15.8, ZG + wall_h * 0.5), (0.30, 9.2, wall_h), "NUST_Red_Brick", c3, uv_scale=0.72)
        add_box(f"CourtWall_{side}_North", (wx, 29.4, ZG + wall_h * 0.5), (0.30, 9.2, wall_h), "NUST_Red_Brick", c3, uv_scale=0.72)
        add_box(f"CourtWall_{side}_MidUpper", (wx, 22.6, ZU + (ZR - ZU) * 0.5), (0.30, 4.4, ZR - ZU), "NUST_Red_Brick", c3, uv_scale=0.72)
        ox = -15.0 if wx < 0 else 15.0
        add_box(f"Outer_Brick_Wall_{side}", (ox, 20.0, ZG + wall_h * 0.5), (0.32, 34.0, wall_h), "NUST_Red_Brick", c3, uv_scale=0.76)

    # North Courtyard Wall (leaving central far exit breezeway + stairwell opening!)
    add_box("CourtWall_North_West", (-7.4, 34.0, ZG + wall_h * 0.5), (9.2, 0.30, wall_h), "NUST_Red_Brick", c3, uv_scale=0.72)
    add_box("CourtWall_North_East", (10.5, 34.0, ZG + wall_h * 0.5), (3.0, 0.30, wall_h), "NUST_Red_Brick", c3, uv_scale=0.72)
    add_box("Rear_Outer_Brick_West", (-8.8, 40.8, ZG + wall_h * 0.5), (12.4, 0.30, wall_h), "NUST_Red_Brick", c3, uv_scale=0.76)
    add_box("Rear_Outer_Brick_East", ( 8.8, 40.8, ZG + wall_h * 0.5), (12.4, 0.30, wall_h), "NUST_Red_Brick", c3, uv_scale=0.76)

    # Low Terracotta Brick Parapets ringing Ground-Floor Courtyard Veranda (with openings for stairs!)
    add_brick_parapet("Parapet_South_W", (-8.8, 14.2), (-2.2, 14.2), ZG, col_name=c3)
    add_brick_parapet("Parapet_South_E", ( 2.2, 14.2), ( 8.8, 14.2), ZG, col_name=c3)
    add_brick_parapet("Parapet_North_W", (-8.8, 31.0), (-2.2, 31.0), ZG, col_name=c3)
    add_brick_parapet("Parapet_North_E", ( 2.2, 31.0), ( 8.8, 31.0), ZG, col_name=c3)
    add_brick_parapet("Parapet_West",    (-8.8, 14.2), (-8.8, 31.0), ZG, col_name=c3)
    add_brick_parapet("Parapet_East",    ( 8.8, 14.2), ( 8.8, 31.0), ZG, col_name=c3)

    # ── 04. SIGNATURE NUST TEAL GLASS BAYS, RAILINGS & OPEN STAIRWELL ───────────
    c4 = "04_Teal_Glass_And_Railings"
    # Front Ground & Upper Teal Glass Facades
    add_teal_glass_bay("FrontGlass_G_W", (-13.6, 3.2), (-5.2, 3.2), ZG, 3.45, mullions=5, col_name=c4)
    add_teal_glass_bay("FrontGlass_G_E", ( 5.2, 3.2), (13.6, 3.2), ZG, 3.45, mullions=5, col_name=c4)
    add_teal_glass_bay("FrontGlass_U_W", (-13.6, 3.2), (-5.2, 3.2), ZU, 3.45, mullions=5, col_name=c4)
    add_teal_glass_bay("FrontGlass_U_E", ( 5.2, 3.2), (13.6, 3.2), ZU, 3.45, mullions=5, col_name=c4)

    # Courtyard Virtual Reality Lab Glass Entrance (East Wall) & West Side Glass Bay
    add_teal_glass_bay("VRLab_Glass_Doors", (11.95, 20.4), (11.95, 24.8), ZG, 3.40, mullions=4, col_name=c4)
    add_teal_glass_bay("West_Glass_Doors",  (-11.95, 20.4), (-11.95, 24.8), ZG, 3.40, mullions=4, col_name=c4)
    # Teal louvered doors in the breezeway West wall (straight from photo 134810!)
    add_box("Breezeway_Teal_Door_1", (-2.58, 5.4, ZG + 1.15), (0.06, 1.05, 2.30), "NUST_Teal_Metal", c4)
    add_box("Breezeway_Teal_Door_2", (-2.58, 8.6, ZG + 1.15), (0.06, 1.05, 2.30), "NUST_Teal_Metal", c4)

    # Upper Balcony Teal Horizontal-Bar Railings (Front + All 4 Courtyard Sides!)
    add_teal_railing("UpperRail_Front_W", (-13.5, 0.32), (-2.6, 0.32), ZU, col_name=c4)
    add_teal_railing("UpperRail_Front_E", (  2.6, 0.32), (13.5, 0.32), ZU, col_name=c4)
    add_teal_railing("UpperRail_Court_S", (-8.8, 14.2), ( 8.8, 14.2), ZU, col_name=c4)
    add_teal_railing("UpperRail_Court_N", (-8.8, 31.0), ( 8.8, 31.0), ZU, col_name=c4)
    add_teal_railing("UpperRail_Court_W", (-8.8, 14.2), (-8.8, 31.0), ZU, col_name=c4)
    add_teal_railing("UpperRail_Court_E", ( 8.8, 14.2), ( 8.8, 31.0), ZU, col_name=c4)

    # Open 2-Flight Concrete Staircase with Teal Balustrade (North-East Stairwell: Ground 1.2m -> Upper 4.8m!)
    stair_steps = 16
    rise_total = ZU - ZG
    for i in range(stair_steps):
        sh = rise_total / stair_steps
        sd = 4.6 / stair_steps
        z_top = ZG + (i + 1) * sh
        y_c = 34.4 + (i + 0.5) * sd
        add_box(f"Stairwell_Step_{i+1:02d}", (5.6, y_c, ZG + (i + 0.5) * sh), (2.2, sd + 0.02, sh),
                "Terrazzo_Steps", c4, uv_scale=1.2)
    # Sloped teal stair railing + stainless handrail
    sr_len = math.hypot(4.6, rise_total)
    sr_pitch = math.atan2(rise_total, 4.6)
    for r_tag, rx in [("Inner", 4.55), ("Outer", 6.65)]:
        add_cylinder(f"Stair_Handrail_{r_tag}", (rx, 36.7, ZG + rise_total * 0.5 + 0.95), 0.025, sr_len,
                     "Stainless_Steel", c4, segments=10, rot=(math.pi * 0.5 - sr_pitch, 0.0, 0.0))
        add_box(f"Stair_TealGuard_{r_tag}", (rx, 36.7, ZG + rise_total * 0.5 + 0.50), (0.04, sr_len, 0.14),
                "NUST_Teal_Metal", c4)
        bpy.data.objects[f"Stair_TealGuard_{r_tag}"].rotation_euler = (sr_pitch, 0.0, 0.0)

    # ── 05. CENTRAL COURTYARD 3D PAVERS, GEOMETRIC TURF PADS, BENCHES & CANOPY ──
    c5 = "05_Courtyard_Plaza_And_Canopy"
    ZC = 0.75  # Sunken central courtyard level (3 steps down from 1.20m veranda!)
    add_box("Courtyard_3D_Paver_Floor", (0.0, 22.6, ZC - 0.06), (17.8, 17.0, 0.12),
            "Courtyard_3D_Pavers", c5, uv_scale=1.8)
    # Signature yellow base accent band around courtyard inner podium edge (from 134324 @14s!)
    for tag, pos, sz in [
        ("S", (0, 14.32, 0.96), (17.6, 0.06, 0.42)),
        ("N", (0, 30.88, 0.96), (17.6, 0.06, 0.42)),
        ("W", (-8.68, 22.6, 0.96), (0.06, 16.6, 0.42)),
        ("E", ( 8.68, 22.6, 0.96), (0.06, 16.6, 0.42)),
    ]:
        add_box(f"Courtyard_YellowBase_{tag}", pos, sz, "NUST_Yellow_Trim", c5)

    # 3 Terraced Steps descending from South & North Verandas into Central Courtyard
    for end_tag, y_start, step_dir in [("South", 14.4, 1.0), ("North", 30.8, -1.0)]:
        for i in range(3):
            z_step = ZG - (i + 1) * ((ZG - ZC) / 3.0)
            y_pos = y_start + step_dir * (0.25 + i * 0.42)
            add_box(f"Court_Step_{end_tag}_{i+1}", (0.0, y_pos, (z_step + ZC) * 0.5), (4.4, 0.44, max(0.08, z_step - ZC + 0.08)),
                    "White_Curb_Stone", c5)

    # Signature White-Curbed Geometric Green Turf Square Frame + Center Island (clean zero-overlap joins!)
    # Continuous white base ring (outer 8.84 x 8.64 minus inner 5.0 x 4.8) made from 4 non-overlapping slabs
    add_box("Turf_Curb_S", ( 0.0, 19.3, ZC + 0.11), (8.84, 2.04, 0.22), "White_Curb_Stone", c5)
    add_box("Turf_Curb_N", ( 0.0, 25.9, ZC + 0.11), (8.84, 2.04, 0.22), "White_Curb_Stone", c5)
    add_box("Turf_Curb_W", (-3.4, 22.6, ZC + 0.11), (2.04, 4.56, 0.22), "White_Curb_Stone", c5)
    add_box("Turf_Curb_E", ( 3.4, 22.6, ZC + 0.11), (2.04, 4.56, 0.22), "White_Curb_Stone", c5)
    add_box("Turf_Grass_S", ( 0.0, 19.3, ZC + 0.235), (8.56, 1.76, 0.05), "Turf_Green", c5)
    add_box("Turf_Grass_N", ( 0.0, 25.9, ZC + 0.235), (8.56, 1.76, 0.05), "Turf_Green", c5)
    add_box("Turf_Grass_W", (-3.4, 22.6, ZC + 0.235), (1.76, 4.84, 0.05), "Turf_Green", c5)
    add_box("Turf_Grass_E", ( 3.4, 22.6, ZC + 0.235), (1.76, 4.84, 0.05), "Turf_Green", c5)
    add_box("Turf_Center_Island_Curb",  (0.0, 22.6, ZC + 0.13), (2.44, 2.04, 0.26), "White_Curb_Stone", c5)
    add_box("Turf_Center_Island_Grass", (0.0, 22.6, ZC + 0.275), (2.18, 1.78, 0.05), "Turf_Green", c5)

    # Iconic Curved Circular Raised Green Turf Planter (SE Corner — straight from 134648!)
    add_cylinder("SE_Curved_Planter_Curb",  (6.2, 16.6, ZC + 0.24), 2.05, 0.48, "White_Curb_Stone", c5, segments=28)
    add_cylinder("SE_Curved_Planter_Grass", (6.2, 16.6, ZC + 0.49), 1.92, 0.06, "Turf_Green", c5, segments=28)

    # Outdoor Courtyard Concrete Benches along North wall (from 134324 @14s!)
    for b_idx, bx in enumerate([-6.2, -3.8, 3.8, 6.2]):
        add_box(f"Courtyard_Bench_Top_{b_idx}", (bx, 29.8, ZC + 0.46), (1.65, 0.48, 0.08), "White_Curb_Stone", c5)
        add_box(f"Courtyard_Bench_LegL_{b_idx}", (bx - 0.62, 29.8, ZC + 0.21), (0.14, 0.42, 0.42), "Coping_Stone_Grey", c5)
        add_box(f"Courtyard_Bench_LegR_{b_idx}", (bx + 0.62, 29.8, ZC + 0.21), (0.14, 0.42, 0.42), "Coping_Stone_Grey", c5)

    # Curved Arched Teal-Steel Courtyard Roof Canopy (spanning upper deck perimeter — from 134627 & 134648!)
    for side_tag, cy_pos in [("South", 12.6), ("North", 32.6)]:
        for i in range(6):
            angle_t = -0.35 + (i / 5.0) * 0.70
            z_arc = ZR + 0.75 + 0.55 * math.cos(angle_t * 2.2)
            x_arc = -10.5 + (i / 5.0) * 21.0
            add_box(f"Canopy_Truss_{side_tag}_{i}", (x_arc, cy_pos, ZR + 0.95), (0.14, 4.2, 0.14), "NUST_Teal_Metal", c5)
        add_box(f"Canopy_Deck_{side_tag}", (0.0, cy_pos, ZR + 1.08), (22.4, 4.4, 0.08), "Canopy_Skylight", c5)
        add_box(f"Canopy_Trim_{side_tag}", (0.0, cy_pos + (2.2 if side_tag == "South" else -2.2), ZR + 1.05),
                (22.4, 0.14, 0.18), "NUST_Teal_Metal", c5)

    # ── 06. REAL PHOTO-MAPPED NUST SIGNAGE, MONUMENT WALL & VR LAB POSTER ───────
    c6 = "06_Signage_And_VR_Lab"
    # Iconic TECHNOVATION CENTRE Monument Wall on Breezeway East Brick Wall (facing -X into passage!)
    add_box("Monument_Backing_Frame", (2.56, 7.3, ZG + 1.95), (0.06, 4.6, 2.30), "Dark_Steel_Slat", c6)
    add_image_panel("Monument_Wall_RealPhoto", (2.51, 7.3, ZG + 1.95), 4.50, 2.22,
                    "Sign_Monument_Wall", c6, facing="-X")
    # 3D decorative brushed steel vertical slats framing the left/right edges cleanly without overlapping the photo
    for i, sy in enumerate([4.82, 4.94, 9.66, 9.78]):
        add_box(f"Monument_Slat_3D_{i}", (2.56, sy, ZG + 1.95), (0.07, 0.05, 2.28), "Dark_Steel_Slat", c6)

    # Real TECHNOVATION CENTRE — VIRTUAL REALITY LAB Poster mounted cleanly on the East Glass Double Doors!
    add_box("VRLab_Poster_Frame", (11.86, 22.9, ZG + 1.72), (0.03, 0.88, 1.24), "White_Curb_Stone", c6)
    add_image_panel("VRLab_Real_Poster", (11.83, 22.9, ZG + 1.72), 0.84, 1.18,
                    "Sign_VR_Lab_Poster", c6, facing="-X")

    # ── 07. YELLOW/BLACK 'CONSTRUCTION IN PROGRESS' CAUTION TAPE BARRIERS ───────
    # Literally toggle this collection off in Blender as your club unlocks Phase 2 wings!
    add_caution_tape_barrier("Tape_Front_LeftWing",  (-5.2, 0.45),  (-5.2, 2.95),  ZG, include_sign=True)
    add_caution_tape_barrier("Tape_Front_RightWing", ( 5.2, 0.45),  ( 5.2, 2.95),  ZG, include_sign=True)
    add_caution_tape_barrier("Tape_West_SideWing",   (-11.4, 20.6), (-11.4, 24.6), ZG, include_sign=True)
    add_caution_tape_barrier("Tape_VRLab_Interior",  ( 11.4, 20.6), ( 11.4, 24.6), ZG, include_sign=True)
    add_caution_tape_barrier("Tape_Upper_WestWing",  (-8.6, 31.2),  (-8.6, 33.8),  ZU, include_sign=True)

    # ── 08. BULAWAYO DAYLIGHT SUN, SKY & WALKTHROUGH CAMERAS ────────────────────
    c8 = "08_Lighting_And_Cameras"
    world = bpy.data.worlds.new("Bulawayo_Daylight")
    bpy.context.scene.world = world
    world.use_nodes = True
    wnt = world.node_tree
    bg = wnt.nodes.get("Background")
    sky = wnt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = 'NISHITA'
    sky.sun_elevation = math.radians(46)
    sky.sun_rotation = math.radians(35)
    sky.air_density = 1.1
    bg.inputs["Strength"].default_value = 0.35
    wnt.links.new(sky.outputs["Color"], bg.inputs["Color"])

    # Warm midday Zimbabwe sunlight casting crisp colonnade shadows (balanced exposure)
    sun_data = bpy.data.lights.new("Sun_Zimbabwe_Daylight", type='SUN')
    sun_data.energy = 2.6
    sun_data.color = (1.0, 0.96, 0.90)
    sun_data.angle = math.radians(1.4)
    sun_obj = bpy.data.objects.new("Sun_Zimbabwe_Daylight", sun_data)
    sun_obj.rotation_euler = (math.radians(44), math.radians(16), math.radians(-38))
    link_obj(sun_obj, c8)

    # Soft architectural fill light inside the breezeway illuminating the Monument Wall
    mon_light = bpy.data.lights.new("Monument_Accent_Light", type='AREA')
    mon_light.energy = 140.0
    mon_light.size = 3.5
    mon_light.color = (1.0, 0.95, 0.88)
    ml_obj = bpy.data.objects.new("Monument_Accent_Light", mon_light)
    ml_obj.location = (0.4, 7.3, ZG + 3.2)
    ml_obj.rotation_euler = (0.0, math.radians(-52), 0.0)
    link_obj(ml_obj, c8)

    # 4 Preview Cameras along the exact Hero Walkthrough Path (1.65m VR human eye height!)
    cam_specs = [
        ("Cam_01_Front_Approach", (0.0, -11.5, 1.85),      (0.0,  2.5, 3.2), 26.0),
        ("Cam_02_Monument_Wall",  (-1.9, 5.2,  ZG + 1.65), (2.5,  7.6, ZG + 1.85), 24.0),
        ("Cam_03_Courtyard_Hero", (-4.2, 14.9, ZG + 1.65), (2.2, 25.0, ZG + 1.25), 24.0),
        ("Cam_04_VRLab_And_Tape", ( 7.0, 20.2, ZG + 1.65), (11.8, 22.8, ZG + 1.45), 26.0),
    ]
    cameras = []
    for cname, loc, target, lens in cam_specs:
        cd = bpy.data.cameras.new(cname)
        cd.lens = lens
        cd.clip_end = 250.0
        co = bpy.data.objects.new(cname, cd)
        co.location = loc
        direction = Vector(target) - Vector(loc)
        co.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        link_obj(co, c8)
        cameras.append(co)

    bpy.context.scene.camera = cameras[0]
    return cameras


def count_triangles() -> int:
    total = 0
    for obj in bpy.data.objects:
        if obj.type == 'MESH' and obj.data:
            obj.data.calc_loop_triangles()
            total += len(obj.data.loop_triangles)
    return total


def configure_fast_render():
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 14
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.render.resolution_x = 960
    scene.render.resolution_y = 540
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'AgX'


def main():
    reset_scene()
    init_materials()
    cameras = build_building()

    tris = count_triangles()
    print(f"\n[STATS] Total Objects: {len(bpy.data.objects)} | Total Triangles: {tris:,} (VR Budget Target: < 50,000)")

    # Save clean editable native Blender file (and convert texture paths to portable relative paths!)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT))
    try:
        bpy.ops.file.make_paths_relative()
        bpy.ops.wm.save_mainfile()
    except Exception:
        pass
    print(f"[SAVED] Editable Blender file -> {BLEND_OUT}")

    # Export optimized GLB (glTF 2.0) ready for WebXR & VR headsets!
    bpy.ops.export_scene.gltf(
        filepath=str(GLB_OUT),
        export_format='GLB',
        export_texcoords=True,
        export_normals=True,
        export_materials='EXPORT',
        export_lights=False,
        export_cameras=False,
        export_yup=True,
    )
    print(f"[EXPORTED] WebXR/VR GLB -> {GLB_OUT} ({GLB_OUT.stat().st_size / (1024*1024):.2f} MB)")

    # Render crisp architectural inspection views along the walkthrough path (filter via RENDER_ONLY env var if desired)
    render_filter = os.environ.get("RENDER_ONLY", "").strip()
    if render_filter.lower() == "none":
        return
    wanted = {x.strip() for x in render_filter.split(",") if x.strip()} if render_filter else None
    configure_fast_render()
    for cam in cameras:
        if wanted and cam.name not in wanted:
            continue
        bpy.context.scene.camera = cam
        out_png = REF_DIR / f"render_{cam.name.lower()}.png"
        bpy.context.scene.render.filepath = str(out_png)
        bpy.ops.render.render(write_still=True)
        print(f"[RENDERED] {out_png.name}")


if __name__ == "__main__":
    main()
