from src.prices import resolve_offer, portion_cost
from src.calories import cook_recipe
from src.filters import is_meatless
from src.cart import cart_cost, BASIC

FISH_FOODS = {"salmon", "cod", "tunast", "shrimp", "scallop"}
RAW_MEAT_FOODS = {
    "chicken", "thigh", "legs", "turkey", "turkcut",
    "beef", "steak", "beeftend", "chuck", "pork", "porktend", "gpork",
}
MEAT_FOODS = {*FISH_FOODS, *RAW_MEAT_FOODS, "kielbasa", "clam"}


def _tier(store_map: dict, food_id: str, foods: dict) -> int:
    """Sort priority for a protein. Ports tier() from ui.js:34.

    0 = sale meat/fish, 1 = shelf meat/fish, 2 = other protein real price,
    3 = est meat/fish, 4 = est other.
    """
    offer = resolve_offer(store_map, food_id, foods)
    kind = offer.get("kind", "est")
    is_meat = food_id in MEAT_FOODS
    if kind == "est":
        return 3 if is_meat else 4
    return (0 if kind == "sale" else 1) if is_meat else 2


def rank_proteins(store_map: dict, foods: dict, protein_ids: list) -> list:
    """Sort proteins: on-sale meat first, cheapest portion within tier.

    Ports prots() from ui.js:35.
    """
    return sorted(
        protein_ids,
        key=lambda p: (
            _tier(store_map, p, foods),
            portion_cost(p, resolve_offer(store_map, p, foods), foods),
        ),
    )


def _extra_cost(
    store_map: dict,
    week: list,
    candidate: dict,
    cooked: dict,
    foods: dict,
) -> float:
    """Extra cart cost of adding one dinner. Ports extra() from ui.js:78."""
    current = cart_cost(store_map, week, cooked, foods)
    new = cart_cost(store_map, [*week, candidate], cooked, foods)
    cuisine_penalty = 1.5 * sum(1 for m in week if m["cuisine"] == candidate["cuisine"])
    # Prototype uses Object.keys(need([m])): unique food_ids that are non-optional and in EST (have typicalPrice).
    need_ids = {
        ing["food"]
        for ing in candidate["ingredients"]
        if not ing.get("optional") and foods.get(ing["food"], {}).get("typicalPrice")
    }
    est_penalty = 0.75 * sum(
        1 for food_id in need_ids
        if food_id not in BASIC
        and resolve_offer(store_map, food_id, foods).get("kind") == "est"
    )
    return new - current + cuisine_penalty + est_penalty


def _pick_next(
    store_map: dict,
    week: list,
    candidates: list,
    cooked: dict,
    foods: dict,
):
    """Pick the cheapest-to-add next dinner. Ports pickNext() from ui.js:79."""
    proteins = list(dict.fromkeys(r["main"] for r in candidates))
    ranked = rank_proteins(store_map, foods, proteins)
    for cap in range(2, 8):
        for protein in ranked:
            if sum(1 for m in week if m["main"] == protein) >= cap:
                continue
            pool = [m for m in candidates if m["main"] == protein and m not in week]
            if pool:
                return min(pool, key=lambda m: _extra_cost(store_map, week, m, cooked, foods))
    return None


def _order_week(week: list) -> list:
    """Reorder: fish first, raw meat next, shelf-stable last. Ports order() from eng.js:62."""
    def key(item):
        i, r = item
        if r["main"] in FISH_FOODS:
            return (0, i)
        if r["main"] in RAW_MEAT_FOODS:
            return (1, i)
        return (9, i)
    return [r for _, r in sorted(enumerate(week), key=key)]


def plan_week(
    store_map: dict,
    pool: list,
    foods: dict,
    household: dict,
    history: list,
) -> list:
    """Pick a week of dinners for one store. Ports week() from ui.js:83-86."""
    days = household["days"]
    min_veg = household["minVeg"]

    cooked: dict = {}
    fitted: list = []
    for r in pool:
        result = cook_recipe(r, foods, household)
        if result is not None:
            cooked[r["title"]] = result
            fitted.append(r)

    cutoff = int(len(fitted) * 0.66)
    recent = set(history[:cutoff])
    fresh = [r for r in fitted if r["title"] not in recent]
    use_pool = fresh if len(fresh) >= days else fitted

    week: list = []

    ml_pool = [r for r in use_pool if is_meatless(r, foods)]
    ml_all = [r for r in fitted if is_meatless(r, foods)]
    while len(week) < days and sum(1 for m in week if is_meatless(m, foods)) < min_veg:
        m = (
            _pick_next(store_map, week, ml_pool, cooked, foods)
            or _pick_next(store_map, week, ml_all, cooked, foods)
        )
        if not m:
            break
        week.append(m)

    while len(week) < days:
        m = (
            _pick_next(store_map, week, use_pool, cooked, foods)
            or _pick_next(store_map, week, fitted, cooked, foods)
        )
        if not m:
            break
        week.append(m)

    return _order_week(week)
