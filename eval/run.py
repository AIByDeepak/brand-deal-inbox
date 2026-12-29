"""Score the system against the labels: python eval/run.py --extractor llm|rules

Writes eval/RESULTS-<extractor>.md. Every miss is listed.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dealdesk.__main__ import load_env  # noqa: E402
from dealdesk.extract import LLMConfigError, get_extractor  # noqa: E402
from dealdesk.pipeline import run  # noqa: E402

SETS = {
    "Provided inbox": ("data/inbox.json", "eval/expected.json"),
    "Held-out": ("eval/holdout_inbox.json", "eval/holdout_expected.json"),
}


def read(path: str):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def squash(text) -> str:
    return re.sub(r"[^a-z0-9]", "", str(text or "").lower())


def actual_fields(deal: dict) -> dict:
    t = deal["terms"]
    return {
        "next_step": deal["next_step"],
        "brand": squash(t["brand"]),
        "contact": squash(t["contact"]),
        "fee": [t["fee"]["amount"], t["fee"]["currency"]] if t["fee"] else None,
        "payment_type": t["payment_type"],
        "deliverables": {d["type"]: d["quantity"] for d in t["deliverables"]},
        "deadline": str(t["deadline"]) if t["deadline"] else None,
        "usage_months": (t["usage"] or {}).get("months"),
    }


def score(result: dict, expected: dict) -> dict:
    misses, totals = [], {}

    def check(metric: str, where: str, want, got) -> None:
        ok, n = totals.get(metric, (0, 0))
        totals[metric] = (ok + (want == got), n + 1)
        if want != got:
            misses.append(f"{where} {metric}: expected `{want}`, got `{got}`")

    for email in result["emails"]:
        check("category", email["id"], expected["category"][email["id"]], email["category"])
    by_email = {e: d for d in result["deals"] for e in d["email_ids"]}
    for want in expected["deals"]:
        where = "+".join(want["emails"])
        deal = by_email[want["emails"][-1]]
        check("grouping", where, want["emails"], deal["email_ids"])
        got = actual_fields(deal)
        for key in got:
            if key in want:
                value = squash(want[key]) if key in ("brand", "contact") else want[key]
                check(key, where, value, got[key])
        found = {f["code"] for f in deal["flags"]}
        for code in want["flags"]:
            check("required flags", where, code, code if code in found else None)
        extra = {f["code"] for f in deal["flags"] if f["severity"] != "low"} - set(want["flags"])
        check("no unexpected flags", where, [], sorted(extra))
    return {"totals": totals, "misses": misses}


def main() -> int:
    try:
        return evaluate()
    except LLMConfigError as err:
        print(f"error: {err}\nNo report written.", file=sys.stderr)
        return 2


def evaluate() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--extractor", choices=("llm", "rules"), default="llm")
    parser.add_argument("--no-cache", action="store_true")
    args = parser.parse_args()
    load_env(ROOT / ".env")
    profile, lines, failed = read("data/creator_profile.json"), [], False
    probe = get_extractor(args.extractor)
    lines += [f"# Evaluation: {probe.name} ({probe.model})", ""]
    for title, (inbox_path, expected_path) in SETS.items():
        extractor = get_extractor(args.extractor, not args.no_cache)
        inbox = read(inbox_path)
        started = time.monotonic()
        result = run(inbox, profile, extractor)
        elapsed = time.monotonic() - started
        scored = score(result, read(expected_path))
        lines += [f"## {title} ({len(inbox)} emails)", "", "| Check | Correct |", "|---|---|"]
        lines += [f"| {k} | {ok}/{n} |" for k, (ok, n) in scored["totals"].items()]
        lines += ["", "Misses:" if scored["misses"] else "No misses.", ""] + [f"- {m}" for m in scored["misses"]]
        stats = result["stats"]
        if stats.get("calls"):
            lines += ["", f"{stats['calls']} model calls, {stats['seconds'] / stats['calls']:.2f} s, "
                      f"{stats['prompt_tokens'] / stats['calls']:.0f} input and "
                      f"{stats['completion_tokens'] / stats['calls']:.0f} output tokens per call."]
        elif stats.get("cached"):
            lines += ["", "All model replies came from the cache. Use --no-cache to measure time and tokens."]
        else:
            lines += ["", f"{1000 * elapsed / len(inbox):.1f} ms per email, no model calls."]
        if result["errors"]:
            failed = True
            lines += ["", "**Some emails fell back to the regex baseline, so this is not a clean model score:**", ""]
            lines += [f"- {e}" for e in result["errors"]]
        lines.append("")
    report = "\n".join(lines)
    (ROOT / "eval" / f"RESULTS-{args.extractor}.md").write_text(report, encoding="utf-8")
    print(report)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
