"""Run your real product data through search + ranking and print what happens.

Run from the project root:
    python check_data.py "amul milk"
    python check_data.py "amul milk" --mode unit --top 10
    python check_data.py "amul milk" --data data/products.json --mode unit --unit ml

What to look at:
  * the coverage report (how many items have ratings, review counts, parseable sizes)
  * the table: `raw#` is the position if you ranked by price + delivery only,
    `#` is the final position. Differences are the effect of ratings.
  * the PASS/FAIL checks at the bottom (internal consistency, not "is it good").
"""
import argparse
import json
import sys
from pathlib import Path

from src.quantity import parse_quantity
from src.ranking import search
from src.scoring import rank_items, catalogue_average


def fmt(x, nd=2):
    return "-" if x is None else f"{x:.{nd}f}"


def load_products(path):
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(raw, dict):
        raw = raw.get("products", [])
    return raw


def is_usable(p):
    price = p.get("price")
    return bool(p.get("title")) and isinstance(price, (int, float)) and price > 0


def coverage_report(products, usable):
    def count(pred):
        return sum(1 for p in usable if pred(p))

    print(f"Items in file: {len(products)}   usable (title + positive price): {len(usable)}")
    print(f"  with rating:        {count(lambda p: p.get('rating'))}")
    print(f"  with review_count:  {count(lambda p: p.get('review_count'))}")
    print(f"  with delivery_fee:  {count(lambda p: p.get('delivery_fee') is not None)}")
    print(f"  with in_stock key:  {count(lambda p: 'in_stock' in p)}"
          "   (search() only returns in-stock items)")
    unparsed = [p["title"] for p in usable if not parse_quantity(p["title"])]
    print(f"  size NOT parseable: {len(unparsed)}")
    for t in unparsed[:5]:
        print(f"      e.g. {t}")


def print_table(ranked, top):
    # baseline = same ranking WITHOUT the rating adjustment (same mode, same unit)
    def raw_value(r):
        base = r["price"] + r["delivery_fee_used"]
        if r["sort_value"] is None:
            return (1, 0)                       # non-comparable sizes go last
        if r["unit_price_comparable"] is None:  # total mode
            return (0, base)
        return (0, r["sort_value"] * base / r["effective_cost"])  # unit mode

    raw_order = sorted(ranked, key=raw_value)
    raw_pos = {id(r): i + 1 for i, r in enumerate(raw_order)}
    head = (f"{'#':>2} {'raw#':>4}  {'title':<36} {'price':>7} {'rate':>5} {'revs':>6} "
            f"{'bayes':>5} {'adj':>7} {'fee':>6} {'cost':>8} {'unit':>8}  flags")
    print(head)
    print("-" * len(head))
    for i, r in enumerate(ranked[:top], 1):
        flags = r["label"] or r["note"] or ""
        print(f"{i:>2} {raw_pos[id(r)]:>4}  {r['title'][:36]:<36} {fmt(r['price']):>7} "
              f"{fmt(r.get('rating'), 1):>5} {r.get('review_count') or '-':>6} "
              f"{fmt(r['bayes_rating']):>5} {r['rating_adjustment']:>+7.2f} "
              f"{fmt(r['delivery_fee_used'], 0):>6} {fmt(r['effective_cost']):>8} "
              f"{fmt(r['sort_value']):>8}  {flags}")
    moved = sum(1 for i, r in enumerate(ranked, 1) if raw_pos[id(r)] != i)
    print(f"\n{moved} of {len(ranked)} items sit in a different position than the same "
          "ranking would give without the rating adjustment (raw# column).")


def run_checks(ranked):
    problems = []

    def check(name, ok):
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}")
        if not ok:
            problems.append(name)

    ok_rows = [r for r in ranked if not r["too_low_rating"]]
    low_rows = [r for r in ranked if r["too_low_rating"]]

    def tier_sorted(rows):
        vals = [r["sort_value"] for r in rows if r["sort_value"] is not None]
        none_seen = False
        for r in rows:                       # comparable rows must come before the rest
            if r["sort_value"] is None:
                none_seen = True
            elif none_seen:
                return False
        return vals == sorted(vals)

    check("low-rated items are all after the others",
          all(not r["too_low_rating"] for r in ranked[:len(ok_rows)]))
    check("main tier is sorted by cost, comparable items first", tier_sorted(ok_rows))
    check("low-rated tier is sorted by cost too", tier_sorted(low_rows))
    check("no negative effective cost", all(r["effective_cost"] >= 0 for r in ranked))
    check("every item has a numeric delivery fee",
          all(isinstance(r["delivery_fee_used"], (int, float)) for r in ranked))
    return problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("query")
    ap.add_argument("--data", default="data/products.json")
    ap.add_argument("--mode", choices=["total", "unit"], default="total")
    ap.add_argument("--unit", choices=["g", "ml", "pcs"])
    ap.add_argument("--top", type=int, default=15)
    args = ap.parse_args()

    products = load_products(args.data)
    usable = [p for p in products if is_usable(p)]
    coverage_report(products, usable)

    c = catalogue_average(usable)
    print(f"\nCatalogue average rating (C): {c:.2f}")

    results = search(args.query, usable)
    print(f"Search {args.query!r}: {len(results)} in-stock match(es)\n")
    if not results:
        if usable and not any("in_stock" in p for p in usable):
            print("No item has an 'in_stock' key, so search() filters everything out.")
        return

    ranked = rank_items(results, mode=args.mode, c=c, parse=parse_quantity, unit=args.unit)
    if args.mode == "unit":
        print(f"Unit compared: {ranked[0]['compared_unit']}\n")
    print_table(ranked, args.top)

    print("\nConsistency checks:")
    problems = run_checks(ranked)
    if problems:
        sys.exit(1)


if __name__ == "__main__":
    main()
