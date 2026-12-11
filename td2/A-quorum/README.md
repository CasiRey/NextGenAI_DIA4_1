# TD 2, étape 1 : le vote k-sur-n (paire A)

Le rapport de séance est [reports/td2.md](../../reports/td2.md) ; ce dossier détaille l'étape 1.

| Fichier | Contenu |
|---|---|
| [`vote_k_sur_n`](../../skeleton-multi-llm-en.py) | La méthode complétée, dans `skeleton-multi-llm-en.py` (à la racine, là où `atelier-vote.py` la charge) |
| [vote_table.py](vote_table.py) | Compare 2-sur-3 et 3-sur-5 sur C01-C20 en appelant notre `vote_k_sur_n` |
| [vote-td2.md](vote-td2.md), [vote-td2.csv](vote-td2.csv) | Le tableau des 20 questions produit par `vote_table.py` |
| [review-1.md](review-1.md), [review-2.md](review-2.md) | Relectures croisées par les autres paires |

## Rejouer

Depuis la racine du dépôt, sans réseau ni clé :

```bash
python atelier-vote.py                                     # 4 exemples synthétiques du kit
python atelier-vote.py --traces traces-td1.csv --case C11  # une question réelle, panel 2-sur-3
python td2/A-quorum/vote_table.py                          # les 20 questions, 2-sur-3 et 3-sur-5
```

## Méthode

`vote_k_sur_n(traces_question, k)` applique le contrat du docstring :

1. `n` est la taille du panel entier, erreurs comprises. Si `k` n'est pas une majorité stricte (`n // 2 < k <= n`), `ValueError`.
2. Deux propositions du même `(provider, model_requested)` : `ValueError` ; un doublon ne vote pas deux fois.
3. Seules les propositions `executed` avec une valeur (`is not None`, donc 0 compte) votent. Une erreur reste dans `n` sans voter.
4. Une valeur qui atteint `k` voix donne un consensus (valeur, nombre de voix, modèles d'accord).
5. Sinon, abstention : `value = None` et `votes` = le plus grand nombre de voix obtenu. Aucune valeur n'est inventée ni moyennée.

La référence n'est jamais passée au vote : `vote_table.py` ne la lit qu'après la décision, pour dire si elle est juste.

## Résultat

Panel 2-sur-3 : gpt-oss-120b, north-mini-code, qwen3.8-27b. Quorum 3-sur-5 : les cinq modèles du TD 1. Dernière tentative de chaque cellule.

- 2-sur-3 : 16 décisions justes, 4 abstentions, aucune valeur fausse validée.
- 3-sur-5 : 15 décisions justes, 5 abstentions, aucune valeur fausse validée.

La décision change sur trois questions :

- **C02, consensus → abstention.** En 2-sur-3, 120b et qwen donnent 590320 (2 voix = k) ; north, en SQL invalide, reste dans n sans voter. En 3-sur-5, 590320 reste à 2 voix pour k = 3, car 20b (0) et Dots (321340) se trompent sur des valeurs différentes.
- **C10, abstention → consensus.** En 2-sur-3, qwen renvoie un SQL invalide et north donne 907310 : 120b reste seul avec 558980. En 3-sur-5, 20b et Dots le rejoignent : 3 voix, consensus juste.
- **C11, consensus → abstention.** En 3-sur-5, la valeur fausse 0 (north et Dots) fait égalité 2 contre 2 avec 446690 : personne n'atteint 3. Voir [l'étape 2](../B-consensus/README.md).

C09, C15 et C17 s'abstiennent dans les deux quorums : 120b a la bonne valeur, mais un seul modèle juste ne suffit pas à un quorum. Toutes les abstentions portent sur des questions avec un filtre d'âge.
