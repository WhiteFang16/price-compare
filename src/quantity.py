import re
NUM = r"(?<!\d)(?<!\d[.,])(\d{1,2}(?:,\d{2})+,\d{3}(?:\.\d+)?|\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?|\.\d+|\d+,\d{1,2})"
PATTERNS = [
    (r"(\d+)\s*x(?![a-z])",1),
    (r"(\bx)\s*(\d+)\b",2),
    (r"(\d+)\s*(packs?|pcs|pieces)\b",1),
    (r"(pack\s*of|packs\s*of)\s*(\d+)\b",2),
]
def to_num(s):
    # "1,5" -> 1.5 (decimal comma); "1,500" / "1,00,000" -> thousands separators
    if re.fullmatch(r"\d+,\d{1,2}", s):
        return float(s.replace(",", "."))
    return float(s.replace(",", ""))
def parse_quantity(title):
    val2=1.00
    for p,g in PATTERNS:
        m = re.search(p, title, re.I)
        if m:
            val2*=int(m.group(g))
            break

    m4=re.search(NUM + r"\s*(kilograms|kilogram|kgs|kg)\b", title,re.IGNORECASE)
    m2=re.search(NUM + r"\s*(millilitres|milliliters|millilitre|milliliter|ml)\b", title,re.IGNORECASE)
    m1=re.search(NUM + r"\s*(grams|gram|gms|gm|g)\b", title,re.IGNORECASE)
    m3=re.search(NUM + r"\s*(litres|litre|liters|liter|ltrs|ltr|l)\b", title,re.IGNORECASE)
    if m4:
        s="g"
        val1=to_num(m4.group(1))*1000.0
        return val1*val2,s
    elif m2:
        s="ml"
        val1=to_num(m2.group(1))
        return val1*val2,s
    elif m1:
        s="g"
        val1=to_num(m1.group(1))
        return val1*val2,s
    elif m3:
        s="ml"
        val1=to_num(m3.group(1))*1000.0
        return val1*val2,s
    return None