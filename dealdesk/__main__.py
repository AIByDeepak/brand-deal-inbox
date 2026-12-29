"""python -m dealdesk [--extractor llm|rules]"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from .extract import LLMError, get_extractor
from .pipeline import run
from .summary import render


def load_env(path: Path = Path(".env")) -> None:
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        key, sep, value = line.partition("=")
        if sep and not key.strip().startswith("#"):
            os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


def main() -> int:
    parser = argparse.ArgumentParser(prog="dealdesk", description="Sort a creator's brand-deal inbox.")
    parser.add_argument("--inbox", type=Path, default=Path("data/inbox.json"))
    parser.add_argument("--profile", type=Path, default=Path("data/creator_profile.json"))
    parser.add_argument("--extractor", choices=("llm", "rules"), default="llm")
    parser.add_argument("--out", type=Path, default=Path("out"))
    parser.add_argument("--no-cache", action="store_true", help="always call the model")
    args = parser.parse_args()
    load_env()

    inbox = json.loads(args.inbox.read_text(encoding="utf-8"))
    profile = json.loads(args.profile.read_text(encoding="utf-8"))
    try:
        extractor = get_extractor(args.extractor, not args.no_cache)
    except LLMError as err:
        print(f"error: {err}", file=sys.stderr)
        return 2
    result = run(inbox, profile, extractor)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "results.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    (args.out / "summary.md").write_text(render(result, profile), encoding="utf-8")

    for deal in result["deals"]:
        print(f"{deal['deal_id']}  {'+'.join(deal['email_ids']):16} {deal['category']:17} "
              f"{deal['next_step']:16} {deal['terms']['brand']}")
    for error in result["errors"]:
        print("warning:", error, file=sys.stderr)
    print(f"\nWrote {args.out / 'summary.md'} and {args.out / 'results.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
