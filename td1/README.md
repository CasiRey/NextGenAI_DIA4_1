# TD 1 : comparer cinq modèles sur les mêmes questions

Séance du 21/10/2026. Le rapport est [reports/td1.md](../reports/td1.md).

Les fichiers du TD 1 restent à la racine du dépôt : les scripts du kit (`skeleton-multi-llm-en.py`, `atelier-vote.py`) et les outils du groupe les lisent à cet endroit par défaut. Les déplacer casserait les commandes de l'énoncé et celles du TD 2.

| Fichier | Contenu |
|---|---|
| [reference-td1.csv](../reference-td1.csv) | Les 20 requêtes de référence et leurs valeurs (R1) |
| [traces-td1.csv](../traces-td1.csv), [traces-td1.jsonl](../traces-td1.jsonl) | Les 5 lots fusionnés : 101 tentatives pour 100 cellules (R2) |
| [traces/](../traces/) | Les traces brutes de chaque opérateur (A à E), jamais modifiées |
| [model-question-comparison-en.csv](../model-question-comparison-en.csv) | Une ligne finale par modèle et question, avec la cause de chaque échec (R3) |
| [five-model-summary-en.csv](../five-model-summary-en.csv) | Les 5 modèles : indice public, prix, accès, résultats par famille |
| [resultats/pivot-td1.md](../resultats/pivot-td1.md) | Le tableau croisé modèles × questions |
| [notes/](../notes/) | L'analyse de chaque lot et les notes d'accès |
| [prompts-en.md](../prompts-en.md) | Le prompt envoyé aux modèles |
| [outils/](../outils/) | Les scripts du groupe : fusion des traces, comparaison, tableau croisé, vérification des références |
