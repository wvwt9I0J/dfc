r"""
DFC v4.0 — Visual Verification Contact Sheets for Striking & Paired 2-Fighter Grappling
=======================================================================================
Renders:
  - renders/sheet_02_striking_defense.png (12 key striking & defense peak frames)
  - renders/sheet_03_paired_grappling.png (9 live 2-FIGHTER wrestling/grappling shots!)
"""

import json
import math
import os
import bpy
from mathutils import Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(BASE_DIR, "renders")
os.makedirs(OUT_DIR, exist_ok=True)


def setup_studio(scene, width=420, height=420):
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.studio_light = "studio.sl"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "BOTH"
    scene.display.shading.cavity_ridge_factor = 1.2
    scene.display.shading.cavity_valley_factor = 1.4
    scene.display.shading.show_object_outline = True
    scene.display.shading.object_outline_color = (0.02, 0.02, 0.03)
    scene.display.shading.show_shadows = True

    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    if scene.world is None:
        scene.world = bpy.data.worlds.new("StudioWorld")
    scene.world.color = (0.14, 0.16, 0.21)

    # Add clean Octagon canvas floor plane so grounding & contact are 100% readable!
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=3.5, depth=0.04, location=(0, -0.45, -0.02))
    floor = bpy.context.active_object
    floor.name = "PreviewFloor"
    fmat = bpy.data.materials.new("FloorMat")
    fmat.diffuse_color = (0.22, 0.24, 0.29, 1.0)
    floor.data.materials.append(fmat)


def set_cam(cam_obj, loc, tgt, lens=44.0):
    cam_obj.location = Vector(loc)
    direction = Vector(tgt) - Vector(loc)
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam_obj.data.lens = lens


def stitch_sheet(tile_paths, cols, rows, tile_w, tile_h, out_path):
    sheet_w, sheet_h = cols * tile_w, rows * tile_h
    sheet_img = bpy.data.images.new("Sheet", width=sheet_w, height=sheet_h, alpha=False)
    pixels = [0.08] * (sheet_w * sheet_h * 4)
    for idx, fp in enumerate(tile_paths):
        img = bpy.data.images.load(fp)
        px = list(img.pixels[:])
        col = idx % cols
        row = (rows - 1) - (idx // cols)
        x0, y0 = col * tile_w, row * tile_h
        for y in range(tile_h):
            s = y * tile_w * 4
            d = ((y0 + y) * sheet_w + x0) * 4
            pixels[d : d + tile_w * 4] = px[s : s + tile_w * 4]
        bpy.data.images.remove(img)
        try:
            os.remove(fp)
        except OSError:
            pass
    sheet_img.pixels = pixels
    sheet_img.filepath_raw = out_path
    sheet_img.file_format = "PNG"
    sheet_img.save()
    print(f"[DFC v4 Preview] Saved {out_path}")


def set_fighter_visibility(prefix_objs, hair_keep="Hair_spiky", show_hoodie=False):
    all_hairs = {"Hair_buzz", "Hair_spiky", "Hair_mullet", "Hair_braids"}
    for obj in prefix_objs:
        if obj.type != "MESH":
            continue
        base_name = obj.name.split(".")[0]
        hide = False
        if base_name in all_hairs and base_name != hair_keep:
            hide = True
        if base_name == "Mesh_Hoodie" and not show_hoodie:
            hide = True
        obj.hide_render = hide
        obj.hide_viewport = hide


def render_sheet_02_striking():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(BASE_DIR, "dfc_fighter_animated.blend"))
    scene = bpy.context.scene
    setup_studio(scene, 400, 420)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam

    arm = bpy.data.objects["Armature"]
    meshes = [o for o in bpy.data.objects if o.parent == arm]
    set_fighter_visibility(meshes, "Hair_spiky", False)

    # 12 peak frames (4x3 grid)
    shots = [
        ("IdleGuard", 7),
        ("Jab", 6),
        ("Cross", 8),
        ("LeadHook", 8),
        ("LiverHook", 9),
        ("Uppercut", 9),
        ("LowKick", 10),
        ("BodyKick", 11),
        ("HighKick", 12),
        ("TeepPush", 9),
        ("ElbowSlash", 8),
        ("LegKickCheck", 7),
    ]

    tiles = []
    # Elevated 3/4 side-front view (classic 2.5D MMA Octagon broadcast angle!)
    set_cam(cam, (2.35, -1.85, 1.38), (0.0, -0.25, 0.92), lens=48.0)
    for clip_name, frame in shots:
        arm.animation_data.action = bpy.data.actions[clip_name]
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        fp = os.path.join(OUT_DIR, f"tmp_s2_{clip_name}.png")
        scene.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        tiles.append(fp)

    stitch_sheet(tiles, 4, 3, 400, 420, os.path.join(OUT_DIR, "sheet_02_striking_defense.png"))


def duplicate_fighter_as_opponent(arm_a):
    """Creates Fighter B (Blue/Cyan corner opponent) sharing the same rigged meshes & actions."""
    bpy.ops.object.select_all(action="DESELECT")
    arm_a.select_set(True)
    children_a = [o for o in bpy.data.objects if o.parent == arm_a]
    for c in children_a:
        c.select_set(True)
    bpy.context.view_layer.objects.active = arm_a
    bpy.ops.object.duplicate(linked=False)

    sel = list(bpy.context.selected_objects)
    arm_b = next(o for o in sel if o.type == "ARMATURE")
    meshes_b = [o for o in sel if o.type == "MESH"]

    # Recolor Fighter B (Blue corner shorts/gloves/headband, darker skin tone, buzz hair!)
    def clone_recolor(obj, slot_idx, rgba):
        if slot_idx < len(obj.data.materials):
            m = obj.data.materials[slot_idx].copy()
            m.diffuse_color = rgba
            obj.data.materials[slot_idx] = m

    for obj in meshes_b:
        bn = obj.name.split(".")[0]
        if bn == "Mesh_Body":
            clone_recolor(obj, 0, (0.58, 0.37, 0.25, 1.0))
        elif bn == "Mesh_Shorts":
            clone_recolor(obj, 0, (0.09, 0.14, 0.24, 1.0))
            clone_recolor(obj, 1, (0.06, 0.78, 0.90, 1.0))
        elif bn.startswith("Mesh_Glove"):
            clone_recolor(obj, 1, (0.06, 0.70, 0.88, 1.0))
        elif bn == "Mesh_Headband":
            clone_recolor(obj, 0, (0.06, 0.72, 0.88, 1.0))

    set_fighter_visibility(meshes_b, "Hair_buzz", False)
    return arm_b, meshes_b


def render_sheet_03_paired_grappling():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(BASE_DIR, "dfc_fighter_animated.blend"))
    scene = bpy.context.scene
    setup_studio(scene, 440, 400)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam

    with open(os.path.join(BASE_DIR, "clips_manifest.json"), "r", encoding="utf-8") as fp:
        manifest = json.load(fp)

    arm_a = bpy.data.objects["Armature"]
    meshes_a = [o for o in bpy.data.objects if o.parent == arm_a]
    set_fighter_visibility(meshes_a, "Hair_spiky", False)

    arm_b, _ = duplicate_fighter_as_opponent(arm_a)

    # 9 LIVE 2-FIGHTER INTERACTION SHOTS (3x3 Grid)
    shots = [
        ("ClinchEnter_Atk", "ClinchEnter_Def", 12, (2.35, -0.32, 1.25), (0.0, -0.32, 0.98)),
        ("ClinchKnee_Atk", "ClinchKnee_Def", 10, (2.35, -0.32, 1.20), (0.0, -0.35, 0.92)),
        ("DoubleLeg_Atk", "DoubleLeg_Def", 14, (2.75, -0.75, 1.15), (0.0, -0.82, 0.78)),
        ("DoubleLeg_Atk", "DoubleLeg_Def", 19, (2.85, -0.85, 1.25), (0.0, -0.95, 0.92)),
        ("DoubleLeg_Atk", "DoubleLeg_Def", 26, (2.55, -1.05, 1.15), (0.0, -1.08, 0.35)),
        ("SprawlDefend_Atk", "SprawlDefend_Def", 13, (2.95, -0.85, 1.10), (0.0, -0.88, 0.45)),
        ("BodyLockSlam_Atk", "BodyLockSlam_Def", 16, (2.75, -0.45, 1.30), (0.0, -0.48, 0.98)),
        ("GroundPound_Atk", "GroundPound_Def", 10, (2.35, -0.62, 1.15), (0.0, -0.62, 0.45)),
        ("Armbar_Atk", "Armbar_Def", 18, (1.85, -1.55, 1.55), (0.10, -0.78, 0.25)),
    ]

    tiles = []
    for idx, (c_atk, c_def, frame, cam_loc, cam_tgt) in enumerate(shots):
        pair_d = manifest["clips"][c_atk]["pairDistance"]
        arm_a.location = (0.0, 0.0, 0.0)
        arm_a.rotation_euler = (0.0, 0.0, 0.0)
        arm_b.location = (0.0, -pair_d, 0.0)
        arm_b.rotation_euler = (0.0, 0.0, math.pi)  # Facing +Y directly toward Fighter A!

        arm_a.animation_data.action = bpy.data.actions[c_atk]
        arm_b.animation_data.action = bpy.data.actions[c_def]
        scene.frame_set(frame)
        bpy.context.view_layer.update()

        set_cam(cam, cam_loc, cam_tgt, lens=44.0)
        fp = os.path.join(OUT_DIR, f"tmp_s3_{idx}_{c_atk}_{frame}.png")
        scene.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        tiles.append(fp)

    stitch_sheet(tiles, 3, 3, 440, 400, os.path.join(OUT_DIR, "sheet_03_paired_grappling.png"))


if __name__ == "__main__":
    render_sheet_02_striking()
    render_sheet_03_paired_grappling()
