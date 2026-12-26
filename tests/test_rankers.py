"""Tests for the three rankers (original / tuned / learned) and for tools/tune_formula.py.

    python tests/test_rankers.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT), str(ROOT / "tools")]
import scoring  # noqa: E402
from scoring import rank_items  # noqa: E402
import train_ranker  # noqa: E402
import tune_formula  # noqa: E402
from make_training_survey import formula_total  # noqa: E402

C = 4.0
PAIRS = json.loads((ROOT / "survey" / "training_pairs.json").read_text(encoding="utf-8"))["pairs"]
TUNED = {"M": 80, "K_MIN": 5.0, "K_MAX": 5.0, "UNRATED_OFFSET": -1.0}      # explicit, so the test doesn't depend on the file
WEIGHTS = json.loads((ROOT / "data" / "learned_ranker.json").read_text(encoding="utf-8"))["weights"]


def item(title, price, rating=None, votes=None, fee=0):
    return {"title": title, "price": price, "rating": rating, "review_count": votes,
            "delivery_fee": fee, "in_stock": True}


def titles(res):
    return [r["title"] for r in res]


# ---- original: the default, and ORIGINAL_PARAMS really are the module constants
items = [item("a", 100, 4.8, 300), item("b", 75, 3.0, 40), item("c", 90), item("d", 2000, 4.1, 900)]
assert titles(rank_items(items, c=C)) == titles(rank_items(items, c=C, ranker="original"))
for r1, r2 in zip(rank_items(items, c=C), rank_items(items, c=C, ranker="original", params=TUNED)):
    assert r1["effective_cost"] == r2["effective_cost"]       # params are ignored unless ranker == "tuned"
for price in (30, 300, 3000):
    for bayes in (2.0, 3.9, 4.0, 4.6):
        assert scoring.rating_adjustment(price, bayes, C) == scoring.rating_adjustment(price, bayes, C, scoring.ORIGINAL_PARAMS)
assert scoring.bayesian_rating(None, None, C, params=scoring.ORIGINAL_PARAMS) == C
assert scoring.bayesian_rating(4.5, 10, C) == scoring.bayesian_rating(4.5, 10, C, params=scoring.ORIGINAL_PARAMS)

# ---- tuned: unrated items cost more, and are not flagged "Too low rating"
pair = [item("unrated", 1200), item("rated4", 1200, 4.0, 500)]
res = rank_items(pair, c=C, ranker="tuned", params=TUNED)
assert titles(res) == ["rated4", "unrated"]
assert res[1]["effective_cost"] > res[0]["effective_cost"]
assert not res[1]["too_low_rating"], "unrated should not get the 'Too low rating' label"
assert res[0]["ranker"] == "tuned"
orig = rank_items(pair, c=C)
assert abs(orig[0]["effective_cost"] - orig[1]["effective_cost"]) < 1e-9 or orig[0]["title"] == "rated4"
# a really badly rated product still gets the label under every ranker
for ranker in ("original", "tuned"):
    bad = rank_items([item("bad", 1500, 2.0, 800), item("ok", 1500, 4.0, 800)], c=C, ranker=ranker, params=TUNED)
    assert titles(bad) == ["ok", "bad"] and bad[1]["too_low_rating"]

# ---- tuned reads data/tuned_formula.json when no params are given
file_params = scoring.load_tuned_params()
assert set(file_params) == set(scoring.ORIGINAL_PARAMS)
assert len(rank_items(items, c=C, ranker="tuned")) == 4
try:
    scoring.load_tuned_params(ROOT / "data" / "does_not_exist.json")
    raise AssertionError("missing file should raise")
except FileNotFoundError:
    pass

# ---- learned: same 6 numbers as train_ranker, sensible ordering, no order dependence
for pid, p in PAIRS.items():
    a = {"total": p["a"]["price"] + p["a"]["delivery"], "rating": p["a"]["rating"], "reviews": p["a"]["reviews"]}
    b = {"total": p["b"]["price"] + p["b"]["delivery"], "rating": p["b"]["rating"], "reviews": p["b"]["reviews"]}
    got, want = scoring.pair_features(a, b), train_ranker.features(p)
    assert all(abs(x - y) < 1e-12 for x, y in zip(got, want)), pid

dominated = [item("worse", 500, 3.5, 100), item("best", 400, 4.5, 900), item("mid", 450, 4.0, 300)]
res = rank_items(dominated, c=C, ranker="learned", weights=WEIGHTS)
assert titles(res)[0] == "best" and titles(res)[-1] == "worse"
assert all(0 < r["learned_score"] < 1 for r in res)
assert abs(sum(r["learned_score"] for r in res) - 0.5 * len(res)) < 1e-9      # every pair splits 1.0 between the two items
assert titles(rank_items(list(reversed(dominated)), c=C, ranker="learned", weights=WEIGHTS)) == titles(res)
assert len(rank_items(dominated[:1], c=C, ranker="learned", weights=WEIGHTS)) == 1
assert rank_items([], c=C, ranker="learned", weights=WEIGHTS) == []
assert len(rank_items(dominated, c=C, ranker="learned")) == 3                 # weights read from data/learned_ranker.json
# learned still puts "Too low rating" items last
low = rank_items([item("cheapbad", 1500, 2.0, 800), item("dear", 1900, 4.4, 800)], c=C, ranker="learned", weights=WEIGHTS)
assert titles(low) == ["dear", "cheapbad"]

# ---- bad arguments
for bad_call in (lambda: rank_items(items, c=C, ranker="nope"),
                 lambda: rank_items(items, c=C, ranker="learned", mode="unit", parse=lambda t: (100, "g"))):
    try:
        bad_call()
        raise AssertionError("should have raised ValueError")
    except ValueError:
        pass

# ---- tools/tune_formula.py
for pid, p in PAIRS.items():
    assert abs(tune_formula.cost(p["a"]) - formula_total(p["a"])) < 1e-9
    assert abs(tune_formula.cost(p["b"]) - formula_total(p["b"])) < 1e-9

# labels made by a known grid point are recovered (the fit finds constants that agree with them)
truth = {"M": 50, "K_MIN": 2.0, "K_MAX": 4.0, "UNRATED_OFFSET": -0.75}
real = [pid for pid, p in PAIRS.items() if not p["control"]]
examples = [(pid, pid, int(tune_formula.formula_picks_b(PAIRS[pid], truth))) for pid in real]
combos, table = tune_formula.build_table(PAIRS)
_, fitted, temp = tune_formula.fit_params(examples, combos, table)
agree = sum(tune_formula.formula_picks_b(PAIRS[pid], fitted) == bool(y) for _, pid, y in examples) / len(examples)
assert agree >= 0.95, agree

# the quality filter and first-set rule, on a tiny made-up CSV
import csv
import tempfile
ids = ["P001", "P008", "P011", "P018"]
header = ["Timestamp"] + [f"[{pid}] Which one would you buy?" for pid in ids]
rows = [
    ["t", "Brand A: x", "Brand B: x", "Brand A: x", "Brand A: x"],      # passes set 1 (P008 -> b) and set 2 (P018 -> a)
    ["t", "Brand A: x", "Brand A: x", "", ""],                          # fails the set-1 sanity pair
    ["t", "", "", "Brand A: x", "Brand B: x"],                          # set 2 only, fails its sanity pair
]
with tempfile.TemporaryDirectory() as d:
    f = Path(d) / "r.csv"
    with open(f, "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows([header] + rows)
    people, kept = tune_formula.usable_people(f, PAIRS)
    assert len(people) == 3 and len(kept) == 1
    assert set(kept[0]) == {"P001", "P008"}                  # set 2 answers dropped: first set only
    _, kept_all = tune_formula.usable_people(f, PAIRS, first_set_only=False)
    assert set(kept_all[0]) == set(ids)
    ex = tune_formula.to_examples(kept, PAIRS)
    assert [(pid, y) for _, pid, y in ex] == [("P001", 0)]   # the sanity pair is not a training example

print("all ranker tests passed")
