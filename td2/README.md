# TD 2 : le quorum, puis la règle de routage

Séance du 18/11/2026. Le rapport est [reports/td2.md](../reports/td2.md). Aucun nouvel appel réseau : tout part des traces du TD 1 ([traces-td1.csv](../traces-td1.csv)).

| Étape | Dossier | En bref |
|---|---|---|
| 1. Vote k-sur-n | [A-quorum/](A-quorum/) | `vote_k_sur_n` complété ; 2-sur-3 : 16 justes, 4 abstentions ; 3-sur-5 : 15 justes, 5 abstentions ; aucune valeur fausse validée |
| 2. Faux consensus | [B-consensus/](B-consensus/) | C11 : north et Dots renvoient 0 (référence 446 690) ; requête delta de 6 clients |
| 3. Routage | [C-routing/](C-routing/) | Règle par famille et par usage, simulateur adapté, analyse de priorité de `choose` |

Chaque dossier contient un README qui détaille l'étape et deux fichiers de relecture croisée (`review-1.md`, `review-2.md`).

`skeleton-multi-llm-en.py` (où se trouve `vote_k_sur_n`) et `atelier-routage.py` restent à la racine du dépôt : c'est là que l'énoncé et `atelier-vote.py` les appellent.

Pour tout rejouer depuis la racine, sans réseau ni clé :

```bash
python atelier-vote.py
python td2/A-quorum/vote_table.py
python td2/B-consensus/run.py
python atelier-routage.py
```
