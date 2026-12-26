"""Builds the TRAINING survey: data designed so a model can learn how people rank products.

    python tools/make_training_survey.py

writes
    survey/training_form.gs         paste into script.google.com, run buildForm
    survey/training_questions.json  the common questions (Part A), read by analyze_direct.py
    survey/training_pairs.json      the designed pairs, read by train_ranker.py

What is in the form
    Part A (everyone)   4 quick questions (what matters most by price range, lowest rating you'd buy,
                        reviews needed) plus 2 optional written ones.
    Part B (one set)    10 pairs of made-up products: 8 designed + 1 sanity check + 1 repeat.

Why the pairs are made up instead of taken from the catalogue
    * price, rating and review count are drawn INDEPENDENTLY, so a model can tell which one
      drove a choice (in the catalogue they move together)
    * prices run from Rs30 to Rs15000, in six price tiers, 3 of the 8 designed pairs in every set above Rs3000
    * pairs must be a real trade-off: the cheaper option is worse in some other way, the prices
      differ by at least 8% and Rs8, and the current formula (scoring.py) rates them roughly
      equal. If the formula is wrong, these are exactly the pairs where it shows.
    * one sanity pair per set (one option is plainly better) catches people clicking at random
    * one designed pair comes back later with A and B swapped: how often a person disagrees
      with themselves is the best accuracy ANY model could reach.
"""
import json
import math
import random
import statistics as st
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT), str(HERE)]
import scoring  # noqa: E402
FLOOR_CHOICES = ["1.5 or lower", "2.0", "2.5", "3.0", "3.5", "4.0", "4.5 or higher"]
ANCHOR_RATING = 4.5

OUT_DIR = ROOT / "survey"
SEED = 2027
SETS = 8
KINDS = ["stars"] * 4 + ["reviews"] * 2 + ["unrated"] * 1 + ["low"] * 1      # 8 designed pairs per set
TIERS = [(30, 100), (100, 300), (300, 1000), (1000, 3000), (3000, 6000), (6000, 15000)]   # rupees; every set uses all six
TIER_PLAN = [0, 0, 1, 2, 3, 4, 5, 5]   # 3 cheap, 2 middle, 3 expensive (3,000+) pairs per set
RATIO_LOW, RATIO_HIGH = 0.80, 1.25      # formula's cost ratio must be in here for a pair to count as "hard"

# price ranges for the two grids (label, lowest price, highest price)
BRACKETS = [("Under ₹100", 30, 100), ("₹100 to ₹1,000", 100, 1000),
            ("₹1,000 to ₹5,000", 1000, 5000), ("Above ₹5,000", 5000, 15000)]
TOP_FACTORS = ["Price", "Star rating", "Number of reviews", "Something else (brand, delivery...)"]
REVIEW_CHOICES = ["5 or fewer", "10", "25", "50", "100", "250", "500", "1,000 or more",
                  "I don't look at the number of reviews"]
HELP_TRADEOFF = ("Both brands are the same product, same size, same delivery. Pick the HIGHEST price at "
                 "which you would happily choose Brand B instead of Brand A. If none of the prices fits, "
                 "choose Other and type your own price. There is no right answer.")
HELP_PAIR = ("Same product, same size. Pick the one you would actually buy. Prices are in rupees and "
             "the delivery fee is added to the price.")
DESCRIPTION = (
    "A short survey (about 3 minutes) on how much price, ratings and reviews matter when you shop "
    "online. The two written questions are optional. Think of any "
    "everyday product you buy online. It is for a student project that compares prices and ratings. "
    "No name or email is collected and there are no right answers: just say what you would really do. "
    "If a question's choices don't fit you, pick Other and type your own answer."
)
HABIT_CHOICES = ["Mostly the lowest price", "Mostly the highest rating", "A balance of price and rating",
                 "Mostly brand or habit"]


# ---------------------------------------------------------------- Part A (common questions)
def build_part_a():
    qs = []

    def add(kind, title, help_text, choices, **extra):
        qid = f"Q{len(qs) + 1:02d}"
        qs.append({"id": qid, "kind": kind, "title": f"{qid} · {title}", "help": help_text,
                   "choices": choices, **extra})

    add("habit", "When you shop online, what usually decides what you buy?",
        "Pick the closest one.", HABIT_CHOICES)
    add("topfactor", "For each price range: when you choose between products, what matters MOST to you?",
        "Pick one for each row.", [], rows=[b[0] for b in BRACKETS], columns=TOP_FACTORS)
    add("floorgrid",
        "For each price range: what is the LOWEST star rating you would still be willing to buy?",
        "Assume the product has plenty of reviews and is the cheapest one. Below which rating would you skip it?",
        [], rows=[b[0] for b in BRACKETS], spans=[[b[1], b[2]] for b in BRACKETS], columns=FLOOR_CHOICES)
    add("reviewcount", "How many reviews does a product need before you trust its star rating?",
        "Pick the closest one, or choose Other to type a number.", REVIEW_CHOICES)
    add("comment", "Think of the last thing you bought online for more than ₹1,000. What made you pick "
        "that one over the others? (optional)",
        "Anything: the price, the reviews, the brand, a friend's advice, how it looked.", [])
    add("comment", "Is there anything else that decides what you buy that these questions missed? (optional)",
        "Delivery time, return policy, seller, packaging, a sale...", [])
    return qs


# ---------------------------------------------------------------- Part B (designed pairs)
def round_price(p):
    step = 1 if p < 100 else 5 if p < 1000 else 25 if p < 5000 else 100
    return max(10, int(round(p / step) * step))


def log_uniform(rng, lo, hi):
    return math.exp(rng.uniform(math.log(lo), math.log(hi)))


def reviews(rng, lo, hi):
    return int(log_uniform(rng, lo, hi))


def delivery(rng, price):
    return 0 if price >= 300 else rng.choice([0, 20, 40])


def product(price, rating, n_reviews, fee):
    return {"price": price, "delivery": fee, "rating": rating, "reviews": n_reviews}


def total(p):
    return p["price"] + p["delivery"]


def formula_total(p):
    """What scoring.py thinks the product costs once its rating is taken into account."""
    c = scoring.DEFAULT_C
    bayes = scoring.bayesian_rating(p["rating"], p["reviews"], c)
    return total(p) - scoring.rating_adjustment(total(p), bayes, c)


def with_fees(rng, cheap_price, dear_price, cheap_item, dear_item):
    """Most pairs share a delivery fee; about 30% differ, which changes the totals."""
    fee = delivery(rng, min(cheap_price, dear_price))
    cheap_item["delivery"] = fee
    dear_item["delivery"] = fee if rng.random() > 0.3 else delivery(rng, dear_price)


def s_stars(rng, tier):
    """Better rating costs more. Both well reviewed. The classic trade-off."""
    p_hi = round_price(log_uniform(rng, *tier))
    r_hi = round(rng.uniform(3.4, 4.9), 1)
    r_lo = round(max(2.4, r_hi - rng.uniform(0.3, 0.9)), 1)
    p_lo = round_price(p_hi * (1 - rng.uniform(0.08, 0.45)))
    hi, lo = product(p_hi, r_hi, reviews(rng, 100, 8000), 0), product(p_lo, r_lo, reviews(rng, 100, 8000), 0)
    with_fees(rng, p_lo, p_hi, lo, hi)
    return hi, lo


def s_reviews(rng, tier):
    """A high rating from very few reviews against a lower rating from many."""
    p_est = round_price(log_uniform(rng, *tier))
    r_est = round(rng.uniform(3.6, 4.5), 1)
    est = product(p_est, r_est, reviews(rng, 300, 8000), 0)
    thin_price = round_price(p_est * (1 + rng.choice([-1, 1]) * rng.uniform(0.08, 0.30)))
    thin = product(thin_price, round(min(5.0, r_est + rng.uniform(0.2, 0.9)), 1), rng.randint(3, 40), 0)
    with_fees(rng, min(p_est, thin_price), max(p_est, thin_price), est, thin)
    return thin, est


def s_unrated(rng, tier):
    """No rating at all against a rated product; the unrated one is cheaper."""
    p = round_price(log_uniform(rng, *tier))
    rated = product(p, round(rng.uniform(3.7, 4.8), 1), reviews(rng, 150, 8000), 0)
    unr_price = round_price(p * (1 - rng.uniform(0.10, 0.40)))
    unr = product(unr_price, None, 0, 0)
    with_fees(rng, unr_price, p, unr, rated)
    return rated, unr


def s_low(rng, tier):
    """Both ratings are low: does a very low rating put people off whatever the price?"""
    p = round_price(log_uniform(rng, *tier))
    r_hi = round(rng.uniform(2.6, 3.5), 1)
    r_lo = round(max(1.8, r_hi - rng.uniform(0.3, 0.9)), 1)
    lo_price = round_price(p * (1 - rng.uniform(0.10, 0.45)))
    hi, lo = product(p, r_hi, reviews(rng, 100, 5000), 0), product(lo_price, r_lo, reviews(rng, 100, 5000), 0)
    with_fees(rng, lo_price, p, lo, hi)
    return hi, lo


SAMPLERS = {"stars": s_stars, "reviews": s_reviews, "unrated": s_unrated, "low": s_low}


def dominated(a, b):
    """True if one option is at least as good on price, rating and reviews (so no real trade-off)."""
    if a["rating"] is None or b["rating"] is None:
        return False
    for x, y in ((a, b), (b, a)):
        if total(x) <= total(y) and x["rating"] >= y["rating"] and x["reviews"] >= y["reviews"]:
            return True
    return False


def is_hard(a, b):
    ta, tb = total(a), total(b)
    if abs(ta - tb) < 8 or abs(ta - tb) / max(ta, tb) < 0.08 or dominated(a, b):
        return False
    return RATIO_LOW <= formula_total(a) / formula_total(b) <= RATIO_HIGH


def control_pairs(rng, tiers):
    """Two sanity pairs. The winner is stored as 'expected'."""
    t1, t2 = rng.sample(tiers, 2)
    p = round_price(log_uniform(rng, *t1))
    r = round(rng.uniform(4.0, 4.8), 1)
    n = reviews(rng, 400, 6000)
    winner = product(p, r, n, 0)
    loser = product(round_price(p * rng.uniform(1.25, 1.6)), round(r - rng.uniform(0.6, 1.2), 1),
                    max(5, int(n * rng.uniform(0.05, 0.4))), 0)
    c1 = (winner, loser, "a")
    p = round_price(log_uniform(rng, *t2))
    r = round(rng.uniform(3.8, 4.7), 1)
    n = reviews(rng, 200, 5000)
    same = product(p, r, n, 0)
    pricey = product(round_price(p * rng.uniform(1.3, 1.7)), r, n, 0)
    c2 = (same, pricey, "a")
    return [c1, c2]


def key(a, b):
    return tuple(sorted((tuple(a.items()), tuple(b.items()))))


def build_sets(rng):
    pairs, sets, seen, n = {}, [], set(), 0
    for s in range(1, SETS + 1):
        kinds = KINDS[:]
        rng.shuffle(kinds)
        tiers = [TIERS[i] for i in TIER_PLAN]
        rng.shuffle(tiers)
        items = []
        for kind, tier in zip(kinds, tiers):
            for _ in range(5000):
                a, b = SAMPLERS[kind](rng, tier)
                if is_hard(a, b) and key(a, b) not in seen:
                    seen.add(key(a, b))
                    items.append({"a": a, "b": b, "type": kind, "expected": None, "repeat_of": None,
                                  "tier": TIERS.index(tier)})
                    break
            else:
                sys.exit(f"could not make a '{kind}' pair in tier {tier}: loosen the rules")
        for a, b, winner in [control_pairs(rng, TIERS)[s % 2]]:       # alternate the two kinds of sanity pair
            items.append({"a": a, "b": b, "type": "control", "expected": winner, "repeat_of": None, "tier": None})
        rng.shuffle(items)
        # random A/B position for every original pair (the expected winner follows its option)
        for it in items:
            if rng.random() < 0.5:
                it["a"], it["b"] = it["b"], it["a"]
                if it["expected"]:
                    it["expected"] = "b"
        # two repeats: a designed pair comes back later with A and B swapped
        eligible = [it for it in items[:len(items) - 4] if it["type"] != "control"]   # leave room for a gap
        for orig in rng.sample(eligible, 1):
            idx = next(i for i, x in enumerate(items) if x is orig)
            repeat = {"a": orig["b"], "b": orig["a"], "type": orig["type"], "expected": None, "repeat_of": orig,
                      "tier": orig["tier"]}
            items.insert(rng.randint(min(idx + 5, len(items)), len(items)), repeat)
        for it in items:
            n += 1
            it["pid"] = f"P{n:03d}"
        for it in items:
            pairs[it["pid"]] = {"set": s, "type": it["type"], "a": it["a"], "b": it["b"],
                                "control": it["type"] == "control", "expected": it["expected"], "tier": it["tier"],
                                "repeat_of": it["repeat_of"]["pid"] if it["repeat_of"] else None}
        sets.append({"set": s, "questions": [it["pid"] for it in items]})
    return pairs, sets


# ---------------------------------------------------------------- the Google Apps Script
def pair_label(p):
    fee = "free delivery" if p["delivery"] == 0 else f"₹{p['delivery']} delivery"
    rating = ("no ratings yet" if p["rating"] is None
              else f"rated {p['rating']}★ from {p['reviews']:,} reviews")
    return f"₹{p['price']:,} + {fee} = ₹{total(p):,} total, {rating}"


def pair_question(pid, pair):
    return {"pid": pid, "title": f"[{pid}] Which one would you buy?", "help": HELP_PAIR,
            "choices": ["Brand A: " + pair_label(pair["a"]), "Brand B: " + pair_label(pair["b"]),
                        "No clear preference"]}


SCRIPT_TEMPLATE = r"""// Builds ONE Google Form for the training survey, so there is a single link to share.
// Everybody answers Part A (a few quick questions). Then they pick a set number and answer that
// set's 10 pair questions, and the form submits when the set ends.
//
// HOW TO USE
// 1. Go to https://script.google.com and click "New project".
// 2. Delete the code in the editor, paste this whole file, and click Save.
// 3. In the function dropdown choose "buildForm" and click Run. Approve the permission prompts
//    (the script creates one form and one spreadsheet in your own Google Drive).
// 4. Open View > Logs for the link to send. Responses go to the new spreadsheet.
// 5. TEST FIRST in an incognito window: pick Set 1 and check that the form shows only that
//    set's 10 questions and then submits (it must not carry on into Set 2). Then delete the
//    test rows from the spreadsheet and the test responses in the form's Responses tab.
// 6. Give each person a set number (1 to __NSETS__), going round in turn, so every set gets
//    answers. Share ONLY the "LINK TO SEND". Never share the edit link or the spreadsheet link.

const DESCRIPTION = __DESCRIPTION__;
const QUESTIONS = __QUESTIONS__;     // Part A
const PARTS = __PARTS__;             // question id where each part starts -> part title
const SETS = __SETS__;

function buildForm() {
  const form = FormApp.create('How much do ratings matter when you shop? (survey)');
  form.setDescription(DESCRIPTION);
  form.setCollectEmail(false);
  form.setLimitOneResponsePerUser(false);
  form.setAllowResponseEdits(false);
  form.setShowLinkToRespondAgain(false);
  form.setProgressBar(true);
  form.setConfirmationMessage('Thank you! Your answers help tune a shopping price-comparison project.');

  QUESTIONS.forEach(function (q, i) {
    const part = PARTS[q.id];
    if (part) {
      if (i === 0) {
        form.addSectionHeaderItem().setTitle(part);
      } else {
        form.addPageBreakItem().setTitle(part);
      }
    }
    if (q.kind === 'comment') {
      form.addParagraphTextItem().setTitle(q.title).setHelpText(q.help).setRequired(false);
    } else if (q.rows) {                                           // a grid
      form.addGridItem().setTitle(q.title).setHelpText(q.help)
          .setRows(q.rows).setColumns(q.columns).setRequired(true);
    } else {
      const item = form.addMultipleChoiceItem()
          .setTitle(q.title)
          .setHelpText(q.help)
          .setChoiceValues(q.choices)
          .setRequired(true);
      if (q.kind !== 'habit') item.showOtherOption(true);      // lets people type their own answer
    }
  });

  form.addPageBreakItem().setTitle('Part B: choose between products')
      .setHelpText('Pick the set number you were given. If you were not given one, pick any.');
  const picker = form.addListItem();
  picker.setTitle('Which set number are you answering?').setRequired(true);

  const pages = SETS.map(function (def) {
    const page = form.addPageBreakItem();
    page.setTitle('Set ' + def.set)
        .setHelpText('Pick the one you would actually buy. Prices are in rupees; the delivery fee is added to the price.');
    page.setGoToPage(FormApp.PageNavigationType.SUBMIT);
    def.questions.forEach(function (q) {
      form.addMultipleChoiceItem()
          .setTitle(q.title)
          .setHelpText(q.help)
          .setChoiceValues(q.choices)
          .setRequired(true);
    });
    return page;
  });
  picker.setChoices(pages.map(function (page, i) {
    return picker.createChoice('Set ' + SETS[i].set, page);
  }));

  const ss = SpreadsheetApp.create('Training survey responses');
  form.setDestination(FormApp.DestinationType.SPREADSHEET, ss.getId());
  Logger.log('LINK TO SEND: ' + form.getPublishedUrl());
  Logger.log('Edit the form: ' + form.getEditUrl());
  Logger.log('Responses spreadsheet: ' + ss.getUrl());
}
"""


def report(pairs, rng):
    hard = [p for p in pairs.values() if not p["control"]]
    gaps = [abs(total(p["a"]) - total(p["b"])) for p in hard]
    rel = [g / max(total(p["a"]), total(p["b"])) for g, p in zip(gaps, hard)]
    ratios = sorted(formula_total(p["a"]) / formula_total(p["b"]) for p in hard)
    rated = [x["rating"] for p in hard for x in (p["a"], p["b"]) if x["rating"] is not None]
    prices = [total(x) for p in hard for x in (p["a"], p["b"])]
    print(f"\nquality of the {len(hard)} designed pairs (repeats included):")
    print(f"  types: " + ", ".join(f"{t} {sum(p['type'] == t for p in hard)}" for t in SAMPLERS))
    print(f"  prices Rs{min(prices)} to Rs{max(prices)}, median Rs{st.median(prices):.0f}")
    print(f"  rupee gap between options: min Rs{min(gaps)}, median Rs{st.median(gaps):.0f}; "
          f"relative gap min {min(rel):.0%}, median {st.median(rel):.0%}")
    print(f"  ratings shown: {min(rated)} to {max(rated)}, median {st.median(rated):.1f}; "
          f"{sum(r >= 4.5 for r in rated) / len(rated):.0%} are 4.5+, {sum(r <= 3.5 for r in rated) / len(rated):.0%} are 3.5 or lower")
    print(f"  formula's cost ratio A/B: {ratios[0]:.2f} to {ratios[-1]:.2f}, median {st.median(ratios):.2f} (1.00 = tie)")
    ctrl = [p for p in pairs.values() if p["control"]]
    print(f"  {len(ctrl)} sanity pairs, {sum(1 for p in pairs.values() if p['repeat_of'])} repeats")
    print("\nsix random designed pairs for eyeballing:")
    for p in rng.sample([p for p in hard if not p["repeat_of"]], 6):
        print(f"  [{p['type']}]\n     A: {pair_label(p['a'])}\n     B: {pair_label(p['b'])}")


def main():
    rng = random.Random(SEED)
    part_a = build_part_a()
    pairs, sets = build_sets(rng)
    parts = {part_a[0]["id"]: "Part A: about you as a shopper"}
    OUT_DIR.mkdir(exist_ok=True)
    (OUT_DIR / "training_questions.json").write_text(
        json.dumps({"questions": part_a, "anchor_rating": ANCHOR_RATING}, ensure_ascii=False, indent=1), encoding="utf-8")
    (OUT_DIR / "training_pairs.json").write_text(
        json.dumps({"pairs": pairs, "sets": sets}, ensure_ascii=False, indent=1), encoding="utf-8")
    set_defs = [{"set": s["set"], "questions": [pair_question(pid, pairs[pid]) for pid in s["questions"]]}
                for s in sets]
    script = (SCRIPT_TEMPLATE
              .replace("__NSETS__", str(SETS))
              .replace("__DESCRIPTION__", json.dumps(DESCRIPTION, ensure_ascii=False))
              .replace("__QUESTIONS__", json.dumps([{k: q[k] for k in ("id", "kind", "title", "help", "choices", "rows", "columns") if k in q}
                                                    for q in part_a], ensure_ascii=False, indent=1))
              .replace("__PARTS__", json.dumps(parts, ensure_ascii=False, indent=1))
              .replace("__SETS__", json.dumps(set_defs, ensure_ascii=False, indent=1)))
    (OUT_DIR / "training_form.gs").write_text(script, encoding="utf-8")
    print(f"built Part A ({len(part_a)} questions) + {SETS} sets x {len(sets[0]['questions'])} pairs "
          f"= {len(pairs)} pair questions")
    report(pairs, rng)


if __name__ == "__main__":
    main()
