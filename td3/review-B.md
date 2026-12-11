# Relecture croisée : la paire B relit la paire C

- **Relecteurs** : Casimir et Lavinia (paire B)
- **Travail relu** : le point de bascule, l'intervalle de Wilson et la borne haute de la paire C, dans [analysis.md](analysis.md) et [slide3-sources.md](slide3-sources.md), au commit `f811e05`
- **Méthode** : recalcul indépendant, sans utiliser `analysis.py`. Les entrées sont lues directement :
  - [configuration-table.csv](configuration-table.csv) et [configuration-table-modified.csv](configuration-table-modified.csv), pour les résultats et les coûts d'appels ;
  - [../traces-td1.csv](../traces-td1.csv), pour les tokens de north ;
  - E et A, recalculés depuis les hypothèses de [decision.md](decision.md).

## Entrées

- E = (80 min / 60 x 40 EUR + 10 % x 127.88 EUR) x 1.0865 = **71.8413 USD**
- A = 15 min / 60 x 40 EUR x 1.0865 = **10.865 USD**
- Ligne 1 (20b seul) : 0.00019798 USD par question d'appels, 3 of 20 faux, 0 sans réponse
- Ligne 4 (quorum 2-sur-3 du TD 2) : part connue des appels 0.028758 / 20 = 0.00143790 USD par question, 0 of 20 faux, 4 of 20 sans réponse, plus x (north, N/A)

## Ce qui a été recalculé

| Chiffre | Calcul de la paire B | Paire C | Conforme |
|---|---|---:|---|
| Total de la ligne 4 | 0.00143790 + 0 + 4/20 x 10.865 = 2.1744 + x | 2.1744 + x | oui |
| Point de bascule 1 (E\*), données du jour | (2.17444 - 0.00019798) / (3/20) = 14.4949 | 14.49 | oui |
| E\*, cas modifié (ligne 4 : 11 / 0 / 9, appels connus 0.021010 / 20) | (0.00105050 + 9/20 x 10.865 - 0.00019798) / (3/20) = 32.6007 | 32.60 | oui |
| Prix de north qui renverserait la décision | x max = 3/20 x 71.8413 + 0.00019798 - 2.17444 = 8.6020 USD par question ; tokens de north 11 194 + 2 529 (traces-td1.csv, HTTP 200), soit 0.00068615 M par question ; 8.6020 / 0.00068615 = 12 537 USD par million | 12 537 | oui |
| Wilson, 0 of 20 | z² / (n + z²) = 3.8416 / 23.8416 = 0.1611 → 0.0 % à 16.1 % | 0.0 % à 16.1 % | oui |
| Wilson, 4 of 20 | 8.1 % à 41.6 % | 8.1 % à 41.6 % | oui |
| Coût des erreurs à la borne haute | 0.16113 x 71.8413 = 11.58 USD par question ; total 13.75 + x | 11.58 ; 13.75 + x | oui |
| Taux de faux qui égalise le quorum et le 20b seul | (10.7764 - 2.1744) / 71.8413 = 11.97 % | 12.0 % | oui |

## Ce qui a été trouvé

1. **Tous les chiffres de la paire C sont exacts.** Aucun écart, avec les mêmes arrondis.
2. **La méthode est correcte.**
   - Le coût d'une erreur ne départage pas le quorum et le 120b seul (0 faux chacun). Le point de bascule 1 compare donc le quorum au 20b seul, comme le demande l'énoncé.
   - La part N/A de north est gardée comme une inconnue x, et jamais remplacée par 0.
3. **Un écart sur la slide 3 de la paire B, pas chez la paire C.** La slide affichait 11.57 et 13.74 USD au lieu de 11.58 et 13.75 (arrondi fait sur 0.161 au lieu de 0.16113).

## Ce qui a été corrigé

- **Slide 3 ([slides/slides.md](slides/slides.md))** : 11.58 et 13.75 USD. Ajout du total 2.17 + x, du seuil de prix de north et du seuil de 12.0 %, pour suivre [slide3-sources.md](slide3-sources.md).
- **Rien à corriger chez la paire C.**
