"""Assemblage de l'application : index, reranker, backends, serveur de flotte, agent."""
from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path

from ..agent.graph import Agent, AgentDeps
from ..config import Settings, get_settings
from ..ingestion.pipeline import make_retriever
from ..llm.backends import make_llm
from ..mcp_client.client import make_fleet_client
from ..mcp_server.service import FleetService
from ..rerank.rerankers import load_reranker
from ..retrieval.retriever import Retriever
from ..security.approval import ApprovalService
from ..security.auth import UserDirectory
from ..security.ratelimit import RateLimiter
from ..vlm.backends import make_vlm

PROMPT_VERSIONS = {"answer": "answer_v1", "visual_analysis": "visual_analysis_v1", "evidence_check": "evidence_check_v1",
                   "ticket_draft": "ticket_draft_v1"}


@dataclass
class Runtime:
    settings: Settings
    directory: UserDirectory
    retriever: Retriever
    parts: dict
    fleet: FleetService
    agent: Agent
    limiter: RateLimiter


def prepare_data_dir(settings: Settings) -> None:
    """Copie les actifs livrés (utilisateurs, corpus, modèle de reranker) si le dossier de données est ailleurs."""
    settings.ensure_dirs()
    shipped = settings.home / "data"
    if shipped.resolve() == settings.data_dir.resolve():
        return
    for name in ("users.json",):
        if (shipped / name).exists() and not (settings.data_dir / name).exists():
            shutil.copy(shipped / name, settings.data_dir / name)
    for sub in ("corpus", "models", "photos"):
        if (shipped / sub).exists() and not (settings.data_dir / sub).exists():
            shutil.copytree(shipped / sub, settings.data_dir / sub)


def build_runtime(settings: Settings | None = None, reranker: str | None = None, **overrides) -> Runtime:
    settings = settings or get_settings(**overrides)
    prepare_data_dir(settings)
    directory = UserDirectory(settings.data_dir / "users.json")
    rr = load_reranker(settings, reranker)
    retriever, parts = make_retriever(settings, reranker=rr)
    fleet = FleetService(settings, directory)
    vlm, llm = make_vlm(settings), make_llm(settings)
    approval = ApprovalService(settings.approval_secret, settings.approval_ttl_s)
    versions = {"embedder": parts["embedder"].name, "image_encoder": parts["image_encoder"].name, "reranker": rr.version,
                "llm": llm.name, "vlm": vlm.name, "prompts": PROMPT_VERSIONS, "index_elements": parts["meta"].count_elements()}

    def fleet_factory(user_id: str):
        return make_fleet_client(settings, fleet, directory.token_of(user_id))

    agent = Agent(AgentDeps(settings, retriever, vlm, llm, fleet_factory, approval, versions))
    limiter = RateLimiter(settings.rate_limit_requests, settings.rate_limit_window_s, settings.daily_model_call_quota)
    return Runtime(settings, directory, retriever, parts, fleet, agent, limiter)
