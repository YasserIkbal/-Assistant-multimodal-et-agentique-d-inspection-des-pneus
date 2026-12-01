"""Ligne de commande : python -m pneudoc.cli {ingest|ask|analyze|serve|eval|experiment}"""
from __future__ import annotations

import argparse
import json
import sys


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="pneudoc")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("ingest", help="(re)génère le corpus et construit l'index")
    a = sub.add_parser("ask", help="pose une question")
    a.add_argument("question")
    a.add_argument("--user", default="demo-token-tech-casa")
    z = sub.add_parser("analyze", help="analyse une photo")
    z.add_argument("image")
    z.add_argument("--question", default="")
    z.add_argument("--user", default="demo-token-tech-casa")
    sv = sub.add_parser("serve", help="lance l'API")
    sv.add_argument("--port", type=int, default=8080)
    sub.add_parser("eval", help="exécute les 150 scénarios")
    sub.add_parser("experiment", help="expérience de reranking (nDCG@5, MRR@10)")
    args = ap.parse_args(argv)

    if args.cmd == "serve":
        import uvicorn
        uvicorn.run("pneudoc.api.app:app", host="0.0.0.0", port=args.port)
        return 0
    if args.cmd == "eval":
        from .eval.run_eval import run
        print(json.dumps(run(), indent=1, ensure_ascii=False))
        return 0
    if args.cmd == "experiment":
        from .config import get_settings
        from .rerank.experiment import run_experiment
        print(json.dumps(run_experiment(get_settings()), indent=1, ensure_ascii=False, default=str))
        return 0
    from .api.runtime import build_runtime
    rt = build_runtime()
    if args.cmd == "ingest":
        print(rt.agent.deps.versions)
        return 0
    user = rt.directory.by_token(args.user)
    if user is None:
        print("Jeton inconnu", file=sys.stderr)
        return 2
    img = open(args.image, "rb").read() if args.cmd == "analyze" else None
    q = args.question if args.cmd == "analyze" else args.question
    print(rt.agent.run(user, q, img).model_dump_json(indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
