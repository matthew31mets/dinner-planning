from src.check_prices import check_prices, MIN_PROTEIN_PRICES


def _store(id_, offers):
    return {"id": id_, "name": id_.title(), "offers": offers}


def _offer(food, kind="sale", valid_to=None, recheck_after=None):
    return {
        "food": food,
        "price": 3.99,
        "grams": 453.6,
        "perLb": True,
        "kind": kind,
        "validFrom": None,
        "validTo": valid_to,
        "recheckAfter": recheck_after,
    }


def test_expired_offer_not_counted_as_live():
    store = _store("a", [_offer("chicken", valid_to="2026-12-30")])
    report = check_prices([store], "2026-12-31")
    assert report["stores"][0]["live"] == 0
    assert report["stores"][0]["expired"] == 1


def test_valid_offer_counted_as_live():
    store = _store("a", [_offer("chicken", valid_to="2027-01-05")])
    report = check_prices([store], "2026-12-31")
    assert report["stores"][0]["live"] == 1
    assert report["stores"][0]["expired"] == 0


def test_recheck_past_flagged():
    store = _store("a", [_offer("chicken", recheck_after="2026-12-25")])
    report = check_prices([store], "2026-12-31")
    assert report["stores"][0]["recheck_needed"] == 1
    assert report["stores"][0]["live"] == 0


def test_thin_protein_coverage_warns():
    store = _store("a", [_offer("chicken"), _offer("salmon")])
    report = check_prices([store], "2026-12-31")
    assert len(report["stores"][0]["warnings"]) > 0
    assert any("protein" in w for w in report["stores"][0]["warnings"])
    assert len(report["warnings"]) > 0


def test_sufficient_protein_coverage_no_warn():
    proteins = ["chicken", "salmon", "beef", "pork", "shrimp"]
    store = _store("a", [_offer(p) for p in proteins])
    report = check_prices([store], "2026-12-31")
    assert not any("protein" in w for w in report["stores"][0]["warnings"])


def test_non_protein_not_counted_as_protein():
    store = _store("a", [_offer("pasta"), _offer("potato"), _offer("pasta")])
    report = check_prices([store], "2026-12-31")
    assert report["stores"][0]["protein_live"] == 0
    assert len(report["warnings"]) > 0


def test_multiple_stores_independent():
    good = _store("good", [_offer(p) for p in ["chicken", "salmon", "beef"]])
    thin = _store("thin", [_offer("chicken")])
    report = check_prices([good, thin], "2026-12-31")
    good_r = next(s for s in report["stores"] if s["store_id"] == "good")
    thin_r = next(s for s in report["stores"] if s["store_id"] == "thin")
    assert not any("protein" in w for w in good_r["warnings"])
    assert any("protein" in w for w in thin_r["warnings"])
    assert len(report["warnings"]) == 1


def test_full_saved_prices_on_dec31(stores):
    report = check_prices(stores, "2026-12-31")
    assert report["date"] == "2026-12-31"
    assert len(report["stores"]) == 8
    store_ids = {s["store_id"] for s in report["stores"]}
    assert "aldi" in store_ids
    assert "shoprite" in store_ids
