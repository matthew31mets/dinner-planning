"""
Merge freshly fetched per-store prices with the saved baseline.

Base: data/prices.json store list (all stores, all foods)
Fresh: runs/<date>/prices/<store_id>.json (written by circular-reader subagents)

For each store that has a fresh file:
  - Fresh offers for a food_id REPLACE base offers for the same food_id.
  - Base offers for food_ids not in the fresh file are kept.
  - Stores with no fresh file are returned unchanged.

This lets circular reading be incremental: only re-fetch what changed.
"""

import json
from pathlib import Path


def merge_prices(base_stores: list, fresh_dir: Path) -> list:
    """Return a new list of stores with fresh offers prepended before base offers.

    build_offer_map picks the best *live* offer per food_id, so:
    - A live fresh sale beats a live base shelf price (sale rank 0 < shelf rank 1).
    - An expired fresh offer is ignored; build_offer_map falls through to the base offer.

    Prepending (rather than replacing) ensures expired fresh prices never block
    a still-valid saved price.
    """
    result = []
    for store in base_stores:
        fresh_file = fresh_dir / f"{store['id']}.json"
        if not fresh_file.exists():
            result.append(store)
            continue

        with open(fresh_file) as f:
            fresh_data = json.load(f)

        fresh_offers = fresh_data.get("offers", [])
        result.append({**store, "offers": fresh_offers + store.get("offers", [])})

    return result
