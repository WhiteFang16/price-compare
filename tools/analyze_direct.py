"""Reads the responses to the direct / training survey and compares them with what scoring.py assumes.

    python tools/analyze_direct.py path/to/responses.csv [survey/training_questions.json]

The second argument is only needed for the training survey (the default is the direct survey).
Get the CSV from the responses spreadsheet: File > Download > Comma Separated Values (.csv).
It only reads answers, it never changes scoring.py. You decide whether to change a constant.
"""
import csv
import json
import math
import re
import statistics as st
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT)]
import scoring  # noqa: E402

QUESTIONS_PATH = ROOT / "survey" / "direct_questions.json"
NEVER = {"tradeoff": 60, "unrated": 60, "thin": 40}   # stand-in value for "never / more than 50%"
PRICE_KINDS = ("tradeoff", "unrated", "thin")
GRID_KINDS = ("importance", "floorgrid", "topfactor")


def parse_answer(kind, text, anchor_price=None):
    """Turn the text of an answer into a number.

    tradeoff / unrated / thin: percent cheaper than the anchor price (negative = costs MORE)
    floor: the star rating
    Returns (value, never) where never is True for the 'would never pick it' answers.

    The listed choices are read exactly. A typed ("Other") answer is read as best it can be:
    a rupee amount, a percentage, or for the floor questions a number of stars. Anything else
    ("depends", "idk") raises ValueError and is left out of the numbers.
    """
    text = text.strip()
    if kind == "floor":
        m = re.search(r"\d+(?:\.\d+)?", text)
        if m and 0.5 <= float(m.group()) <= 5:
            return float(m.group()), False
        raise ValueError(f"cannot read a rating from: {text!r}")
    if "never" in text.lower():
        return NEVER[kind], True
    if "same price" in text:
        return 0.0, False
    m = re.search(r"\((\d+)% cheaper\)", text)
    if m:
        return float(m.group(1)), False
    m = re.search(r"\((\d+)% more\)", text)
    if m:
        return -float(m.group(1)), False
    # typed answer from here on
    cleaned = text.replace(",", "")
    m = re.search(r"(\d+(?:\.\d+)?)\s*%", cleaned)
    if m:
        pct = float(m.group(1))
        return (-pct if re.search(r"more|extra|higher|premium|costlier", cleaned.lower()) else pct), False
    m = re.search(r"\d+(?:\.\d+)?", cleaned)
    if m and anchor_price and float(m.group()) > 0:
        return 100 * (1 - float(m.group()) / anchor_price), False     # a price they typed
    raise ValueError(f"cannot read an answer from: {text!r}")


def parse_review_count(text):
    """'How many reviews before you trust a rating?' -> (number, ignores_reviews)."""
    text = text.strip()
    if "don't look" in text.lower() or "dont look" in text.lower():
        return None, True
    m = re.search(r"\d[\d,]*(?:\.\d+)?", text)
    if not m:
        raise ValueError(f"cannot read a number of reviews from: {text!r}")
    return float(m.group().replace(",", "")), False


def midpoint(value, levels):
    """People pick the step at or above what they really want, so the truth lies between the
    step below and the step they picked. Using the middle of that gap removes the upward bias."""
    below = [v for v in levels if v < value]
    return (value + max(below)) / 2 if below else value


def formula_discount(price, rating_a, reviews_a, rating_b, reviews_b, c=None):
    """% cheaper that B must be for scoring.py to rate B and A as equal (A is the better one)."""
    c = scoring.DEFAULT_C if c is None else c
    bayes = lambda r, v: scoring.bayesian_rating(r, v, c)
    target = price - scoring.rating_adjustment(price, bayes(rating_a, reviews_a), c)
    bb = bayes(rating_b, reviews_b)
    lo, hi = 0.0, price * 3
    for _ in range(60):                       # effective cost rises with price, so bisect
        mid = (lo + hi) / 2
        if mid - scoring.rating_adjustment(mid, bb, c) < target:
            lo = mid
        else:
            hi = mid
    return 100 * (1 - lo / price)


def load(csv_path, questions):
    by_id = {q["id"]: q for q in questions}
    with open(csv_path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.reader(f))
    header, data = rows[0], rows[1:]
    col, gridcol = {}, {}
    for i, h in enumerate(header):
        m = re.match(r"(Q\d\d)\b", h.strip())
        if not m or m.group(1) not in by_id:
            continue
        qid = m.group(1)
        if by_id[qid]["kind"] in GRID_KINDS:               # a grid has one column per row: "title [row]"
            r = re.search(r"\[(.+)\]\s*$", h.strip())
            if r:
                gridcol.setdefault(qid, {})[r.group(1)] = i
        else:
            col[qid] = i
    missing = [qid for qid, q in by_id.items() if qid not in (gridcol if q["kind"] in GRID_KINDS else col)]
    if missing:
        sys.exit(f"these questions are missing from the CSV header: {missing}")
    levels = {qid: [parse_answer("floor" if q["kind"] == "floor" else q["kind"], c)[0]
                    for c in q["choices"] if "never" not in c.lower()]
              for qid, q in by_id.items() if q["kind"] in PRICE_KINDS or q["kind"] == "floor"}
    people, comments, stats = [], [], {"typed": 0, "unreadable": 0}
    for r in data:
        person = {}
        for qid, q in by_id.items():
            kind = q["kind"]
            if kind == "habit":
                continue
            if kind in GRID_KINDS:
                cells = {}
                for row, i in gridcol[qid].items():
                    text = r[i].strip() if i < len(r) else ""
                    if not text:
                        continue
                    try:
                        if kind == "floorgrid":
                            cells[row] = parse_answer("floor", text)[0]
                        else:                       # importance: 1 to 5; topfactor: which column was picked
                            cells[row] = q["columns"].index(text) + (1 if kind == "importance" else 0)
                    except ValueError:
                        stats["unreadable"] += 1
                person[qid] = cells
                continue
            text = r[col[qid]].strip() if col[qid] < len(r) else ""
            if kind == "comment":
                if text:
                    comments.append((qid, text))
                continue
            if not text:
                person[qid] = None
                continue
            typed = text not in q["choices"]
            try:
                if kind == "reviewcount":
                    value, never = parse_review_count(text)
                else:
                    value, never = parse_answer(kind, text, q.get("price"))
            except ValueError:
                stats["unreadable"] += 1
                person[qid] = None
                continue
            if typed:
                stats["typed"] += 1
            elif kind in PRICE_KINDS and not never:
                value = midpoint(value, levels[qid])      # typed answers are exact: no midpoint
            person[qid] = (value, never)
        people.append(person)
    return people, comments, stats


def consistent(person, ids):
    """A bigger star gap at the same price must not need a SMALLER discount."""
    for price in (100, 1000):
        qs = sorted((ids[q]["gap"], person[q][0]) for q in ids
                    if ids[q].get("price") == price and "gap" in ids[q] and person.get(q))
        if any(b[1] < a[1] for a, b in zip(qs, qs[1:])):
            return False
    return True


def median(values):
    return st.median(values) if values else float("nan")


def main():
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    path = Path(sys.argv[2]) if len(sys.argv) == 3 else QUESTIONS_PATH
    questions = json.loads(path.read_text(encoding="utf-8"))["questions"]
    ids = {q["id"]: q for q in questions}
    people, comments, stats = load(sys.argv[1], questions)
    good = [p for p in people if consistent(p, ids)]
    print(f"{len(people)} responses read, {len(people) - len(good)} dropped as inconsistent "
          f"(asked for a smaller discount for a bigger star gap), {len(good)} used\n")
    print(f"{stats['typed']} typed answers were read as numbers, {stats['unreadable']} could not be read "
          "and are left out of the numbers (they are not counted as a vote either way)\n")
    if len(good) < 5:
        print("Fewer than 5 usable responses: the numbers below are not meaningful yet.\n")
    of = lambda *kinds: [q for q in questions if q["kind"] in kinds]
    answers = lambda qid: [p[qid] for p in good if p.get(qid)]
    anchor = 4.5
    numbers = iter(range(1, 20))
    sec = lambda: next(numbers)

    for q in of("topfactor"):
        print(f"{sec()}) WHAT MATTERS MOST, by price range (share of people who picked each)")
        cells = [c for c in answers(q["id"]) if c]
        print(f"   {'price range':<20}" + "".join(f"{c.split(' (')[0]:>19}" for c in q["columns"]) + f"{'n':>6}")
        for row in q["rows"]:
            picks = [c[row] for c in cells if row in c]
            shares = [sum(p == i for p in picks) / len(picks) if picks else float("nan") for i in range(len(q["columns"]))]
            print(f"   {row:<20}" + "".join(f"{s:>19.0%}" for s in shares) + f"{len(picks):>6}")
        print("   scoring.py assumes stars matter more as things get dearer: look for the 'Star rating' column rising "
              "and the 'Price' column falling from top to bottom.\n")

    imp = of("importance")
    if imp:
        print(f"{sec()}) HOW MUCH EACH FACTOR MATTERS, by price range")
        print("   average answer from 1 (doesn't matter) to 5 (extremely); in brackets, the share who said Very or Extremely")
        print(f"   {'price range':<20}{'price':>14}{'star rating':>14}{'reviews':>14}{'n':>6}")
        means = []
        for q in imp:
            cells = [c for c in answers(q["id"]) if c]
            line = f"   {q['bracket']:<20}"
            row_means = []
            for f_i, factor in enumerate(q["rows"]):
                vals = [c[factor] for c in cells if factor in c]
                row_means.append(st.mean(vals) if vals else float("nan"))
                share = sum(v >= 4 for v in vals) / len(vals) if vals else float("nan")
                line += f"{row_means[-1]:>7.1f} ({share:>4.0%})"
            means.append(row_means)
            print(line + f"{len(cells):>6}")
        if len(means) > 1:
            print(f"   Star rating matters {means[-1][1] - means[0][1]:+.1f} points more in the top price range than the "
                  f"bottom one; price matters {means[-1][0] - means[0][0]:+.1f} points. "
                  "scoring.py assumes stars matter MORE as things get dearer.\n")

    trade = of("tradeoff")
    if trade:
        print(f"{sec()}) PRICE vs STARS: median discount people want for a lower-rated brand")
        print(f"{'price':>7} {'gap':>5} {'n':>4} {'survey':>8} {'formula':>8} {'never':>6}   per 0.1 star: survey / formula")
        xs, ys = [], []
        for q in trade:
            got = answers(q["id"])
            vals = [g[0] for g in got]
            never = sum(g[1] for g in got) / max(len(got), 1)
            want = median(vals)
            pred = formula_discount(q["price"], anchor, 1000, round(anchor - q["gap"], 1), 1000)
            steps = q["gap"] * 10
            print(f"{q['price']:>7} {q['gap']:>5} {len(vals):>4} {want:>7.1f}% {pred:>7.1f}% {never:>5.0%}"
                  f"   {want / steps:>5.2f}% / {pred / steps:.2f}%")
            if q["gap"] == 0.6:
                for g in got:
                    xs.append(math.log(q["price"]))
                    ys.append(g[0] / steps)
        if len(set(xs)) > 1:
            slope, intercept = st.linear_regression(xs, ys)
            print("\n   Fitted from the survey: % per 0.1 star = "
                  f"{intercept:.2f} + {slope:.2f} * ln(price)")
            print("   price   survey-fit   scoring.py k_percent")
            for price in (40, 100, 300, 1000, 3000, 8000):
                print(f"   {price:>5}   {intercept + slope * math.log(price):>8.2f}%   {scoring.k_percent(price):>8.2f}%")
            print("   (a 'never' answer is counted as 60%, so expensive-item numbers can be too low;"
                  " the pair questions in the training survey say more about this)")
        print()

    floors = of("floor")
    if floors:
        print(f"{sec()}) LOWEST RATING you would buy (the 'too low rating' cut-off)")
        print(f"{'price':>7} {'n':>4} {'survey median':>14} {'scoring.py':>11}")
        for q in floors:
            vals = [g[0] for g in answers(q["id"])]
            print(f"{q['price']:>7} {len(vals):>4} {median(vals):>14.1f} {scoring.min_acceptable_rating(q['price']):>11.1f}")
        print()

    for q in of("floorgrid"):
        print(f"{sec()}) LOWEST RATING you would buy, by price range (the 'too low rating' cut-off)")
        print(f"   {'price range':<20}{'n':>5}{'survey median':>15}{'scoring.py':>12}   (what scoring.py uses inside the range)")
        cells = [c for c in answers(q["id"]) if c]
        spans = q.get("spans") or [[m, m] for m in q["mids"]]
        for row, (lo, hi) in zip(q["rows"], spans):
            vals = [c[row] for c in cells if row in c]
            ends = sorted({scoring.min_acceptable_rating(lo), scoring.min_acceptable_rating(hi - 1 if hi > lo else hi)})
            theirs = "-".join(f"{e:.1f}" for e in ends)
            print(f"   {row:<20}{len(vals):>5}{median(vals):>15.1f}{theirs:>12}")
        print()

    for q in of("reviewcount"):
        got = answers(q["id"])
        counts = [g[0] for g in got if g[0] is not None]
        ignore = sum(g[1] for g in got) / max(len(got), 1)
        print(f"{sec()}) HOW MANY REVIEWS before people trust a rating")
        print(f"   median {median(counts):.0f} reviews ({len(counts)} answers); {ignore:.0%} say they don't look at the count at all.")
        print(f"   scoring.py's M = {scoring.M}: a rating counts for about half its face value at {scoring.M} reviews "
              f"and more as reviews grow.\n")

    review_kinds = of("unrated", "thin")
    if review_kinds:
        print(f"{sec()}) NEW and THINLY-REVIEWED products (A: Rs100, 4.2 stars, 1500 reviews)")
        for q in review_kinds:
            got = answers(q["id"])
            vals = [g[0] for g in got]
            never = sum(g[1] for g in got) / max(len(got), 1)
            if q["kind"] == "unrated":
                pred, what = formula_discount(100, 4.2, 1500, None, 0), "no rating"
            else:
                pred, what = formula_discount(100, 4.2, 1500, 4.8, 12), "4.8 stars, 12 reviews"
            print(f"   B = {what:<22} survey median: {median(vals):>5.1f}% cheaper   formula: {pred:>5.1f}%   never: {never:.0%}")
        print("   (negative = people would pay MORE for B)\n")

    print("(listed answers come in steps, so each is counted as the middle of its step: expect an error of "
          "about half a step, 2 to 5 points)")
    if comments:
        print(f"\n{sec()}) IN THEIR OWN WORDS ({len(comments)} written answers, read these: they say WHY)")
        for qid, text in comments[:40]:
            print(f"   {qid}: {text}")
        if len(comments) > 40:
            print(f"   ... and {len(comments) - 40} more in the CSV")
    print("\nHow to read it: if the survey number is much bigger than the formula's, people care more "
          "about ratings than scoring.py assumes at that price, and K_MIN/K_MAX/K_MID_PRICE can be "
          "raised; if it is much smaller, lower them. With fewer than ~30 people, treat it as a hint.")


if __name__ == "__main__":
    main()
