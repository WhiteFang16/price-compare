def unit_price(item):
    quantity = item.get("quantity")
    price = item.get("price")
    if not quantity or not price:
        return None
    return round(price / quantity * 100, 4)
