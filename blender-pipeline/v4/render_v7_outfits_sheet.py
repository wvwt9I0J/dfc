r"""
DFC v6.1 — Visual Verification Sheet 08 (All Sleeved Upper Outfits + Tight Shorts)
================================================================================
Renders a 2x2 high-resolution Blender EEVEE sheet verifying ZERO skin clipping
and crisp silhouette across every upper outfit & tightened MMA shorts:
  Top-Left:     Mesh_Hoodie (BROK Street-Noir Track Hoodie + full sleeves)
  Top-Right:    Mesh_SamboJacket (Combat Sambo Kurtka + 3/4 sleeves + belt/knot)
  Bottom-Left:  Mesh_Rashguard (Compression Rashguard + short sleeves, jab pose)
  Bottom-Right: Mesh_MuayGear + Tightened MMA Shorts (Heavy Muscle morph lunge)
"""

import os
import sys
import bpy
from mathutils import Vector

V4_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(V4_DIR))
TATTOO_DIR = os.path.join(REPO_ROOT, "client", "public", "textures", "tattoos")
ANAT_DIR = os.path.join(REPO_ROOT, "client", "public", "textures", "anatomy")
OUT_DIR = os.path.join(V4_DIR, "renders")
os.makedirs(OUT_DIR, exist_ok=True)

sys.path.insert(0, V4_DIR)
import comic_eevee_shader


def set_cam(cam, loc, tgt, lens=50.0):
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens


def render_sheet_08():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(V4_DIR, "dfc_fighter_animated.blend"))
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 10
    scene.render.resolution_x = 460
    scene.render.resolution_y = 560
    scene.render.image_settings.file_format = "PNG"

    if scene.world is None:
        scene.world = bpy.data.worlds.new("W")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.04, 0.05, 0.09, 1.0)
        bg.inputs["Strength"].default_value = 0.40

    for name, loc, energy, col in [
        ("Key", (2.1, -2.6, 3.0), 650, (1.0, 0.95, 0.90)),
        ("Fill", (-2.2, -2.1, 1.9), 180, (0.32, 0.68, 1.0)),
        ("RimCyan", (1.6, 2.2, 2.3), 460, (0.08, 0.95, 1.0)),
        ("RimCrimson", (-1.8, 2.0, 2.1), 420, (1.0, 0.16, 0.34)),
    ]:
        ldata = bpy.data.lights.new(name, type="POINT")
        ldata.energy = energy
        ldata.color = col
        lobj = bpy.data.objects.new(name, ldata)
        lobj.location = Vector(loc)
        scene.collection.objects.link(lobj)

    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam

    outline_targets = [
        o for o in bpy.data.objects
        if o.type == "MESH" and o.name not in ("Mesh_Eyes", "Mesh_Brows", "Mesh_NoseBandage")
    ]
    comic_eevee_shader.add_inverted_hull_ink_outlines(outline_targets, thickness=0.0022)

    arm = bpy.data.objects["Armature"]
    if arm.animation_data:
        for tr in arm.animation_data.nla_tracks:
            tr.mute = True
        act = bpy.data.actions.get("IdleGuard")
        if act:
            arm.animation_data.action = act
            scene.frame_set(12)
    all_hairs = {
        "Hair_buzz", "Hair_spiky", "Hair_mullet", "Hair_braids", "Hair_topknot",
        "Hair_mohawk", "Hair_dreads", "Hair_afro_fade", "Hair_undercut_slick", "Hair_curly_crop",
    }
    all_outfits = {"Mesh_Hoodie", "Mesh_Rashguard", "Mesh_MuayGear", "Mesh_SamboJacket"}

    def move_ctrl(bname, tgt_world):
        pb = arm.pose.bones[bname]
        rest_h = pb.bone.matrix_local.translation
        delta_w = Vector(tgt_world) - rest_h
        pb.location = pb.bone.matrix_local.to_3x3().inverted() @ delta_w

    def configure(outfit, morphs, pose_type, rim_rgb):
        for obj in bpy.data.objects:
            if obj.type != "MESH":
                continue
            hide = False
            if obj.name in all_hairs and obj.name != "Hair_mohawk":
                hide = True
            if obj.name in all_outfits and obj.name != outfit:
                hide = True
            if obj.name in ("Mesh_Beard", "Mesh_Goatee"):
                hide = True
            obj.hide_render = hide
            obj.hide_viewport = hide
            if obj.data.shape_keys:
                kbs = obj.data.shape_keys.key_blocks
                for k, val in zip(("Muscle", "Fat", "Lean"), morphs):
                    if k in kbs:
                        kbs[k].value = val

        if pose_type == "jab":
            arm.pose.bones["Spine"].rotation_euler = (0.06, 0.0, -0.18)
            arm.pose.bones["Chest"].rotation_euler = (0.08, 0.0, -0.22)
            arm.pose.bones["Head"].rotation_euler = (0.02, 0.0, 0.14)
            move_ctrl("IK_Hand.L", (0.14, -0.56, 1.44))
            move_ctrl("IK_Hand.R", (-0.18, -0.28, 1.42))
            move_ctrl("IK_Foot.L", (0.15, -0.18, 0.088))
            move_ctrl("IK_Foot.R", (-0.15, 0.14, 0.088))
        elif pose_type == "lunge":
            arm.pose.bones["Spine"].rotation_euler = (0.38, 0.0, 0.0)
            arm.pose.bones["Chest"].rotation_euler = (0.20, 0.0, 0.0)
            move_ctrl("IK_Hand.L", (0.22, -0.40, 1.02))
            move_ctrl("IK_Hand.R", (-0.22, -0.40, 1.02))
            move_ctrl("IK_Foot.L", (0.15, -0.32, 0.36))
            move_ctrl("IK_Foot.R", (-0.13, 0.14, 0.088))
        else:
            arm.pose.bones["Spine"].rotation_euler = (0.04, 0.0, 0.08)
            arm.pose.bones["Chest"].rotation_euler = (0.05, 0.0, 0.12)
            arm.pose.bones["Head"].rotation_euler = (0.04, -0.04, -0.12)
            move_ctrl("IK_Hand.L", (0.22, -0.32, 1.38))
            move_ctrl("IK_Hand.R", (-0.18, -0.30, 1.44))
            move_ctrl("Pole_Elbow.L", (0.28, 0.44, 0.94))
            move_ctrl("Pole_Elbow.R", (-0.28, 0.44, 0.94))
            move_ctrl("IK_Foot.L", (0.14, -0.14, 0.088))
            move_ctrl("IK_Foot.R", (-0.14, 0.12, 0.088))

        bpy.context.view_layer.update()
        tf = os.path.join(TATTOO_DIR, "wolf_chest.png") if outfit in (None, "Mesh_MuayGear") else None
        af = os.path.join(ANAT_DIR, "anatomy_muscle.png")
        comic_eevee_shader.apply_dfc_comic_eevee_materials(
            skin_rgba=(0.76, 0.50, 0.36, 1.0),
            tattoo_file=tf,
            anat_file=af,
            rim_rgb=rim_rgb,
            hoodie_mode=(outfit == "Mesh_Hoodie"),
        )

        # Tint Sambo jacket & Rashguard distinctively for clear inspection
        if outfit == "Mesh_SamboJacket":
            sj_mat = bpy.data.materials.get("Mat_SamboJacket")
            if sj_mat and sj_mat.node_tree:
                for n in sj_mat.node_tree.nodes:
                    if n.type == "BSDF_PRINCIPLED":
                        n.inputs["Base Color"].default_value = (0.58, 0.09, 0.13, 1.0)
        elif outfit == "Mesh_Rashguard":
            rg_mat = bpy.data.materials.get("Mat_Rashguard")
            if rg_mat and rg_mat.node_tree:
                for n in rg_mat.node_tree.nodes:
                    if n.type == "BSDF_PRINCIPLED":
                        n.inputs["Base Color"].default_value = (0.08, 0.14, 0.28, 1.0)

    shots = [
        ("01_brok_hoodie", (0.48, -2.35, 1.18), (0.0, 0.0, 1.06), "Mesh_Hoodie", (0.55, 0.0, 0.20), "guard", (0.26, 0.98, 0.28)),
        ("02_sambo_kurtka", (-0.48, -2.35, 1.18), (0.0, 0.0, 1.06), "Mesh_SamboJacket", (0.55, 0.0, 0.10), "guard", (0.98, 0.20, 0.34)),
        ("03_rashguard_jab", (0.62, -2.25, 1.24), (0.0, -0.05, 1.14), "Mesh_Rashguard", (0.65, 0.0, 0.15), "jab", (0.10, 0.92, 0.98)),
        ("04_muay_tight_shorts", (1.35, -1.65, 1.05), (0.0, -0.08, 0.92), "Mesh_MuayGear", (0.75, 0.0, 0.0), "lunge", (0.96, 0.72, 0.14)),
    ]

    tiles = []
    for label, loc, tgt, outfit, morphs, pose_type, rim in shots:
        configure(outfit, morphs, pose_type, rim)
        set_cam(cam, loc, tgt, 50.0)
        fp = os.path.join(OUT_DIR, f"tmp_s8_{label}.png")
        scene.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        tiles.append(fp)

    cols, rows, tw, th = 2, 2, 460, 560
    sw, sh = cols * tw, rows * th
    sheet = bpy.data.images.new("Sheet08", width=sw, height=sh, alpha=False)
    pixels = [0.04] * (sw * sh * 4)
    for idx, fp in enumerate(tiles):
        im = bpy.data.images.load(fp)
        px = list(im.pixels[:])
        col = idx % cols
        row = (rows - 1) - (idx // cols)
        x0, y0 = col * tw, row * th
        for y in range(th):
            s = y * tw * 4
            d = ((y0 + y) * sw + x0) * 4
            pixels[d : d + tw * 4] = px[s : s + tw * 4]
        bpy.data.images.remove(im)
        try:
            os.remove(fp)
        except OSError:
            pass
    sheet.pixels = pixels
    out_fp = os.path.join(OUT_DIR, "sheet_08_v7_outfits_shorts.png")
    sheet.filepath_raw = out_fp
    sheet.file_format = "PNG"
    sheet.save()
    print(f"[DFC v6.1 Preview] Saved {out_fp}")


if __name__ == "__main__":
    render_sheet_08()
