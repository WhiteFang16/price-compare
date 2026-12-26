import sys
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT)]


try:                                   # your layout
    from src.scoring import (
        rank_items, bayesian_rating, k_percent, rating_adjustment,
        min_acceptable_rating, catalogue_average, delivery_fee,
        UNIT_NOTE,
    )
except ImportError:                    # flat layout
    from scoring import (
        rank_items, bayesian_rating, k_percent, rating_adjustment,
        min_acceptable_rating, catalogue_average, delivery_fee,
        UNIT_NOTE,
    )

C = 4.0


def item(title, price, rating=None, votes=None, fee=0, **kw):
    d = {"title": title, "price": price, "rating": rating,
         "review_count": votes, "delivery_fee": fee, "in_stock": True}
    d.update(kw)
    return d


# 1. no reviews / no rating -> exactly the catalogue average
assert bayesian_rating(None, None, C) == C
assert bayesian_rating(0, 0, C) == C
assert bayesian_rating(5.0, 0, C) == C

# 2. few reviews are pulled hard toward C, many reviews are trusted
assert abs(bayesian_rating(1.0, 2, C) - C) < abs(bayesian_rating(1.0, 500, C) - C)

# 3. k grows with price and stays inside [1, 6]
ks = [k_percent(p) for p in (20, 50, 150, 300, 600, 1000, 5000)]
assert ks == sorted(ks)
assert 1.0 <= ks[0] and ks[-1] <= 6.0

# 4. rupee floor: a cheap item still feels a rating gap (30 paise would be too small)
assert rating_adjustment(30, 4.1, C) >= 0.75 - 1e-9

# 5. caps: bonus <= 20%, penalty <= 45%, rupee ceiling 1000
assert rating_adjustment(100, 5.0, C) <= 20 + 1e-9
assert rating_adjustment(100, 1.0, C) >= -45 - 1e-9
assert rating_adjustment(50000, 5.0, C) <= 1000 + 1e-9
assert rating_adjustment(50000, 1.0, C) >= -1000 - 1e-9

# 6. thresholds
assert min_acceptable_rating(99) == 1.5
assert min_acceptable_rating(100) == 2.0
assert min_acceptable_rating(299) == 2.0
assert min_acceptable_rating(300) == 2.5
assert min_acceptable_rating(600) == 2.5
assert min_acceptable_rating(1000) == 3.0
assert min_acceptable_rating(5000) == 3.0

# 7. chocolate example: 100 @ 4.8 vs 75 @ 1.2 (plenty of reviews)
res = rank_items([item("Choc B", 75, 1.2, 500), item("Choc A", 100, 4.8, 500)], c=C)
assert [r["title"] for r in res] == ["Choc A", "Choc B"]
assert res[1]["too_low_rating"] and res[1]["label"] == "Too low rating"
assert not res[0]["too_low_rating"]

# 8. a Rs 5 item with a terrible, well-reviewed rating still sits below a Rs 90 decent one
res = rank_items([item("cheap junk", 5, 1.0, 1000), item("decent", 90, 4.0, 200)], c=C)
assert res[0]["title"] == "decent" and res[1]["too_low_rating"]

# 9. Rs 600 item at 3.0 stars is NOT in the bottom tier (threshold 2.5)
res = rank_items([item("mid", 600, 3.0, 800)], c=C)
assert not res[0]["too_low_rating"]

# 10. thin evidence is not buried: 2 reviews averaging 1.0 gets pulled up toward C
res = rank_items([item("new", 80, 1.0, 2)], c=C)
assert not res[0]["too_low_rating"]

# 11. unrated items behave like average products and are not penalised
res = rank_items([item("unrated", 50), item("avg", 50, 4.0, 300)], c=C)
assert abs(res[0]["rating_adjustment"]) < 1e-9

# 12. if every rating equals C, order is pure total cost (price + delivery)
res = rank_items([item("a", 60, 4.0, 100, fee=0), item("b", 50, 4.0, 100, fee=20),
                  item("c", 55, 4.0, 100, fee=0)], c=C)
assert [r["title"] for r in res] == ["c", "a", "b"]

# 13. monotonic: raising a rating never makes the effective cost worse
prev = float("inf")
for r in (2.0, 3.0, 3.5, 4.0, 4.5, 5.0):
    cost = rank_items([item("x", 120, r, 300)], c=C)[0]["effective_cost"]
    assert cost <= prev + 1e-9
    prev = cost

# 14. free delivery (0) is respected, missing fee is estimated
assert delivery_fee({"delivery_fee": 0}, 500) == 0
assert delivery_fee({"delivery_fee": None}, 500) == 30
assert delivery_fee({}, 5000) == 150
assert delivery_fee({}, None) == 150

# 15. inputs are not modified
original = item("x", 100, 4.5, 100)
snapshot = dict(original)
rank_items([original], c=C)
assert original == snapshot

# 16. catalogue average is vote-weighted and ignores unrated items
cat = [item("a", 10, 5.0, 100), item("b", 10, 3.0, 300), item("c", 10)]
assert math.isclose(catalogue_average(cat), (5 * 100 + 3 * 300) / 400)
assert catalogue_average([item("c", 10)]) == 4.0


# 17. unit mode sorts by cost per 100 g/ml, unparseable sizes go after parseable ones
def fake_parse(title):
    if "500" in title:
        return 500.0, "ml"
    if "1 L" in title:
        return 1000.0, "ml"
    return None


res = rank_items([item("Milk x 500", 30), item("Milk 1 L", 50), item("Milk mystery", 10)],
                 mode="unit", c=C, parse=fake_parse)
assert [r["title"] for r in res] == ["Milk 1 L", "Milk x 500", "Milk mystery"]

# ---------------- unit families ----------------
SIZES = {
    "Milk 500": (500.0, "ml"), "Milk 1L": (1000.0, "ml"), "Oil 900g": (900.0, "g"),
    "Eggs 6": (6, "pcs"), "Eggs 12": (12, "pcs"),
}


def parse_table(title):
    return SIZES.get(title)


# 18. mixed units: the most common unit (ml) is compared, the g item is flagged and last
res = rank_items([item("Milk 500", 30), item("Milk 1L", 50), item("Oil 900g", 90)],
                 mode="unit", c=C, parse=parse_table)
assert [r["title"] for r in res] == ["Milk 1L", "Milk 500", "Oil 900g"]
assert all(r["compared_unit"] == "ml" for r in res)
assert [r["unit_price_comparable"] for r in res] == [True, True, False]
assert res[2]["note"] == UNIT_NOTE and res[0]["note"] is None

# 19. explicit unit overrides the majority: only the g item is compared
res = rank_items([item("Milk 500", 30), item("Milk 1L", 50), item("Oil 900g", 90)],
                 mode="unit", c=C, parse=parse_table, unit="g")
assert res[0]["title"] == "Oil 900g" and res[0]["unit_price_comparable"]
assert all(not r["unit_price_comparable"] and r["note"] == UNIT_NOTE for r in res[1:])
assert all(r["compared_unit"] == "g" for r in res)

# 20. a tie between units goes to the unit seen first (deterministic)
res = rank_items([item("Milk 500", 30), item("Oil 900g", 90)],
                 mode="unit", c=C, parse=parse_table)
assert res[0]["compared_unit"] == "ml"
res = rank_items([item("Oil 900g", 90), item("Milk 500", 30)],
                 mode="unit", c=C, parse=parse_table)
assert res[0]["compared_unit"] == "g"

# 21. nothing parseable: no crash, nothing comparable
res = rank_items([item("Coriander bunch", 10), item("Mystery", 20)],
                 mode="unit", c=C, parse=parse_table)
assert len(res) == 2
assert all(r["compared_unit"] is None and not r["unit_price_comparable"] for r in res)

# 22. piece counts are ranked per piece
res = rank_items([item("Eggs 6", 60), item("Eggs 12", 90)],
                 mode="unit", c=C, parse=parse_table)
assert [r["title"] for r in res] == ["Eggs 12", "Eggs 6"]
assert math.isclose(res[0]["sort_value"], 7.5) and math.isclose(res[1]["sort_value"], 10.0)
assert res[0]["compared_unit"] == "pcs"

# 23. a missing delivery fee on a piece-count item uses the cap, not a size-based estimate
res = rank_items([item("Eggs 6", 60, fee=None)], mode="unit", c=C, parse=parse_table)
assert res[0]["delivery_fee_used"] == 150

# 24. invalid unit is rejected
try:
    rank_items([item("Milk 500", 30)], mode="unit", c=C, parse=parse_table, unit="kg")
    raise AssertionError("expected ValueError")
except ValueError:
    pass

# 25. total mode ignores units entirely and ranks everything by total cost
res = rank_items([item("Oil 900g", 90), item("Milk 500", 30), item("Coriander bunch", 10)],
                 mode="total", c=C, parse=parse_table)
assert [r["title"] for r in res] == ["Coriander bunch", "Milk 500", "Oil 900g"]
assert all(r["compared_unit"] is None and r["unit_price_comparable"] is None for r in res)

# 26. in unit mode a badly rated item is still last, even if cheapest per unit
res = rank_items([item("Milk 500", 5, 1.0, 1000), item("Milk 1L", 50, 4.0, 200)],
                 mode="unit", c=C, parse=parse_table)
assert [r["title"] for r in res] == ["Milk 1L", "Milk 500"]
assert res[1]["too_low_rating"]

print("all scoring tests passed")
