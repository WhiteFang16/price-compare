"""Run your real product data through categories + search + ranking and print what happens.

Run from the project root:
    python check_data.py "milk"
    python check_data.py "milk" --mode unit --top 10
    python check_data.py "milk" --data data/products.json --mode unit --unit ml

What to look at:
  * the coverage report (ratings, review counts, parseable sizes, categories)
  * the category averages (the per-category rating each item is judged against)
  * the table: `raw#` is the position the same ranking would give WITHOUT the rating
    adjustment, `#` is the final position. Differences are the effect of ratings.
  * the PASS/FAIL checks at the bottom (internal consistency, not "is it good").
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from src.quantity import parse_quantity
from src.categories import load_taxonomy, assign_categories, search_with_categories, categorize
from src.scoring import rank_items, catalogue_average, category_averages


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
          "   (search only returns in-stock items)")
    unparsed = [p["title"] for p in usable if not parse_quantity(p["title"])]
    print(f"  size NOT parseable: {len(unparsed)}")
    for t in unparsed[:5]:
        print(f"      e.g. {t}")
    uncategorised = [p["title"] for p in usable if not p.get("category")]
    print(f"  no category:        {len(uncategorised)}")
    for t in uncategorised[:5]:
        print(f"      e.g. {t}")
    counts = Counter(p["category"] for p in usable if p.get("category"))
    print("  categories:         " + ", ".join(f"{k} ({v})" for k, v in counts.most_common()))


def raw_value(r):
    """Sort value the same ranking would use WITHOUT the rating adjustment."""
    base = r["price"] + r["delivery_fee_used"]
    if r["sort_value"] is None:
        return (1, 0)                           # non-comparable sizes go last
    if r["unit_price_comparable"] is None:      # total mode
        return (0, base)
    return (0, r["sort_value"] * base / r["effective_cost"])   # unit mode


def print_table(ranked, top):
    raw_order = sorted(ranked, key=lambda r: (r["relevance_tier"],) + raw_value(r))
    raw_pos = {id(r): i + 1 for i, r in enumerate(raw_order)}
    head = (f"{'#':>2} {'raw#':>4}  {'title':<34} {'price':>7} {'rate':>5} {'revs':>6} "
            f"{'bayes':>5} {'adj':>7} {'fee':>5} {'cost':>8} {'unit':>8}  {'category':<17} flags")
    print(head)
    print("-" * len(head))
    for i, r in enumerate(ranked[:top], 1):
        flags = "; ".join(x for x in (r["label"], r.get("relevance_note"), r["note"]) if x)
        print(f"{i:>2} {raw_pos[id(r)]:>4}  {r['title'][:34]:<34} {fmt(r['price']):>7} "
              f"{fmt(r.get('rating'), 1):>5} {r.get('review_count') or '-':>6} "
              f"{fmt(r['bayes_rating']):>5} {r['rating_adjustment']:>+7.2f} "
              f"{fmt(r['delivery_fee_used'], 0):>5} {fmt(r['effective_cost']):>8} "
              f"{fmt(r['sort_value']):>8}  {(r.get('category') or '-')[:17]:<17} {flags}")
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

    def grouped_sorted(rows):
        return all(tier_sorted([r for r in rows if r["relevance_tier"] == t])
                   for t in sorted({r["relevance_tier"] for r in rows}))

    keys = [(r["too_low_rating"], r["relevance_tier"]) for r in ranked]
    check("low-rated items are all after the others",
          all(not r["too_low_rating"] for r in ranked[:len(ok_rows)]))
    check("relevance tiers never go backwards inside each rating group", keys == sorted(keys))
    check("each relevance tier is sorted by cost, comparable items first", grouped_sorted(ok_rows))
    check("low-rated items are sorted the same way", grouped_sorted(low_rows))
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

    taxonomy = load_taxonomy()
    products = load_products(args.data)
    usable = assign_categories([p for p in products if is_usable(p)], taxonomy)
    coverage_report(products, usable)

    c = catalogue_average(usable)
    cat_c = category_averages(usable, c)
    print(f"\nCatalogue average rating (C): {c:.2f}")
    print("Category averages (pulled toward C; fewer reviews = closer to C):")
    for name, value in sorted(cat_c.items()):
        print(f"  {name:<20} {value:.2f}")

    results = search_with_categories(args.query, usable, taxonomy)
    print(f"\nQuery category: {categorize(args.query, taxonomy) or '(none, plain title match)'}")
    print(f"Search {args.query!r}: {len(results)} in-stock match(es)\n")
    if not results:
        if usable and not any("in_stock" in p for p in usable):
            print("No item has an 'in_stock' key, so search filters everything out.")
        return

    ranked = rank_items(results, mode=args.mode, c=c, parse=parse_quantity,
                        unit=args.unit, category_c=cat_c)
    if args.mode == "unit":
        print(f"Unit compared: {ranked[0]['compared_unit']}\n")
    print_table(ranked, args.top)

    print("\nConsistency checks:")
    problems = run_checks(ranked)
    if problems:
        sys.exit(1)


if __name__ == "__main__":
    main()
