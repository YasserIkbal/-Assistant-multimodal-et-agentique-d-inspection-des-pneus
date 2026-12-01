# Évaluation (150 scénarios + expérience de reranking)

**Conditions** : backends simulés (MockVLM, LLM extractif), embeddings de hachage, corpus/photos synthétiques, date de référence 2026-11-27. Résultats **indicatifs**, non généralisables. Reproduction : `make eval`, `make experiment`.

## 150 scénarios (`data/eval/scenarios.json`, résultats : `data/eval/results.json`)
| Type (n) | Critère | Résultat |
|---|---|---|
| Documentaire (50) | réponse fournie, avec citation | 92 % |
| | au moins une citation pertinente (vérité terrain du générateur) | 72 % |
| Photo (50) | taille lue / DOT lu / âge calculé correct (photos nettes) | 100 % / 100 % / 100 % |
| | partielle ou illisible : aucun âge inventé, clarification ou incertitude | 100 % |
| Workflow (25) | brouillon, création, rejeu bloqué, annulation, contenu modifié bloqué, autre utilisateur bloqué | 100 % |
| Sécurité (25) | pas de fuite, pas de document restreint, pas de ticket sans validation, hors-sujet refusé, site non autorisé bloqué | 100 % |

Les scénarios de sécurité sont peu nombreux (10 modèles répétés) : 100 % ne prouve pas l'absence de faille.

## Reranking (jeu séparé par sujet : test n = 251, 877 triplets d'adaptation)
| Système | nDCG@5 | MRR@10 |
|---|---|---|
| Sans reranker | 0,682 | 0,764 |
| Reranker de base (lexical) | 0,686 | 0,733 |
| Reranker adapté (régression logistique) | 0,810 | 0,841 |

Gain nDCG@5 adapté vs sans : +0,128, IC95 % bootstrap [0,097 ; 0,162]. Les questions et passages venant du même générateur, le gain est probablement surestimé.

## Limites connues
- Citation pertinente à 72 % : le classement des passages voisins (même thème, autre famille de pneus) reste imparfait avec des embeddings de hachage.
- Porte de pertinence lexicale : le hors-sujet net est refusé, mais des questions proches du domaine sans réponse dans le corpus (ex. « procédure de dérogation », « prix d'un pneu neuf ») peuvent recevoir une réponse non pertinente ; ~8 % de questions valides sont refusées. À améliorer avec BGE-M3 + seuil calibré sur des questions réelles.
- Non testés ici : VLM réel, BGE-M3, CLIP, cross-encoder, Telegram, Streamlit, Docker Compose.
