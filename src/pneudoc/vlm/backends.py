"""Backends vision-langage : simulateur hors ligne (lit la vérité terrain d'une photo SYNTHÉTIQUE) et client OpenAI-compatible."""
from __future__ import annotations

import base64
import io
import json
import re
from pathlib import Path
from typing import Protocol

import httpx
import yaml
from PIL import Image

from ..config import Settings


class VLMBackend(Protocol):
    name: str

    def read_tire(self, image_bytes: bytes) -> dict: ...


class MockVLM:
    """Simulateur : ne « voit » QUE les photos synthétiques de PneuDoc (vérité terrain dans les métadonnées PNG).

    Pour toute autre image il renvoie « illisible » : il ne prétend jamais lire une vraie photo.
    Ce backend teste le pipeline et la logique d'incertitude, pas la qualité visuelle d'un vrai VLM.
    """

    name = "mock-vlm"

    def read_tire(self, image_bytes: bytes) -> dict:
        try:
            img = Image.open(io.BytesIO(image_bytes))
            raw = img.info.get("pneudoc_truth")
        except Exception:
            raw = None
        if not raw:
            return {"legibility": "unreadable", "notes": ["backend mock : image non reconnue, aucune lecture réelle effectuée"]}
        t = json.loads(raw)
        return {"legibility": t["legibility"], "size_text": t.get("size_text"), "dot_text": t.get("dot_text"),
                "condition_tags": t.get("condition_tags", []), "notes": []}


class OpenAICompatVLM:
    """Client pour un serveur OpenAI-compatible (vLLM, Ollama...) servant Qwen2.5-VL-7B-Instruct ou équivalent."""

    name = "openai-compat-vlm"

    def __init__(self, settings: Settings, transport: httpx.BaseTransport | None = None):
        self.settings = settings
        self.client = httpx.Client(base_url=settings.llm_base_url, timeout=settings.max_seconds, transport=transport,
                                   headers={"Authorization": f"Bearer {settings.llm_api_key}"} if settings.llm_api_key else {})
        prompt_file = settings.prompts_dir / "visual_analysis_v1.yaml"
        self.system = yaml.safe_load(prompt_file.read_text(encoding="utf-8"))["system"] if prompt_file.exists() else ""

    def read_tire(self, image_bytes: bytes) -> dict:
        b64 = base64.b64encode(image_bytes).decode()
        try:
            fmt = Image.open(io.BytesIO(image_bytes)).format or "PNG"
            mime = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp"}.get(fmt, "image/jpeg")
        except Exception:
            mime = "image/jpeg"
        body = {
            "model": self.settings.vlm_model, "temperature": 0, "max_tokens": self.settings.max_generated_tokens,
            "messages": [
                {"role": "system", "content": self.system},
                {"role": "user", "content": [
                    {"type": "text", "text": "Analyse cette photographie de pneu et réponds uniquement en JSON."},
                    {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}}]},
            ],
        }
        try:
            r = self.client.post("/chat/completions", json=body)
            r.raise_for_status()
            content = r.json()["choices"][0]["message"]["content"]
        except Exception as exc:  # réseau, délai, format : on s'abstient plutôt que d'inventer
            return {"legibility": "unreadable", "notes": [f"échec du backend VLM ({type(exc).__name__})"]}
        return parse_vlm_json(content)


def parse_vlm_json(content: str) -> dict:
    m = re.search(r"\{.*\}", content, re.DOTALL)
    if not m:
        return {"legibility": "unreadable", "notes": ["réponse VLM non structurée"]}
    try:
        d = json.loads(m.group(0))
    except json.JSONDecodeError:
        return {"legibility": "unreadable", "notes": ["JSON VLM invalide"]}
    leg = d.get("legibility", "unreadable")
    if leg not in ("clear", "partial", "unreadable"):
        leg = "unreadable"
    tags = [t for t in d.get("condition_tags", []) if isinstance(t, str)][:8]
    return {"legibility": leg, "size_text": d.get("size_text"), "dot_text": d.get("dot_text"), "condition_tags": tags,
            "notes": [str(n) for n in d.get("notes", [])][:5]}


def make_vlm(settings: Settings) -> VLMBackend:
    return OpenAICompatVLM(settings) if settings.vlm_backend == "openai" else MockVLM()
