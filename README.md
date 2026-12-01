# PneuDoc - assistant multimodal et agentique d'inspection des pneus

Projet pédagogique (EMSI Casablanca, IIR). **Toutes les données sont synthétiques ou fictives** (corpus, photos, utilisateurs, flotte, marques).
PneuDoc est une **aide documentaire** : il ne donne aucun avis de sécurité et ne décide rien automatiquement.

## Ce que fait le projet
- **V1 - RAG multimodal** : 40 PDF générés (texte, tableaux, schémas), recherche hybride (dense + BM25 + figures), fusion RRF, reranking, filtrage des droits **avant** la recherche, réponses structurées avec citations (document, page, élément).
- **V2 - Photo** : lecture de la taille et du code DOT (semaine/année **calculées de façon déterministe**), état visible, âge du pneu comparé à la politique de flotte lue dans les sources. Photo illisible ou DOT partiel : demande de clarification, jamais d'âge inventé.
- **V3 - Agent** : graphe LangGraph (contrôle d'accès, analyse, retrieval, historique via MCP, réponse, brouillon de ticket), **interruption avant la création du ticket**, approbation humaine du contenu exact (hash + jeton HMAC), idempotence, budgets (3 appels MCP, 6 appels modèle, 60 s).
- **V4 - Livraison** : API FastAPI, interface Streamlit, bot Telegram, serveur MCP (stdio ou en mémoire), Docker Compose, évaluation de 150 scénarios, expérience de reranking.

## Démarrage rapide (hors ligne, sans GPU ni clé)
```bash
pip install -r requirements.txt
make test                 # 32 tests (unitaires, intégration, sécurité, évaluation)
make eval                 # 150 scénarios -> data/eval/results.json
make serve                # API sur http://localhost:8080  (docs : /docs)
streamlit run src/pneudoc/ui/app.py
```
Appel d'exemple : `curl -H "Authorization: Bearer demo-token-tech-casa" -H "Content-Type: application/json" -d '{"question":"Comment lire le code DOT ?"}' localhost:8080/ask`

Utilisateurs fictifs (`data/users.json`) : `tech_casa`, `resp_casa`, `tech_rabat`, `guest` ; jetons `demo-token-*` (développement uniquement).
Variables d'environnement : voir `.env.example`. **Aucun secret dans Git.**

## Interface Next.js (recommandée)

Dossier `web/` : Next.js 16, TypeScript, Tailwind v4. Elle remplace l'interface Streamlit (conservée) et parle à l'API FastAPI existante.

```bash
make serve          # terminal 1 : API sur :8080
make web-install    # une fois
make web-dev        # terminal 2 : interface sur http://localhost:3000
```

- Un proxy serveur (`web/src/app/api/pneudoc/[...path]/route.ts`) associe le profil choisi à un jeton **côté serveur** : aucun jeton dans le code client, pas de CORS à configurer.
- Variables : `PNEUDOC_API_URL` (défaut `http://localhost:8080`), surcharge optionnelle des jetons de démo, voir `web/.env.example`.
- L'approbation d'un ticket envoie exactement `pending_id` et `content_hash` reçus de l'API ; le texte venant de l'API est affiché en texte brut.
- Testé : `tsc`, `next build`, et un parcours Playwright en mode hors ligne (question sourcée, photos de démonstration, DOT partiel, hors corpus, profil invité refusé, brouillon de ticket annulé puis approuvé, source PDF, mobile 390 px). Non testé : `web/Dockerfile` et le service `web` de Docker Compose, VLM/LLM réels (la démo utilise les simulateurs).

## Backends
| Composant | Par défaut (hors ligne) | Optionnel |
|---|---|---|
| Embeddings | hachage 4096 dim. | BGE-M3 (`EMBED_BACKEND=bge-m3`) |
| Images | légende textuelle | CLIP (`CLIP_BACKEND=clip`) |
| VLM | `MockVLM` (lit la vérité terrain dans les métadonnées PNG) | Qwen2.5-VL via API compatible OpenAI (`VLM_BACKEND=openai`) |
| LLM | extractif (phrases sourcées) | API compatible OpenAI (`LLM_BACKEND=openai`) |
| Index | Qdrant en mémoire | serveur Qdrant (`QDRANT_URL`) |
| Métadonnées | SQLite | Postgres (`DATABASE_URL`) |
| Fichiers | disque | MinIO (`FILE_STORE=minio`) |

## Limites honnêtes
- Les résultats mesurés l'ont été avec **backends simulés et données synthétiques** : indicatifs, non généralisables (voir `docs/evaluation.md`).
- Non exécutés dans l'environnement de génération : VLM réel, BGE-M3, CLIP, cross-encoder (`rerank/train_cross_encoder.py`), bot Telegram réel, Streamlit, Docker Compose, Postgres/MinIO/MLflow.
- Le filtre « hors-sujet » est lexical : il rejette le hors-sujet net mais laisse passer certaines questions voisines du domaine (ex. « procédure de dérogation »). Avec BGE-M3 et un seuil calibré, il sera meilleur.

## Arborescence
`src/pneudoc/` (ingestion, retrieval, rerank, vlm, llm, agent, mcp_server, mcp_client, security, api, ui, bot, eval, cli) - `data/` (corpus, photos, utilisateurs, modèle de reranker, scénarios) - `tests/` - `docs/`.
