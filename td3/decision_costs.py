#!/usr/bin/env python3
"""TD 3, step 2 (pair B): total cost per question for each configuration.

    python td3/decision_costs.py          # from the repository root

Reads td3/configuration-table.csv (pair A: correct / incorrect / abstentions and
API-equivalent call cost per question) and data/boutique.sqlite (average basket).
total = calls per question + (incorrect / 20) x cost of an error
                           + (abstentions / 20) x cost of an abstention
If the call cost is N/A, the error and abstention parts are given and the total is N/A.
"""
import csv
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
N = 20

# Team assumptions (use case: figure shown to a customer). In a company the
# customer service / finance team would supply these values.
HOURLY_RATE_EUR = 40.0          # loaded hourly cost, analyst and customer service
ABSTENTION_MIN = 15             # analyst writes the query by hand
CLAIM_MIN = 20                  # customer service handles the complaint
FIX_MIN = 60                    # analyst finds and fixes the wrong figure
GESTURE_SHARE = 0.10            # voucher: 10 % of the average basket
# EUR -> USD: 1.0865 on 2026-12-07 (Pound Sterling Live, secondary source; the ECB
# reference rate of 2026-12-11 was not yet published at the time of writing).
EUR_USD = 1.0865

BASKET_SQL = """
SELECT AVG(total) / 100.0 FROM (
  SELECT o.order_id, SUM(o.quantity_product * p.price) AS total
  FROM orders o JOIN product p ON p.product_id = o.product_id
  GROUP BY o.order_id)
"""


def main():
    basket = sqlite3.connect(ROOT / "data" / "boutique.sqlite").execute(BASKET_SQL).fetchone()[0]
    abst_eur = ABSTENTION_MIN / 60 * HOURLY_RATE_EUR
    err_eur = (CLAIM_MIN + FIX_MIN) / 60 * HOURLY_RATE_EUR + GESTURE_SHARE * basket
    abst_usd, err_usd = abst_eur * EUR_USD, err_eur * EUR_USD

    print(f"Average basket: {basket:.2f} EUR (data/boutique.sqlite)")
    print(f"Cost of an abstention: {abst_eur:.2f} EUR = {abst_usd:.2f} USD")
    print(f"Cost of an error: {err_eur:.2f} EUR = {err_usd:.2f} USD\n")

    print("| Configuration | Correct | Wrong | No answer | Calls /q (USD) | Error part | Abstention part | Total /q (USD) |")
    print("|---|---|---|---|---|---|---|---|")
    with (ROOT / "td3" / "configuration-table.csv").open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            ok, wrong, abst = int(row["correct"]), int(row["incorrect"]), int(row["abstentions"])
            assert ok + wrong + abst == N, row["configuration"]
            err_part, abst_part = wrong / N * err_usd, abst / N * abst_usd
            calls = row["api_equivalent_per_question_usd_ex_tax"]
            total = "N/A" if calls == "N/A" else f"{float(calls) + err_part + abst_part:.4f}"
            print(f"| {row['configuration']} | {ok} of 20 | {wrong} of 20 | {abst} of 20 | {calls} | "
                  f"{err_part:.4f} | {abst_part:.4f} | {total} |")


if __name__ == "__main__":
    main()
