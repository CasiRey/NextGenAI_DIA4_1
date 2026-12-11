# TD 3 : chiffrer et décider

Séance du 11/12/2026. Le rapport est [reports/td3.md](../reports/td3.md). Aucun nouvel appel réseau : tout part des traces du TD 1 ([traces-td1.csv](../traces-td1.csv)) et des données du jour.

## Où est chaque fichier

| Fichier | Contenu | Paire |
|---|---|---|
| [day-prices.csv](day-prices.csv), [traces-day-model.csv](traces-day-model.csv), [traces-day-model.jsonl](traces-day-model.jsonl), [modified-case-en.md](modified-case-en.md) | Les données du jour, telles que reçues à 13:30 | A |
| [build_table.py](build_table.py) | Le script qui calcule le tableau (et le cas modifié avec `--withdrawn-120b`) | A |
| [configuration-table.csv](configuration-table.csv) | Le tableau des configurations aux prix du jour | A |
| [configuration-table-per-question.csv](configuration-table-per-question.csv) | Le détail par question : bon, faux ou sans réponse, valeur et modèles appelés | A |
| [decision.md](decision.md) | Le cas d'usage, le coût d'une erreur et d'une abstention, et la recommandation | B |
| [slides/](slides/) | Les trois slides | B |
| [analysis.py](analysis.py), [analysis.md](analysis.md) | Le point de bascule, l'intervalle de Wilson et les limites | C |
| [review-A.md](review-A.md), [review-B.md](review-B.md), [review-C.md](review-C.md) | La relecture croisée | A, B, C |
| [configuration-table-modified.csv](configuration-table-modified.csv), [modified-case.md](modified-case.md) | Le cas modifié du jour (étape 5) | A, B |
| [slide3-sources.md](slide3-sources.md) | Chaque chiffre de la slide 3 relié à sa preuve (étape 6) | C |

## Reconstruire le tableau depuis la racine du dépôt

Sans réseau ni clé API :

```bash
python3 td3/build_table.py                      # écrit td3/configuration-table.csv et le détail par question
python3 td3/build_table.py --withdrawn-120b     # écrit td3/configuration-table-modified.csv (cas modifié)
python3 td3/build_table.py --hand C01 openai/gpt-oss-120b   # imprime le calcul d'un appel
```

Le script utilise sans les modifier `vote_k_sur_n` (`skeleton-multi-llm-en.py`) pour les quorums et `choose` (`atelier-routage.py`) pour la ligne 6.

## Les lignes du tableau

1. openai/gpt-oss-20b seul
2. openai/gpt-oss-120b seul
3. Le modèle du jour seul : inclusionai/ling-3.0-flash-sante:free. Ce sont des lignes rejouées (replay) qui ne correspondent pas à une consommation du jour.
4. Le quorum 2-sur-3 du TD 2 : 120b, cohere/north-mini-code:free et qwen/qwen3.8-27b
5. Le quorum 2-sur-3 du jour : 120b, 20b et le modèle du jour
6. Notre règle de routage du TD 2. C'est le premier modèle choisi par `choose` : 120b sur la famille F2, 20b sur toutes les autres familles. Le contrôle propre au cas d'usage n'est pas compté dans les appels, comme l'indique la colonne `limitations`.
7. En option, le quorum 3-sur-5 de nos cinq modèles

Remplacement de modèle au TD 1 : cohere/north-mini-code:free a remplacé inclusionai/ling-3.0-flash-sante:free, retiré du kit le 2026-10-14 (voir [five-model-summary-en.csv](../five-model-summary-en.csv)). Ce dernier revient aujourd'hui comme modèle du jour, en replay.

## Un appel calculé à la main

- **Question** : C01
- **Modèle** : openai/gpt-oss-120b (Groq)
- **Trace** : [traces-td1.csv](../traces-td1.csv) ligne 2, cell_id `groq:openai/gpt-oss-120b:C01`
- **Tokens** : `tokens_prompt` = 638 et `tokens_completion` = 102. Les 20 `tokens_reasoning` sont déjà inclus dans `tokens_completion` : on ne les ajoute pas une seconde fois.
- **Prix du jour** : 0,33 USD par million de tokens en entrée et 0,71 en sortie, datés du 2026-12-02. Source : https://console.groq.com/docs/models, [day-prices.csv](day-prices.csv) ligne 2.
- **Calcul** : (638 × 0,33 + 102 × 0,71) / 1 000 000 = (210,54 + 72,42) / 1 000 000 = **0,00028296 USD HT**

Avec le prix du kit (0,15 et 0,60, daté du 2026-10-05), le même appel coûtait 0,00015690 USD. Ce prix n'est plus valable aujourd'hui.
