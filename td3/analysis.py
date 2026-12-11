"""TD 3, paire C : point de bascule, incertitude (Wilson 95 %), relecture à la borne haute.

Lancer depuis la racine du dépôt, sans réseau ni clé API :

    python td3/analysis.py

Aucun chiffre du tableau n'est tapé ici : tout est lu dans
td3/configuration-table.csv, td3/configuration-table-modified.csv,
td3/configuration-table-per-question.csv, traces-td1.csv et td3/day-prices.csv.
Les deux seuls paramètres sont les coûts du cas d'usage, fixés par la paire B
dans td3/decision.md.
"""

import csv
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TD3 = ROOT / "td3"

# Cas d'usage (td3/decision.md, paire B) : chiffre montré au client.
COST_ERROR_USD = 200.0       # coût d'une réponse fausse montrée au client
COST_ABSTENTION_USD = 2.0    # coût d'une question sans réponse : une personne répond à la main
N_QUESTIONS = 20
Z = 1.96


# ---------------------------------------------------------------- lecture

def read_table_by_line(path):
    return {r["line"]: r for r in read_table_rows(path)}


def read_table_rows(path):
    rows = []
    with open(path, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            cost = r["api_equivalent_per_question_usd_ex_tax"]
            row = {
                "line": int(r["line"]),
                "name": r["configuration"],
                "cost": None if cost.startswith("N/A") or cost == "" else float(cost),
                "coverage": r["coverage"],
                "correct": int(r["correct"]),
                "wrong": int(r["incorrect"]),
                "abst": int(r["abstentions"]),
            }
            total = row["correct"] + row["wrong"] + row["abst"]
            if total != N_QUESTIONS:
                sys.exit(f"{path.name} ligne {row['line']} : {total} questions au lieu de {N_QUESTIONS}")
            rows.append(row)
    return rows


def read_prices():
    prices = {}
    with open(TD3 / "day-prices.csv", encoding="utf-8", newline="") as f:
        for i, r in enumerate(csv.DictReader(f), start=2):
            if r["input_usd_per_million"] not in ("", "N/A"):
                prices[r["model_id"]] = (float(r["input_usd_per_million"]),
                                         float(r["output_usd_per_million"]),
                                         r["price_date"], i)
    return prices


# ---------------------------------------------------------------- formules

def total_per_question(row, e=COST_ERROR_USD, a=COST_ABSTENTION_USD, wrong_rate=None):
    """coût des appels / question + (faux/20) x E + (sans réponse/20) x A.
    Renvoie (part des appels, part erreurs + abstentions, total ou None si N/A)."""
    rate = row["wrong"] / N_QUESTIONS if wrong_rate is None else wrong_rate
    risk = rate * e + row["abst"] / N_QUESTIONS * a
    total = None if row["cost"] is None else row["cost"] + risk
    return row["cost"], risk, total


def tipping_error_cost(x, y, a=COST_ABSTENTION_USD):
    """E pour lequel total(x) = total(y). None si x et y ont le même nombre de faux."""
    dw = (x["wrong"] - y["wrong"]) / N_QUESTIONS
    if dw == 0:
        return None
    return (y["cost"] - x["cost"] + (y["abst"] - x["abst"]) / N_QUESTIONS * a) / dw


def tipping_wrong_rate(rec, other, e=COST_ERROR_USD, a=COST_ABSTENTION_USD):
    """Taux de faux de `rec` pour lequel total(rec) = total(other) (other à ses fréquences observées)."""
    _, _, total_other = total_per_question(other, e, a)
    return (total_other - rec["cost"] - rec["abst"] / N_QUESTIONS * a) / e


def wilson(k, n=N_QUESTIONS, z=Z):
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


# ---------------------------------------------------------------- prix des appels de la ligne 6

def routing_cost_split():
    """Sépare le coût de la ligne 6 entre ses deux modèles, depuis les tokens des traces.
    Le modèle appelé sur chaque question est lu dans configuration-table-per-question.csv."""
    prices = read_prices()
    traces = {}
    with open(ROOT / "traces-td1.csv", encoding="utf-8", newline="") as f:
        for i, r in enumerate(csv.DictReader(f), start=2):
            if r["http_status"] == "200" and r["tokens_prompt"]:
                traces[(r["model_requested"], r["case_id"])] = (int(r["tokens_prompt"]),
                                                                int(r["tokens_completion"]), i)
    split = {}
    with open(TD3 / "configuration-table-per-question.csv", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            model = r["line6"].rsplit("; ", 1)[1].rstrip(")")
            tin, tout, _ = traces[(model, r["case_id"])]
            pin, pout, _, _ = prices[model]
            s = split.setdefault(model, {"questions": 0, "usd": 0.0})
            s["questions"] += 1
            s["usd"] += (tin * pin + tout * pout) / 1_000_000
    return split


# ---------------------------------------------------------------- impression

def usd(x, digits=8):
    return "N/A" if x is None else f"{x:.{digits}f}"


def pct(x):
    return f"{x * 100:.1f} %"


def print_totals(title, rows):
    print(f"\n## {title}")
    print(f"E = {COST_ERROR_USD:g} USD par erreur, A = {COST_ABSTENTION_USD:g} USD par abstention")
    print("ligne | configuration | appels/question | faux | sans réponse | erreurs+abstentions/question | total/question")
    for r in rows.values():
        calls, risk, total = total_per_question(r)
        print(f"{r['line']} | {r['name']} | {usd(calls)} | {r['wrong']} of 20 | {r['abst']} of 20 | "
              f"{risk:.4f} | {usd(total, 4)}")


def best_costed(rows):
    costed = [r for r in rows.values() if r["cost"] is not None]
    return min(costed, key=lambda r: total_per_question(r)[2])


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    check_wilson()
    t = read_table_by_line(TD3 / "configuration-table.csv")
    m = read_table_by_line(TD3 / "configuration-table-modified.csv")

    print("# TD 3, paire C : sorties de td3/analysis.py")
    print("Test : les intervalles de Wilson de l'énoncé (0, 1, 2 et 3 faux sur 20) sont retrouvés.")

    # ------------------------------------------------ totaux
    print_totals("Coût total par question, tableau du jour", t)
    best = best_costed(t)
    print(f"Configuration chiffrée la moins chère au total : ligne {best['line']} ({best['name']}).")

    # ------------------------------------------------ point de bascule 1 : coût d'une erreur, ligne 1 contre ligne 6
    l1, l2, l6 = t[1], t[2], t[6]
    print("\n## Point de bascule 1 : le coût d'une erreur E, ligne 1 contre ligne 6")
    e_star = tipping_error_cost(l1, l6)
    print(f"Équation : {l1['cost']:.8f} + {l1['wrong']}/20 x E + {l1['abst']}/20 x {COST_ABSTENTION_USD:g} "
          f"= {l6['cost']:.8f} + {l6['wrong']}/20 x E + {l6['abst']}/20 x {COST_ABSTENTION_USD:g}")
    print(f"=> {l1['wrong'] - l6['wrong']}/20 x E = {l6['cost'] - l1['cost']:.8f}  =>  E* = {e_star:.6f} USD")
    side = "au-dessus" if COST_ERROR_USD > e_star else "en dessous"
    print(f"Sous E* la ligne 1 ({l1['name']}) est moins chère ; au-dessus, la ligne 6 ({l6['name']}). "
          f"Notre cas d'usage (E = {COST_ERROR_USD:g} USD) est {side}, à {COST_ERROR_USD / e_star:.0f} fois E*.")

    # ------------------------------------------------ point de bascule 2 : prix des appels, ligne 2 contre ligne 6
    print("\n## Point de bascule 2 : le prix du 20b, ligne 2 contre ligne 6")
    print(f"Lignes 2 et 6 : {l2['wrong']} faux et {l2['abst']} sans réponse chacune. "
          f"Le coût d'une erreur ne peut pas les départager (division par zéro) : le nombre qui bouge est le prix des appels.")
    split = routing_cost_split()
    p120 = split["openai/gpt-oss-120b"]
    p20 = split["openai/gpt-oss-20b"]
    recomputed = (p120["usd"] + p20["usd"]) / N_QUESTIONS
    print(f"Ligne 6 recalculée depuis les tokens : 120b sur {p120['questions']} questions = {p120['usd']:.8f} USD, "
          f"20b sur {p20['questions']} questions = {p20['usd']:.8f} USD, soit {recomputed:.8f} USD par question "
          f"(tableau : {l6['cost']:.8f}).")
    k = (l2["cost"] * N_QUESTIONS - p120["usd"]) / p20["usd"]
    print(f"Équation : ({p120['usd']:.8f} + k x {p20['usd']:.8f}) / 20 = {l2['cost']:.8f}  =>  k* = {k:.3f}")
    print(f"La ligne 6 reste moins chère tant que le prix du 20b reste sous {k:.2f} fois le prix du jour "
          f"(0,17 / 0,36 USD par million). Au-delà, la ligne 2 (120b seul) coûte moins cher pour le même résultat.")

    # ------------------------------------------------ incertitude
    print("\n## Incertitude : intervalle de Wilson à 95 %, n = 20")
    for line in (1, 2, 6):
        r = t[line]
        lo, hi = wilson(r["wrong"])
        print(f"Ligne {line} : {r['wrong']} faux of 20, taux observé {pct(r['wrong'] / 20)}, intervalle {pct(lo)} à {pct(hi)}")

    lo6, hi6 = wilson(l6["wrong"])
    calls6, _, total6_hi = total_per_question(l6, wrong_rate=hi6)
    _, _, total1 = total_per_question(l1)
    print(f"\nRelecture à la borne haute (ligne 6, taux de faux {pct(hi6)}) : "
          f"coût des erreurs = {hi6:.3f} x {COST_ERROR_USD:g} = {hi6 * COST_ERROR_USD:.2f} USD par question, "
          f"total {total6_hi:.4f} USD par question.")
    print(f"Ligne 1 à sa fréquence observée : total {total1:.4f} USD par question.")
    r_star = tipping_wrong_rate(l6, l1)
    print(f"Point de bascule sur la fréquence : la ligne 6 reste devant la ligne 1 tant que son vrai taux de faux "
          f"reste sous {pct(r_star)} ({r_star:.6f}).")
    holds = hi6 < r_star
    print("La borne haute est " + ("sous" if holds else "au-dessus de") + " ce seuil : la recommandation "
          + ("tient." if holds else "ne tient pas sur ces seules 20 questions. "
             "0 faux sur 20 ne prouve pas que la ligne 6 fait mieux que la ligne 1 : il faut le contrôle déterministe "
             "de la décision, et plus de questions pour trancher."))
    lo1, hi1 = wilson(l1["wrong"])
    print(f"Les deux intervalles se chevauchent : ligne 6 {pct(lo6)} à {pct(hi6)}, ligne 1 {pct(lo1)} à {pct(hi1)}.")

    # ------------------------------------------------ cas modifié du jour
    print_totals("Coût total par question, cas modifié (gpt-oss-120b retiré)", m)
    mbest = best_costed(m)
    print(f"Configuration chiffrée la moins chère au total : ligne {mbest['line']} ({mbest['name']}).")
    m1, m6 = m[1], m[6]
    e_mod = tipping_error_cost(m1, m6)
    print(f"\nPoint de bascule du cas modifié, ligne 1 contre ligne 6 : "
          f"{m1['cost']:.8f} + {m1['wrong']}/20 x E + {m1['abst']}/20 x {COST_ABSTENTION_USD:g} "
          f"= {m6['cost']:.8f} + {m6['wrong']}/20 x E + {m6['abst']}/20 x {COST_ABSTENTION_USD:g}  =>  E* = {e_mod:.4f} USD")
    side = "au-dessus" if COST_ERROR_USD > e_mod else "en dessous"
    print(f"Sous {e_mod:.2f} USD par erreur la ligne 1 est moins chère ; au-dessus, la ligne 6. "
          f"Notre cas d'usage ({COST_ERROR_USD:g} USD) est {side}.")
    _, _, before = total_per_question(best)
    _, _, after = total_per_question(mbest)
    print(f"Ce que coûte le retrait pour notre cas d'usage : {after:.4f} - {before:.4f} = {after - before:.4f} USD par question.")


if __name__ == "__main__":
    main()
