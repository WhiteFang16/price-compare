"""Learns a ranker from the training survey and tests it against your hand-tuned formula.

    python tools/train_ranker.py path/to/responses.csv [--out data/learned_ranker.json]

What it does, in plain steps
  1. Reads each person's answers to their 10 pair questions.
  2. Drops people who got a sanity question wrong (probably clicking at random).
  3. Measures how often people contradict themselves on the repeated pairs.
  4. Describes every pair with a few numbers (price ratio, star gap, reviews, ...).
  5. Hides 25% of the PAIRS, learns from the rest (logistic regression), then checks how often the
     learned model, your formula in scoring.py, and two simple rules guess the hidden answers.

"No clear preference" answers are left out of the fit. Nothing here changes scoring.py.
"""
import csv
import json
import math
import random
import re
import sys
from pathlib import Path
import scoring  # noqa: E402
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT), str(HERE)]
from make_training_survey import formula_total, total  # noqa: E402

PAIRS_PATH = ROOT / "survey" / "training_pairs.json"
AVERAGE_RATING = 4.0          # stand-in for a missing rating
HOLD_OUT = 0.25
RIDGE = 0.5                   # small penalty so a few answers can't make the weights silly
FEATURES = ["price ratio", "star gap", "star gap x price", "review volume", "no rating", "below 3 stars"]


def stars(p):
    return AVERAGE_RATING if p["rating"] is None else p["rating"]


def features(pair):
    """Numbers describing 'B compared with A'. Positive = B looks better on that feature (except price)."""
    a, b = pair["a"], pair["b"]
    mean_ln_price = math.log(math.sqrt(total(a) * total(b)) / 100)
    gap = stars(b) - stars(a)
    below = lambda p: 0.0 if p["rating"] is None else min(p["rating"] - 3, 0)
    return [
        math.log(total(b) / total(a)),
        gap,
        gap * mean_ln_price,
        math.log1p(b["reviews"]) - math.log1p(a["reviews"]),
        (b["rating"] is None) - (a["rating"] is None),
        below(b) - below(a),
    ]


def sigmoid(z):
    return 1 / (1 + math.exp(-max(min(z, 35), -35)))


def solve(m, v):
    """Solve m x = v by Gauss elimination (m is small)."""
    n = len(v)
    a = [row[:] + [v[i]] for i, row in enumerate(m)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(a[r][c]))
        a[c], a[p] = a[p], a[c]
        for r in range(n):
            if r != c:
                f = a[r][c] / a[c][c]
                a[r] = [x - f * y for x, y in zip(a[r], a[c])]
    return [a[i][n] / a[i][i] for i in range(n)]


def fit(rows, labels):
    """Logistic regression with no intercept (so swapping A and B flips the answer), by Newton steps."""
    k = len(rows[0])
    w = [0.0] * k
    for _ in range(30):
        grad = [RIDGE * wi for wi in w]
        hess = [[RIDGE if i == j else 0.0 for j in range(k)] for i in range(k)]
        for x, y in zip(rows, labels):
            p = sigmoid(sum(wi * xi for wi, xi in zip(w, x)))
            for i in range(k):
                grad[i] += (p - y) * x[i]
                for j in range(k):
                    hess[i][j] += p * (1 - p) * x[i] * x[j]
        step = solve(hess, grad)
        w = [wi - si for wi, si in zip(w, step)]
        if max(abs(s) for s in step) < 1e-8:
            break
    return w


def read_answers(csv_path):
    with open(csv_path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.reader(f))
    cols = {}
    for i, h in enumerate(rows[0]):
        m = re.match(r"\[(P\d+)\]", h.strip())
        if m:
            cols[m.group(1)] = i
    people = []
    for r in rows[1:]:
        ans = {}
        for pid, i in cols.items():
            text = r[i].strip() if i < len(r) else ""
            if text.startswith("Brand A"):
                ans[pid] = "a"
            elif text.startswith("Brand B"):
                ans[pid] = "b"
            elif text.startswith("No clear"):
                ans[pid] = "n"
        if ans:
            people.append(ans)
    return people


def accuracy(hits, n):
    p = hits / n if n else float("nan")
    return f"{p:6.1%}  (+/-{1.96 * math.sqrt(p * (1 - p) / n):.1%})" if n else "   n/a"


def main():
    args = sys.argv[1:]
    out = None
    if "--out" in args:
        i = args.index("--out")
        out = Path(args[i + 1])
        del args[i:i + 2]
    if len(args) != 1:
        sys.exit(__doc__)
    pairs = json.loads(PAIRS_PATH.read_text(encoding="utf-8"))["pairs"]
    people = read_answers(args[0])
    print(f"{len(people)} people answered pair questions")

    # 2. quality filter: both sanity pairs must be answered with the clearly better option
    kept = []
    for ans in people:
        controls = [pid for pid in ans if pairs[pid]["control"]]
        if controls and all(ans[pid] == pairs[pid]["expected"] for pid in controls):
            kept.append(ans)
    print(f"{len(people) - len(kept)} dropped for failing a sanity question, {len(kept)} kept\n")

    # 3. how often do people contradict themselves?
    agree = total_rep = 0
    for ans in kept:
        for pid, a in ans.items():
            orig = pairs[pid]["repeat_of"]
            if orig and orig in ans and a != "n" and ans[orig] != "n":
                total_rep += 1
                agree += pairs[pid][a] == pairs[orig][ans[orig]]      # same product chosen both times
    if total_rep:
        a = agree / total_rep
        q = (1 + math.sqrt(max(2 * a - 1, 0))) / 2      # if each answer matches the 'true' choice with prob q: a = q^2 + (1-q)^2
        print(f"Consistency: when the same pair came back with A and B swapped, people picked the same "
              f"product {a:.0%} of the time ({total_rep} repeats).")
        print(f"   That implies a single answer matches a person's 'true' choice about {q:.0%} of the time, "
              f"so no model can be expected to guess much better than that.\n")

    # 4. examples
    examples = []                                          # (group, pid, features, label)
    skipped = 0
    for ans in kept:
        for pid, a in ans.items():
            if pairs[pid]["control"]:
                continue
            if a == "n":
                skipped += 1
                continue
            group = pairs[pid]["repeat_of"] or pid
            examples.append((group, pid, features(pairs[pid]), 1 if a == "b" else 0))
    print(f"{len(examples)} answers to learn from ('no clear preference' left out: {skipped})")
    if len(examples) < 100:
        print("Fewer than 100 usable answers: the results below are not meaningful yet.")
        if len(examples) < 20:
            sys.exit()

    # 5. hold out whole pairs, learn on the rest. Repeat with 20 different random splits so one
    #    lucky or unlucky split cannot decide the result.
    groups = sorted({g for g, *_ in examples})

    def formula(e):
        p = pairs[e[1]]
        return formula_total(p["b"]) < formula_total(p["a"])

    def cheaper(e):
        p = pairs[e[1]]
        return total(p["b"]) < total(p["a"])

    def rating(e):
        p = pairs[e[1]]
        return (stars(p["b"]), -total(p["b"])) > (stars(p["a"]), -total(p["a"]))

    def one_split(seed):
        order = groups[:]
        random.Random(seed).shuffle(order)
        held = set(order[:max(1, round(HOLD_OUT * len(order)))])
        train = [e for e in examples if e[0] not in held]
        test = [e for e in examples if e[0] in held]
        w = fit([e[2] for e in train], [e[3] for e in train])
        learned = lambda e: sum(wi * xi for wi, xi in zip(w, e[2])) > 0
        per_pair = {}
        for e in test:
            per_pair.setdefault(e[1], []).append(e[3])
        best = sum(max(sum(v), len(v) - sum(v)) for v in per_pair.values())
        acc = lambda fn: sum(fn(e) == bool(e[3]) for e in test) / len(test)
        return {"learned": acc(learned), "formula": acc(formula), "cheaper": acc(cheaper),
                "rating": acc(rating), "best": best / len(test)}

    runs = [one_split(s) for s in range(20)]
    mean = lambda k: sum(r[k] for r in runs) / len(runs)
    sd = lambda k: math.sqrt(sum((r[k] - mean(k)) ** 2 for r in runs) / (len(runs) - 1))
    print(f"\n{len(groups)} pairs in total. 20 times: hide {round(HOLD_OUT * len(groups))} pairs at random, "
          "learn from the rest, then guess the answers to the hidden pairs.\n")
    print("How often each method guesses what people chose (average over the 20 splits, +/- spread):")
    for name, k in (("learned ranker", "learned"), ("your formula (scoring.py)", "formula"),
                    ("always the cheaper", "cheaper"), ("always the higher rating", "rating"),
                    ("best possible per pair*", "best")):
        print(f"   {name:<28}{mean(k):6.1%}  (+/-{sd(k):.1%})")
    print("   *always guessing each pair's majority answer: an upper limit, slightly optimistic.")
    wins = sum(r["learned"] > r["formula"] for r in runs)
    print(f"\nThe learned ranker beat your formula in {wins} of 20 splits "
          f"(average gain {mean('learned') - mean('formula'):+.1%}).")
    if wins < 15:
        print("   That is not a clear win: with this much data the two are about equally good.")
    w = fit([e[2] for e in examples], [e[3] for e in examples])      # final weights use every answer
    print()
    print("What the learned ranker pays attention to (B compared with A; bigger = matters more):")
    for name, wi in zip(FEATURES, w):
        print(f"   {name:<20}{wi:>7.2f}")
    print("   (price ratio should be negative: dearer loses; star gap positive: better rated wins;\n"
          "    'star gap x price' positive means stars matter more on expensive things)")
    if out:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps({"features": FEATURES, "weights": w, "trained_on_answers": len(examples),
                                   "no_intercept": True}, indent=1), encoding="utf-8")
        print(f"\nweights written to {out}")


if __name__ == "__main__":
    main()
