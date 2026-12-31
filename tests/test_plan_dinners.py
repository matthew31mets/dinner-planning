from src.plan_dinners import rank_proteins, plan_week, FISH_FOODS, RAW_MEAT_FOODS
from src.filters import filter_recipes, is_meatless
from src.prices import build_offer_map

DATE = "2026-12-31"


def test_rank_proteins_sale_before_estimate(stores, foods, default_household):
    offer_map = build_offer_map(stores, foods, DATE)
    shoprite = offer_map["shoprite"]
    # chicken and salmon are on sale at ShopRite; bean and lentil are estimates
    ranked = rank_proteins(shoprite, foods, ["chicken", "salmon", "bean", "lentil"])
    chicken_pos = ranked.index("chicken")
    bean_pos = ranked.index("bean")
    assert chicken_pos < bean_pos


def test_plan_week_count(stores, recipes, foods, default_household):
    offer_map = build_offer_map(stores, foods, DATE)
    shoprite = offer_map["shoprite"]
    pool = filter_recipes(recipes, foods, [], "")
    week = plan_week(shoprite, pool, foods, default_household, [])
    assert len(week) == default_household["days"]


def test_plan_week_meatless_minimum(stores, recipes, foods, default_household):
    offer_map = build_offer_map(stores, foods, DATE)
    shoprite = offer_map["shoprite"]
    pool = filter_recipes(recipes, foods, [], "")
    week = plan_week(shoprite, pool, foods, default_household, [])
    meatless = sum(1 for r in week if is_meatless(r, foods))
    assert meatless >= default_household["minVeg"]


def test_plan_week_fish_before_raw_meat(stores, recipes, foods, default_household):
    offer_map = build_offer_map(stores, foods, DATE)
    shoprite = offer_map["shoprite"]
    pool = filter_recipes(recipes, foods, [], "")
    week = plan_week(shoprite, pool, foods, default_household, [])
    fish_days = [i for i, r in enumerate(week) if r["main"] in FISH_FOODS]
    meat_days = [i for i, r in enumerate(week) if r["main"] in RAW_MEAT_FOODS]
    if fish_days and meat_days:
        assert min(fish_days) < max(meat_days)
