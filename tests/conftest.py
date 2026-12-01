import json
from pathlib import Path

import pytest

from pneudoc.api.runtime import build_runtime
from pneudoc.config import Settings

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def rt(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("pneudoc")
    st = Settings.from_env(data_dir=tmp / "data", reference_date="2026-11-27", fleet_database_url=f"sqlite:///{tmp}/fleet.db",
                           rate_limit_requests=100000, daily_model_call_quota=10**7)
    return build_runtime(st)


@pytest.fixture(scope="session")
def photos():
    return json.loads((ROOT / "data/photos/annotations.json").read_text(encoding="utf-8"))["photos"]


def user(rt, name):
    return rt.directory.by_token(f"demo-token-{name}")


def photo_bytes(p):
    return (ROOT / "data/photos" / p["file"]).read_bytes()


def _docs():
    return json.loads((ROOT / "data/corpus/manifest.json").read_text(encoding="utf-8"))["documents"]
