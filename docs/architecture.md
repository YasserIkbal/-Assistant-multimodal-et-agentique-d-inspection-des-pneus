# Architecture

```
Utilisateur (UI Streamlit / Telegram / API)
   -> API FastAPI : authentification (Bearer ou clé de service + id Telegram), limite de débit, quotas
   -> Agent LangGraph : check_access -> analyze_request -> retrieve -> consult_history (MCP) -> build_answer -> draft_ticket
                        -> [INTERRUPTION : approbation humaine] -> create_ticket (MCP)
   Retrieval : filtre de droits -> dense (Qdrant) + BM25 + figures -> RRF pondéré -> reranker -> porte de pertinence
   Photo : validation image -> VLM (JSON strict) -> DOT/âge calculés en code -> politique de flotte citée
   Serveur MCP : get_equipment_history, get_open_tickets, create_ticket ; autorisation par site à chaque appel
```
- **Réponse structurée** (`schemas.StructuredAnswer`) : statut (answered, needs_clarification, awaiting_approval, ticket_created, abstain, blocked), observations, citations, incertitudes, action proposée, versions, budgets.
- **Audit** : journal sans contenu brut (identifiants, statuts, compteurs).
- **Approbation** : `content_hash(equipment, titre, description)` ; jeton HMAC lié à l'utilisateur et au contenu ; clé d'idempotence ; TTL.
- **Injection** : textes de documents/photos/historique entourés comme données non fiables et neutralisés.
