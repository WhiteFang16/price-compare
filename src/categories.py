"""Product categories for the price-compare project.

A category means "products a shopper treats as interchangeable": liquid milk, milk powder
and milk biscuits are three different categories. The categories live in
data/categories.json: each has a name and the words that identify it.

How an item gets a category:
  * words from the title are matched against every category's keywords (whole words,
    case-insensitive, optional plural "s");
  * the keyword that appears LATEST in the title wins, because the product type is
    usually the last thing in a name ("Milk Bikis Biscuits" -> Biscuits);
  * on a tie, the longer keyword wins ("condensed milk" beats "milk");
  * phrases listed in "ignore_phrases" ("zero sugar") are removed first;
  * an item can carry its own "category" field, which overrides all of this.

Search: every query word must appear in the title as a whole word. If the query itself
names a category ("milk", "coca cola"), items in that category are relevance tier 0 and
items from other categories are tier 1 with the note "Related item" (shown lower, not
hidden). If the query names no category ("amul taaza"), every match is tier 0.
"""
import json
import re
from pathlib import Path

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "data" / "categories.json"
RELATED_NOTE = "Related item"


def _phrase_regex(phrase):
    """Whole-word match for a word or phrase, with an optional plural 's'."""
    return re.compile(r"(?<![a-z0-9])" + re.escape(phrase.lower().strip()) + r"s?(?![a-z0-9])")


def compile_taxonomy(raw):
    """Turn the JSON structure into compiled patterns. Rejects a keyword that is listed
    under two different categories, because the result would depend on file order."""
    patterns, seen = [], {}
    for entry in raw["categories"]:
        name = entry["name"]
        for kw in entry["keywords"]:
            key = kw.lower().strip()
            if key in seen and seen[key] != name:
                raise ValueError(f"keyword {kw!r} is in both {seen[key]!r} and {name!r}")
            seen[key] = name
            patterns.append((name, len(key), _phrase_regex(key)))
    ignore = [_phrase_regex(p) for p in raw.get("ignore_phrases", [])]
    return {"patterns": patterns, "ignore": ignore,
            "names": [c["name"] for c in raw["categories"]]}


def load_taxonomy(path=None):
    path = Path(path) if path else DEFAULT_PATH
    if not path.exists():                      # flat layout: categories.json next to this file
        path = Path(__file__).resolve().parent / "categories.json"
    return compile_taxonomy(json.loads(path.read_text(encoding="utf-8")))


def categorize(text, taxonomy):
    """Category name for a title or a query, or None if no keyword matches."""
    t = re.sub(r"\s+", " ", (text or "").lower())
    for pat in taxonomy["ignore"]:
        t = pat.sub(" ", t)
    best = None
    for name, keyword_len, pat in taxonomy["patterns"]:
        for m in pat.finditer(t):
            key = (m.end(), keyword_len)       # latest wins, then longest
            if best is None or key > best[0]:
                best = (key, name)
    return best[1] if best else None


def assign_categories(items, taxonomy):
    """Copies of the items with a "category" field. An item that already has one keeps it."""
    out = []
    for it in items:
        new = dict(it)
        if not new.get("category"):
            new["category"] = categorize(it["title"], taxonomy)
        out.append(new)
    return out


def search_with_categories(query, items, taxonomy):
    """In-stock items whose title contains every query word as a whole word.

    Returns copies with: category, relevance_tier (0 = matches the query's category or the
    query names no category, 1 = other category), relevance_note ("Related item" for tier 1).
    Order is NOT changed here; rank_items sorts by relevance_tier first.
    """
    words = query.lower().split()
    if not words:
        return []
    word_patterns = [_phrase_regex(w) for w in words]
    query_category = categorize(query, taxonomy)

    results = []
    for item in items:
        if not item.get("in_stock"):
            continue
        title = item["title"].lower()
        if not all(p.search(title) for p in word_patterns):
            continue
        category = item.get("category") or categorize(item["title"], taxonomy)
        tier = 0 if (query_category is None or category == query_category) else 1
        new = dict(item)
        new.update(category=category, relevance_tier=tier,
                   relevance_note=RELATED_NOTE if tier else None)
        results.append(new)
    return results
