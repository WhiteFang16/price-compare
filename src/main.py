import json
from pathlib import Path
from src.quantity import parse_quantity
DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "products.json"
with open(DATA_FILE, "r", encoding="utf-8") as f:
    products = json.load(f)
print(len(products))
matched=0
for item in products:
    result=parse_quantity(item["title"])
    if(result!=None and result==(item["quantity"], item["unit"])):
                    matched+=1
    else:
        print(f"{item["title"]} | {item["store"]} | {item["price"]} | {item["rating"]}")
        if(result):
               print(result)
        else:
               print("None")
print("Matched ",matched," out of ",len(products))