"""Configuration centralisée (variables d'environnement, valeurs par défaut hors ligne)."""
from __future__ import annotations

import os
from dataclasses import dataclass, field, replace
from pathlib import Path


def project_home() -> Path:
    env = os.getenv("PNEUDOC_HOME")
    if env:
        return Path(env)
    return Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Settings:
    home: Path
    data_dir: Path
    # Index vectoriel
    qdrant_url: str = ":memory:"  # ":memory:", chemin local ou http://qdrant:6333
    embed_backend: str = "hashing"  # "hashing" (hors ligne) | "bge-m3"
    clip_backend: str = "caption"  # "caption" (légende/OCR) | "clip"
    # Modèles (OpenAI-compatible : vLLM, Ollama, ...)
    llm_backend: str = "mock"  # "mock" | "openai"
    llm_base_url: str = "http://localhost:8000/v1"
    llm_api_key: str = ""
    llm_model: str = "Qwen/Qwen2.5-VL-7B-Instruct"
    vlm_backend: str = "mock"  # "mock" | "openai"
    vlm_model: str = "Qwen/Qwen2.5-VL-7B-Instruct"
    # Stockage
    database_url: str = ""
    fleet_database_url: str = ""
    file_store: str = "local"  # "local" | "minio"
    minio_endpoint: str = "localhost:9000"
    minio_access_key: str = ""
    minio_secret_key: str = ""
    minio_bucket: str = "pneudoc"
    # Sécurité / MCP
    approval_secret: str = ""
    approval_ttl_s: int = 900
    mcp_mode: str = "direct"  # "direct" (in-process) | "stdio" (sous-processus MCP)
    bot_service_key: str = ""
    # Budgets du prototype
    reference_date: str = ""  # AAAA-MM-JJ ; vide = date du jour (pour des évaluations reproductibles)
    max_mcp_calls: int = 3
    max_model_calls: int = 6
    max_seconds: float = 60.0
    max_image_bytes: int = 5 * 1024 * 1024
    max_question_chars: int = 2000
    max_context_chars: int = 6000
    max_generated_tokens: int = 512
    rate_limit_requests: int = 60
    rate_limit_window_s: int = 3600
    daily_model_call_quota: int = 500

    def today(self):
        from datetime import date

        return date.fromisoformat(self.reference_date) if self.reference_date else date.today()

    @property
    def corpus_dir(self) -> Path:
        return self.data_dir / "corpus"

    @property
    def photos_dir(self) -> Path:
        return self.data_dir / "photos"

    @property
    def index_dir(self) -> Path:
        return self.data_dir / "index"

    @property
    def logs_dir(self) -> Path:
        return self.data_dir / "logs"

    @property
    def prompts_dir(self) -> Path:
        return self.home / "prompts"

    @classmethod
    def from_env(cls, **overrides) -> "Settings":
        home = project_home()
        data_dir = Path(overrides.pop("data_dir", os.getenv("PNEUDOC_DATA_DIR", home / "data")))
        g = os.getenv

        def pick(name: str, default, cast=str):
            if name in overrides:
                return overrides.pop(name)
            return cast(g(name.upper(), default))

        s = cls(
            home=home,
            data_dir=data_dir,
            qdrant_url=pick("qdrant_url", ":memory:"),
            embed_backend=pick("embed_backend", "hashing"),
            clip_backend=pick("clip_backend", "caption"),
            llm_backend=pick("llm_backend", "mock"),
            llm_base_url=pick("llm_base_url", "http://localhost:8000/v1"),
            llm_api_key=pick("llm_api_key", ""),
            llm_model=pick("llm_model", "Qwen/Qwen2.5-VL-7B-Instruct"),
            vlm_backend=pick("vlm_backend", "mock"),
            vlm_model=pick("vlm_model", "Qwen/Qwen2.5-VL-7B-Instruct"),
            database_url=pick("database_url", f"sqlite:///{data_dir}/index/metadata.db"),
            fleet_database_url=pick("fleet_database_url", f"sqlite:///{data_dir}/index/fleet.db"),
            file_store=pick("file_store", "local"),
            minio_endpoint=pick("minio_endpoint", "localhost:9000"),
            minio_access_key=pick("minio_access_key", ""),
            minio_secret_key=pick("minio_secret_key", ""),
            minio_bucket=pick("minio_bucket", "pneudoc"),
            approval_secret=pick("approval_secret", "dev-only-secret-change-me"),
            approval_ttl_s=pick("approval_ttl_s", 900, int),
            mcp_mode=pick("mcp_mode", "direct"),
            bot_service_key=pick("bot_service_key", "dev-bot-key-change-me"),
            reference_date=pick("reference_date", ""),
            max_mcp_calls=pick("max_mcp_calls", 3, int),
            max_model_calls=pick("max_model_calls", 6, int),
            max_seconds=pick("max_seconds", 60.0, float),
            max_image_bytes=pick("max_image_bytes", 5 * 1024 * 1024, int),
            max_question_chars=pick("max_question_chars", 2000, int),
            max_context_chars=pick("max_context_chars", 6000, int),
            max_generated_tokens=pick("max_generated_tokens", 512, int),
            rate_limit_requests=pick("rate_limit_requests", 60, int),
            rate_limit_window_s=pick("rate_limit_window_s", 3600, int),
            daily_model_call_quota=pick("daily_model_call_quota", 500, int),
        )
        if overrides:
            s = replace(s, **overrides)
        return s

    def ensure_dirs(self) -> None:
        for d in (self.data_dir, self.corpus_dir, self.photos_dir, self.index_dir, self.logs_dir):
            d.mkdir(parents=True, exist_ok=True)


def get_settings(**overrides) -> Settings:
    return Settings.from_env(**overrides)
