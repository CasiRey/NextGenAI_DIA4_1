# TD 3, étape 3 : l'analyse (paire C)

Tous les chiffres de cette page sont imprimés par un seul script, depuis la racine du dépôt, sans réseau ni clé API :

```bash
python td3/analysis.py
```

Le script lit [configuration-table.csv](configuration-table.csv), [configuration-table-modified.csv](configuration-table-modified.csv), [configuration-table-per-question.csv](configuration-table-per-question.csv), [../traces-td1.csv](../traces-td1.csv) et [day-prices.csv](day-prices.csv). Les seuls paramètres saisis sont les coûts du cas d'usage, fixés dans [decision.md](decision.md) : **chiffre montré au client, E = 200 USD par erreur, A = 2 USD par abstention**. Le script vérifie aussi que chaque ligne totalise 20 questions et qu'il retrouve les intervalles de Wilson donnés dans l'énoncé.

Formule utilisée (Lecture 3, slides 30 à 32) :

```
coût total par question = coût des appels par question
                        + (faux / 20) x E
                        + (sans réponse / 20) x A
```

## 1. Coût total par question, données du jour

| Ligne | Configuration | Appels / question (USD HT) | Faux | Sans réponse | Erreurs + abstentions / question | Total / question |
|---|---|---:|---:|---:|---:|---:|
| 1 | gpt-oss-20b seul | 0.00019798 | 3 of 20 | 0 of 20 | 30.0000 | 30.0002 |
| 2 | gpt-oss-120b seul | 0.00038740 | 0 of 20 | 0 of 20 | 0.0000 | 0.0004 |
| 3 | modèle du jour seul | N/A | 2 of 20 | 0 of 20 | 20.0000 | N/A |
| 4 | quorum 2-sur-3 du TD 2 | N/A | 0 of 20 | 4 of 20 | 0.4000 | N/A |
| 5 | quorum 2-sur-3 du jour | N/A | 0 of 20 | 0 of 20 | 0.0000 | N/A |
| 6 | règle de routage du TD 2 | 0.00024720 | 0 of 20 | 0 of 20 | 0.0000 | 0.0002 |
| 7 | quorum 3-sur-5 du TD 2 | N/A | 0 of 20 | 5 of 20 | 0.5000 | N/A |

Les lignes 3, 4, 5 et 7 appellent au moins un modèle `:free` qui n'a pas de prix daté pour le même modèle. Leur coût des appels est donc **N/A**, et leur total aussi. On donne seulement la part des erreurs et des abstentions. Parmi les configurations dont le coût est connu, la ligne 6 a le total le plus bas.

## 2. Les points de bascule

### Point de bascule 1 : le coût d'une erreur E, ligne 1 contre ligne 6

On cherche la valeur de E pour laquelle le 20b seul (ligne 1) et la règle de routage (ligne 6) coûtent autant au total.

```
0.00019798 + 3/20 x E + 0/20 x 2 = 0.00024720 + 0/20 x E + 0/20 x 2
3/20 x E = 0.00004922
E* = 0.000328 USD
```

**Sous 0.000328 USD par erreur, le 20b seul est moins cher. Au-dessus, c'est la règle de routage.** Notre cas d'usage (200 USD par erreur) est très au-dessus, plus de 600 000 fois E*. La règle de routage coûte 0.00004922 USD de plus par question et évite 3 réponses fausses sur 20 : elle est rentable dès qu'une erreur coûte quelque chose.

### Point de bascule 2 : le prix du 20b, ligne 2 contre ligne 6

Les lignes 2 et 6 ont le même résultat : 0 faux et 0 sans réponse sur 20. **Le coût d'une erreur ne peut donc pas les départager** (l'équation demanderait de diviser par zéro). Le nombre qui bouge est alors le prix des appels.

La règle envoie 4 questions au 120b (C02, C08, C09, C11) et 16 au 20b. Le script recalcule le coût de la ligne 6 directement depuis les tokens des traces, aux prix du jour :

- 120b, 4 questions : 0.00199722 USD
- 20b, 16 questions : 0.00294670 USD
- total : 0.00024720 USD par question, identique au tableau

On multiplie le prix du 20b par k et on cherche quand la ligne 6 coûte autant que la ligne 2 :

```
(0.00199722 + k x 0.00294670) / 20 = 0.00038740
k* = 1.952
```

**La règle de routage reste moins chère que le 120b seul tant que le prix du 20b reste sous 1.95 fois le prix du jour**, soit environ 0.33 / 0.70 USD par million de tokens. Au-delà, le 120b seul donne le même résultat sur nos 20 questions pour moins cher.

## 3. L'incertitude

Une fréquence mesurée sur 20 questions n'est pas le vrai taux. Intervalles de Wilson à 95 % (n = 20, z = 1.96) :

| Ligne | Faux | Taux observé | Intervalle à 95 % |
|---|---:|---:|---|
| 1 | 3 of 20 | 15.0 % | 5.2 % à 36.0 % |
| 2 | 0 of 20 | 0.0 % | 0.0 % à 16.1 % |
| 6 | 0 of 20 | 0.0 % | 0.0 % à 16.1 % |

**La décision relue à la borne haute.** Notre décision utilise le taux de faux de la ligne 6 : 0 of 20, mais le vrai taux peut aller jusqu'à 16.1 %. À ce taux, le coût des erreurs est 0.161 x 200 = **32.23 USD par question**, et le total de la ligne 6 monte à 32.2263 USD par question. C'est plus que la ligne 1 à sa fréquence observée (30.0002 USD par question).

Exprimé comme un point de bascule sur la fréquence : la ligne 6 reste devant la ligne 1 tant que son vrai taux de faux reste sous **15.0 %**. La borne haute (16.1 %) dépasse ce seuil, et les deux intervalles se chevauchent (0.0 % à 16.1 % contre 5.2 % à 36.0 %). **Sur ces seules 20 questions, la recommandation ne tient pas à la borne haute.** Notre résultat observé est cohérent avec une règle de routage meilleure que le 20b seul, mais 20 questions ne suffisent pas à le prouver. La recommandation doit donc s'accompagner d'un contrôle déterministe sur chaque chiffre montré au client, et la trancher demanderait plus de questions que ces 20.

## 4. Le cas modifié du jour : gpt-oss-120b retiré

Avec les mêmes E et A, sur [configuration-table-modified.csv](configuration-table-modified.csv) :

| Ligne | Appels / question | Faux | Sans réponse | Total / question |
|---|---:|---:|---:|---:|
| 1 | 0.00019798 | 3 of 20 | 0 of 20 | 30.0002 |
| 2 | 0.00000000 | 0 of 20 | 20 of 20 | 2.0000 |
| 6 | 0.00014734 | 0 of 20 | 4 of 20 | 0.4001 |

Les lignes 3, 4, 5 et 7 restent N/A.

Point de bascule du cas modifié, ligne 1 contre ligne 6 :

```
0.00019798 + 3/20 x E + 0/20 x 2 = 0.00014734 + 0/20 x E + 4/20 x 2
E* = 2.6663 USD
```

Sans le 120b, la règle de routage abstient sur ses 4 questions de la famille F2. Le point de bascule passe de 0.000328 USD à **2.67 USD** par erreur : sous ce seuil, le 20b seul redevient moins cher. Notre cas d'usage (200 USD) reste au-dessus, donc la ligne 6 reste la configuration chiffrée la moins chère. Pour notre cas d'usage, **le retrait du 120b coûte 0.4001 - 0.0002 = 0.3999 USD par question**, c'est-à-dire presque entièrement le coût des 4 abstentions traitées à la main.

## 5. Les limites

Ce que ce travail ne couvre pas :

1. **Les 20 questions ne sont ni indépendantes ni tirées du trafic réel.** Elles forment un banc d'essai fixe, regroupé en familles, sur une seule base SQLite. Aucune conclusion ne se généralise à d'autres questions ou à une autre base.
2. **Les valeurs de référence n'existent que sur ce banc d'essai.** En production, une nouvelle question n'a pas de référence. Le taux de faux ne peut pas être mesuré de la même façon : il faut un contrôle déterministe ou un quorum, et une relecture humaine d'un échantillon.
3. **Les lignes du modèle du jour sont rejouées** ([traces-day-model.csv](traces-day-model.csv), `nature = replay`). Elles gardent les compteurs du run qui les a produites et ne sont pas une consommation du jour.
4. **20 questions ne donnent ni un taux d'erreur général, ni un classement permanent des modèles, ni une borne d'erreur garantie par un quorum.** Les intervalles de la section 3 vont jusqu'à 16.1 % pour 0 faux, et jusqu'à 36.0 % pour 3 faux.
5. **Les modèles `:free` n'ont pas de prix daté pour le même modèle.** Les lignes 3, 4, 5 et 7 ont un coût N/A et une couverture partielle. Leur sous-total connu n'est pas leur coût, et ne se projette pas sur un an.
6. **Les coûts d'une erreur (200 USD) et d'une abstention (2 USD) sont des hypothèses du sous-groupe**, pas des chiffres donnés par un métier. Le point de bascule 1 montre que la décision ne change pas tant qu'une erreur coûte plus de 0.000328 USD (2.67 USD dans le cas modifié).
7. **Les prix sont ceux du 02/12/2026** ([day-prices.csv](day-prices.csv)). Le point de bascule 2 montre que la ligne 6 perd son avantage sur la ligne 2 si le prix du 20b dépasse 1.95 fois ce prix.
8. **Le coût du contrôle déterministe** exigé par le cas d'usage n'est pas compté dans les appels de la ligne 6.
