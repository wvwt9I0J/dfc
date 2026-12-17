r"""
DFC v5.0 — 2048x2048 Tattoo Artwork Suite & Anatomical Body Detail Maps
=======================================================================
Aligned 1:1 with Blender v5.0 Mesh_Body 4-Zone Anatomical UV Atlas:
  - Zone 1 (Front Torso):  x=[82..942],   y=[82..983]   (Center Chest x=512, Pecs y=330, Abs y=500..690)
  - Zone 2 (Back Torso):   x=[1106..1966], y=[82..983]  (Center Spine x=1536, Traps y=210, Lats y=460)
  - Zone 3 (Left Sleeve):  x=[82..942],   y=[1106..1966] (Shoulder x=82 -> Wrist x=942)
  - Zone 4 (Right Sleeve): x=[1106..1966], y=[1106..1966] (Shoulder x=1106 -> Wrist x=1966)
  - Neutral Skin Corner:   (1024, 30) -> ALWAYS clean untattooed neutral!

Outputs:
  - client/public/textures/tattoos/*.png  (7 vivid RGBA tattoo sheets, 1024x1024 crisp anti-aliased from 2048x2048!)
  - client/public/textures/anatomy/*.png  (3 GPU-blended Muscle/Fat/Lean comic ink & highlight maps!)
  - unity-project/Assets/Textures/        (mirrored copies for Unity 6 URP shader!)
"""

import math
import os
import shutil
from PIL import Image, ImageDraw, ImageFilter, ImageFont

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TATTOO_OUT = os.path.join(REPO_ROOT, "client", "public", "textures", "tattoos")
ANATOMY_OUT = os.path.join(REPO_ROOT, "client", "public", "textures", "anatomy")
UNITY_TEX_OUT = os.path.join(REPO_ROOT, "unity-project", "Assets", "Textures")

for d in (TATTOO_OUT, ANATOMY_OUT, os.path.join(UNITY_TEX_OUT, "Tattoos"), os.path.join(UNITY_TEX_OUT, "Anatomy")):
    os.makedirs(d, exist_ok=True)

SIZE = 2048
EXPORT_SIZE = 1024  # Downsampled 2x Lanczos from 2048 -> razor-sharp anti-aliased ink, fast GPU VRAM!

INK = (14, 18, 26, 232)
INK_SOFT = (24, 30, 42, 175)
INK_RED = (188, 18, 38, 228)
INK_GOLD = (214, 154, 24, 215)
INK_CYAN = (12, 165, 198, 220)


def load_bold_font(px_size: int):
    candidates = [
        r"C:\Windows\Fonts\impact.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\georgiaz.ttf",
        r"C:\Windows\Fonts\segoeuib.ttf",
    ]
    for fp in candidates:
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, px_size)
            except OSError:
                pass
    return ImageFont.load_default()


def save_tex(img: Image.Image, dst_dir: str, unity_sub: str, filename: str):
    out_img = img.resize((EXPORT_SIZE, EXPORT_SIZE), Image.Resampling.LANCZOS)
    p1 = os.path.join(dst_dir, filename)
    out_img.save(p1, "PNG", optimize=True)
    shutil.copy2(p1, os.path.join(UNITY_TEX_OUT, unity_sub, filename))
    print(f"[DFC v5 Art] Saved {filename} ({os.path.getsize(p1) // 1024} KB)")


def draw_symmetric_poly(draw, cx, pts, fill=None, outline=None, width=8):
    """Draws a polygon and its exact horizontal mirror across cx."""
    p_l = [(cx + dx, y) for dx, y in pts]
    p_r = [(cx - dx, y) for dx, y in pts]
    if fill:
        draw.polygon(p_l, fill=fill)
        draw.polygon(p_r, fill=fill)
    if outline:
        draw.line(p_l + [p_l[0]], fill=outline, width=width, joint="curve")
        draw.line(p_r + [p_r[0]], fill=outline, width=width, joint="curve")


def draw_sleeve_irezumi_block(draw, x0, x1, y0, y1, color_accent=INK_RED):
    """Draws intricate Japanese wind-bars, waves, dragon scales & floral medallions across an arm sleeve."""
    w = x1 - x0
    h = y1 - y0
    # Bold black wind-bar bands wrapping the arm
    for frac in (0.08, 0.34, 0.62, 0.86):
        bx = x0 + int(w * frac)
        draw.rectangle([bx - 16, y0 + 25, bx + 16, y1 - 25], fill=INK)
        draw.line([(bx - 28, y0 + 25), (bx - 28, y1 - 25)], fill=INK, width=7)
        draw.line([(bx + 28, y0 + 25), (bx + 28, y1 - 25)], fill=INK, width=7)

    # Dragon scale lattice between shoulder and elbow
    scale_r = 34
    for row in range(int(h // (scale_r * 1.1))):
        sy = y0 + 40 + int(row * scale_r * 1.1)
        if sy > y1 - 50:
            break
        for col in range(10):
            sx = x0 + 60 + col * 84 + (42 if row % 2 else 0)
            if sx > x1 - 55:
                continue
            draw.arc([sx - scale_r, sy - scale_r, sx + scale_r, sy + scale_r], 15, 165, fill=INK, width=10)
            draw.arc([sx - scale_r + 12, sy - scale_r + 10, sx + scale_r - 12, sy + scale_r - 10], 25, 155, fill=INK_SOFT, width=5)

    # Bold swirling Japanese peonies / medallions in crimson accent!
    for mx_f, my_f, rad in ((0.24, 0.45, 76), (0.56, 0.56, 68), (0.78, 0.42, 58)):
        cx = x0 + int(w * mx_f)
        cy = y0 + int(h * my_f)
        for p in range(8):
            ang = p * (math.pi / 4.0)
            px = cx + int(math.cos(ang) * rad * 0.52)
            py = cy + int(math.sin(ang) * rad * 0.52)
            draw.ellipse([px - rad * 0.44, py - rad * 0.44, px + rad * 0.44, py + rad * 0.44], fill=color_accent, outline=INK, width=7)
        draw.ellipse([cx - 24, cy - 24, cx + 24, cy + 24], fill=INK_GOLD, outline=INK, width=6)


# ===========================================================================
# 1. SEVEN VIVID HIGH-CONTRAST TATTOO DESIGNS
# ===========================================================================
def build_tattoos():
    # --- TATTOO 1: chest_script (Gothic MMA Chest Banner + Spread Wings + Sternum Dagger + Rib Script) ---
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = 512
    # Bold arched Gothic lettering right across upper pecs!
    f_big = load_bold_font(84)
    f_med = load_bold_font(54)
    d.text((cx, 250), "IRON CORNER", fill=INK, font=f_big, anchor="mm")
    d.line([(215, 305), (809, 305)], fill=INK, width=14)
    d.line([(265, 324), (759, 324)], fill=INK_RED, width=7)
    # Symmetrical spread fighting-eagle feathers under banner across pecs
    for i in range(6):
        dx = 65 + i * 44
        y_top = 335 + i * 10
        pts = [(dx, y_top), (dx + 40, y_top + 14), (dx + 22, y_top + 78), (dx - 10, y_top + 48)]
        draw_symmetric_poly(d, cx, pts, fill=INK, outline=INK, width=4)
    # Sternum dagger & geometric diamond right down center chest & upper abs!
    d.polygon([(cx, 330), (cx + 26, 395), (cx + 12, 620), (cx, 665), (cx - 12, 620), (cx - 26, 395)], fill=INK)
    d.polygon([(cx - 56, 405), (cx + 56, 405), (cx + 42, 424), (cx - 42, 424)], fill=INK_RED, outline=INK, width=5)
    # Rib calligraphy vertical script
    d.text((258, 540), "DFC", fill=INK, font=f_med, anchor="mm")
    d.text((766, 540), "MMA", fill=INK, font=f_med, anchor="mm")
    save_tex(img, TATTOO_OUT, "Tattoos", "chest_script.png")

    # --- TATTOO 2: full_sleeve (Japanese Irezumi Dual-Arm Full Sleeves + Sweeping Shoulder Clouds) ---
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    draw_sleeve_irezumi_block(d, 82, 942, 1106, 1966, INK_RED)
    draw_sleeve_irezumi_block(d, 1106, 1966, 1106, 1966, INK_RED)
    # Organic Japanese wind-cloud curls tapering cleanly onto outer shoulder caps (no bullseye dots!)
    for sign in (-1, 1):
        pts = [(265, 200), (355, 210), (385, 315), (315, 345), (275, 275)]
        draw_symmetric_poly(d, 512, pts, fill=INK_SOFT, outline=INK, width=9)
        draw_symmetric_poly(d, 512, [(295, 245), (350, 255), (335, 305)], fill=INK_RED, outline=INK, width=5)
    save_tex(img, TATTOO_OUT, "Tattoos", "full_sleeve.png")

    # --- TATTOO 3: tribal_back (Polynesian / Maori Full Back, Traps & Outer Chest Tribal!) ---
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    bx = 1536  # Back center spine!
    # Massive symmetrical Maori spine & wing tribal
    for i in range(9):
        y = 195 + i * 58
        span = 310 - abs(i - 2.5) * 42
        pts = [
            (18, y),
            (int(span), y - 28),
            (int(span * 0.88), y + 18),
            (int(span * 0.52), y + 8),
            (int(span * 0.42), y + 36),
            (18, y + 26),
        ]
        draw_symmetric_poly(d, bx, pts, fill=INK)
    # Bold center sun-burst mandala between shoulder blades
    d.ellipse([bx - 82, 310, bx + 82, 474], fill=INK)
    d.ellipse([bx - 48, 344, bx + 48, 440], fill=(0, 0, 0, 0), outline=INK_RED, width=12)
    d.ellipse([bx - 22, 370, bx + 22, 414], fill=INK)
    # Also wrap warrior tribal band across upper front pecs & traps so it's visible from Front too!
    for i in range(5):
        y = 225 + i * 38
        span = 290 - i * 28
        pts = [(22, y), (span, y - 16), (span - 24, y + 16), (22, y + 16)]
        draw_symmetric_poly(d, 512, pts, fill=INK)
    save_tex(img, TATTOO_OUT, "Tattoos", "tribal_back.png")

    # --- TATTOO 4: irezumi_torso (Authentic Yakuza Hikae Wave-Cloud Chest + Dragon Back + Full Sleeves!) ---
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = 512
    # Sweeping traditional Hikae curved cloud panels framing the center sternum (organic S-curve, zero boxy rectangles!)
    hikae_half = [
        (45, 215), (295, 195), (360, 285), (320, 415), (240, 470),
        (165, 595), (75, 565), (95, 430), (45, 365)
    ]
    draw_symmetric_poly(d, cx, hikae_half, fill=INK_SOFT, outline=INK, width=12)
    # Sweeping crimson wind flames & lotus blooms flowing diagonally across pecs!
    for dx, dy, rad in ((165, 285, 58), (245, 370, 46), (135, 495, 42)):
        for sx in (-1, 1):
            px = cx + sx * dx
            for p in range(6):
                ang = p * (math.pi / 3.0)
                d.ellipse(
                    [px + math.cos(ang) * rad * 0.48 - rad * 0.42, dy + math.sin(ang) * rad * 0.48 - rad * 0.42,
                     px + math.cos(ang) * rad * 0.48 + rad * 0.42, dy + math.sin(ang) * rad * 0.48 + rad * 0.42],
                    fill=INK_RED, outline=INK, width=6,
                )
            d.ellipse([px - 18, dy - 18, px + 18, dy + 18], fill=INK_GOLD, outline=INK, width=5)
    # Dynamic diagonal Japanese storm wave-lines across chest
    for w_i in range(4):
        wy = 240 + w_i * 70
        draw_symmetric_poly(d, cx, [(60, wy), (185, wy - 22), (305, wy + 18), (285, wy + 34), (175, wy + 2), (65, wy + 20)], fill=INK)

    # Full back dragon coil + crimson flames!
    bx = 1536
    for k in range(18):
        t = k / 17.0
        px = bx + int(math.sin(t * math.pi * 2.5) * 195)
        py = 220 + int(t * 470)
        d.ellipse([px - 62, py - 44, px + 62, py + 44], fill=INK if k % 2 == 0 else INK_RED, outline=INK, width=8)
    # Matching full sleeves
    draw_sleeve_irezumi_block(d, 82, 942, 1106, 1966, INK_RED)
    draw_sleeve_irezumi_block(d, 1106, 1966, 1106, 1966, INK_RED)
    save_tex(img, TATTOO_OUT, "Tattoos", "irezumi_torso.png")

    # --- TATTOO 5: wolf_chest (Fierce Geometric Wolf Head across Chest + Claw Slashes) ---
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = 512
    # Sharp geometric polygon wolf mask spanning chest & upper abs!
    wolf_half = [
        (0, 215), (95, 195), (195, 225), (150, 295), (235, 360),
        (170, 445), (115, 515), (42, 585), (0, 610)
    ]
    draw_symmetric_poly(d, cx, wolf_half, fill=INK, outline=INK, width=10)
    # Glowing crimson geometric wolf eyes & snout facets
    draw_symmetric_poly(d, cx, [(32, 345), (110, 320), (88, 372)], fill=INK_RED)
    draw_symmetric_poly(d, cx, [(16, 405), (95, 440), (35, 505)], fill=(235, 235, 240, 180))
    d.polygon([(cx - 38, 520), (cx + 38, 520), (cx, 565)], fill=INK_RED)
    # Diagonal claw slashes across ribs & back
    for offset in (-50, 0, 50):
        d.line([(1340 + offset, 250), (1680 + offset, 640)], fill=INK, width=22)
        d.line([(1345 + offset, 255), (1675 + offset, 635)], fill=INK_RED, width=8)
    save_tex(img, TATTOO_OUT, "Tattoos", "wolf_chest.png")

    # --- TATTOO 6: cyber_ink (@black_margin_ Spider-Verse Neo-Tribal Kinetic Bolts!) ---
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = 512
    # Sharp angular chrome-black & electric cyan neo-tribal spikes on chest, abs & sleeves!
    bolts = [
        [(20, 225), (275, 200), (345, 255), (190, 275), (260, 330), (40, 310)],
        [(35, 355), (240, 390), (290, 455), (145, 445), (210, 530), (50, 465)],
        [(18, 505), (130, 575), (90, 685), (18, 625)],
    ]
    for b in bolts:
        draw_symmetric_poly(d, cx, b, fill=INK, outline=INK_CYAN, width=6)
    # Spine kinetic circuit on back
    bx = 1536
    d.line([(bx, 185), (bx, 730)], fill=INK, width=28)
    d.line([(bx, 185), (bx, 730)], fill=INK_CYAN, width=8)
    for y in range(230, 700, 75):
        draw_symmetric_poly(d, bx, [(14, y), (180, y - 35), (245, y - 10), (14, y + 18)], fill=INK, outline=INK_CYAN, width=5)
    # Sleeve cyber bands
    for x0, x1 in ((82, 942), (1106, 1966)):
        for k in range(5):
            sx = x0 + 95 + k * 165
            d.polygon([(sx, 1140), (sx + 55, 1140), (sx - 25, 1920), (sx - 80, 1920)], fill=INK, outline=INK_CYAN, width=6)
    save_tex(img, TATTOO_OUT, "Tattoos", "cyber_ink.png")

    # --- TATTOO 7: dagestan_eagle (Caucasus Mountain Eagle + Shield Crest) ---
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = 512
    # Bold heraldic mountain eagle wings spanning pecs & collarbone
    for i in range(7):
        dx = 38 + i * 42
        y = 225 + i * 24
        pts = [(dx, y), (dx + 58, y - 22), (dx + 46, y + 48), (dx - 8, y + 36)]
        draw_symmetric_poly(d, cx, pts, fill=INK, outline=INK_GOLD, width=5)
    # Shield crest at sternum
    d.polygon([(cx - 88, 305), (cx + 88, 305), (cx + 76, 465), (cx, 545), (cx - 76, 465)], fill=INK, outline=INK_GOLD, width=10)
    d.polygon([(cx - 48, 340), (cx + 48, 340), (cx, 490)], fill=INK_RED)
    # Back mountain peak silhouette
    bx = 1536
    d.polygon([(bx - 300, 560), (bx - 120, 260), (bx, 410), (bx + 135, 225), (bx + 300, 560)], fill=INK, outline=INK_GOLD, width=10)
    save_tex(img, TATTOO_OUT, "Tattoos", "dagestan_eagle.png")


# ===========================================================================
# 2. GPU-BLENDED ANATOMICAL BODY DETAIL MAPS (Muscle / Fat / Lean!)
#    Gray 128 = neutral; <128 = comic ink shadow crease; >128 = cel highlight!
# ===========================================================================
def build_anatomy_detail_maps():
    # --- A. ANATOMY_MUSCLE (Bold comic pectoral shelf, 6-pack abs, serratus, veins, lats, traps!) ---
    img = Image.new("L", (SIZE, SIZE), 128)
    d = ImageDraw.Draw(img)
    cx = 512

    # Bright cel muscle highlights (pecs, delts, 6-pack blocks, upper back traps)
    for sx in (-1, 1):
        # Upper pectoral highlights
        d.rounded_rectangle([cx + sx * 155 - 125, 240, cx + sx * 155 + 125, 375], radius=38, fill=166)
        # 6-pack sculpted ab brick highlights
        for ay in (465, 555, 645):
            d.rounded_rectangle([cx + sx * 68 - 52, ay - 30, cx + sx * 68 + 52, ay + 30], radius=22, fill=162)
        # Oblique / V-cut highlights
        d.polygon([(cx + sx * 165, 520), (cx + sx * 235, 555), (cx + sx * 185, 735), (cx + sx * 125, 695)], fill=152)

    # Crisp dark comic anatomical ink lines!
    # Clavicle V-lines
    for sx in (-1, 1):
        d.line([(cx + sx * 22, 205), (cx + sx * 275, 185)], fill=42, width=12)
        # Deep squared-off pectoral underside shelf & outer pec sweep
        d.line([(cx + sx * 18, 398), (cx + sx * 245, 388), (cx + sx * 310, 290)], fill=28, width=18)
        # Serratus anterior rib muscle slashes under lats
        for r_i in range(4):
            ry = 430 + r_i * 44
            d.line([(cx + sx * 175, ry), (cx + sx * 270, ry - 18)], fill=52, width=10)
        # Deep 6-pack horizontal & outer rectus creases
        for ay in (512, 600, 688):
            d.line([(cx + sx * 14, ay), (cx + sx * 128, ay + 8)], fill=38, width=13)
        d.line([(cx + sx * 134, 435), (cx + sx * 124, 710)], fill=40, width=14)
        # Adonis V-cut into shorts waistband
        d.line([(cx + sx * 225, 640), (cx + sx * 105, 765)], fill=46, width=12)

    # Sternum & linea alba center cleavage
    d.line([(cx, 225), (cx, 405)], fill=30, width=16)
    d.line([(cx, 430), (cx, 725)], fill=44, width=12)

    # Back Traps, Scapula wings, Lats & Spine furrow!
    bx = 1536
    d.line([(bx, 180), (bx, 745)], fill=32, width=20)
    for sx in (-1, 1):
        d.rounded_rectangle([bx + sx * 145 - 105, 250, bx + sx * 145 + 105, 445], radius=40, fill=162)
        d.line([(bx + sx * 38, 220), (bx + sx * 240, 325), (bx + sx * 205, 480), (bx + sx * 55, 425)], fill=38, width=15)
        d.line([(bx + sx * 180, 480), (bx + sx * 265, 595), (bx + sx * 140, 720)], fill=46, width=13)

    # Arm deltoid cap separation, bicep groove & vascular ink veins!
    for x0 in (82, 1106):
        # Deltoid horseshoe cap crease
        d.arc([x0 - 40, 1250, x0 + 280, 1820], -75, 75, fill=36, width=16)
        # Bicep / Tricep split line & forearm vascular ridge
        d.line([(x0 + 230, 1520), (x0 + 520, 1540)], fill=48, width=14)
        d.line([(x0 + 360, 1360), (x0 + 620, 1420), (x0 + 790, 1390)], fill=62, width=8)

    img = img.filter(ImageFilter.GaussianBlur(radius=2.2))
    # Keep neutral skin pixel strictly 128!
    ImageDraw.Draw(img).rectangle([980, 0, 1068, 70], fill=128)
    save_tex(img, ANATOMY_OUT, "Anatomy", "anatomy_muscle.png")

    # --- B. ANATOMY_FAT (Heavyweight soft chest fold, round belly crease, love handles — NO 6-pack!) ---
    img = Image.new("L", (SIZE, SIZE), 128)
    d = ImageDraw.Draw(img)
    cx = 512
    # Soft round highlight on upper protruding belly
    d.ellipse([cx - 210, 465, cx + 210, 710], fill=158)
    # Heavy under-chest crease & prominent lower belly roll shadow!
    for sx in (-1, 1):
        d.arc([cx + sx * 130 - 125, 315, cx + sx * 130 + 125, 435], 15, 165, fill=54, width=16)
        # Love handle crease above waistband
        d.line([(cx + sx * 245, 560), (cx + sx * 190, 695)], fill=58, width=16)
    # Deep rounded lower-gut fold right above waistband
    d.arc([cx - 235, 560, cx + 235, 765], 15, 165, fill=40, width=22)
    # Navel dimple
    d.ellipse([cx - 16, 650, cx + 16, 678], fill=46)
    # Back soft lower-back folds
    bx = 1536
    d.line([(bx, 220), (bx, 710)], fill=72, width=16)
    for sx in (-1, 1):
        d.arc([bx + sx * 155 - 120, 560, bx + sx * 155 + 120, 720], 20, 160, fill=58, width=14)

    img = img.filter(ImageFilter.GaussianBlur(radius=4.0))
    ImageDraw.Draw(img).rectangle([980, 0, 1068, 70], fill=128)
    save_tex(img, ANATOMY_OUT, "Anatomy", "anatomy_fat.png")

    # --- C. ANATOMY_LEAN (Shredded cardio-fighter ribs, sharp collarbone, lean abs & wiry sinews!) ---
    img = Image.new("L", (SIZE, SIZE), 128)
    d = ImageDraw.Draw(img)
    cx = 512
    for sx in (-1, 1):
        # Sharp bony collarbone & thin crisp pec edge
        d.line([(cx + sx * 16, 200), (cx + sx * 270, 180)], fill=38, width=14)
        d.line([(cx + sx * 22, 385), (cx + sx * 220, 378)], fill=48, width=11)
        # Visible shredded ribcage / serratus lines!
        for r_i in range(5):
            ry = 415 + r_i * 42
            d.line([(cx + sx * 145, ry), (cx + sx * 255, ry - 15)], fill=42, width=11)
        # Lean cut abdominal grooves & deep hip V-cut
        for ay in (505, 595, 680):
            d.line([(cx + sx * 12, ay), (cx + sx * 112, ay + 6)], fill=48, width=10)
        d.line([(cx + sx * 120, 440), (cx + sx * 108, 725)], fill=44, width=11)
        d.line([(cx + sx * 200, 625), (cx + sx * 92, 765)], fill=36, width=13)
    d.line([(cx, 240), (cx, 725)], fill=52, width=10)
    # Lean back scapula ridges
    bx = 1536
    d.line([(bx, 185), (bx, 740)], fill=44, width=14)
    for sx in (-1, 1):
        d.line([(bx + sx * 42, 235), (bx + sx * 185, 365), (bx + sx * 145, 475)], fill=46, width=12)

    img = img.filter(ImageFilter.GaussianBlur(radius=2.0))
    ImageDraw.Draw(img).rectangle([980, 0, 1068, 70], fill=128)
    save_tex(img, ANATOMY_OUT, "Anatomy", "anatomy_lean.png")


if __name__ == "__main__":
    build_tattoos()
    build_anatomy_detail_maps()
    print("[DFC v5 Art] All 7 Tattoo PNGs and 3 Anatomical Body Maps generated cleanly!")
