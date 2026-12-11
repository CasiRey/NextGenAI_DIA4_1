# TD 3, étape 3 : l'analyse (paire C)

Tous les chiffres de cette page sont imprimés par un seul script, depuis la racine du dépôt, sans réseau ni clé API :

```bash
python td3/analysis.py
```

**Ce que le script lit :**
- le tableau de la paire A : [configuration-table.csv](configuration-table.csv) et [configuration-table-modified.csv](configuration-table-modified.csv) ;
- les tokens de `cohere/north-mini-code:free`, dans [../traces-td1.csv](../traces-td1.csv) ;
- les coûts du cas d'usage de la paire B. Le script reprend les constantes de [decision_costs.py](decision_costs.py) et la même requête sur `data/boutique.sqlite`, sans retaper aucun montant.

Le script vérifie aussi que chaque ligne totalise 20 questions et qu'il retrouve les intervalles de Wilson donnés dans l'énoncé.

**La décision analysée** est celle de [decision.md](decision.md) :
- **cas d'usage** : chiffre montré au client ;
- **E = 71.84 USD** par erreur, **A = 10.87 USD** par abstention ;
- **configuration recommandée** : la ligne 4, le quorum 2-sur-3 du TD 2 (gpt-oss-120b, cohere/north-mini-code:free, qwen/qwen3.8-27b).

```
coût total par question = coût des appels par question + (faux / 20) x E + (sans réponse / 20) x A
```

## 1. La part N/A de la configuration recommandée

Le coût des appels de la ligne 4 est N/A, parce que `cohere/north-mini-code:free` n'a pas de prix daté pour ce modèle exact. On n'emprunte pas le prix d'un modèle voisin. On sépare donc le coût en deux parts :

- **Part connue** (120b et qwen, aux prix du 02/12/2026) : sous-total 0.028758 USD / 20 = **0.00143790 USD par question**. Couverture : 40/60.
- **Part inconnue, notée x** : les 20 appels à north ([../traces-td1.csv](../traces-td1.csv), lignes 252 à 414), soit 11 194 tokens en entrée et 2 529 en sortie. On sait seulement que x ≥ 0.

Le total de la ligne 4 s'écrit donc **2.1744 + x USD par question** : 0.0014 pour les appels connus, 0 pour les erreurs (0 of 20) et 2.1730 pour les abstentions (4 of 20 x 10.87).

## 2. Les points de bascule

### Point de bascule 1 : le coût d'une erreur E, ligne 4 contre ligne 1

On compare le quorum recommandé à gpt-oss-20b seul (ligne 1). C'est la configuration chiffrée la moins chère qui fait des erreurs : 3 of 20.

```
0.00143790 + x + 0/20 x E + 4/20 x 10.865 = 0.00019798 + 3/20 x E + 0/20 x 10.865
3/20 x E = 2.174240 + x
E* = 14.49 + x / 0.15 USD
```

- **Avec x = 0, E* = 14.49 USD.** Quand une erreur coûte moins de 14.49 USD, le 20b seul est moins cher : ses 3 erreurs coûtent moins que les 4 abstentions du quorum. Au-dessus, c'est le quorum.
- Notre cas d'usage (E = 71.84 USD) est environ 5 fois au-dessus de ce seuil.
- Le quorum reste moins cher tant que **x < 8.60 USD par question**.

### Point de bascule 2 : le prix de north-mini-code, ligne 4 contre ligne 1

La même équation, résolue pour le nombre qu'on ne connaît pas, le prix de north :

- x < 8.60 USD par question signifie que les 20 appels coûtent moins de 172.04 USD ;
- cela correspond à un **prix moyen sous 12 537 USD par million de tokens**, sur 13 723 tokens.

Le modèle payant le plus cher du tableau, qwen/qwen3.8-27b, coûte 0.80 / 4.00 USD par million ([day-prices.csv](day-prices.csv)). **Le N/A ne peut donc pas renverser la décision**, sauf si north était facturé des milliers de fois plus cher que les autres modèles.

Note : la ligne 2 (gpt-oss-120b seul, 0 of 20 faux, 0 of 20 sans réponse) n'est pas départagée par le coût : [decision.md](decision.md) l'écarte, parce qu'un modèle seul sans contrôle n'est pas acceptable pour un chiffre montré au client.

## 3. L'incertitude

Une fréquence mesurée sur 20 questions n'est pas le vrai taux. Intervalles de Wilson à 95 % (n = 20, z = 1.96) :

| Fréquence | Observé | Intervalle à 95 % |
|---|---:|---|
| Ligne 4, faux | 0 of 20 (0.0 %) | 0.0 % à 16.1 % |
| Ligne 4, sans réponse | 4 of 20 (20.0 %) | 8.1 % à 41.6 % |
| Ligne 1, faux | 3 of 20 (15.0 %) | 5.2 % à 36.0 % |

**La décision relue à la borne haute.**
- Le quorum fait 0 faux sur 20, mais son vrai taux de faux peut aller jusqu'à **16.1 %**. À ce taux, le coût des erreurs est 0.1611 x 71.84 = **11.58 USD par question**, et le total de la ligne 4 monte à **13.75 + x USD par question**.
- Avec en plus la borne haute des abstentions (41.6 %), on arrive à 16.10 + x USD par question.
- La ligne 1, à ses fréquences observées, coûte 10.78 USD par question.

Exprimé comme un seuil sur la fréquence (x = 0) : **le quorum reste devant le 20b seul tant que son vrai taux de faux reste sous 12.0 %.** La borne haute (16.1 %) dépasse ce seuil. **Sur ces seules 20 questions, la recommandation ne tient donc pas à la borne haute.**

Le résultat observé (0 faux contre 3) va dans le sens du quorum, mais 20 questions ne suffisent pas à le prouver, et les intervalles se chevauchent (0.0 à 16.1 % contre 5.2 à 36.0 %). Un consensus faux reste possible (TD 2). C'est pourquoi [decision.md](decision.md) envoie chaque abstention à un analyste et prévoit en production le suivi du taux d'abstention et l'audit d'un échantillon contre une requête SQL de référence.

## 4. Le cas modifié du jour : gpt-oss-120b retiré

Avec les mêmes E et A, sur [configuration-table-modified.csv](configuration-table-modified.csv), la ligne 4 passe de 4 à **9 of 20** sans réponse, et toujours 0 of 20 faux. Le 120b ne vote plus : une question n'a de réponse que si north et qwen donnent la même valeur.

```
0.00105050 + x + 0/20 x E + 9/20 x 10.865 = 0.00019798 + 3/20 x E + 0/20 x 10.865
E* = 32.60 + x / 0.15 USD
```

- **Le point de bascule passe de 14.49 à 32.60 USD** (avec x = 0). Notre E = 71.84 USD reste au-dessus : face au 20b seul, le quorum reste moins cher tant que x < 5.89 USD par question.
- **Si la ligne 4 reste recommandée, le retrait du 120b coûte 2.7159 USD par question** : (4.8903 + x) − (2.1744 + x). La part inconnue x s'annule, car north reçoit les mêmes 20 appels dans les deux tableaux. Ce surcoût vient presque entièrement des 5 abstentions de plus (5/20 x 10.865 = 2.7163), moins les appels au 120b qu'on ne paie plus (0.0004).

## 5. Les limites

Ce que ce travail ne couvre pas :

1. **Les 20 questions ne sont ni indépendantes ni tirées du trafic réel.** C'est un banc d'essai fixe, regroupé en familles, sur une seule base SQLite. Rien ne se généralise à d'autres questions ou à une autre base.
2. **Les valeurs de référence n'existent que sur ce banc d'essai.** En production, une nouvelle question n'a pas de référence, et le taux de faux ne se mesure pas comme ici : il faut le vote, l'audit d'un échantillon contre une requête SQL écrite à la main et le suivi des abstentions.
3. **Les lignes du modèle du jour sont rejouées** ([traces-day-model.csv](traces-day-model.csv), `nature = replay`). Elles gardent les compteurs du run qui les a produites et ne sont pas une consommation du jour.
4. **20 questions ne donnent ni un taux d'erreur général, ni un classement permanent des modèles, ni une borne d'erreur garantie par un quorum.** Le quorum fait 0 of 20 faux, mais son vrai taux peut aller jusqu'à 16.1 %.
5. **Le coût de la configuration recommandée est N/A.** North n'a pas de prix daté : seule la part connue (couverture 40/60) est chiffrée. Le sous-total connu n'est pas le coût du quorum et ne se projette pas sur un an. Le point de bascule 2 borne l'effet de cette inconnue.
6. **E = 71.84 USD et A = 10.87 USD sont des hypothèses du sous-groupe** ([decision.md](decision.md)), pas des chiffres donnés par un métier. La perte de fidélité n'y est pas comptée. Le point de bascule 1 montre que la décision ne change pas tant qu'une erreur coûte plus de 14.49 USD (32.60 USD dans le cas modifié).
7. **Les prix sont ceux du 02/12/2026** ([day-prices.csv](day-prices.csv)), et le taux EUR/USD de [decision_costs.py](decision_costs.py) vient d'une source secondaire.
8. **Le temps de réponse n'est pas pris en compte.** Une abstention renvoyée à un analyste répond plus tard au client, et ce délai ne figure pas dans A.
