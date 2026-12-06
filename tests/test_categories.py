try:                                   # your layout
    from src.categories import (
        load_taxonomy, compile_taxonomy, categorize, assign_categories,
        search_with_categories, RELATED_NOTE,
    )
    from src.scoring import rank_items, catalogue_average, category_averages
except ImportError:                    # flat layout
    from categories import (
        load_taxonomy, compile_taxonomy, categorize, assign_categories,
        search_with_categories, RELATED_NOTE,
    )
    from scoring import rank_items, catalogue_average, category_averages

TAX = load_taxonomy()


def mk(title, price=50, rating=None, votes=None, stock=True, **kw):
    d = {"title": title, "price": price, "rating": rating, "review_count": votes,
         "delivery_fee": 0, "in_stock": stock}
    d.update(kw)
    return d


# 1. every title from your products.json lands in the right category
YOUR_DATA = {
    "Amul Taaza Milk 500 ml": "Milk",
    "AMUL Taaza Toned Milk 500ML": "Milk",
    "Amul Taaza Milk 1 L": "Milk",
    "Amul Gold Milk 500 ml": "Milk",
    "Amul Gold Full Cream Milk 500ml": "Milk",
    "Tata Salt 1 kg": "Salt",
    "Tata Salt, 1kg Pack": "Salt",
    "Tata Salt Lite 1 kg": "Salt",
    "Maggi Masala Noodles 70 g": "Noodles and pasta",
    "Maggi Masala Noodles 70g Pack of 4": "Noodles and pasta",
    "MAGGI Masala Noodles, 4 x 70 g": "Noodles and pasta",
    "Fortune Sunflower Oil 1 L": "Cooking oil",
    "Fortune Sunflower Oil 1000ml": "Cooking oil",
    "Coca-Cola Soft Drink 1.5L": "Soft drinks",
    "Coca Cola 1.5 Litre": "Soft drinks",
    "Coca-Cola Zero Sugar 750 ml": "Soft drinks",     # "zero sugar" must not make it Sugar
}
for title, expected in YOUR_DATA.items():
    got = categorize(title, TAX)
    assert got == expected, f"{title!r}: got {got!r}, expected {expected!r}"

# 2. tricky titles: the keyword that comes last decides, longer keyword wins ties
TRICKY = {
    "Milk Bikis Biscuits 100 g": "Biscuits",
    "Milk Powder 400 g": "Milk powder",
    "Milkmaid Condensed Milk 400 g": "Condensed milk",
    "Almond Milk 1 L": "Plant milk",
    "Fresh Milk Pouch 450 ml": "Milk",
    "Chocolate Milk 200 ml": "Milk",
    "Milk Chocolate 50 g": "Chocolate",
    "Cadbury Dairy Milk Silk 60 g": "Chocolate",
    "Local Dairy Milk 500 ml": "Milk",            # real milk from a dairy, not the chocolate
    "Sugar 1 kg": "Sugar",
    "Sugar Free Biscuits 100 g": "Biscuits",
    "Peanut Butter 340 g": "Spreads",
    "Amul Butter 100 g": "Butter",
    "Basmati Rice 5 kg": "Rice",
    "Rice Bran Oil 1 L": "Cooking oil",
    "Salt & Vinegar Chips 50 g": "Chips and namkeen",
    "Real Orange Juice 1 L": "Juice",
    "Bisleri Mineral Water 1 L": "Drinking water",
    "Tata Tea Gold 500 g": "Tea",
    "Eggs 12 pcs": "Eggs",
    "AMUL MILK 1 L": "Milk",                      # case-insensitive
    "Salted Peanuts 200 g": None,                 # "salted" is not the word "salt"
    "Boiled Rice 1 kg": "Rice",                   # "oil" inside "boiled" is not a match
    "Unknown Gadget": None,
    "": None,
}
for title, expected in TRICKY.items():
    got = categorize(title, TAX)
    assert got == expected, f"{title!r}: got {got!r}, expected {expected!r}"

# 3. a keyword listed under two categories is rejected
try:
    compile_taxonomy({"categories": [{"name": "A", "keywords": ["oil"]},
                                     {"name": "B", "keywords": ["Oil"]}]})
    raise AssertionError("expected ValueError")
except ValueError:
    pass

# 4. the query itself can name a category (or not)
QUERIES = {
    "milk": "Milk", "amul milk": "Milk", "milk powder": "Milk powder",
    "coca cola": "Soft drinks", "salt": "Salt", "oil": "Cooking oil",
    "biscuits": "Biscuits", "amul taaza": None, "maggi": None,
}
for q, expected in QUERIES.items():
    assert categorize(q, TAX) == expected, q

# 5. search: right items, tiers and notes
CATALOGUE = [
    mk("Amul Taaza Milk 500 ml", 29, 4.5, 1200),
    mk("Amul Gold Milk 500 ml", 35, 4.6, 980),
    mk("Amul Gold Full Cream Milk 500ml", 34, 4.4, 210, stock=False),
    mk("Fresh Milk Pouch 450 ml", 22),
    mk("Milk Bikis Biscuits 100 g", 10, 4.2, 100),
    mk("Milk Powder 400 g", 210, 4.4, 3000),
    mk("Milkmaid Condensed Milk 400 g", 155, 4.5, 2500),
    mk("Almond Milk 1 L", 180, 4.1, 700),
    mk("Boiled Rice 1 kg", 60, 4.0, 500),
    mk("Fortune Sunflower Oil 1 L", 155, 4.1, 5600),
    mk("Coca-Cola Zero Sugar 750 ml", 45),
    mk("Coca Cola 1.5 Litre", 85, 4.3, 2100),
    mk("Tata Salt 1 kg", 28, 4.7, 2500),
]
res = search_with_categories("milk", CATALOGUE, TAX)
by_title = {r["title"]: r for r in res}
assert "Amul Gold Full Cream Milk 500ml" not in by_title        # out of stock
assert "Boiled Rice 1 kg" not in by_title and "Tata Salt 1 kg" not in by_title
tier0 = {t for t, r in by_title.items() if r["relevance_tier"] == 0}
tier1 = {t for t, r in by_title.items() if r["relevance_tier"] == 1}
assert tier0 == {"Amul Taaza Milk 500 ml", "Amul Gold Milk 500 ml", "Fresh Milk Pouch 450 ml"}
assert tier1 == {"Milk Bikis Biscuits 100 g", "Milk Powder 400 g",
                 "Milkmaid Condensed Milk 400 g", "Almond Milk 1 L"}
assert all(r["relevance_note"] == RELATED_NOTE for r in res if r["relevance_tier"] == 1)
assert all(r["relevance_note"] is None for r in res if r["relevance_tier"] == 0)

assert [r["title"] for r in search_with_categories("oil", CATALOGUE, TAX)] == \
    ["Fortune Sunflower Oil 1 L"]                                # not "Boiled"
assert len(search_with_categories("noodle", [mk("Maggi Noodles 70 g")], TAX)) == 1  # plural ok
assert len(search_with_categories("coca cola", CATALOGUE, TAX)) == 2  # hyphen and space forms
assert all(r["relevance_tier"] == 0 for r in search_with_categories("coca cola", CATALOGUE, TAX))
assert search_with_categories("", CATALOGUE, TAX) == []
assert search_with_categories("   ", CATALOGUE, TAX) == []
assert search_with_categories("xyz", CATALOGUE, TAX) == []

# 6. a query that names no category keeps everything at tier 0
res = search_with_categories("amul taaza", [mk("Amul Taaza Milk 500 ml"), mk("Amul Taaza Cheese 200 g")], TAX)
assert len(res) == 2 and all(r["relevance_tier"] == 0 for r in res)

# 7. assign_categories: manual override kept, input not modified
original = [mk("Mystery Item 1 kg"), mk("Tata Salt 1 kg", category="Special")]
snapshot = [dict(o) for o in original]
assigned = assign_categories(original, TAX)
assert assigned[0]["category"] is None and assigned[1]["category"] == "Special"
assert original == snapshot

# 8. ranking: relevance beats price, low rating still goes last
items = assign_categories(CATALOGUE + [mk("Local Dairy Milk 500 ml", 24, 1.2, 500)], TAX)
res = search_with_categories("milk", items, TAX)
order = [r["title"] for r in rank_items(res, c=4.4)]
pos = {t: i for i, t in enumerate(order)}
assert all(pos["Milk Bikis Biscuits 100 g"] > pos[t] for t in tier0)   # cheapest, but related
without_tiers = [{k: v for k, v in r.items() if k != "relevance_tier"} for r in res]
assert rank_items(without_tiers, c=4.4)[0]["title"] == "Milk Bikis Biscuits 100 g"  # tiers matter
low = "Local Dairy Milk 500 ml"
assert pos[low] == len(order) - 1                                       # last, below tier 1 too
assert all(pos[low] > pos[t] for t in tier1)

# 9. per-category averages
rated = assign_categories([
    mk("Amul Milk 500 ml", 30, 4.0, 5000), mk("Heritage Milk 1 L", 60, 4.0, 5000),
    mk("Tata Salt 1 kg", 28, 4.8, 5000), mk("Tata Lite Salt 1 kg", 40, 4.8, 5000),
    mk("Mystery Gadget", 10, 3.0, 5000),
], TAX)
g = catalogue_average(rated)
cc = category_averages(rated, g)
assert None not in cc and set(cc) == {"Milk", "Salt"}      # uncategorised has no entry
assert cc["Milk"] < g < cc["Salt"]
tiny = category_averages([mk("Tata Salt 1 kg", 28, 5.0, 10, category="Salt")], global_c=4.0)
assert abs(tiny["Salt"] - 4.0) < 0.02                      # 10 reviews barely move it

# 10. rank_items judges an item against its own category average
salt = mk("Tata Salt 1 kg", 28, 4.4, 5000, category="Salt")
r_global = rank_items([salt], c=g)[0]
r_cat = rank_items([salt], c=g, category_c=cc)[0]
assert r_global["c_used"] == g and r_cat["c_used"] == cc["Salt"]
assert r_global["rating_adjustment"] > 0 > r_cat["rating_adjustment"]   # 4.4 is good globally, below Salt average
assert rank_items([mk("x", 50, 4.0, 100, category="Nope")], c=4.0,
                  category_c={"Salt": 4.7})[0]["c_used"] == 4.0          # unknown category -> global
assert rank_items([mk("x", 50, 4.0, 100)], c=4.0,
                  category_c={"Salt": 4.7})[0]["c_used"] == 4.0          # no category -> global

print("all category tests passed")
