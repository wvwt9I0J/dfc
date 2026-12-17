r"""
DFC v5.0 — Visual Verification Sheet for 4-Zone Tattoos, Muscle/Fat/Lean Anatomy Lines,
           9 Sculpted Hairstyles, 5 Upper Outfits, and Beard!
Renders blender-pipeline/v4/renders/sheet_04_tattoos_hair_outfits.png using EEVEE/Workbench
with real UV texture sampling so we visually verify 100% tattoo visibility BEFORE export!
"""

import os
import bpy
from mathutils import Vector

V4_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(V4_DIR))
TATTOO_DIR = os.path.join(REPO_ROOT, "client", "public", "textures", "tattoos")
ANAT_DIR = os.path.join(REPO_ROOT, "client", "public", "textures", "anatomy")
OUT_DIR = os.path.join(V4_DIR, "renders")
os.makedirs(OUT_DIR, exist_ok=True)


def set_cam(cam, loc, tgt, lens=52.0):
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens


def apply_skin_composite(skin_rgba, tattoo_file=None, anat_file=None):
    """Composites skin color + anatomy ink map + tattoo RGBA onto Mat_Skin nodes for EEVEE verification."""
    mat = bpy.data.materials["Mat_Skin"]
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.52
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Base color node
    rgb = nt.nodes.new("ShaderNodeRGB")
    rgb.outputs["Color"].default_value = skin_rgba
    cur_col = rgb.outputs["Color"]

    # Overlay anatomical muscle/fat/lean line map (128 neutral)
    if anat_file and os.path.exists(anat_file):
        img_a = bpy.data.images.load(anat_file, check_existing=True)
        tex_a = nt.nodes.new("ShaderNodeTexImage")
        tex_a.image = img_a
        mix_a = nt.nodes.new("ShaderNodeMix")
        mix_a.data_type = "RGBA"
        mix_a.blend_type = "OVERLAY"
        mix_a.inputs["Factor"].default_value = 0.72
        nt.links.new(cur_col, mix_a.inputs[6])
        nt.links.new(tex_a.outputs["Color"], mix_a.inputs[7])
        cur_col = mix_a.outputs[2]

    # Alpha-blend vivid tattoo overlay!
    if tattoo_file and os.path.exists(tattoo_file):
        img_t = bpy.data.images.load(tattoo_file, check_existing=True)
        tex_t = nt.nodes.new("ShaderNodeTexImage")
        tex_t.image = img_t
        mix_t = nt.nodes.new("ShaderNodeMix")
        mix_t.data_type = "RGBA"
        mix_t.blend_type = "MIX"
        nt.links.new(tex_t.outputs["Alpha"], mix_t.inputs["Factor"])
        nt.links.new(cur_col, mix_t.inputs[6])
        nt.links.new(tex_t.outputs["Color"], mix_t.inputs[7])
        cur_col = mix_t.outputs[2]

    nt.links.new(cur_col, bsdf.inputs["Base Color"])


def render_sheet_04():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(V4_DIR, "dfc_character_base.blend"))
    scene = bpy.context.scene
    # Use EEVEE so full shader node-tree textures (Tattoos + Anatomy lines!) render cleanly!
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 8
    scene.render.resolution_x = 420
    scene.render.resolution_y = 520
    scene.render.image_settings.file_format = "PNG"

    if scene.world is None:
        scene.world = bpy.data.worlds.new("W")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.10, 0.12, 0.17, 1.0)
        bg.inputs["Strength"].default_value = 0.7

    # Crisp 3-point studio light
    for name, loc, energy, col in [
        ("Key", (2.0, -3.0, 3.2), 450, (1.0, 0.96, 0.90)),
        ("Fill", (-2.5, -2.5, 2.0), 180, (0.75, 0.88, 1.0)),
        ("Rim", (0.0, 3.0, 2.6), 320, (0.95, 0.30, 0.45)),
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

    all_hairs = {"Hair_buzz", "Hair_spiky", "Hair_mullet", "Hair_braids", "Hair_topknot", "Hair_mohawk", "Hair_dreads", "Hair_afro_fade"}
    all_outfits = {"Mesh_Hoodie", "Mesh_Rashguard", "Mesh_MuayGear", "Mesh_SamboJacket"}

    def configure(hair, outfit, beard, headband, morphs, tattoo_name, anat_name):
        for obj in bpy.data.objects:
            if obj.type != "MESH":
                continue
            hide = False
            if obj.name in all_hairs and obj.name != hair:
                hide = True
            if obj.name in all_outfits and obj.name != outfit:
                hide = True
            if obj.name == "Mesh_Beard" and not beard:
                hide = True
            if obj.name == "Mesh_Headband" and not headband:
                hide = True
            obj.hide_render = hide
            obj.hide_viewport = hide
            if obj.data.shape_keys:
                kbs = obj.data.shape_keys.key_blocks
                for k, val in zip(("Muscle", "Fat", "Lean"), morphs):
                    if k in kbs:
                        kbs[k].value = val
        tf = os.path.join(TATTOO_DIR, f"{tattoo_name}.png") if tattoo_name else None
        af = os.path.join(ANAT_DIR, f"{anat_name}.png") if anat_name else None
        apply_skin_composite((0.80, 0.56, 0.42, 1.0), tf, af)

    # 8 Showcase Tiles (4x2) verifying Tattoos (Front, Sleeve, Back), Muscle/Fat/Lean Anatomy, New Hairs & New Outfits!
    shots = [
        ("01_chest_script_muscle", (0.0, -2.15, 1.24), (0.0, 0.0, 1.22), "Hair_topknot", None, True, True, (0.95, 0.0, 0.0), "chest_script", "anatomy_muscle"),
        ("02_full_sleeve_lean", (1.25, -2.10, 1.24), (0.0, 0.0, 1.20), "Hair_mohawk", "Mesh_MuayGear", False, False, (0.0, 0.0, 1.0), "full_sleeve", "anatomy_lean"),
        ("03_tribal_back_muscle", (0.0, 2.25, 1.24), (0.0, 0.0, 1.22), "Hair_braids", None, False, True, (0.85, 0.0, 0.0), "tribal_back", "anatomy_muscle"),
        ("04_wolf_fat_heavy", (0.55, -2.35, 1.18), (0.0, 0.0, 1.15), "Hair_dreads", None, True, False, (0.0, 1.0, 0.0), "wolf_chest", "anatomy_fat"),
        ("05_irezumi_torso", (0.45, -2.15, 1.24), (0.0, 0.0, 1.22), "Hair_spiky", None, False, True, (0.60, 0.0, 0.0), "irezumi_torso", "anatomy_muscle"),
        ("06_cyber_ink_afro", (0.45, -2.15, 1.24), (0.0, 0.0, 1.22), "Hair_afro_fade", None, False, False, (0.35, 0.0, 0.40), "cyber_ink", "anatomy_lean"),
        ("07_rashguard_mullet", (0.85, -2.55, 1.15), (0.0, 0.0, 1.10), "Hair_mullet", "Mesh_Rashguard", False, False, (0.45, 0.0, 0.0), None, None),
        ("08_sambo_jacket_beard", (0.85, -2.55, 1.15), (0.0, 0.0, 1.10), "Hair_buzz", "Mesh_SamboJacket", True, False, (0.70, 0.0, 0.0), None, None),
    ]

    tiles = []
    for label, loc, tgt, hair, outfit, beard, hb, morphs, tat, anat in shots:
        configure(hair, outfit, beard, hb, morphs, tat, anat)
        set_cam(cam, loc, tgt, 50.0)
        fp = os.path.join(OUT_DIR, f"tmp_s4_{label}.png")
        scene.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        tiles.append(fp)

    # Stitch 4x2 contact sheet
    cols, rows, tw, th = 4, 2, 420, 520
    sw, sh = cols * tw, rows * th
    sheet = bpy.data.images.new("Sheet04", width=sw, height=sh, alpha=False)
    pixels = [0.06] * (sw * sh * 4)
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
    out_fp = os.path.join(OUT_DIR, "sheet_04_tattoos_hair_outfits.png")
    sheet.filepath_raw = out_fp
    sheet.file_format = "PNG"
    sheet.save()
    print(f"[DFC v5 Preview] Saved {out_fp}")


if __name__ == "__main__":
    render_sheet_04()
