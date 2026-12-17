r"""
DFC v4.0 — Production Asset Exporter (GLB, Unity FBX, Master .blend, Portraits & Intro Video)
==============================================================================================
Exports from dfc_fighter_animated.blend:
  1. client/public/models/dfc_fighter.glb          (Web Three.js — 50 clips + Morph Targets)
  2. client/public/models/clips_manifest.json      (Clip durations, impact frames, paired distances)
  3. unity-project/Assets/Models/dfc_fighter.fbx   (Unity 6 Humanoid/Generic rigged + 50 clips)
  4. unity-project/Assets/Models/dfc_fighter.glb   (Unity backup copy)
  5. blender-pipeline/dfc_fighter.blend            (Canonical master .blend file)
  6. client/public/portraits/*.png                 (7 stylized 3D bust portraits — ZERO emojis!)
  7. client/public/media/dfc_intro_clash.mp4/.webm (3-second 3D clash highlight reel via ffmpeg!)
"""

import json
import math
import os
import shutil
import subprocess
import bpy
from mathutils import Vector

V4_DIR = os.path.dirname(os.path.abspath(__file__))
PIPELINE_DIR = os.path.dirname(V4_DIR)
REPO_ROOT = os.path.dirname(PIPELINE_DIR)

CLIENT_MODELS = os.path.join(REPO_ROOT, "client", "public", "models")
CLIENT_PORTRAITS = os.path.join(REPO_ROOT, "client", "public", "portraits")
CLIENT_MEDIA = os.path.join(REPO_ROOT, "client", "public", "media")
UNITY_MODELS = os.path.join(REPO_ROOT, "unity-project", "Assets", "Models")

for d in (CLIENT_MODELS, CLIENT_PORTRAITS, CLIENT_MEDIA, UNITY_MODELS):
    os.makedirs(d, exist_ok=True)


def set_mat_color(mat, rgba):
    mat.diffuse_color = rgba
    if mat.node_tree:
        bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf:
            bsdf.inputs["Base Color"].default_value = rgba


def export_glb_and_fbx():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(V4_DIR, "dfc_fighter_animated.blend"))
    arm = bpy.data.objects["Armature"]

    # Ensure ALL meshes are visible & unhidden for clean export of every cosmetic variant
    for obj in bpy.data.objects:
        obj.hide_viewport = False
        obj.hide_render = False
        obj.hide_set(False)
        if obj.type == "MESH" and obj.data.shape_keys:
            for kb in obj.data.shape_keys.key_blocks:
                kb.value = 0.0

    # Unmute all NLA tracks? For Blender glTF NLA_TRACKS mode, all NLA tracks on the armature are exported!
    # Clear active action so NLA tracks export cleanly without duplicating active action
    arm.animation_data.action = None
    for tr in arm.animation_data.nla_tracks:
        tr.mute = False

    # Save canonical master .blend
    master_blend = os.path.join(PIPELINE_DIR, "dfc_fighter.blend")
    bpy.ops.wm.save_as_mainfile(filepath=master_blend)
    print(f"[DFC v4 Export] Saved master blend: {master_blend}")

    # 1. Export Web GLB (only deform bones, all morph targets, all 50 NLA clips!)
    glb_path = os.path.join(CLIENT_MODELS, "dfc_fighter.glb")
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        export_yup=True,
        export_def_bones=True,
        export_skins=True,
        export_morph=True,
        export_morph_normal=True,
        export_animations=True,
        export_animation_mode="NLA_TRACKS",
        export_nla_strips=True,
        export_nla_strips_merged_animation_name="",
        export_bake_animation=False,
        export_optimize_animation_size=True,
        export_materials="EXPORT",
    )
    shutil.copy2(glb_path, os.path.join(UNITY_MODELS, "dfc_fighter.glb"))
    print(f"[DFC v4 Export] Exported GLB ({os.path.getsize(glb_path) // 1024} KB): {glb_path}")

    # Copy clips manifest JSON
    shutil.copy2(
        os.path.join(V4_DIR, "clips_manifest.json"),
        os.path.join(CLIENT_MODELS, "clips_manifest.json"),
    )

    # 2. Export Unity 6 FBX (only deform bones, all 50 actions, clean Unity axis & units!)
    fbx_path = os.path.join(UNITY_MODELS, "dfc_fighter.fbx")
    bpy.ops.export_scene.fbx(
        filepath=fbx_path,
        use_selection=False,
        object_types={"ARMATURE", "MESH"},
        use_mesh_modifiers=False,  # Preserve Shape Keys / BlendShapes in FBX!
        use_armature_deform_only=True,
        add_leaf_bones=False,
        bake_anim=True,
        bake_anim_use_all_bones=True,
        bake_anim_use_nla_strips=True,
        bake_anim_use_all_actions=False,
        bake_anim_simplify_factor=0.5,
        apply_scale_options="FBX_SCALE_UNITS",
        axis_forward="-Z",
        axis_up="Y",
        path_mode="AUTO",
    )
    print(f"[DFC v4 Export] Exported Unity FBX ({os.path.getsize(fbx_path) // 1024} KB): {fbx_path}")


def setup_portrait_renderer(scene, w=512, h=512, transparent=False):
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 8

    for lobj in [o for o in scene.objects if o.type == "LIGHT"]:
        bpy.data.objects.remove(lobj, do_unlink=True)
    for name, loc, energy, col in [
        ("PortKey", (1.6, -2.4, 2.8), 460, (1.0, 0.96, 0.90)),
        ("PortFill", (-2.0, -1.8, 1.9), 200, (0.72, 0.88, 1.0)),
        ("PortRim", (0.0, 2.2, 2.4), 340, (1.0, 0.28, 0.42)),
    ]:
        ld = bpy.data.lights.new(name, type="POINT")
        ld.energy = energy
        ld.color = col
        lo = bpy.data.objects.new(name, ld)
        lo.location = Vector(loc)
        scene.collection.objects.link(lo)

    scene.render.resolution_x = w
    scene.render.resolution_y = h
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = transparent


def set_cam(cam_obj, loc, tgt, lens=62.0):
    cam_obj.location = Vector(loc)
    cam_obj.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam_obj.data.lens = lens


def render_archetype_portraits():
    """Renders 9 dramatic EEVEE DfovzGjCRTP graphic-novel bust portraits with ink outlines & comic shading!"""
    import sys
    sys.path.insert(0, V4_DIR)
    import comic_eevee_shader

    bpy.ops.wm.open_mainfile(filepath=os.path.join(V4_DIR, "dfc_fighter_animated.blend"))
    scene = bpy.context.scene
    setup_portrait_renderer(scene, 512, 512, transparent=False)

    cam = bpy.data.objects.new("PortCam", bpy.data.cameras.new("PortCam"))
    scene.collection.objects.link(cam)
    scene.camera = cam

    arm = bpy.data.objects["Armature"]
    for tr in arm.animation_data.nla_tracks:
        tr.mute = True

    outline_targets = [
        o for o in bpy.data.objects
        if o.type == "MESH" and o.name not in ("Mesh_Eyes",)
    ]
    comic_eevee_shader.add_inverted_hull_ink_outlines(outline_targets, thickness=0.0022)

    all_hairs = {
        "Hair_buzz", "Hair_spiky", "Hair_mullet", "Hair_braids", "Hair_topknot",
        "Hair_mohawk", "Hair_dreads", "Hair_afro_fade", "Hair_undercut_slick", "Hair_curly_crop"
    }
    all_outfits = {"Mesh_Hoodie", "Mesh_Rashguard", "Mesh_MuayGear", "Mesh_SamboJacket"}

    specs = [
        # (filename, hair, outfit, facial('none'|'beard'|'goatee'), show_hb, face_morph, morphs(M,F,L), skin, acc_col, bg_col, clip, frame, tat)
        ("player_hero", "Hair_topknot", None, "none", False, "Face_SharpLean", (0.50, 0.0, 0.25), (0.78, 0.52, 0.38, 1), (0.90, 0.12, 0.20, 1), (0.04, 0.05, 0.09), "IdleGuard", 7, "irezumi_torso"),
        ("brawler", "Hair_mohawk", None, "beard", False, "Face_BroadHeavy", (0.90, 0.22, 0.0), (0.76, 0.50, 0.36, 1), (0.90, 0.16, 0.10, 1), (0.10, 0.03, 0.04), "Cross", 6, "wolf_chest"),
        ("muay_thai_clincher", "Hair_spiky", "Mesh_MuayGear", "none", True, "Face_Veteran", (0.28, 0.0, 0.55), (0.68, 0.44, 0.30, 1), (0.94, 0.24, 0.08, 1), (0.10, 0.04, 0.02), "ElbowSlash", 7, "tribal_back"),
        ("dagestan_wrestler", "Hair_buzz", None, "beard", False, "Face_BroadHeavy", (0.80, 0.0, 0.0), (0.82, 0.60, 0.46, 1), (0.08, 0.78, 0.48, 1), (0.02, 0.08, 0.05), "ClinchEnter_Atk", 10, "dagestan_eagle"),
        ("bjj_specialist", "Hair_curly_crop", "Mesh_Rashguard", "goatee", True, "Face_SharpLean", (0.24, 0.0, 0.55), (0.74, 0.48, 0.35, 1), (0.58, 0.22, 0.92, 1), (0.05, 0.03, 0.10), "IdleGuard", 13, None),
        ("counter_sniper", "Hair_undercut_slick", "Mesh_Hoodie", "goatee", False, "Face_SharpLean", (0.30, 0.0, 0.60), (0.50, 0.31, 0.21, 1), (0.22, 0.96, 0.34, 1), (0.02, 0.07, 0.10), "SlipRight", 6, None),
        ("hybrid_champion", "Hair_topknot", "Mesh_Hoodie", "beard", True, "Face_Veteran", (0.78, 0.0, 0.0), (0.78, 0.52, 0.38, 1), (0.96, 0.72, 0.12, 1), (0.09, 0.07, 0.02), "WalkoutIntro", 18, None),
        ("sambo_specialist", "Hair_buzz", "Mesh_SamboJacket", "beard", False, "Face_BroadHeavy", (0.85, 0.15, 0.0), (0.84, 0.64, 0.50, 1), (0.12, 0.46, 0.96, 1), (0.03, 0.05, 0.11), "BodyLockSlam_Atk", 8, None),
        ("kickboxing_prodigy", "Hair_dreads", None, "none", True, "Face_SharpLean", (0.32, 0.0, 0.65), (0.54, 0.34, 0.22, 1), (0.96, 0.28, 0.64, 1), (0.10, 0.03, 0.07), "SupermanPunch", 15, "cyber_ink"),
    ]

    if scene.world is None:
        scene.world = bpy.data.worlds.new("PortWorld")
    scene.world.use_nodes = True
    w_bg = scene.world.node_tree.nodes.get("Background")

    tattoo_dir = os.path.join(REPO_ROOT, "client", "public", "textures", "tattoos")
    anat_dir = os.path.join(REPO_ROOT, "client", "public", "textures", "anatomy")

    for name, hair_k, outfit_k, facial, show_hb, fmorph, (m, f, l), skin_c, acc_c, bg_c, clip, frame, tat in specs:
        if w_bg:
            w_bg.inputs["Color"].default_value = (bg_c[0], bg_c[1], bg_c[2], 1.0)
            w_bg.inputs["Strength"].default_value = 0.45
        for obj in bpy.data.objects:
            if obj.type != "MESH":
                continue
            hide = False
            if obj.name in all_hairs and obj.name != hair_k:
                hide = True
            if obj.name in all_outfits and obj.name != outfit_k:
                hide = True
            if obj.name == "Mesh_Beard" and facial != "beard":
                hide = True
            if obj.name == "Mesh_Goatee" and facial != "goatee":
                hide = True
            if obj.name == "Mesh_Headband" and not show_hb:
                hide = True
            obj.hide_render = hide
            obj.hide_viewport = hide
            if obj.data.shape_keys:
                kbs = obj.data.shape_keys.key_blocks
                if "Muscle" in kbs:
                    kbs["Muscle"].value = m
                if "Fat" in kbs:
                    kbs["Fat"].value = f
                if "Lean" in kbs:
                    kbs["Lean"].value = l
                for fk in ("Face_BroadHeavy", "Face_SharpLean", "Face_Veteran"):
                    if fk in kbs:
                        kbs[fk].value = 1.0 if fk == fmorph else 0.0

        tf = os.path.join(tattoo_dir, f"{tat}.png") if tat else None
        af = os.path.join(anat_dir, "anatomy_muscle.png")
        comic_eevee_shader.apply_dfc_comic_eevee_materials(
            skin_rgba=skin_c,
            tattoo_file=tf,
            anat_file=af,
            rim_rgb=(acc_c[0], acc_c[1], acc_c[2]),
            shorts_accent=acc_c,
            hoodie_mode=(outfit_k == "Mesh_Hoodie"),
        )
        if "Mat_Headband" in bpy.data.materials:
            comic_eevee_shader._build_comic_cel_tree(bpy.data.materials["Mat_Headband"], acc_c, rim_rgb=(1, 1, 1), rim_strength=0.35, hatch_strength=0.0)
        if "Mat_GloveAccent" in bpy.data.materials:
            comic_eevee_shader._build_comic_cel_tree(bpy.data.materials["Mat_GloveAccent"], acc_c, rim_rgb=(1, 1, 1), rim_strength=0.35, hatch_strength=0.0)

        arm.animation_data.action = bpy.data.actions[clip]
        scene.frame_set(frame)
        bpy.context.view_layer.update()

        head_world = arm.matrix_world @ arm.pose.bones["Head"].head
        set_cam(cam, (head_world.x + 0.36, head_world.y - 0.82, head_world.z + 0.02), (head_world.x, head_world.y, head_world.z + 0.03), lens=65.0)
        out_fp = os.path.join(CLIENT_PORTRAITS, f"{name}.png")
        scene.render.filepath = out_fp
        bpy.ops.render.render(write_still=True)

    print(f"[DFC v6 Export] Rendered {len(specs)} EEVEE DfovzGjCRTP graphic-novel portraits -> {CLIENT_PORTRAITS}")


def render_intro_clash_video():
    """
    Renders a punchy 72-frame (3-second @ 24fps, 960x540) 3D MMA Octagon Clash
    highlight sequence in Blender (Double-Leg Lift + BodyLock Slam + High Kick!)
    and encodes to H.264 MP4 + WebM via C:\\ffmpeg\\bin\\ffmpeg.exe!
    """
    bpy.ops.wm.open_mainfile(filepath=os.path.join(V4_DIR, "dfc_fighter_animated.blend"))
    scene = bpy.context.scene
    setup_portrait_renderer(scene, 960, 540, transparent=False)
    scene.world = bpy.data.worlds.new("ArenaWorld")
    scene.world.color = (0.04, 0.05, 0.08)

    # Build quick stylized 8-sided Octagon stage & glowing red/cyan ring posts for the intro video!
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=4.2, depth=0.14, location=(0, -0.55, -0.07))
    mat_floor = bpy.data.materials.new("OctFloor")
    mat_floor.diffuse_color = (0.14, 0.15, 0.19, 1.0)
    bpy.context.active_object.data.materials.append(mat_floor)

    # Inner red combat circle
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=1.8, depth=0.01, location=(0, -0.55, 0.002))
    mat_ring = bpy.data.materials.new("OctRing")
    mat_ring.diffuse_color = (0.68, 0.09, 0.16, 1.0)
    bpy.context.active_object.data.materials.append(mat_ring)

    # 8 Octagon cage corner posts
    mat_post_r = bpy.data.materials.new("PostRed")
    mat_post_r.diffuse_color = (0.85, 0.10, 0.16, 1.0)
    mat_post_c = bpy.data.materials.new("PostCyan")
    mat_post_c.diffuse_color = (0.06, 0.78, 0.90, 1.0)
    for i in range(8):
        ang = (2.0 * math.pi * i) / 8.0 + math.pi / 8.0
        px = math.cos(ang) * 4.05
        py = -0.55 + math.sin(ang) * 4.05
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.09, depth=2.1, location=(px, py, 1.05))
        bpy.context.active_object.data.materials.append(mat_post_r if i % 2 == 0 else mat_post_c)

    arm_a = bpy.data.objects["Armature"]
    for tr in arm_a.animation_data.nla_tracks:
        tr.mute = True
    all_hairs = {"Hair_buzz", "Hair_spiky", "Hair_mullet", "Hair_braids", "Hair_topknot", "Hair_mohawk", "Hair_dreads", "Hair_afro_fade"}
    all_outfits = {"Mesh_Hoodie", "Mesh_Rashguard", "Mesh_MuayGear", "Mesh_SamboJacket"}
    for obj in bpy.data.objects:
        if obj.parent == arm_a and obj.type == "MESH":
            obj.hide_render = (obj.name in all_hairs and obj.name != "Hair_spiky") or (obj.name in all_outfits) or obj.name == "Mesh_Beard"

    # Duplicate Opponent B (Blue/Cyan Champion!)
    bpy.ops.object.select_all(action="DESELECT")
    arm_a.select_set(True)
    for c in [o for o in bpy.data.objects if o.parent == arm_a]:
        c.select_set(True)
    bpy.context.view_layer.objects.active = arm_a
    bpy.ops.object.duplicate(linked=False)
    sel = list(bpy.context.selected_objects)
    arm_b = next(o for o in sel if o.type == "ARMATURE")
    for obj in sel:
        if obj.type != "MESH":
            continue
        bn = obj.name.split(".")[0]
        obj.hide_render = (bn in all_hairs and bn != "Hair_topknot") or (bn in all_outfits)
        if bn == "Mesh_Body":
            m = obj.data.materials[0].copy()
            set_mat_color(m, (0.56, 0.36, 0.24, 1.0))
            obj.data.materials[0] = m
        elif bn == "Mesh_Shorts":
            m0 = obj.data.materials[0].copy()
            m1 = obj.data.materials[1].copy()
            set_mat_color(m0, (0.07, 0.12, 0.22, 1.0))
            set_mat_color(m1, (0.05, 0.80, 0.92, 1.0))
            obj.data.materials[0] = m0
            obj.data.materials[1] = m1
        elif bn.startswith("Mesh_Glove") or bn == "Mesh_Headband":
            idx = 1 if bn.startswith("Mesh_Glove") else 0
            m = obj.data.materials[idx].copy()
            set_mat_color(m, (0.05, 0.80, 0.92, 1.0))
            obj.data.materials[idx] = m

    cam = bpy.data.objects.new("CineCam", bpy.data.cameras.new("CineCam"))
    scene.collection.objects.link(cam)
    scene.camera = cam

    frames_dir = os.path.join(V4_DIR, "renders", "cine_frames")
    os.makedirs(frames_dir, exist_ok=True)

    # 3 punchy 24-frame cuts = 72 frames (3.0s @ 24fps):
    #   Frames 01..24: Cross vs HitHead exchange with sweeping low camera!
    #   Frames 25..50: Full Double-Leg Takedown Shoot -> Lift -> Slam!
    #   Frames 51..72: HighKick vs HighGuardBlock dramatic slow-orbit!
    seq_idx = 0
    cuts = [
        ("Cross", "HitHead", 1.15, range(1, 20), (2.4, -0.55, 1.35), (2.0, -0.75, 1.10), (0.0, -0.58, 1.05)),
        ("DoubleLeg_Atk", "DoubleLeg_Def", 1.10, range(5, 31), (2.8, -0.55, 1.25), (2.3, -1.25, 0.90), (0.0, -0.82, 0.72)),
        ("HighKick", "HighGuardBlock", 1.18, range(1, 28), (2.5, -0.35, 1.15), (2.1, -0.85, 1.45), (0.0, -0.58, 1.02)),
    ]

    for c_a, c_b, dist, f_range, cam_start, cam_end, look_tgt in cuts:
        arm_a.location = (0.0, 0.0, 0.0)
        arm_a.rotation_euler = (0.0, 0.0, 0.0)
        arm_b.location = (0.0, -dist, 0.0)
        arm_b.rotation_euler = (0.0, 0.0, math.pi)
        arm_a.animation_data.action = bpy.data.actions[c_a]
        arm_b.animation_data.action = bpy.data.actions[c_b]

        f_list = list(f_range)
        n_f = max(1, len(f_list) - 1)
        for i, fr in enumerate(f_list):
            t = i / n_f
            scene.frame_set(fr)
            bpy.context.view_layer.update()
            cl = Vector(cam_start).lerp(Vector(cam_end), t)
            set_cam(cam, cl, look_tgt, lens=42.0)
            seq_idx += 1
            scene.render.filepath = os.path.join(frames_dir, f"frame_{seq_idx:04d}.png")
            bpy.ops.render.render(write_still=True)

    # Encode cleanly to web-ready MP4 (H.264) & WebM via ffmpeg!
    ffmpeg_bin = r"C:\ffmpeg\bin\ffmpeg.exe"
    mp4_out = os.path.join(CLIENT_MEDIA, "dfc_intro_clash.mp4")
    webm_out = os.path.join(CLIENT_MEDIA, "dfc_intro_clash.webm")
    if os.path.exists(ffmpeg_bin):
        subprocess.run(
            [
                ffmpeg_bin, "-y", "-framerate", "24",
                "-i", os.path.join(frames_dir, "frame_%04d.png"),
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "23",
                "-movflags", "+faststart", mp4_out,
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        print(f"[DFC v4 Export] Encoded cinematic MP4 ({os.path.getsize(mp4_out) // 1024} KB): {mp4_out}")
        # Clean up individual PNG frames so workspace stays tidy
        shutil.rmtree(frames_dir, ignore_errors=True)
    else:
        print("[DFC v4 Export] ffmpeg not found; kept raw frames.")


if __name__ == "__main__":
    export_glb_and_fbx()
    render_archetype_portraits()
    # Cinematic video is generated separately by render_cinematic_v6.py (EEVEE dark-octagon clash)
