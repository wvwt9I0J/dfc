r"""
DFC v6.0 — 6-Step Visual Tutorial Screenshot Generator (Turkish UTF-8 + DfovzGjCRTP 3D Art)
===========================================================================================
Composites the brand-new Blender EEVEE DfovzGjCRTP graphic-novel renders & portraits into
6 crisp 960x540 visual tutorial screens under client/public/guide/step_1.png .. step_6.png:
  step_1.png: Karakter Yaratma (4 İnsan Yüzü, 11 Saç, 7 Photoshop Dövme, Boy-Kilo)
  step_2.png: Kamp Ekonomisi ($ Bütçe, Azalan Verim, Ring Rust & $450 Spor Kliniği)
  step_3.png: Dövüş Sanatı Yetenek Ağacı (6 Disiplin & Apex Sinerji)
  step_4.png: Canlı 3D Oktagon, 80 Klip & Güreş Eforu (Dinlenme / Kas / Yağ Yorgunluğu)
  step_5.png: Koç Stratejisi & EKSTRA EFOR (Rakibe Göre Ölçekleme & Kontra Riski)
  step_6.png: 3 Lig Kariyeri, Erken Meydan Okuma Riski & Online PvP
"""

import os
from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RENDERS_DIR = os.path.join(REPO_ROOT, "blender-pipeline", "v4", "renders")
PORTRAITS_DIR = os.path.join(REPO_ROOT, "client", "public", "portraits")
OUT_DIR = os.path.join(REPO_ROOT, "client", "public", "guide")
os.makedirs(OUT_DIR, exist_ok=True)

W, H = 960, 540


def load_font(size: int, bold: bool = True):
    candidates = (
        [r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf"]
        if bold
        else [r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf"]
    )
    for fp in candidates:
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


FONT_BADGE = load_font(16, True)
FONT_TITLE = load_font(26, True)
FONT_HEAD = load_font(17, True)
FONT_BODY = load_font(14, False)
FONT_CHIP = load_font(13, True)


def draw_panel(draw: ImageDraw.ImageDraw, box, fill, border, shadow_offset=5):
    x0, y0, x1, y1 = box
    draw.rectangle([x0 + shadow_offset, y0 + shadow_offset, x1 + shadow_offset, y1 + shadow_offset], fill=(0, 0, 0, 230))
    draw.rectangle(box, fill=fill, outline=border, width=3)


def paste_cropped_fit(canvas: Image.Image, img_path: str, box: tuple[int, int, int, int], crop_frac=(0.0, 0.0, 1.0, 1.0)):
    if not os.path.exists(img_path):
        return
    im = Image.open(img_path).convert("RGBA")
    iw, ih = im.size
    im = im.crop((int(iw * crop_frac[0]), int(ih * crop_frac[1]), int(iw * crop_frac[2]), int(ih * crop_frac[3])))
    bw = box[2] - box[0]
    bh = box[3] - box[1]
    scale = max(bw / im.width, bh / im.height)
    nw, nh = int(im.width * scale), int(im.height * scale)
    im = im.resize((nw, nh), Image.Resampling.LANCZOS)
    cx = (nw - bw) // 2
    cy = (nh - bh) // 2
    im = im.crop((cx, cy, cx + bw, cy + bh))
    canvas.paste(im, (box[0], box[1]))


def draw_callout(draw: ImageDraw.ImageDraw, x: int, y: int, w: int, num: str, head: str, desc: str, accent):
    draw_panel(draw, (x, y, x + w, y + 84), fill=(15, 18, 28, 255), border=accent, shadow_offset=4)
    draw.rectangle([x, y, x + 36, y + 84], fill=accent)
    draw.text((x + 12, y + 28), num, fill=(6, 8, 12, 255), font=FONT_HEAD)
    draw.text((x + 48, y + 12), head, fill=(248, 250, 252, 255), font=FONT_HEAD)
    # Two-line wrap
    words = desc.split(" ")
    line1, line2 = [], []
    cur = line1
    for wd in words:
        if len(" ".join(cur + [wd])) > 44 and cur is line1:
            cur = line2
        cur.append(wd)
    draw.text((x + 48, y + 40), " ".join(line1), fill=(203, 213, 225, 255), font=FONT_BODY)
    if line2:
        draw.text((x + 48, y + 59), " ".join(line2), fill=(203, 213, 225, 255), font=FONT_BODY)


def render_guide_card(
    filename: str,
    step_badge: str,
    title: str,
    accent: tuple,
    visual_src: str,
    crop_frac: tuple,
    visual_caption: str,
    callouts: list[tuple[str, str, str]],
    extra_portrait: str = None,
):
    img = Image.new("RGBA", (W, H), (8, 10, 16, 255))
    draw = ImageDraw.Draw(img)

    # Diagonal comic speed background lines
    for x in range(-H, W + H, 44):
        draw.line([(x, 0), (x - 160, H)], fill=(18, 22, 34, 255), width=2)

    # Top Header Bar
    draw_panel(draw, (24, 18, W - 24, 92), fill=(13, 16, 26, 255), border=accent, shadow_offset=5)
    bb = draw.textbbox((0, 0), step_badge, font=FONT_BADGE)
    bw_badge = max(250, (bb[2] - bb[0]) + 28)
    draw.rectangle([38, 28, 38 + bw_badge, 54], fill=accent)
    draw.text((50, 31), step_badge, fill=(6, 8, 12, 255), font=FONT_BADGE)
    draw.text((38, 60), title, fill=(248, 250, 252, 255), font=FONT_TITLE)

    # Left Hero 3D Frame (430x380)
    vis_box = (24, 114, 464, 506)
    draw_panel(draw, vis_box, fill=(10, 12, 18, 255), border=(248, 250, 252, 255), shadow_offset=6)
    inner_box = (28, 118, 460, 472)
    paste_cropped_fit(img, visual_src, inner_box, crop_frac)

    if extra_portrait:
        pbox = (340, 128, 450, 238)
        draw_panel(draw, pbox, fill=(10, 12, 18, 255), border=accent, shadow_offset=4)
        paste_cropped_fit(img, extra_portrait, (343, 131, 447, 235))

    draw = ImageDraw.Draw(img)
    draw.rectangle([28, 472, 460, 502], fill=(6, 8, 14, 245))
    draw.text((38, 479), visual_caption, fill=accent, font=FONT_CHIP)

    # Right 3 Callouts
    cy = 122
    for num, head, desc in callouts:
        draw_callout(draw, 492, cy, W - 516, num, head, desc, accent)
        cy += 108

    # Bottom footer hint bar
    draw_panel(draw, (492, 452, W - 24, 506), fill=(18, 22, 34, 255), border=(71, 85, 105, 255), shadow_offset=4)
    draw.text((510, 469), "DFC v6.0 IRON CORNER • Tam Koçluk & 3D Oktagon Rehberi", fill=(148, 163, 184, 255), font=FONT_BODY)

    out_fp = os.path.join(OUT_DIR, filename)
    img.convert("RGB").save(out_fp, "PNG", optimize=True)
    print(f"[Guide] Saved {out_fp}")


def main():
    s6 = os.path.join(RENDERS_DIR, "sheet_06_v6_human_anatomy_shorts_hairs.png")
    s7 = os.path.join(RENDERS_DIR, "sheet_07_v6_cinematic_frames.png")

    render_guide_card(
        "step_1.png",
        "ADIM 1 // DÖVÜŞÇÜ YARATMA",
        "4 İnsan Yüzü, 11 Saç, Dövme & Boy-Kilo Dengesi",
        (255, 42, 74, 255),
        s6,
        (0.0, 0.0, 0.50, 0.50),
        "CANLI 3D: 7.9-Kafa Anatomi + 4-Bölge Dövme + Bandaj",
        [
            ("1", "Boy Seçimi -> Orantılı Kilo & Reach", "Boy arttıkça doğal kilo ve kol uzunluğu artar; kilo-boy oranı sıkletini belirler."),
            ("2", "4 İnsan Yüzü & 11 Saç + Keçi Sakal", "Keskin Elmacık, Ağır Çene, Dar Striker veya Kırık Burunlu Veteran seç."),
            ("3", "7 Photoshop Dövme & 5 Üst Kıyafet", "Dövmeni göğüs, sırt ve kollarda 360° gör; BROK Hoodie veya üstsüz çık."),
        ],
        extra_portrait=os.path.join(PORTRAITS_DIR, "player_hero.png"),
    )

    render_guide_card(
        "step_2.png",
        "ADIM 2 // KAMP EKONOMİSİ",
        "$ Bütçe, Azalan Verim, Paslanma & Yara Kliniği",
        (245, 158, 11, 255),
        os.path.join(PORTRAITS_DIR, "brawler.png"),
        (0.0, 0.0, 1.0, 1.0),
        "KAMP DENGESİ: Aşırı Kas Yavaşlatır • Fazla Dinlenme Paslandırır",
        [
            ("1", "$1.200 Kamp Bütçesi & Azalan Verim", "Arka arkaya maç yapmadan idman basarsan verim %100 -> %70 -> %45 -> %20 düşer!"),
            ("2", "Paslanma (Ring Rust) Uyarısı", "Çok fazla peş peşe dinlenirsen (%0 risk ama pas) 1. Raundda isabet düşer!"),
            ("3", "Maç Yaraları & $450 Spor Kliniği", "Sert maçlar kaş/kaburga/diz yarası açar; ücretsiz dinlen veya klinikle -6 gün hızlan."),
        ],
    )

    render_guide_card(
        "step_3.png",
        "ADIM 3 // YETENEK AĞACI",
        "Çoklu Dövüş Sanatı & Zorlu SP Gelişim Ağı",
        (6, 182, 212, 255),
        os.path.join(PORTRAITS_DIR, "sambo_specialist.png"),
        (0.0, 0.0, 1.0, 1.0),
        "YETENEK AĞACI: Boks + Muay Thai + Güreş + BJJ + Sambo",
        [
            ("1", "6 Disiplini Birleştir", "Tek stille kalma: boks kontrası + Thai diz + Sambo/BJJ kilitlerini bağla."),
            ("2", "Stat & Fizik Kapıları", "Ağır vuruşlar yüksek Kas/Güç ister; akrobatik tekmeler aşırı kaslıyken kilitlenir!"),
            ("3", "Maç & İdman İle SP Kazan", "Her 140 Uzmanlık XP = +1 SP; yan dövüşleri kazanarak erken SP topla."),
        ],
    )

    render_guide_card(
        "step_4.png",
        "ADIM 4 // KAFES FİZİĞİ",
        "80 Klip 3D Oktagon & Güreş Efor Çarpanı",
        (16, 224, 136, 255),
        s7,
        (0.50, 0.50, 1.0, 1.0),
        "İKİLİ GÜREŞ: Clinch, Double-Leg, Hip Throw, Kimura & Kaçış",
        [
            ("1", "Yorgun & Aşırı Kaslı Güreşte Çabuk Düşer", "Dinlenmemiş (<%70) veya aşırı kaslı/yağlı dövüşçü klinç ve yerde x2.65 nefes yakar!"),
            ("2", "Yorgun Duruş & Bacak Hasarı", "Stamina %25 altına inince nefes nefese animasyon (ExhaustedIdle) başlar."),
            ("3", "360° Kamera & 14FPS Spider-Verse", "Üstten çapraz, Kuşbakışı, Yakın veya Arka Dövme açılarına tek tıkla geç."),
        ],
    )

    render_guide_card(
        "step_5.png",
        "ADIM 5 // KOÇ & EKSTRA EFOR",
        "Köşe Taktikleri & Rakibe Göre Ölçekli EKSTRA EFOR",
        (239, 68, 68, 255),
        s7,
        (0.50, 0.0, 1.0, 0.50),
        "CANLI KÖŞE KOMUTASI: Taktik Değiştir + Efor Modu Seç!",
        [
            ("1", "EKSTRA EFOR Güçlü Rakibi Otomatik Yenmez", "Hasar ve isabet artışı rakiple arandaki güç farkına göre ölçeklenir!"),
            ("2", "Çifte Nefes Yakımı & Kontra Riski", "Ekstra Efor 1.85x–2.25x stamina yakar, açık verir; stamina %22 altında otomatik kapanır."),
            ("3", "Raund Arası 60 Sn Müdahale", "Buz & Adrenalin (HP), Derin Oksijen (Stamina) veya Gard Analizi uygula."),
        ],
    )

    render_guide_card(
        "step_6.png",
        "ADIM 6 // 3 LİG & ONLINE",
        "Yan Dövüşler, Kemer / Lig Düşmesi & Online PvP",
        (168, 85, 247, 255),
        os.path.join(PORTRAITS_DIR, "hybrid_champion.png"),
        (0.0, 0.0, 1.0, 1.0),
        "3 ORGANİZASYON + ONLINE: Hazırlıksız Meydan Okuma = Lig Düşmesi!",
        [
            ("1", "3 Zorluk Ligi (SKL -> EFC -> DFC Apex)", "Her ligde 5 Ana Rakip + Şampiyon ve gelişim için Yan Dövüşler bulunur."),
            ("2", "Gelişmeden Dövüşme Riski", "Ana rakiplere hazırlıksız erken meydan okuyup yenilirsen KEMERİN ve LİGİN düşer!"),
            ("3", "Online ELO Arena & Maç Ödülü", "Maç kazandıkça hem $ Bütçe hem ELO puanı kazan, Supabase buluta kaydet."),
        ],
    )


if __name__ == "__main__":
    main()
