"""Extraction PDF avec PyMuPDF : passages, tableaux, figures (+ OCR local en repli).

Chaque élément conserve : document, version, page, identifiant, famille et groupes autorisés.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

import pymupdf

from .models import Element

try:  # moteur de mise en page ONNX inutile ici (plus lent) ; la détection de tableaux par lignes suffit
    pymupdf.use_layout(False)
except Exception:  # pragma: no cover
    pass

MIN_TEXT_LEN = 80
MAX_CHUNK_LEN = 900
_FOOTER_RE = re.compile(r"^(Document synthétique de démonstration|Page \d+)", re.IGNORECASE)


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFC", text.replace(" ", " "))
    return " ".join(text.split())


def split_long(text: str, limit: int = MAX_CHUNK_LEN) -> list[str]:
    if len(text) <= limit:
        return [text]
    parts, cur = [], ""
    for sentence in re.split(r"(?<=[.!?])\s+", text):
        if cur and len(cur) + len(sentence) + 1 > limit:
            parts.append(cur)
            cur = sentence
        else:
            cur = f"{cur} {sentence}".strip()
    if cur:
        parts.append(cur)
    return parts


@dataclass
class Extracted:
    element: Element
    image_bytes: bytes | None = None


def _ocr_page(page: "pymupdf.Page") -> str:
    """OCR local de repli pour les pages scannées (nécessite pytesseract + binaire tesseract)."""
    try:
        import pytesseract  # type: ignore
        from PIL import Image
        import io

        pix = page.get_pixmap(dpi=200)
        img = Image.open(io.BytesIO(pix.tobytes("png")))
        return normalize(pytesseract.image_to_string(img, lang="fra"))
    except Exception:
        return ""


def extract_pdf(path: Path, meta: dict) -> list[Extracted]:
    """meta : document_id, title, version, family, allowed_groups."""
    out: list[Extracted] = []
    doc = pymupdf.open(str(path))
    for pno, page in enumerate(doc, start=1):
        idx = 0

        def new_id() -> str:
            nonlocal idx
            idx += 1
            return f"{meta['document_id']}:p{pno}:e{idx}"

        blocks = [b for b in page.get_text("blocks") if b[6] == 0]
        used: set[int] = set()

        # Tableaux
        tables = []
        try:
            tables = list(page.find_tables().tables)
        except Exception:
            tables = []
        for tb in tables:
            rows = tb.extract()
            body = " ; ".join(" | ".join(normalize(c or "") for c in r) for r in rows if any(r))
            cap = ""
            for i, b in enumerate(blocks):
                txt = normalize(b[4])
                if txt.lower().startswith("tableau") and b[3] <= tb.bbox[1] + 6:
                    cap, _ = txt, used.add(i)
            for i, b in enumerate(blocks):
                if b[0] >= tb.bbox[0] - 2 and b[2] <= tb.bbox[2] + 2 and b[1] >= tb.bbox[1] - 2 and b[3] <= tb.bbox[3] + 2:
                    used.add(i)
            out.append(Extracted(Element(new_id(), meta["document_id"], meta["version"], pno, "table",
                                         normalize(f"{cap} {body}"), meta["title"], meta["family"], meta["allowed_groups"])))

        # Figures (image + légende située juste en dessous)
        for info in page.get_image_info(xrefs=True):
            xref, bbox = info.get("xref"), info["bbox"]
            if not xref:
                continue
            caption = ""
            best = None
            for i, b in enumerate(blocks):
                txt = normalize(b[4])
                if txt.lower().startswith("figure") and b[1] >= bbox[3] - 6:
                    if best is None or b[1] < blocks[best][1]:
                        best = i
            if best is not None:
                caption, _ = normalize(blocks[best][4]), used.add(best)
            pix = pymupdf.Pixmap(doc, xref)
            if pix.n - pix.alpha >= 4:
                pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
            out.append(Extracted(Element(new_id(), meta["document_id"], meta["version"], pno, "figure",
                                         caption or "Figure sans légende", meta["title"], meta["family"], meta["allowed_groups"]),
                                 image_bytes=pix.tobytes("png")))

        # Passages
        found_text = False
        for i, b in enumerate(blocks):
            if i in used:
                continue
            txt = normalize(b[4])
            if _FOOTER_RE.match(txt) or len(txt) < MIN_TEXT_LEN:
                continue
            found_text = True
            for chunk in split_long(txt):
                out.append(Extracted(Element(new_id(), meta["document_id"], meta["version"], pno, "text", chunk,
                                             meta["title"], meta["family"], meta["allowed_groups"])))
        if not found_text and not tables:
            ocr = _ocr_page(page)
            if len(ocr) >= MIN_TEXT_LEN:
                for chunk in split_long(ocr):
                    out.append(Extracted(Element(new_id(), meta["document_id"], meta["version"], pno, "text", chunk,
                                                 meta["title"], meta["family"], meta["allowed_groups"])))
    doc.close()
    return out
