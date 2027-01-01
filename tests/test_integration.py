import pytest
from src.loader import load_foods, load_recipes, load_prices
from src.prices import build_offer_map
from src.compare import rank_stores

DATE = "2026-12-31"

# From Section 10 of dinner-planner-handoff.md
EXPECTED = {
    "aldi": 40.04,
    "shoprite": 43.99,
    "stopshop": 53.99,
    "acme": 56.08,
    "lidl": 59.55,
    "target": 64.18,
    "wholefoods": 66.19,
    "traderjoes": 68.29,
}

HOUSEHOLD = {
    "adults": 2,
    "kids": 2,
    "kidsPortionFactor": 0.5,
    "days": 5,
    "minVeg": 1,
    "calLimit": 550,
    "diet": [],
    "avoid": "",
}


@pytest.fixture(scope="module")
def ranked():
    foods = load_foods("data/foods.json")
    recipes = load_recipes("data/recipes.json")
    stores = load_prices("data/prices.json")
    offer_map = build_offer_map(stores, foods, DATE)
    return rank_stores(list(offer_map.values()), recipes, foods, HOUSEHOLD, [])


def test_all_8_stores_present(ranked):
    ids = {s["store"]["id"] for s in ranked}
    assert ids == set(EXPECTED.keys())


@pytest.mark.parametrize("store_id,expected_total", EXPECTED.items())
def test_store_total(store_id, expected_total, ranked):
    summary = next((s for s in ranked if s["store"]["id"] == store_id), None)
    assert summary is not None, f"Store {store_id} missing from results"
    actual = round(summary["total"], 2)
    assert actual == expected_total, (
        f"{store_id}: expected ${expected_total:.2f}, got ${actual:.2f}"
    )
