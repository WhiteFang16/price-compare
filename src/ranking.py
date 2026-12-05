import re
def unit_price(item):
    quantity = item.get("quantity")
    price = item.get("price")
    if not quantity or not price:
        return None
    return round(price / quantity * 100, 4)
def search(query, products):
    words=query.lower().split()
    y=[]
    if(len(words)!=0):
        for item in products:
            if(all(re.search(rf"\b{re.escape(w)}", item["title"], re.I) for w in words) and item["in_stock"]):
                y.append(item)
    return y