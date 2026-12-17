r"""
DFC v5.0 — Visual Verification Sheet for New 30FPS Combos & Advanced Paired Grappling
Renders sheet_05_v5_combos_grappling.png (6 tiles: SupermanPunch, FlyingKnee, SingleLeg,
HipThrow, RearNakedChoke, TriangleChoke) for eyes-on verification!
"""
import json
import math
import os
import sys
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_animation_sheets as ras

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(BASE_DIR, "renders")


def hide_extra_v5(objs, hair_keep):
    all_hairs = {"Hair_buzz", "Hair_spiky", "Hair_mullet", "Hair_braids", "Hair_topknot", "Hair_mohawk", "Hair_dreads", "Hair_afro_fade"}
    all_outfits = {"Mesh_Hoodie", "Mesh_Rashguard", "Mesh_MuayGear", "Mesh_SamboJacket"}
    for o in objs:
        if o.type != "MESH":
            continue
        bn = o.name.split(".")[0]
        hide = (bn in all_hairs and bn != hair_keep) or (bn in all_outfits) or (bn == "Mesh_Beard")
        o.hide_render = hide
        o.hide_viewport = hide


def render_sheet_05():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(BASE_DIR, "dfc_fighter_animated.blend"))
    scene = bpy.context.scene
    ras.setup_studio(scene, 440, 400)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam

    with open(os.path.join(BASE_DIR, "clips_manifest.json"), "r", encoding="utf-8") as fp:
        manifest = json.load(fp)

    arm_a = bpy.data.objects["Armature"]
    hide_extra_v5([o for o in bpy.data.objects if o.parent == arm_a], "Hair_topknot")
    arm_b, meshes_b = ras.duplicate_fighter_as_opponent(arm_a)
    hide_extra_v5(meshes_b, "Hair_mohawk")

    shots = [
        ("SupermanPunch", "HighGuardBlock", 17, 1.15, (2.7, -0.58, 1.35), (0.0, -0.58, 1.05)),
        ("FlyingKnee_Atk", "FlyingKnee_Def", 17, manifest["clips"]["FlyingKnee_Atk"]["pairDistance"], (2.9, -0.68, 1.30), (0.0, -0.68, 1.08)),
        ("SingleLeg_Atk", "SingleLeg_Def", 18, manifest["clips"]["SingleLeg_Atk"]["pairDistance"], (2.8, -0.55, 1.25), (0.0, -0.55, 0.85)),
        ("HipThrow_Atk", "HipThrow_Def", 20, manifest["clips"]["HipThrow_Atk"]["pairDistance"], (2.7, -0.35, 1.35), (0.0, -0.35, 0.98)),
        ("RearNakedChoke_Atk", "RearNakedChoke_Def", 22, manifest["clips"]["RearNakedChoke_Atk"]["pairDistance"], (2.1, -0.35, 1.15), (0.0, -0.25, 0.55)),
        ("TriangleChoke_Atk", "TriangleChoke_Def", 22, manifest["clips"]["TriangleChoke_Atk"]["pairDistance"], (2.2, -0.45, 1.15), (0.0, -0.42, 0.42)),
    ]

    tiles = []
    for idx, (ca, cb, fr, pd, cl, ct) in enumerate(shots):
        arm_a.location = (0, 0, 0)
        arm_a.rotation_euler = (0, 0, 0)
        arm_b.location = (0, -pd, 0)
        arm_b.rotation_euler = (0, 0, math.pi)
        arm_a.animation_data.action = bpy.data.actions[ca]
        arm_b.animation_data.action = bpy.data.actions[cb]
        scene.frame_set(fr)
        bpy.context.view_layer.update()
        ras.set_cam(cam, cl, ct, 44.0)
        fp = os.path.join(OUT_DIR, f"tmp_s5_{idx}_{ca}.png")
        scene.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        tiles.append(fp)

    ras.stitch_sheet(tiles, 3, 2, 440, 400, os.path.join(OUT_DIR, "sheet_05_v5_combos_grappling.png"))


if __name__ == "__main__":
    render_sheet_05()
