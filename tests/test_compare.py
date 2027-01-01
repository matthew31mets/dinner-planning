from src.compare import summarize_store, is_solid, rank_stores
from src.filters import filter_recipes
from src.plan_dinners import plan_week
from src.calories import cook_recipe
from src.prices import build_offer_map

DATE = "2026-12-31"


def test_summarize_has_positive_total(stores, recipes, foods, default_household):
    offer_map = build_offer_map(stores, foods, DATE)
    shoprite = offer_map["shoprite"]
    pool = filter_recipes(recipes, foods, [], "")
    week = plan_week(shoprite, pool, foods, default_household, [])
    cooked = {r["title"]: cook_recipe(r, foods, default_household) for r in week}
    summary = summarize_store(shoprite, week, cooked, foods)
    assert summary["total"] > 0
    assert 0 <= summary["real_fraction"] <= 1


def test_rank_stores_returns_all_8(stores, recipes, foods, default_household):
    offer_map = build_offer_map(stores, foods, DATE)
    ranked = rank_stores(list(offer_map.values()), recipes, foods, default_household, [])
    assert len(ranked) == 8


def test_aldi_ranks_first(stores, recipes, foods, default_household):
    offer_map = build_offer_map(stores, foods, DATE)
    ranked = rank_stores(list(offer_map.values()), recipes, foods, default_household, [])
    solid_stores = [s for s in ranked if is_solid(s, foods)]
    if solid_stores:
        assert solid_stores[0]["store"]["id"] == "aldi"
