#!/usr/bin/env python3
"""TD 3, step 1 (pair A): the configuration table on the data of the day.

Run from the root of the repository, with no network and no key:

    python3 td3/build_table.py                    # td3/configuration-table.csv
    python3 td3/build_table.py --withdrawn-120b   # td3/configuration-table-modified.csv (step 5)
    python3 td3/build_table.py --hand C01 openai/gpt-oss-120b   # one call computed in detail

Inputs (all in the repository):
  traces-td1.csv                 the real traces of our five models (TD 1)
  td3/traces-day-model.csv       the twenty replayed lines of the day model, as received
  td3/day-prices.csv             the dated prices of the day, as received
  skeleton-multi-llm-en.py       our vote_k_sur_n (TD 2), used unchanged for the quorums
  atelier-routage.py             our routing rule (TD 2), used unchanged for line 6

Rules (Lecture 3, slides 23 to 29, and methode-cout-en):
  one call = (tokens_prompt x input price + tokens_completion x output price) / 1e6;
  tokens_reasoning are already inside tokens_completion: never added a second time;
  a call that returned an answer is paid, even if the answer is wrong or its SQL invalid;
  a call refused before any answer (HTTP 429/401/404) stays in attempts and costs 0;
  a model with no dated price for the exact same model -> N/A, never 0, never a borrowed price;
  coverage = costed_attempts / known_usage_attempts; per question = total / 20 questions asked;
  real spend is a separate column and is never added to the API-equivalent column.
"""
import argparse
import csv
import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
QUESTIONS = [f"C{i:02d}" for i in range(1, 21)]
N_QUESTIONS = 20


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


skeleton = load_module("skeleton", ROOT / "skeleton-multi-llm-en.py")
routing = load_module("atelier_routage", ROOT / "atelier-routage.py")

M120 = ("groq", "openai/gpt-oss-120b")
M20 = ("groq", "openai/gpt-oss-20b")
QWEN = ("groq", "qwen/qwen3.8-27b")
NORTH = ("openrouter", "cohere/north-mini-code:free")
DOTS = ("openrouter", "dots-studio/dots-3-note-preview:free")
DAY = ("openrouter", "inclusionai/ling-3.0-flash-sante:free")

# Routing rule (atelier-routage.py): resource id -> model of the traces.
ROUTE_TO_MODEL = {
    "gpt-oss-20b@groq-free": M20,
    "gpt-oss-120b@groq-free": M120,
    "qwen3.8-27b@groq-free": QWEN,
    "north-mini-code@openrouter-free": NORTH,
    "dots-3-note@openrouter-free": DOTS,
    "gpt-oss-120b@openrouter-paid": M120,
}

# Evidence of the real spend: TD 1 calls ran on free plans (five-model-summary-en.csv,
# column access_used; limits in notes/acces-yohann.md). OpenRouter :free rows carry cost_native.
FREE_PLAN_EVIDENCE = {
    "groq": "Groq Free plan (five-model-summary-en.csv access_used; notes/acces-yohann.md, read 2026-10-21); cost_native empty",
    "openrouter": "cost_native = 0 in the trace lines (OpenRouter :free route)",
}


def read_csv(path):
    """Rows as dicts; `_line` is the physical line where the record starts (SQL cells span lines)."""
    with open(path, encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        header = next(reader)
        rows, start = [], reader.line_num + 1
        for record in reader:
            if not record:  # blank line
                start = reader.line_num + 1
                continue
            row = dict(zip(header, record))
            row["_line"] = start
            rows.append(row)
            start = reader.line_num + 1
        return rows


DAY_TRACES = ROOT / "td3" / "traces-day-model.csv"
DAY_PRICES = ROOT / "td3" / "day-prices.csv"


def load_traces():
    rows = read_csv(ROOT / "traces-td1.csv")
    for row in rows:
        row["_file"] = "traces-td1.csv"
    day = read_csv(DAY_TRACES)
    for row in day:
        row["_file"] = "td3/traces-day-model.csv"
    return rows + day


def load_prices():
    prices = {}
    for row in read_csv(DAY_PRICES):
        i = row["_line"]
        try:
            p_in = float(row["input_usd_per_million"])
            p_out = float(row["output_usd_per_million"])
        except (TypeError, ValueError):
            continue  # no documented price for the exact same model -> N/A
        prices[(row["provider"], row["model_id"])] = {
            "in": p_in, "out": p_out, "date": row["price_date"], "source": row["price_source"],
            "line": i, "status": row.get("status", "")}
    return prices


def has_tokens(row):
    return row.get("tokens_prompt", "") != "" and row.get("tokens_completion", "") != ""


def call_cost(row, price):
    return (int(row["tokens_prompt"]) * price["in"] + int(row["tokens_completion"]) * price["out"]) / 1e6


def calls_for(traces, member, case, withdrawn_120b):
    """Every call made to `member` on `case`, in the export order (retries included)."""
    if withdrawn_120b and member == M120:
        # Modified case of the day: the provider withdrew the model; each call -> HTTP 404,
        # no answer, no token counter, cost 0. One call per question, no retry.
        return [{"provider": M120[0], "model_requested": M120[1], "case_id": case,
                 "http_status": "404", "verdict": "not_executed", "value": "",
                 "tokens_prompt": "", "tokens_completion": "", "cost_native": "",
                 "nature": "modified case", "_file": "td3/modified-case-en.md", "_line": 0}]
    return [r for r in traces if (r["provider"], r["model_requested"]) == member and r["case_id"] == case]


def proposal(member, calls):
    """Last attempt of the member on the question, as in atelier-vote.py and vote_table.py."""
    last = calls[-1] if calls else {}
    valid = last.get("verdict") in {"correct", "incorrect"} and last.get("value") not in {None, ""}
    return SimpleNamespace(provider=member[0], model_requested=member[1],
                           value=int(last["value"]) if valid else None,
                           verdict="executed" if valid else "error")


def route(case, withdrawn_120b):
    """Model chosen by our routing rule (atelier-routage.choose) for the question's family."""
    family = next(f for f, cells in routing.FAMILIES.items() if case in cells)
    request = {"family": family, "use": "customer", "can_wait": False,
               "deadline_minutes": 0, "budget": 0.001}
    resources = [dict(r) for r in routing.RESOURCES]
    first = routing.choose(request, resources)
    members = [ROUTE_TO_MODEL[first["resource"]]]
    if withdrawn_120b and members[0] == M120:
        # The call to 120b is refused (404); the written rule then applies its fallback:
        # next eligible model, else wait for a refill, else paid route of 120b, else abstain.
        for r in resources:
            if r["id"].startswith("gpt-oss-120b"):
                r["available"] = False
        fallback = routing.choose(request, resources)
        if fallback["action"] == "run":
            members.append(ROUTE_TO_MODEL[fallback["resource"]])
    return family, members


CONFIGURATIONS = [
    # name, panel, k (None = one model alone), kind
    ("gpt-oss-20b alone", [M20], None, "alone"),
    ("gpt-oss-120b alone", [M120], None, "alone"),
    ("day model alone (ling-3.0-flash-sante:free)", [DAY], None, "alone"),
    ("2-of-3 quorum TD 2 (120b, north, qwen)", [M120, NORTH, QWEN], 2, "quorum"),
    ("2-of-3 quorum of the day (120b, 20b, day model)", [M120, M20, DAY], 2, "quorum"),
    ("routing rule TD 2 (atelier-routage.py)", None, None, "routing"),
    ("3-of-5 quorum TD 2 (120b, north, qwen, 20b, dots)", [M120, NORTH, QWEN, M20, DOTS], 3, "quorum"),
]


def short(member):
    return member[1]


def build_line(number, name, panel, k, kind, traces, prices, refs, withdrawn_120b):
    calls_all, outcomes = [], {"correct": 0, "incorrect": 0, "abstentions": 0}
    per_question = {}
    for case in QUESTIONS:
        if kind == "routing":
            family, members = route(case, withdrawn_120b)
        else:
            members = panel
        props, answered_by = [], None
        for member in members:
            calls = calls_for(traces, member, case, withdrawn_120b)
            calls_all.extend(calls)
            props.append(proposal(member, calls))
        if kind == "quorum":
            decision = skeleton.Orchestrateur.vote_k_sur_n(None, props, k)
            value = decision["value"] if decision["consensus"] else None
        else:  # one model alone, or the model the rule ends on (fallback after a refusal)
            value = props[-1].value
            answered_by = short(members[-1])
        if value is None:
            outcomes["abstentions"] += 1
            verdict = "no answer"
        elif value == refs[case]:
            outcomes["correct"] += 1
            verdict = "correct"
        else:
            outcomes["incorrect"] += 1
            verdict = "incorrect"
        per_question[case] = (verdict, value, "+".join(short(m) for m in members))
    assert sum(outcomes.values()) == N_QUESTIONS

    attempts = len(calls_all)
    usage = [c for c in calls_all if has_tokens(c)]
    refused = [c for c in calls_all if not has_tokens(c) and c.get("http_status", "") not in {"", "200"}]
    network_errors = [c for c in calls_all if not has_tokens(c) and c.get("http_status", "") in {"", "200"}]
    costed = [c for c in usage if (c["provider"], c["model_requested"]) in prices]
    subtotal = sum(call_cost(c, prices[(c["provider"], c["model_requested"])]) for c in costed)
    complete = len(costed) == len(usage) and not network_errors
    models_called = sorted({(c["provider"], c["model_requested"]) for c in calls_all})
    natures = sorted({c.get("nature", "") for c in calls_all if c.get("nature") in {"real", "replay"}})
    nature = " + ".join(natures)

    # Real spend: native cost when the provider gives it, else 0 only with the free-plan proof.
    spend, evidence = 0.0, []
    for provider in sorted({c["provider"] for c in usage}):
        rows = [c for c in usage if c["provider"] == provider]
        natives = [c["cost_native"] for c in rows]
        if all(n != "" for n in natives):
            spend += sum(float(n) for n in natives)
            evidence.append(f"{provider}: {FREE_PLAN_EVIDENCE['openrouter']}")
        else:
            evidence.append(f"{provider}: {FREE_PLAN_EVIDENCE['groq']}")
    if refused:
        evidence.append(f"{len(refused)} refused call(s) at 0 (HTTP status in the trace)")
    if any(c.get("nature") == "replay" for c in usage):
        evidence.append("replayed lines: counters of the run of 2026-09-25, not a consumption of the day")

    priced = [m for m in models_called if m in prices]
    unpriced = [m for m in models_called if m not in prices]
    limitations = []
    if unpriced:
        limitations.append("no dated price for the exact same model: " + ", ".join(short(m) for m in unpriced)
                           + " -> API equivalent N/A; the known subtotal is not the cost of the configuration")
    if kind == "routing":
        limitations.append("first model of the rule only (20b on F1, F2b, F3 and combined families, 120b on F2); "
                           "the check of the use case (2-of-3 vote, abstain -> human review) is not in the calls")
    if withdrawn_120b and any(m == M120 for m in models_called):
        limitations.append("modified case: every call to gpt-oss-120b is refused with HTTP 404 (td3/modified-case-en.md)")
    limitations.append("20 questions of this test bench only")

    fmt = lambda x: f"{x:.6f}"
    line = {
        "line": number,
        "configuration": name,
        "panel": "; ".join(f"{p}:{m}" for p, m in models_called),
        "threshold": f"{k} of {len(panel)}" if kind == "quorum" else ("first model of the rule" if kind == "routing" else "1 of 1"),
        "nature": nature,
        "attempts": attempts,
        "access_failures": len(refused) + len(network_errors),
        "known_usage_attempts": len(usage),
        "costed_attempts": len(costed),
        "coverage": f"{len(costed)}/{len(usage)}" if usage else "N/A (no call returned an answer)",
        "input_tokens": sum(int(c["tokens_prompt"]) for c in usage),
        "output_tokens": sum(int(c["tokens_completion"]) for c in usage),
        "api_equivalent_usd_ex_tax": fmt(subtotal) if complete else "N/A",
        "known_subtotal_usd_ex_tax": "" if complete else (fmt(subtotal) if costed else "N/A (no costed call)"),
        "api_equivalent_per_question_usd_ex_tax": f"{subtotal / N_QUESTIONS:.8f}" if complete else "N/A",
        "actual_spend_usd_ex_tax": fmt(spend),
        "actual_spend_evidence": " | ".join(evidence) if evidence else "no call returned an answer; refused calls cost 0",
        "correct": outcomes["correct"],
        "incorrect": outcomes["incorrect"],
        "abstentions": outcomes["abstentions"],
        "price_date": "; ".join(f"{short(m)} {prices[m]['date']}" for m in priced) or "N/A",
        "price_source": "; ".join(f"{short(m)}: td3/day-prices.csv line {prices[m]['line']} ({prices[m]['source']})" for m in priced) or "N/A",
        "trace_file": "; ".join(sorted({c["_file"] for c in calls_all})),
        "limitations": "; ".join(limitations),
    }
    return line, per_question


def hand_calculation(traces, prices, case, model):
    member = next(m for m in [M120, M20, QWEN, NORTH, DOTS, DAY] if m[1] == model)
    calls = [c for c in calls_for(traces, member, case, False) if has_tokens(c)]
    row, price = calls[-1], prices.get(member)
    print(f"question {case}, model {model}: {row['_file']} line {row['_line']} (cell_id {row['cell_id']})")
    print(f"tokens_prompt = {row['tokens_prompt']}, tokens_completion = {row['tokens_completion']} "
          f"(tokens_reasoning = {row.get('tokens_reasoning', '')}, already inside tokens_completion)")
    if price is None:
        print("no dated price for this exact model -> N/A")
        return
    print(f"prices of the day: {price['in']} / {price['out']} USD per million, dated {price['date']}, "
          f"td3/day-prices.csv line {price['line']} ({price['source']})")
    print(f"({row['tokens_prompt']} x {price['in']} + {row['tokens_completion']} x {price['out']}) / 1,000,000 "
          f"= {call_cost(row, price):.8f} USD excluding tax")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--withdrawn-120b", action="store_true", help="modified case of the day (step 5)")
    parser.add_argument("--hand", nargs=2, metavar=("CASE", "MODEL"), help="print one call computed in detail")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--day-traces", type=Path, help="test only: another day-model trace file")
    parser.add_argument("--day-prices", type=Path, help="test only: another price file")
    args = parser.parse_args()
    global DAY_TRACES, DAY_PRICES
    DAY_TRACES = args.day_traces or DAY_TRACES
    DAY_PRICES = args.day_prices or DAY_PRICES

    traces, prices = load_traces(), load_prices()
    if args.hand:
        hand_calculation(traces, prices, *args.hand)
        return
    refs = {r["case_id"]: int(r["revenue_cents"]) for r in read_csv(ROOT / "reference-td1.csv")}

    out = args.out or ROOT / "td3" / ("configuration-table-modified.csv" if args.withdrawn_120b
                                      else "configuration-table.csv")
    lines, details = [], []
    for number, (name, panel, k, kind) in enumerate(CONFIGURATIONS, start=1):
        line, per_question = build_line(number, name, panel, k, kind, traces, prices, refs, args.withdrawn_120b)
        lines.append(line)
        details.append((number, per_question))
    with open(out, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(lines[0]))
        writer.writeheader()
        writer.writerows(lines)
    detail_path = out.with_name(out.stem + "-per-question.csv")
    with open(detail_path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["case_id", "reference"] + [f"line{n}" for n, _ in details])
        for case in QUESTIONS:
            writer.writerow([case, refs[case]] + [f"{d[case][0]} ({d[case][1]}; {d[case][2]})" for _, d in details])

    print(f"{out} and {detail_path} written")
    print("line | configuration | attempts | refused | coverage | API-eq. USD | per question | real spend | correct/incorrect/no answer")
    for l in lines:
        api = l["api_equivalent_usd_ex_tax"] if l["api_equivalent_usd_ex_tax"] != "N/A" else f"N/A (known {l['known_subtotal_usd_ex_tax']})"
        print(f"{l['line']} | {l['configuration']} | {l['attempts']} | {l['access_failures']} | {l['coverage']} | "
              f"{api} | {l['api_equivalent_per_question_usd_ex_tax']} | {l['actual_spend_usd_ex_tax']} | "
              f"{l['correct']}/{l['incorrect']}/{l['abstentions']}")


if __name__ == "__main__":
    main()
