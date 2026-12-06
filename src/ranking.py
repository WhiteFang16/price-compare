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
FALLBACK_FEE_PER_KG = 60
FALLBACK_FEE_CAP = 150    
def total_cost(item):
    fee = item.get("delivery_fee")
    if fee is None:
        qty = item.get("quantity")
        if qty is None:
            fee = FALLBACK_FEE_CAP
        else:
            fee = min(qty / 1000 * FALLBACK_FEE_PER_KG, FALLBACK_FEE_CAP)
    return item["price"] + fee