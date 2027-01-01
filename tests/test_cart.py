from src.cart import build_cart, cart_cost, are_same_product, BASIC
from src.calories import cook_recipe
from src.filters import filter_recipes
from src.prices import build_offer_map, resolve_offer, item_cost
from src.plan_dinners import plan_week

DATE = "2026-12-31"


def _get_week_and_cooked(stores, recipes, foods, default_household):
    offer_map = build_offer_map(stores, foods, DATE)
    shoprite = offer_map["shoprite"]
    pool = filter_recipes(recipes, foods, [], "")
    week = plan_week(shoprite, pool, foods, default_household, [])
    cooked = {r["title"]: cook_recipe(r, foods, default_household) for r in week}
    return shoprite, week, cooked


def test_cart_keys_are_unique(stores, recipes, foods, default_household):
    _, week, cooked = _get_week_and_cooked(stores, recipes, foods, default_household)
    cart = build_cart(week, cooked, foods)
    keys = [line["key"] for line in cart]
    assert len(keys) == len(set(keys))


def test_generic_long_pasta_merges():
    # "long pasta" generic matches spaghetti via SWAPS
    result = are_same_product("long pasta", "spaghetti", False, "pasta")
    assert result == "spaghetti"


def test_incompatible_cabbage_stays_separate():
    result = are_same_product("red cabbage", "green cabbage", False, "cabbage")
    assert result is None


def test_frozen_fresh_stays_separate():
    result = are_same_product("frozen spinach", "fresh spinach", False, "spinach")
    assert result is None


def test_cart_total_matches_manual_sum(stores, recipes, foods, default_household):
    shoprite, week, cooked = _get_week_and_cooked(stores, recipes, foods, default_household)
    cart = build_cart(week, cooked, foods)
    total = cart_cost(shoprite, week, cooked, foods)
    manual = sum(
        item_cost(line["food_id"], line["grams"], resolve_offer(shoprite, line["food_id"], foods), foods)
        for line in cart
        if line["food_id"] not in BASIC
    )
    assert abs(total - manual) < 0.01
