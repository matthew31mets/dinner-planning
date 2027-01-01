import json
import pytest
from pathlib import Path
from src.merge_prices import merge_prices


def _write_fresh(tmp_path, store_id, offers):
    fresh_dir = tmp_path / "prices"
    fresh_dir.mkdir(parents=True, exist_ok=True)
    with open(fresh_dir / f"{store_id}.json", "w") as f:
        json.dump({"store_id": store_id, "offers": offers}, f)
    return fresh_dir


def test_fresh_prepends_before_base_for_same_food(tmp_path):
    base = [{"id": "a", "name": "A", "offers": [{"food": "chicken", "price": 3.99}]}]
    fresh_dir = _write_fresh(tmp_path, "a", [{"food": "chicken", "price": 2.49}])
    merged = merge_prices(base, fresh_dir)
    # Both offers kept; fresh comes first so build_offer_map picks it when live.
    assert len(merged[0]["offers"]) == 2
    assert merged[0]["offers"][0]["price"] == 2.49
    assert merged[0]["offers"][1]["price"] == 3.99


def test_base_food_kept_if_not_in_fresh(tmp_path):
    base = [{"id": "a", "name": "A", "offers": [
        {"food": "chicken", "price": 3.99},
        {"food": "salmon", "price": 7.99},
    ]}]
    fresh_dir = _write_fresh(tmp_path, "a", [{"food": "chicken", "price": 2.49}])
    merged = merge_prices(base, fresh_dir)
    # Fresh chicken first, then base chicken and salmon.
    assert any(o["food"] == "salmon" and o["price"] == 7.99 for o in merged[0]["offers"])
    assert merged[0]["offers"][0] == {"food": "chicken", "price": 2.49}  # fresh first


def test_store_without_fresh_file_unchanged(tmp_path):
    base = [{"id": "a", "name": "A", "offers": [{"food": "chicken", "price": 3.99}]}]
    fresh_dir = tmp_path / "prices"
    fresh_dir.mkdir()
    merged = merge_prices(base, fresh_dir)
    assert merged[0]["offers"][0]["price"] == 3.99


def test_empty_fresh_offers_keeps_base(tmp_path):
    base = [{"id": "a", "name": "A", "offers": [{"food": "chicken", "price": 3.99}]}]
    fresh_dir = _write_fresh(tmp_path, "a", [])
    merged = merge_prices(base, fresh_dir)
    assert merged[0]["offers"][0]["price"] == 3.99


def test_multiple_stores_independent(tmp_path):
    base = [
        {"id": "a", "name": "A", "offers": [{"food": "chicken", "price": 3.99}]},
        {"id": "b", "name": "B", "offers": [{"food": "chicken", "price": 4.99}]},
    ]
    fresh_dir = _write_fresh(tmp_path, "a", [{"food": "chicken", "price": 2.49}])
    merged = merge_prices(base, fresh_dir)
    a = next(s for s in merged if s["id"] == "a")
    b = next(s for s in merged if s["id"] == "b")
    assert a["offers"][0]["price"] == 2.49
    assert b["offers"][0]["price"] == 4.99


def test_does_not_mutate_base(tmp_path):
    base = [{"id": "a", "name": "A", "offers": [{"food": "chicken", "price": 3.99}]}]
    fresh_dir = _write_fresh(tmp_path, "a", [{"food": "chicken", "price": 2.49}])
    merge_prices(base, fresh_dir)
    assert base[0]["offers"][0]["price"] == 3.99


def test_fresh_adds_new_food(tmp_path):
    base = [{"id": "a", "name": "A", "offers": [{"food": "chicken", "price": 3.99}]}]
    fresh_dir = _write_fresh(tmp_path, "a", [{"food": "salmon", "price": 6.99}])
    merged = merge_prices(base, fresh_dir)
    foods = {o["food"] for o in merged[0]["offers"]}
    assert "chicken" in foods
    assert "salmon" in foods


def test_expired_fresh_does_not_block_base(tmp_path):
    """build_offer_map picks best live offer; expired fresh must not shadow valid base."""
    from src.prices import build_offer_map
    base_store = {
        "id": "a", "name": "A", "where": "", "miles": 0,
        "offers": [{"food": "chicken", "price": 3.99, "grams": 453.6, "perLb": True,
                    "kind": "shelf", "validFrom": None, "validTo": None,
                    "recheckAfter": "2027-01-12"}],
    }
    fresh_dir = _write_fresh(tmp_path, "a", [
        {"food": "chicken", "price": 1.99, "grams": 453.6, "perLb": True,
         "kind": "sale", "validFrom": "2024-12-01", "validTo": "2024-12-07",
         "recheckAfter": None}
    ])
    merged = merge_prices([base_store], fresh_dir)
    offer_map = build_offer_map(merged, {}, "2026-12-31")
    offer = offer_map["a"]["offers"].get("chicken")
    # Expired fresh price must not win; valid base shelf should be returned.
    assert offer is not None
    assert offer["price"] == 3.99
