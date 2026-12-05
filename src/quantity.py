import re
def parse_quantity(title):
    m4=re.search(r"(\d+(?:\.\d+)?)\s*(kilograms|kilogram|kgs|kg)\b", title,re.IGNORECASE)
    m2=re.search(r"(\d+(?:\.\d+)?)\s*(millilitres|milliliters|millilitre|milliliter|ml)\b", title,re.IGNORECASE)
    m1=re.search(r"(\d+(?:\.\d+)?)\s*(grams|gram|gms|gm|g)\b", title,re.IGNORECASE)
    m3=re.search(r"(\d+(?:\.\d+)?)\s*(litres|litre|liters|liter|l)\b", title,re.IGNORECASE)
    if m4:
        s="g"
        val1=float(m4.group(1))*1000.0
        return val1,s
    elif m2:   
        s="ml"
        val1=float(m2.group(1))
        return val1,s
    elif m1:
        s="g"
        val1=float(m1.group(1))
        return val1,s
    elif m3:   
        s="ml"
        val1=float(m3.group(1))*1000.0
        return val1,s
    
    
    


