r"""
DFC v6.0 — Reusable Blender EEVEE DfovzGjCRTP Graphic-Novel Cel & Ink Shader
===========================================================================
Transforms Blender EEVEE materials into authentic street-noir graphic-novel
cel shading inspired by DfovzGjCRTP (black_margin_ / BROK):
  - Sharp 3-band ShaderToRGB stepped cel ramp (deep crimson-indigo shadow ->
    warm terracotta midtone -> crisp highlight)
  - Procedural diagonal pen cross-hatching driven by shadow luminance
  - Layer Weight Fresnel electric neon rim lighting (cyan / crimson / neon lime)
  - Multi-layer compositing of face_comic_map.png (fade + cheekbones + ink contours),
    body_comic_ink.png (torse/arm anatomy ink), Photoshop 4-zone tattoos, and handwraps
  - Toggleable inverted-hull Mat_InkOutline Solidify outline modifier for Blender renders
    (never baked into runtime Three.js/Unity GLB/FBX!)
"""

import os
import bpy

V4_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(V4_DIR))
COMIC_DIR = os.path.join(REPO_ROOT, "client", "public", "textures", "comic")
TATTOO_DIR = os.path.join(REPO_ROOT, "client", "public", "textures", "tattoos")
ANAT_DIR = os.path.join(REPO_ROOT, "client", "public", "textures", "anatomy")


def _load_img(path: str, colorspace: str = "sRGB"):
    if not path or not os.path.exists(path):
        return None
    img = bpy.data.images.load(path, check_existing=True)
    try:
        img.colorspace_settings.name = colorspace
    except Exception:
        pass
    return img


def _build_comic_cel_tree(
    mat: bpy.types.Material,
    base_rgba: tuple,
    rim_rgb: tuple = (0.12, 0.90, 0.98),
    rim_strength: float = 0.65,
    hatch_strength: float = 0.34,
    ink_map_path: str = None,
    anat_file: str = None,
    tattoo_file: str = None,
    metallic: float = 0.0,
    unlit_emission: float = 0.0,
):
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")

    if unlit_emission > 0.0:
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = base_rgba
        em.inputs["Strength"].default_value = unlit_emission
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
        mat.diffuse_color = base_rgba
        return

    # Base color composite chain
    rgb = nt.nodes.new("ShaderNodeRGB")
    rgb.outputs["Color"].default_value = base_rgba
    cur_col = rgb.outputs["Color"]

    if ink_map_path:
        img_ink = _load_img(ink_map_path, "sRGB")
        if img_ink:
            tex_ink = nt.nodes.new("ShaderNodeTexImage")
            tex_ink.image = img_ink
            tex_ink.extension = "EXTEND"
            mix_i = nt.nodes.new("ShaderNodeMix")
            mix_i.data_type = "RGBA"
            mix_i.blend_type = "MULTIPLY"
            mix_i.inputs["Factor"].default_value = 0.92
            nt.links.new(cur_col, mix_i.inputs[6])
            nt.links.new(tex_ink.outputs["Color"], mix_i.inputs[7])
            cur_col = mix_i.outputs[2]

    if anat_file and os.path.exists(anat_file):
        img_a = _load_img(anat_file, "sRGB")
        if img_a:
            tex_a = nt.nodes.new("ShaderNodeTexImage")
            tex_a.image = img_a
            mix_a = nt.nodes.new("ShaderNodeMix")
            mix_a.data_type = "RGBA"
            mix_a.blend_type = "OVERLAY"
            mix_a.inputs["Factor"].default_value = 0.56
            nt.links.new(cur_col, mix_a.inputs[6])
            nt.links.new(tex_a.outputs["Color"], mix_a.inputs[7])
            cur_col = mix_a.outputs[2]

    if tattoo_file and os.path.exists(tattoo_file):
        img_t = _load_img(tattoo_file, "sRGB")
        if img_t:
            tex_t = nt.nodes.new("ShaderNodeTexImage")
            tex_t.image = img_t
            mix_t = nt.nodes.new("ShaderNodeMix")
            mix_t.data_type = "RGBA"
            mix_t.blend_type = "MIX"
            nt.links.new(tex_t.outputs["Alpha"], mix_t.inputs["Factor"])
            nt.links.new(cur_col, mix_t.inputs[6])
            nt.links.new(tex_t.outputs["Color"], mix_t.inputs[7])
            cur_col = mix_t.outputs[2]

    # Diffuse receiver -> ShaderToRGB for crisp graphic-novel stepped shading!
    diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
    diff.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    diff.inputs["Roughness"].default_value = 0.85

    s2rgb = nt.nodes.new("ShaderNodeShaderToRGB")
    nt.links.new(diff.outputs["BSDF"], s2rgb.inputs["Shader"])

    bw = nt.nodes.new("ShaderNodeRGBToBW")
    nt.links.new(s2rgb.outputs["Color"], bw.inputs["Color"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "LINEAR"
    elems = ramp.color_ramp.elements
    elems[0].position = 0.08
    elems[0].color = (0.36, 0.22, 0.28, 1.0)  # Deep crimson-indigo comic shadow
    elems[1].position = 0.56
    elems[1].color = (1.02, 0.98, 0.94, 1.0)  # Warm key highlight
    mid = ramp.color_ramp.elements.new(0.24)
    mid.color = (0.80, 0.68, 0.64, 1.0)       # Graphic-novel midtone step
    nt.links.new(bw.outputs["Val"], ramp.inputs["Fac"])

    # Multiply base color * cel lighting band
    lit_mul = nt.nodes.new("ShaderNodeMix")
    lit_mul.data_type = "RGBA"
    lit_mul.blend_type = "MULTIPLY"
    lit_mul.inputs["Factor"].default_value = 1.0
    nt.links.new(cur_col, lit_mul.inputs[6])
    nt.links.new(ramp.outputs["Color"], lit_mul.inputs[7])
    final_col = lit_mul.outputs[2]

    # Keep crisp hand-drawn ink hatching from face_comic_map / body_comic_ink without diagonal zebra stripes!
    if False and hatch_strength > 0.01:
        tex_coord = nt.nodes.new("ShaderNodeTexCoord")
        wave = nt.nodes.new("ShaderNodeTexWave")
        wave.wave_type = "BANDS"
        wave.bands_direction = "DIAGONAL"
        wave.inputs["Scale"].default_value = 34.0
        wave.inputs["Distortion"].default_value = 1.6
        nt.links.new(tex_coord.outputs["Object"], wave.inputs["Vector"])

        hatch_ramp = nt.nodes.new("ShaderNodeValToRGB")
        hatch_ramp.color_ramp.elements[0].position = 0.36
        hatch_ramp.color_ramp.elements[0].color = (0.18, 0.12, 0.18, 1.0)
        hatch_ramp.color_ramp.elements[1].position = 0.50
        hatch_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
        nt.links.new(wave.outputs["Fac"], hatch_ramp.inputs["Fac"])

        # Mask hatching to dark shadows (bw < 0.28)
        sh_mask = nt.nodes.new("ShaderNodeMapRange")
        sh_mask.clamp = True
        sh_mask.inputs["From Min"].default_value = 0.16
        sh_mask.inputs["From Max"].default_value = 0.34
        sh_mask.inputs["To Min"].default_value = hatch_strength
        sh_mask.inputs["To Max"].default_value = 0.0
        nt.links.new(bw.outputs["Val"], sh_mask.inputs["Value"])

        mix_h = nt.nodes.new("ShaderNodeMix")
        mix_h.data_type = "RGBA"
        mix_h.blend_type = "MULTIPLY"
        nt.links.new(sh_mask.outputs["Result"], mix_h.inputs["Factor"])
        nt.links.new(final_col, mix_h.inputs[6])
        nt.links.new(hatch_ramp.outputs["Color"], mix_h.inputs[7])
        final_col = mix_h.outputs[2]

    # Punchy Fresnel neon rim highlight (DfovzGjCRTP cyan/crimson silhouette edge!)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.34

    rim_ramp = nt.nodes.new("ShaderNodeValToRGB")
    rim_ramp.color_ramp.elements[0].position = 0.62
    rim_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    rim_ramp.color_ramp.elements[1].position = 0.78
    rim_ramp.color_ramp.elements[1].color = (rim_rgb[0] * rim_strength, rim_rgb[1] * rim_strength, rim_rgb[2] * rim_strength, 1.0)
    nt.links.new(lw.outputs["Facing"], rim_ramp.inputs["Fac"])

    mix_rim = nt.nodes.new("ShaderNodeMix")
    mix_rim.data_type = "RGBA"
    mix_rim.blend_type = "ADD"
    mix_rim.inputs["Factor"].default_value = 1.0
    nt.links.new(final_col, mix_rim.inputs[6])
    nt.links.new(rim_ramp.outputs["Color"], mix_rim.inputs[7])

    em_out = nt.nodes.new("ShaderNodeEmission")
    em_out.inputs["Strength"].default_value = 1.0
    nt.links.new(mix_rim.outputs[2], em_out.inputs["Color"])
    nt.links.new(em_out.outputs["Emission"], out.inputs["Surface"])

    mat.diffuse_color = base_rgba


def apply_dfc_comic_eevee_materials(
    skin_rgba=(0.76, 0.51, 0.37, 1.0),
    tattoo_file=None,
    anat_file=None,
    rim_rgb=(0.14, 0.92, 0.98),
    shorts_primary=(0.08, 0.09, 0.14, 1.0),
    shorts_accent=(0.88, 0.14, 0.24, 1.0),
    hoodie_mode: bool = False,
):
    face_map = os.path.join(COMIC_DIR, "face_comic_map.png")
    body_map = os.path.join(COMIC_DIR, "body_comic_ink.png")
    wrap_map = os.path.join(COMIC_DIR, "handwrap_comic.png")
    hoodie_map = os.path.join(COMIC_DIR, "brok_hoodie_comic.png")

    if "Mat_Skin" in bpy.data.materials:
        _build_comic_cel_tree(
            bpy.data.materials["Mat_Skin"],
            skin_rgba,
            rim_rgb=rim_rgb,
            rim_strength=0.62,
            hatch_strength=0.38,
            ink_map_path=body_map,
            anat_file=anat_file,
            tattoo_file=tattoo_file,
        )

    if "Mat_HeadSkin" in bpy.data.materials:
        _build_comic_cel_tree(
            bpy.data.materials["Mat_HeadSkin"],
            skin_rgba,
            rim_rgb=rim_rgb,
            rim_strength=0.72,
            hatch_strength=0.30,
            ink_map_path=face_map,
        )

    if "Mat_ShortsPrimary" in bpy.data.materials:
        _build_comic_cel_tree(
            bpy.data.materials["Mat_ShortsPrimary"],
            shorts_primary,
            rim_rgb=rim_rgb,
            rim_strength=0.52,
            hatch_strength=0.25,
        )

    if "Mat_ShortsAccent" in bpy.data.materials:
        _build_comic_cel_tree(
            bpy.data.materials["Mat_ShortsAccent"],
            shorts_accent,
            rim_rgb=rim_rgb,
            rim_strength=0.55,
            hatch_strength=0.20,
        )

    if "Mat_Wrap" in bpy.data.materials:
        _build_comic_cel_tree(
            bpy.data.materials["Mat_Wrap"],
            (0.95, 0.93, 0.89, 1.0),
            rim_rgb=rim_rgb,
            rim_strength=0.45,
            hatch_strength=0.32,
            ink_map_path=wrap_map,
        )

    if "Mat_Hair" in bpy.data.materials:
        _build_comic_cel_tree(
            bpy.data.materials["Mat_Hair"],
            (0.06, 0.06, 0.09, 1.0),
            rim_rgb=rim_rgb,
            rim_strength=0.68,
            hatch_strength=0.10,
        )

    if "Mat_Headband" in bpy.data.materials:
        _build_comic_cel_tree(
            bpy.data.materials["Mat_Headband"],
            (0.90, 0.11, 0.19, 1.0),
            rim_rgb=rim_rgb,
            rim_strength=0.45,
            hatch_strength=0.18,
        )

    if "Mat_Glove" in bpy.data.materials:
        _build_comic_cel_tree(
            bpy.data.materials["Mat_Glove"],
            (0.11, 0.12, 0.16, 1.0),
            rim_rgb=rim_rgb,
            rim_strength=0.58,
            hatch_strength=0.22,
        )

    if "Mat_Hoodie" in bpy.data.materials:
        _build_comic_cel_tree(
            bpy.data.materials["Mat_Hoodie"],
            (0.16, 0.18, 0.24, 1.0),
            rim_rgb=(0.24, 0.98, 0.36) if hoodie_mode else rim_rgb,
            rim_strength=0.55,
            hatch_strength=0.0,
            ink_map_path=hoodie_map,
        )

    if "Mat_HoodieTrim" in bpy.data.materials:
        _build_comic_cel_tree(
            bpy.data.materials["Mat_HoodieTrim"],
            (0.22, 0.96, 0.30, 1.0) if hoodie_mode else (0.10, 0.86, 0.96, 1.0),
            unlit_emission=1.20,
        )


def get_or_create_ink_outline_material(color=(0.015, 0.012, 0.022, 1.0)) -> bpy.types.Material:
    mat = bpy.data.materials.get("Mat_InkOutline")
    if mat is None:
        mat = bpy.data.materials.new("Mat_InkOutline")
    mat.use_nodes = True
    mat.use_backface_culling = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = color
    em.inputs["Strength"].default_value = 1.0
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    mat.diffuse_color = color
    return mat


def add_inverted_hull_ink_outlines(objects, thickness: float = 0.0026):
    """Adds clean DfovzGjCRTP black inverted-hull Solidify outlines for EEVEE renders ONLY."""
    outline_mat = get_or_create_ink_outline_material()
    for obj in objects:
        if obj is None or obj.type != "MESH" or obj.name == "Mesh_Eyes":
            continue
        if outline_mat.name not in [m.name for m in obj.data.materials if m]:
            obj.data.materials.append(outline_mat)
        slot_offset = max(1, len(obj.data.materials) - 1)
        mod = obj.modifiers.get("InkOutline")
        if mod is None:
            mod = obj.modifiers.new("InkOutline", type="SOLIDIFY")
        mod.thickness = -thickness
        mod.offset = 1.0
        mod.use_rim = False
        mod.use_flip_normals = True
        mod.material_offset = slot_offset
        mod.material_offset_rim = slot_offset
