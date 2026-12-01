import json
from pathlib import Path

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "products.json"
with open(DATA_FILE, "r", encoding="utf-8") as f:
    products = json.load(f)
print(len(products))
for item in products:
    print(f"{item["title"]} | {item["store"]} | {item["price"]} | {item["rating"]}")