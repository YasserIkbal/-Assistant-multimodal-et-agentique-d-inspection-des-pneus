"""Génération de schémas SYNTHÉTIQUES (PNG) pour le corpus : marquages, usures, dommages, positions."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 900, 520
BG = (245, 247, 250)
INK = (31, 42, 68)
ACCENT = (15, 123, 138)
WARN = (200, 70, 60)


def _font(size: int):
    try:
        import matplotlib

        ttf = Path(matplotlib.get_data_path()) / "fonts" / "ttf" / "DejaVuSans.ttf"
        return ImageFont.truetype(str(ttf), size)
    except Exception:
        return ImageFont.load_default()


def _sidewall(d: ImageDraw.ImageDraw, family: str):
    cx, cy = 300, 270
    d.ellipse((cx - 210, cy - 210, cx + 210, cy + 210), fill=(40, 40, 46))
    d.ellipse((cx - 110, cy - 110, cx + 110, cy + 110), fill=(150, 150, 160))
    d.ellipse((cx - 40, cy - 40, cx + 40, cy + 40), fill=(90, 90, 100))
    f = _font(20)
    size = "205/55 R16 91V" if family == "A" else "315/80 R22.5 156/150L"
    d.text((cx - 95, cy - 165), size, fill=(235, 235, 235), font=f)
    d.text((cx - 78, cy + 135), "DOT 8B3K 2319", fill=(235, 235, 235), font=f)
    f2 = _font(18)
    d.line((520, 140, 400, 105), fill=ACCENT, width=3)
    d.text((530, 125), "Dimensions, indice de charge,\nsymbole de vitesse", fill=INK, font=f2)
    d.line((520, 400, 420, 405), fill=WARN, width=3)
    d.text((530, 385), "Code DOT : 4 derniers chiffres =\nsemaine + année (2319)", fill=INK, font=f2)


def _wear(d: ImageDraw.ImageDraw, family: str):
    f = _font(18)
    labels = ["Usure centrale", "Usure des deux épaules", "Usure d'un seul côté"]
    for i, lab in enumerate(labels):
        x0 = 40 + i * 290
        d.rectangle((x0, 120, x0 + 250, 360), fill=(55, 55, 62))
        for k in range(4):
            gx = x0 + 20 + k * 58
            d.rectangle((gx, 120, gx + 22, 360), fill=(28, 28, 32))
        if i == 0:
            d.rectangle((x0 + 85, 120, x0 + 165, 360), fill=(125, 125, 130))
        elif i == 1:
            d.rectangle((x0, 120, x0 + 55, 360), fill=(125, 125, 130))
            d.rectangle((x0 + 195, 120, x0 + 250, 360), fill=(125, 125, 130))
        else:
            d.rectangle((x0, 120, x0 + 95, 360), fill=(125, 125, 130))
        d.text((x0 + 10, 380), lab, fill=INK, font=f)
    d.text((40, 450), "Témoins d'usure (TWI) dans les rainures principales", fill=ACCENT, font=f)


def _damage(d: ImageDraw.ImageDraw, family: str):
    f = _font(18)
    for i, lab in enumerate(["Craquelures", "Fissure profonde", "Hernie"]):
        x0 = 50 + i * 290
        d.rounded_rectangle((x0, 130, x0 + 230, 340), radius=30, fill=(50, 50, 56))
        if i == 0:
            for k in range(8):
                d.line((x0 + 30 + k * 22, 170, x0 + 42 + k * 22, 200), fill=(150, 150, 150), width=2)
        elif i == 1:
            d.line((x0 + 40, 150, x0 + 120, 330), fill=WARN, width=6)
            d.line((x0 + 120, 330, x0 + 190, 260), fill=WARN, width=6)
        else:
            d.ellipse((x0 + 70, 170, x0 + 170, 270), fill=(95, 95, 105), outline=WARN, width=4)
        d.text((x0 + 15, 360), lab, fill=INK, font=f)
    d.text((50, 450), "Fissure profonde ou hernie : retrait immédiat du service", fill=WARN, font=f)


def _positions(d: ImageDraw.ImageDraw, family: str):
    f = _font(22)
    d.rounded_rectangle((330, 90, 570, 450), radius=40, outline=INK, width=4)
    for (x, y, lab) in [(260, 120, "AVG"), (580, 120, "AVD"), (260, 360, "ARG"), (580, 360, "ARD")]:
        d.rounded_rectangle((x, y, x + 60, y + 100), radius=12, fill=(40, 40, 46))
        d.text((x + 8 if x < 330 else x + 6, y + 105), lab, fill=ACCENT, font=f)
    d.text((345, 260), "Avant ↑" if False else "AVANT", fill=INK, font=f)


_DRAW = {"sidewall": _sidewall, "wear": _wear, "damage": _damage, "positions": _positions}


def render_figure(kind: str, family: str, out: Path) -> Path:
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, 56), fill=INK)
    d.text((20, 14), f"Schéma synthétique ({'tourisme' if family == 'A' else 'poids lourd'})", fill=(255, 255, 255), font=_font(22))
    _DRAW[kind](d, family)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)
    return out
