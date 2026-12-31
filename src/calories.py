from src.rounding import round_ingredient

LOW = 0.75  # minimum fraction of calorie limit for a fitted recipe


def source_calories(recipe: dict, foods: dict) -> float:
    """Calories per serving using stored ingredient grams (no scaling).

    Ports nutri() from eng.js:8.
    """
    total = sum(
        ing["grams"] * foods[ing["food"]]["kcalPer100g"] / 100
        for ing in recipe["ingredients"]
        if ing["counted"] and ing["food"] in foods
    )
    return total / recipe["servings"]


def cook_recipe(recipe: dict, foods: dict, household: dict) -> dict | None:
    """Find the best-fitting batch for a recipe within the calorie limit.

    Ports cook(m) from ui.js:15-21.

    Returns {"kcal", "protein", "ingredients", "scale"} or None if no batch fits.
    """
    portions = household["adults"] + household["kids"] * household["kidsPortionFactor"]
    limit = household["calLimit"]

    best = None
    h_values = [1.0, 0.9] if portions >= 2.5 else [1.0, 0.9, 0.5, 0.25]

    for h in h_values:
        for step_i in range(18):  # 0.65 to 1.50 in 0.05 increments
            s = 0.65 + step_i * 0.05
            z = portions * s / recipe["servings"]

            rounded = []
            for ing in recipe["ingredients"]:
                food = foods.get(ing["food"], {})
                r = round_ingredient(
                    {"qty": ing["qty"], "unit": ing["unit"], "grams": ing["grams"]},
                    z, h,
                    food.get("aisle", ""),
                    ing["food"],
                )
                r["z"] = z
                rounded.append(r)

            # Whole-piece sanity: buns and chops must cover all portions
            skip = False
            for i, ing in enumerate(recipe["ingredients"]):
                if ing["unit"] == "ea" and (
                    ing["food"] in ("bun", "pork")
                    or "baking pot" in ing.get("text", "")
                ):
                    if rounded[i]["qty"] < portions - 0.01:
                        skip = True
                        break
            if skip:
                continue

            kcal = protein = dev = 0.0
            for i, ing in enumerate(recipe["ingredients"]):
                if ing["counted"]:
                    food = foods.get(ing["food"], {})
                    kcal += rounded[i]["grams"] * food.get("kcalPer100g", 0) / 100
                    protein += rounded[i]["grams"] * food.get("proteinPer100g", 0) / 100
                    dev += (
                        abs(rounded[i]["grams"] - ing["grams"] * z)
                        * max(food.get("kcalPer100g", 0), 60) / 100
                    )

            kcal_per = kcal / portions
            if kcal_per > limit + 0.5 or kcal_per < limit * LOW:
                continue

            source_k = recipe.get("kcalPerServing", 1)
            dev /= source_k * s * portions
            score = dev + 0.6 * (1 - kcal_per / limit)

            if best is None or score < best["score"]:
                best = {
                    "kcal": kcal_per,
                    "protein": protein / portions,
                    "ingredients": rounded,
                    "scale": z,
                    "score": score,
                    "dev": dev,
                }

        if best is not None and best["dev"] < (0.3 if h == 1.0 else 0.6):
            break

    return best
