"""
Run the full dinner-planning pipeline on saved prices.

Writes to runs/<date>/: price_check.json, comparison.json, plan.md, plan.html

Usage:
    python src/write_plan.py [--date DATE] [--limit CAL] [--unit us|metric]
"""
import argparse
import json
import math
from datetime import date as _today_date
from pathlib import Path

from src.loader import load_foods, load_recipes, load_prices
from src.prices import build_offer_map, resolve_offer, item_cost
from src.calories import cook_recipe
from src.cart import build_cart, BASIC
from src.compare import rank_stores, is_solid
from src.filters import is_meatless
from src.check_prices import check_prices
from src.merge_prices import merge_prices


# Foods excluded from piece-count pricing (mirrors prices.py).
_PIECE_EXCLUDED = {
    "stirfry", "mixveg", "cornbread", "celery", "lettuce",
    "carrot", "scallion", "garlic", "cherrytom", "leek",
}


def _load_household(path: str) -> dict:
    with open(path) as f:
        return json.load(f)


def _apply_args(household: dict, args) -> dict:
    h = dict(household)
    if args.limit:
        h["calLimit"] = args.limit
    if args.unit:
        h["unit"] = args.unit
    return h


def _buy_qty_str(food_id: str, grams: float, offer: dict, foods: dict) -> str:
    """Human-readable whole-unit quantity for a shopping list line."""
    food = foods.get(food_id, {})

    if offer.get("perLb"):
        ge = food.get("gramsEach")
        is_piece = (
            ge
            and food_id != "tofu"
            and food.get("aisle", "") in ("v", "s")
            and food_id not in _PIECE_EXCLUDED
        )
        if is_piece:
            n = max(1, math.ceil(grams / ge - 0.1))
            return f"{n} pc"
        lbs = max(1, math.ceil(grams / 453.6 - 0.06))
        return f"{lbs} lb"

    pkg = offer.get("grams", 453.6) or 453.6
    from src.cart import BASIC as _BASIC  # avoid circular at module level
    n = max(1, math.ceil(grams / pkg - 0.06))
    lb_eq = pkg / 453.6
    if abs(lb_eq - round(lb_eq)) < 0.05:
        pkg_label = f"{round(lb_eq)} lb"
    elif pkg >= 453.6:
        pkg_label = f"{pkg / 453.6:.1f} lb"
    else:
        oz = pkg / 28.35
        pkg_label = f"{oz:.0f} oz"
    return pkg_label if n == 1 else f"{n} × {pkg_label}"


def _build_cart_lines(store_map: dict, week: list, cooked: dict, foods: dict) -> list:
    """Cart lines with cost and quantity string, excluding BASIC pantry items."""
    cart = build_cart(week, cooked, foods)
    result = []
    for line in cart:
        if line["food_id"] in BASIC:
            continue
        offer = resolve_offer(store_map, line["food_id"], foods)
        cost = item_cost(line["food_id"], line["grams"], offer, foods)
        result.append({
            "food_id": line["food_id"],
            "key": line["key"],
            "name": line["name"],
            "grams": line["grams"],
            "qty_str": _buy_qty_str(line["food_id"], line["grams"], offer, foods),
            "cost": round(cost, 2),
            "kind": offer.get("kind", "est"),
            "recipes": [u["recipe"]["title"] for u in line["uses"]],
        })
    return result


def _week_rows(week: list, cooked: dict, foods: dict) -> list:
    rows = []
    for i, r in enumerate(week, 1):
        cook = cooked.get(r["title"])
        rows.append({
            "day": i,
            "title": r["title"],
            "cuisine": r.get("cuisine", ""),
            "meatless": is_meatless(r, foods),
            "cal_per_adult": round(cook["kcal"]) if cook else None,
        })
    return rows


def _run_pipeline(date: str, household: dict, foods: dict, recipes: list, stores: list):
    pc = check_prices(stores, date)
    offer_maps = build_offer_map(stores, foods, date)
    summaries = rank_stores(list(offer_maps.values()), recipes, foods, household, [])

    ranked = []
    for s in summaries:
        store_map = s["store"]
        week = s["week"]
        cooked = {r["title"]: cook_recipe(r, foods, household) for r in week}
        ranked.append({
            "store_id": store_map["id"],
            "store_name": store_map["name"],
            "where": store_map.get("where", ""),
            "total": round(s["total"], 2),
            "real_total": round(s["real_total"], 2),
            "real_fraction": round(s["real_fraction"], 3),
            "is_solid": is_solid(s, foods),
            "week": _week_rows(week, cooked, foods),
            "cart": _build_cart_lines(store_map, week, cooked, foods),
        })

    return {"date": date, "household": household, "ranked": ranked}, pc


# ── Markdown ────────────────────────────────────────────────────────────────

def _fmt_pct(fraction: float) -> str:
    return f"{round((1 - fraction) * 100)}%"


def _build_md(comparison: dict, pc: dict) -> str:
    h = comparison["household"]
    date = comparison["date"]
    best = comparison["ranked"][0]

    lines = [
        f"# Dinner Plan — {date}",
        "",
        f"**Household:** {h['adults']} adults · {h['kids']} kids · "
        f"{h['days']} dinners · ≤{h['calLimit']} cal/adult",
        "",
        f"## Recommended: {best['store_name']} — ${best['total']:.2f}",
        f"{'solid · ' if best['is_solid'] else ''}{_fmt_pct(best['real_fraction'])} estimated",
        "",
        "### This week's dinners",
        "",
        "| Day | Dinner | Cuisine | Cal/adult |",
        "|-----|--------|---------|-----------|",
    ]
    for r in best["week"]:
        veg = " *(meatless)*" if r["meatless"] else ""
        cal = str(r["cal_per_adult"]) if r["cal_per_adult"] else "—"
        lines.append(f"| {r['day']} | {r['title']}{veg} | {r['cuisine']} | {cal} |")

    lines += [
        "",
        f"### Shopping list at {best['store_name']}",
        "",
        "| Item | Amount | Cost | Kind | Recipes |",
        "|------|--------|------|------|---------|",
    ]
    for c in best["cart"]:
        recipes_str = ", ".join(c["recipes"])
        lines.append(
            f"| {c['name']} | {c['qty_str']} | ${c['cost']:.2f} | {c['kind']} | {recipes_str} |"
        )
    lines += [
        f"| **Total** | | **${best['total']:.2f}** | | |",
        "",
        "## All stores",
        "",
        "| Rank | Store | Total | Est% | Solid |",
        "|------|-------|-------|------|-------|",
    ]
    for i, s in enumerate(comparison["ranked"], 1):
        solid = "✓" if s["is_solid"] else ""
        lines.append(
            f"| {i} | {s['store_name']} | ${s['total']:.2f} | "
            f"{_fmt_pct(s['real_fraction'])} | {solid} |"
        )

    all_warnings = pc["warnings"] + [
        w for sr in pc["stores"] for w in sr["warnings"] if w not in pc["warnings"]
    ]
    if all_warnings:
        lines += ["", "## Notes", ""]
        for w in all_warnings:
            lines.append(f"- {w}")

    return "\n".join(lines) + "\n"


# ── HTML ─────────────────────────────────────────────────────────────────────

_CSS = """
body{font-family:system-ui,sans-serif;max-width:900px;margin:2rem auto;padding:0 1rem;color:#222}
h1{font-size:1.4rem;margin-bottom:.25rem}
h2{font-size:1.1rem;margin-top:2rem;border-bottom:1px solid #ddd;padding-bottom:.25rem}
h3{font-size:1rem;margin-top:1.5rem}
table{border-collapse:collapse;width:100%;font-size:.9rem}
th,td{text-align:left;padding:.35rem .6rem;border-bottom:1px solid #eee}
th{background:#f5f5f5;font-weight:600}
.tag{font-size:.75rem;padding:.1rem .4rem;border-radius:3px;background:#eef;color:#446}
.warn{color:#a00;font-size:.85rem}
.sub{color:#666;font-size:.85rem}
"""


def _html_table(headers: list, rows: list) -> str:
    head = "".join(f"<th>{h}</th>" for h in headers)
    body = "".join(
        "<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>"
        for row in rows
    )
    return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"


def _build_html(comparison: dict, pc: dict) -> str:
    h = comparison["household"]
    date = comparison["date"]
    best = comparison["ranked"][0]

    dinner_rows = []
    for r in best["week"]:
        veg = ' <span class="tag">meatless</span>' if r["meatless"] else ""
        cal = str(r["cal_per_adult"]) if r["cal_per_adult"] else "—"
        dinner_rows.append([str(r["day"]), r["title"] + veg, r["cuisine"], cal])

    cart_rows = []
    for c in best["cart"]:
        recipes_str = ", ".join(f"<span class='sub'>{rc}</span>" for rc in c["recipes"])
        cart_rows.append([
            c["name"], c["qty_str"],
            f"${c['cost']:.2f}",
            f'<span class="tag">{c["kind"]}</span>',
            recipes_str,
        ])
    cart_rows.append(["<strong>Total</strong>", "", f"<strong>${best['total']:.2f}</strong>", "", ""])

    store_rows = []
    for i, s in enumerate(comparison["ranked"], 1):
        solid = "✓" if s["is_solid"] else ""
        store_rows.append([
            str(i), s["store_name"], f"${s['total']:.2f}",
            _fmt_pct(s["real_fraction"]), solid,
        ])

    all_warnings = pc["warnings"] + [
        w for sr in pc["stores"] for w in sr["warnings"] if w not in pc["warnings"]
    ]
    warn_html = ""
    if all_warnings:
        items = "".join(f'<li class="warn">{w}</li>' for w in all_warnings)
        warn_html = f"<h2>Notes</h2><ul>{items}</ul>"

    est_pct = _fmt_pct(best["real_fraction"])
    solid_note = "solid · " if best["is_solid"] else ""

    return f"""<!doctype html>
<html lang="en">
<head><meta charset="utf-8">
<title>Dinner Plan {date}</title>
<style>{_CSS}</style>
</head>
<body>
<h1>Dinner Plan &mdash; {date}</h1>
<p class="sub">{h['adults']} adults &middot; {h['kids']} kids &middot;
{h['days']} dinners &middot; &le;{h['calLimit']}&thinsp;cal/adult</p>

<h2>Recommended: {best['store_name']} &mdash; ${best['total']:.2f}</h2>
<p class="sub">{solid_note}{est_pct} estimated</p>

<h3>This week&rsquo;s dinners</h3>
{_html_table(["Day", "Dinner", "Cuisine", "Cal/adult"], dinner_rows)}

<h3>Shopping list at {best['store_name']}</h3>
{_html_table(["Item", "Amount", "Cost", "Kind", "Recipes"], cart_rows)}

<h2>All stores</h2>
{_html_table(["Rank", "Store", "Total", "Est%", "Solid"], store_rows)}

{warn_html}
</body>
</html>
"""


# ── Entry point ──────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Plan a week of dinners from saved prices.")
    parser.add_argument("--date", default=str(_today_date.today()),
                        help="Planning date (YYYY-MM-DD), default today")
    parser.add_argument("--limit", type=int, help="Calorie limit per adult (overrides household.json)")
    parser.add_argument("--unit", choices=["us", "metric"], help="Unit system")
    args = parser.parse_args()

    household = _apply_args(_load_household("data/household.json"), args)
    foods = load_foods("data/foods.json")
    recipes = load_recipes("data/recipes.json")
    base_stores = load_prices("data/prices.json")
    fresh_dir = Path("runs") / args.date / "prices"
    stores = merge_prices(base_stores, fresh_dir) if fresh_dir.exists() else base_stores

    out_dir = Path("runs") / args.date
    out_dir.mkdir(parents=True, exist_ok=True)

    comparison, pc = _run_pipeline(args.date, household, foods, recipes, stores)

    with open(out_dir / "price_check.json", "w") as f:
        json.dump(pc, f, indent=2)
    with open(out_dir / "comparison.json", "w") as f:
        json.dump(comparison, f, indent=2)
    with open(out_dir / "plan.md", "w", encoding="utf-8") as f:
        f.write(_build_md(comparison, pc))
    with open(out_dir / "plan.html", "w", encoding="utf-8") as f:
        f.write(_build_html(comparison, pc))

    best = comparison["ranked"][0]
    print(f"Best store: {best['store_name']} — ${best['total']:.2f} "
          f"({'solid' if best['is_solid'] else 'thin coverage'})")
    print(f"Estimated share: {_fmt_pct(best['real_fraction'])}")
    for r in best["week"]:
        veg = " [meatless]" if r["meatless"] else ""
        print(f"  {r['day']}. {r['title']}{veg} — {r['cal_per_adult']} cal")
    if pc["warnings"]:
        print("Warnings:")
        for w in pc["warnings"]:
            print(f"  ! {w}")
    print(f"Plan saved to {out_dir}/")


if __name__ == "__main__":
    main()
