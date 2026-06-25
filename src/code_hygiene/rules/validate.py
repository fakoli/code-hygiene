"""Validate rule-card JSONL and optionally refresh the generated index."""

from __future__ import annotations

import argparse
from pathlib import Path

from .schema import DEFAULT_CARDS_PATH, DEFAULT_INDEX_PATH, load_rule_index, refresh_rule_index, validate_cards


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cards", default=str(DEFAULT_CARDS_PATH), help="Path to cards.jsonl")
    parser.add_argument("--index", default=str(DEFAULT_INDEX_PATH), help="Path to index.json")
    parser.add_argument(
        "--refresh-index",
        action="store_true",
        help="Write or refresh index.json after validating cards",
    )
    args = parser.parse_args(argv)

    cards_path = Path(args.cards)
    index_path = Path(args.index)
    cards = validate_cards(cards_path)
    if args.refresh_index:
        index = refresh_rule_index(cards_path=cards_path, index_path=index_path)
        print(f"ok: {len(cards)} rule cards; refreshed {index_path} with {len(index.cards)} indexed rules")
    else:
        index = load_rule_index(cards_path=cards_path, index_path=index_path, allow_refresh=False)
        print(f"ok: {len(cards)} rule cards; loaded {len(index.cards)} indexed rules")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
