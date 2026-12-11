# Relecture croisée : la paire C relit la paire A

- **Relecteur** : Yohann (paire C)
- **Travail relu** : le tableau de Simon (paire A), [configuration-table.csv](configuration-table.csv) et [configuration-table-modified.csv](configuration-table-modified.csv), produits par [build_table.py](build_table.py) au commit `af89d23`
- **Méthode** : recalcul indépendant depuis [../traces-td1.csv](../traces-td1.csv) et [day-prices.csv](day-prices.csv), sans utiliser `build_table.py`. Pour chaque modèle : somme des `tokens_prompt` et `tokens_completion` des appels en HTTP 200, puis (entrée x prix d'entrée + sortie x prix de sortie) / 1 000 000. Les `tokens_reasoning` ne sont pas ajoutés, car ils sont déjà dans `tokens_completion` sur Groq.

## Ce qui a été recalculé

### Ligne 1, gpt-oss-20b seul (ligne de coût recalculée en entier)

| Élément | Recalcul paire C | Tableau paire A |
|---|---:|---:|
| `attempts` (traces-td1.csv, lignes 122 à 251, cell_id `groq:openai/gpt-oss-20b:*`) | 21 | 21 |
| `access_failures` (C20, HTTP 429, ligne 247) | 1 | 1 |
| `known_usage_attempts` = `costed_attempts` | 20 | 20 |
| `input_tokens` | 12 814 | 12 814 |
| `output_tokens` | 4 948 | 4 948 |
| Coût API-équivalent, prix du 02/12/2026 (0.17 / 0.36) | (12 814 x 0.17 + 4 948 x 0.36) / 1 000 000 = 0.003960 USD | 0.003960 |
| Par question (/ 20) | 0.00019798 USD | 0.00019798 |
| Bons / faux / sans réponse | 17 / 3 / 0 | 17 / 3 / 0 |

Un appel à la main : C05, gpt-oss-20b, ligne 143 de traces-td1.csv (cell_id `groq:openai/gpt-oss-20b:C05`), 638 tokens en entrée et 143 en sortie (dont 55 de raisonnement, déjà inclus) : (638 x 0.17 + 143 x 0.36) / 1 000 000 = (108.46 + 51.48) / 1 000 000 = **0.00015994 USD**.

### Contrôles complémentaires

- **Ligne 2 (120b seul)** : 12 814 / 4 957 tokens, 0.007748 USD, soit 0.00038740 par question. Identique au tableau.
- **Sous-totaux connus des quorums** : ligne 4 = 120b + qwen = 0.007748 + 0.021010 = 0.028758, identique. Ligne 5 = 120b + 20b = 0.007748 + 0.003960 = 0.011708, identique. Cas modifié : ligne 4 = qwen seul = 0.021010, ligne 5 = 20b seul = 0.003960, identiques.
- **Ligne 6 (routage)** : [analysis.py](analysis.py) recalcule le coût depuis les tokens, avec 4 questions sur le 120b et 16 sur le 20b. Il trouve 0.00024720 USD par question, identique.
- **Ligne 3 (modèle du jour)** : 18 bons, 2 faux (C18, C19), 0 sans réponse, 12 958 / 2 527 tokens, 0 appel chiffrable sur 20, coût N/A. Identique.
- **Sommes** : bons + faux + sans réponse = 20 sur les 7 lignes des deux tableaux. C'est vérifié par `analysis.py`, qui s'arrête sinon.

## Ce qui a été trouvé

1. **Tous les chiffres de coût et de résultat recalculés sont exacts.** Aucun écart sur les lignes 1, 2, 3, 4, 5 et 6.
2. **Cas modifié, ligne 2 : la colonne `nature` est vide.** Elle devrait être remplie, par exemple `real (modified case)`.
3. **Cas modifié, ligne 2 : la preuve des 20 appels refusés renvoie à « HTTP status in the trace ».** Or ces HTTP 404 ne figurent dans aucune trace : ils viennent du fait modifié du jour. La preuve devrait citer [modified-case-en.md](modified-case-en.md), section « The fact that changes ».

## Ce qui a été corrigé

Les points 2 et 3 ont été signalés à Simon, qui est propriétaire de `build_table.py`. La correction est à faire dans son script, pour que le tableau reste reconstruit par la commande du README. Statut : _à compléter après la correction (commit)_.
