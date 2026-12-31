import re

DIET = {
    "Vegetarian": "mfh",
    "Vegan": "mfhdey",
    "No pork": "k",
    "No beef": "b",
    "No fish": "f",
    "No shellfish": "h",
    "Dairy-free": "d",
    "Egg-free": "e",
    "Gluten-free": "g",
    "Nut allergy": "n",
    "Soy-free": "s",
    "No alcohol": "a",
}

# Seasonings (food="sp") that carry allergen flags despite having no food record.
# Ports SPX from eng.js:56.
SPX = [
    (re.compile(r"cooking wine", re.I), "ag"),
    (re.compile(r"\bsake\b|sherry", re.I), "a"),
    (re.compile(r"kimchi", re.I), "fh"),
    (re.compile(r"dashi", re.I), "f"),
]


def _spx_flags(text: str) -> str:
    return "".join(flags for pattern, flags in SPX if pattern.search(text))


def is_food_excluded(
    food_id: str,
    diet_restrictions: list,
    avoid_words: list,
    foods: dict,
) -> bool:
    """True if food is barred by diet restrictions or avoid list. Ports no() from eng.js:54."""
    food = foods.get(food_id, {})
    flags = food.get("flags", "")
    for d in diet_restrictions:
        restricted = DIET.get(d, "")
        if any(c in restricted for c in flags):
            return True
    food_name = food.get("name", "").lower()
    return any(w in food_name for w in avoid_words)


def is_ingredient_excluded(
    ingredient: dict,
    diet_restrictions: list,
    avoid_words: list,
    foods: dict,
) -> bool:
    """True if the ingredient is barred. Ports noItem() from eng.js:58."""
    food_id = ingredient["food"]
    text = ingredient.get("text", "").lower()

    if food_id == "sp":
        extra = _spx_flags(text)
        for d in diet_restrictions:
            restricted = DIET.get(d, "")
            if any(c in restricted for c in extra):
                return True
        return any(w in text for w in avoid_words)

    return is_food_excluded(food_id, diet_restrictions, avoid_words, foods) or any(
        w in text for w in avoid_words
    )


def is_meatless(recipe: dict, foods: dict) -> bool:
    """True if no non-optional ingredient contains meat, fish, or shellfish.

    Ports meatless() from eng.js:53.
    """
    for ing in recipe["ingredients"]:
        if ing.get("optional"):
            continue
        food = foods.get(ing["food"], {})
        flags = food.get("flags", "")
        sp_flags = _spx_flags(ing.get("text", "")) if ing["food"] == "sp" else ""
        if any(c in "mfh" for c in flags + sp_flags):
            return False
    return True


def filter_recipes(
    recipes: list,
    foods: dict,
    diet_restrictions: list,
    avoid_str: str,
) -> list:
    """Return recipes with no excluded non-optional ingredients."""
    avoid = [
        w.strip().lower()
        for w in re.split(r"[,;\n]", avoid_str)
        if len(w.strip()) > 2
    ]
    return [
        r for r in recipes
        if not any(
            is_ingredient_excluded(ing, diet_restrictions, avoid, foods)
            for ing in r["ingredients"]
            if not ing.get("optional")
        )
        and not any(w in r["title"].lower() for w in avoid)
    ]
