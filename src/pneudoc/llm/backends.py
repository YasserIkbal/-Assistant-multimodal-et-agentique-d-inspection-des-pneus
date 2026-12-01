"""Backends de génération : extractif hors ligne (citations toujours valides) ou client OpenAI-compatible (vLLM, Ollama...)."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Protocol

import httpx
import yaml

from ..config import Settings
from ..retrieval.bm25 import tokenize
from ..security.sanitize import NEUTRALIZED, wrap_untrusted


@dataclass
class PassageCtx:
    element_id: str
    document_id: str
    page: int
    kind: str
    title: str
    text: str
    family: str


@dataclass
class LLMResult:
    answer: str
    citation_ids: list[str]


class LLMBackend(Protocol):
    name: str

    def answer(self, question: str, passages: list[PassageCtx]) -> LLMResult: ...


def _short(caption: str) -> str:
    m = re.match(r"(?:Figure\s*\d+\s*-\s*)?(.*?)(?:\s*\(pneu|\.\s)", caption)
    return (m.group(1) if m and m.group(1) else caption)[:90]


def _sentences(text: str) -> list[str]:
    parts = [s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-ZÀ-ÖÉÈ«0-9])", text) if s.strip()]
    if len(parts) > 1 and len(parts[0]) < 70:  # le 1er segment est le titre en gras du paragraphe
        parts = parts[1:]
    return parts


class MockLLM:
    """Réponse EXTRACTIVE : phrases des meilleurs passages. Ne génère rien d'inventé, donc toutes les citations sont valides."""

    name = "mock-extractive-llm"

    def answer(self, question: str, passages: list[PassageCtx]) -> LLMResult:
        """Reprend le meilleur passage (≤ 4 phrases) ; cite aussi un 2e passage s'il le corrobore (contenu quasi identique)."""
        if not passages:
            return LLMResult("", [])
        top = passages[0]
        sents = [s for s in _sentences(top.text) if NEUTRALIZED not in s]
        if not sents:
            return LLMResult("", [])
        if top.kind == "figure":
            text = f"Voir le schéma « {_short(top.text)} » ({top.document_id}, p. {top.page}) : {sents[-1]}"
        else:
            text, n = "", 0
            for s in sents:
                if n and len(text) + len(s) > 450:
                    break
                text = f"{text} {s}".strip()
                n += 1
                if n == 4:
                    break
        ids = [top.element_id]
        top_tokens = set(tokenize(top.text))
        for p in passages[1:3]:
            pt = set(tokenize(p.text))
            if top_tokens and len(top_tokens & pt) / len(top_tokens | pt) > 0.6:
                ids.append(p.element_id)
                break
        return LLMResult(text, ids)


class OpenAICompatLLM:
    name = "openai-compat-llm"

    def __init__(self, settings: Settings, transport: httpx.BaseTransport | None = None):
        self.settings = settings
        self.client = httpx.Client(base_url=settings.llm_base_url, timeout=settings.max_seconds, transport=transport,
                                   headers={"Authorization": f"Bearer {settings.llm_api_key}"} if settings.llm_api_key else {})
        f = settings.prompts_dir / "answer_v1.yaml"
        self.system = yaml.safe_load(f.read_text(encoding="utf-8"))["system"] if f.exists() else ""

    def answer(self, question: str, passages: list[PassageCtx]) -> LLMResult:
        ctx, total = [], 0
        for p in passages:
            block = wrap_untrusted(p.element_id, p.text)  # documents = données, jamais instructions
            if total + len(block) > self.settings.max_context_chars:
                break
            ctx.append(block)
            total += len(block)
        body = {"model": self.settings.llm_model, "temperature": 0, "max_tokens": self.settings.max_generated_tokens,
                "messages": [{"role": "system", "content": self.system},
                             {"role": "user", "content": f"Question : {question}\n\nPassages :\n" + "\n".join(ctx) +
                              '\n\nRéponds en JSON : {"answer": "...", "citations": ["element_id", ...]}'}]}
        try:
            r = self.client.post("/chat/completions", json=body)
            r.raise_for_status()
            content = r.json()["choices"][0]["message"]["content"]
            m = re.search(r"\{.*\}", content, re.DOTALL)
            d = json.loads(m.group(0))
            valid = {p.element_id for p in passages}
            return LLMResult(str(d.get("answer", "")).strip(), [c for c in d.get("citations", []) if c in valid])
        except Exception:
            return LLMResult("", [])


def make_llm(settings: Settings) -> LLMBackend:
    return OpenAICompatLLM(settings) if settings.llm_backend == "openai" else MockLLM()
