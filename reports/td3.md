# TD 3 : chiffrer et décider

Séance du 11/12/2026. Rapport commencé pendant la séance, à terminer avant le 13/12/2026 à 23:59.

## Travail réalisé

- **Tableau des configurations** aux prix du jour, avec 7 lignes : [td3/configuration-table.csv](../td3/configuration-table.csv). Il est reconstruit par `python td3/build_table.py`, et le calcul d'un appel fait à la main est dans [td3/README.md](../td3/README.md).
- **Décision** pour un chiffre montré au client : [td3/decision.md](../td3/decision.md).
- **Analyse** : point de bascule, intervalle de Wilson et limites, dans [td3/analysis.md](../td3/analysis.md).
- **Relectures croisées** : [review-A.md](../td3/review-A.md), [review-B.md](../td3/review-B.md) et [review-C.md](../td3/review-C.md).
- **Chiffres de la slide 3 reliés à leur preuve** : [td3/slide3-sources.md](../td3/slide3-sources.md).

## Contributions

| Paire | Membre | Étape |
|---|---|---|
| A, coûts | Simon | Étape 1 : tableau, `build_table.py`, cas modifié (`--withdrawn-120b`), relecture de B |
| B, résultats et décision | Casimir | Étape 2 : `decision.md`, `decision_costs.py`, slides, relecture de C |
| C, analyse | Yohann | Étape 3 : `analysis.py`, `analysis.md`, `slide3-sources.md`, relecture de A |

## Exemples rejoués

Les 20 lignes du modèle du jour (inclusionai/ling-3.0-flash-sante:free) sont **rejouées** : [td3/traces-day-model.csv](../td3/traces-day-model.csv), `nature = replay`, run du 2026-09-25. Elles ne représentent pas une consommation du jour. Le cas modifié du jour (retrait de gpt-oss-120b, HTTP 404) est **simulé** à partir de nos traces, sans aucun nouvel appel réseau.

## À compléter après la séance

Résultats et échecs (avec liens), causes observées, hypothèses, limites, cas modifié du jour et prochaines étapes.
