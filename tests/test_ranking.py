from src.ranking import unit_price
assert unit_price({"price": 29, "quantity": 500, "unit": "ml"}) == 5.8
assert unit_price({"price": 28, "quantity": 1000, "unit": "g"}) == 2.8
assert unit_price({"price": 10, "quantity": 0, "unit": "g"}) is None
assert unit_price({"price": 29, "quantity": None, "unit": "ml"}) is None
assert unit_price({"price": 29, "unit": "ml"}) is None
assert unit_price({"price": 0, "quantity": 500, "unit": "ml"}) is None
print("All tests passed")