r"""
DFC v6.0 — Visual Verification Sheet 06 (DfovzGjCRTP Graphic-Novel Style Check)
================================================================================
Renders a 2x2 high-resolution Blender EEVEE sheet using comic_eevee_shader.py:
  Top-Left:     Full-body DfovzGjCRTP shirtless striker (Topknot, NoseTape, HandWraps,
                watertight Shorts, Irezumi torso tattoo, 7.9-head proportions)
  Top-Right:    Tight 3/4 face closeup (DfovzGjCRTP step_10 angle — shaved fade,
                chiseled jaw/cheekbones, sculpted ear, nose tape, ink cross-hatching, cyan/crimson rim)
  Bottom-Left:  Extreme Double-Leg forward lunge stress test (verifying 100% watertight
                shorts — zero hip skin pocket, zero crotch hole, zero waistband gap!)
  Bottom-Right: Street-Noir BROK Hoodie + neon-lime trim + Undercut Slick + Goatee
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


def set_cam(cam, loc, tgt, lens=54.0):
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens


def render_sheet_06():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(V4_DIR, "dfc_character_rigged.blend"))
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 12
    scene.render.resolution_x = 460
    scene.render.resolution_y = 560
    scene.render.image_settings.file_format = "PNG"

    if scene.world is None:
        scene.world = bpy.data.worlds.new("W")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.04, 0.05, 0.09, 1.0)
        bg.inputs["Strength"].default_value = 0.35

    for name, loc, energy, col in [
        ("Key", (2.1, -2.5, 3.0), 620, (1.0, 0.94, 0.88)),
        ("Fill", (-2.2, -2.0, 1.8), 140, (0.28, 0.65, 1.0)),
        ("RimCyan", (1.6, 2.2, 2.3), 480, (0.08, 0.95, 1.0)),
        ("RimCrimson", (-1.8, 2.0, 2.1), 420, (1.0, 0.15, 0.32)),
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

    # Add crisp black graphic-novel inverted-hull ink outlines ONLY for this EEVEE render!
    outline_targets = [
        o for o in bpy.data.objects
        if o.type == "MESH" and o.name not in ("Mesh_Eyes",)
    ]
    comic_eevee_shader.add_inverted_hull_ink_outlines(outline_targets, thickness=0.0024)

    arm = bpy.data.objects["Armature"]
    all_hairs = {
        "Hair_buzz", "Hair_spiky", "Hair_mullet", "Hair_braids", "Hair_topknot",
        "Hair_mohawk", "Hair_dreads", "Hair_afro_fade", "Hair_undercut_slick", "Hair_curly_crop",
    }
    all_outfits = {"Mesh_Hoodie", "Mesh_Rashguard", "Mesh_MuayGear", "Mesh_SamboJacket"}

    def configure(hair, facial, face_morph, morphs, tat, anat, outfit=None, wraps_only=False, lean_test=False, rim_rgb=(0.12, 0.92, 0.98)):
        for obj in bpy.data.objects:
            if obj.type != "MESH":
                continue
            hide = False
            if obj.name in all_hairs and obj.name != hair:
                hide = True
            if obj.name in all_outfits and obj.name != outfit:
                hide = True
            if obj.name in ("Mesh_Glove_L", "Mesh_Glove_R") and wraps_only:
                hide = True
            if obj.name == "Mesh_Beard" and facial != "beard":
                hide = True
            if obj.name == "Mesh_Goatee" and facial != "goatee":
                hide = True
            if obj.name == "Mesh_NoseBandage" and outfit == "Mesh_Hoodie":
                hide = True
            if obj.name == "Mesh_Headband":
                hide = True
            obj.hide_render = hide
            obj.hide_viewport = hide
            if obj.data.shape_keys:
                kbs = obj.data.shape_keys.key_blocks
                for k, val in zip(("Muscle", "Fat", "Lean"), morphs):
                    if k in kbs:
                        kbs[k].value = val
                for fk in ("Face_BroadHeavy", "Face_SharpLean", "Face_Veteran"):
                    if fk in kbs:
                        kbs[fk].value = 1.0 if fk == face_morph else 0.0

        def move_ctrl(bname, tgt_world):
            pb = arm.pose.bones[bname]
            rest_h = pb.bone.matrix_local.translation
            delta_w = Vector(tgt_world) - rest_h
            pb.location = pb.bone.matrix_local.to_3x3().inverted() @ delta_w

        if lean_test:
            arm.pose.bones["Spine"].rotation_euler = (0.52, 0.0, 0.0)
            arm.pose.bones["Chest"].rotation_euler = (0.28, 0.0, 0.0)
            arm.pose.bones["Head"].rotation_euler = (0.0, 0.0, 0.0)
            move_ctrl("IK_Hand.L", (0.24, -0.45, 0.92))
            move_ctrl("IK_Hand.R", (-0.24, -0.45, 0.92))
            move_ctrl("IK_Foot.L", (0.14, -0.34, 0.42))
            move_ctrl("IK_Foot.R", (-0.12, 0.14, 0.088))
        else:
            arm.pose.bones["Spine"].rotation_euler = (0.04, 0.0, 0.08)
            arm.pose.bones["Chest"].rotation_euler = (0.05, 0.0, 0.12)
            arm.pose.bones["Head"].rotation_euler = (0.04, -0.04, -0.14)
            move_ctrl("IK_Hand.L", (0.24, -0.32, 1.38))
            move_ctrl("IK_Hand.R", (-0.18, -0.30, 1.46))
            move_ctrl("Pole_Elbow.L", (0.28, 0.44, 0.94))
            move_ctrl("Pole_Elbow.R", (-0.28, 0.44, 0.94))
            move_ctrl("IK_Foot.L", (0.14, -0.14, 0.088))
            move_ctrl("IK_Foot.R", (-0.14, 0.12, 0.088))

        bpy.context.view_layer.update()
        tf = os.path.join(TATTOO_DIR, f"{tat}.png") if tat else None
        af = os.path.join(ANAT_DIR, f"{anat}.png") if anat else None
        comic_eevee_shader.apply_dfc_comic_eevee_materials(
            skin_rgba=(0.76, 0.50, 0.36, 1.0),
            tattoo_file=tf,
            anat_file=af,
            rim_rgb=rim_rgb,
            hoodie_mode=(outfit == "Mesh_Hoodie"),
        )

    shots = [
        ("01_dfovz_fullbody", (0.55, -2.55, 1.12), (0.0, 0.0, 1.00), "Hair_topknot", "none", None, (0.55, 0.0, 0.30), "irezumi_torso", "anatomy_muscle", None, True, False, (0.10, 0.94, 0.98)),
        ("02_dfovz_face_closeup", (0.34, -0.62, 1.69), (0.0, -0.01, 1.66), "Hair_topknot", "none", "Face_SharpLean", (0.45, 0.0, 0.25), "irezumi_torso", None, None, True, False, (0.98, 0.18, 0.34)),
        ("03_watertight_shorts_lunge", (1.60, -0.95, 0.96), (0.0, -0.12, 0.92), "Hair_topknot", "none", None, (0.55, 0.0, 0.15), "wolf_chest", "anatomy_muscle", None, True, True, (0.10, 0.94, 0.98)),
        ("04_brok_hoodie_heavy", (-0.52, -2.20, 1.32), (0.0, 0.0, 1.24), "Hair_undercut_slick", "goatee", "Face_BroadHeavy", (0.75, 0.25, 0.0), None, None, "Mesh_Hoodie", False, False, (0.26, 0.98, 0.28)),
    ]

    tiles = []
    for label, loc, tgt, hair, facial, fmorph, morphs, tat, anat, outfit, wraps_only, lean_test, rim in shots:
        configure(hair, facial, fmorph, morphs, tat, anat, outfit, wraps_only, lean_test, rim)
        set_cam(cam, loc, tgt, 52.0)
        fp = os.path.join(OUT_DIR, f"tmp_s6_{label}.png")
        scene.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        tiles.append(fp)

    cols, rows, tw, th = 2, 2, 460, 560
    sw, sh = cols * tw, rows * th
    sheet = bpy.data.images.new("Sheet06", width=sw, height=sh, alpha=False)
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
    out_fp = os.path.join(OUT_DIR, "sheet_06_v6_human_anatomy_shorts_hairs.png")
    sheet.filepath_raw = out_fp
    sheet.file_format = "PNG"
    sheet.save()
    print(f"[DFC v6 Preview] Saved {out_fp}")


if __name__ == "__main__":
    render_sheet_06()
