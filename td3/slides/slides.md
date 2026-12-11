---
marp: true
paginate: true
size: 16:9
style: |
  section { font-size: 19px; padding: 34px 48px; line-height: 1.3; }
  table { font-size: 15px; }
  th, td { padding: 3px 8px; }
  h1 { font-size: 30px; margin-bottom: 10px; }
  ul { margin: 6px 0; }
  p { margin: 6px 0; }
---

# 1. Models compared on the same 20 questions

| Model (route) | Correct | Wrong | Invalid SQL | Paid price, USD / M tokens in / out (dated) |
|---|---|---|---|---|
| gpt-oss-120b (Groq) | **20 of 20** | 0 | 0 | 0.33 / 0.71, 2026-12-02 |
| **day model** ling-3.0-flash-sante:free (OpenRouter, *replay*) | 18 of 20 | 2 (C18, C19) | 0 | N/A: no endpoint serves it (2026-12-02) |
| gpt-oss-20b (Groq) | 17 of 20 | 3 (C02, C09, C11) | 0 | 0.17 / 0.36, 2026-12-02 |
| qwen3.8-27b (Groq) | 15 of 20 | 4 | 1 (C10) | 0.80 / 4.00, 2026-12-02 |
| dots-3-note-preview:free (OpenRouter) | 13 of 20 | 7 | 0 | N/A: no paid route documented (2026-10-14) |
| north-mini-code:free (OpenRouter) | 12 of 20 | 6 | 2 (C02, C09) | N/A: no paid route documented (2026-10-14) |

**Cause of the failures: every wrong answer involves customer age** (C02, C08-C11, C15-C19). No error on period or product questions.
- Wrong birth window or half window (20b, dots), bound off by one day (qwen C17), age never compared to 25 (north).
- Day model: "exactly 25" read as "25th birthday on that day". C18 keeps only orders placed *on* the birthday; C19 keeps only customers born on 2001-09-25.
- One access failure, not a wrong answer: HTTP 429 (tokens per minute) on 20b C20, retried, then correct.

Sources: `traces-td1.csv`, `td3/traces-day-model.csv`, `model-question-comparison-en.csv`, `td3/day-prices.csv`. Counts are for this batch of 20 only.

---

# 2. Quorum and wrong consensus

| 2-of-k vote | Correct | Wrong | No answer | Questions without a decision |
|---|---|---|---|---|
| TD 2 panel: 120b, north, qwen | 16 of 20 | **0** | 4 of 20 | C09, C10, C15, C17 |
| Day panel: 120b, 20b, **day model** | 20 of 20 | **0** | 0 of 20 | none |
| 3-of-5: all five TD 1 models | 15 of 20 | **0** | 5 of 20 | C02, C09, C11, C15, C17 |

- **With the day model, the 4 abstentions become correct decisions.** On C09, C10, C15 and C17, 120b was alone with the right value in the TD 2 panel. In the day panel, the day model joins it, so the value reaches 2 votes.
- **Abstention is not a detected error.** It only means that no value reached k votes. The member with no value stays in n and does not vote.
- **The wrong consensus: C11.** north and dots both return **0** (reference 446,690), for two different reasons: the year difference is reversed (north), and the reference date is read as an order date (dots). In 3-of-5 it is a 2-to-2 tie, so the vote abstains. With a third model on 0, the wrong value would have won.
- **What would have detected it:** a deterministic check. One option is a reference SQL template for the age family. The other is a sanity rule: a revenue of 0 while matching customers exist is suspicious. Agreement between models is not proof.

Sources: `td3/configuration-table-per-question.csv` (lines 4, 5, 7), `td2/B-consensus/README.md`, `vote_k_sur_n` in `skeleton-multi-llm-en.py`.

---

# 3. Recommended configuration: figure shown to a customer

**Cost of an error = 71.84 USD** (complaint 20 min + fix 1 h at 40 EUR/h + voucher 10 % of the 127.88 EUR average basket).
**Cost of an abstention = 10.87 USD** (analyst, 15 min). Team assumptions, EUR/USD 1.0865 (2026-12-07).

**Recommended: the 2-of-3 quorum of TD 2 (120b, north, qwen).** Check: the vote itself, k = 2. If there is no majority, the question goes to an analyst. There is no fallback model, and no unchecked value reaches the customer.

| Cost per question (USD, excl. tax) | API equivalent | Actual spend |
|---|---|---|
| Calls | N/A (north has no price); known part 0.0014 (40 of 60 calls costed) | 0.00 (free routes, `cost_native` = 0 or empty) |
| Errors, 0 of 20 | 0.00 | 0.00 |
| Abstentions, 4 of 20 | 2.17 | 2.17 |

- **Total per question: 2.17 + x USD**, where x is the unknown cost of the north calls.
- **Tipping point against gpt-oss-20b alone** (3 of 20 wrong): the quorum is cheaper when an error costs more than **14.49 USD** (x = 0). Ours is 71.84 USD. The N/A does not reverse the decision unless north costs more than about 12,537 USD per million tokens.
- **95 % interval:** 0 of 20 wrong means a true rate between **0 % and 16.1 %** (Wilson). At 16.1 %, errors would cost 11.58 USD per question, and the quorum would total 13.75 + x USD, against 10.78 USD for 20b alone. The quorum stays ahead only if its true error rate is below 12.0 %. **20 questions do not prove the choice.**
- **Not covered:** 20 fixed questions, not real traffic; reference values exist only on this test bench; day-model lines are replays; loss of customer loyalty is not costed; the cost of north calls is unknown.

Sources: `td3/decision.md`, `python td3/decision_costs.py`, `td3/configuration-table.csv` line 4, `td3/analysis.md`.
