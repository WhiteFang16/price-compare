from src.quantity import parse_quantity

assert parse_quantity("Amul Taaza Milk 500 ml") == (500, "ml")
assert parse_quantity("Amul Taaza Toned Milk 500ML") == (500, "ml")
assert parse_quantity("Amul Taaza Milk 1 L") == (1000, "ml")
assert parse_quantity("Coca Cola 1.5 Litre") == (1500, "ml")
assert parse_quantity("Tata Salt 1 kg") == (1000, "g")
assert parse_quantity("Tata Salt, 1kg Pack") == (1000, "g")
assert parse_quantity("Maggi Masala Noodles 70 g") == (70, "g")
assert parse_quantity("Fortune Sunflower Oil 1000ml") == (1000, "ml")
assert parse_quantity("Some Product") is None
assert parse_quantity("Tata Salt Lite 1 kg") == (1000, "g")
assert parse_quantity("Maggi 2-Minute Noodles 70 g") == (70, "g")
assert parse_quantity("Coca Cola 1.5 Litres") == (1500, "ml")
assert parse_quantity("Rice 2 kilograms") == (2000, "g")
assert parse_quantity("Flour 500 gm") == (500, "g")
assert parse_quantity("Juice 250 milliliter") == (250, "ml")
assert parse_quantity("Some Product 5") is None

print("All tests passed")