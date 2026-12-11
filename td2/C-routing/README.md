# TD 2, étape 3 : la règle de routage (paire C)

Le rapport de séance est [reports/td2.md](../../reports/td2.md) ; ce dossier détaille l'étape 3.

| Fichier | Contenu |
|---|---|
| [atelier-routage.py](../../atelier-routage.py) | Le simulateur adapté à notre règle (à la racine, là où l'énoncé l'appelle) |
| [atelier-routage-original.py](atelier-routage-original.py) | La version d'origine du kit, conservée pour comparaison |
| [routage-avant-td2.jsonl](routage-avant-td2.jsonl) | Sortie de la version d'origine (7 scénarios) |
| [routage-apres-td2.jsonl](routage-apres-td2.jsonl) | Sortie de la version adaptée (9 scénarios) |
| [review-1.md](review-1.md), [review-2.md](review-2.md) | Relectures croisées par les autres paires |

## Rejouer

Depuis la racine du dépôt, sans réseau ni clé :

```bash
python td2/C-routing/atelier-routage-original.py   # avant : 3 ressources fictives
python atelier-routage.py                          # après : nos 5 modèles et notre règle
python atelier-routage.py --scenario "age, payout" # un seul scénario
```

## Taux du TD 1 par famille

Dernière tentative par cellule, correct / questions. Vingt questions donnent une hypothèse pour ce lot, pas un taux d'erreur général.

| Famille | Questions | 120b | 20b | qwen | north | dots |
|---|---|---|---|---|---|---|
| F1 période | C01, C04-C07, C20 | 6/6 | 6/6 | 6/6 | 6/6 | 6/6 |
| F2 âge à une date | C02, C08, C09, C11 | 4/4 | 1/4 | 3/4 | 0/4 | 1/4 |
| F2b âge à la commande | C10 | 1/1 | 1/1 | 0/1 | 0/1 | 1/1 |
| F3 produits | C03, C12-C14 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 |
| Combinées avec l'âge | C15-C19 | 5/5 | 5/5 | 2/5 | 2/5 | 1/5 |

## La règle

Premier modèle : le moins cher selon le portefeuille parmi les modèles à 100 % sur la famille. Coût estimé par requête sur la route payante du même modèle (tokens moyens du TD 1 × prix) : 20b ≈ 0,000034 $, qwen ≈ 0,00021 $, 120b ≈ 0,000245 $. north et Dots n'ont pas de prix documenté et passent après.

| Famille | Premier modèle | Tableau de bord interne | Chiffre client | Versement |
|---|---|---|---|---|
| F1 période, F3 produits | 20b | aucun contrôle | 2-sur-3, abstention → revue humaine | requête de référence déterministe + revue humaine |
| F2 âge | 120b (seul à 4/4) | 2-sur-3 | 2-sur-3, abstention → revue humaine | requête de référence déterministe + revue humaine |
| F2b et combinées avec l'âge | 20b, 120b en repli | 2-sur-3 | 2-sur-3, abstention → revue humaine | requête de référence déterministe + revue humaine |

« Aucun contrôle » n'apparaît que pour un tableau de bord interne ET une famille sans erreur au TD 1. Repli : modèle éligible suivant ; sinon attente de la recharge gratuite si la demande peut attendre (disponibilité revérifiée au réveil) ; sinon route payante de 120b dans le budget ; sinon abstention.

## Ce qui a changé dans le simulateur

- `RESOURCES` : les 5 modèles du TD 1 et la route payante de 120b, chacun avec les familles où il a fait 100 % au TD 1.
- `required_check(family, use)` : nouvelle fonction qui applique le tableau ci-dessus.
- `choose` : ne retient que les modèles éligibles sur la famille, les classe par prix, et cite les cellules du TD 1 dans chaque `reason`. L'ordre des branches est celui du kit.

## Priorité de `choose`

`choose` teste dans l'ordre : (1) capacité incluse disponible (`available` et `cash == 0`), (2) attente d'une recharge gratuite, (3) route payante, (4) abstention. Un abonnement disponible a `cash = 0` et passe donc avant l'attente d'une ressource gratuite, même si celle-ci se recharge avant l'échéance : il est déjà payé, répond tout de suite, sans risque de trouver le quota toujours épuisé au réveil. On inverserait cette priorité si l'allocation de l'abonnement était rare (plafond partagé presque atteint, capacité réservée aux urgences) : pour une demande qui peut attendre, il vaudrait mieux attendre la recharge gratuite.

## Limites

- Le vote 2-sur-3 contient qwen (Groq) : quand Groq est épuisé, le contrôle prévu n'est pas disponible non plus ; le simulateur ne vérifie que le premier modèle.
- La route payante de 120b n'a pas été appelée au TD 1.
- Les coûts par requête sont estimés, pas mesurés.
