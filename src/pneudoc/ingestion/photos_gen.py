"""Photos de flancs SYNTHÉTIQUES (50) avec vérité terrain dans les métadonnées PNG et un fichier annotations.json.

Ce ne sont pas de vraies photos : elles servent à tester le pipeline (lecture, incertitude, ticket) hors ligne.
Pour évaluer un vrai VLM, remplacer ces images par des photos réelles annotées avec le même format.
"""
from __future__ import annotations

import json
import random
from datetime import date
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter
from PIL.PngImagePlugin import PngInfo

from ..vlm.tire import tire_age_years
from .figures import _font

SIZES = {"A": ["205/55 R16 91V", "195/65 R15 91H", "225/45 R17 94W", "215/60 R16 95V"],
         "B": ["315/80 R22.5 156/150L", "295/80 R22.5 152/148M", "385/65 R22.5 160K", "13.6 R24 140A8"]}
CONDITIONS = ["normal", "wear_center", "wear_edges", "wear_one_side", "cracks", "bulge", "foreign_object"]


def _draw_tire(truth: dict, out: Path, rng: random.Random) -> None:
    W, H = 640, 480
    img = Image.new("RGB", (W, H), (rng.randint(60, 120),) * 3)
    d = ImageDraw.Draw(img)
    cx, cy = 320, 240
    d.ellipse((cx - 220, cy - 220, cx + 220, cy + 220), fill=(32, 32, 36))
    d.ellipse((cx - 120, cy - 120, cx + 120, cy + 120), fill=(150, 150, 160))
    d.ellipse((cx - 38, cy - 38, cx + 38, cy + 38), fill=(85, 85, 95))
    leg = truth["legibility"]
    f = _font(22)
    if leg != "unreadable":
        d.text((cx - 100, cy - 175), truth["size_text"], fill=(225, 225, 225), font=f)
        d.text((cx - 95, cy + 140), truth["dot_text"], fill=(225, 225, 225), font=f)
        if leg == "partial":
            d.rectangle((cx + 20, cy + 132, cx + 130, cy + 170), fill=(32, 32, 36))  # saleté / masque sur la date
    cond = truth["condition_tags"]
    if "cracks" in cond:
        for k in range(10):
            x = cx - 190 + k * 18
            d.line((x, cy - 60, x + 10, cy - 20), fill=(120, 120, 120), width=2)
    if "bulge" in cond:
        d.ellipse((cx + 130, cy - 40, cx + 200, cy + 30), fill=(70, 70, 78), outline=(200, 70, 60), width=3)
    if "foreign_object" in cond:
        d.rectangle((cx - 210, cy + 10, cx - 190, cy + 24), fill=(190, 190, 190))
    if any(t.startswith("wear") for t in cond):
        d.rectangle((20, 400, 200, 460), fill=(60, 60, 66))
        d.rectangle((60, 400, 100, 460) if "wear_center" in cond else (20, 400, 60, 460), fill=(140, 140, 146))
    if leg == "unreadable":
        img = img.filter(ImageFilter.GaussianBlur(9))
    info = PngInfo()
    info.add_text("pneudoc_truth", json.dumps(truth, ensure_ascii=False))
    img.save(out, pnginfo=info)


def generate_photos(out_dir: Path, n: int = 50, seed: int = 11, today: date | None = None) -> list[dict]:
    rng = random.Random(seed)
    today = today or date.today()
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    legs = ["clear"] * int(n * 0.70) + ["partial"] * int(n * 0.16)
    legs += ["unreadable"] * (n - len(legs))
    rng.shuffle(legs)
    ann = []
    for i in range(n):
        fam = "A" if i % 2 == 0 else "B"
        leg = legs[i]
        week, yy = rng.randint(1, 52), rng.randint(13, min(25, today.year - 2000))
        dot_text = f"DOT 8B3K {week:02d}{yy:02d}"
        if leg == "partial":
            dot_text = f"DOT 8B3K {week:02d}??"
        cond = [rng.choice(CONDITIONS)]
        if rng.random() < 0.2:
            cond.append(rng.choice(CONDITIONS[1:]))
        truth = {"legibility": leg, "size_text": rng.choice(SIZES[fam]), "dot_text": dot_text, "condition_tags": sorted(set(cond)),
                 "family": fam, "dot_week": week if leg == "clear" else None, "dot_year": 2000 + yy if leg == "clear" else None}
        name = f"photo_{i:02d}_{fam}_{leg}.png"
        _draw_tire(truth, out_dir / name, rng)
        row = {"file": name, **truth}
        row["age_years"] = tire_age_years(week, 2000 + yy, today) if leg == "clear" else None
        ann.append(row)
    (out_dir / "annotations.json").write_text(json.dumps({"synthetic": True, "reference_date": today.isoformat(), "photos": ann},
                                                         ensure_ascii=False, indent=1), encoding="utf-8")
    return ann


if __name__ == "__main__":
    import sys

    rows = generate_photos(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("data/photos"))
    print(f"{len(rows)} photos synthétiques générées")
