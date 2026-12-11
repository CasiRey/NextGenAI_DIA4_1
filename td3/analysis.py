"""TD 3, paire C : point de bascule, incertitude (Wilson 95 %), relecture à la borne haute.

Lancer depuis la racine du dépôt, sans réseau ni clé API :

    python td3/analysis.py

Aucun chiffre n'est tapé ici. Le script lit :
- td3/configuration-table.csv et td3/configuration-table-modified.csv (paire A) ;
- traces-td1.csv, pour les tokens de cohere/north-mini-code:free ;
- td3/decision_costs.py et data/boutique.sqlite (paire B), pour le coût d'une erreur
  et d'une abstention : mêmes constantes et même requête que decision_costs.py.

La configuration analysée est celle que recommande td3/decision.md : la ligne 4,
quorum 2-sur-3 du TD 2 (gpt-oss-120b, cohere/north-mini-code:free, qwen/qwen3.8-27b).
"""

import csv
import importlib.util
import math
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TD3 = ROOT / "td3"
N = 20
Z = 1.96
RECOMMENDED_LINE = 4     # td3/decision.md, "Recommendation and its check"
ALTERNATIVE_LINE = 1     # gpt-oss-20b seul : la configuration chiffrée la moins chère qui fait des erreurs
UNPRICED_MODEL = "cohere/north-mini-code:free"


# ---------------------------------------------------------------- lecture

def use_case_costs():
    """Coût d'une erreur et d'une abstention en USD, recalculés avec les constantes de decision_costs.py."""
    spec = importlib.util.spec_from_file_location("decision_costs", TD3 / "decision_costs.py")
    dc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dc)
    basket = sqlite3.connect(ROOT / "data" / "boutique.sqlite").execute(dc.BASKET_SQL).fetchone()[0]
    abst = dc.ABSTENTION_MIN / 60 * dc.HOURLY_RATE_EUR * dc.EUR_USD
    err = ((dc.CLAIM_MIN + dc.FIX_MIN) / 60 * dc.HOURLY_RATE_EUR + dc.GESTURE_SHARE * basket) * dc.EUR_USD
    return err, abst


def read_table(path):
    rows = {}
    with open(path, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            cost = r["api_equivalent_per_question_usd_ex_tax"]
            sub = r["known_subtotal_usd_ex_tax"]
            row = {
                "line": int(r["line"]),
                "name": r["configuration"],
                "cost": None if cost.startswith("N/A") or cost == "" else float(cost),
                "known_subtotal": None if sub.startswith("N/A") or sub == "" else float(sub),
                "coverage": r["coverage"],
                "correct": int(r["correct"]),
                "wrong": int(r["incorrect"]),
                "abst": int(r["abstentions"]),
            }
            total = row["correct"] + row["wrong"] + row["abst"]
            if total != N:
                sys.exit(f"{path.name} ligne {row['line']} : {total} questions au lieu de {N}")
            rows[row["line"]] = row
    return rows


def unpriced_tokens(model=UNPRICED_MODEL):
    """Tokens des appels du modèle sans prix (HTTP 200) dans traces-td1.csv, avec les lignes physiques."""
    tin = tout = calls = 0
    first = last = None
    with open(ROOT / "traces-td1.csv", encoding="utf-8", newline="") as f:
        rd = csv.reader(f)
        hdr = next(rd)
        ix = {h: i for i, h in enumerate(hdr)}
        prev = rd.line_num
        for row in rd:
            start, prev = prev + 1, rd.line_num
            if row[ix["model_requested"]] == model and row[ix["http_status"]] == "200":
                tin += int(row[ix["tokens_prompt"]])
                tout += int(row[ix["tokens_completion"]])
                calls += 1
                first = first or start
                last = prev
    return tin, tout, calls, first, last


# ---------------------------------------------------------------- formules

def risk_part(row, e, a, wrong_rate=None, abst_rate=None):
    """(faux/20) x E + (sans réponse/20) x A, avec des taux imposés si on relit à une borne."""
    w = row["wrong"] / N if wrong_rate is None else wrong_rate
    s = row["abst"] / N if abst_rate is None else abst_rate
    return w * e + s * a


def known_calls_per_question(row):
    """Coût des appels par question s'il est connu, sinon la part connue (sous-total / 20)."""
    if row["cost"] is not None:
        return row["cost"]
    return row["known_subtotal"] / N


def wilson(k, n=N, z=Z):
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return max(0.0, centre - half), min(1.0, centre + half)


def check_wilson():
    """Les valeurs de l'énoncé (section 'The uncertainty') doivent sortir à 0,1 point près."""
    expected = {0: (0.0, 16.1), 1: (0.9, 23.6), 2: (2.8, 30.1), 3: (5.2, 36.0)}
    for k, (lo, hi) in expected.items():
        got = wilson(k)
        assert (round(got[0] * 100, 1), round(got[1] * 100, 1)) == (lo, hi), (k, got)


def pct(x):
    return f"{x * 100:.1f} %"


# ---------------------------------------------------------------- analyse

def tipping(rec, alt, e, a, label):
    """Point de bascule rec contre alt. rec a une part d'appels inconnue x (modèle sans prix)."""
    c_rec = known_calls_per_question(rec)
    c_alt = alt["cost"]
    dw = (alt["wrong"] - rec["wrong"]) / N
    # total(rec) = c_rec + x + rec.wrong/20 E + rec.abst/20 A ; total(alt) = c_alt + alt.wrong/20 E + alt.abst/20 A
    const = c_rec - c_alt + (rec["abst"] - alt["abst"]) / N * a
    e_star = const / dw            # pour x = 0 ; chaque USD de x ajoute 1/dw USD à E*
    x_star = dw * e - const        # part inconnue x pour laquelle les totaux sont égaux à E fixé
    print(f"\n## Point de bascule {label}")
    print(f"Ligne {rec['line']} ({rec['name']}) contre ligne {alt['line']} ({alt['name']}).")
    print(f"x = coût par question des appels à {UNPRICED_MODEL} dans la ligne {rec['line']} : inconnu (N/A), x >= 0.")
    print(f"Équation : {c_rec:.8f} + x + {rec['wrong']}/20 x E + {rec['abst']}/20 x {a:.4f} "
          f"= {c_alt:.8f} + {alt['wrong']}/20 x E + {alt['abst']}/20 x {a:.4f}")
    print(f"=> E* = ({const:.6f} + x) / {dw:.2f} = {e_star:.4f} + x / {dw:.2f} USD")
    print(f"Avec x = 0 : E* = {e_star:.2f} USD. Sous E*, la ligne {alt['line']} est moins chère ; "
          f"au-dessus, la ligne {rec['line']}.")
    print(f"Notre E = {e:.2f} USD : la ligne {rec['line']} reste moins chère tant que x < {x_star:.4f} USD par question.")
    return e_star, x_star


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    check_wilson()
    e, a = use_case_costs()
    t = read_table(TD3 / "configuration-table.csv")
    m = read_table(TD3 / "configuration-table-modified.csv")
    rec, alt = t[RECOMMENDED_LINE], t[ALTERNATIVE_LINE]
    assert "quorum TD 2" in rec["name"] and "2-of-3" in rec["name"], rec["name"]

    print("# TD 3, paire C : sorties de td3/analysis.py")
    print("Test : les intervalles de Wilson de l'énoncé (0, 1, 2 et 3 faux sur 20) sont retrouvés.")
    print(f"Cas d'usage (td3/decision.md) : chiffre montré au client. E = {e:.4f} USD par erreur, "
          f"A = {a:.4f} USD par abstention (td3/decision_costs.py).")

    # ------------------------------------------------ tableau des totaux
    print("\n## Coût total par question, tableau du jour")
    print("ligne | configuration | appels/question (USD) | faux | sans réponse | erreurs + abstentions | total")
    for r in t.values():
        risk = risk_part(r, e, a)
        calls = "N/A" if r["cost"] is None else f"{r['cost']:.8f}"
        total = "N/A" if r["cost"] is None else f"{r['cost'] + risk:.4f}"
        print(f"{r['line']} | {r['name']} | {calls} | {r['wrong']} of 20 | {r['abst']} of 20 | {risk:.4f} | {total}")

    # ------------------------------------------------ la part inconnue
    tin, tout, calls, first, last = unpriced_tokens()
    print(f"\n## La part N/A de la ligne {rec['line']}")
    print(f"Part connue (120b + qwen, prix du jour) : sous-total {rec['known_subtotal']:.6f} USD / 20 "
          f"= {known_calls_per_question(rec):.8f} USD par question. Couverture {rec['coverage']}.")
    print(f"Part inconnue : {calls} appels à {UNPRICED_MODEL} (traces-td1.csv, lignes {first} à {last}), "
          f"{tin} tokens en entrée et {tout} en sortie, sans prix daté pour ce modèle exact.")

    # ------------------------------------------------ point de bascule
    e_star, x_star = tipping(rec, alt, e, a, "1 : le coût d'une erreur E")
    p_star = x_star * N * 1_000_000 / (tin + tout)
    print(f"\n## Point de bascule 2 : le prix de {UNPRICED_MODEL}")
    print(f"x < {x_star:.4f} USD par question <=> {calls} appels coûtent moins de {x_star * N:.2f} USD "
          f"<=> prix moyen sous {p_star:,.0f} USD par million de tokens ({tin + tout} tokens).".replace(",", " "))
    print("Pour comparaison, le modèle payant le plus cher du tableau, qwen/qwen3.8-27b, coûte 0.80 / 4.00 USD "
          "par million (td3/day-prices.csv) : le N/A ne peut pas renverser la décision à un prix de ce niveau.")

    # ------------------------------------------------ incertitude
    print("\n## Incertitude : intervalle de Wilson à 95 %, n = 20")
    lo_w, hi_w = wilson(rec["wrong"])
    lo_a, hi_a = wilson(rec["abst"])
    lo_1, hi_1 = wilson(alt["wrong"])
    print(f"Ligne {rec['line']}, faux : {rec['wrong']} of 20, observé {pct(rec['wrong'] / N)}, intervalle {pct(lo_w)} à {pct(hi_w)}")
    print(f"Ligne {rec['line']}, sans réponse : {rec['abst']} of 20, observé {pct(rec['abst'] / N)}, intervalle {pct(lo_a)} à {pct(hi_a)}")
    print(f"Ligne {alt['line']}, faux : {alt['wrong']} of 20, observé {pct(alt['wrong'] / N)}, intervalle {pct(lo_1)} à {pct(hi_1)}")

    c_rec = known_calls_per_question(rec)
    total_alt = alt["cost"] + risk_part(alt, e, a)
    hi_err = hi_w * e
    total_rec_hi = c_rec + risk_part(rec, e, a, wrong_rate=hi_w)
    total_rec_hi_both = c_rec + risk_part(rec, e, a, wrong_rate=hi_w, abst_rate=hi_a)
    r_star = (total_alt - c_rec - rec["abst"] / N * a) / e
    print(f"\nRelecture à la borne haute des faux ({pct(hi_w)}) : coût des erreurs = {hi_w:.4f} x {e:.2f} "
          f"= {hi_err:.2f} USD par question ; total de la ligne {rec['line']} = {total_rec_hi:.4f} + x USD par question.")
    print(f"Avec aussi la borne haute des abstentions ({pct(hi_a)}) : {total_rec_hi_both:.4f} + x USD par question.")
    print(f"Ligne {alt['line']} à ses fréquences observées : {total_alt:.4f} USD par question.")
    print(f"Point de bascule sur la fréquence (x = 0) : la ligne {rec['line']} reste devant la ligne {alt['line']} "
          f"tant que son vrai taux de faux reste sous {pct(r_star)}.")
    holds = hi_w < r_star
    print("La borne haute est " + ("sous" if holds else "au-dessus de") + " ce seuil : la recommandation "
          + ("tient." if holds else "ne tient pas à la borne haute sur ces seules 20 questions."))

    # ------------------------------------------------ cas modifié
    mrec, malt = m[RECOMMENDED_LINE], m[ALTERNATIVE_LINE]
    print("\n## Cas modifié du jour (gpt-oss-120b retiré), mêmes E et A")
    print("ligne | configuration | appels/question (USD) | faux | sans réponse | erreurs + abstentions | total")
    for r in m.values():
        risk = risk_part(r, e, a)
        calls = "N/A" if r["cost"] is None else f"{r['cost']:.8f}"
        total = "N/A" if r["cost"] is None else f"{r['cost'] + risk:.4f}"
        print(f"{r['line']} | {r['name']} | {calls} | {r['wrong']} of 20 | {r['abst']} of 20 | {risk:.4f} | {total}")
    tipping(mrec, malt, e, a, "du cas modifié : le coût d'une erreur E")
    # north est appelé sur les mêmes 20 questions dans les deux tableaux : x s'annule dans la différence.
    before = known_calls_per_question(rec) + risk_part(rec, e, a)
    after = known_calls_per_question(mrec) + risk_part(mrec, e, a)
    print(f"\nSi la ligne {RECOMMENDED_LINE} reste recommandée, le retrait coûte "
          f"({after:.4f} + x) - ({before:.4f} + x) = {after - before:.4f} USD par question : "
          f"x s'annule, car {UNPRICED_MODEL} reçoit les mêmes 20 appels dans les deux tableaux.")


if __name__ == "__main__":
    main()
