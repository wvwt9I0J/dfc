"""
DFC: Dark Fight Championship — Blender 5.3 Procedural Sculpting, Rigging & Animation Pipeline
Referans Stiller:
  - @dorti.co (comic-ink graphic novel cel shading)
  - @black_margin_ (Spider-Verse / Arcane street fighter proportions, nose bandage, wraps, hoodie)
  - @divesofcrow / BREKEKEKEX (Sifu x Guilty Gear clean 3D cel silhouettes, flowing headband, snappy keyframes)

Çalıştırma:
  "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background --python blender-pipeline/build_dfc_models.py
Çıktılar:
  - blender-pipeline/dfc_fighter.blend (Deniz'in Blender 5.3'te doğrudan açıp düzenleyebileceği sahne)
  - client/public/models/dfc_fighter.glb (Three.js Web/Mobil/Masaüstü için iskeletli + 15 animasyonlu GLB)
  - unity-project/Assets/Models/dfc_fighter.glb (Unity 6 projesi için aynı iskeletli + animasyonlu GLB)
"""
from __future__ import annotations

import math
import os
from pathlib import Path
import bpy
import bmesh
from mathutils import Euler, Matrix, Vector


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_cel_material(name: str, rgba: tuple[float, float, float, float], roughness: float = 0.85, metallic: float = 0.0) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Metallic"].default_value = metallic
    return mat


def create_smooth_mesh(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    subsurf_levels: int = 2,
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)

    for poly in obj.data.polygons:
        poly.use_smooth = True

    if subsurf_levels > 0:
        mod = obj.modifiers.new(name="Subsurf", type="SUBSURF")
        mod.levels = subsurf_levels
        mod.render_levels = subsurf_levels
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)

    return obj


def make_profile_lathe(
    name: str,
    profile_rz: list[tuple[float, float, float]],  # (rx, ry, z)
    segments: int,
    mat: bpy.types.Material,
    subsurf: int = 1,
) -> bpy.types.Object:
    """Organik eliptik kesitli gövde/uzuv örgü oluşturucu (bmesh)."""
    bm = bmesh.new()
    rings = []
    for rx, ry, z in profile_rz:
        ring = []
        for i in range(segments):
            ang = (2.0 * math.pi * i) / segments
            x = math.cos(ang) * rx
            y = math.sin(ang) * ry
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)

    bm.verts.ensure_lookup_table()
    for r_idx in range(len(rings) - 1):
        r0 = rings[r_idx]
        r1 = rings[r_idx + 1]
        for i in range(segments):
            ni = (i + 1) % segments
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))

    # Alt ve üst kapaklar
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return create_smooth_mesh(name, bm, mat, subsurf_levels=subsurf)


def make_sculpted_part(
    name: str,
    prim: str,
    loc: tuple[float, float, float],
    scale: tuple[float, float, float],
    rot_deg: tuple[float, float, float],
    mat: bpy.types.Material,
    subsurf: int = 1,
) -> bpy.types.Object:
    bm = bmesh.new()
    if prim == "sphere":
        bmesh.ops.create_uvsphere(bm, u_segments=18, v_segments=14, radius=1.0)
    elif prim == "cube":
        bmesh.ops.create_cube(bm, size=1.0)
    elif prim == "cone":
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=14, radius1=1.0, radius2=0.35, depth=2.0)
    else:
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=16, radius1=1.0, radius2=1.0, depth=2.0)

    xform = (
        Matrix.Translation(Vector(loc))
        @ Euler(tuple(math.radians(a) for a in rot_deg), "XYZ").to_matrix().to_4x4()
        @ Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
    )
    bmesh.ops.transform(bm, matrix=xform, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return create_smooth_mesh(name, bm, mat, subsurf_levels=subsurf)


def parent_to_bone(obj: bpy.types.Object, arm_obj: bpy.types.Object, bone_name: str) -> None:
    """Nesneyi iskelet kemiğine temiz ağırlık grubu (Armature Deform) ile bağlar (glTF 2.0 uyumlu)."""
    vg = obj.vertex_groups.new(name=bone_name)
    all_verts = [v.index for v in obj.data.vertices]
    vg.add(all_verts, 1.0, "REPLACE")
    obj.parent = arm_obj
    mod = obj.modifiers.new(name="Armature", type="ARMATURE")
    mod.object = arm_obj


def build_armature() -> bpy.types.Object:
    """Blender Z-up koordinatında 22 kemikli MMA dövüşçü iskeleti (+Y arka, -Y ön yüz yönü -> glTF exportta +Z ön olur!)."""
    arm_data = bpy.data.armatures.new("DFC_Fighter_Armature")
    arm_obj = bpy.data.objects.new("DFC_Fighter_Rig", arm_data)
    bpy.context.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def add_bone(name: str, head: tuple[float, float, float], tail: tuple[float, float, float], parent_name: str | None = None):
        b = eb.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        if parent_name:
            b.parent = eb[parent_name]
        return b

    # Blender Z = yükseklik (0.00 zemin -> 1.80 kafa tepesi), -Y = yüzün baktığı ön yön
    add_bone("Root", (0, 0, 0), (0, 0, 0.20))
    add_bone("Hips", (0, 0, 0.94), (0, 0, 1.06), "Root")
    add_bone("Spine", (0, 0, 1.06), (0, 0, 1.24), "Hips")
    add_bone("Chest", (0, 0, 1.24), (0, 0, 1.48), "Spine")
    add_bone("Neck", (0, 0, 1.48), (0, 0, 1.58), "Chest")
    add_bone("Head", (0, 0, 1.58), (0, 0, 1.80), "Neck")

    # Dalgalanan BREKEKEKEX saç bandı kuyrukları
    add_bone("BandTail_L", (-0.03, 0.11, 1.72), (-0.07, 0.30, 1.62), "Head")
    add_bone("BandTail_R", (0.03, 0.11, 1.72), (0.07, 0.32, 1.60), "Head")

    # Sol Kol (X = -0.22)
    add_bone("Shoulder_L", (-0.08, 0, 1.44), (-0.21, 0, 1.43), "Chest")
    add_bone("UpperArm_L", (-0.22, 0, 1.43), (-0.24, 0, 1.15), "Shoulder_L")
    add_bone("Forearm_L", (-0.24, 0, 1.15), (-0.24, -0.02, 0.89), "UpperArm_L")
    add_bone("Hand_L", (-0.24, -0.02, 0.89), (-0.24, -0.04, 0.77), "Forearm_L")

    # Sağ Kol (X = +0.22)
    add_bone("Shoulder_R", (0.08, 0, 1.44), (0.21, 0, 1.43), "Chest")
    add_bone("UpperArm_R", (0.22, 0, 1.43), (0.24, 0, 1.15), "Shoulder_R")
    add_bone("Forearm_R", (0.24, 0, 1.15), (0.24, -0.02, 0.89), "UpperArm_R")
    add_bone("Hand_R", (0.24, -0.02, 0.89), (0.24, -0.04, 0.77), "Forearm_R")

    # Sol Bacak
    add_bone("Thigh_L", (-0.105, 0, 0.93), (-0.11, 0, 0.50), "Hips")
    add_bone("Shin_L", (-0.11, 0, 0.50), (-0.11, 0.01, 0.08), "Thigh_L")
    add_bone("Foot_L", (-0.11, 0.01, 0.08), (-0.11, -0.15, 0.02), "Shin_L")

    # Sağ Bacak
    add_bone("Thigh_R", (0.105, 0, 0.93), (0.11, 0, 0.50), "Hips")
    add_bone("Shin_R", (0.11, 0, 0.50), (0.11, 0.01, 0.08), "Thigh_R")
    add_bone("Foot_R", (0.11, 0.01, 0.08), (0.11, -0.15, 0.02), "Shin_R")

    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj


def build_stylized_fighter_meshes(arm_obj: bpy.types.Object) -> None:
    """7.5 baş oranında Spider-Verse / BREKEKEKEX stilize anatomik cel-3D dövüşçü örgüleri."""
    m_skin = make_cel_material("Mat_Skin", (0.82, 0.58, 0.44, 1.0), roughness=0.88)
    m_shorts = make_cel_material("Mat_Shorts", (0.08, 0.09, 0.12, 1.0), roughness=0.82)
    m_accent = make_cel_material("Mat_Accent", (0.90, 0.12, 0.24, 1.0), roughness=0.72)
    m_gloves = make_cel_material("Mat_Gloves", (0.86, 0.10, 0.20, 1.0), roughness=0.65)
    m_wraps = make_cel_material("Mat_Wraps", (0.92, 0.93, 0.95, 1.0), roughness=0.92)
    m_hair = make_cel_material("Mat_Hair", (0.09, 0.08, 0.08, 1.0), roughness=0.86)
    m_hoodie = make_cel_material("Mat_Hoodie", (0.11, 0.12, 0.16, 1.0), roughness=0.88)
    m_eye_w = make_cel_material("Mat_EyeWhite", (0.96, 0.97, 0.99, 1.0), roughness=0.5)
    m_eye_i = make_cel_material("Mat_EyeIris", (0.05, 0.06, 0.08, 1.0), roughness=0.4)
    m_bandage = make_cel_material("Mat_Bandage", (0.95, 0.93, 0.88, 1.0), roughness=0.9)
    m_tattoo = make_cel_material("Mat_Tattoo", (0.12, 0.20, 0.24, 1.0), roughness=0.85)

    # --- 1. KALÇA & FIGHT SHORTS ---
    pelvis = make_profile_lathe(
        "Mesh_Shorts_Pelvis",
        [
            (0.175, 0.125, 0.84),
            (0.185, 0.132, 0.93),
            (0.168, 0.120, 1.03),
            (0.158, 0.114, 1.06),
        ],
        20,
        m_shorts,
        subsurf=1,
    )
    parent_to_bone(pelvis, arm_obj, "Hips")

    belt = make_profile_lathe(
        "Mesh_Shorts_Belt",
        [(0.174, 0.126, 1.015), (0.176, 0.128, 1.062)],
        20,
        m_accent,
        subsurf=1,
    )
    parent_to_bone(belt, arm_obj, "Hips")

    # --- 2. BEL & KARIN (SPINE) ---
    abdomen = make_profile_lathe(
        "Mesh_Abdomen",
        [
            (0.154, 0.110, 1.04),
            (0.152, 0.112, 1.13),
            (0.172, 0.122, 1.24),
        ],
        20,
        m_skin,
        subsurf=1,
    )
    parent_to_bone(abdomen, arm_obj, "Spine")

    # Belirgin ama keskin stilize karın kası blokları
    for row in range(3):
        z_ab = 1.085 + row * 0.052
        for side in (-1, 1):
            ab = make_sculpted_part(
                f"Mesh_Ab_{row}_{side}",
                "cube",
                (side * 0.040, -0.106, z_ab),
                (0.068, 0.026, 0.042),
                (0, 0, side * -6),
                m_skin,
                subsurf=2,
            )
            parent_to_bone(ab, arm_obj, "Spine")

    # --- 3. V-TAPER GÖĞÜS & SIRT (CHEST) ---
    chest = make_profile_lathe(
        "Mesh_Chest",
        [
            (0.172, 0.122, 1.22),
            (0.210, 0.140, 1.35),
            (0.222, 0.132, 1.43),
            (0.165, 0.102, 1.48),
            (0.072, 0.068, 1.50),
        ],
        22,
        m_skin,
        subsurf=1,
    )
    parent_to_bone(chest, arm_obj, "Chest")

    # Atletik keskin göğüs plakaları (kesinlikle yuvarlak top değil, düz köşeli stilize göğüs!)
    for side in (-1, 1):
        pec = make_sculpted_part(
            f"Mesh_Pec_{side}",
            "cube",
            (side * 0.092, -0.118, 1.37),
            (0.165, 0.052, 0.108),
            (6, 0, side * -10),
            m_skin,
            subsurf=2,
        )
        parent_to_bone(pec, arm_obj, "Chest")

    # Göğüs Dövmesi Şeridi (Cosmetic_TattooChest)
    tat_chest = make_sculpted_part(
        "Cosmetic_TattooChest",
        "cube",
        (0.0, -0.142, 1.405),
        (0.22, 0.014, 0.028),
        (0, 0, 0),
        m_tattoo,
        subsurf=1,
    )
    parent_to_bone(tat_chest, arm_obj, "Chest")

    # Opsiyonel Sokak Dövüşçüsü Kolsuz Kapüşonlu Yelek (Cosmetic_Hoodie — @black_margin_ / @never.seen.red)
    hoodie_body = make_profile_lathe(
        "Cosmetic_Hoodie",
        [
            (0.168, 0.124, 1.03),
            (0.192, 0.136, 1.22),
            (0.228, 0.154, 1.39),
            (0.185, 0.122, 1.49),
            (0.115, 0.105, 1.54),
        ],
        20,
        m_hoodie,
        subsurf=1,
    )
    parent_to_bone(hoodie_body, arm_obj, "Chest")

    # --- 4. BOYUN & STİLİZE KÖŞELİ YÜZ (NECK & HEAD) ---
    neck = make_profile_lathe(
        "Mesh_Neck",
        [(0.066, 0.064, 1.46), (0.058, 0.058, 1.59)],
        16,
        m_skin,
        subsurf=1,
    )
    parent_to_bone(neck, arm_obj, "Neck")

    # Spider-Verse / Sifu keskin çeneli heykeltıraş kafa
    head_base = make_profile_lathe(
        "Mesh_Head",
        [
            (0.042, 0.048, 1.575),  # Çene ucu
            (0.078, 0.088, 1.625),  # Çene köşesi
            (0.098, 0.108, 1.690),  # Elmacık
            (0.102, 0.112, 1.755),  # Alın
            (0.082, 0.092, 1.805),  # Kafa tepesi
            (0.025, 0.030, 1.825),
        ],
        20,
        m_skin,
        subsurf=1,
    )
    parent_to_bone(head_base, arm_obj, "Head")

    # Burun + @black_margin_ tarzı ikonik burun bandajı!
    nose = make_sculpted_part("Mesh_Nose", "cone", (0, -0.110, 1.678), (0.018, 0.024, 0.028), (-78, 0, 0), m_skin, subsurf=1)
    parent_to_bone(nose, arm_obj, "Head")

    bandage = make_sculpted_part("Mesh_NoseBandage", "cube", (0, -0.114, 1.688), (0.052, 0.012, 0.016), (0, 0, 4), m_bandage, subsurf=1)
    parent_to_bone(bandage, arm_obj, "Head")

    # Keskin Gözler, Çatık Kaşlar & Kulaklar
    for side in (-1, 1):
        ew = make_sculpted_part(f"Mesh_EyeW_{side}", "sphere", (side * 0.036, -0.098, 1.702), (0.018, 0.008, 0.010), (0, 0, 0), m_eye_w, subsurf=0)
        ei = make_sculpted_part(f"Mesh_EyeI_{side}", "sphere", (side * 0.036, -0.105, 1.702), (0.009, 0.005, 0.009), (0, 0, 0), m_eye_i, subsurf=0)
        brow = make_sculpted_part(f"Mesh_Brow_{side}", "cube", (side * 0.038, -0.104, 1.718), (0.040, 0.012, 0.010), (0, side * 12, 0), m_hair, subsurf=1)
        ear = make_sculpted_part(f"Mesh_Ear_{side}", "sphere", (side * 0.101, 0.002, 1.690), (0.014, 0.022, 0.030), (0, 0, 0), m_skin, subsurf=1)
        for p in (ew, ei, brow, ear):
            parent_to_bone(p, arm_obj, "Head")

    # Saç Varyantları (Mullet, Spiky, Buzz)
    hair_mullet = make_sculpted_part("Cosmetic_Hair_Mullet", "cube", (0, 0.018, 1.778), (0.21, 0.23, 0.10), (-10, 0, 0), m_hair, subsurf=2)
    parent_to_bone(hair_mullet, arm_obj, "Head")
    mullet_back = make_sculpted_part("Cosmetic_Hair_MulletBack", "cube", (0, 0.102, 1.655), (0.165, 0.065, 0.19), (12, 0, 0), m_hair, subsurf=2)
    parent_to_bone(mullet_back, arm_obj, "Head")

    hair_spiky = make_sculpted_part("Cosmetic_Hair_Spiky", "cone", (0, -0.005, 1.835), (0.115, 0.125, 0.075), (-12, 0, 0), m_hair, subsurf=1)
    parent_to_bone(hair_spiky, arm_obj, "Head")

    hair_buzz = make_sculpted_part("Cosmetic_Hair_Buzz", "sphere", (0, 0.004, 1.755), (0.105, 0.114, 0.072), (0, 0, 0), m_hair, subsurf=1)
    parent_to_bone(hair_buzz, arm_obj, "Head")

    # @divesofcrow BREKEKEKEX İkonik Alın Bandı + 2 Dalgalanan Kuyruk (Alında net görünür!)
    headband = make_profile_lathe(
        "Cosmetic_Headband",
        [(0.110, 0.120, 1.735), (0.111, 0.121, 1.768)],
        20,
        m_accent,
        subsurf=1,
    )
    parent_to_bone(headband, arm_obj, "Head")

    tail_l = make_sculpted_part("Cosmetic_HeadbandTail_L", "cube", (-0.045, 0.21, 1.68), (0.032, 0.20, 0.012), (-22, 0, -14), m_accent, subsurf=1)
    parent_to_bone(tail_l, arm_obj, "BandTail_L")
    tail_r = make_sculpted_part("Cosmetic_HeadbandTail_R", "cube", (0.045, 0.22, 1.66), (0.032, 0.22, 0.012), (-26, 0, 14), m_accent, subsurf=1)
    parent_to_bone(tail_r, arm_obj, "BandTail_R")

    # --- 5. KOLLAR, SARGI BANDAJLARI & AÇIK PARMAK MMA ELDİVENLERİ ---
    for side, sfx in ((-1, "L"), (1, "R")):
        x_sh = side * 0.225
        delt = make_sculpted_part(f"Mesh_Delt_{sfx}", "sphere", (x_sh, 0, 1.425), (0.082, 0.078, 0.092), (0, 0, 0), m_skin, subsurf=1)
        parent_to_bone(delt, arm_obj, f"UpperArm_{sfx}")

        uarm = make_sculpted_part(f"Mesh_UpperArm_{sfx}", "cyl", (side * 0.235, 0, 1.29), (0.060, 0.064, 0.155), (0, 0, side * 4), m_skin, subsurf=1)
        parent_to_bone(uarm, arm_obj, f"UpperArm_{sfx}")

        farm = make_sculpted_part(f"Mesh_Forearm_{sfx}", "cyl", (side * 0.24, -0.01, 1.03), (0.050, 0.052, 0.135), (4, 0, 0), m_skin, subsurf=1)
        parent_to_bone(farm, arm_obj, f"Forearm_{sfx}")

        # Beyaz bez bilek/önkol sargıları (@black_margin_ & @divesofcrow!)
        wrap = make_sculpted_part(f"Mesh_WristWrap_{sfx}", "cyl", (side * 0.24, -0.02, 0.925), (0.052, 0.054, 0.045), (4, 0, 0), m_wraps, subsurf=1)
        parent_to_bone(wrap, arm_obj, f"Forearm_{sfx}")

        # Açık Parmak MMA Eldiveni
        glove = make_sculpted_part(f"Mesh_Glove_{sfx}", "cube", (side * 0.24, -0.032, 0.835), (0.095, 0.105, 0.125), (0, 0, 0), m_gloves, subsurf=2)
        parent_to_bone(glove, arm_obj, f"Hand_{sfx}")

        g_strap = make_sculpted_part(f"Mesh_GloveStrap_{sfx}", "cyl", (side * 0.24, -0.025, 0.885), (0.056, 0.058, 0.022), (0, 0, 0), m_accent, subsurf=1)
        parent_to_bone(g_strap, arm_obj, f"Hand_{sfx}")

    # --- 6. ŞORT PAÇALARI & ATLETİK BACAKLAR ---
    for side, sfx in ((-1, "L"), (1, "R")):
        x_lg = side * 0.108
        short_leg = make_sculpted_part(f"Mesh_ShortLeg_{sfx}", "cyl", (x_lg, 0, 0.78), (0.102, 0.106, 0.135), (0, 0, 0), m_shorts, subsurf=1)
        parent_to_bone(short_leg, arm_obj, f"Thigh_{sfx}")

        short_trim = make_sculpted_part(f"Mesh_ShortTrim_{sfx}", "cyl", (x_lg, 0, 0.652), (0.104, 0.108, 0.014), (0, 0, 0), m_accent, subsurf=1)
        parent_to_bone(short_trim, arm_obj, f"Thigh_{sfx}")

        thigh = make_sculpted_part(f"Mesh_Thigh_{sfx}", "cyl", (x_lg, 0, 0.67), (0.088, 0.094, 0.195), (0, 0, 0), m_skin, subsurf=1)
        parent_to_bone(thigh, arm_obj, f"Thigh_{sfx}")

        # Atletik kaslı baldır & sağlam bilek (ince iğne ayak sorunu giderildi!)
        shin = make_profile_lathe(
            f"Mesh_Shin_{sfx}",
            [
                (0.048, 0.052, 0.08),
                (0.056, 0.062, 0.22),
                (0.072, 0.078, 0.36),
                (0.068, 0.072, 0.50),
            ],
            16,
            m_skin,
            subsurf=1,
        )
        shin.location = Vector((x_lg, 0.005, 0.0))
        bpy.context.view_layer.objects.active = shin
        bpy.ops.object.transform_apply(location=True)
        parent_to_bone(shin, arm_obj, f"Shin_{sfx}")

        ankle = make_sculpted_part(f"Mesh_AnkleWrap_{sfx}", "cyl", (x_lg, 0.005, 0.125), (0.054, 0.058, 0.044), (0, 0, 0), m_wraps, subsurf=1)
        parent_to_bone(ankle, arm_obj, f"Shin_{sfx}")

        foot = make_sculpted_part(f"Mesh_Foot_{sfx}", "cube", (x_lg, -0.055, 0.036), (0.092, 0.21, 0.064), (0, 0, 0), m_skin, subsurf=2)
        parent_to_bone(foot, arm_obj, f"Foot_{sfx}")


def set_pose_frame(arm_obj: bpy.types.Object, frame: int, pose_map: dict[str, tuple[float, float, float]], hips_loc: tuple[float, float, float] = (0, 0, 0)) -> None:
    bpy.context.scene.frame_set(frame)
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = Euler((0, 0, 0), "XYZ")
        pb.location = Vector((0, 0, 0))

    if "Hips" in arm_obj.pose.bones:
        arm_obj.pose.bones["Hips"].location = Vector(hips_loc)
        arm_obj.pose.bones["Hips"].keyframe_insert(data_path="location", frame=frame)

    for bname, deg in pose_map.items():
        if bname in arm_obj.pose.bones:
            pb = arm_obj.pose.bones[bname]
            pb.rotation_euler = Euler(tuple(math.radians(a) for a in deg), "XYZ")

    for pb in arm_obj.pose.bones:
        pb.keyframe_insert(data_path="rotation_euler", frame=frame)


def create_action_clip(
    arm_obj: bpy.types.Object,
    clip_name: str,
    keyframes: list[tuple[int, dict[str, tuple[float, float, float]], tuple[float, float, float]]],
) -> None:
    """Snappy Spider-Verse / Guilty Gear keyframe aksiyonu oluşturur ve NLA şeridine ekler."""
    action = bpy.data.actions.new(name=clip_name)
    if not arm_obj.animation_data:
        arm_obj.animation_data_create()
    arm_obj.animation_data.action = action

    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="POSE")

    for frame, pmap, hloc in keyframes:
        set_pose_frame(arm_obj, frame, pmap, hloc)

    bpy.ops.object.mode_set(mode="OBJECT")

    track = arm_obj.animation_data.nla_tracks.new()
    track.name = clip_name
    start_f = keyframes[0][0]
    strip = track.strips.new(clip_name, start_f, action)
    strip.name = clip_name


def bake_mma_animations(arm_obj: bpy.types.Object) -> None:
    """12 farklı MMA dövüş aksiyon klibi — Blender Z-up / -Y ön ekseni doğru işaretlerle:
       Aşağı sarkan kemiklerde NEGATİF X öne (-Y), POZİTİF X arkaya (+Y) döndürür!"""
    guard_base: dict[str, tuple[float, float, float]] = {
        "Hips": (0, 0, -22),
        "Spine": (-8, 0, 10),
        "Chest": (-6, 0, 12),
        "Head": (8, 0, 12),
        # Yumruklar çene önünde sıkı yüksek MMA gardı!
        "UpperArm_L": (-44, 0, -16),
        "Forearm_L": (-92, 0, 18),
        "UpperArm_R": (-34, 0, 16),
        "Forearm_R": (-108, 0, -20),
        # İki ayak yere sağlam basan geniş atletik MMA duruşu (dizler arkaya +22° bükülü!)
        "Thigh_L": (-16, 0, -10),
        "Shin_L": (24, 0, 0),
        "Foot_L": (-8, 0, 0),
        "Thigh_R": (12, 0, 10),
        "Shin_R": (16, 0, 0),
        "Foot_R": (-12, 0, 0),
        "BandTail_L": (10, 0, -12),
        "BandTail_R": (14, 0, 12),
    }

    guard_bounce = {
        **guard_base,
        "UpperArm_L": (-50, 0, -16),
        "UpperArm_R": (-40, 0, 16),
        "BandTail_L": (-8, 0, -18),
        "BandTail_R": (-12, 0, 18),
    }

    create_action_clip(
        arm_obj,
        "IdleGuard",
        [
            (1, guard_base, (0, 0, -0.02)),
            (13, guard_bounce, (0, 0, -0.05)),
            (25, guard_base, (0, 0, -0.02)),
        ],
    )

    jab_peak = {
        **guard_base,
        "Chest": (-10, 0, 32),
        "UpperArm_L": (-92, 0, 8),
        "Forearm_L": (-6, 0, 0),
        "UpperArm_R": (-42, 0, 14),
        "Forearm_R": (-118, 0, -24),
        "BandTail_L": (-24, 0, -22),
        "BandTail_R": (-28, 0, 22),
    }
    create_action_clip(
        arm_obj,
        "Jab",
        [
            (1, guard_base, (0, 0, -0.02)),
            (5, jab_peak, (0, -0.10, -0.04)),
            (9, jab_peak, (0, -0.10, -0.04)),
            (16, guard_base, (0, 0, -0.02)),
        ],
    )

    cross_peak = {
        **guard_base,
        "Hips": (0, 0, -46),
        "Chest": (-14, 0, -34),
        "UpperArm_R": (-96, 0, -8),
        "Forearm_R": (-6, 0, 0),
        "UpperArm_L": (-40, 0, -20),
        "Forearm_L": (-115, 0, 22),
    }
    create_action_clip(
        arm_obj,
        "Cross",
        [
            (1, guard_base, (0, 0, -0.02)),
            (4, {**guard_base, "Chest": (-8, 0, 24)}, (0, 0.04, -0.05)),
            (9, cross_peak, (0, -0.14, -0.05)),
            (13, cross_peak, (0, -0.14, -0.05)),
            (20, guard_base, (0, 0, -0.02)),
        ],
    )

    uppercut_peak = {
        **guard_base,
        "Spine": (10, 0, -28),
        "Chest": (12, 0, -34),
        "UpperArm_R": (-120, 0, -10),
        "Forearm_R": (-64, 0, -12),
    }
    create_action_clip(
        arm_obj,
        "Uppercut",
        [
            (1, guard_base, (0, 0, -0.02)),
            (5, {**guard_base, "Spine": (-22, 0, 15)}, (0, -0.02, -0.14)),
            (10, uppercut_peak, (0, -0.12, 0.02)),
            (14, uppercut_peak, (0, -0.12, 0.02)),
            (22, guard_base, (0, 0, -0.02)),
        ],
    )

    lowkick_peak = {
        **guard_base,
        "Hips": (0, 0, -52),
        "Spine": (8, -14, -22),
        "Thigh_R": (-62, -22, 36),
        "Shin_R": (12, 0, 0),
        "UpperArm_R": (24, 0, 32),
    }
    create_action_clip(
        arm_obj,
        "LowKick",
        [
            (1, guard_base, (0, 0, -0.02)),
            (7, lowkick_peak, (0, -0.08, 0.0)),
            (11, lowkick_peak, (0, -0.08, 0.0)),
            (19, guard_base, (0, 0, -0.02)),
        ],
    )

    highkick_peak = {
        **guard_base,
        "Hips": (0, 0, -64),
        "Spine": (20, -24, -24),
        "Thigh_R": (-115, -26, 46),
        "Shin_R": (6, 0, 0),
        "UpperArm_R": (30, 0, 38),
    }
    create_action_clip(
        arm_obj,
        "HighKick",
        [
            (1, guard_base, (0, 0, -0.02)),
            (8, highkick_peak, (0, -0.10, 0.02)),
            (13, highkick_peak, (0, -0.10, 0.02)),
            (22, guard_base, (0, 0, -0.02)),
        ],
    )

    knee_peak = {
        **guard_base,
        "UpperArm_L": (-86, 0, 12),
        "Forearm_L": (-42, 0, 18),
        "UpperArm_R": (-86, 0, -12),
        "Forearm_R": (-42, 0, -18),
        "Thigh_R": (-102, 0, 6),
        "Shin_R": (108, 0, 0),
    }
    create_action_clip(
        arm_obj,
        "ClinchKnee",
        [
            (1, guard_base, (0, 0, -0.02)),
            (7, knee_peak, (0, -0.12, 0.02)),
            (12, knee_peak, (0, -0.12, 0.02)),
            (20, guard_base, (0, 0, -0.02)),
        ],
    )

    double_peak = {
        **guard_base,
        "Spine": (-46, 0, 0),
        "Chest": (-26, 0, 0),
        "UpperArm_L": (-88, 0, 16),
        "Forearm_L": (-34, 0, 16),
        "UpperArm_R": (-88, 0, -16),
        "Forearm_R": (-34, 0, -16),
        "Thigh_L": (-64, 0, -10),
        "Shin_L": (86, 0, 0),
        "Thigh_R": (32, 0, 10),
        "Shin_R": (42, 0, 0),
    }
    create_action_clip(
        arm_obj,
        "DoubleLeg",
        [
            (1, guard_base, (0, 0, -0.02)),
            (8, double_peak, (0, -0.22, -0.34)),
            (14, double_peak, (0, -0.22, -0.34)),
            (22, guard_base, (0, 0, -0.02)),
        ],
    )

    shell_pose = {
        **guard_base,
        "Chest": (-14, 0, 0),
        "UpperArm_L": (-64, 0, 20),
        "Forearm_L": (-118, 0, 18),
        "UpperArm_R": (-64, 0, -20),
        "Forearm_R": (-118, 0, -18),
    }
    create_action_clip(
        arm_obj,
        "HighGuard",
        [
            (1, shell_pose, (0, 0.04, -0.04)),
            (12, shell_pose, (0, 0.04, -0.04)),
        ],
    )

    stagger_pose = {
        **guard_base,
        "Spine": (24, 0, 18),
        "Chest": (22, 0, 22),
        "Head": (32, 0, 26),
        "UpperArm_L": (-14, 0, -45),
        "UpperArm_R": (-12, 0, 45),
    }
    create_action_clip(
        arm_obj,
        "HitStagger",
        [
            (1, guard_base, (0, 0, -0.02)),
            (4, stagger_pose, (0, 0.16, -0.04)),
            (11, stagger_pose, (0, 0.16, -0.04)),
            (18, guard_base, (0, 0, -0.02)),
        ],
    )

    ko_pose = {
        "Hips": (88, 0, 0),
        "Spine": (0, 0, 0),
        "Chest": (0, 0, 0),
        "Head": (12, 0, 18),
        "UpperArm_L": (-14, 0, -68),
        "Forearm_L": (-24, 0, 0),
        "UpperArm_R": (-14, 0, 68),
        "Forearm_R": (-24, 0, 0),
        "Thigh_L": (-6, 0, -14),
        "Shin_L": (16, 0, 0),
        "Thigh_R": (-10, 0, 16),
        "Shin_R": (20, 0, 0),
    }
    create_action_clip(
        arm_obj,
        "KnockdownKO",
        [
            (1, stagger_pose, (0, 0.10, -0.10)),
            (12, ko_pose, (0, 0.25, -0.84)),
            (24, ko_pose, (0, 0.25, -0.84)),
        ],
    )

    victory_pose = {
        "Hips": (0, 0, 0),
        "Spine": (8, 0, 0),
        "Chest": (8, 0, 0),
        "Head": (12, 0, 0),
        "UpperArm_L": (-158, 0, -24),
        "Forearm_L": (-22, 0, 0),
        "UpperArm_R": (-158, 0, 24),
        "Forearm_R": (-22, 0, 0),
        "Thigh_L": (-8, 0, -10),
        "Shin_L": (10, 0, 0),
        "Thigh_R": (6, 0, 10),
        "Shin_R": (10, 0, 0),
    }
    create_action_clip(
        arm_obj,
        "Victory",
        [
            (1, guard_base, (0, 0, -0.02)),
            (12, victory_pose, (0, 0, 0.0)),
            (26, victory_pose, (0, 0, 0.0)),
        ],
    )

    arm_obj.animation_data.action = None


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    blend_out = root / "blender-pipeline" / "dfc_fighter.blend"
    web_glb_out = root / "client" / "public" / "models" / "dfc_fighter.glb"
    unity_glb_out = root / "unity-project" / "Assets" / "Models" / "dfc_fighter.glb"

    for p in (blend_out.parent, web_glb_out.parent, unity_glb_out.parent):
        p.mkdir(parents=True, exist_ok=True)

    clear_scene()
    arm_obj = build_armature()
    build_stylized_fighter_meshes(arm_obj)
    bake_mma_animations(arm_obj)

    # 1. Düzenlenebilir Blender 5.3 dosyasını kaydet
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))

    # 2. Web / Three.js & Unity 6 için glTF 2.0 (.glb) dışa aktar
    export_kwargs = dict(
        export_format="GLB",
        export_yup=True,
        export_apply=False,
        export_skins=True,
        export_animations=True,
        export_animation_mode="NLA_TRACKS",
        export_materials="EXPORT",
    )
    bpy.ops.export_scene.gltf(filepath=str(web_glb_out), **export_kwargs)
    bpy.ops.export_scene.gltf(filepath=str(unity_glb_out), **export_kwargs)

    print(f"BLENDER_EXPORT_OK|BLEND={blend_out}|GLB_BYTES={os.path.getsize(web_glb_out)}|ANIM_CLIPS={len(arm_obj.animation_data.nla_tracks)}")


if __name__ == "__main__":
    main()
