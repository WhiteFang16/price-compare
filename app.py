"""A web page for the rankers.

    python -m pip install -r requirements.txt
    python -m streamlit run app.py

The sample products are made up. Anything you type in is used once and not saved.
"""
import json

import streamlit as st

from demo import DATA_PATH, search 
from categories import categorize, load_taxonomy  # noqa: E402 # noqa: E402   (demo.py also adds src/ to the path)
from quantity import parse_quantity  # noqa: E402
from scoring import PER_UNIT, RANKERS, catalogue_average, rank_items  # noqa: E402

# what the "enter your own" table starts with; change or delete these rows
EXAMPLE_ROWS = [
    {"title": "Milk A 500 ml", "price": 30.0, "delivery_fee": 15.0, "rating": 4.5, "review_count": 1200},
    {"title": "Milk B 500 ml", "price": 28.0, "delivery_fee": 20.0, "rating": 4.8, "review_count": 5},
    {"title": "Milk C 1 L", "price": 62.0, "delivery_fee": 0.0, "rating": 4.3, "review_count": 3400},
]


def blank(value):
    """True for an empty table cell."""
    return value is None or value == "" or value != value      # value != value catches NaN


def typed_items(rows):
    """Turn table rows into the dicts rank_items expects. Rows without a name or price are skipped."""
    items = []
    for row in rows:
        if blank(row.get("title")) or blank(row.get("price")) or row["price"] <= 0:
            continue
        items.append({
            "title": row["title"],
            "price": row["price"],
            "delivery_fee": 0 if blank(row.get("delivery_fee")) else row["delivery_fee"],
            "rating": None if blank(row.get("rating")) else row["rating"],
            "review_count": 0 if blank(row.get("review_count")) else int(row["review_count"]),
        })
    return items


def show(items, ranker, per_unit, average):
    """Rank the items and draw the results table."""
    ranked = rank_items(items, mode="unit" if per_unit else "total", c=average,
                        parse=parse_quantity, ranker=ranker)

    unit = ranked[0]["compared_unit"]
    if ranker == "learned":
        heading = "Pick chance (higher is better)"
    elif per_unit:
        heading = f"Adjusted Rs per {PER_UNIT[unit]} {unit} (lower is better)" if unit else "Per unit"
    else:
        heading = "Adjusted Rs (lower is better)"

    table = []
    for i, r in enumerate(ranked, 1):
        if ranker == "learned":
            score = f"{r['learned_score']:.0%}"
        else:
            score = "-" if r["sort_value"] is None else f"{r['sort_value']:.2f}"
        table.append({"Rank": i, "Product": r["title"], "Price": r["price"],
                      "Delivery": r["delivery_fee_used"], "Rating": r.get("rating"),
                      "Reviews": r.get("review_count") or 0, heading: score,
                                            "Note": r["label"] or r["note"] or r.get("relevance_note") or ""})

    st.success(f"Top pick: {ranked[0]['title']}")
    st.dataframe(table, hide_index=True)
    if ranker == "learned" and any(r["price"] > 650 for r in ranked):
        st.warning("Known flaw: above about Rs650 the learned model treats a higher rating as slightly worse.")


def main():
    st.title("price-compare")
    st.caption("Ranks products by price, delivery and ratings.")

    ranker = st.selectbox("Ranker", RANKERS)
    per_unit = st.checkbox("Compare per 100 g / 100 ml / piece", disabled=ranker == "learned")
    per_unit = per_unit and ranker != "learned"

    catalogue = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    average = catalogue_average(catalogue)      # 3 typed products are too few to find an average from

    sample_tab, own_tab = st.tabs(["Sample products", "Enter your own"])

    with sample_tab:
        query = st.text_input("Search", "milk")
        st.caption("Sample data: prices and ratings are made up.")
        found = [it for it in search(catalogue, query) if it.get("in_stock", True)]
        if found:
            show(found, ranker, per_unit, average)
        else:
            st.info("No products in stock for that search.")

    with own_tab:
        st.caption("Edit the rows, or add more at the bottom. Put the size in the name (500 ml, 1 kg). "
                   "Empty delivery = free. A rating with no review count is treated as unrated.")
        rows = st.data_editor(
            EXAMPLE_ROWS,
            num_rows="dynamic",
            column_config={
                "title": st.column_config.TextColumn("Product name and size"),
                "price": st.column_config.NumberColumn("Price (Rs)", min_value=0.0),
                "delivery_fee": st.column_config.NumberColumn("Delivery (Rs)", min_value=0.0),
                "rating": st.column_config.NumberColumn("Rating", min_value=1.0, max_value=5.0, step=0.1),
                "review_count": st.column_config.NumberColumn("Reviews", min_value=0, step=1),
            },
        )
        items = typed_items(rows)
        if items:
            kinds = {categorize(it["title"], load_taxonomy()) for it in items} - {None}
            if len(kinds) > 1:
                st.warning("These look like different kinds of products ("
                           + ", ".join(sorted(kinds))
                           + "). They are ranked together anyway, so the order may not mean much.")
            show(items, ranker, per_unit, average)
        else:
            st.info("Enter at least one product with a name and a price.")


if __name__ == "__main__":
    main()
