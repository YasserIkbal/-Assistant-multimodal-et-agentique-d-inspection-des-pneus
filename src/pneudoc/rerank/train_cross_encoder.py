"""Voie « réelle » : fine-tuning d'un cross-encodeur multilingue sur le jeu d'adaptation (GPU recommandé).

Non exécuté dans l'environnement de livraison (pas de GPU, modèles non téléchargés).
Usage :
    pip install sentence-transformers torch
    python -m pneudoc.rerank.train_cross_encoder --data data/rerank --base BAAI/bge-reranker-v2-m3 --out data/models/ce-reranker

Pour chaque triple (question, positif, négatif difficile) on crée deux exemples étiquetés 1 et 0.
L'évaluation (nDCG@5, MRR@10) se refait ensuite avec rerank/experiment.py en branchant ce reranker.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def load(path: Path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/rerank")
    ap.add_argument("--base", default="BAAI/bge-reranker-v2-m3")
    ap.add_argument("--out", default="data/models/ce-reranker")
    ap.add_argument("--epochs", type=int, default=2)
    ap.add_argument("--batch", type=int, default=8)
    a = ap.parse_args()

    from sentence_transformers import InputExample
    from sentence_transformers.cross_encoder import CrossEncoder
    from torch.utils.data import DataLoader

    train = load(Path(a.data) / "adaptation_train.jsonl")
    examples = []
    for r in train:
        examples.append(InputExample(texts=[r["question"], r["positive"]["text"]], label=1.0))
        examples.append(InputExample(texts=[r["question"], r["hard_negative"]["text"]], label=0.0))
    model = CrossEncoder(a.base, num_labels=1, max_length=384)
    loader = DataLoader(examples, shuffle=True, batch_size=a.batch)
    model.fit(train_dataloader=loader, epochs=a.epochs, warmup_steps=int(0.1 * len(loader)), output_path=a.out)
    try:  # suivi optionnel
        import mlflow

        with mlflow.start_run(run_name="cross-encoder-finetune"):
            mlflow.log_params({"base": a.base, "epochs": a.epochs, "train_examples": len(examples)})
    except Exception:
        pass
    print(f"Modèle sauvegardé dans {a.out}")


if __name__ == "__main__":
    main()
