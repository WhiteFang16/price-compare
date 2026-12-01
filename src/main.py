import json
from pathlib import Path

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "products.json"
with open(DATA_FILE, "r", encoding="utf-8") as f:
    products = json.load(f)
    for it in products:
        print(it["title"]," ",it["price"]," ",it["store"])