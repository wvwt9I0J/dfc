r"""
DFC v6.0 — Graphic-Novel Comic-Ink Texture Generator (DfovzGjCRTP Style)
========================================================================
Generates 4 high-resolution stylized comic/graphic-novel textures matching
the black_margin_ / BROK street-noir cel-shaded visual style:
  1. face_comic_map.png   (1024x1024 RGBA) - Cylindrical head UV map (u=0.5 front, v=0..1 neck->crown):
     - Shaved-sides & back undercut buzz fade (v > 0.62 outside front hairline)
     - Crisp black comic-ink brow ridges, zygomatic hollow shadows, pen cross-hatching,
       nose bridge contour, philtrum/lips, sternocleidomastoid tendons & inner ear helix/concha lines
  2. body_comic_ink.png   (1024x1024 RGBA) - Canonical 4-Zone UV Atlas ink linework & hatching:
     - Zone 1 Front Torso u=[0.04..0.46], v=[0.52..0.96]
     - Zone 2 Back Torso  u=[0.54..0.96], v=[0.52..0.96]
     - Zone 3 Left Arm    u=[0.04..0.46], v=[0.04..0.46]
     - Zone 4 Right Arm   u=[0.54..0.96], v=[0.04..0.46]
  3. handwrap_comic.png   (512x512 RGB)    - Layered linen hand wraps with dark graphic-novel ink folds
  4. brok_hoodie_comic.png (1024x1024 RGB) - Street-noir obsidian hoodie with ink creases & neon-lime trim
"""

import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(REPO_ROOT, "client", "public", "textures", "comic")
os.makedirs(OUT_DIR, exist_ok=True)


def px(u: float, v: float, size: int) -> tuple[int, int]:
    """Convert UV (0..1, v=0 bottom in Blender) -> PIL pixel (x, y top-down)."""
    return int(round(u * (size - 1))), int(round((1.0 - v) * (size - 1)))


def draw_ink_curve(draw: ImageDraw.ImageDraw, pts_uv: list[tuple[float, float]], size: int, color, width: int):
    pts = [px(u, v, size) for u, v in pts_uv]
    if len(pts) >= 2:
        draw.line(pts, fill=color, width=width, joint="curve")


def add_hatch_zone(draw: ImageDraw.ImageDraw, u0, v0, u1, v1, size, step_px=9, angle_deg=-38.0, color=(18, 16, 24, 150), width=2):
    """Draw parallel graphic-novel pen cross-hatching clipped to a UV rectangle."""
    x0, y1 = px(u0, v0, size)
    x1, y0 = px(u1, v1, size)
    if x1 < x0:
        x0, x1 = x1, x0
    if y1 < y0:
        y0, y1 = y1, y0
    cx = (x0 + x1) * 0.5
    cy = (y0 + y1) * 0.5
    dx_half = (x1 - x0) * 0.5
    dy_half = (y1 - y0) * 0.5
    ang = math.radians(angle_deg)
    ca, sa = math.cos(ang), math.sin(ang)
    span = int(math.hypot(x1 - x0, y1 - y0)) + 20
    for d in range(-span // 2, span // 2, step_px):
        # Line perpendicular to normal at offset d, clipped to ellipse inside box
        p_mid_x = cx - sa * d
        p_mid_y = cy + ca * d
        nx = (p_mid_x - cx) / max(1.0, dx_half)
        ny = (p_mid_y - cy) / max(1.0, dy_half)
        if nx * nx + ny * ny > 0.92:
            continue
        length = math.sqrt(max(0.0, 0.92 - nx * nx - ny * ny)) * min(dx_half, dy_half) * 1.15
        ax = int(p_mid_x - ca * length)
        ay = int(p_mid_y - sa * length)
        bx = int(p_mid_x + ca * length)
        by = int(p_mid_y + sa * length)
        draw.line([(ax, ay), (bx, by)], fill=color, width=width)


def build_face_comic_map(size: int = 1024):
    """
    White/neutral multiply-friendly base (242, 238, 236, 255) so ANY fighter skin tone
    multiplies cleanly with shaved-sides undercut fade, cheekbone cross-hatching, ear ink,
    jaw contour, nose bridge, and SCM neck tendon ink lines!
    Cylindrical Head UV: u = 0.5 + atan2(x, -y) / (2*pi), v = (z - 1.542) / 0.265
    Notes on UV landmarks for 7.9-head skull (z=1.572..1.800):
      - Neck/jaw base: v ~ 0.08..0.22
      - Chin/lips:     v ~ 0.14..0.34, u ~ 0.44..0.56
      - Nose bridge:   v ~ 0.36..0.58, u ~ 0.47..0.53
      - Eyes/brows:    v ~ 0.52..0.63, u ~ 0.39..0.46 (L) & 0.54..0.61 (R)
      - Ears:          v ~ 0.38..0.58, u ~ 0.23..0.29 (R) & 0.71..0.77 (L)
      - Hairline/fade: v > 0.62 at sides/back (u < 0.37 or u > 0.63), v > 0.72 at temples
    """
    yy, xx = np.mgrid[0:size, 0:size]
    u = xx / (size - 1)
    v = 1.0 - (yy / (size - 1))

    # Neutral luminous white-warm canvas so skin_rgba * face_map preserves true skin tone
    img = np.zeros((size, size, 4), dtype=np.float32)
    img[:, :, 0] = 248.0
    img[:, :, 1] = 244.0
    img[:, :, 2] = 242.0
    img[:, :, 3] = 255.0

    # Shaved-sides / back undercut fade (DfovzGjCRTP step_8 & step_10 crisp shaved buzz zone!)
    # Front forehead/face clear cone: |u - 0.5| <= 0.115 stays bare skin up to v=0.80;
    # Sides & back darken above temple line v=0.58..0.90!
    dist_front = np.abs(u - 0.5)
    hairline_v = np.where(
        dist_front < 0.115,
        0.78 + 0.06 * np.cos((dist_front / 0.115) * math.pi * 0.5),
        np.where(
            dist_front < 0.24,
            0.78 - 0.18 * ((dist_front - 0.115) / 0.125),
            0.57 - 0.08 * ((dist_front - 0.24) / 0.26),
        ),
    )
    fade_mask = np.clip((v - hairline_v) / 0.075, 0.0, 1.0)
    # Soft gradient up to thick crown hair (v > 0.74 gets darker undercut base)
    crown_mask = np.clip((v - (hairline_v + 0.055)) / 0.10, 0.0, 1.0)
    # Subtle clipper stipple noise inside fade
    rng = np.random.default_rng(42)
    stipple = rng.uniform(-16.0, 10.0, size=(size, size)).astype(np.float32)
    # Darken R, G, B cleanly into cool charcoal buzz-cut ink tone
    darken = fade_mask * 0.34 + crown_mask * 0.26
    for c, target in enumerate((38.0, 36.0, 44.0)):
        img[:, :, c] = img[:, :, c] * (1.0 - darken) + target * darken + stipple * (fade_mask * 0.35)

    # Subtle warm blood-flush across nose/upper cheek + cool purple-slate under-jaw shadow
    jaw_shade = np.exp(-(((v - 0.15) / 0.09) ** 2)) * np.clip(1.0 - np.abs(u - 0.5) / 0.28, 0.0, 1.0)
    img[:, :, 0] *= 1.0 - 0.18 * jaw_shade
    img[:, :, 1] *= 1.0 - 0.26 * jaw_shade
    img[:, :, 2] *= 1.0 - 0.20 * jaw_shade

    cheek_hollow_l = np.exp(-(((u - 0.38) / 0.045) ** 2 + ((v - 0.36) / 0.07) ** 2))
    cheek_hollow_r = np.exp(-(((u - 0.62) / 0.045) ** 2 + ((v - 0.36) / 0.07) ** 2))
    hollow = np.clip(cheek_hollow_l + cheek_hollow_r, 0.0, 1.0)
    img[:, :, 0] *= 1.0 - 0.16 * hollow
    img[:, :, 1] *= 1.0 - 0.24 * hollow
    img[:, :, 2] *= 1.0 - 0.18 * hollow

    pil = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), mode="RGBA")
    overlay = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    ink_dark = (22, 16, 22, 235)
    ink_mid = (36, 22, 28, 175)
    ink_soft = (48, 28, 34, 125)

    # Pen cross-hatching in cheekbone hollows, temples & under-jaw
    add_hatch_zone(draw, 0.32, 0.27, 0.42, 0.42, size, step_px=8, angle_deg=-42, color=ink_soft, width=2)
    add_hatch_zone(draw, 0.58, 0.27, 0.68, 0.42, size, step_px=8, angle_deg=42, color=ink_soft, width=2)
    add_hatch_zone(draw, 0.35, 0.06, 0.65, 0.19, size, step_px=9, angle_deg=-25, color=ink_mid, width=2)

    for s in (-1.0, 1.0):
        # Furrowed comic brow crease & temporal ridge
        draw_ink_curve(draw, [
            (0.5 + s * 0.014, 0.585),
            (0.5 + s * 0.045, 0.608),
            (0.5 + s * 0.095, 0.602),
            (0.5 + s * 0.128, 0.562),
        ], size, ink_dark, 4)
        # Eye upper lid fold & fierce lower orbital shadow
        draw_ink_curve(draw, [
            (0.5 + s * 0.030, 0.556),
            (0.5 + s * 0.058, 0.566),
            (0.5 + s * 0.088, 0.554),
        ], size, ink_dark, 3)
        draw_ink_curve(draw, [
            (0.5 + s * 0.032, 0.515),
            (0.5 + s * 0.062, 0.510),
            (0.5 + s * 0.092, 0.522),
        ], size, ink_mid, 2)
        # Nose bridge ink contour + nostril crease
        draw_ink_curve(draw, [
            (0.5 + s * 0.012, 0.562),
            (0.5 + s * 0.011, 0.480),
            (0.5 + s * 0.022, 0.415),
            (0.5 + s * 0.010, 0.392),
        ], size, ink_dark, 3)
        # Angular cheekbone & gonial jaw ink silhouette lines (exact DfovzGjCRTP look!)
        draw_ink_curve(draw, [
            (0.5 + s * 0.072, 0.478),
            (0.5 + s * 0.124, 0.455),
            (0.5 + s * 0.148, 0.365),
            (0.5 + s * 0.132, 0.258),
            (0.5 + s * 0.065, 0.190),
            (0.5 + s * 0.018, 0.165),
        ], size, ink_dark, 4)
        # Sharp buccal cheek slash line
        draw_ink_curve(draw, [
            (0.5 + s * 0.062, 0.405),
            (0.5 + s * 0.096, 0.340),
            (0.5 + s * 0.078, 0.272),
        ], size, ink_mid, 3)
        # Ear helix, antihelix & concha comic ink linework (at u ~ 0.25 and 0.75)
        eu = 0.5 + s * 0.245
        draw_ink_curve(draw, [
            (eu - s * 0.012, 0.535),
            (eu + s * 0.018, 0.562),
            (eu + s * 0.028, 0.490),
            (eu + s * 0.015, 0.415),
            (eu - s * 0.008, 0.418),
        ], size, ink_dark, 4)
        draw_ink_curve(draw, [
            (eu - s * 0.002, 0.515),
            (eu + s * 0.014, 0.485),
            (eu + s * 0.004, 0.445),
        ], size, ink_mid, 3)
        # Sternocleidomastoid neck tendon ink lines
        draw_ink_curve(draw, [
            (0.5 + s * 0.165, 0.180),
            (0.5 + s * 0.115, 0.105),
            (0.5 + s * 0.045, 0.025),
        ], size, ink_dark, 4)

    # Central forehead frown lines, lip part & chin cleft
    draw_ink_curve(draw, [(0.491, 0.585), (0.489, 0.628)], size, ink_dark, 3)
    draw_ink_curve(draw, [(0.509, 0.585), (0.511, 0.628)], size, ink_dark, 3)
    draw_ink_curve(draw, [(0.454, 0.295), (0.486, 0.302), (0.500, 0.297), (0.514, 0.302), (0.546, 0.295)], size, ink_dark, 4)
    draw_ink_curve(draw, [(0.474, 0.264), (0.500, 0.258), (0.526, 0.264)], size, ink_mid, 3)

    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=0.5))
    out = Image.alpha_composite(pil, overlay)
    out.save(os.path.join(OUT_DIR, "face_comic_map.png"))


def build_body_comic_ink(size: int = 1024):
    """
    4-Zone Anatomical Ink Linework + Pen Cross-Hatching Atlas (white/neutral base so skin_rgba tints cleanly!):
      Zone 1 (Front Torso):  u=[0.04..0.46], v=[0.52..0.96]  (center u=0.25)
      Zone 2 (Back Torso):   u=[0.54..0.96], v=[0.52..0.96]  (center u=0.75)
      Zone 3 (Left Arm):     u=[0.04..0.46], v=[0.04..0.46]
      Zone 4 (Right Arm):    u=[0.54..0.96], v=[0.04..0.46]
    """
    base = Image.new("RGBA", (size, size), (250, 248, 247, 255))
    overlay = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    ink_dark = (22, 16, 22, 220)
    ink_mid = (34, 22, 28, 155)
    ink_soft = (45, 28, 34, 110)

    # --- Zone 1: Front Torso (u=0.04..0.46, v=0.52..0.96, center=0.25) ---
    cu = 0.25
    # Sternum cleft & linea alba
    draw_ink_curve(draw, [(cu, 0.90), (cu, 0.78)], size, ink_dark, 4)
    draw_ink_curve(draw, [(cu, 0.78), (cu, 0.60)], size, ink_mid, 3)
    for s in (-1.0, 1.0):
        # Clavicles + traps V-shadow
        draw_ink_curve(draw, [(cu + s * 0.015, 0.91), (cu + s * 0.085, 0.895), (cu + s * 0.165, 0.885)], size, ink_dark, 4)
        # Angular Pectoralis lower edge & outer flare
        draw_ink_curve(draw, [
            (cu + s * 0.014, 0.805),
            (cu + s * 0.078, 0.798),
            (cu + s * 0.138, 0.818),
            (cu + s * 0.155, 0.862),
        ], size, ink_dark, 4)
        # Serratus anterior ribs (3 diagonal strokes)
        for k in range(3):
            vy = 0.765 - k * 0.028
            draw_ink_curve(draw, [
                (cu + s * 0.118, vy),
                (cu + s * 0.158, vy + 0.016),
            ], size, ink_mid, 3)
        # 6-pack rectus outline & transverse bands
        draw_ink_curve(draw, [
            (cu + s * 0.052, 0.782),
            (cu + s * 0.056, 0.695),
            (cu + s * 0.042, 0.610),
        ], size, ink_mid, 3)
        for vy in (0.745, 0.700, 0.655):
            draw_ink_curve(draw, [(cu + s * 0.008, vy), (cu + s * 0.048, vy + 0.008)], size, ink_mid, 3)
        # Iliac V-line obliques
        draw_ink_curve(draw, [
            (cu + s * 0.125, 0.635),
            (cu + s * 0.082, 0.585),
            (cu + s * 0.042, 0.545),
        ], size, ink_dark, 4)

    add_hatch_zone(draw, 0.09, 0.72, 0.17, 0.80, size, step_px=8, angle_deg=-35, color=ink_soft, width=2)
    add_hatch_zone(draw, 0.33, 0.72, 0.41, 0.80, size, step_px=8, angle_deg=35, color=ink_soft, width=2)

    # --- Zone 2: Back Torso (u=0.54..0.96, v=0.52..0.96, center=0.75) ---
    bu = 0.75
    draw_ink_curve(draw, [(bu, 0.92), (bu, 0.58)], size, ink_dark, 4)
    for s in (-1.0, 1.0):
        # Scapular ridges & rear deltoid separation
        draw_ink_curve(draw, [
            (bu + s * 0.032, 0.89),
            (bu + s * 0.115, 0.865),
            (bu + s * 0.155, 0.795),
        ], size, ink_dark, 4)
        # Lat sweep & lower erector spinae
        draw_ink_curve(draw, [
            (bu + s * 0.165, 0.785),
            (bu + s * 0.120, 0.695),
            (bu + s * 0.055, 0.610),
        ], size, ink_mid, 3)
        draw_ink_curve(draw, [
            (bu + s * 0.032, 0.72),
            (bu + s * 0.034, 0.59),
        ], size, ink_mid, 3)
    add_hatch_zone(draw, 0.61, 0.68, 0.70, 0.80, size, step_px=8, angle_deg=-40, color=ink_soft, width=2)
    add_hatch_zone(draw, 0.80, 0.68, 0.89, 0.80, size, step_px=8, angle_deg=40, color=ink_soft, width=2)

    # --- Zones 3 & 4: Arms (u=0.04..0.46 and 0.54..0.96, v=0.04..0.46) ---
    for u_start in (0.04, 0.54):
        u_end = u_start + 0.42
        # Deltoid teardrop seam
        draw_ink_curve(draw, [
            (u_start + 0.095, 0.37),
            (u_start + 0.135, 0.25),
            (u_start + 0.095, 0.12),
        ], size, ink_dark, 4)
        # Bicep / Tricep longitudinal separation & brachioradialis forearm ridge
        draw_ink_curve(draw, [
            (u_start + 0.135, 0.25),
            (u_start + 0.245, 0.25),
            (u_start + 0.375, 0.24),
        ], size, ink_mid, 3)
        draw_ink_curve(draw, [
            (u_start + 0.215, 0.35),
            (u_start + 0.235, 0.25),
            (u_start + 0.220, 0.14),
        ], size, ink_mid, 3)
        add_hatch_zone(draw, u_start + 0.14, 0.10, u_end - 0.08, 0.20, size, step_px=8, angle_deg=-35, color=ink_soft, width=2)

    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=0.5))
    out = Image.alpha_composite(base, overlay)
    out.save(os.path.join(OUT_DIR, "body_comic_ink.png"))


def build_handwrap_comic(size: int = 512):
    """Crisp off-white cloth bandages criss-crossed with dark graphic-novel ink folds."""
    img = Image.new("RGB", (size, size), (235, 229, 220))
    draw = ImageDraw.Draw(img)

    # Diagonal wrapped strips & grime shading
    for y_off in range(-size, size * 2, 46):
        pts = [(0, y_off), (size, y_off - 165), (size, y_off - 130), (0, y_off + 35)]
        draw.polygon(pts, fill=(242, 238, 232))
        # Ink fold shadow along strip seam
        draw.line([(0, y_off + 34), (size, y_off - 131)], fill=(42, 36, 40), width=4)
        draw.line([(0, y_off + 38), (size, y_off - 127)], fill=(178, 168, 158), width=5)

    for y_off in range(-size, size * 2, 84):
        draw.line([(0, y_off - 60), (size, y_off + 115)], fill=(52, 44, 48), width=3)

    # Subtle diagonal ink cross-hatching for comic texture
    for x in range(0, size, 16):
        draw.line([(x, 0), (x - 80, size)], fill=(208, 198, 190), width=1)

    img.save(os.path.join(OUT_DIR, "handwrap_comic.png"))


def build_brok_hoodie_comic(size: int = 1024):
    """Dark street-noir charcoal hoodie texture with neon-lime/cyan racing bands & crisp ink creases."""
    img = Image.new("RGB", (size, size), (22, 25, 34))
    draw = ImageDraw.Draw(img)

    # Fabric fold shading stripes
    for k in range(18):
        x0 = 90 + k * 48
        draw.line([(x0, 120), (x0 + 25, 860)], fill=(14, 16, 22), width=4)
        draw.line([(x0 + 6, 120), (x0 + 31, 860)], fill=(34, 38, 52), width=2)

    # Horizontal seam creases & diagonal comic hatch
    for y in range(180, 900, 110):
        draw.line([(60, y), (964, y + 36)], fill=(12, 14, 20), width=4)

    img.save(os.path.join(OUT_DIR, "brok_hoodie_comic.png"))


if __name__ == "__main__":
    build_face_comic_map()
    build_body_comic_ink()
    build_handwrap_comic()
    build_brok_hoodie_comic()
    print("DFC v6.0 DfovzGjCRTP comic textures generated in:", OUT_DIR)
