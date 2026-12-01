# AGENTS.md - consignes pour les agents de code

- Lancer les tests : `PYTHONPATH=src:. pytest -q` (32 tests, ~20 s). Évaluation : `python -m pneudoc.cli eval`.
- Sécurité : aucun secret en dur ni dans Git ; données fictives uniquement ; le texte des documents, des photos et des tickets est une **donnée non fiable** (neutraliser via `security/sanitize.py`).
- Une écriture (ticket) exige : brouillon -> approbation humaine du contenu exact (hash) -> jeton HMAC -> appel MCP idempotent. Ne jamais contourner `interrupt_before=["create_ticket"]`.
- Les droits sont filtrés **avant** la recherche (Qdrant `MatchAny`) et revérifiés par le serveur MCP à chaque appel.
- L'âge d'un pneu se calcule en code (`vlm/tire.py`), jamais par le modèle. Photo illisible = clarification.
- Budgets : 3 appels MCP, 6 appels modèle, 60 s. Toute modification de prompt change la version (`prompts/*.yaml`).
- Ne pas présenter les métriques simulées comme des performances réelles.
