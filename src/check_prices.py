"""
Validate saved prices for a planning run.

Checks expiry, recheck dates, and protein coverage per store.
Ports no prototype logic — this is a new validation layer.
"""

PROTEIN_FOODS = {
    "chicken", "thigh", "legs", "turkey", "turkcut",
    "beef", "steak", "beeftend", "chuck", "pork", "porktend", "gpork",
    "salmon", "cod", "tunast", "shrimp", "scallop", "kielbasa", "clam",
}
MIN_PROTEIN_PRICES = 3


def check_prices(stores: list, date: str) -> dict:
    """Validate prices for each store against the planning date.

    Returns a report dict with per-store counts and a top-level warnings list.
    Expired: validTo < date — not used by build_offer_map.
    Recheck: recheckAfter < date — also not used; falls back to estimate.
    """
    store_reports = []
    warnings = []

    for store in stores:
        expired = []
        recheck = []
        live = []

        for offer in store.get("offers", []):
            if offer.get("validTo") and offer["validTo"] < date:
                expired.append(offer["food"])
            elif offer.get("recheckAfter") and offer["recheckAfter"] < date:
                recheck.append(offer["food"])
            else:
                live.append(offer)

        protein_live = [o for o in live if o["food"] in PROTEIN_FOODS]
        store_warnings = []

        if len(protein_live) < MIN_PROTEIN_PRICES:
            msg = (
                f"{store['name']}: {len(protein_live)} protein price(s) "
                f"(need {MIN_PROTEIN_PRICES})"
            )
            store_warnings.append(msg)
            warnings.append(msg)

        if recheck:
            msg = f"{store['name']}: {len(recheck)} price(s) past recheck date"
            store_warnings.append(msg)

        store_reports.append({
            "store_id": store["id"],
            "store_name": store["name"],
            "live": len(live),
            "expired": len(expired),
            "recheck_needed": len(recheck),
            "protein_live": len(protein_live),
            "warnings": store_warnings,
        })

    return {
        "date": date,
        "stores": store_reports,
        "warnings": warnings,
    }
