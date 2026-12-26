"""Tests the saved ranker and your formula on NEW answers. It learns nothing and changes nothing.

    python tools/test_ranker.py data/responses_new.csv
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT), str(HERE)]
from train_ranker import read_answers, features, PAIRS_PATH, FEATURES  # noqa: E402
from make_training_survey import formula_total, total  # noqa: E402

MODEL_PATH = ROOT / "data" / "learned_ranker.json"


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    pairs = json.loads(PAIRS_PATH.read_text(encoding="utf-8"))["pairs"]
    model = json.loads(MODEL_PATH.read_text(encoding="utf-8"))
    if model["features"] != FEATURES:
        sys.exit("the saved model was made with different features than train_ranker.py has now")
    people = read_answers(sys.argv[1])
        # keep only each person's first set: the converted form ran on into later sets
    for i, ans in enumerate(people):
        first = min(pairs[pid]["set"] for pid in ans)
        people[i] = {pid: a for pid, a in ans.items() if pairs[pid]["set"] == first}

    # same quality filter as training: the sanity pair must be answered correctly
    kept = []
    for ans in people:
        controls = [pid for pid in ans if pairs[pid]["control"]]
        if controls and all(ans[pid] == pairs[pid]["expected"] for pid in controls):
            kept.append(ans)
    print(f"{len(people)} new people, {len(people) - len(kept)} dropped for failing the sanity question, "
          f"{len(kept)} kept")

    hits = {"learned ranker": 0, "your formula (scoring.py)": 0, "always the cheaper": 0}
    n = 0
    for ans in kept:
        for pid, a in ans.items():
            pair = pairs[pid]
            if pair["control"] or a == "n":
                continue
            score = sum(w * x for w, x in zip(model["weights"], features(pair)))
            guesses = {
                "learned ranker": "b" if score > 0 else "a",
                "your formula (scoring.py)": "b" if formula_total(pair["b"]) < formula_total(pair["a"]) else "a",
                "always the cheaper": "b" if total(pair["b"]) < total(pair["a"]) else "a",
            }
            for name, guess in guesses.items():
                hits[name] += guess == a
            n += 1
    if not n:
        sys.exit("no usable answers")

    print(f"\ncorrect guesses on {n} new answers:")
    for name, h in hits.items():
        print(f"   {name:<28}{h / n:6.1%}  ({h} of {n})")


if __name__ == "__main__":
    main()
