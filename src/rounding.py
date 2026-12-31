RAW_FOODS = {
    "salmon", "cod", "tunast", "shrimp", "scallop",
    "chicken", "thigh", "legs", "turkey", "turkcut",
    "beef", "steak", "beeftend", "chuck", "pork", "porktend", "gpork",
}

SPOON_SIZES = [0.125, 0.25, 0.5, 1.0, 2.0]
CUP_SIZES = [0.25, 1 / 3, 0.5, 2 / 3, 0.75, 1.0]


def _nearest(q: float, options: list) -> float:
    """Return the option closest to q. Ports near() from eng.js:30."""
    return min(options, key=lambda x: abs(x - q))


def _step_up(q: float, step: float) -> float:
    """Round q up to the nearest multiple of step. Ports stp() from eng.js:30."""
    return max(step, round(q / step + 1e-6) * step)


def round_ingredient(
    ingredient: dict,
    scale: float,
    household_factor: float,
    food_aisle: str,
    food_id: str = "",
) -> dict:
    """Round a scaled ingredient to a whole, buyable amount.

    Ports whole(x, z, h) from eng.js:32-40.
    """
    qty = ingredient["qty"] * scale
    unit = ingredient["unit"]

    if not qty:
        return {"qty": 0, "unit": unit, "grams": 0.0}

    base = ingredient["grams"] / ingredient["qty"]  # grams per one original unit

    if unit in ("can", "pkg", "jar", "bag"):
        step = 1.0 if household_factor > 0.8 else household_factor
        c = _step_up(qty, step)
        return {"qty": c, "unit": unit, "grams": base * c}

    if unit == "ea":
        c = _step_up(qty, 1.0)
        return {"qty": c, "unit": unit, "grams": base * c}

    if unit in ("oz", "lb"):
        oz = qty * 16 if unit == "lb" else qty
        is_big = unit == "lb" or food_id in RAW_FOODS
        step = 8.0 if (is_big and household_factor == 1.0) else 4.0 if is_big else 1.0
        rounded_oz = _step_up(oz, step)
        base_per_oz = base / 16 if unit == "lb" else base
        return {"qty": rounded_oz, "unit": "oz", "grams": base_per_oz * rounded_oz}

    # Volume: C, T, t — work in teaspoons
    orig_tsp_per_unit = 48.0 if ingredient["unit"] == "C" else 3.0 if ingredient["unit"] == "T" else 1.0
    t = qty * (48.0 if unit == "C" else 3.0 if unit == "T" else 1.0)

    if unit == "C" or t >= 11:
        k = t / 48.0
        if k < 0.92:
            k = _nearest(k, CUP_SIZES)
        elif food_aisle == "v":
            k = _step_up(k, 1.0)
        else:
            k = _step_up(k, 0.5)
        t = k * 48.0
        return {"qty": k, "unit": "C", "grams": base * t / orig_tsp_per_unit}

    elif t >= 2.5:
        c = _step_up(t / 3.0, 1.0)
        t = c * 3.0
        return {"qty": c, "unit": "T", "grams": base * t / orig_tsp_per_unit}

    else:
        c = _nearest(t, SPOON_SIZES)
        return {"qty": c, "unit": "t", "grams": base * c / orig_tsp_per_unit}
