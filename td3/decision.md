# TD 3, step 2 (pair B): outcomes and decision

Rebuild the figures below from the repository root:

```
python td3/decision_costs.py
```

Outcomes (correct / wrong / no answer) come from pair A's table `td3/configuration-table.csv`
(built by `td3/build_table.py`, votes by `vote_k_sur_n` of `skeleton-multi-llm-en.py`).
Every frequency below is an observation on this batch of 20 questions only.

## Use case

**A figure shown to a customer.** Example: a customer asks "how much did I spend with you
between March and June?", and the answer is shown to them directly.

## Cost of an error and of an abstention

These are **team assumptions**. In a company, the customer service and finance teams would supply them.

| | Breakdown | EUR | USD |
|---|---|---|---|
| **Abstention** (an analyst writes the query by hand) | 15 min x 40 EUR/h | 10.00 | 10.87 |
| **Error** (wrong figure shown, customer complains) | complaint 20 min + fix 60 min, at 40 EUR/h = 53.33; voucher 10 % x average basket 127.88 = 12.79 | 66.12 | 71.84 |

- **Average basket: 127.88 EUR** over 221 orders, computed from `data/boutique.sqlite`
  (query `BASKET_SQL` in `td3/decision_costs.py`: sum of `quantity_product x price` per order, averaged, cents / 100).
- **EUR to USD: 1.0865**, rate of 2026-12-07 (Pound Sterling Live, secondary source). The ECB reference
  rate of 2026-12-11 was not yet published when we wrote this. Replace it with the ECB rate if available.
- An error costs about 6.6 times an abstention: an abstention is visible and handled, an error is silent.

Limits of these costs:
- The voucher is counted at its face value. Its real cost to the shop is lower (the margin is kept).
- The same 40 EUR/h rate is used for the analyst and for customer service (simplification).
- Loss of customer loyalty (after an error or a late answer) is **not costed**, so both costs are underestimates.

## Total cost per question

total = calls per question + (wrong / 20) x 71.84 + (no answer / 20) x 10.87  (USD, excl. tax)

| Configuration | Correct | Wrong | No answer | Calls /q (USD) | Error part | Abstention part | Total /q (USD) |
|---|---|---|---|---|---|---|---|
| gpt-oss-20b alone | 17 of 20 | 3 of 20 | 0 of 20 | 0.00019798 | 10.7762 | 0.0000 | 10.7764 |
| gpt-oss-120b alone | 20 of 20 | 0 of 20 | 0 of 20 | 0.00038740 | 0.0000 | 0.0000 | 0.0004 |
| day model alone (ling-3.0-flash-sante:free) | 18 of 20 | 2 of 20 | 0 of 20 | N/A | 7.1841 | 0.0000 | N/A |
| 2-of-3 quorum TD 2 (120b, north, qwen) | 16 of 20 | 0 of 20 | 4 of 20 | N/A | 0.0000 | 2.1730 | N/A |
| 2-of-3 quorum of the day (120b, 20b, day model) | 20 of 20 | 0 of 20 | 0 of 20 | N/A | 0.0000 | 0.0000 | N/A |
| routing rule TD 2 (atelier-routage.py) | 20 of 20 | 0 of 20 | 0 of 20 | 0.00024720 | 0.0000 | 0.0000 | 0.0002 |
| 3-of-5 quorum TD 2 (120b, north, qwen, 20b, dots) | 15 of 20 | 0 of 20 | 5 of 20 | N/A | 0.0000 | 2.7163 | N/A |

N/A: at least one member has no documented paid price (north, dots, day model). No price is borrowed from a similar model.

## Recommendation and its check

**Recommended: the 2-of-3 quorum of TD 2 (gpt-oss-120b, cohere/north-mini-code:free, qwen/qwen3.8-27b).**

- **Check:** the vote itself (`vote_k_sur_n`, k = 2). A value is shown to the customer only if two
  members return the same value. Without a majority, the quorum abstains and the question goes to
  an analyst (human review). There is **no fallback model**: the fallback is a person, so no
  unchecked value ever reaches the customer.
- **Observed on this batch:** 16 of 20 correct, 0 of 20 wrong, 4 of 20 no answer.
  Error part 0.00 USD, abstention part 2.17 USD per question. The total is **N/A** because
  north-mini-code has no documented paid price. 120b and qwen are priced (day prices, 2026-12-02).
- This is also the check that the TD 2 routing rule already requires for customer use
  (`required_check`, `atelier-routage.py`, `use == "customer"`). The written rule and the code agree.

Why not the other configurations:
- **gpt-oss-120b alone** (20 of 20, 0.0004 USD per question): cheapest, but a single model with
  no check is not acceptable for a figure shown to a customer.
- **2-of-3 quorum of the day** (20 of 20): the day model is a replay and no endpoint serves it
  (`td3/day-prices.csv`). It cannot be run in production, and its cost is N/A.
- **Routing rule TD 2** (20 of 20, 0.0002 USD): its line measures the routed model only. For a
  customer, the rule adds this same 2-of-3 quorum as a check, so its real outcome is the quorum's.
- **gpt-oss-20b alone**: 3 of 20 wrong, about 10.78 USD per question in errors.
- **3-of-5 quorum**: 0 of 20 wrong too, but 5 of 20 no answer (2.72 USD per question) and more calls.

Caveats:
- 0 of 20 wrong does **not** mean the quorum is never wrong. A wrong consensus is possible (see TD 2),
  and the 95 % interval for 0 of 20 goes up to 16.1 % (pair C, `td3/analysis.md`).
- An abstention is not a detected error: it only means no majority was reached.
- In production, monitor the abstention rate and audit a sample of the values shown to customers
  against a reference SQL query.
