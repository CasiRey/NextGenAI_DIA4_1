# TD 3, étape 6 : chaque chiffre de la slide 3 relié à sa preuve

La slide 3 présente **la configuration recommandée pour le cas d'usage** : le coût d'une erreur, la configuration et son contrôle, le coût par question en deux colonnes, le point de bascule, l'intervalle, et ce que le travail ne couvre pas.

Il y a une ligne par chiffre de la slide. Toutes les commandes se lancent depuis la racine du dépôt, sans réseau ni clé API. Les numéros de ligne sont des lignes physiques du fichier : dans `traces-td1.csv`, une requête SQL occupe plusieurs lignes.

| Chiffre sur la slide (nom, valeur, unité) | Preuve | Entrées |
|---|---|---|
| Cas d'usage : **chiffre montré au client** | [decision.md](decision.md), section « Use case » | — |
| Coût d'une erreur : **71.84 USD** HT | [decision.md](decision.md) ligne 25 ; imprimé par `python td3/decision_costs.py` (« Cost of an error ») | [decision_costs.py](decision_costs.py) lignes 21 à 28 : 40 EUR/h, 20 + 60 min, bon d'achat 10 % du panier moyen, 1 EUR = 1.0865 USD (taux du 2026-12-07) ; panier moyen 127.88 EUR calculé par `BASKET_SQL` sur `data/boutique.sqlite` |
| Coût d'une abstention : **10.87 USD** HT | [decision.md](decision.md) ligne 24 ; imprimé par `python td3/decision_costs.py` (« Cost of an abstention ») | [decision_costs.py](decision_costs.py) lignes 21, 22 et 28 : 15 min à 40 EUR/h, puis conversion en USD |
| Configuration recommandée : **quorum 2-sur-3 du TD 2** (gpt-oss-120b, north-mini-code:free, qwen3.8-27b) | [decision.md](decision.md) ligne 56 ; ligne 4 du tableau, [configuration-table.csv](configuration-table.csv) ligne 5 | — |
| Contrôle : **le vote, k = 2**. Sans majorité, la question va à un analyste | [decision.md](decision.md), section « Recommendation and its check » ; le vote est `vote_k_sur_n` de [../skeleton-multi-llm-en.py](../skeleton-multi-llm-en.py) | — |
| Résultats : **16 of 20** justes, **0 of 20** faux, **4 of 20** sans réponse | [configuration-table.csv](configuration-table.csv) ligne 5, colonnes `correct`, `incorrect`, `abstentions` ; détail par question dans [configuration-table-per-question.csv](configuration-table-per-question.csv), colonne `line4` ; reconstruit par `python td3/build_table.py` | Les valeurs de 120b (traces-td1.csv lignes 2 à 121), de north (lignes 252 à 414) et de qwen (lignes 415 à 567) ; le vote ne lit pas la référence, le résultat est ensuite comparé à [../reference-td1.csv](../reference-td1.csv) |
| Coût des appels, **API-équivalent : N/A**. Part connue : **0.00143790 USD par question**, couverture **40/60** | [configuration-table.csv](configuration-table.csv) ligne 5, colonnes `api_equivalent_usd_ex_tax` (N/A), `known_subtotal_usd_ex_tax` (0.028758) et `coverage` (40/60) ; imprimé par `python td3/analysis.py` (section « La part N/A de la ligne 4 ») | **Tokens** : 120b, [../traces-td1.csv](../traces-td1.csv) lignes 2 à 121 (20 appels, 12 814 en entrée, 4 957 en sortie) ; qwen, lignes 415 à 567 (20 appels, 12 598 en entrée, 2 733 en sortie). **Prix datés** : [day-prices.csv](day-prices.csv) ligne 2 (120b, 0.33 / 0.71, 2026-12-02) et ligne 4 (qwen, 0.80 / 4.00, 2026-12-02). **Calcul** : (12 814 x 0.33 + 4 957 x 0.71 + 12 598 x 0.80 + 2 733 x 4.00) / 1 000 000 = 0.028758 USD, puis / 20 = 0.00143790 USD. North : [day-prices.csv](day-prices.csv) ligne 5, sans prix, donc N/A |
| Coût des appels, **dépense réelle : 0.000000 USD** | [configuration-table.csv](configuration-table.csv) ligne 5, colonnes `actual_spend_usd_ex_tax` et `actual_spend_evidence` (offre gratuite Groq, route `:free` d'OpenRouter) | Jamais additionnée à l'API-équivalent |
| Coût total par question : **2.1744 + x USD** (x = part inconnue de north) | `python td3/analysis.py`, section « Point de bascule 1 » (membre de gauche de l'équation) ; [analysis.md](analysis.md) section 1 | 0.00143790 (appels connus) + 0/20 x 71.84 + 4/20 x 10.865 = 0.0014 + 0 + 2.1730 |
| Point de bascule : **E\* = 14.49 USD** par erreur (x = 0), quorum contre gpt-oss-20b seul | `python td3/analysis.py`, section « Point de bascule 1 » ; [analysis.md](analysis.md) section 2 | Ligne 1 : [configuration-table.csv](configuration-table.csv) ligne 2 (0.00019798 USD par question, 3 of 20 faux) ; ligne 4 : ligne 5 du même fichier ; A = 10.865 USD |
| Le N/A ne renverse pas la décision tant que north coûte moins de **12 537 USD par million de tokens** | `python td3/analysis.py`, section « Point de bascule 2 » | Tokens de north : [../traces-td1.csv](../traces-td1.csv) lignes 252 à 414 (11 194 en entrée, 2 529 en sortie) |
| Intervalle à 95 % des faux du quorum : **0.0 % à 16.1 %** (0 of 20) | `python td3/analysis.py`, section « Incertitude » ; fonction `wilson`, [analysis.py](analysis.py) ligne 105, testée contre les valeurs de l'énoncé | n = 20, z = 1.96, 0 faux ([configuration-table.csv](configuration-table.csv) ligne 5) |
| Intervalle à 95 % des abstentions du quorum : **8.1 % à 41.6 %** (4 of 20) | `python td3/analysis.py`, section « Incertitude » | n = 20, z = 1.96, 4 sans réponse |
| Borne haute : **11.58 USD par question** d'erreurs. Le quorum reste devant le 20b seul si son vrai taux de faux est sous **12.0 %** : la recommandation **ne tient pas** à la borne haute sur 20 questions | `python td3/analysis.py`, section « Incertitude » ; [analysis.md](analysis.md) section 3 | 0.1611 x 71.84 ; total de la ligne 1 à ses fréquences observées : 10.7764 USD |
| Ce que le travail ne couvre pas | [analysis.md](analysis.md) section 5 (8 limites) | — |

## Vérification des liens, par un membre d'une autre paire

À remplir avant le commit : la personne suit au moins trois liens ci-dessus et vérifie que la valeur affichée sur la slide est bien celle qu'elle y trouve.

| Vérifié par | Lien suivi | Valeur trouvée | Conforme |
|---|---|---|---|
| Casimir (paire B) | Coût d'une erreur : [decision.md](decision.md) ligne 25, et `python td3/decision_costs.py` | 71.84 USD aux deux endroits (66.12 EUR x 1.0865) | oui |
| Casimir (paire B) | Résultats et part connue des appels : [configuration-table.csv](configuration-table.csv) ligne 5 | `correct` 16, `incorrect` 0, `abstentions` 4, `known_subtotal_usd_ex_tax` 0.028758, `coverage` 40/60 | oui |
| Casimir (paire B) | Prix datés : [day-prices.csv](day-prices.csv) lignes 2 et 4 | 120b 0.33 / 0.71 et qwen 0.80 / 4.00 USD par million, datés du 2026-12-02, source console.groq.com/docs/models | oui |
