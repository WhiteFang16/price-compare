"""Ranking for the price-compare project.

Each item is a dict with:
    title, price, in_stock (optional here), rating (optional), review_count (optional),
    delivery_fee (optional; 0 means free delivery, None/missing means "estimate it")

Ranking idea:
  1. Bayesian rating: pull each rating toward the catalogue average C in proportion
     to how few reviews it has. No reviews -> exactly C ("average product").
  2. Turn the rating gap (vs C) into rupees: every 0.1 above C lowers the effective
     price, every 0.1 below C raises it. The size of a 0.1 step grows with price
     (S-curve on log price) but never drops below a small rupee floor, so cheap
     items still feel the rating.
  3. Bonus is capped at 20% of price, penalty at 45%, and either at Rs 1000.
  4. Items whose Bayesian rating is below a price-dependent threshold go to the
     bottom, flagged "Too low rating".
  5. Sort by effective cost (lowest first), ties -> higher rating, then lower delivery.
     Items from categories.py's search come with a relevance_tier (0 best, 1 "Related
     item"); that is sorted before cost, but "Too low rating" items always stay last.
  6. Optional: judge each item against its CATEGORY's average rating instead of the
     global one (category_averages -> rank_items(category_c=...)).

Unit-price mode only compares items inside ONE unit family (g, ml or pcs). Items in
another unit, or with no parseable size, are placed after the comparable ones and
flagged "Can't compare unit price". Mass and volume are never converted into each other.
"""
import math
from collections import Counter

# ---------------- tunable constants ----------------
DEFAULT_C = 4.0               # catalogue average if there is no rating data at all
M = 30                        # reviews needed before a rating is trusted as much as C

# size of one 0.1 rating step, as % of price (S-curve in log price)
K_MIN = 1.0                   # % for very cheap items
K_MAX = 6.0                   # % for very expensive items
K_MID_PRICE = 300.0           # price where k is halfway between K_MIN and K_MAX
K_WIDTH = 0.8                 # smaller = steeper S-curve
MIN_RUPEES_PER_STEP = 0.75    # floor so cheap items still feel the rating

STEP = 0.1
MAX_BONUS_PCT = 0.20          # best possible discount from rating
MAX_PENALTY_PCT = 0.45        # worst possible surcharge from rating
MAX_ADJUST_RUPEES = 1000      # rupee ceiling on either side

# (price below, minimum acceptable rating); anything >= 1000 uses LOW_RATING_TOP
LOW_RATING_TIERS = [(100, 1.5), (300, 2.0), (1000, 2.5)]
LOW_RATING_TOP = 3.0
LOW_RATING_LABEL = "Too low rating"

# unit families and what the unit price is "per": 100 g, 100 ml, or 1 piece
PER_UNIT = {"g": 100, "ml": 100, "pcs": 1}
UNIT_NOTE = "Can't compare unit price"

# delivery fee estimate when an item has no real fee (only for g/ml sizes)
FALLBACK_FEE_PER_KG = 60      # Rs per 1000 g/ml
FALLBACK_FEE_CAP = 150

# per-category average rating: a category's own average is pulled toward the global
# average by this many "pseudo reviews", so a category with few reviews isn't noisy
CATEGORY_PRIOR_VOTES = 1000


# ---------------- helpers ----------------
def _positive(x):
    return x is not None and x > 0


def catalogue_average(items):
    """Vote-weighted mean rating across ALL items (all apps), ignoring unrated ones.
    Pass the whole catalogue, not just the search results."""
    votes = weighted = 0
    for it in items:
        r, v = it.get("rating"), it.get("review_count")
        if _positive(r) and _positive(v):
            votes += v
            weighted += r * v
    return weighted / votes if votes else DEFAULT_C


def category_averages(items, global_c=None, prior_votes=CATEGORY_PRIOR_VOTES):
    """Average rating per category, vote-weighted and pulled toward global_c by
    `prior_votes` pseudo-reviews. Items need a "category" field (assign_categories).
    Categories with no rated items are left out, so rank_items falls back to global_c."""
    if global_c is None:
        global_c = catalogue_average(items)
    votes, weighted = {}, {}
    for it in items:
        cat, r, v = it.get("category"), it.get("rating"), it.get("review_count")
        if cat and _positive(r) and _positive(v):
            votes[cat] = votes.get(cat, 0) + v
            weighted[cat] = weighted.get(cat, 0) + r * v
    return {cat: (weighted[cat] + prior_votes * global_c) / (votes[cat] + prior_votes)
            for cat in votes}


def bayesian_rating(rating, review_count, c, m=M):
    """(v*R + m*C) / (v + m). With no rating or no reviews this is exactly C."""
    if not _positive(rating) or not _positive(review_count):
        return c
    return (review_count * rating + m * c) / (review_count + m)


def k_percent(price):
    """Value of a 0.1 rating step as a % of price: ~1 for cheap, up to ~6 for expensive."""
    if price <= 0:
        return K_MIN
    z = (math.log(price) - math.log(K_MID_PRICE)) / K_WIDTH
    return K_MIN + (K_MAX - K_MIN) / (1 + math.exp(-z))


def rating_adjustment(price, bayes, c):
    """Rupee value of the rating. Positive = discount, negative = surcharge."""
    steps = (bayes - c) / STEP
    per_step = max(price * k_percent(price) / 100, MIN_RUPEES_PER_STEP)
    adj = steps * per_step
    if adj > 0:
        return min(adj, MAX_BONUS_PCT * price, MAX_ADJUST_RUPEES)
    return max(adj, -MAX_PENALTY_PCT * price, -MAX_ADJUST_RUPEES)


def min_acceptable_rating(price):
    for limit, threshold in LOW_RATING_TIERS:
        if price < limit:
            return threshold
    return LOW_RATING_TOP


def delivery_fee(item, amount=None):
    """Real fee if present (0 = free). Otherwise estimate from the amount in g/ml."""
    fee = item.get("delivery_fee")
    if fee is not None:
        return fee
    if amount is None:
        return FALLBACK_FEE_CAP      # unknown size -> assume worst case
    return min(amount / 1000 * FALLBACK_FEE_PER_KG, FALLBACK_FEE_CAP)


def _most_common_unit(parsed_list):
    """Unit shared by most parseable items. Ties go to the unit seen first."""
    counts = Counter(p[1] for p in parsed_list if p and p[0] and p[0] > 0)
    return counts.most_common(1)[0][0] if counts else None


# ---------------- main entry point ----------------
def rank_items(items, mode="total", c=None, parse=None, unit=None, category_c=None):
    """Return new dicts (inputs are not modified), best first.

    mode="total": rank by adjusted price + delivery (works for every item, any size).
    mode="unit":  rank by adjusted cost per 100 g / 100 ml / 1 piece. Needs `parse`
                  (your parse_quantity). Only items in ONE unit are compared: `unit`
                  if given ("g", "ml" or "pcs"), otherwise the most common unit among
                  the items. Everything else goes after them with note "Can't compare
                  unit price".
    c: catalogue average rating. Pass catalogue_average(all_items); if None it is
       computed from `items`, which is less reliable for small result sets.
    category_c: optional dict {category: average rating} from category_averages().
       An item is judged against its own category's average; items whose category is
       missing from the dict (or None) fall back to c.

    Extra fields on each returned item: c_used, relevance_tier, bayes_rating,
    rating_adjustment, delivery_fee_used, effective_cost, sort_value, unit,
    compared_unit, unit_price_comparable, too_low_rating, label, note.
    Sort order: too_low_rating last, then relevance_tier (default 0), then cost.
    """
    if mode not in ("total", "unit"):
        raise ValueError("mode must be 'total' or 'unit'")
    if mode == "unit" and parse is None:
        raise ValueError("mode='unit' needs parse=parse_quantity")
    if unit is not None and unit not in PER_UNIT:
        raise ValueError(f"unit must be one of {sorted(PER_UNIT)}")
    if c is None:
        c = catalogue_average(items)

    parsed_all = [parse(it["title"]) if parse else None for it in items]
    compared_unit = None
    if mode == "unit":
        compared_unit = unit or _most_common_unit(parsed_all)

    ranked = []
    for item, parsed in zip(items, parsed_all):
        price = item["price"]
        amount, item_unit = parsed if parsed else (None, None)

        c_item = category_c.get(item.get("category"), c) if category_c else c
        bayes = bayesian_rating(item.get("rating"), item.get("review_count"), c_item)
        adj = rating_adjustment(price, bayes, c_item)
        # a size-based delivery estimate only makes sense for g/ml, not piece counts
        fee = delivery_fee(item, amount if item_unit in ("g", "ml") else None)
        total = price - adj + fee

        comparable = bool(
            mode == "unit" and amount and amount > 0 and item_unit == compared_unit
        )
        sort_value = None
        if mode == "total":
            sort_value = total
        elif comparable:
            sort_value = total / amount * PER_UNIT[item_unit]

        too_low = bayes < min_acceptable_rating(price)
        out = dict(item)
        out.update(
            c_used=c_item,
            relevance_tier=item.get("relevance_tier", 0),
            bayes_rating=bayes,
            rating_adjustment=adj,
            delivery_fee_used=fee,
            effective_cost=total,
            sort_value=sort_value,
            unit=item_unit,
            compared_unit=compared_unit,
            unit_price_comparable=comparable if mode == "unit" else None,
            too_low_rating=too_low,
            label=LOW_RATING_LABEL if too_low else None,
            note=UNIT_NOTE if mode == "unit" and not comparable else None,
        )
        ranked.append(out)

    ranked.sort(key=lambda r: (
        r["too_low_rating"],                 # low-rated tier goes last
        r["relevance_tier"],                 # then closest matches first
        r["sort_value"] is None,             # non-comparable sizes after comparable (unit mode)
        r["sort_value"] if r["sort_value"] is not None else 0,
        -r["bayes_rating"],                  # tie-break: better rating
        r["delivery_fee_used"],              # then cheaper delivery
    ))
    return ranked
