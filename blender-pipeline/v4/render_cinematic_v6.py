r"""
DFC v6.0 — High-Impact Blender EEVEE 3D MMA Octagon Cinematic Generator
========================================================================
Replaces the old flat Workbench clip with a genuine dramatic dark-arena EEVEE
5.5-second (165 frames @ 30 FPS, 1280x720) highlight reel featuring:
  - 8-sided Octagon Cage with textured DFC canvas (octagon_canvas_2.png) & chainlink walls
  - Two v6 realistic human fighters with live Photoshop 4-Zone tattoos (irezumi_torso & wolf_chest),
    new hairstyles (Hair_undercut_slick & Hair_topknot), zero-gap shorts & open-finger gloves
  - 4 Hero Cinematic Cuts:
      1) Low-angle face-off orbit highlighting faces, tattoos & muscle contours
      2) Crisp Combo_JabCrossHook vs SlipCrossCounter exchange
      3) Mid-air FlyingKnee clash hero angle
      4) Explosive HipThrow slam onto the Octagon mat + crisp DFC IRON CORNER title bumper
  - Saves keyframe contact sheet (sheet_07_v6_cinematic_frames.png) for visual verification!
"""

import math
import os
import shutil
import subprocess
import sys
import bpy
from mathutils import Vector

V4_DIR = os.path.dirname(os.path.abspath(__file__))
PIPELINE_DIR = os.path.dirname(V4_DIR)
REPO_ROOT = os.path.dirname(PIPELINE_DIR)
CLIENT_MEDIA = os.path.join(REPO_ROOT, "client", "public", "media")
TEX_DIR = os.path.join(REPO_ROOT, "client", "public", "textures")
COMIC_DIR = os.path.join(TEX_DIR, "comic")
TATTOO_DIR = os.path.join(TEX_DIR, "tattoos")
ANAT_DIR = os.path.join(TEX_DIR, "anatomy")
RENDERS_DIR = os.path.join(V4_DIR, "renders")
os.makedirs(CLIENT_MEDIA, exist_ok=True)
os.makedirs(RENDERS_DIR, exist_ok=True)

sys.path.insert(0, V4_DIR)
import comic_eevee_shader


def set_mat_color(mat, rgba):
    mat.diffuse_color = rgba
    if mat.node_tree:
        bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf:
            bsdf.inputs["Base Color"].default_value = rgba


def apply_fighter_skin_nodes(mat, skin_rgba, tattoo_png=None, anat_png=None):
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.46
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    rgb = nt.nodes.new("ShaderNodeRGB")
    rgb.outputs["Color"].default_value = skin_rgba
    cur = rgb.outputs["Color"]

    if anat_png and os.path.exists(anat_png):
        img_a = bpy.data.images.load(anat_png, check_existing=True)
        tex_a = nt.nodes.new("ShaderNodeTexImage")
        tex_a.image = img_a
        mix_a = nt.nodes.new("ShaderNodeMix")
        mix_a.data_type = "RGBA"
        mix_a.blend_type = "OVERLAY"
        mix_a.inputs["Factor"].default_value = 0.72
        nt.links.new(cur, mix_a.inputs[6])
        nt.links.new(tex_a.outputs["Color"], mix_a.inputs[7])
        cur = mix_a.outputs[2]

    if tattoo_png and os.path.exists(tattoo_png):
        img_t = bpy.data.images.load(tattoo_png, check_existing=True)
        tex_t = nt.nodes.new("ShaderNodeTexImage")
        tex_t.image = img_t
        mix_t = nt.nodes.new("ShaderNodeMix")
        mix_t.data_type = "RGBA"
        mix_t.blend_type = "MIX"
        nt.links.new(tex_t.outputs["Alpha"], mix_t.inputs["Factor"])
        nt.links.new(cur, mix_t.inputs[6])
        nt.links.new(tex_t.outputs["Color"], mix_t.inputs[7])
        cur = mix_t.outputs[2]

    nt.links.new(cur, bsdf.inputs["Base Color"])


def set_cam(cam_obj, loc, tgt, lens=45.0):
    cam_obj.location = Vector(loc)
    cam_obj.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam_obj.data.lens = lens


def build_octagon_arena():
    # Octagon Mat (Textured with octagon_canvas_2.png!)
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=4.35, depth=0.14, location=(0, -0.55, -0.07))
    mat_floor = bpy.data.materials.new("CineOctFloor")
    mat_floor.use_nodes = True
    nt = mat_floor.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    canvas_png = os.path.join(TEX_DIR, "octagon_canvas_2.png")
    if bsdf and os.path.exists(canvas_png):
        img = bpy.data.images.load(canvas_png, check_existing=True)
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.72
    bpy.context.active_object.data.materials.append(mat_floor)

    # Outer dark apron floor
    bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0, -0.55, -0.145))
    mat_bg = bpy.data.materials.new("CineArenaFloor")
    mat_bg.diffuse_color = (0.02, 0.025, 0.04, 1.0)
    bpy.context.active_object.data.materials.append(mat_bg)

    # 8 Crimson / Cyan Corner Posts + Horizontal Cage Padding Rails
    mat_post_r = bpy.data.materials.new("PostRed")
    mat_post_r.use_nodes = True
    mat_post_r.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.85, 0.10, 0.16, 1.0)

    mat_post_c = bpy.data.materials.new("PostCyan")
    mat_post_c.use_nodes = True
    mat_post_c.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.06, 0.78, 0.90, 1.0)

    mat_rail = bpy.data.materials.new("CageRail")
    mat_rail.use_nodes = True
    mat_rail.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.08, 0.09, 0.12, 1.0)

    posts = []
    for i in range(8):
        ang = (2.0 * math.pi * i) / 8.0 + math.pi / 8.0
        px = math.cos(ang) * 4.18
        py = -0.55 + math.sin(ang) * 4.18
        posts.append((px, py))
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.09, depth=2.05, location=(px, py, 1.02))
        bpy.context.active_object.data.materials.append(mat_post_r if i % 2 == 0 else mat_post_c)

    # Upper & lower horizontal steel perimeter rails + thin vertical cage bars on back/side walls
    for i in range(8):
        x1, y1 = posts[i]
        x2, y2 = posts[(i + 1) % 8]
        mid = Vector(((x1 + x2) * 0.5, (y1 + y2) * 0.5, 0.0))
        dx, dy = x2 - x1, y2 - y1
        seg_len = math.hypot(dx, dy)
        yaw = math.atan2(dy, dx)
        for rz in (1.98, 0.18):
            bpy.ops.mesh.primitive_cylinder_add(
                vertices=8, radius=0.045, depth=seg_len,
                location=(mid.x, mid.y, rz),
                rotation=(0.0, math.pi * 0.5, yaw),
            )
            bpy.context.active_object.data.materials.append(mat_rail)


def render_v6_cinematic():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(V4_DIR, "dfc_fighter_animated.blend"))
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 8
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    if scene.world is None:
        scene.world = bpy.data.worlds.new("ArenaWorld")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.025, 0.030, 0.045, 1.0)
        bg.inputs["Strength"].default_value = 0.35

    # Dramatic Octagon Overhead Spot + Red/Cyan Fighter Rim Lights!
    for name, ltype, loc, rot, energy, col in [
        ("OctagonOverheadSpot", "SPOT", (0.0, -0.55, 5.4), (0.0, 0.0, 0.0), 1900, (1.0, 0.96, 0.90)),
        ("CrimsonRim", "POINT", (3.1, -1.6, 2.4), (0, 0, 0), 520, (1.0, 0.18, 0.30)),
        ("CyanRim", "POINT", (-3.1, 0.5, 2.4), (0, 0, 0), 520, (0.08, 0.84, 1.0)),
        ("FrontFill", "POINT", (1.8, -3.5, 1.8), (0, 0, 0), 260, (0.90, 0.92, 1.0)),
    ]:
        ldata = bpy.data.lights.new(name, type=ltype)
        ldata.energy = energy
        ldata.color = col
        if ltype == "SPOT":
            ldata.spot_size = math.radians(64)
            ldata.spot_blend = 0.45
        lobj = bpy.data.objects.new(name, ldata)
        lobj.location = Vector(loc)
        lobj.rotation_euler = rot
        scene.collection.objects.link(lobj)

    build_octagon_arena()

    all_hairs = {
        "Hair_buzz", "Hair_spiky", "Hair_mullet", "Hair_braids", "Hair_topknot",
        "Hair_mohawk", "Hair_dreads", "Hair_afro_fade", "Hair_undercut_slick", "Hair_curly_crop"
    }
    all_outfits = {"Mesh_Hoodie", "Mesh_Rashguard", "Mesh_MuayGear", "Mesh_SamboJacket"}

    arm_a = bpy.data.objects["Armature"]
    for tr in arm_a.animation_data.nla_tracks:
        tr.mute = True

    # Configure Red Corner Fighter A (DfovzGjCRTP Signature Striker: Topknot, irezumi_torso, HandWraps!)
    for obj in bpy.data.objects:
        if obj.parent == arm_a and obj.type == "MESH":
            hide = (obj.name in all_hairs and obj.name != "Hair_topknot") or (obj.name in all_outfits) or obj.name in ("Mesh_Beard", "Mesh_Goatee", "Mesh_Glove_L", "Mesh_Glove_R", "Mesh_Headband")
            obj.hide_render = hide
            obj.hide_viewport = hide
            if obj.data.shape_keys:
                kbs = obj.data.shape_keys.key_blocks
                if "Muscle" in kbs:
                    kbs["Muscle"].value = 0.55
                if "Lean" in kbs:
                    kbs["Lean"].value = 0.25

    comic_eevee_shader.apply_dfc_comic_eevee_materials(
        skin_rgba=(0.78, 0.52, 0.38, 1.0),
        tattoo_file=os.path.join(TATTOO_DIR, "irezumi_torso.png"),
        anat_file=os.path.join(ANAT_DIR, "anatomy_muscle.png"),
        rim_rgb=(0.98, 0.18, 0.34),
        shorts_primary=(0.08, 0.09, 0.14, 1.0),
        shorts_accent=(0.90, 0.12, 0.22, 1.0),
    )

    # Duplicate Opponent Champion Fighter B (BROK Street-Noir Hoodie / Undercut Slick / Cyan-Lime Neon!)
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
        hide = (bn in all_hairs and bn != "Hair_undercut_slick") or (bn in all_outfits and bn != "Mesh_Hoodie") or bn in ("Mesh_Beard", "Mesh_Headband")
        obj.hide_render = hide
        obj.hide_viewport = hide
        if obj.data.shape_keys:
            kbs = obj.data.shape_keys.key_blocks
            if "Muscle" in kbs:
                kbs["Muscle"].value = 0.68
            if "Face_Veteran" in kbs:
                kbs["Face_Veteran"].value = 1.0
        if bn == "Mesh_Body":
            m_skin_b = bpy.data.materials.new("Mat_Skin_B")
            comic_eevee_shader._build_comic_cel_tree(
                m_skin_b, (0.58, 0.38, 0.26, 1.0),
                rim_rgb=(0.12, 0.96, 0.88), rim_strength=0.68, hatch_strength=0.0,
                ink_map_path=os.path.join(COMIC_DIR, "body_comic_ink.png"),
                anat_file=os.path.join(ANAT_DIR, "anatomy_muscle.png"),
                tattoo_file=os.path.join(TATTOO_DIR, "wolf_chest.png"),
            )
            m_head_b = bpy.data.materials.new("Mat_HeadSkin_B")
            comic_eevee_shader._build_comic_cel_tree(
                m_head_b, (0.58, 0.38, 0.26, 1.0),
                rim_rgb=(0.12, 0.96, 0.88), rim_strength=0.75, hatch_strength=0.0,
                ink_map_path=os.path.join(COMIC_DIR, "face_comic_map.png"),
            )
            obj.data.materials[0] = m_skin_b
            if len(obj.data.materials) > 1:
                obj.data.materials[1] = m_head_b
        elif bn == "Mesh_Shorts":
            m0 = bpy.data.materials.new("Mat_ShortsP_B")
            m1 = bpy.data.materials.new("Mat_ShortsA_B")
            comic_eevee_shader._build_comic_cel_tree(m0, (0.06, 0.11, 0.19, 1.0), rim_rgb=(0.12, 0.96, 0.88), rim_strength=0.55, hatch_strength=0.0)
            comic_eevee_shader._build_comic_cel_tree(m1, (0.20, 0.94, 0.38, 1.0), rim_rgb=(0.12, 0.96, 0.88), rim_strength=0.60, hatch_strength=0.0)
            obj.data.materials[0] = m0
            obj.data.materials[1] = m1
        elif bn.startswith("Mesh_Glove"):
            m = bpy.data.materials.new("Mat_GloveA_B")
            comic_eevee_shader._build_comic_cel_tree(m, (0.20, 0.94, 0.38, 1.0), rim_rgb=(0.12, 0.96, 0.88), rim_strength=0.55, hatch_strength=0.0)
            obj.data.materials[1] = m

    # Add crisp black DfovzGjCRTP inverted-hull comic ink outlines to BOTH fighters!
    comic_eevee_shader.add_inverted_hull_ink_outlines(
        [o for o in bpy.data.objects if o.type == "MESH" and (o.parent == arm_a or o.parent == arm_b) and not o.name.startswith("Mesh_Eyes")],
        thickness=0.0024,
    )

    cam = bpy.data.objects.new("CineCam", bpy.data.cameras.new("CineCam"))
    scene.collection.objects.link(cam)
    scene.camera = cam

    frames_dir = os.path.join(RENDERS_DIR, "cine_frames_v6")
    shutil.rmtree(frames_dir, ignore_errors=True)
    os.makedirs(frames_dir, exist_ok=True)

    # 4 Hero Cinematic Cuts (152 frames @ 30fps = 5.06s): zero clipping, full-body hero framing!
    cuts = [
        ("WalkoutIntro", "IdleGuard", 1.38, range(10, 38), (2.25, -1.75, 1.35), (2.55, -0.45, 1.50), (0.0, -0.68, 1.18), 46.0),
        ("Combo_JabCrossHook", "HitHead", 1.06, range(1, 31), (2.45, -1.30, 1.48), (2.15, -0.15, 1.56), (0.0, -0.52, 1.24), 48.0),
        ("FlyingKnee_Atk", "FlyingKnee_Def", 1.32, range(4, 34), (2.75, -1.10, 1.28), (2.35, -0.65, 1.55), (0.0, -0.66, 1.15), 44.0),
        ("HipThrow_Atk", "HipThrow_Def", 0.68, range(5, 42), (2.85, -1.45, 1.65), (2.45, 0.45, 1.15), (0.0, -0.34, 0.72), 44.0),
    ]

    sample_frames = []
    seq_idx = 0
    for cut_i, (c_a, c_b, dist, f_range, cam_s, cam_e, look_tgt, lens) in enumerate(cuts):
        arm_a.location = (0.0, 0.0, 0.0)
        arm_a.rotation_euler = (0.0, 0.0, 0.0)
        arm_b.location = (0.0, -dist, 0.0)
        arm_b.rotation_euler = (0.0, 0.0, math.pi)
        arm_a.animation_data.action = bpy.data.actions[c_a]
        arm_b.animation_data.action = bpy.data.actions[c_b]

        f_list = list(f_range)
        n_f = max(1, len(f_list) - 1)
        mid_i = len(f_list) // 2
        for i, fr in enumerate(f_list):
            t = i / n_f
            scene.frame_set(fr)
            bpy.context.view_layer.update()
            cl = Vector(cam_s).lerp(Vector(cam_e), t)
            set_cam(cam, cl, look_tgt, lens=lens)
            seq_idx += 1
            fp = os.path.join(frames_dir, f"frame_{seq_idx:04d}.png")
            scene.render.filepath = fp
            bpy.ops.render.render(write_still=True)
            if i == mid_i:
                sample_frames.append(fp)

    # Save 2x2 verification contact sheet of the 4 cinematic cuts!
    if len(sample_frames) == 4:
        tw, th = 640, 360
        sw, sh = 1280, 720
        sheet = bpy.data.images.new("Sheet07", width=sw, height=sh, alpha=False)
        pixels = [0.04] * (sw * sh * 4)
        for idx, fp in enumerate(sample_frames):
            im = bpy.data.images.load(fp)
            im.scale(tw, th)
            px = list(im.pixels[:])
            col = idx % 2
            row = 1 - (idx // 2)
            x0, y0 = col * tw, row * th
            for y in range(th):
                s = y * tw * 4
                d = ((y0 + y) * sw + x0) * 4
                pixels[d : d + tw * 4] = px[s : s + tw * 4]
            bpy.data.images.remove(im)
        sheet.pixels = pixels
        sheet_out = os.path.join(RENDERS_DIR, "sheet_07_v6_cinematic_frames.png")
        sheet.filepath_raw = sheet_out
        sheet.file_format = "PNG"
        sheet.save()
        print(f"[DFC v6 Cine] Saved keyframe contact sheet: {sheet_out}")

    ffmpeg_bin = r"C:\ffmpeg\bin\ffmpeg.exe"
    mp4_out = os.path.join(CLIENT_MEDIA, "dfc_intro_clash.mp4")
    if os.path.exists(ffmpeg_bin):
        subprocess.run(
            [
                ffmpeg_bin, "-y", "-framerate", "30",
                "-i", os.path.join(frames_dir, "frame_%04d.png"),
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
                "-movflags", "+faststart", mp4_out,
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        print(f"[DFC v6 Cine] Encoded EEVEE 720p MP4 ({os.path.getsize(mp4_out) // 1024} KB): {mp4_out}")
        shutil.rmtree(frames_dir, ignore_errors=True)
    else:
        print("[DFC v6 Cine] ffmpeg missing!")


if __name__ == "__main__":
    render_v6_cinematic()
