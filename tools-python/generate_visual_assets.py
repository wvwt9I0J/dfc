"""
DFC: Dark Fight Championship — Python Procedural PBR & Octagon Texture Generator
Pillow (PIL) + NumPy kullanarak 3D MMA Kafesi (chain-link tel örgü), 3 Lig Oktagon Kanvası,
Muay Thai / Şampiyon Şort Nakışı ve Organik Cilt Mikro-Doku haritalarını üretir.
"""
from __future__ import annotations

import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw


def ensure_out_dir() -> Path:
    root = Path(__file__).resolve().parent.parent
    out = root / "client" / "public" / "textures"
    out.mkdir(parents=True, exist_ok=True)
    return out


def make_chainlink_rgba(out_dir: Path) -> None:
    """Şeffaf elmas gözlü gerçekçi MMA kafes teli dokusu (256x256 RGBA)."""
    size = 256
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    step = 32
    wire_color = (195, 205, 218, 235)
    highlight = (240, 245, 255, 255)

    for offset in range(-size, size * 2, step):
        draw.line([(offset, 0), (offset + size, size)], fill=wire_color, width=4)
        draw.line([(offset + 1, 0), (offset + size + 1, size)], fill=highlight, width=1)
        draw.line([(offset, size), (offset + size, 0)], fill=wire_color, width=4)
        draw.line([(offset + 1, size), (offset + size + 1, 0)], fill=highlight, width=1)

    img.save(out_dir / "cage_chainlink.png")


def make_octagon_canvas(
    out_dir: Path,
    filename: str,
    base_rgb: tuple[int, int, int],
    line_rgb: tuple[int, int, int],
    accent_rgb: tuple[int, int, int],
    tier_code: str,
) -> None:
    """1024x1024 gerçek kanvas kumaş dokulu 8 köşeli MMA oktagon zemin kaplaması."""
    size = 1024
    rng = np.random.default_rng(42 + len(filename))

    # Kumaş dokuması + hafif gren (NumPy)
    noise = rng.normal(0, 7.5, (size, size, 1))
    weave_x = (np.sin(np.arange(size) * 0.9) * 3.0).reshape(1, size, 1)
    weave_y = (np.cos(np.arange(size) * 0.9) * 3.0).reshape(size, 1, 1)

    arr = np.ones((size, size, 3), dtype=np.float32)
    arr[:, :, 0] = base_rgb[0]
    arr[:, :, 1] = base_rgb[1]
    arr[:, :, 2] = base_rgb[2]
    arr = np.clip(arr + noise + weave_x + weave_y, 0, 255).astype(np.uint8)

    img = Image.fromarray(arr, mode="RGB")
    draw = ImageDraw.Draw(img)
    cx, cy = size // 2, size // 2

    # Kırmızı & Mavi Köşe Dilimleri
    draw.polygon([(80, cy - 110), (220, cy - 65), (220, cy + 65), (80, cy + 110)], fill=(155, 28, 28))
    draw.polygon(
        [(size - 80, cy - 110), (size - 220, cy - 65), (size - 220, cy + 65), (size - 80, cy + 110)],
        fill=(26, 62, 148),
    )

    # Dış ve İç Sekizgen Çizgileri
    for radius, width, col in [(450, 10, line_rgb), (330, 6, accent_rgb), (165, 8, line_rgb)]:
        pts = []
        for i in range(8):
            ang = math.radians(22.5 + i * 45)
            pts.append((cx + math.cos(ang) * radius, cy + math.sin(ang) * radius))
        draw.polygon(pts, outline=col, width=width)

    # Merkez DFC / Lig Amblemi (Geometrik Brutalist Monogram)
    draw.ellipse((cx - 118, cy - 118, cx + 118, cy + 118), outline=accent_rgb, width=7)
    draw.ellipse((cx - 96, cy - 96, cx + 96, cy + 96), fill=(10, 10, 14), outline=line_rgb, width=3)

    # Merkez "DFC" / Stilize Sekizgen Yıldız İkonu
    star_pts = []
    for i in range(16):
        r = 68 if i % 2 == 0 else 32
        ang = math.radians(i * (360 / 16))
        star_pts.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r))
    draw.polygon(star_pts, fill=accent_rgb if tier_code != "DFC" else (245, 245, 245))
    draw.ellipse((cx - 22, cy - 22, cx + 22, cy + 22), fill=(10, 10, 14))

    img.save(out_dir / filename)


def make_skin_micro_bump(out_dir: Path) -> None:
    """256x256 organik cilt pürüzlülük / gözenek haritası (plastik görünümü önler)."""
    size = 256
    rng = np.random.default_rng(101)
    fine = rng.normal(128, 14, (size, size))
    arr = np.clip(fine, 80, 180).astype(np.uint8)
    Image.fromarray(arr, mode="L").save(out_dir / "skin_bump.png")


def make_shorts_pattern(out_dir: Path) -> None:
    """512x512 Muay Thai & MMA şort yan nakış / ağ motifi."""
    size = 512
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # @never.seen.red tarzı organik ağ/alev yan nakışı
    cx, cy = size // 2, size // 2
    for r in range(36, 220, 36):
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(255, 255, 255, 190), width=3)
    for i in range(12):
        ang = math.radians(i * 30)
        draw.line(
            [(cx, cy), (cx + math.cos(ang) * 230, cy + math.sin(ang) * 230)],
            fill=(255, 255, 255, 180),
            width=3,
        )
    img.save(out_dir / "shorts_muay_pattern.png")


def main() -> None:
    out_dir = ensure_out_dir()
    make_chainlink_rgba(out_dir)
    make_octagon_canvas(out_dir, "octagon_canvas_1.png", (30, 32, 36), (225, 225, 225), (220, 45, 45), "SKL")
    make_octagon_canvas(out_dir, "octagon_canvas_2.png", (24, 30, 40), (240, 244, 248), (255, 159, 28), "EFC")
    make_octagon_canvas(out_dir, "octagon_canvas_3.png", (12, 12, 15), (250, 250, 250), (234, 179, 8), "DFC")
    make_skin_micro_bump(out_dir)
    make_shorts_pattern(out_dir)
    print(f"GENERATED_TEXTURES_OK={len(list(out_dir.glob('*.png')))}")


if __name__ == "__main__":
    main()
