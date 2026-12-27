"""Search the sample products and show them ranked.

    python demo.py milk
    python demo.py "tata salt" --ranker tuned
    python demo.py milk --per-unit

The products in data/products.json are made up: the prices and ratings are not real.
"""
import argparse
import json
import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT / "src")]
from quantity import parse_quantity  # noqa: E402
from categories import load_taxonomy, search_with_categories  # noqa: E402
from scoring import PER_UNIT, RANKERS, catalogue_average, rank_items  # noqa: E402

DATA_PATH = ROOT / "data" / "products.json"


def words(text):
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def search(items, query):
    """In-stock items with every query word. Items from another category than the query's
    come back as tier 1 ("Related item") and are ranked below the matching ones."""
    return search_with_categories(query, items, load_taxonomy())


def main():
    ap = argparse.ArgumentParser(description="Rank the sample products.")
    ap.add_argument("query", help="what to search for, e.g. milk")
    ap.add_argument("--ranker", choices=RANKERS, default="original")
    ap.add_argument("--per-unit", action="store_true", help="rank by cost per 100 g / 100 ml / 1 piece")
    args = ap.parse_args()
    if args.per_unit and args.ranker == "learned":
        ap.error("--per-unit does not work with --ranker learned")

    catalogue = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    found = search(catalogue, args.query)
    in_stock = [it for it in found if it.get("in_stock", True)]
    if not in_stock:
        sys.exit(f'No products in stock for "{args.query}".')

    ranked = rank_items(in_stock, mode="unit" if args.per_unit else "total",
                        c=catalogue_average(catalogue), parse=parse_quantity, ranker=args.ranker)

    unit = ranked[0]["compared_unit"]
    if args.ranker == "learned":
        heading = "pick chance"
    elif args.per_unit:
        heading = f"per {PER_UNIT[unit]} {unit}" if unit else "per unit"
    else:
        heading = "adjusted Rs"

    print(f'\n"{args.query}" with the {args.ranker} ranker (MADE-UP sample data)\n')
    print(f"{'#':<3}{'product':<36}{'store':<9}{'price':>6}{'+del':>6}{'rating':>8}{'reviews':>9}{heading:>13}")
    for i, r in enumerate(ranked, 1):
        if args.ranker == "learned":
            score = f"{r['learned_score']:.0%}"
        elif r["sort_value"] is None:
            score = "-"
        else:
            score = f"{r['sort_value']:.2f}"
        rating = r.get("rating") or "-"
        flag = r["label"] or r["note"] or r.get("relevance_note") or ""
        print(f"{i:<3}{r['title'][:35]:<36}{r['store']:<9}{r['price']:>6}{r['delivery_fee_used']:>6}"
              f"{rating:>8}{r.get('review_count') or 0:>9}{score:>13}  {flag}")
    better = "higher" if args.ranker == "learned" else "lower"
    print(f"\nIn the last column, {better} is better.")
    if len(found) > len(in_stock):
        print(f"{len(found) - len(in_stock)} out-of-stock product(s) not shown.")


if __name__ == "__main__":
    main()
