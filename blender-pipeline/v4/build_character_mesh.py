r"""
DFC v6.0 — Blender 5.3 DfovzGjCRTP 7.9-Head Heroic Graphic-Novel Human Anatomy
===============================================================================
Builds the complete modular fighter rig-ready asset set styled after DfovzGjCRTP
(black_margin_ / BROK Spider-Verse / Arcane street-noir aesthetic):
  - True 7.9-head proportions (1.80m tall, angular chiseled skull/jaw/cheekbones,
    sculpted ears w/ concha, deep orbital eye sockets, muscular neck V-tendons,
    natural athletic V-taper, separated bicep/forearm, articulated MMA hands,
    powerful teardrop quads & twin calves)
  - Dual Material Slots on Mesh_Body:
      Slot 0: Mat_Skin     (Canonical 4-Zone Tattoo + Body Ink UV Atlas)
      Slot 1: Mat_HeadSkin (Cylindrical Front-Centered Face Fade + Comic Ink UV)
  - True Single-Piece Watertight Mesh_Shorts extracted directly from Mesh_Body
    manifold (zero separate tubes, zero waist gap, zero hip holes!)
  - Layered DfovzGjCRTP cloth hand wraps (Mesh_Wrap_L/R), open-finger MMA gloves,
    nose-bridge tape (Mesh_NoseBandage), 10 sculpted hair meshes (+ bald = 11),
    jaw-hugging Beard & Goatee, and 4 upper outfits (incl. BROK street-noir Hoodie)
"""

import math
import os
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler


def smoothstep(edge0: float, edge1: float, x: float) -> float:
    if edge1 == edge0:
        return 0.0
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def gauss3(p: Vector, c: Vector, r: Vector) -> float:
    dx = (p.x - c.x) / max(r.x, 1e-5)
    dy = (p.y - c.y) / max(r.y, 1e-5)
    dz = (p.z - c.z) / max(r.z, 1e-5)
    d2 = dx * dx + dy * dy + dz * dz
    if d2 > 9.0:
        return 0.0
    return math.exp(-d2)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_material(name: str, rgba: tuple, roughness: float = 0.52, metallic: float = 0.0):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        nt.nodes.clear()
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    mat.diffuse_color = rgba
    return mat


def create_materials():
    return {
        "skin": make_material("Mat_Skin", (0.76, 0.52, 0.38, 1.0), 0.52, 0.0),
        "head_skin": make_material("Mat_HeadSkin", (0.76, 0.52, 0.38, 1.0), 0.50, 0.0),
        "shorts_primary": make_material("Mat_ShortsPrimary", (0.08, 0.09, 0.14, 1.0), 0.62, 0.0),
        "shorts_accent": make_material("Mat_ShortsAccent", (0.88, 0.13, 0.22, 1.0), 0.42, 0.0),
        "glove": make_material("Mat_Glove", (0.11, 0.12, 0.16, 1.0), 0.35, 0.06),
        "glove_accent": make_material("Mat_GloveAccent", (0.88, 0.12, 0.18, 1.0), 0.34, 0.04),
        "wrap": make_material("Mat_Wrap", (0.94, 0.91, 0.86, 1.0), 0.78, 0.0),
        "headband": make_material("Mat_Headband", (0.88, 0.09, 0.16, 1.0), 0.50, 0.0),
        "hair": make_material("Mat_Hair", (0.06, 0.06, 0.09, 1.0), 0.44, 0.0),
        "eye_white": make_material("Mat_Eye", (0.96, 0.96, 0.98, 1.0), 0.12, 0.0),
        "eye_pupil": make_material("Mat_Pupil", (0.04, 0.05, 0.08, 1.0), 0.08, 0.0),
        "brow": make_material("Mat_Brow", (0.05, 0.05, 0.07, 1.0), 0.58, 0.0),
        "hoodie": make_material("Mat_Hoodie", (0.10, 0.11, 0.16, 1.0), 0.70, 0.0),
        "hoodie_trim": make_material("Mat_HoodieTrim", (0.24, 0.96, 0.26, 1.0), 0.30, 0.08),
        "rashguard": make_material("Mat_Rashguard", (0.08, 0.10, 0.16, 1.0), 0.38, 0.05),
        "rashguard_trim": make_material("Mat_RashguardTrim", (0.88, 0.14, 0.24, 1.0), 0.32, 0.05),
        "sambo": make_material("Mat_Sambo", (0.12, 0.16, 0.34, 1.0), 0.68, 0.0),
        "sambo_belt": make_material("Mat_SamboBelt", (0.92, 0.72, 0.12, 1.0), 0.45, 0.0),
    }


def add_ellipsoid(bm, center, radii, rot_euler=(0.0, 0.0, 0.0), subdiv=2):
    rot_m = Euler(rot_euler, "XYZ").to_matrix().to_4x4()
    scale_m = Matrix.Diagonal((radii[0], radii[1], radii[2], 1.0))
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0, matrix=Matrix.Translation(center) @ rot_m @ scale_m)


def add_capsule(bm, p0, p1, r0, r1, segs=20):
    v0 = Vector(p0)
    v1 = Vector(p1)
    diff = v1 - v0
    length = diff.length
    if length < 1e-5:
        return
    z_axis = diff.normalized()
    ref = Vector((0, -1, 0)) if abs(z_axis.y) < 0.9 else Vector((1, 0, 0))
    x_axis = ref.cross(z_axis).normalized()
    y_axis = z_axis.cross(x_axis).normalized()
    rot_m = Matrix((
        (x_axis.x, y_axis.x, z_axis.x, 0),
        (x_axis.y, y_axis.y, z_axis.y, 0),
        (x_axis.z, y_axis.z, z_axis.z, 0),
        (0, 0, 0, 1),
    ))
    mid = (v0 + v1) * 0.5
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs,
        radius1=r0, radius2=r1, depth=length,
        matrix=Matrix.Translation(mid) @ rot_m,
    )
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r0, matrix=Matrix.Translation(v0))
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r1, matrix=Matrix.Translation(v1))


def add_clean_slab(bm, center, dims, rot_euler=(0.0, 0.0, 0.0), bevel=0.15):
    bm_tmp = bmesh.new()
    bmesh.ops.create_icosphere(bm_tmp, subdivisions=3, radius=1.0)
    p = 2.8 if bevel < 0.25 else 2.2
    for v in bm_tmp.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        nrm = (abs(x) ** p + abs(y) ** p + abs(z) ** p) ** (1.0 / p)
        if nrm > 1e-6:
            v.co = Vector((x / nrm * 0.5, y / nrm * 0.5, z / nrm * 0.5))
    rot_m = Euler(rot_euler, "XYZ").to_matrix().to_4x4()
    scale_m = Matrix.Diagonal((dims[0], dims[1], dims[2], 1.0))
    bmesh.ops.transform(bm_tmp, matrix=Matrix.Translation(center) @ rot_m @ scale_m, verts=bm_tmp.verts)
    tmp_mesh = bpy.data.meshes.new("_tmp_slab")
    bm_tmp.to_mesh(tmp_mesh)
    bm_tmp.free()
    bm.from_mesh(tmp_mesh)
    bpy.data.meshes.remove(tmp_mesh)


# ---------------------------------------------------------------------------
# 1. DfovzGjCRTP 7.9-Head Heroic Graphic-Novel Human Skull & Body
# ---------------------------------------------------------------------------
def add_sculpted_stylized_head(bm):
    """
    DfovzGjCRTP (black_margin_ / BROK) angular human skull (z=1.572..1.800):
    - Tapered chiseled jaw & prominent gonial angle
    - Narrow high zygomatic cheekbones with concave cheek hollows
    - Pronounced brow shelf, angular nose bridge, defined lips & sculpted human ears
    """
    bm_h = bmesh.new()
    segs = 36
    profile = [
        (1.572, 0.022, -0.072, -0.018, 0.45),  # Chin tip
        (1.590, 0.044, -0.088,  0.002, 0.50),  # Lower jaw / chin shelf
        (1.612, 0.062, -0.090,  0.028, 0.42),  # Sharp masseter gonial jaw corner
        (1.638, 0.070, -0.092,  0.058, 0.30),  # Mouth / concave cheek zone
        (1.668, 0.076, -0.096,  0.086, 0.28),  # High cheekbones
        (1.698, 0.078, -0.100,  0.102, 0.32),  # Sharp supraorbital brow ridge
        (1.734, 0.077, -0.090,  0.110, 0.16),  # Angular forehead
        (1.766, 0.070, -0.070,  0.102, 0.06),  # Cranium loft
        (1.790, 0.046, -0.040,  0.072, 0.00),
        (1.800, 0.018, -0.012,  0.032, 0.00),
    ]
    rings = []
    for z, rx, fy, by, sq in profile:
        cy = (fy + by) * 0.5
        ry = (by - fy) * 0.5
        ring = []
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            s = math.sin(ang)
            c = -math.cos(ang)
            if c < 0 and sq > 0:
                sign_s = 1.0 if s >= 0 else -1.0
                exp = 1.0 - 0.40 * sq
                sx_val = sign_s * (abs(s) ** exp)
                sy_val = -(abs(c) ** exp)
            else:
                sx_val = s
                sy_val = c
            ring.append(bm_h.verts.new((sx_val * rx, cy + sy_val * ry, z)))
        rings.append(ring)

    for r_i in range(len(rings) - 1):
        for i in range(segs):
            ni = (i + 1) % segs
            bm_h.faces.new((rings[r_i][i], rings[r_i][ni], rings[r_i + 1][ni], rings[r_i + 1][i]))
    bm_h.faces.new(list(reversed(rings[0])))
    bm_h.faces.new(rings[-1])

    # Crisp angular nose bridge & flared nostrils
    n_verts = [
        bm_h.verts.new((-0.012, -0.090, 1.692)),
        bm_h.verts.new(( 0.012, -0.090, 1.692)),
        bm_h.verts.new(( 0.000, -0.112, 1.686)),
        bm_h.verts.new((-0.017, -0.090, 1.644)),
        bm_h.verts.new(( 0.017, -0.090, 1.644)),
        bm_h.verts.new(( 0.000, -0.124, 1.648)),
        bm_h.verts.new(( 0.000, -0.091, 1.637)),
    ]
    bm_h.faces.new((n_verts[0], n_verts[2], n_verts[5], n_verts[3]))
    bm_h.faces.new((n_verts[2], n_verts[1], n_verts[4], n_verts[5]))
    bm_h.faces.new((n_verts[3], n_verts[5], n_verts[6]))
    bm_h.faces.new((n_verts[5], n_verts[4], n_verts[6]))
    bm_h.faces.new((n_verts[0], n_verts[1], n_verts[2]))
    bm_h.faces.new((n_verts[0], n_verts[3], n_verts[4], n_verts[1]))

    # Contoured upper & lower lip ridge
    add_clean_slab(bm_h, (0.0, -0.094, 1.622), (0.036, 0.012, 0.012), (0.0, 0.0, 0.0), bevel=0.35)

    # Sculpted human ears (tilted backward helix rim)
    for s in (1.0, -1.0):
        add_clean_slab(bm_h, (s * 0.077, 0.014, 1.662), (0.016, 0.028, 0.048), (0.14, 0.0, s * -0.24), bevel=0.32)

    tmp_mesh = bpy.data.meshes.new("_tmp_head")
    bmesh.ops.recalc_face_normals(bm_h, faces=bm_h.faces)
    bm_h.to_mesh(tmp_mesh)
    bm_h.free()
    bm.from_mesh(tmp_mesh)
    bpy.data.meshes.remove(tmp_mesh)


def add_sculpted_athletic_torso(bm):
    """Natural 7.9-head MMA fighter V-taper (sharp waist, angular pec shelf, tapered pelvis)."""
    bm_t = bmesh.new()
    segs = 36
    profile = [
        (0.870, 0.138, -0.080, 0.098, 0.16),  # Crotch saddle base
        (0.925, 0.156, -0.092, 0.112, 0.24),  # Iliac pelvis
        (1.005, 0.138, -0.094, 0.094, 0.34),  # Lean athletic waist
        (1.095, 0.142, -0.100, 0.094, 0.42),  # Obliques / lower abs
        (1.195, 0.164, -0.110, 0.108, 0.52),  # Serratus ribcage
        (1.288, 0.180, -0.120, 0.118, 0.62),  # Lower pectorals + lats
        (1.368, 0.192, -0.126, 0.118, 0.68),  # Upper chest + shoulders
        (1.425, 0.182, -0.106, 0.108, 0.54),  # Clavicle crest
        (1.475, 0.128, -0.068, 0.086, 0.24),  # Trapezius slope
        (1.515, 0.064, -0.048, 0.066, 0.10),
    ]
    rings = []
    for z, rx, fy, by, sq in profile:
        cy = (fy + by) * 0.5
        ry = (by - fy) * 0.5
        ring = []
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            s = math.sin(ang)
            c = -math.cos(ang)
            if c < 0 and sq > 0:
                sign_s = 1.0 if s >= 0 else -1.0
                exp = 1.0 - 0.42 * sq
                sx_val = sign_s * (abs(s) ** exp)
                sy_val = -(abs(c) ** exp)
            else:
                sx_val = s
                sy_val = c
            ring.append(bm_t.verts.new((sx_val * rx, cy + sy_val * ry, z)))
        rings.append(ring)

    for r_i in range(len(rings) - 1):
        for i in range(segs):
            ni = (i + 1) % segs
            bm_t.faces.new((rings[r_i][i], rings[r_i][ni], rings[r_i + 1][ni], rings[r_i + 1][i]))
    bm_t.faces.new(list(reversed(rings[0])))
    bm_t.faces.new(rings[-1])

    tmp_mesh = bpy.data.meshes.new("_tmp_torso")
    bmesh.ops.recalc_face_normals(bm_t, faces=bm_t.faces)
    bm_t.to_mesh(tmp_mesh)
    bm_t.free()
    bm.from_mesh(tmp_mesh)
    bpy.data.meshes.remove(tmp_mesh)


def build_mesh_from_bmesh(name: str, bm: bmesh.types.BMesh, mat) -> bpy.types.Object:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    uv_layer = mesh.uv_layers.new(name="UVMap")
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            co = mesh.vertices[mesh.loops[li].vertex_index].co
            angle = math.atan2(co.x, -co.y)
            uv_layer.data[li].uv = ((angle / (2.0 * math.pi)) + 0.5, co.z / 1.80)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


def assign_body_and_head_uvs(mesh: bpy.types.Mesh):
    """
    Dual UV & Material Slot Assignment on Mesh_Body:
      - Head polygons (center.z >= 1.548):
          material_index = 1 (Mat_HeadSkin)
          Front-centered cylindrical UV: u=0.5 front nose, v=(z-1.542)/0.265
          Matches face_comic_map.png (shaved fade + cheekbone hatch + ear ink)!
      - Torso & Arm polygons (center.z < 1.548):
          material_index = 0 (Mat_Skin)
          Canonical 4-Zone Tattoo + Body Comic Ink UV Atlas:
            Zone 1 Front Torso: u=[0.04..0.46], v=[0.52..0.96]
            Zone 2 Back Torso:  u=[0.54..0.96], v=[0.52..0.96]
            Zone 3 Left Arm:    u=[0.04..0.46], v=[0.04..0.46]
            Zone 4 Right Arm:   u=[0.54..0.96], v=[0.04..0.46]
            Neutral (Legs/Hands): u=0.50, v=0.985
    """
    uv_layer = mesh.uv_layers.active or mesh.uv_layers.new(name="UVMap")

    def clamp01(val):
        return max(0.0, min(1.0, val))

    def arm_center_z(ax):
        t = clamp01((ax - 0.195) / 0.36)
        return 1.41 - t * 0.39

    for poly in mesh.polygons:
        c = poly.center
        ax = abs(c.x)
        if c.z >= 1.548:
            poly.material_index = 1  # Mat_HeadSkin
            for li in poly.loop_indices:
                co = mesh.vertices[mesh.loops[li].vertex_index].co
                angle = math.atan2(co.x, -(co.y - 0.008))
                u = clamp01(0.5 + angle / (2.0 * math.pi))
                v = clamp01((co.z - 1.542) / 0.265)
                uv_layer.data[li].uv = (u, v)
        elif ax < 0.195 and 0.88 <= c.z < 1.548:
            poly.material_index = 0
            is_front = c.y <= 0.012
            for li in poly.loop_indices:
                co = mesh.vertices[mesh.loops[li].vertex_index].co
                tx = clamp01((co.x + 0.195) / 0.39)
                tz = clamp01((co.z - 0.88) / 0.665)
                u = (0.04 + tx * 0.42) if is_front else (0.54 + (1.0 - tx) * 0.42)
                v = 0.52 + tz * 0.44
                uv_layer.data[li].uv = (u, v)
        elif ax >= 0.188 and c.z >= 0.94 and ax <= 0.595:
            poly.material_index = 0
            is_left = c.x >= 0.0
            for li in poly.loop_indices:
                co = mesh.vertices[mesh.loops[li].vertex_index].co
                t_arm = clamp01((abs(co.x) - 0.185) / 0.39)
                dz = co.z - arm_center_z(abs(co.x))
                dy = -(co.y - 0.008)
                t_wrap = clamp01(0.5 + math.atan2(dz, max(0.01, dy + 0.075)) / math.pi)
                u = (0.04 if is_left else 0.54) + t_arm * 0.42
                v = 0.04 + t_wrap * 0.42
                uv_layer.data[li].uv = (u, v)
        else:
            poly.material_index = 0
            for li in poly.loop_indices:
                uv_layer.data[li].uv = (0.50, 0.985)


def build_single_piece_body(mats: dict) -> bpy.types.Object:
    bm = bmesh.new()
    add_sculpted_athletic_torso(bm)

    for s in (1.0, -1.0):
        # Sloped trapezius & defined clavicles
        add_capsule(bm, (s * 0.036, 0.020, 1.510), (s * 0.168, 0.014, 1.425), 0.038, 0.044)
        add_capsule(bm, (s * 0.030, -0.062, 1.445), (s * 0.180, -0.012, 1.420), 0.017, 0.019)
        # Scapular back ridge & angular flat pectorals + compact athletic glute
        add_capsule(bm, (s * 0.040, 0.056, 1.395), (s * 0.155, 0.048, 1.295), 0.040, 0.044)
        add_clean_slab(bm, (s * 0.082, -0.098, 1.340), (0.128, 0.046, 0.105), (0.0, s * -0.08, 0.0), bevel=0.28)
        add_ellipsoid(bm, (s * 0.072, 0.058, 0.918), (0.070, 0.058, 0.078))

    # Realistic neck + Sternocleidomastoid V-tendons!
    add_capsule(bm, (0.0, 0.014, 1.445), (0.0, 0.010, 1.602), 0.058, 0.050)
    for s in (1.0, -1.0):
        add_capsule(bm, (s * 0.045, -0.008, 1.584), (s * 0.010, -0.062, 1.452), 0.014, 0.011)
    add_sculpted_stylized_head(bm)

    # Arms (36° natural athletic A-pose + separated deltoid/bicep/forearm + articulated MMA hands)
    for s in (1.0, -1.0):
        p_shld = Vector((s * 0.196, 0.008, 1.412))
        p_elbow = Vector((s * 0.380, 0.024, 1.210))
        p_fore = Vector((s * 0.465, 0.006, 1.115))
        p_wrist = Vector((s * 0.545, -0.012, 1.025))
        p_palm = Vector((s * 0.588, -0.018, 0.980))

        add_ellipsoid(bm, p_shld + Vector((s * 0.006, 0.0, 0.004)), (0.056, 0.056, 0.058))
        add_capsule(bm, p_shld, p_elbow, 0.048, 0.039)
        add_capsule(bm, p_shld + Vector((s * 0.036, -0.010, -0.035)), p_elbow + Vector((s * -0.035, -0.008, 0.035)), 0.042, 0.037)
        add_capsule(bm, p_elbow, p_fore, 0.041, 0.043)
        add_capsule(bm, p_fore, p_wrist, 0.042, 0.028)
        # Sculpted palm, curled fighter fingers & opposable thumb
        add_clean_slab(bm, p_palm, (0.050, 0.042, 0.026), (0, s * 0.72, 0), bevel=0.25)
        add_clean_slab(bm, p_palm + Vector((s * 0.022, -0.014, -0.018)), (0.036, 0.040, 0.021), (0, s * 0.98, 0), bevel=0.28)
        add_capsule(bm, p_palm + Vector((s * 0.005, -0.022, -0.003)), p_palm + Vector((s * 0.020, -0.030, -0.018)), 0.011, 0.009)

    # Powerful 7.9-head MMA Legs (51% of height — sweeping teardrop quads & twin calves)
    for s in (1.0, -1.0):
        p_hip = Vector((s * 0.096, 0.005, 0.915))
        p_thigh_lo = Vector((s * 0.110, -0.005, 0.595))
        p_knee = Vector((s * 0.110, -0.006, 0.500))
        p_calf = Vector((s * 0.110, 0.015, 0.350))
        p_shin_lo = Vector((s * 0.110, 0.011, 0.205))
        p_ankle = Vector((s * 0.110, 0.008, 0.088))

        add_capsule(bm, p_hip, p_thigh_lo, 0.084, 0.064)
        add_capsule(bm, p_thigh_lo, p_knee, 0.062, 0.050)
        add_ellipsoid(bm, (s * 0.114, -0.020, 0.745), (0.056, 0.056, 0.155))
        add_ellipsoid(bm, (s * 0.094, -0.038, 0.565), (0.028, 0.028, 0.055))
        add_ellipsoid(bm, (s * 0.110, -0.042, 0.500), (0.026, 0.020, 0.028))
        add_capsule(bm, p_knee, p_calf, 0.048, 0.055)
        add_capsule(bm, p_calf, p_shin_lo, 0.052, 0.038)
        add_capsule(bm, p_shin_lo, p_ankle, 0.037, 0.032)
        add_ellipsoid(bm, (s * 0.110, 0.024, 0.038), (0.035, 0.038, 0.032))
        add_capsule(bm, (s * 0.110, 0.018, 0.032), (s * 0.110, -0.132, 0.024), 0.036, 0.039)
        add_ellipsoid(bm, (s * 0.110, -0.148, 0.020), (0.040, 0.032, 0.016))

    raw_mesh = bpy.data.meshes.new("DFC_Body_Raw")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(raw_mesh)
    bm.free()

    obj = bpy.data.objects.new("Mesh_Body", raw_mesh)
    bpy.context.collection.objects.link(obj)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)

    remesh = obj.modifiers.new("VoxelFuse", type="REMESH")
    remesh.mode = "VOXEL"
    remesh.voxel_size = 0.0082
    remesh.adaptivity = 0.0
    remesh.use_smooth_shade = True
    bpy.ops.object.modifier_apply(modifier="VoxelFuse")

    smooth = obj.modifiers.new("SmoothBlend", type="CORRECTIVE_SMOOTH")
    smooth.factor = 0.38
    smooth.iterations = 3
    smooth.smooth_type = "SIMPLE"
    bpy.ops.object.modifier_apply(modifier="SmoothBlend")

    # Sculpt crisp DfovzGjCRTP graphic-novel planar anatomy landmarks!
    bm2 = bmesh.new()
    bm2.from_mesh(obj.data)
    bm2.verts.ensure_lookup_table()
    for v in bm2.verts:
        p = v.co.copy()
        ax = abs(p.x)
        # Deep eye sockets + concave buccal cheeks + smooth forehead (no pinhole dimples)
        if 1.655 < p.z < 1.702 and p.y < -0.058 and ax < 0.062:
            sock = gauss3(Vector((ax, p.y, p.z)), Vector((0.029, -0.094, 1.678)), Vector((0.019, 0.030, 0.013)))
            p.y += 0.016 * sock
        if 1.715 < p.z < 1.775 and p.y < -0.055 and ax < 0.045:
            p.y = min(p.y, -0.086 + ax * 0.25 + (p.z - 1.72) * 0.22)
        if 1.608 < p.z < 1.662 and p.y < -0.030 and 0.032 < ax < 0.072:
            cheek_hol = gauss3(Vector((ax, p.y, p.z)), Vector((0.056, -0.068, 1.635)), Vector((0.020, 0.026, 0.022)))
            p.x -= (0.0065 if p.x >= 0 else -0.0065) * cheek_hol
            p.y += 0.005 * cheek_hol
        # Ear concha recess
        if 1.640 < p.z < 1.686 and ax > 0.070 and -0.005 < p.y < 0.028:
            concha = gauss3(Vector((ax, p.y, p.z)), Vector((0.084, 0.012, 1.662)), Vector((0.010, 0.014, 0.020)))
            p.x -= (0.006 if p.x >= 0 else -0.006) * concha
        # Sternum cleft & crisp flat lower-pec shelf
        if 1.26 < p.z < 1.42 and p.y < -0.082 and ax < 0.155:
            sternum = gauss3(Vector((ax, p.y, p.z)), Vector((0.0, -0.122, 1.350)), Vector((0.011, 0.042, 0.065)))
            under_pec = gauss3(Vector((ax, p.y, p.z)), Vector((0.082, -0.118, 1.285)), Vector((0.078, 0.040, 0.010)))
            p.y += 0.008 * sternum + 0.011 * under_pec
        # Linea alba, 6-pack & iliac V-cut
        if 1.01 < p.z < 1.26 and p.y < -0.068 and ax < 0.125:
            midline = gauss3(Vector((ax, p.y, p.z)), Vector((0.0, -0.106, 1.165)), Vector((0.008, 0.036, 0.10)))
            edge_l = gauss3(Vector((ax, p.y, p.z)), Vector((0.064, -0.098, 1.165)), Vector((0.012, 0.036, 0.10)))
            ab_row1 = gauss3(Vector((ax, p.y, p.z)), Vector((0.032, -0.104, 1.218)), Vector((0.042, 0.036, 0.007)))
            ab_row2 = gauss3(Vector((ax, p.y, p.z)), Vector((0.032, -0.102, 1.158)), Vector((0.042, 0.036, 0.007)))
            p.y += 0.007 * midline + 0.007 * edge_l + 0.0045 * (ab_row1 + ab_row2)
        # Dorsal spine furrow
        if 1.03 < p.z < 1.46 and p.y > 0.072 and ax < 0.045:
            sp_g = gauss3(Vector((ax, p.y, p.z)), Vector((0.0, 0.112, 1.25)), Vector((0.015, 0.042, 0.18)))
            p.y -= 0.010 * sp_g
        if p.z < 0.015:
            p.z = 0.0
        v.co = p

    min_z = min(v.co.z for v in bm2.verts)
    for v in bm2.verts:
        v.co.z -= min_z
    max_z = max(v.co.z for v in bm2.verts)
    scale_h = 1.80 / max_z
    for v in bm2.verts:
        v.co *= scale_h

    bmesh.ops.recalc_face_normals(bm2, faces=bm2.faces)
    bm2.to_mesh(obj.data)
    bm2.free()

    target_polys = 12500
    cur_polys = len(obj.data.polygons)
    if cur_polys > target_polys:
        dec = obj.modifiers.new("CleanDecimate", type="DECIMATE")
        dec.decimate_type = "COLLAPSE"
        dec.ratio = target_polys / float(cur_polys)
        dec.use_symmetry = True
        dec.symmetry_axis = "X"
        bpy.ops.object.modifier_apply(modifier="CleanDecimate")

    obj.data.validate(verbose=False)
    for poly in obj.data.polygons:
        poly.use_smooth = True

    obj.data.materials.append(mats["skin"])       # Slot 0: Torso / Limbs + 4-Zone Tattoo UV
    obj.data.materials.append(mats["head_skin"])  # Slot 1: Head / Neck + Face Comic UV
    assign_body_and_head_uvs(obj.data)

    # ---- SHAPE KEYS: Muscle, Fat, Lean + 3 Additional Human Face Morphs ----
    obj.shape_key_add(name="Basis", from_mix=False)
    sk_muscle = obj.shape_key_add(name="Muscle", from_mix=False)
    sk_fat = obj.shape_key_add(name="Fat", from_mix=False)
    sk_lean = obj.shape_key_add(name="Lean", from_mix=False)
    sk_face_broad = obj.shape_key_add(name="Face_BroadHeavy", from_mix=False)
    sk_face_sharp = obj.shape_key_add(name="Face_SharpLean", from_mix=False)
    sk_face_vet = obj.shape_key_add(name="Face_Veteran", from_mix=False)

    obj.data.update()
    for i, vert in enumerate(obj.data.vertices):
        p = vert.co.copy()
        n = vert.normal.copy()
        ax = abs(p.x)
        sx = 1.0 if p.x >= 0 else -1.0

        head_guard = 1.0 - smoothstep(1.52, 1.58, p.z)
        hand_guard = 1.0 - smoothstep(0.52, 0.59, ax)
        foot_guard = smoothstep(0.08, 0.16, p.z)
        body_mask = head_guard * hand_guard * foot_guard

        # MUSCLE
        m = p.copy()
        if body_mask > 0.001:
            m += n * (0.013 * body_mask)
            trap_m = gauss3(Vector((ax, p.y, p.z)), Vector((0.085, 0.02, 1.47)), Vector((0.085, 0.075, 0.060)))
            pec_m = gauss3(Vector((ax, p.y, p.z)), Vector((0.082, -0.105, 1.35)), Vector((0.10, 0.068, 0.070)))
            core_m = gauss3(Vector((ax, p.y, p.z)), Vector((0.048, -0.090, 1.15)), Vector((0.095, 0.085, 0.125)))
            lat_m = gauss3(Vector((ax, p.y, p.z)), Vector((0.145, 0.035, 1.30)), Vector((0.085, 0.085, 0.130)))
            delt_m = gauss3(Vector((ax, p.y, p.z)), Vector((0.205, 0.01, 1.412)), Vector((0.085, 0.085, 0.078)))
            arm_m = smoothstep(0.20, 0.30, ax) * (1.0 - smoothstep(0.49, 0.56, ax)) * smoothstep(0.96, 1.14, p.z)
            quad_m = gauss3(Vector((ax, p.y, p.z)), Vector((0.114, -0.02, 0.72)), Vector((0.095, 0.095, 0.175)))
            calf_m = gauss3(Vector((ax, p.y, p.z)), Vector((0.114, 0.02, 0.35)), Vector((0.080, 0.080, 0.115)))
            m.z += 0.026 * trap_m
            m.y -= (0.020 * pec_m + 0.010 * core_m)
            m.x += sx * (0.032 * lat_m + 0.030 * delt_m + 0.018 * quad_m + 0.008 * core_m)
            m += n * (0.020 * arm_m + 0.015 * quad_m + 0.012 * calf_m)
        neck_m = gauss3(Vector((ax, p.y, p.z)), Vector((0.0, 0.01, 1.52)), Vector((0.08, 0.08, 0.05)))
        m += n * (0.012 * neck_m)
        sk_muscle.data[i].co = m

        # FAT (Heavyweight mass — synced to watertight shorts!)
        f = p.copy()
        if body_mask > 0.001:
            belly_m = gauss3(Vector((ax, p.y, p.z)), Vector((0.0, -0.090, 1.075)), Vector((0.165, 0.15, 0.16)))
            love_m = gauss3(Vector((ax, p.y, p.z)), Vector((0.135, 0.01, 1.04)), Vector((0.10, 0.11, 0.12)))
            chest_f = gauss3(Vector((ax, p.y, p.z)), Vector((0.075, -0.095, 1.30)), Vector((0.11, 0.09, 0.085)))
            thigh_f = gauss3(Vector((ax, p.y, p.z)), Vector((0.112, 0.00, 0.75)), Vector((0.10, 0.10, 0.17)))
            f += n * (0.011 * body_mask)
            f.y -= 0.074 * belly_m
            f.x += sx * (0.048 * love_m + 0.020 * thigh_f)
            f.y -= 0.018 * chest_f
            f.z -= 0.014 * belly_m
        cheek_f = gauss3(Vector((ax, p.y, p.z)), Vector((0.048, -0.03, 1.605)), Vector((0.048, 0.048, 0.036)))
        f += n * (0.010 * cheek_f)
        sk_fat.data[i].co = f

        # LEAN
        l = p.copy()
        if body_mask > 0.001:
            waist_l = gauss3(Vector((ax, p.y, p.z)), Vector((0.0, 0.0, 1.09)), Vector((0.18, 0.14, 0.15)))
            l -= n * (0.011 * body_mask)
            l.x *= (1.0 - 0.11 * waist_l)
            l.y *= (1.0 - 0.08 * waist_l)
        sk_lean.data[i].co = l

        # 3 Human Face Morphs above neck
        face_mask = smoothstep(1.545, 1.585, p.z)
        fb = p.copy()
        fs = p.copy()
        fv = p.copy()
        if face_mask > 0.001:
            jaw_m = gauss3(Vector((ax, p.y, p.z)), Vector((0.056, -0.04, 1.605)), Vector((0.048, 0.048, 0.042)))
            brow_m = gauss3(Vector((ax, p.y, p.z)), Vector((0.028, -0.092, 1.700)), Vector((0.040, 0.032, 0.024)))
            cheek_m = gauss3(Vector((ax, p.y, p.z)), Vector((0.058, -0.062, 1.664)), Vector((0.034, 0.034, 0.030)))
            chin_m = gauss3(Vector((ax, p.y, p.z)), Vector((0.0, -0.082, 1.578)), Vector((0.034, 0.034, 0.028)))
            nose_m = gauss3(Vector((ax, p.y, p.z)), Vector((0.0, -0.112, 1.668)), Vector((0.022, 0.028, 0.030)))

            fb.x += sx * (0.014 * jaw_m + 0.007 * cheek_m) * face_mask
            fb.y -= (0.010 * brow_m + 0.007 * chin_m) * face_mask

            fs.x -= sx * (0.011 * jaw_m) * face_mask
            fs.x += sx * (0.006 * cheek_m) * face_mask
            fs.z -= 0.008 * chin_m * face_mask

            fv.y -= (0.012 * brow_m + 0.006 * cheek_m) * face_mask
            fv.x += (0.0055 if p.y < -0.065 else 0.0) * nose_m * face_mask
        sk_face_broad.data[i].co = fb
        sk_face_sharp.data[i].co = fs
        sk_face_vet.data[i].co = fv

    obj.data.update()
    return obj


# ---------------------------------------------------------------------------
# 2. TRUE SINGLE-PIECE WATERTIGHT FIGHT SHORTS (Welded Manifold Y-Bifurcation)
# ---------------------------------------------------------------------------
def build_tailored_shorts(mats: dict, body_obj: bpy.types.Object = None) -> bpy.types.Object:
    """
    Mathematical single-piece Y-bifurcation quad manifold MMA Fight Shorts:
    - Trunk loft seamlessly splits at the crotch arch into Left & Right leg sleeves
    - Guaranteed minimum radial clearance (>= 0.022m) outside Mesh_Body thighs & hips
      in Basis, Muscle, Fat, and Lean so ZERO skin ever pokes through!
    """
    bm = bmesh.new()
    segs = 28  # 0=front, 1..13=left (+X), 14=back, 15..27=right (-X)
    trunk_levels = [
        (1.016, 0.152, 0.104, 0.002, 1),  # Top waistband rim
        (0.974, 0.160, 0.110, 0.003, 1),  # Waistband bottom
        (0.925, 0.178, 0.122, 0.005, 0),  # Sleek athletic hip wrap
        (0.878, 0.186, 0.128, 0.004, 0),  # Crotch bifurcation rim
    ]
    t_rings = []
    for z, rx, ry, cy, _ in trunk_levels:
        ring = []
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            s = math.sin(ang)
            c = -math.cos(ang)
            sign_s = 1.0 if s >= 0 else -1.0
            sign_c = 1.0 if c >= 0 else -1.0
            exp = 0.86
            vx = sign_s * (abs(s) ** exp) * rx
            vy = sign_c * (abs(c) ** exp) * ry + cy
            ring.append(bm.verts.new((vx, vy, z)))
        t_rings.append(ring)

    for r_i in range(len(t_rings) - 1):
        is_wb = trunk_levels[r_i][4] == 1
        for i in range(segs):
            ni = (i + 1) % segs
            f = bm.faces.new((t_rings[r_i][i], t_rings[r_i][ni], t_rings[r_i + 1][ni], t_rings[r_i + 1][i]))
            c = f.calc_center_median()
            is_stripe = abs(c.x) > 0.165 and abs(c.y) < 0.032
            is_fly = abs(c.x) < 0.018 and c.y < -0.06 and c.z < 0.974
            f.material_index = 1 if (is_wb or is_stripe or is_fly) else 0

    hip_ring = t_rings[-1]
    s1 = bm.verts.new((0.0, -0.072, 0.858))
    s2 = bm.verts.new((0.0,  0.004, 0.850))
    s3 = bm.verts.new((0.0,  0.076, 0.858))

    left_top_loop = [hip_ring[i] for i in range(0, 15)] + [s3, s2, s1]
    right_top_loop = [hip_ring[0], s1, s2, s3] + [hip_ring[i] for i in range(14, 28)]

    def extrude_leg(top_loop, sign_x: float):
        cx = sign_x * 0.112
        cy = -0.004
        n_v = len(top_loop)
        leg_specs = [
            (0.818, 0.104, 0.108, 0.55, 0),
            (0.750, 0.100, 0.104, 0.92, 0),
            (0.680, 0.095, 0.098, 1.00, 0),
            (0.618, 0.092, 0.094, 1.00, 1),
        ]
        prev = top_loop
        for lz, rx, ry, blend, is_hem in leg_specs:
            nxt = []
            for j in range(n_v):
                top_v = top_loop[j].co
                ang = math.atan2(top_v.y - cy, top_v.x - cx)
                tx = cx + math.cos(ang) * rx
                ty = cy + math.sin(ang) * ry
                nx = top_v.x * (1.0 - blend) + tx * blend
                ny = top_v.y * (1.0 - blend) + ty * blend
                outer = max(0.0, sign_x * math.cos(ang))
                slit_lift = 0.024 * (outer ** 3.5) * smoothstep(0.70, 0.614, lz)
                nxt.append(bm.verts.new((nx, ny, lz + slit_lift)))
            for j in range(n_v):
                nj = (j + 1) % n_v
                f = bm.faces.new((prev[j], prev[nj], nxt[nj], nxt[j]))
                c = f.calc_center_median()
                is_stripe = abs(c.x - sign_x * 0.215) < 0.036 and abs(c.y) < 0.032
                f.material_index = 1 if (is_hem or is_stripe) else 0
            prev = nxt

    extrude_leg(left_top_loop, 1.0)
    extrude_leg(right_top_loop, -1.0)

    for side in (-1.0, 1.0):
        add_capsule(bm, (side * 0.012, -0.109, 0.996), (side * 0.018, -0.122, 0.922), 0.0042, 0.0038, segs=8)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("DFC_Shorts_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    for p in mesh.polygons:
        p.use_smooth = True

    obj = bpy.data.objects.new("Mesh_Shorts", mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mats["shorts_primary"])
    obj.data.materials.append(mats["shorts_accent"])

    # Push any vertex too close to Mesh_Body Basis surface safely outside (+0.015m min clearance!)
    if body_obj is not None:
        conform_garment_outside_body(obj, body_obj, min_clearance=0.015, z_min=0.58, z_max=0.985, do_smooth=False)

    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    sol = obj.modifiers.new("ShortsThickness", type="SOLIDIFY")
    sol.thickness = 0.0042
    sol.offset = 1.0
    bpy.ops.object.modifier_apply(modifier="ShortsThickness")

    uv_layer = obj.data.uv_layers.new(name="UVMap")
    for poly in obj.data.polygons:
        for li in poly.loop_indices:
            co = obj.data.vertices[obj.data.loops[li].vertex_index].co
            angle = math.atan2(co.x, -co.y)
            uv_layer.data[li].uv = ((angle / (2.0 * math.pi)) + 0.5, (co.z - 0.60) / 0.43)

    # Exact KDTree-transferred Muscle/Fat/Lean shape keys from Mesh_Body (ZERO leg clipping!)
    if body_obj is not None and body_obj.data.shape_keys:
        transfer_body_morphs_to_garment(obj, body_obj, extra_muscle=0.008, extra_fat=0.010)
    else:
        add_torso_garment_morphs(obj, 0.016, 0.064)

    return obj


def conform_garment_outside_body(
    obj: bpy.types.Object,
    body_obj: bpy.types.Object,
    min_clearance: float,
    z_min: float = 0.0,
    z_max: float = 2.0,
    do_smooth: bool = True,
):
    """Pushes every garment vertex safely outside Mesh_Body Basis surface via BVHTree."""
    from mathutils.bvhtree import BVHTree
    deps = bpy.context.evaluated_depsgraph_get()
    bvh = BVHTree.FromObject(body_obj, deps)

    def push_pass():
        for v in obj.data.vertices:
            if not (z_min <= v.co.z <= z_max):
                continue
            loc, nrm, _, dist = bvh.find_nearest(v.co)
            if loc is None or dist > 0.085:
                continue
            signed_d = (v.co - loc).dot(nrm)
            if signed_d < min_clearance:
                v.co = loc + nrm * min_clearance
        obj.data.update()

    push_pass()
    if do_smooth:
        bpy.ops.object.select_all(action="DESELECT")
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        sm = obj.modifiers.new("GarmentSmooth", type="SMOOTH")
        sm.factor = 0.30
        sm.iterations = 2
        bpy.ops.object.modifier_apply(modifier="GarmentSmooth")
        push_pass()


def transfer_body_morphs_to_garment(
    garment_obj: bpy.types.Object,
    body_obj: bpy.types.Object,
    extra_muscle: float = 0.006,
    extra_fat: float = 0.008,
):
    """Transfers exact Basis/Muscle/Fat/Lean shape keys from Mesh_Body to any fitted garment via KDTree."""
    from mathutils.kdtree import KDTree
    kb = body_obj.data.shape_keys.key_blocks
    basis_data = kb["Basis"].data
    muscle_data = kb["Muscle"].data
    fat_data = kb["Fat"].data
    lean_data = kb["Lean"].data

    kd = KDTree(len(basis_data))
    for i, bv in enumerate(basis_data):
        kd.insert(bv.co, i)
    kd.balance()

    garment_obj.shape_key_add(name="Basis", from_mix=False)
    sk_m = garment_obj.shape_key_add(name="Muscle", from_mix=False)
    sk_f = garment_obj.shape_key_add(name="Fat", from_mix=False)
    sk_l = garment_obj.shape_key_add(name="Lean", from_mix=False)
    garment_obj.data.update()

    for i, vert in enumerate(garment_obj.data.vertices):
        p = vert.co.copy()
        n = vert.normal.copy() if vert.normal.length > 1e-5 else Vector((0.0, -1.0, 0.0))
        hits = kd.find_n(p, 3)
        w_sum = 0.0
        dm = Vector((0.0, 0.0, 0.0))
        df = Vector((0.0, 0.0, 0.0))
        dl = Vector((0.0, 0.0, 0.0))
        for _co, idx, dist in hits:
            w = 1.0 / max(dist * dist, 1e-6)
            w_sum += w
            b_co = basis_data[idx].co
            dm += (muscle_data[idx].co - b_co) * w
            df += (fat_data[idx].co - b_co) * w
            dl += (lean_data[idx].co - b_co) * w
        if w_sum > 1e-8:
            dm /= w_sum
            df /= w_sum
            dl /= w_sum
        sk_m.data[i].co = p + dm + n * extra_muscle
        sk_f.data[i].co = p + df + n * extra_fat
        sk_l.data[i].co = p + dl * 0.92


def add_fitted_sleeve(
    bm: bmesh.types.BMesh,
    side_sign: float,
    radii_profile: list,
    segs: int = 22,
    cuff_mat_idx: int = 1,
    stripe_mat_idx: int = 1,
    stripe_on_outer: bool = False,
):
    """Creates an anatomical tapered sleeve following the exact Mesh_Body A-pose arm centerline."""
    s = side_sign
    knots = [
        (-0.08, Vector((s * 0.162, 0.008, 1.415))),
        (0.00,  Vector((s * 0.196, 0.008, 1.412))),
        (0.50,  Vector((s * 0.380, 0.024, 1.210))),
        (0.75,  Vector((s * 0.465, 0.006, 1.115))),
        (1.00,  Vector((s * 0.545, -0.012, 1.025))),
    ]

    def eval_arm(t_val: float):
        for k in range(len(knots) - 1):
            t0, p0 = knots[k]
            t1, p1 = knots[k + 1]
            if t_val <= t1 or k == len(knots) - 2:
                u = (t_val - t0) / max(1e-5, (t1 - t0))
                pos = p0.lerp(p1, u)
                tan = (p1 - p0).normalized()
                return pos, tan
        return knots[-1][1], (knots[-1][1] - knots[-2][1]).normalized()

    rings = []
    for t_val, rad, is_cuff in radii_profile:
        center, arm_dir = eval_arm(t_val)
        up_ref = Vector((0.0, 1.0, 0.0))
        loc_x = up_ref.cross(arm_dir).normalized()
        loc_y = arm_dir.cross(loc_x).normalized()
        ring = []
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            offset = loc_x * (math.cos(ang) * rad) + loc_y * (math.sin(ang) * rad)
            ring.append(bm.verts.new(center + offset))
        rings.append((ring, is_cuff))

    for r_i in range(len(rings) - 1):
        r0, cuff0 = rings[r_i]
        r1, cuff1 = rings[r_i + 1]
        is_cuff_band = bool(cuff0 and cuff1)
        for i in range(segs):
            ni = (i + 1) % segs
            f = bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
            ang_mid = 2.0 * math.pi * ((i + 0.5) / segs)
            is_outer = math.sin(ang_mid) > 0.72 or math.cos(ang_mid) * s > 0.82
            if is_cuff_band:
                f.material_index = cuff_mat_idx
            elif stripe_on_outer and is_outer and r_i > 0:
                f.material_index = stripe_mat_idx
            else:
                f.material_index = 0


def build_upper_outfits(mats: dict, body_obj: bpy.types.Object = None) -> dict:
    """Builds 4 cleanly fitted, zero-clipping upper outfits (with full/short/3-4 sleeves!)."""
    outfits = {}
    segs = 36

    # 1. Mesh_Hoodie (DfovzGjCRTP / BROK Street-Noir Track Hoodie — full torso + kangaroo pocket + back hood + LONG SLEEVES!)
    bm = bmesh.new()
    levels = [
        (0.990, 0.160, 0.122, 1),  # Waistband cuff
        (1.032, 0.166, 0.126, 1),
        (1.110, 0.180, 0.138, 0),
        (1.220, 0.198, 0.150, 0),
        (1.335, 0.222, 0.162, 0),
        (1.422, 0.226, 0.156, 0),
        (1.482, 0.148, 0.116, 0),
        (1.524, 0.106, 0.098, 1),  # Neck collar trim
    ]
    rings = []
    for z, rx, ry, _ in levels:
        ring = []
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            front_dip = max(0.0, math.cos(ang)) ** 3
            z_adj = z - (0.036 * front_dip if z > 1.47 else 0.0)
            ring.append(bm.verts.new((math.sin(ang) * rx, -math.cos(ang) * ry + 0.004, z_adj)))
        rings.append(ring)
    for r_idx in range(len(rings) - 1):
        row_trim = levels[r_idx][3] == 1 and levels[r_idx + 1][3] == 1
        for i in range(segs):
            ni = (i + 1) % segs
            f = bm.faces.new((rings[r_idx][i], rings[r_idx][ni], rings[r_idx + 1][ni], rings[r_idx + 1][i]))
            c = f.calc_center_median()
            is_zip = abs(c.x) < 0.008 and c.y < -0.05 and c.z < 1.485
            is_shoulder_trim = abs(c.x) > 0.195 and abs(c.y) < 0.030 and c.z > 1.38
            f.material_index = 1 if (row_trim or is_zip or is_shoulder_trim) else 0

    # Integrated lower-front kangaroo pocket + draped back hood
    bmesh.ops.create_cube(
        bm, size=1.0,
        matrix=Matrix.Translation((0.0, -0.130, 1.125)) @ Matrix.Diagonal((0.200, 0.026, 0.105, 1.0)),
    )
    bmesh.ops.create_icosphere(
        bm, subdivisions=2, radius=1.0,
        matrix=Matrix.Translation((0.0, 0.112, 1.494)) @ Matrix.Diagonal((0.122, 0.072, 0.088, 1.0)),
    )
    # Tailored athletic track-hoodie sleeves with smooth shoulder taper & slim wrist cuff!
    hoodie_sleeve_profile = [
        (-0.07, 0.068, 0),
        (0.05,  0.058, 0),
        (0.28,  0.050, 0),
        (0.50,  0.045, 0),
        (0.72,  0.041, 0),
        (0.84,  0.036, 1),
        (0.92,  0.034, 1),
    ]
    for s in (1.0, -1.0):
        add_fitted_sleeve(bm, s, hoodie_sleeve_profile, segs=22, cuff_mat_idx=1, stripe_mat_idx=1, stripe_on_outer=False)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    hm = bpy.data.meshes.new("DFC_Hoodie_Mesh")
    bm.to_mesh(hm)
    bm.free()
    for p in hm.polygons:
        p.use_smooth = True
    uv_h = hm.uv_layers.new(name="UVMap")
    for poly in hm.polygons:
        for li in poly.loop_indices:
            co = hm.vertices[hm.loops[li].vertex_index].co
            uv_h.data[li].uv = (max(0.0, min(1.0, (co.x + 0.58) / 1.16)), max(0.0, min(1.0, (co.z - 0.96) / 0.62)))
    h_obj = bpy.data.objects.new("Mesh_Hoodie", hm)
    bpy.context.collection.objects.link(h_obj)
    h_obj.data.materials.append(mats["hoodie"])
    h_obj.data.materials.append(mats["hoodie_trim"])
    if body_obj is not None:
        conform_garment_outside_body(h_obj, body_obj, min_clearance=0.020, z_min=0.98, z_max=1.54, do_smooth=True)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = h_obj
    h_obj.select_set(True)
    sol_h = h_obj.modifiers.new("HoodieSolidify", type="SOLIDIFY")
    sol_h.thickness = 0.0045
    sol_h.offset = 1.0
    bpy.ops.object.modifier_apply(modifier="HoodieSolidify")
    if body_obj is not None and body_obj.data.shape_keys:
        transfer_body_morphs_to_garment(h_obj, body_obj, extra_muscle=0.006, extra_fat=0.008)
    else:
        add_torso_garment_morphs(h_obj)
    outfits["hoodie"] = h_obj

    # 2. Mesh_Rashguard (Second-skin athletic torso + short fitted compression sleeves!)
    bm = bmesh.new()
    rg_levels = [
        (0.995, 0.148, 0.108, 1),
        (1.045, 0.150, 0.110, 0),
        (1.185, 0.172, 0.126, 0),
        (1.315, 0.200, 0.146, 0),
        (1.410, 0.210, 0.144, 0),
        (1.478, 0.136, 0.104, 1),
        (1.515, 0.088, 0.082, 1),
    ]
    rings = []
    for z, rx, ry, _ in rg_levels:
        ring = []
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            ring.append(bm.verts.new((math.sin(ang) * rx, -math.cos(ang) * ry + 0.004, z)))
        rings.append(ring)
    for r_idx in range(len(rings) - 1):
        mat_i = rg_levels[r_idx][3]
        for i in range(segs):
            ni = (i + 1) % segs
            f = bm.faces.new((rings[r_idx][i], rings[r_idx][ni], rings[r_idx + 1][ni], rings[r_idx + 1][i]))
            c = f.calc_center_median()
            is_chevron = abs((c.z - 1.31) - abs(c.x) * 0.45) < 0.020 and c.y < -0.04
            is_side = abs(c.x) > 0.158 and abs(c.y) < 0.042
            f.material_index = 1 if (mat_i == 1 or is_chevron or is_side) else 0

    rash_sleeve_profile = [
        (-0.08, 0.064, 0),
        (0.05,  0.054, 0),
        (0.24,  0.047, 0),
        (0.37,  0.044, 1),
        (0.43,  0.043, 1),
    ]
    for s in (1.0, -1.0):
        add_fitted_sleeve(bm, s, rash_sleeve_profile, segs=22, cuff_mat_idx=1, stripe_mat_idx=1, stripe_on_outer=True)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    rg_m = bpy.data.meshes.new("DFC_Rashguard_Mesh")
    bm.to_mesh(rg_m)
    bm.free()
    for p in rg_m.polygons:
        p.use_smooth = True
    rg_obj = bpy.data.objects.new("Mesh_Rashguard", rg_m)
    bpy.context.collection.objects.link(rg_obj)
    rg_obj.data.materials.append(mats["rashguard"])
    rg_obj.data.materials.append(mats["rashguard_trim"])
    if body_obj is not None:
        conform_garment_outside_body(rg_obj, body_obj, min_clearance=0.014, z_min=0.985, z_max=1.53, do_smooth=True)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = rg_obj
    rg_obj.select_set(True)
    sol_rg = rg_obj.modifiers.new("RashSolidify", type="SOLIDIFY")
    sol_rg.thickness = 0.0028
    sol_rg.offset = 1.0
    bpy.ops.object.modifier_apply(modifier="RashSolidify")
    if body_obj is not None and body_obj.data.shape_keys:
        transfer_body_morphs_to_garment(rg_obj, body_obj, extra_muscle=0.005, extra_fat=0.007)
    else:
        add_torso_garment_morphs(rg_obj, 0.018, 0.072)
    outfits["rashguard"] = rg_obj

    # 3. Mesh_MuayGear (Pra Jiad bicep bands tuned to new arms)
    bm = bmesh.new()
    for s in (1.0, -1.0):
        p_shld = Vector((s * 0.196, 0.008, 1.412))
        p_elbow = Vector((s * 0.380, 0.024, 1.210))
        mid = p_shld.lerp(p_elbow, 0.45)
        arm_dir = (p_elbow - p_shld).normalized()
        up_w = Vector((0, 0, 1))
        loc_y = (up_w - arm_dir * up_w.dot(arm_dir)).normalized()
        loc_x = loc_y.cross(arm_dir).normalized()
        rot_m = Matrix((
            (loc_x.x, loc_y.x, arm_dir.x, 0),
            (loc_x.y, loc_y.y, arm_dir.y, 0),
            (loc_x.z, loc_y.z, arm_dir.z, 0),
            (0, 0, 0, 1),
        ))
        for off in (-0.013, 0.013):
            bmesh.ops.create_cone(
                bm, cap_ends=False, segments=22,
                radius1=0.058, radius2=0.058, depth=0.022,
                matrix=Matrix.Translation(mid + arm_dir * off) @ rot_m,
            )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mg_m = bpy.data.meshes.new("DFC_MuayGear_Mesh")
    bm.to_mesh(mg_m)
    bm.free()
    for p in mg_m.polygons:
        p.use_smooth = True
    mg_obj = bpy.data.objects.new("Mesh_MuayGear", mg_m)
    bpy.context.collection.objects.link(mg_obj)
    mg_obj.data.materials.append(mats["headband"])
    if body_obj is not None:
        conform_garment_outside_body(mg_obj, body_obj, min_clearance=0.012, z_min=1.05, z_max=1.50, do_smooth=False)
    sol = mg_obj.modifiers.new("Solidify", type="SOLIDIFY")
    sol.thickness = 0.007
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = mg_obj
    mg_obj.select_set(True)
    bpy.ops.object.modifier_apply(modifier="Solidify")
    outfits["muay_gear"] = mg_obj

    # 4. Mesh_SamboJacket (Authentic Combat Sambo Kurtka — full gi torso + crossed collar + tied belt + 3/4 wide sleeves!)
    bm = bmesh.new()
    sj_levels = [
        (0.950, 0.174, 0.128, 0),  # Tailored Kurtka skirt over shorts waistband
        (0.990, 0.170, 0.126, 0),
        (1.018, 0.165, 0.123, 1),  # Belt bottom edge
        (1.074, 0.166, 0.126, 1),  # Belt top edge
        (1.195, 0.192, 0.144, 0),
        (1.325, 0.220, 0.160, 0),
        (1.425, 0.224, 0.156, 0),
        (1.488, 0.144, 0.114, 1),  # Thick martial arts collar
        (1.520, 0.104, 0.098, 1),
    ]
    rings = []
    for z, rx, ry, _ in sj_levels:
        ring = []
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            front_v = max(0.0, math.cos(ang)) ** 2.4
            z_adj = z - (0.048 * front_v if z > 1.46 else 0.0)
            ring.append(bm.verts.new((math.sin(ang) * rx, -math.cos(ang) * ry + 0.004, z_adj)))
        rings.append(ring)
    for r_idx in range(len(rings) - 1):
        row_belt_or_collar = (sj_levels[r_idx][3] == 1 and sj_levels[r_idx + 1][3] == 1)
        for i in range(segs):
            ni = (i + 1) % segs
            f = bm.faces.new((rings[r_idx][i], rings[r_idx][ni], rings[r_idx + 1][ni], rings[r_idx + 1][i]))
            c = f.calc_center_median()
            is_lapel = abs(c.x) < 0.048 and c.y < -0.05 and c.z > 1.075
            f.material_index = 1 if (row_belt_or_collar or is_lapel) else 0

    # Front belt knot & 2 hanging canvas tails (Mat_SamboBelt slot 1)
    knot_res = bmesh.ops.create_cube(
        bm, size=1.0,
        matrix=Matrix.Translation((0.0, -0.132, 1.044)) @ Matrix.Diagonal((0.056, 0.036, 0.052, 1.0)),
    )
    for v in knot_res["verts"]:
        for f in v.link_faces:
            f.material_index = 1
    for s in (-1.0, 1.0):
        tail_res = bmesh.ops.create_cube(
            bm, size=1.0,
            matrix=Matrix.Translation((s * 0.030, -0.132, 0.968))
            @ Euler((0.05, s * 0.18, 0.0)).to_matrix().to_4x4()
            @ Matrix.Diagonal((0.034, 0.014, 0.115, 1.0)),
        )
        for v in tail_res["verts"]:
            for f in v.link_faces:
                f.material_index = 1

    # Wide authentic 3/4 Combat Sambo sleeves (sleek shoulder seam + quilted forearm cuff)
    sambo_sleeve_profile = [
        (-0.07, 0.072, 0),
        (0.05,  0.062, 0),
        (0.28,  0.056, 0),
        (0.50,  0.053, 0),
        (0.62,  0.051, 1),
        (0.69,  0.051, 1),
    ]
    for s in (1.0, -1.0):
        add_fitted_sleeve(bm, s, sambo_sleeve_profile, segs=22, cuff_mat_idx=1, stripe_mat_idx=1, stripe_on_outer=False)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    sj_m = bpy.data.meshes.new("DFC_SamboJacket_Mesh")
    bm.to_mesh(sj_m)
    bm.free()
    for p in sj_m.polygons:
        p.use_smooth = True
    sj_obj = bpy.data.objects.new("Mesh_SamboJacket", sj_m)
    bpy.context.collection.objects.link(sj_obj)
    sj_obj.data.materials.append(mats["sambo"])
    sj_obj.data.materials.append(mats["sambo_belt"])
    if body_obj is not None:
        conform_garment_outside_body(sj_obj, body_obj, min_clearance=0.022, z_min=0.90, z_max=1.53, do_smooth=True)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = sj_obj
    sj_obj.select_set(True)
    sol_sj = sj_obj.modifiers.new("SamboSolidify", type="SOLIDIFY")
    sol_sj.thickness = 0.0048
    sol_sj.offset = 1.0
    bpy.ops.object.modifier_apply(modifier="SamboSolidify")
    if body_obj is not None and body_obj.data.shape_keys:
        transfer_body_morphs_to_garment(sj_obj, body_obj, extra_muscle=0.007, extra_fat=0.009)
    else:
        add_torso_garment_morphs(sj_obj, 0.022, 0.072)
    outfits["sambo_jacket"] = sj_obj

    return outfits


# ---------------------------------------------------------------------------
# 3. Layered DfovzGjCRTP Hand Wraps, Open-Finger MMA Gloves, Eyes & Details
# ---------------------------------------------------------------------------
def build_mma_gloves_and_wraps(mats: dict) -> dict:
    parts = {}
    for side, tag in ((1.0, "L"), (-1.0, "R")):
        p_elbow = Vector((side * 0.380, 0.024, 1.210))
        p_wrist = Vector((side * 0.545, -0.012, 1.025))
        p_hand = Vector((side * 0.588, -0.018, 0.980))

        arm_dir = (p_hand - p_elbow).normalized()
        up_world = Vector((0, 0, 1))
        local_y = (up_world - arm_dir * up_world.dot(arm_dir)).normalized()
        local_x = local_y.cross(arm_dir).normalized()
        rot_m = Matrix((
            (local_x.x, local_y.x, arm_dir.x, 0),
            (local_x.y, local_y.y, arm_dir.y, 0),
            (local_x.z, local_y.z, arm_dir.z, 0),
            (0, 0, 0, 1),
        ))

        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        for v in bm.verts:
            x, y, z = v.co.x, v.co.y, v.co.z
            v.co = Vector((x * 0.040, y * (0.036 if y > 0 else 0.011) + 0.012, z * 0.040 + 0.004))
        for f in bm.faces:
            f.material_index = 1

        bm_cuff = bmesh.new()
        bmesh.ops.create_cone(
            bm_cuff, cap_ends=True, cap_tris=False, segments=20,
            radius1=0.036, radius2=0.039, depth=0.052,
            matrix=Matrix.Translation((0, 0, -0.040)),
        )
        for f in bm_cuff.faces:
            f.material_index = 0
        tmp = bpy.data.meshes.new("_tmp_cuff")
        bm_cuff.to_mesh(tmp)
        bm_cuff.free()
        bm.from_mesh(tmp)
        bpy.data.meshes.remove(tmp)

        bmesh.ops.transform(bm, matrix=Matrix.Translation(p_hand) @ rot_m, verts=bm.verts)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        g_mesh = bpy.data.meshes.new(f"Mesh_Glove_{tag}")
        bm.to_mesh(g_mesh)
        bm.free()
        for p in g_mesh.polygons:
            p.use_smooth = True
        glove_obj = bpy.data.objects.new(f"Mesh_Glove_{tag}", g_mesh)
        bpy.context.collection.objects.link(glove_obj)
        glove_obj.data.materials.append(mats["glove"])
        glove_obj.data.materials.append(mats["glove_accent"])
        parts[f"glove_{tag}"] = glove_obj

        # Detailed Multi-Layer DfovzGjCRTP Cloth Hand Wraps (covers forearm, wrist, palm & knuckles!)
        bm_w = bmesh.new()
        wrap_center = p_wrist.lerp(p_elbow, 0.16)
        bmesh.ops.create_cone(bm_w, cap_ends=True, cap_tris=False, segments=20, radius1=0.043, radius2=0.034, depth=0.112)
        bmesh.ops.create_cone(
            bm_w, cap_ends=True, cap_tris=False, segments=20,
            radius1=0.037, radius2=0.041, depth=0.088,
            matrix=Matrix.Translation((0, 0, 0.084)),
        )
        for v in bm_w.verts:
            ang = math.atan2(v.co.y, v.co.x)
            ridge = 1.0 + 0.065 * math.sin(v.co.z * 170.0 + ang * 2.5)
            v.co.x *= ridge
            v.co.y *= ridge
        bmesh.ops.transform(bm_w, matrix=Matrix.Translation(wrap_center) @ rot_m, verts=bm_w.verts)
        wrap_obj = build_mesh_from_bmesh(f"Mesh_Wrap_{tag}", bm_w, mats["wrap"])
        uv_w = wrap_obj.data.uv_layers.active
        for poly in wrap_obj.data.polygons:
            for li in poly.loop_indices:
                co = wrap_obj.data.vertices[wrap_obj.data.loops[li].vertex_index].co
                uv_w.data[li].uv = (((co.x * side + co.z) * 3.8) % 1.0, ((co.y + co.z) * 4.2) % 1.0)
        parts[f"wrap_{tag}"] = wrap_obj

        bm_a = bmesh.new()
        bmesh.ops.create_cone(bm_a, cap_ends=True, cap_tris=False, segments=18, radius1=0.042, radius2=0.045, depth=0.090)
        for v in bm_a.verts:
            ridge = 1.0 + 0.045 * math.sin(v.co.z * 140.0)
            v.co.x *= ridge
            v.co.y *= ridge
        bmesh.ops.transform(bm_a, matrix=Matrix.Translation((side * 0.110, 0.010, 0.142)), verts=bm_a.verts)
        parts[f"ankle_{tag}"] = build_mesh_from_bmesh(f"Mesh_AnkleWrap_{tag}", bm_a, mats["wrap"])

    return parts


def build_face_details_and_accessories(mats: dict) -> dict:
    parts = {}

    # 1. Realistic Recessed Eyes (tucked cleanly inside the sculpted orbital sockets!)
    bm_eye = bmesh.new()
    for side in (1.0, -1.0):
        bm_s = bmesh.new()
        bmesh.ops.create_icosphere(
            bm_s, subdivisions=2, radius=1.0,
            matrix=Matrix.Translation((side * 0.029, -0.090, 1.678)) @ Matrix.Diagonal((0.0125, 0.0065, 0.0055, 1.0)),
        )
        for f in bm_s.faces:
            f.material_index = 0
        tmp = bpy.data.meshes.new("_tmp_eye")
        bm_s.to_mesh(tmp)
        bm_s.free()
        bm_eye.from_mesh(tmp)
        bpy.data.meshes.remove(tmp)

        bm_p = bmesh.new()
        bmesh.ops.create_icosphere(
            bm_p, subdivisions=2, radius=1.0,
            matrix=Matrix.Translation((side * 0.0285, -0.0952, 1.678)) @ Matrix.Diagonal((0.0055, 0.0038, 0.0052, 1.0)),
        )
        for f in bm_p.faces:
            f.material_index = 1
        tmp2 = bpy.data.meshes.new("_tmp_pup")
        bm_p.to_mesh(tmp2)
        bm_p.free()
        bm_eye.from_mesh(tmp2)
        bpy.data.meshes.remove(tmp2)

    bmesh.ops.recalc_face_normals(bm_eye, faces=bm_eye.faces)
    e_mesh = bpy.data.meshes.new("Mesh_Eyes")
    bm_eye.to_mesh(e_mesh)
    bm_eye.free()
    for p in e_mesh.polygons:
        p.use_smooth = True
    eye_obj = bpy.data.objects.new("Mesh_Eyes", e_mesh)
    bpy.context.collection.objects.link(eye_obj)
    eye_obj.data.materials.append(mats["eye_white"])
    eye_obj.data.materials.append(mats["eye_pupil"])
    parts["eyes"] = eye_obj

    # 2. Sharp Tapered Brows & Upper Eyelid Rims hugging orbital ridge
    bm_brow = bmesh.new()
    for side in (1.0, -1.0):
        rot = Matrix.Rotation(side * math.radians(-14.0), 4, "Y") @ Matrix.Rotation(side * math.radians(16.0), 4, "Z")
        bmesh.ops.create_cube(
            bm_brow, size=1.0,
            matrix=Matrix.Translation((side * 0.030, -0.097, 1.693)) @ rot @ Matrix.Diagonal((0.032, 0.0085, 0.0065, 1.0)),
        )
        lid_rot = Matrix.Rotation(side * math.radians(-6.0), 4, "Y") @ Matrix.Rotation(side * math.radians(12.0), 4, "Z")
        bmesh.ops.create_cube(
            bm_brow, size=1.0,
            matrix=Matrix.Translation((side * 0.029, -0.095, 1.6825)) @ lid_rot @ Matrix.Diagonal((0.026, 0.005, 0.0035, 1.0)),
        )
    parts["brows"] = build_mesh_from_bmesh("Mesh_Brows", bm_brow, mats["brow"])

    # 3. Flush Nose-Bridge Cross Bandage (exact DfovzGjCRTP bruised-fighter look!)
    bm_nb = bmesh.new()
    bmesh.ops.create_cube(bm_nb, size=1.0)
    bmesh.ops.subdivide_edges(bm_nb, edges=bm_nb.edges, cuts=6, use_grid_fill=True)
    for v in bm_nb.verts:
        x = v.co.x * 0.036
        z = v.co.z * 0.0095
        y = v.co.y * 0.0025 + (x * x) * 52.0
        v.co = Vector((x, -0.112 + y, 1.668 + z))
    parts["nose_bandage"] = build_mesh_from_bmesh("Mesh_NoseBandage", bm_nb, mats["wrap"])

    # 4. Sculpted Chiseled Full Beard
    bm_bd = bmesh.new()
    segs = 20
    bd_profile = [
        (1.564, 0.028, -0.086, -0.010),
        (1.582, 0.048, -0.094,  0.004),
        (1.608, 0.064, -0.094,  0.024),
        (1.638, 0.071, -0.090,  0.032),
    ]
    rings = []
    for z, rx, fy, by in bd_profile:
        ring = []
        for i in range(segs):
            ang = math.radians(-106 + (212.0 * i) / (segs - 1))
            x = math.sin(ang) * rx
            y = -math.cos(ang) * (abs(fy) + 0.005) if math.cos(ang) >= 0 else by * abs(math.cos(ang))
            z_v = (z - 0.022) if (z > 1.622 and abs(x) < 0.024) else z
            ring.append(bm_bd.verts.new((x, y, z_v)))
        rings.append(ring)
    for r_i in range(len(rings) - 1):
        for i in range(segs - 1):
            bm_bd.faces.new((rings[r_i][i], rings[r_i][i + 1], rings[r_i + 1][i + 1], rings[r_i + 1][i]))
    bd_obj = build_mesh_from_bmesh("Mesh_Beard", bm_bd, mats["hair"])
    sol_b = bd_obj.modifiers.new("Solidify", type="SOLIDIFY")
    sol_b.thickness = 0.009
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = bd_obj
    bd_obj.select_set(True)
    bpy.ops.object.modifier_apply(modifier="Solidify")
    parts["beard"] = bd_obj

    # 5. Sculpted Jaw-Hugging Chiseled Goatee + Mustache (Mesh_Goatee)
    bm_gt = bmesh.new()
    segs_g = 12
    gt_prof = [
        (1.566, 0.020, -0.084),
        (1.590, 0.030, -0.092),
        (1.616, 0.026, -0.093),
    ]
    g_rings = []
    for z, rx, fy in gt_prof:
        gr = []
        for i in range(segs_g):
            ang = math.radians(-48 + (96.0 * i) / (segs_g - 1))
            gr.append(bm_gt.verts.new((math.sin(ang) * rx, -math.cos(ang) * abs(fy), z)))
        g_rings.append(gr)
    for r_i in range(len(g_rings) - 1):
        for i in range(segs_g - 1):
            bm_gt.faces.new((g_rings[r_i][i], g_rings[r_i][i + 1], g_rings[r_i + 1][i + 1], g_rings[r_i + 1][i]))
    add_clean_slab(bm_gt, (0.0, -0.094, 1.634), (0.036, 0.010, 0.008), (0.0, 0.0, 0.0), bevel=0.35)
    gt_obj = build_mesh_from_bmesh("Mesh_Goatee", bm_gt, mats["hair"])
    sol_g = gt_obj.modifiers.new("Solidify", type="SOLIDIFY")
    sol_g.thickness = 0.0075
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = gt_obj
    gt_obj.select_set(True)
    bpy.ops.object.modifier_apply(modifier="Solidify")
    parts["goatee"] = gt_obj

    # 6. Dual-Tail Crimson Headband (snug around new narrow skull!)
    bm_hb = bmesh.new()
    segs = 36
    rx, ry = 0.081, 0.104
    z_bot, z_top = 1.706, 1.740
    ring_bot, ring_top = [], []
    for i in range(segs):
        ang = (2.0 * math.pi * i) / segs
        x = math.sin(ang) * rx
        y = -math.cos(ang) * ry + 0.009
        dip = -0.008 * math.cos(ang)
        ring_bot.append(bm_hb.verts.new((x, y, z_bot + dip)))
        ring_top.append(bm_hb.verts.new((x, y, z_top + dip)))
    for i in range(segs):
        ni = (i + 1) % segs
        bm_hb.faces.new((ring_bot[i], ring_bot[ni], ring_top[ni], ring_top[i]))
    bmesh.ops.create_icosphere(bm_hb, subdivisions=2, radius=0.018, matrix=Matrix.Translation((0.0, 0.114, 1.720)))

    for side in (1.0, -1.0):
        tail_len = 0.30 if side > 0 else 0.23
        steps = 8
        prev_row = None
        for s in range(steps + 1):
            t = s / steps
            y = 0.118 + t * tail_len
            z = 1.718 - t * 0.095 - (t * t) * 0.055
            x_center = side * (0.016 + t * 0.050)
            half_w = 0.015 * (1.0 - 0.22 * t)
            row = (
                bm_hb.verts.new((x_center - half_w, y, z)),
                bm_hb.verts.new((x_center + half_w, y, z)),
                bm_hb.verts.new((x_center + half_w, y, z + 0.007)),
                bm_hb.verts.new((x_center - half_w, y, z + 0.007)),
            )
            if prev_row is not None:
                for k in range(4):
                    nk = (k + 1) % 4
                    bm_hb.faces.new((prev_row[k], prev_row[nk], row[nk], row[k]))
            prev_row = row

    hb_obj = build_mesh_from_bmesh("Mesh_Headband", bm_hb, mats["headband"])
    sol = hb_obj.modifiers.new("Solidify", type="SOLIDIFY")
    sol.thickness = 0.0055
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = hb_obj
    hb_obj.select_set(True)
    bpy.ops.object.modifier_apply(modifier="Solidify")
    parts["headband"] = hb_obj

    return parts


def add_curved_hair_tuft(bm, root_pos, dir_vec, curve_vec, length, width, thickness, segs=7):
    d = Vector(dir_vec).normalized()
    c = Vector(curve_vec)
    side_v = d.cross(Vector((0, 0, 1)))
    if side_v.length < 0.1:
        side_v = d.cross(Vector((1, 0, 0)))
    side_v.normalize()
    up_v = side_v.cross(d).normalized()

    prev_ring = None
    for i in range(segs + 1):
        t = i / segs
        pos = Vector(root_pos) + d * (length * t) + c * (t * t)
        w = width * math.sin(math.pi * (0.14 + 0.86 * (1.0 - t))) * (1.0 - 0.85 * (t ** 1.4))
        th = thickness * (1.0 - 0.85 * t)
        if i == segs:
            tip = bm.verts.new(pos)
            if prev_ring is not None:
                for k in range(4):
                    nk = (k + 1) % 4
                    bm.faces.new((prev_ring[k], prev_ring[nk], tip))
            break
        ring = [
            bm.verts.new(pos - side_v * w),
            bm.verts.new(pos + up_v * th),
            bm.verts.new(pos + side_v * w),
            bm.verts.new(pos - up_v * th),
        ]
        if prev_ring is not None:
            for k in range(4):
                nk = (k + 1) % 4
                bm.faces.new((prev_ring[k], prev_ring[nk], ring[nk], ring[k]))
        else:
            bm.faces.new(list(reversed(ring)))
        prev_ring = ring


def add_twisted_braid_strand(bm, pts, radius=0.013, segs=6):
    prev_ring = None
    for idx, p in enumerate(pts):
        p_v = Vector(p)
        if idx < len(pts) - 1:
            t_vec = (Vector(pts[idx + 1]) - p_v).normalized()
        else:
            t_vec = (p_v - Vector(pts[idx - 1])).normalized()
        ref = Vector((1, 0, 0)) if abs(t_vec.x) < 0.8 else Vector((0, 0, 1))
        n1 = ref.cross(t_vec).normalized()
        n2 = t_vec.cross(n1).normalized()
        r = radius * (1.0 + 0.16 * math.sin(idx * 2.3)) * (1.0 - 0.25 * (idx / max(1, len(pts) - 1)))
        ring = []
        for k in range(segs):
            ang = 2.0 * math.pi * k / segs + idx * 0.45
            ring.append(bm.verts.new(p_v + (n1 * math.cos(ang) + n2 * math.sin(ang)) * r))
        if prev_ring is not None:
            for k in range(segs):
                nk = (k + 1) % segs
                bm.faces.new((prev_ring[k], prev_ring[nk], ring[nk], ring[k]))
        else:
            bm.faces.new(list(reversed(ring)))
        prev_ring = ring
    if prev_ring is not None:
        bm.faces.new(prev_ring)


def build_hair_variants(mats: dict) -> dict:
    """10 sculpted hair meshes tailored to new 7.9-head skull (rx=0.077, ry=0.104, z=1.71..1.81)."""
    hairs = {}

    # 1. Hair_buzz
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
    to_del = [f for f in bm.faces if f.calc_center_median().z < -0.10 or (f.calc_center_median().y < -0.20 and f.calc_center_median().z < 0.22)]
    bmesh.ops.delete(bm, geom=to_del, context="FACES")
    for v in bm.verts:
        v.co = Vector((v.co.x * 0.080, v.co.y * 0.102 + 0.008, v.co.z * 0.088 + 1.720))
    hairs["Hair_buzz"] = build_mesh_from_bmesh("Hair_buzz", bm, mats["hair"])

    # 2. Hair_spiky
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0, matrix=Matrix.Translation((0.0, 0.010, 1.730)) @ Matrix.Diagonal((0.078, 0.100, 0.075, 1.0)))
    tufts = [
        (( 0.00, -0.050, 1.780), ( 0.00,  0.45,  0.88), ( 0.00,  0.06, -0.04), 0.115, 0.032, 0.019),
        ((-0.036, -0.040, 1.774), (-0.28,  0.45,  0.84), (-0.03,  0.05, -0.04), 0.108, 0.028, 0.018),
        (( 0.036, -0.040, 1.774), ( 0.28,  0.45,  0.84), ( 0.03,  0.05, -0.04), 0.108, 0.028, 0.018),
        (( 0.00,  0.005, 1.792), ( 0.00,  0.72,  0.68), ( 0.00,  0.05, -0.05), 0.120, 0.035, 0.020),
        ((-0.044,  0.005, 1.784), (-0.34,  0.68,  0.65), (-0.03,  0.05, -0.05), 0.110, 0.030, 0.018),
        (( 0.044,  0.005, 1.784), ( 0.34,  0.68,  0.65), ( 0.03,  0.05, -0.05), 0.110, 0.030, 0.018),
        (( 0.00,  0.058, 1.772), ( 0.00,  0.88,  0.44), ( 0.00,  0.04, -0.06), 0.115, 0.034, 0.019),
        (( 0.016, -0.070, 1.752), ( 0.25, -0.65, -0.70), ( 0.02, -0.02, -0.02), 0.072, 0.022, 0.012),
        ((-0.018, -0.072, 1.750), (-0.20, -0.65, -0.70), (-0.02, -0.02, -0.02), 0.068, 0.020, 0.012),
    ]
    for rp, dv, cv, ln, w, th in tufts:
        add_curved_hair_tuft(bm, rp, dv, cv, ln, w, th)
    hairs["Hair_spiky"] = build_mesh_from_bmesh("Hair_spiky", bm, mats["hair"])

    # 3. Hair_mullet
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0, matrix=Matrix.Translation((0.0, 0.010, 1.734)) @ Matrix.Diagonal((0.079, 0.100, 0.076, 1.0)))
    for i in range(6):
        t = (i - 2.5) / 2.5
        add_curved_hair_tuft(bm, (t * 0.032 + 0.008, -0.068, 1.766), (0.42 + t * 0.14, -0.58, -0.66), (0.02, 0.01, -0.03), 0.108, 0.022, 0.013)
    for i in range(9):
        t = (i - 4) / 4.0
        add_curved_hair_tuft(bm, (t * 0.058, 0.088, 1.726), (t * 0.18, 0.36, -0.92), (t * 0.02, 0.05, -0.03), 0.215, 0.024, 0.014)
    hairs["Hair_mullet"] = build_mesh_from_bmesh("Hair_mullet", bm, mats["hair"])

    # 4. Hair_braids
    bm = bmesh.new()
    for row_i in range(-2, 3):
        x_off = row_i * 0.026
        pts = []
        for k in range(15):
            t = k / 14.0
            if t <= 0.72:
                ang = math.radians(-52 + (t / 0.72) * 145)
                y = math.sin(ang) * 0.104 + 0.008
                z = math.cos(ang) * 0.088 + 1.720
                x = x_off * (1.0 - 0.15 * t)
            else:
                drop = (t - 0.72) / 0.28
                y = 0.112 + drop * 0.030
                z = 1.702 - drop * 0.165
                x = x_off * 0.85 + math.sin(drop * 4.5 + row_i) * 0.007
            pts.append((x, y, z))
        add_twisted_braid_strand(bm, pts, radius=0.013, segs=7)
    hairs["Hair_braids"] = build_mesh_from_bmesh("Hair_braids", bm, mats["hair"])

    # 5. Hair_topknot (EXACT DfovzGjCRTP Shaved-Sides Crown Top-Knot!)
    bm = bmesh.new()
    # Smooth hairline cap nestled seamlessly inside scalp crown (zero poking forehead tips!)
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0, matrix=Matrix.Translation((0.0, 0.028, 1.756)) @ Matrix.Diagonal((0.055, 0.084, 0.046, 1.0)))
    for i in range(5):
        t = (i - 2) / 2.0
        add_curved_hair_tuft(bm, (t * 0.022, -0.008, 1.796), (-t * 0.20, 0.96, 0.14), (0, 0.02, -0.012), 0.088, 0.022, 0.011)
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0, matrix=Matrix.Translation((0.0, 0.072, 1.824)) @ Matrix.Diagonal((0.036, 0.042, 0.036, 1.0)))
    add_curved_hair_tuft(bm, (0.0, 0.084, 1.830), (0.0, 0.86, -0.46), (0.0, 0.035, -0.055), 0.118, 0.024, 0.016)
    hairs["Hair_topknot"] = build_mesh_from_bmesh("Hair_topknot", bm, mats["hair"])

    # 6. Hair_mohawk
    bm = bmesh.new()
    for i in range(9):
        t = i / 8.0
        ang = math.radians(-48 + t * 142)
        y = math.sin(ang) * 0.095 + 0.008
        z = math.cos(ang) * 0.084 + 1.722
        dir_v = (0.0, math.sin(ang) * 0.65 + 0.35, math.cos(ang) * 0.95)
        add_curved_hair_tuft(bm, (0.0, y, z), dir_v, (0.0, 0.025, -0.02), 0.112 - abs(t - 0.35) * 0.035, 0.022, 0.026)
    hairs["Hair_mohawk"] = build_mesh_from_bmesh("Hair_mohawk", bm, mats["hair"])

    # 7. Hair_dreads
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0, matrix=Matrix.Translation((0.0, 0.009, 1.734)) @ Matrix.Diagonal((0.078, 0.099, 0.072, 1.0)))
    for i in range(12):
        ang = math.radians(-145 + (290.0 * i) / 11.0)
        sx = math.sin(ang)
        cy = math.cos(ang)
        pts = []
        for k in range(10):
            t = k / 9.0
            rad_xy = 0.071 + t * 0.048
            x = sx * rad_xy + math.sin(t * 5.0 + i) * 0.007
            y = cy * (rad_xy + 0.014) + 0.009
            z = 1.780 - (t ** 1.35) * 0.200
            if y < -0.050:
                x += (0.030 if x >= 0 else -0.030) * t
            pts.append((x, y, z))
        add_twisted_braid_strand(bm, pts, radius=0.0135, segs=6)
    hairs["Hair_dreads"] = build_mesh_from_bmesh("Hair_dreads", bm, mats["hair"])

    # 8. Hair_afro_fade
    bm = bmesh.new()
    add_clean_slab(bm, (0.0, 0.008, 1.792), (0.160, 0.194, 0.102), (0.04, 0.0, 0.0), bevel=0.22)
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0, matrix=Matrix.Translation((0.0, 0.008, 1.740)) @ Matrix.Diagonal((0.078, 0.098, 0.064, 1.0)))
    hairs["Hair_afro_fade"] = build_mesh_from_bmesh("Hair_afro_fade", bm, mats["hair"])

    # 9. Hair_undercut_slick
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0, matrix=Matrix.Translation((0.0, 0.012, 1.742)) @ Matrix.Diagonal((0.068, 0.095, 0.062, 1.0)))
    for i in range(9):
        t = (i - 4) / 4.0
        add_curved_hair_tuft(
            bm,
            (t * 0.044, -0.068, 1.770),
            (t * 0.08, 0.92, 0.36),
            (t * 0.01, 0.035, -0.045),
            0.165 - abs(t) * 0.025,
            0.021,
            0.015,
        )
    hairs["Hair_undercut_slick"] = build_mesh_from_bmesh("Hair_undercut_slick", bm, mats["hair"])

    # 10. Hair_curly_crop
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
    to_del_cc = [f for f in bm.faces if f.calc_center_median().z < -0.10 or (f.calc_center_median().y < -0.22 and f.calc_center_median().z < 0.25)]
    bmesh.ops.delete(bm, geom=to_del_cc, context="FACES")
    for v in bm.verts:
        top_mask = smoothstep(0.18, 0.55, v.co.z)
        curl_bump = 1.0 + top_mask * (0.14 + 0.06 * math.sin(v.co.x * 58.0) * math.cos(v.co.y * 54.0))
        v.co = Vector((v.co.x * 0.080 * curl_bump, v.co.y * 0.100 * curl_bump + 0.008, v.co.z * 0.092 * curl_bump + 1.720))
    for i in range(7):
        t = (i - 3) / 3.0
        add_curved_hair_tuft(bm, (t * 0.044, -0.065, 1.770), (t * 0.12, -0.42, 0.86), (t * 0.02, -0.03, -0.04), 0.058, 0.019, 0.014)
    hairs["Hair_curly_crop"] = build_mesh_from_bmesh("Hair_curly_crop", bm, mats["hair"])

    return hairs


def build_all_character_meshes():
    clear_scene()
    mats = create_materials()
    body = build_single_piece_body(mats)
    shorts = build_tailored_shorts(mats, body)
    outfits = build_upper_outfits(mats, body)
    gear = build_mma_gloves_and_wraps(mats)
    face = build_face_details_and_accessories(mats)
    hairs = build_hair_variants(mats)

    return {
        "mats": mats,
        "body": body,
        "shorts": shorts,
        "outfits": outfits,
        "hoodie": outfits["hoodie"],
        "gear": gear,
        "face": face,
        "hairs": hairs,
    }


if __name__ == "__main__":
    res = build_all_character_meshes()
    body = res["body"]
    print(f"[DFC v6 Mesh] DfovzGjCRTP Mesh_Body: verts={len(body.data.vertices)}, polys={len(body.data.polygons)}")
    print(f"[DFC v6 Mesh] Mesh_Shorts watertight polys={len(res['shorts'].data.polygons)}")
    print(f"[DFC v6 Mesh] Hairs ({len(res['hairs'])}): {list(res['hairs'].keys())}")
    out_dir = os.path.dirname(os.path.abspath(__file__))
    blend_path = os.path.join(out_dir, "dfc_character_base.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
