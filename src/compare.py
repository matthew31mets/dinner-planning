from src.cart import build_cart, BASIC
from src.prices import resolve_offer, item_cost
from src.plan_dinners import plan_week
from src.filters import filter_recipes
from src.calories import cook_recipe


def summarize_store(
    store_map: dict,
    week: list,
    cooked: dict,
    foods: dict,
) -> dict:
    """Cost summary for one store's week. Ports sumUp() from ui.js:87-88."""
    cart = build_cart(week, cooked, foods)
    total = real_total = 0.0
    real_count = 0

    for line in cart:
        if line["food_id"] in BASIC:
            continue
        offer = resolve_offer(store_map, line["food_id"], foods)
        cost = item_cost(line["food_id"], line["grams"], offer, foods)
        total += cost
        if offer.get("kind") != "est":
            real_total += cost
            real_count += 1

    return {
        "store": store_map,
        "week": week,
        "total": total,
        "real_total": real_total,
        "real_count": real_count,
        "cart_count": len(cart),
        "real_fraction": real_total / total if total > 0 else 0.0,
    }


def is_solid(summary: dict, foods: dict) -> bool:
    """True if the store has enough real prices to trust its ranking.

    Ports solid() from ui.js:90.
    At least 45% of total is real, and at least 60% of main proteins have real prices.
    """
    if not summary["week"]:
        return False
    if summary["real_fraction"] < 0.45:
        return False
    proteins_real = sum(
        1 for r in summary["week"]
        if resolve_offer(summary["store"], r["main"], foods).get("kind") != "est"
    )
    return proteins_real / len(summary["week"]) >= 0.6


def rank_stores(
    store_maps: list,
    recipes: list,
    foods: dict,
    household: dict,
    history: list,
) -> list:
    """Rank all stores by total cart cost. Ports ranked() from ui.js:92."""
    pool = filter_recipes(
        recipes, foods,
        household.get("diet", []),
        household.get("avoid", ""),
    )
    summaries = []
    for store_map in store_maps:
        week = plan_week(store_map, pool, foods, household, history)
        if not week:
            continue
        cooked = {r["title"]: cook_recipe(r, foods, household) for r in week}
        summary = summarize_store(store_map, week, cooked, foods)
        summaries.append(summary)

    return sorted(summaries, key=lambda s: (not is_solid(s, foods), s["total"]))
