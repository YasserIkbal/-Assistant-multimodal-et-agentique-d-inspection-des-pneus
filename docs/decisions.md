# Décisions de conception
1. **Mode hors ligne par défaut** (hachage, extractif, MockVLM) pour que tout soit exécutable et testable sans GPU ni clé.
2. **Calcul déterministe de l'âge du pneu** : le VLM ne fait que lire le texte ; la date est validée et calculée en code.
3. **Droits avant retrieval** : un document non autorisé ne peut ni être cité ni influencer le classement.
4. **404 et non 403** pour un document non autorisé (n'en révèle pas l'existence).
5. **Écriture = approbation humaine du contenu exact**, avec rejeu bloqué (idempotence).
6. **Poids RRF réduit pour le canal figures (0,4)** sauf demande explicite de schéma.
7. **Porte de pertinence lexicale** (couverture pondérée par rareté, seuil 0,15) : choix simple et explicable ; limite connue (voir évaluation).
8. **Reranker adapté** : régression logistique sur traits de pertinence, séparation train/val/test **par sujet** ; cross-encoder prévu (`train_cross_encoder.py`) mais non exécuté ici.
