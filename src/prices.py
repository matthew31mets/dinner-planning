import math

# Default grams per adult portion by food id. Ports per() from ui.js:32.
PORTION_GRAMS: dict = {
    "lentil": 48, "pasta": 57, "egg": 100,
    "bean": 125, "chickpea": 125, "kidney": 125, "wbean": 125, "legs": 150,
    "mozz": 57, "cheddar": 57, "swiss": 57, "parm": 28, "feta": 40, "goat": 28,
}
DEFAULT_PORTION_GRAMS = 113

# Foods purchased by the can using drained weight. Ports CAN from eng.js:63.
CAN_FOODS = {
    "bean", "chickpea", "kidney", "wbean", "ctom", "tsoup", "tjuice",
    "wchestnut", "clam",
}

# Foods excluded from per-piece pricing even if they have gramsEach. Ports PIECE exclusion from eng.js:65.
_PIECE_EXCLUDED = {
    "stirfry", "mixveg", "cornbread", "celery", "lettuce",
    "carrot", "scallion", "garlic", "cherrytom", "leek",
}


def _is_piece(food_id: str, food: dict) -> bool:
    """True if the food is bought by the piece when sold by weight. Ports PIECE() from eng.js:65."""
    if food_id in _PIECE_EXCLUDED:
        return False
    grams_each = food.get("gramsEach")
    if not grams_each:
        return False
    return food_id == "tofu" or food.get("aisle", "") in ("v", "s")


def _is_live(offer: dict, date: str) -> bool:
    """True if offer has not expired. Ports live() from base.v6.html:255."""
    if offer.get("validTo") and offer["validTo"] < date:
        return False
    if offer.get("recheckAfter") and offer["recheckAfter"] < date:
        return False
    return True


def _offer_rank(offer: dict) -> int:
    """Lower is better. sale=0, shelf=1, area=2, est=3."""
    return {"sale": 0, "shelf": 1, "area": 2, "est": 3}.get(offer.get("kind", "est"), 3)


def build_offer_map(stores: list, foods: dict, date: str) -> dict:
    """Build {store_id → store_map} from prices.json stores list.

    Each store_map has keys: id, name, where, miles, offers, estimates.
    Ports live()/offer() logic from base.v6.html:255-256.
    """
    estimates: dict = {}
    for food_id, food in foods.items():
        tp = food.get("typicalPrice")
        if tp:
            estimates[food_id] = {
                "price": tp["price"],
                "grams": 453.6 if tp.get("perLb") else tp.get("grams", 453.6),
                "perLb": bool(tp.get("perLb")),
                "kind": "est",
                "validFrom": None,
                "validTo": None,
                "recheckAfter": None,
            }

    result: dict = {}
    for store in stores:
        live_offers: dict = {}
        for offer in store.get("offers", []):
            food_id = offer["food"]
            if not _is_live(offer, date):
                continue
            prev = live_offers.get(food_id)
            if prev is None or _offer_rank(offer) < _offer_rank(prev):
                live_offers[food_id] = offer

        result[store["id"]] = {
            "id": store["id"],
            "name": store["name"],
            "where": store.get("where", ""),
            "miles": store.get("miles", 0),
            "offers": live_offers,
            "estimates": estimates,
        }
    return result


def resolve_offer(store_map: dict, food_id: str, foods: dict) -> dict:
    """Return the best available offer for a food at a store.

    Falls back to estimate, then a zero-price sentinel. Ports offer() from base.v6.html:256.
    """
    live = store_map.get("offers", {}).get(food_id)
    if live is not None:
        return live
    est = store_map.get("estimates", {}).get(food_id)
    if est is not None:
        return est
    return {"price": 0, "grams": 453.6, "perLb": False, "kind": "est"}


def portion_cost(food_id: str, offer: dict, foods: dict) -> float:
    """Cost per adult portion. Ports per() from ui.js:32."""
    portion = PORTION_GRAMS.get(food_id, DEFAULT_PORTION_GRAMS)
    if offer.get("perLb"):
        return portion / 453.6 * offer["price"]
    pkg = offer.get("grams", 453.6) or 453.6
    return portion / pkg * offer["price"]


def item_cost(food_id: str, grams_needed: float, offer: dict, foods: dict = None) -> float:
    """Cost to buy enough of a food to satisfy grams_needed.

    Ports due()/got() from eng.js:69-73.
    """
    if not offer or offer.get("price", 0) == 0:
        return 0.0

    food = foods.get(food_id, {}) if foods else {}

    if offer.get("perLb"):
        # Produce/starches sold by the piece: round up to whole items. Ports PIECE() from eng.js:65.
        if food.get("aisle") != "p" and _is_piece(food_id, food):
            grams_each = food["gramsEach"]
            n = max(1, math.ceil(grams_needed / grams_each - 0.1))
            return n * grams_each / 453.6 * offer["price"]
        # Everything else: round up to whole lbs
        lbs = math.ceil(grams_needed / 453.6 - 0.06)
        return max(1, lbs) * offer["price"]

    pkg = offer.get("grams", 453.6) or 453.6

    if food_id in CAN_FOODS:
        n = math.ceil(grams_needed / pkg - 0.1)
        return max(1, n) * offer["price"]

    n = math.ceil(grams_needed / pkg - 0.06)
    return max(1, n) * offer["price"]
