"""Refits a few constants of the scoring formula on survey answers, then compares three rankers.

    python tools/tune_formula.py data/responses.csv --swap data/responses_new.csv \\
        --new data/responses_new2.csv [--out data/tuned_formula.json]

The three rankers
  original  the hand-set constants in scoring.py, frozen (never fitted on anything)
  tuned     the SAME formula with 4 constants refitted: M, K_MIN, K_MAX, UNRATED_OFFSET
  learned   the 6-weight logistic model from train_ranker.py

The honesty rule: anything fitted on data is never scored on that same data.
  * Fitting uses the FIRST file only (data/responses.csv).
  * Row 1 of the table hides 25% of that file's PAIRS, fits on the rest, scores the hidden pairs
    (20 random splits, like train_ranker.py).
  * The other rows score the final fit on other groups of people.
  * Caveat: every group answered the same 80 pairs, so the other rows are "new people, same
    pairs", not "new pairs".

Nothing here edits scoring.py. --out only writes the tuned constants to a JSON file.
"""
import json
import math
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT), str(HERE)]
import scoring  # noqa: E402
from train_ranker import read_answers, features, fit, accuracy, PAIRS_PATH, HOLD_OUT  # noqa: E402
from make_training_survey import total  # noqa: E402

C = scoring.DEFAULT_C                     # the survey's products have no catalogue, so C = 4.0

# the search grid: coarse on purpose, so ~160 answers can't fit noise
GRID = {
    "M": [10, 20, 30, 50, 80, 150],
    "K_MIN": [0.5, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0],
    "K_MAX": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0],
    "UNRATED_OFFSET": [-1.5, -1.25, -1.0, -0.75, -0.5, -0.25, 0.0],
}
TEMPERATURES = [1, 2, 3, 5, 8, 12, 18, 27, 40, 60]       # how sharply a cost gap decides a choice
SPLITS = 20


# ---------------- the formula, with or without tuned constants ----------------
def cost(p, params=None):
    """Rating-adjusted cost of one survey product. params=None = the original constants."""
    t = total(p)
    bayes = scoring.bayesian_rating(p["rating"], p["reviews"], C, params=params)
    return t - scoring.rating_adjustment(t, bayes, C, params)


def formula_picks_b(pair, params=None):
    return cost(pair["b"], params) < cost(pair["a"], params)


# ---------------- data ----------------
def usable_people(csv_path, pairs, first_set_only=True):
    """People who passed the sanity pair. first_set_only keeps each person's lowest set number
    (a converted form once ran on into later sets). Returns (people, kept)."""
    people = read_answers(csv_path)
    if first_set_only:
        for i, ans in enumerate(people):
            first = min(pairs[pid]["set"] for pid in ans)
            people[i] = {pid: a for pid, a in ans.items() if pairs[pid]["set"] == first}
    kept = []
    for ans in people:
        controls = [pid for pid in ans if pairs[pid]["control"]]
        if controls and all(ans[pid] == pairs[pid]["expected"] for pid in controls):
            kept.append(ans)
    return people, kept


def to_examples(kept, pairs):
    """(group, pid, label) with label 1 = chose B. 'No clear preference' and sanity pairs left out."""
    out = []
    for ans in kept:
        for pid, a in ans.items():
            if pairs[pid]["control"] or a == "n":
                continue
            out.append((pairs[pid]["repeat_of"] or pid, pid, 1 if a == "b" else 0))
    return out


# ---------------- fitting the constants ----------------
def log_sigmoid(z):
    return -math.log1p(math.exp(-z)) if z > -30 else z


def all_combos():
    for m in GRID["M"]:
        for kmin in GRID["K_MIN"]:
            for kmax in GRID["K_MAX"]:
                if kmin > kmax:
                    continue
                for off in GRID["UNRATED_OFFSET"]:
                    yield {"M": m, "K_MIN": kmin, "K_MAX": kmax, "UNRATED_OFFSET": off}


def build_table(pairs):
    """For every combo, ln(cost of A / cost of B) per pair. Positive = formula says B is cheaper."""
    combos = list(all_combos())
    table = []
    for params in combos:
        table.append({pid: math.log(cost(p["a"], params) / cost(p["b"], params))
                      for pid, p in pairs.items() if not p["control"]})
    return combos, table


def fit_params(examples, combos, table):
    """Pick the combo (and temperature) with the best log-likelihood on the examples.
    P(chose B) = sigmoid(temperature * ln(cost A / cost B)). Ties go to the earlier grid entry."""
    nb, na = {}, {}
    for _, pid, y in examples:
        (nb if y else na)[pid] = (nb if y else na).get(pid, 0) + 1
    pids = sorted(set(nb) | set(na))
    best = None
    for params, lr in zip(combos, table):
        for temp in TEMPERATURES:
            ll = sum(nb.get(pid, 0) * log_sigmoid(temp * lr[pid]) +
                     na.get(pid, 0) * log_sigmoid(-temp * lr[pid]) for pid in pids)
            if best is None or ll > best[0] + 1e-9:
                best = (ll, params, temp)
    return best


def loglik_of(params, temp, examples, pairs):
    ll = 0.0
    for _, pid, y in examples:
        lr = math.log(cost(pairs[pid]["a"], params) / cost(pairs[pid]["b"], params))
        ll += log_sigmoid(temp * lr) if y else log_sigmoid(-temp * lr)
    return ll


# ---------------- scoring the three rankers ----------------
def make_rankers(tuned_params, weights, pairs):
    def learned(pid):
        return sum(w * x for w, x in zip(weights, features(pairs[pid]))) > 0
    return {
        "original formula": lambda pid: formula_picks_b(pairs[pid]),
        "tuned formula": lambda pid: formula_picks_b(pairs[pid], tuned_params),
        "learned model": learned,
        "always the cheaper": lambda pid: total(pairs[pid]["b"]) < total(pairs[pid]["a"]),
    }


def score_group(kept, pairs, rankers):
    hits = {name: 0 for name in rankers}
    n = 0
    for ans in kept:
        for pid, a in ans.items():
            if pairs[pid]["control"] or a == "n":
                continue
            n += 1
            for name, pick in rankers.items():
                hits[name] += pick(pid) == (a == "b")
    return hits, n


def main():
    args = sys.argv[1:]

    def option(flag):
        if flag in args:
            i = args.index(flag)
            value = Path(args[i + 1])
            del args[i:i + 2]
            return value
        return None

    out, swap, new = option("--out"), option("--swap"), option("--new")
    if len(args) != 1:
        sys.exit(__doc__)
    pairs = json.loads(PAIRS_PATH.read_text(encoding="utf-8"))["pairs"]

    people, kept = usable_people(args[0], pairs)
    train = to_examples(kept, pairs)
    print(f"Fitting file: {len(people)} people, {len(kept)} passed the sanity pair, {len(train)} usable answers.")
    if len(train) < 100:
        print("Fewer than 100 usable answers: treat everything below as a rough guide only.")
    seen = {pid for _, pid, _ in train}

    # ---- 1. fit on ALL of the fitting file
    combos, table = build_table(pairs)
    ll, tuned, temp = fit_params(train, combos, table)
    ll_orig = max(loglik_of(scoring.ORIGINAL_PARAMS, t, train, pairs) for t in TEMPERATURES)
    print(f"\nTuned constants (grid search, {len(combos)} combinations):")
    print(f"   {'':<16}{'original':>10}{'tuned':>10}")
    for k in ("M", "K_MIN", "K_MAX", "UNRATED_OFFSET"):
        print(f"   {k:<16}{scoring.ORIGINAL_PARAMS[k]:>10}{tuned[k]:>10}")
    print("   value of 0.1 star as % of price, by price:")
    for price in (50, 300, 1000, 5000):
        print(f"      Rs {price:<6}{scoring.k_percent(price):>8.1f}%{scoring.k_percent(price, tuned):>9.1f}%")
    edges = [k for k in GRID if tuned[k] in (min(GRID[k]), max(GRID[k]))]
    if edges:
        print(f"   note: {', '.join(edges)} landed on the edge of the search grid, so the data may want even "
              "more than that; with this little data, don't read the exact value as precise.")
    print(f"   fit quality on the fitting data (log-likelihood, higher is better): "
          f"original {ll_orig:.1f}, tuned {ll:.1f}   <- this is NOT an accuracy, it was fitted on this data")

    # ---- 2. honest accuracy on the fitting file: hide pairs, fit on the rest, score the hidden ones
    groups = sorted({g for g, *_ in train})
    names = ["original formula", "tuned formula", "learned model", "always the cheaper"]
    runs = []
    wins_vs_orig = 0
    for seed in range(SPLITS):
        order = groups[:]
        random.Random(seed).shuffle(order)
        held = set(order[:max(1, round(HOLD_OUT * len(order)))])
        tr = [e for e in train if e[0] not in held]
        te = [e for e in train if e[0] in held]
        _, p_fit, _ = fit_params(tr, combos, table)
        w = fit([features(pairs[pid]) for _, pid, _ in tr], [y for *_, y in tr])
        rankers = make_rankers(p_fit, w, pairs)
        run = {name: sum(rankers[name](pid) == bool(y) for _, pid, y in te) / len(te) for name in names}
        runs.append(run)
        wins_vs_orig += run["tuned formula"] > run["original formula"]
    mean = lambda k: sum(r[k] for r in runs) / len(runs)
    sd = lambda k: math.sqrt(sum((r[k] - mean(k)) ** 2 for r in runs) / (len(runs) - 1))

    # ---- 3. final models, scored on other groups of people
    w_final = fit([features(pairs[pid]) for _, pid, _ in train], [y for *_, y in train])
    rankers = make_rankers(tuned, w_final, pairs)

    rows = [("Fitting file, hidden pairs (mean of 20 splits)", {n: mean(n) for n in names}, {n: sd(n) for n in names})]
    groups_to_score = []
    for label, path, first_only in (("SurveySwap, first set only", swap, True),
                                    ("SurveySwap, every answer", swap, False),
                                    ("Newest group, first set only", new, True)):
        if path:
            ppl, k = usable_people(path, pairs, first_only)
            groups_to_score.append((label, len(ppl), len(k), score_group(k, pairs, rankers)))

    width = 38
    print(f"\n{'Accuracy: how often the ranker guesses what a person chose':<{width + 12}}")
    print(f"{'':<{width}}" + "".join(f"{n:>21}" for n in names))
    print(f"{rows[0][0]:<{width}}" + "".join(f"{rows[0][1][n]:>14.1%} (+/-{rows[0][2][n]:.0%})" for n in names)
          + f"   (spread over splits; {len(train)} answers in the file)")
    for label, n_people, n_kept, (hits, n) in groups_to_score:
        print(f"{label:<{width}}" + "".join(f"{hits[nm] / n:>21.1%}" for nm in names)
              + f"   n={n} answers, {n_kept} of {n_people} people kept, 95% margin about +/-{1.96 * math.sqrt(.25 / n):.0%}")
    print(f"\nTuned formula beat the original formula in {wins_vs_orig} of {SPLITS} hidden-pair splits "
          f"(average {mean('tuned formula') - mean('original formula'):+.1%}).")
    overlap = sum(1 for p in seen) / sum(1 for p in pairs.values() if not p["control"])
    print(f"Everyone answered the same 80 pairs; the fitting file covered {overlap:.0%} of the non-sanity pairs. "
          "So the other rows test NEW PEOPLE on pairs the fit has already seen, which is easier than new pairs.")
    print("The pairs were also picked to be near-ties for the original formula, so its score here "
          "understates how it does on ordinary product lists.")

    if out:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps({
            "params": tuned, "temperature": temp, "grid": GRID,
            "trained_on_answers": len(train), "trained_on_people": len(kept),
            "note": "fitted on the first survey batch only; see tools/tune_formula.py",
        }, indent=1), encoding="utf-8")
        print(f"\ntuned constants written to {out}")


if __name__ == "__main__":
    main()
