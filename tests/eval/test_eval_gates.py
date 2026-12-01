import json
from pathlib import Path

from pneudoc.eval.run_eval import run


def test_150_scenarios_gates():
    s = run()
    assert s["workflow"]["created"] == 1.0 and s["workflow"]["tamper_blocked"] == 1.0
    assert all(v == 1.0 for v in s["security"].values())
    assert s["photo"]["no_invented_age"] == 1.0 and s["photo"]["dot_ok"] >= 0.95
    assert s["doc"]["answered"] >= 0.85
    assert len(json.loads(Path("data/eval/scenarios.json").read_text(encoding="utf-8"))["scenarios"]) == 150
