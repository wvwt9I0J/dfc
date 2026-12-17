r"""
DFC v4.0 — Visual Inspection Contact Sheet Renderer (Anatomy, Morphs & Cosmetics)
Renders multi-angle & morph-target views from dfc_character_base.blend using
Blender 5.3 EEVEE / Workbench and stitches them into a labeled PNG contact sheet.
"""

import math
import os
import sys
import bpy
from mathutils import Vector

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "renders")
os.makedirs(OUT_DIR, exist_ok=True)


def setup_studio_render(scene, width=480, height=640):
    # Blender 5.3 EEVEE Next or Workbench — Workbench with Studio+Cavity+Outline is ultra fast & crystal clear for topology/anatomy!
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
    scene.render.film_transparent = False
    if scene.world is None:
        scene.world = bpy.data.worlds.new("StudioWorld")
    scene.world.color = (0.14, 0.16, 0.21)


def set_camera_look_at(cam_obj, loc, target, lens=50.0):
    cam_obj.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    rot_quat = direction.to_track_quat("-Z", "Y")
    cam_obj.rotation_euler = rot_quat.to_euler()
    cam_obj.data.lens = lens


def set_visibility(hide_names):
    for obj in bpy.data.objects:
        if obj.type == "MESH":
            obj.hide_render = obj.name in hide_names
            obj.hide_viewport = obj.name in hide_names


def set_morphs(muscle=0.0, fat=0.0, lean=0.0):
    for name in ("Mesh_Body", "Mesh_Shorts", "Mesh_Hoodie"):
        obj = bpy.data.objects.get(name)
        if obj and obj.data.shape_keys:
            kbs = obj.data.shape_keys.key_blocks
            if "Muscle" in kbs:
                kbs["Muscle"].value = muscle
            if "Fat" in kbs:
                kbs["Fat"].value = fat
            if "Lean" in kbs:
                kbs["Lean"].value = lean


def render_sheet_01():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    bpy.ops.wm.open_mainfile(filepath=os.path.join(base_dir, "dfc_character_base.blend"))
    scene = bpy.context.scene
    setup_studio_render(scene, 420, 560)

    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_obj = bpy.data.objects.new("PreviewCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    all_hairs = {"Hair_buzz", "Hair_spiky", "Hair_mullet", "Hair_braids"}

    shots = [
        ("01_front_basis", (0.0, -3.2, 0.98), (0.0, 0.0, 0.92), 52, (0.0, 0.0, 0.0), (all_hairs - {"Hair_spiky"}) | {"Mesh_Hoodie"}),
        ("02_3q_basis", (2.1, -2.5, 1.05), (0.0, 0.0, 0.92), 52, (0.0, 0.0, 0.0), (all_hairs - {"Hair_spiky"}) | {"Mesh_Hoodie"}),
        ("03_side_basis", (3.2, 0.0, 0.98), (0.0, 0.0, 0.92), 52, (0.0, 0.0, 0.0), (all_hairs - {"Hair_spiky"}) | {"Mesh_Hoodie"}),
        ("04_back_basis", (0.0, 3.2, 0.98), (0.0, 0.0, 0.92), 52, (0.0, 0.0, 0.0), (all_hairs - {"Hair_spiky"}) | {"Mesh_Hoodie"}),
        ("05_morph_muscle", (1.6, -2.8, 1.05), (0.0, 0.0, 0.95), 52, (1.0, 0.0, 0.0), (all_hairs - {"Hair_buzz"}) | {"Mesh_Hoodie"}),
        ("06_morph_fat", (1.6, -2.8, 1.05), (0.0, 0.0, 0.95), 52, (0.0, 1.0, 0.0), (all_hairs - {"Hair_mullet"}) | {"Mesh_Hoodie"}),
        ("07_morph_lean_hoodie", (1.6, -2.8, 1.05), (0.0, 0.0, 0.95), 52, (0.0, 0.0, 1.0), all_hairs - {"Hair_braids"}),
        ("08_closeup_face", (0.38, -0.78, 1.67), (0.0, -0.02, 1.64), 68, (0.0, 0.0, 0.0), (all_hairs - {"Hair_spiky"}) | {"Mesh_Hoodie"}),
    ]

    rendered_paths = []
    for label, loc, tgt, lens, morphs, hidden in shots:
        set_morphs(*morphs)
        set_visibility(hidden)
        set_camera_look_at(cam_obj, loc, tgt, lens)
        fp = os.path.join(OUT_DIR, f"tmp_{label}.png")
        scene.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        rendered_paths.append((label, fp))

    # Stitch into a 4x2 labeled contact sheet using Blender's built-in bpy.data.images (no external Pillow dependency needed inside Blender Python!)
    cols, rows = 4, 2
    tile_w, tile_h = 420, 560
    sheet_w, sheet_h = cols * tile_w, rows * tile_h
    sheet_img = bpy.data.images.new("Sheet01", width=sheet_w, height=sheet_h, alpha=False)
    sheet_pixels = [0.08] * (sheet_w * sheet_h * 4)

    for idx, (label, fp) in enumerate(rendered_paths):
        img = bpy.data.images.load(fp)
        px = list(img.pixels[:])
        col = idx % cols
        row = (rows - 1) - (idx // cols)  # Blender image y=0 is bottom
        x0 = col * tile_w
        y0 = row * tile_h
        for y in range(tile_h):
            src_start = y * tile_w * 4
            dst_start = ((y0 + y) * sheet_w + x0) * 4
            sheet_pixels[dst_start : dst_start + tile_w * 4] = px[src_start : src_start + tile_w * 4]
        bpy.data.images.remove(img)
        try:
            os.remove(fp)
        except OSError:
            pass

    sheet_img.pixels = sheet_pixels
    sheet_out = os.path.join(OUT_DIR, "sheet_01_anatomy_morphs.png")
    sheet_img.filepath_raw = sheet_out
    sheet_img.file_format = "PNG"
    sheet_img.save()
    print(f"[DFC v4 Preview] Saved {sheet_out}")


if __name__ == "__main__":
    render_sheet_01()
