from src.ranking import unit_price
from src.ranking import search
from src.ranking import total_cost
assert unit_price({"price": 29, "quantity": 500, "unit": "ml"}) == 5.8
assert unit_price({"price": 28, "quantity": 1000, "unit": "g"}) == 2.8
assert unit_price({"price": 10, "quantity": 0, "unit": "g"}) is None
assert unit_price({"price": 29, "quantity": None, "unit": "ml"}) is None
assert unit_price({"price": 29, "unit": "ml"}) is None
assert unit_price({"price": 0, "quantity": 500, "unit": "ml"}) is None
sample = [
    {"title": "Amul Taaza Milk 500 ml", "in_stock": True},
    {"title": "Amul Gold Milk 500 ml", "in_stock": False},
    {"title": "Tata Salt 1 kg", "in_stock": True},
]
assert len(search("amul milk", sample)) == 1
assert len(search("MILK AMUL", sample)) == 1
assert len(search("salt", sample)) == 1
assert search("rice", sample) == []
assert search("", sample) == []
assert total_cost({"price": 100, "delivery_fee": 0}) == 100                  # free delivery
assert total_cost({"price": 100, "delivery_fee": 40}) == 140                 # real fee
assert total_cost({"price": 100, "quantity": 500}) == 130                    # estimated: 30
assert total_cost({"price": 100, "quantity": 5000}) == 250                   # capped at 150
assert total_cost({"price": 100}) == 250                                     # no quantity, so cap
print("All tests passed")
