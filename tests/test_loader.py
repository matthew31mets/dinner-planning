from src.loader import load_foods, load_recipes, load_prices


def test_load_foods_count():
    foods = load_foods("data/foods.json")
    assert len(foods) == 129  # 128 named foods + sp catch-all


def test_load_foods_structure():
    foods = load_foods("data/foods.json")
    chicken = foods["chicken"]
    assert chicken["name"] == "Chicken breast, boneless"
    assert chicken["kcalPer100g"] == 120
    assert chicken["flags"] == "m"
    assert chicken["gramsEach"] == 200


def test_load_recipes_count():
    recipes = load_recipes("data/recipes.json")
    assert len(recipes) == 74


def test_load_recipes_first_entry():
    recipes = load_recipes("data/recipes.json")
    r = recipes[0]
    assert r["title"] == "Marry Me Chicken with Pasta"
    assert r["servings"] == 6
    assert r["main"] == "chicken"
    assert r["kcalPerServing"] == 647


def test_load_prices_stores():
    stores = load_prices("data/prices.json")
    assert len(stores) == 8
    shoprite = next(s for s in stores if s["id"] == "shoprite")
    assert shoprite["miles"] == 0.6


def test_load_prices_offer_structure():
    stores = load_prices("data/prices.json")
    shoprite = next(s for s in stores if s["id"] == "shoprite")
    offer = next(o for o in shoprite["offers"] if o["food"] == "chicken")
    assert offer["price"] == 2.99
    assert offer["perLb"] is True
    assert offer["kind"] == "sale"
