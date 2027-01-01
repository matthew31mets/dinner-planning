import re
from src.prices import resolve_offer, item_cost

# Pantry basics excluded from the cart total (shown but not counted). Ports BASIC from ui.js:2.
BASIC = {"oil", "butter", "soy"}

# Foods where all uses go on one line regardless of variety description.
_ONE_ALWAYS = {"egg", "tofu", "sweetpot", "shrimp"}

# Swaps: a generic name on the left is replaced by a specific one on the right.
_GENERIC_SWAPS = [
    (re.compile(r"^short pasta$"),
     re.compile(r"penne|macaroni|cavatappi|rotini|fusilli|rigatoni|ziti|farfalle|shells")),
    (re.compile(r"^long pasta$"),
     re.compile(r"spaghetti|linguine|fettuccine|angel hair")),
    (re.compile(r"^(neutral|cooking) oil$"),
     re.compile(r"vegetable|canola|avocado|peanut|neutral")),
]


def _words_of(text: str) -> list:
    words = re.split(r"[\s\-]+", text.lower())
    stems = [re.sub(r"oes$", "o", re.sub(r"s$", "", w)) for w in words]
    return [w for w in stems if w]


def are_same_product(a: str, b: str, is_exact_container: bool, plain: str):
    """Return the more-specific name if products are compatible, None if not.

    Ports same() from ui.js:49-53.
    """
    if a.lower() == b.lower():
        return a
    for generic, specific in _GENERIC_SWAPS:
        if generic.match(a) and specific.search(b):
            return b
        if generic.match(b) and specific.search(a):
            return a
    x, y = _words_of(a), _words_of(b)
    if ("frozen" in x) != ("frozen" in y):
        return None
    plain_words = _words_of(plain)

    def contains(p, q):
        return all(w in q for w in p)

    if len(x) == len(y) and contains(x, y):
        return a
    if contains(x, y) and (not is_exact_container or x == plain_words):
        return b
    if contains(y, x) and (not is_exact_container or y == plain_words):
        return a
    return None


def _product_kind(food_id: str, text: str, foods: dict) -> dict:
    """Extract product name and alternatives from ingredient text.

    Ports kindOf() from ui.js:42-47.
    """
    food = foods.get(food_id, {})
    plain = food.get("name", "").split(",")[0]
    t = text
    t = re.sub(r"^\([^)]*\)\s*", "", t)
    t = t.replace("boneless, skinless", "boneless skinless")
    t = re.split(r",| for ", t)[0]
    t = re.sub(r"^(large|medium|canned|thick-cut|firm) ", "", t, flags=re.I)
    aisle = food.get("aisle", "")
    if aisle in ("s", "b"):
        t = re.sub(r"^(dry|dried|small|light|\d+-inch) ", "", t, flags=re.I)
    elif aisle == "v":
        t = re.sub(r"^(dry|dried) ", "", t, flags=re.I)
    t = re.sub(r"^fresh ", "", t, flags=re.I).strip()
    opts = [o.strip() for o in t.split(" or ")]
    return {"name": t, "opts": opts}


def build_cart(week: list, cooked: dict, foods: dict) -> list:
    """Build cart lines from a week of dinners.

    Ports lines() from ui.js:56-66.
    Returns list of {"food_id", "key", "name", "grams", "uses"}.
    Only includes foods that have a typicalPrice (priced items, not seasonings).
    """
    by_food: dict = {}
    for recipe in week:
        cook = cooked.get(recipe["title"])
        if cook is None:
            continue
        for i, ing in enumerate(recipe["ingredients"]):
            if ing.get("optional"):
                continue
            food = foods.get(ing["food"], {})
            if not food.get("typicalPrice"):
                continue
            by_food.setdefault(ing["food"], []).append({
                "recipe": recipe,
                "ingredient": ing,
                "rounded": cook["ingredients"][i],
                "kind": _product_kind(ing["food"], ing.get("text", ""), foods),
            })

    result = []

    for food_id, uses in by_food.items():
        food = foods.get(food_id, {})
        base = food.get("name", "").split(",")[0]
        aisle = food.get("aisle", "")

        is_one_line = (
            food_id in _ONE_ALWAYS
            or (aisle == "v" and food_id not in {"spinach", "cabbage", "mushroom"})
        )

        if is_one_line:
            total_g = sum(u["rounded"]["grams"] for u in uses)
            result.append({"food_id": food_id, "key": food_id, "name": base,
                            "grams": total_g, "uses": uses})
            continue

        is_exact = food.get("pk") in ("can", "jar")
        plain = " ".join(_words_of(base))
        groups: list = []
        sorted_uses = sorted(
            uses,
            key=lambda u: (len(u["kind"]["opts"]), -len(_words_of(u["kind"]["name"]))),
        )

        for use in sorted_uses:
            matched = False
            for g in groups:
                candidates = list(dict.fromkeys(
                    merged
                    for p in g["opts"]
                    for q in use["kind"]["opts"]
                    for merged in [are_same_product(p, q, is_exact, plain)]
                    if merged is not None
                ))
                if candidates:
                    if g["name"] != use["kind"]["name"] and not (
                        len(candidates) == len(g["opts"])
                        and all(c in g["opts"] for c in candidates)
                    ):
                        g["opts"] = candidates
                        g["name"] = " or ".join(candidates)
                    g["uses"].append(use)
                    matched = True
                    break
            if not matched:
                groups.append({
                    "name": use["kind"]["name"],
                    "opts": list(use["kind"]["opts"]),
                    "uses": [use],
                })

        for g in groups:
            total_g = sum(u["rounded"]["grams"] for u in g["uses"])
            key = food_id + "-" + re.sub(r"[^a-z0-9]+", "-", g["name"].lower())
            name = g["name"][0].upper() + g["name"][1:] if g["name"] else base
            result.append({"food_id": food_id, "key": key, "name": name,
                            "grams": total_g, "uses": g["uses"]})

    return result


def cart_cost(store_map: dict, week: list, cooked: dict, foods: dict) -> float:
    """Total priced cart cost for one store, excluding BASIC pantry items.

    Ports cost() from ui.js:69.
    """
    cart = build_cart(week, cooked, foods)
    return sum(
        item_cost(line["food_id"], line["grams"], resolve_offer(store_map, line["food_id"], foods), foods)
        for line in cart
        if line["food_id"] not in BASIC
    )
