from src.prices import build_offer_map, resolve_offer, portion_cost, item_cost

DATE = "2026-12-31"


def test_sale_offer_returned_when_valid(stores, foods):
    offer_map = build_offer_map(stores, foods, DATE)
    shoprite = offer_map["shoprite"]
    offer = resolve_offer(shoprite, "chicken", foods)
    assert offer["kind"] == "sale"
    assert offer["price"] == 2.99
    assert offer["perLb"] is True


def test_no_live_offer_falls_back_to_estimate(stores, foods):
    # Trader Joe's has no chicken offer → falls back to foods.json typicalPrice
    offer_map = build_offer_map(stores, foods, DATE)
    tj = offer_map["traderjoes"]
    offer = resolve_offer(tj, "chicken", foods)
    assert offer["kind"] == "est"


def test_portion_cost_per_lb(foods):
    offer = {"price": 2.99, "grams": 453.6, "perLb": True, "kind": "sale"}
    cost = portion_cost("chicken", offer, foods)
    # chicken default portion = 113g
    assert abs(cost - 113 / 453.6 * 2.99) < 0.01


def test_item_cost_rounds_up_packages(foods):
    offer = {"price": 1.79, "grams": 454.0, "perLb": False, "kind": "sale"}
    # Need 300g pasta → 1 package (454g covers it)
    cost = item_cost("pasta", 300.0, offer)
    assert abs(cost - 1.79) < 0.01


def test_item_cost_per_lb_rounds_up(foods):
    offer = {"price": 2.99, "grams": 453.6, "perLb": True, "kind": "sale"}
    # Need 793.8g chicken → ceil(793.8/453.6 - 0.06) = ceil(1.69) = 2 lb
    cost = item_cost("chicken", 793.8, offer)
    assert abs(cost - 2 * 2.99) < 0.01


def test_zero_price_returns_zero(foods):
    offer = {"price": 0, "grams": 453.6, "perLb": False, "kind": "est"}
    assert item_cost("chicken", 500.0, offer) == 0.0
