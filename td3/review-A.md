# Relecture croisée : la paire A relit la paire B

- **Relecteur** : Simon (paire A)
- **Travail relu** : la décision de Casimir (paire B), [decision.md](decision.md) et [decision_costs.py](decision_costs.py), au commit `746241a`
- **Méthode** : recalcul à la main, sans `decision_costs.py`, des coûts d'une erreur et d'une abstention, puis du coût total par question de la configuration recommandée et de deux autres configurations. Les résultats (faux, sans réponse) et les coûts des appels sont relus dans [configuration-table.csv](configuration-table.csv).

## Ce qui a été recalculé

### Les deux coûts du cas d'usage (chiffre montré au client)

| Élément | Recalcul paire A | decision.md |
|---|---|---|
| Abstention | 15 min x 40 EUR/h = 10.00 EUR ; x 1.0865 = **10.865 USD** | 10.00 EUR, 10.87 USD |
| Erreur, temps | (20 + 60) min x 40 EUR/h = 53.33 EUR | 53.33 EUR |
| Erreur, bon d'achat | 10 % x 127.8846 EUR (panier moyen non arrondi, `BASKET_SQL` sur data/boutique.sqlite) = 12.79 EUR | 12.79 EUR |
| Erreur, total | 53.333 + 12.788 = 66.12 EUR ; x 1.0865 = **71.8413 USD** | 66.12 EUR, 71.84 USD |

### La décision recommandée : quorum 2-sur-3 du TD 2 (ligne 4)

Entrées lues dans [configuration-table.csv](configuration-table.csv) ligne 5 : 0 faux sur 20, 4 sans réponse sur 20, coût API-équivalent N/A, sous-total connu 0.028758 USD, couverture 40/60.

```
part des erreurs      = 0/20 x 71.84           = 0.0000 USD par question
part des abstentions  = 4/20 x 10.865          = 2.1730 USD par question
appels                = N/A (north sans prix) ; part connue 0.028758 / 20 = 0.00143790 USD
total                 = N/A  (part connue : 0.00143790 + 0 + 2.1730 = 2.1744 USD)
```

Résultat : **identique** à decision.md (part d'abstention 2.1730, total N/A).

### Deux autres lignes du tableau de décision

- **gpt-oss-20b seul (ligne 1)** : part des erreurs 3/20 x 71.8413 = 10.7762 ; total 0.00019798 + 10.7762 + 0 = **10.7764 USD** par question. decision.md : 10.7762 et 10.7764. Identique.
- **Règle de routage (ligne 6)** : 0.00024720 + 0 + 0 = **0.00024720 USD** par question. decision.md : 0.0002. Identique.

### La recommandation suit-elle les chiffres ?

Parmi les configurations dont le coût est connu, le total le plus bas est celui de la **règle de routage** (0.00024720 USD), devant gpt-oss-120b seul (0.00038740 USD). decision.md recommande le quorum 2-sur-3, dont le total est N/A, et l'argumente : pour un client, la règle ajoute ce même quorum comme contrôle, et un modèle seul sans contrôle n'est pas acceptable. Cet écart avec le chiffre le plus bas est donc argumenté, comme l'exige le barème (C1.2 c). Le contrôle est nommé : le vote k = 2, et un analyste si le vote abstient.

## Ce qui a été trouvé

1. **Affirmation inexacte** dans « Why not the other configurations » : gpt-oss-120b seul y est qualifié de *cheapest* (0.0004 USD par question). La règle de routage est moins chère : 0.00024720 contre 0.00038740 USD par question ([configuration-table.csv](configuration-table.csv) lignes 3 et 7). Une affirmation inexacte met l'élément C1.2 à zéro.
2. **Arrondis incohérents** : la formule de decision.md affiche 71.84 et 10.87 USD, mais les parts du tableau sont calculées avec 71.8413 et 10.865. Avec 10.87, un correcteur trouve 4/20 x 10.87 = 2.1740, et non 2.1730. Même problème pour la ligne 1 (3/20 x 71.84 = 10.7760, contre 10.7762 dans le tableau).
3. **Taux de change** : il vient d'une source secondaire datée du 2026-12-07. C'est écrit dans decision.md, donc acceptable. À remplacer par le taux BCE si l'équipe a le temps.
4. Aucun écart sur les résultats (x of 20), qui sont repris exactement du tableau de la paire A.

## Ce qui a été corrigé

- Point 1 : demander à Casimir d'écrire *the cheapest single model* ou *cheaper than the 2-of-3 quorum*, et de citer la règle de routage comme la moins chère des configurations chiffrées. Statut : _à compléter avec le hash du commit de correction_.
- Point 2 : afficher dans la formule les valeurs non arrondies utilisées par le script (71.8413 et 10.865 USD), ou arrondir à 2 décimales avant le calcul. Statut : _à compléter avec le hash du commit de correction_.
