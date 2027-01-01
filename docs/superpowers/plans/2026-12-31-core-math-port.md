# Core Math Port — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Set up the dinner-planner repo, move starter data into place, and port the core calculation logic from JavaScript (prototype) to Python scripts with tests that reproduce the 8 known store totals from the handoff document.

**Architecture:** 7 focused Python modules in `src/` (loader, rounding, calories, filters, prices, cart, plan_dinners) plus compare, each ported directly from `eng.js` and `ui.js`. Each module has a matching test file. No web reading, no Claude skills, no UI in this phase. The integration test at the end is the acceptance gate: all 8 store totals must match.

**Tech Stack:** Python 3.11+, pytest, standard library only

---

## File Structure

```
dinner-planner/
  CLAUDE.md
  .claude/
    skills/           (empty for now)
    agents/           (empty for now)
  src/
    __init__.py
    loader.py         Load foods.json, recipes.json, prices.json into dicts
    rounding.py       Port whole() from eng.js:32-40
    calories.py       Port nutri() / cook() from eng.js:8, ui.js:15-21
    filters.py        Port no(), noItem(), meatless() from eng.js:53-58
    prices.py         Port live(), offer(), pay()/due() from base.v6.html:255-257, eng.js:69-73
    cart.py           Port lines(), need(), cost() from ui.js:56-69
    plan_dinners.py   Port week(), pickNext(), extra() from ui.js:78-86
    compare.py        Port sumUp(), solid(), ranked() from ui.js:87-92
  data/
    foods.json
    recipes.json
    prices.json
    source-candidates.json
    household.json
  runs/
    .gitkeep
  tests/
    __init__.py
    conftest.py
    test_loader.py
    test_rounding.py
    test_calories.py
    test_filters.py
    test_prices.py
    test_cart.py
    test_plan_dinners.py
    test_compare.py
    test_integration.py
  docs/
    superpowers/
      plans/
        2026-12-31-core-math-port.md
```

**Dependency order** (each module only imports from modules above it):
`loader → rounding → calories → filters → prices → cart → plan_dinners → compare`

---

## Task 1: Git init, folder structure, CLAUDE.md

**Files:**
- Create: `CLAUDE.md`
- Create: `src/__init__.py`
- Create: `tests/__init__.py`
- Create: `runs/.gitkeep`

- [ ] **Step 1: Create folder structure and init git**

```bash
mkdir -p .claude/skills .claude/agents src tests runs data
touch src/__init__.py tests/__init__.py runs/.gitkeep
git init
```

Expected: `Initialized empty Git repository`

- [ ] **Step 2: Write CLAUDE.md from Section 3 of handoff doc**

Write `CLAUDE.md`:

```markdown
# Dinner Planner

## Rules

### Recipes
- Every recipe cites a real page that was actually opened, with its star rating and vote count.
- Every change from the source is listed on the recipe.
- No recipe is written from general knowledge.
- Every recipe has a cuisine tag. Keep a healthy share vegetarian.
- Matthew does not write or upload recipes himself.

### Calories
- Calories come from ingredient weights and USDA values, never the recipe author's numbers.
- Every dinner shown fits the calorie limit entered, and the list changes when the limit changes.
- Calories are added up again after amounts are rounded.
- Anything not counted is named on the recipe.

### Amounts and cart
- Whole, buyable amounts only. Never show partial packages.
- The cart names the exact product (penne or spaghetti, never "pasta").
- Each cart line shows how much every recipe uses it.
- This works for any recipe added later with no manual setup.

### Prices and stores
- Use the closest open location of each chain.
- Never invent a price. Label every price: sale, regular, or estimate.
- Each store gets its own best week built on its own sales. Then compare totals.
- Best-value protein = lowest cost per portion.

### Using it
- Offer both US and metric units.
- Avoid long waits.

## Commands
- `/plan-week` — plan a week of dinners from saved prices
- `/grow-recipes` — add recipes in batches

## Conventions
- Scripts go in `src/`. Each has one clear job.
- Tests go in `tests/`. Every script has tests.
- Data goes in `data/`. Never commit a USDA API key.
- Runs go in `runs/<date>/`. One folder per planned week.
- Scripts receive only what they need. No globals.
- Reproduce the reference numbers in the handoff doc before changing anything.
```

- [ ] **Step 3: Commit**

```bash
git add CLAUDE.md .claude src/__init__.py tests/__init__.py runs/.gitkeep
git commit -m "chore: initial repo structure and CLAUDE.md"
```

Expected: 1 commit, no errors.

---

## Task 2: Copy and organize starter data

**Files:**
- Create: `data/foods.json`, `data/recipes.json`, `data/prices.json`, `data/source-candidates.json`
- Create: `data/household.json`

- [ ] **Step 1: Copy starter data files**

```bash
cp dinner-planner-starter/data/foods.json data/
cp dinner-planner-starter/data/recipes.json data/
cp dinner-planner-starter/data/prices.json data/
cp dinner-planner-starter/data/source-candidates.json data/
```

- [ ] **Step 2: Create data/household.json with defaults**

Write `data/household.json`:

```json
{
  "adults": 2,
  "kids": 2,
  "kidsPortionFactor": 0.5,
  "days": 5,
  "minVeg": 1,
  "calLimit": 550,
  "zip": "07090",
  "unit": "us",
  "diet": [],
  "avoid": ""
}
```

- [ ] **Step 3: Verify counts**

```bash
python3 -c "import json; d=json.load(open('data/foods.json')); print(len(d), 'foods')"
python3 -c "import json; d=json.load(open('data/recipes.json')); print(len(d), 'recipes')"
python3 -c "import json; d=json.load(open('data/prices.json')); print(len(d['stores']), 'stores')"
```

Expected: `129 foods`, `74 recipes`, `8 stores`

- [ ] **Step 4: Commit**

```bash
git add data/
git commit -m "chore: add starter data files"
```

---

## Task 3: src/loader.py + tests

**Files:**
- Create: `src/loader.py`
- Create: `tests/conftest.py`
- Create: `tests/test_loader.py`

- [ ] **Step 1: Write failing tests**

Write `tests/test_loader.py`:

```python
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
```

- [ ] **Step 2: Run to confirm failure**

```bash
pytest tests/test_loader.py -v
```

Expected: `ModuleNotFoundError: No module named 'src.loader'`

- [ ] **Step 3: Write loader.py**

Write `src/loader.py`:

```python
import json


def load_foods(path: str) -> dict[str, dict]:
    with open(path) as f:
        items = json.load(f)
    return {item["id"]: item for item in items}


def load_recipes(path: str) -> list[dict]:
    with open(path) as f:
        return json.load(f)


def load_prices(path: str) -> list[dict]:
    with open(path) as f:
        data = json.load(f)
    return data["stores"]
```

- [ ] **Step 4: Write conftest.py with shared fixtures**

Write `tests/conftest.py`:

```python
import pytest
from src.loader import load_foods, load_recipes, load_prices


@pytest.fixture(scope="session")
def foods():
    return load_foods("data/foods.json")


@pytest.fixture(scope="session")
def recipes():
    return load_recipes("data/recipes.json")


@pytest.fixture(scope="session")
def stores():
    return load_prices("data/prices.json")


@pytest.fixture
def default_household():
    return {
        "adults": 2,
        "kids": 2,
        "kidsPortionFactor": 0.5,
        "days": 5,
        "minVeg": 1,
        "calLimit": 550,
        "diet": [],
        "avoid": "",
    }
```

- [ ] **Step 5: Run tests**

```bash
pytest tests/test_loader.py -v
```

Expected: All 6 tests pass.

- [ ] **Step 6: Commit**

```bash
git add src/loader.py tests/conftest.py tests/test_loader.py
git commit -m "feat: add data loader with tests"
```

---

## Task 4: src/rounding.py + tests

Port `whole()` from `eng.js:32-40`. Rounds a single scaled ingredient to a whole, buyable amount.

**Key reference:** `eng.js` lines 30-40 — `near()`, `stp()`, `SPN=[.125,.25,.5,1,2]`, `CUPS=[.25,1/3,.5,2/3,.75,1]`, `whole(x, z, h)`.

**Files:**
- Create: `src/rounding.py`
- Create: `tests/test_rounding.py`

- [ ] **Step 1: Write failing tests**

Write `tests/test_rounding.py`:

```python
from src.rounding import round_ingredient


def test_lb_meat_rounds_to_half_pound():
    # 1.75 lb chicken, scale 1.0, h=1 → oz=28, big=True, step=8 → stp(28,8)=32oz
    r = round_ingredient({"qty": 1.75, "unit": "lb", "grams": 793.8}, 1.0, 1.0, "p", "chicken")
    assert r["unit"] == "oz"
    assert r["qty"] == 32


def test_lb_meat_smaller_scale():
    # 1.75 lb chicken, scale 0.5 → oz=14, step=8 → stp(14,8)=16oz=1lb
    r = round_ingredient({"qty": 1.75, "unit": "lb", "grams": 793.8}, 0.5, 1.0, "p", "chicken")
    assert r["unit"] == "oz"
    assert r["qty"] == 16


def test_cup_half():
    # 1C cream, scale 0.5 → 0.5C → near([.25,1/3,.5,2/3,.75,1], 0.5) = 0.5
    r = round_ingredient({"qty": 1.0, "unit": "C", "grams": 238.0}, 0.5, 1.0, "f", "cream")
    assert r["unit"] == "C"
    assert r["qty"] == 0.5


def test_teaspoon_rounds_to_standard():
    r = round_ingredient({"qty": 1.0, "unit": "t", "grams": 5.0}, 1.0, 1.0, "sp", "sp")
    assert r["unit"] == "t"
    assert r["qty"] == 1.0


def test_can_whole():
    r = round_ingredient({"qty": 1.0, "unit": "can", "grams": 400.0}, 1.0, 1.0, "s", "bean")
    assert r["unit"] == "can"
    assert r["qty"] == 1.0


def test_zero_scale():
    r = round_ingredient({"qty": 1.0, "unit": "t", "grams": 5.0}, 0.0, 1.0, "sp", "sp")
    assert r["qty"] == 0
    assert r["grams"] == 0


def test_tablespoon_converts_to_cup():
    # 12T at scale 1.0 → t=36, t<11? No: 36>=11 → cups mode: k=36/48=0.75 → near CUPS=0.75
    r = round_ingredient({"qty": 12.0, "unit": "T", "grams": 170.0}, 1.0, 1.0, "s", "flour")
    assert r["unit"] == "C"
    assert r["qty"] == 0.75


def test_grams_scale_with_rounded_oz():
    # 1.75lb chicken, scale=1.0 → 32oz. grams = (793.8/1.75lb) * (32oz/16oz_per_lb)
    r = round_ingredient({"qty": 1.75, "unit": "lb", "grams": 793.8}, 1.0, 1.0, "p", "chicken")
    base = 793.8 / (1.75 * 16)  # grams per oz
    expected_grams = base * 32
    assert abs(r["grams"] - expected_grams) < 0.5
```

- [ ] **Step 2: Run to confirm failure**

```bash
pytest tests/test_rounding.py -v
```

Expected: `ModuleNotFoundError: No module named 'src.rounding'`

- [ ] **Step 3: Write rounding.py**

Write `src/rounding.py`:

```python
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

    ingredient: {"qty": float, "unit": str, "grams": float}
    scale:            batch scale factor (z in JS)
    household_factor: 1.0 for normal households, <1 for very small ones (h in JS)
    food_aisle:       food's aisle code from foods.json (r in JS)
    food_id:          food id, used to identify raw/meat foods
    Returns {"qty": float, "unit": str, "grams": float}
    """
    qty = ingredient["qty"] * scale
    unit = ingredient["unit"]

    if not qty:
        return {"qty": 0, "unit": unit, "grams": 0.0}

    # grams per one original unit of measure
    base = ingredient["grams"] / ingredient["qty"]

    # --- Whole containers ---
    if unit in ("can", "pkg", "jar", "bag"):
        step = 1.0 if household_factor > 0.8 else household_factor
        c = _step_up(qty, step)
        return {"qty": c, "unit": unit, "grams": base * c}

    if unit == "ea":
        c = _step_up(qty, 1.0)
        return {"qty": c, "unit": unit, "grams": base * c}

    # --- Weight: oz or lb ---
    if unit in ("oz", "lb"):
        oz = qty * 16 if unit == "lb" else qty
        is_big = unit == "lb" or food_id in RAW_FOODS
        step = 8.0 if (is_big and household_factor == 1.0) else 4.0 if is_big else 1.0
        rounded_oz = _step_up(oz, step)
        # Reconstruct grams from rounded oz using the original grams-per-oz
        base_per_oz = base / 16 if unit == "lb" else base
        return {"qty": rounded_oz, "unit": "oz", "grams": base_per_oz * rounded_oz}

    # --- Volume: C, T, t (all converted to teaspoons first) ---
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
```

- [ ] **Step 4: Run tests**

```bash
pytest tests/test_rounding.py -v
```

Expected: All 8 tests pass.

- [ ] **Step 5: Commit**

```bash
git add src/rounding.py tests/test_rounding.py
git commit -m "feat: add ingredient rounding (port of whole() from eng.js)"
```

---

## Task 5: src/calories.py + tests

Port two functions:
- `nutri()` from `eng.js:8` — computes source-recipe calories from stored ingredient grams (no scaling/rounding)
- `cook()` from `ui.js:15-21` — finds the best batch size for a household and calorie limit

**Files:**
- Create: `src/calories.py`
- Create: `tests/test_calories.py`

- [ ] **Step 1: Write failing tests**

Write `tests/test_calories.py`:

```python
from src.calories import source_calories, cook_recipe


def test_source_calories_match_stored(recipes, foods):
    """source_calories() must reproduce kcalPerServing for all 74 recipes."""
    for r in recipes:
        expected = r["kcalPerServing"]
        got = source_calories(r, foods)
        assert abs(got - expected) < 1.0, (
            f"{r['title']}: expected {expected}, got {got:.1f}"
        )


def test_fit_count_at_550(recipes, foods, default_household):
    """73 of 74 recipes fit at 550 cal (from handoff doc section 2)."""
    fitted = [r for r in recipes if cook_recipe(r, foods, default_household) is not None]
    assert len(fitted) == 73


def test_fit_count_at_500(recipes, foods, default_household):
    """72 of 74 recipes fit at 500 cal."""
    h = {**default_household, "calLimit": 500}
    fitted = [r for r in recipes if cook_recipe(r, foods, h) is not None]
    assert len(fitted) == 72


def test_fit_count_at_400(recipes, foods, default_household):
    """45 of 74 recipes fit at 400 cal."""
    h = {**default_household, "calLimit": 400}
    fitted = [r for r in recipes if cook_recipe(r, foods, h) is not None]
    assert len(fitted) == 45


def test_fit_count_at_350(recipes, foods, default_household):
    """36 of 74 recipes fit at 350 cal."""
    h = {**default_household, "calLimit": 350}
    fitted = [r for r in recipes if cook_recipe(r, foods, h) is not None]
    assert len(fitted) == 36


def test_fitted_calories_within_limit(recipes, foods, default_household):
    """Every fitted recipe must be in [75%, 100%] of the calorie limit."""
    low = default_household["calLimit"] * 0.75
    high = default_household["calLimit"]
    for r in recipes:
        result = cook_recipe(r, foods, default_household)
        if result is not None:
            assert low <= result["kcal"] <= high + 0.5, (
                f"{r['title']}: {result['kcal']:.1f} outside [{low:.0f}, {high}]"
            )
```

- [ ] **Step 2: Run to confirm failure**

```bash
pytest tests/test_calories.py -v
```

Expected: `ModuleNotFoundError: No module named 'src.calories'`

- [ ] **Step 3: Write calories.py**

Write `src/calories.py`:

```python
from src.rounding import round_ingredient

LOW = 0.75  # minimum fraction of calorie limit for a fitted recipe


def source_calories(recipe: dict, foods: dict) -> float:
    """Calories per serving using stored ingredient grams (no scaling).

    Ports nutri() from eng.js:8.
    """
    total = sum(
        ing["grams"] * foods[ing["food"]]["kcalPer100g"] / 100
        for ing in recipe["ingredients"]
        if ing["counted"] and ing["food"] in foods
    )
    return total / recipe["servings"]


def cook_recipe(recipe: dict, foods: dict, household: dict) -> dict | None:
    """Find the best-fitting batch for a recipe within the calorie limit.

    Ports cook(m) from ui.js:15-21.

    Returns {"kcal": float, "protein": float, "ingredients": list[dict], "scale": float}
    or None if no batch fits between LOW*limit and limit.
    """
    portions = household["adults"] + household["kids"] * household["kidsPortionFactor"]
    limit = household["calLimit"]

    best = None
    # For small households, also try h=0.5 and h=0.25 (allow smaller whole-unit steps)
    h_values = [1.0, 0.9] if portions >= 2.5 else [1.0, 0.9, 0.5, 0.25]

    for h in h_values:
        for step_i in range(18):  # 0.65 to 1.50 in 0.05 increments (18 values)
            s = 0.65 + step_i * 0.05
            z = portions * s / recipe["servings"]

            rounded = []
            for ing in recipe["ingredients"]:
                food = foods.get(ing["food"], {})
                r = round_ingredient(
                    {"qty": ing["qty"], "unit": ing["unit"], "grams": ing["grams"]},
                    z, h,
                    food.get("aisle", ""),
                    ing["food"],
                )
                r["z"] = z
                rounded.append(r)

            # Whole-piece sanity: buns and chops must cover all portions
            skip = False
            for i, ing in enumerate(recipe["ingredients"]):
                if ing["unit"] == "ea" and (
                    ing["food"] in ("bun", "pork")
                    or "baking pot" in ing.get("text", "")
                ):
                    if rounded[i]["qty"] < portions - 0.01:
                        skip = True
                        break
            if skip:
                continue

            kcal = protein = dev = 0.0
            for i, ing in enumerate(recipe["ingredients"]):
                if ing["counted"]:
                    food = foods.get(ing["food"], {})
                    kcal += rounded[i]["grams"] * food.get("kcalPer100g", 0) / 100
                    protein += rounded[i]["grams"] * food.get("proteinPer100g", 0) / 100
                    dev += (
                        abs(rounded[i]["grams"] - ing["grams"] * z)
                        * max(food.get("kcalPer100g", 0), 60) / 100
                    )

            kcal_per = kcal / portions
            if kcal_per > limit + 0.5 or kcal_per < limit * LOW:
                continue

            source_k = recipe.get("kcalPerServing", 1)
            dev /= source_k * s * portions
            score = dev + 0.6 * (1 - kcal_per / limit)

            if best is None or score < best["score"]:
                best = {
                    "kcal": kcal_per,
                    "protein": protein / portions,
                    "ingredients": rounded,
                    "scale": z,
                    "score": score,
                    "dev": dev,
                }

        if best is not None and best["dev"] < (0.3 if h == 1.0 else 0.6):
            break

    return best
```

- [ ] **Step 4: Run tests**

```bash
pytest tests/test_calories.py -v
```

Expected: All 6 tests pass.

- [ ] **Step 5: Commit**

```bash
git add src/calories.py tests/test_calories.py
git commit -m "feat: add calorie fitting (port of cook() from ui.js)"
```

---

## Task 6: src/filters.py + tests

Port `no()`, `noItem()`, `meatless()` from `eng.js:50-58`. Also includes the `DIET` map and `SPX` patterns for seasonings that carry hidden allergens.

**Files:**
- Create: `src/filters.py`
- Create: `tests/test_filters.py`

- [ ] **Step 1: Write failing tests**

Write `tests/test_filters.py`:

```python
from src.filters import is_food_excluded, is_ingredient_excluded, is_meatless, filter_recipes


def test_vegetarian_excludes_chicken(foods):
    assert is_food_excluded("chicken", ["Vegetarian"], [], foods) is True


def test_no_pork_excludes_pork(foods):
    assert is_food_excluded("pork", ["No pork"], [], foods) is True


def test_no_pork_allows_chicken(foods):
    assert is_food_excluded("chicken", ["No pork"], [], foods) is False


def test_avoid_word_excludes_food(foods):
    assert is_food_excluded("chicken", [], ["chicken"], foods) is True


def test_sp_cooking_wine_excluded_by_no_alcohol(foods):
    ing = {"food": "sp", "text": "cooking wine", "qty": 1, "unit": "T",
           "grams": 0, "counted": False}
    assert is_ingredient_excluded(ing, ["No alcohol"], [], foods) is True


def test_sp_sake_excluded_by_no_alcohol(foods):
    ing = {"food": "sp", "text": "sake", "qty": 2, "unit": "T",
           "grams": 0, "counted": False}
    assert is_ingredient_excluded(ing, ["No alcohol"], [], foods) is True


def test_sp_kimchi_excluded_by_no_shellfish(foods):
    ing = {"food": "sp", "text": "kimchi", "qty": 0.5, "unit": "C",
           "grams": 0, "counted": False}
    assert is_ingredient_excluded(ing, ["No shellfish"], [], foods) is True


def test_sp_salt_not_excluded(foods):
    ing = {"food": "sp", "text": "salt", "qty": 1, "unit": "t",
           "grams": 0, "counted": False}
    assert is_ingredient_excluded(ing, ["Vegetarian"], [], foods) is False


def test_meatless_count(recipes, foods):
    meatless = [r for r in recipes if is_meatless(r, foods)]
    assert len(meatless) == 24  # from handoff doc section 2


def test_no_restrictions_keeps_all(recipes, foods):
    filtered = filter_recipes(recipes, foods, [], "")
    assert len(filtered) == 74
```

- [ ] **Step 2: Run to confirm failure**

```bash
pytest tests/test_filters.py -v
```

Expected: `ModuleNotFoundError: No module named 'src.filters'`

- [ ] **Step 3: Write filters.py**

Write `src/filters.py`:

```python
import re

# Maps diet label → flag characters that disqualify a food.
# Flags on foods: m=meat, k=pork, b=beef, f=fish, h=shellfish,
#                 d=dairy, e=egg, y=honey, g=gluten, n=nuts, s=soy, a=alcohol
DIET = {
    "Vegetarian": "mfh",
    "Vegan": "mfhdey",
    "No pork": "k",
    "No beef": "b",
    "No fish": "f",
    "No shellfish": "h",
    "Dairy-free": "d",
    "Egg-free": "e",
    "Gluten-free": "g",
    "Nut allergy": "n",
    "Soy-free": "s",
    "No alcohol": "a",
}

# Seasonings (food="sp") that carry allergen flags despite having no food record.
# Pattern matched against ingredient text. Ports SPX from eng.js:56.
SPX = [
    (re.compile(r"cooking wine", re.I), "ag"),
    (re.compile(r"\bsake\b|sherry", re.I), "a"),
    (re.compile(r"kimchi", re.I), "fh"),
    (re.compile(r"dashi", re.I), "f"),
]


def _spx_flags(text: str) -> str:
    return "".join(flags for pattern, flags in SPX if pattern.search(text))


def is_food_excluded(
    food_id: str,
    diet_restrictions: list[str],
    avoid_words: list[str],
    foods: dict,
) -> bool:
    """True if food is barred by diet restrictions or avoid list. Ports no() from eng.js:54."""
    food = foods.get(food_id, {})
    flags = food.get("flags", "")
    for d in diet_restrictions:
        restricted = DIET.get(d, "")
        if any(c in restricted for c in flags):
            return True
    food_name = food.get("name", "").lower()
    return any(w in food_name for w in avoid_words)


def is_ingredient_excluded(
    ingredient: dict,
    diet_restrictions: list[str],
    avoid_words: list[str],
    foods: dict,
) -> bool:
    """True if the ingredient is barred. Ports noItem() from eng.js:58."""
    food_id = ingredient["food"]
    text = ingredient.get("text", "").lower()

    if food_id == "sp":
        extra = _spx_flags(text)
        for d in diet_restrictions:
            restricted = DIET.get(d, "")
            if any(c in restricted for c in extra):
                return True
        return any(w in text for w in avoid_words)

    return is_food_excluded(food_id, diet_restrictions, avoid_words, foods) or any(
        w in text for w in avoid_words
    )


def is_meatless(recipe: dict, foods: dict) -> bool:
    """True if no non-optional ingredient contains meat, fish, or shellfish.

    Ports meatless() from eng.js:53.
    """
    for ing in recipe["ingredients"]:
        if ing.get("optional"):
            continue
        food = foods.get(ing["food"], {})
        flags = food.get("flags", "")
        sp_flags = _spx_flags(ing.get("text", "")) if ing["food"] == "sp" else ""
        if any(c in "mfh" for c in flags + sp_flags):
            return False
    return True


def filter_recipes(
    recipes: list[dict],
    foods: dict,
    diet_restrictions: list[str],
    avoid_str: str,
) -> list[dict]:
    """Return recipes with no excluded non-optional ingredients."""
    avoid = [
        w.strip().lower()
        for w in re.split(r"[,;\n]", avoid_str)
        if len(w.strip()) > 2
    ]
    return [
        r for r in recipes
        if not any(
            is_ingredient_excluded(ing, diet_restrictions, avoid, foods)
            for ing in r["ingredients"]
            if not ing.get("optional")
        )
        and not any(w in r["title"].lower() for w in avoid)
    ]
```

- [ ] **Step 4: Run tests**

```bash
pytest tests/test_filters.py -v
```

Expected: All 10 tests pass.

- [ ] **Step 5: Commit**

```bash
git add src/filters.py tests/test_filters.py
git commit -m "feat: add diet filters (port of no/noItem/meatless from eng.js)"
```

---

## Task 7: src/prices.py + tests

Port price lookup and cost calculations. Key sources:
- `live()` and `offer()` from `base.v6.html:255-256`
- `pay()` from `base.v6.html:257`
- `got()` and `due()` from `eng.js:69-73`
- `per()` (portion cost) from `ui.js:32`

**Files:**
- Create: `src/prices.py`
- Create: `tests/test_prices.py`

- [ ] **Step 1: Write failing tests**

Write `tests/test_prices.py`:

```python
from src.prices import build_offer_map, resolve_offer, portion_cost, item_cost

DATE = "2026-12-31"


def test_sale_offer_returned_when_valid(stores, foods):
    offer_map = build_offer_map(stores, foods, DATE)
    shoprite = offer_map["shoprite"]
    offer = resolve_offer(shoprite, "chicken", foods)
    assert offer["kind"] == "sale"
    assert offer["price"] == 2.99
    assert offer["perLb"] is True


def test_expired_offer_falls_back_to_estimate(stores, foods):
    # Trader Joe's has recheckAfter=2027-01-12 on all items → expired on Dec 31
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
```

- [ ] **Step 2: Run to confirm failure**

```bash
pytest tests/test_prices.py -v
```

Expected: `ModuleNotFoundError: No module named 'src.prices'`

- [ ] **Step 3: Write prices.py**

Write `src/prices.py`:

```python
import math

# Default grams per adult portion by food id. Ports PORT from ui.js:31.
PORTION_GRAMS: dict[str, int] = {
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


def _is_live(offer: dict, date: str) -> bool:
    """True if offer has not expired. Ports live() from base.v6.html:255."""
    if offer.get("validTo") and offer["validTo"] < date:
        return False
    if offer.get("recheckAfter") and offer["recheckAfter"] <= date:
        return False
    return True


def _offer_rank(offer: dict) -> int:
    """Lower is better. sale=0, shelf=1, area=2, est=3."""
    return {"sale": 0, "shelf": 1, "area": 2, "est": 3}.get(offer.get("kind", "est"), 3)


def build_offer_map(stores: list[dict], foods: dict, date: str) -> dict[str, dict]:
    """Build {store_id → store_map} from prices.json stores.

    Each store_map has keys: id, name, where, miles, offers (food_id→best_live_offer),
    estimates (food_id→est_offer from foods.json typicalPrice).
    """
    estimates: dict[str, dict] = {}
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

    result: dict[str, dict] = {}
    for store in stores:
        live_offers: dict[str, dict] = {}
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


def item_cost(food_id: str, grams_needed: float, offer: dict) -> float:
    """Cost to buy enough of a food to satisfy grams_needed.

    Ports due()/got() from eng.js:69-73.
    """
    if not offer or offer.get("price", 0) == 0:
        return 0.0

    if offer.get("perLb"):
        # Per-pound: round up to full pounds (0.06 tolerance)
        lbs = math.ceil(grams_needed / 453.6 - 0.06)
        return max(1, lbs) * offer["price"]

    pkg = offer.get("grams", 453.6) or 453.6

    if food_id in CAN_FOODS:
        # Cans: round up by can (0.1 tolerance)
        n = math.ceil(grams_needed / pkg - 0.1)
        return max(1, n) * offer["price"]

    # Packages: round up (0.06 tolerance)
    n = math.ceil(grams_needed / pkg - 0.06)
    return max(1, n) * offer["price"]
```

- [ ] **Step 4: Run tests**

```bash
pytest tests/test_prices.py -v
```

Expected: All 6 tests pass.

- [ ] **Step 5: Commit**

```bash
git add src/prices.py tests/test_prices.py
git commit -m "feat: add price lookup and cost calculation (port from base.v6.html + eng.js)"
```

---

## Task 8: src/cart.py + tests

Port `lines()`, `need()`, and `cost()` from `ui.js:56-69`. This is the cart builder — the most complex module.

Key logic in `lines()`:
- Groups ingredient uses by food_id
- For produce/eggs/tofu: all uses go on one line (combining e.g. "red onion" and "yellow onion" on one "Onion: red, yellow" line)
- For everything else: groups by compatible product name (e.g. "linguine or spaghetti" + "spaghetti" → one spaghetti line), keeping incompatible ones separate

**Files:**
- Create: `src/cart.py`
- Create: `tests/test_cart.py`

- [ ] **Step 1: Write failing tests**

Write `tests/test_cart.py`:

```python
from src.cart import build_cart, cart_cost, are_same_product
from src.calories import cook_recipe
from src.filters import filter_recipes
from src.prices import build_offer_map, resolve_offer, item_cost
from src.plan_dinners import plan_week

DATE = "2026-12-31"


def _get_week_and_cooked(stores, recipes, foods, default_household):
    offer_map = build_offer_map(stores, foods, DATE)
    shoprite = offer_map["shoprite"]
    pool = filter_recipes(recipes, foods, [], "")
    week = plan_week(shoprite, pool, foods, default_household, [])
    cooked = {r["title"]: cook_recipe(r, foods, default_household) for r in week}
    return shoprite, week, cooked


def test_cart_keys_are_unique(stores, recipes, foods, default_household):
    _, week, cooked = _get_week_and_cooked(stores, recipes, foods, default_household)
    cart = build_cart(week, cooked, foods)
    keys = [line["key"] for line in cart]
    assert len(keys) == len(set(keys))


def test_compatible_pasta_merges():
    result = are_same_product("linguine or spaghetti", "spaghetti", False, "pasta")
    assert result == "spaghetti"


def test_incompatible_cabbage_stays_separate():
    result = are_same_product("red cabbage", "green cabbage", False, "cabbage")
    assert result is None


def test_frozen_fresh_stays_separate():
    result = are_same_product("frozen spinach", "fresh spinach", False, "spinach")
    assert result is None


def test_cart_total_matches_manual_sum(stores, recipes, foods, default_household):
    shoprite, week, cooked = _get_week_and_cooked(stores, recipes, foods, default_household)
    cart = build_cart(week, cooked, foods)
    total = cart_cost(shoprite, week, cooked, foods)
    manual = sum(
        item_cost(line["food_id"], line["grams"], resolve_offer(shoprite, line["food_id"], foods))
        for line in cart
    )
    assert abs(total - manual) < 0.01
```

- [ ] **Step 2: Run to confirm failure**

```bash
pytest tests/test_cart.py -v
```

Expected: `ModuleNotFoundError: No module named 'src.cart'`

- [ ] **Step 3: Write cart.py**

Write `src/cart.py`:

```python
import re
from src.prices import resolve_offer, item_cost

# Foods where all uses go on one line regardless of variety description.
# Loose produce (aisle='v', excluding spinach/cabbage/mushroom), plus eggs, tofu,
# sweetpot, shrimp. Ports ONE() check from ui.js:38.
_ONE_ALWAYS = {"egg", "tofu", "sweetpot", "shrimp"}

# Swaps: a generic name on the left is replaced by a specific one on the right.
# Ports SWAPS from ui.js:39.
_GENERIC_SWAPS = [
    (re.compile(r"^short pasta$"),
     re.compile(r"penne|macaroni|cavatappi|rotini|fusilli|rigatoni|ziti|farfalle|shells")),
    (re.compile(r"^long pasta$"),
     re.compile(r"spaghetti|linguine|fettuccine|angel hair")),
    (re.compile(r"^(neutral|cooking) oil$"),
     re.compile(r"vegetable|canola|avocado|peanut|neutral")),
]


def _words_of(text: str) -> list[str]:
    """Word stems of a product name. Ports wordsOf() from ui.js:40."""
    words = re.split(r"[\s\-]+", text.lower())
    stems = [re.sub(r"oes$", "o", re.sub(r"s$", "", w)) for w in words]
    return [w for w in stems if w]


def are_same_product(a: str, b: str, is_exact_container: bool, plain: str) -> str | None:
    """Return the more-specific name if products are compatible, None if not.

    Ports same() from ui.js:49-53.
    """
    if a.lower() == b.lower():
        return a
    for generic, specific in _GENERIC_SWAPS:
        if generic.match(a) and specific.search(b):
            return b
        if generic.match(b) and specific.search(a):
            return a
    x, y = _words_of(a), _words_of(b)
    if ("frozen" in x) != ("frozen" in y):
        return None
    plain_words = _words_of(plain)

    def contains(p, q):
        return all(w in q for w in p)

    if len(x) == len(y) and contains(x, y):
        return a
    if contains(x, y) and (not is_exact_container or x == plain_words):
        return b
    if contains(y, x) and (not is_exact_container or y == plain_words):
        return a
    return None


def _product_kind(food_id: str, text: str, foods: dict) -> dict:
    """Extract product name and alternatives from ingredient text.

    Ports kindOf() from ui.js:42-47.
    """
    food = foods.get(food_id, {})
    plain = food.get("name", "").split(",")[0]
    t = text
    t = re.sub(r"^\([^)]*\)\s*", "", t)
    t = t.replace("boneless, skinless", "boneless skinless")
    t = re.split(r",| for ", t)[0]
    t = re.sub(r"^(large|medium|canned|thick-cut|firm) ", "", t, flags=re.I)
    aisle = food.get("aisle", "")
    if aisle in ("s", "b"):
        t = re.sub(r"^(dry|dried|small|light|\d+-inch) ", "", t, flags=re.I)
    elif aisle == "v":
        t = re.sub(r"^(dry|dried) ", "", t, flags=re.I)
    t = re.sub(r"^fresh ", "", t, flags=re.I).strip()
    opts = [o.strip() for o in t.split(" or ")]
    return {"name": t, "opts": opts}


def build_cart(week: list[dict], cooked: dict, foods: dict) -> list[dict]:
    """Build cart lines from a week of dinners.

    Ports lines() from ui.js:56-66.
    Returns list of {"food_id", "key", "name", "grams", "uses"}.
    Only includes foods that have a typicalPrice (i.e. are priced items, not seasonings).
    """
    # Gather all uses by food_id
    by_food: dict[str, list] = {}
    for recipe in week:
        cook = cooked.get(recipe["title"])
        if cook is None:
            continue
        for i, ing in enumerate(recipe["ingredients"]):
            if ing.get("optional"):
                continue
            food = foods.get(ing["food"], {})
            if not food.get("typicalPrice"):  # skip seasonings (sp) and unpriced items
                continue
            by_food.setdefault(ing["food"], []).append({
                "recipe": recipe,
                "ingredient": ing,
                "rounded": cook["ingredients"][i],
                "kind": _product_kind(ing["food"], ing.get("text", ""), foods),
            })

    result = []

    for food_id, uses in by_food.items():
        food = foods.get(food_id, {})
        base = food.get("name", "").split(",")[0]
        aisle = food.get("aisle", "")

        # Determine if this food always goes on one line
        is_one_line = (
            food_id in _ONE_ALWAYS
            or (aisle == "v" and food_id not in {"spinach", "cabbage", "mushroom"})
        )

        if is_one_line:
            total_g = sum(u["rounded"]["grams"] for u in uses)
            result.append({"food_id": food_id, "key": food_id, "name": base,
                            "grams": total_g, "uses": uses})
            continue

        # Group by compatible product name (most specific name wins within a group)
        is_exact = food.get("pk") in ("can", "jar")
        plain = " ".join(_words_of(base))
        groups: list[dict] = []
        # Sort so the most-specific (most words, fewest alternatives) is processed first
        sorted_uses = sorted(
            uses,
            key=lambda u: (len(u["kind"]["opts"]), -len(_words_of(u["kind"]["name"]))),
        )

        for use in sorted_uses:
            matched = False
            for g in groups:
                candidates = list(dict.fromkeys(
                    merged
                    for p in g["opts"]
                    for q in use["kind"]["opts"]
                    for merged in [are_same_product(p, q, is_exact, plain)]
                    if merged is not None
                ))
                if candidates:
                    if g["name"] != use["kind"]["name"] and not (
                        len(candidates) == len(g["opts"])
                        and all(c in g["opts"] for c in candidates)
                    ):
                        g["opts"] = candidates
                        g["name"] = " or ".join(candidates)
                    g["uses"].append(use)
                    matched = True
                    break
            if not matched:
                groups.append({
                    "name": use["kind"]["name"],
                    "opts": list(use["kind"]["opts"]),
                    "uses": [use],
                })

        for g in groups:
            total_g = sum(u["rounded"]["grams"] for u in g["uses"])
            key = food_id + "-" + re.sub(r"[^a-z0-9]+", "-", g["name"].lower())
            name = g["name"][0].upper() + g["name"][1:] if g["name"] else base
            result.append({"food_id": food_id, "key": key, "name": name,
                            "grams": total_g, "uses": g["uses"]})

    return result


def cart_cost(store_map: dict, week: list[dict], cooked: dict, foods: dict) -> float:
    """Total priced cart cost for one store. Ports cost() from ui.js:69."""
    cart = build_cart(week, cooked, foods)
    return sum(
        item_cost(line["food_id"], line["grams"], resolve_offer(store_map, line["food_id"], foods))
        for line in cart
    )
```

- [ ] **Step 4: Run tests**

```bash
pytest tests/test_cart.py -v
```

Expected: All 5 tests pass.

- [ ] **Step 5: Commit**

```bash
git add src/cart.py tests/test_cart.py
git commit -m "feat: add cart builder (port of lines() from ui.js)"
```

---

## Task 9: src/plan_dinners.py + tests

Port `week()`, `pickNext()`, `extra()`, `order()`, `prots()`, `tier()` from `ui.js:33-86`.

**Files:**
- Create: `src/plan_dinners.py`
- Create: `tests/test_plan_dinners.py`

- [ ] **Step 1: Write failing tests**

Write `tests/test_plan_dinners.py`:

```python
from src.plan_dinners import rank_proteins, plan_week, FISH_FOODS, RAW_MEAT_FOODS
from src.filters import filter_recipes, is_meatless
from src.prices import build_offer_map

DATE = "2026-12-31"


def test_rank_proteins_sale_before_estimate(stores, foods, default_household):
    offer_map = build_offer_map(stores, foods, DATE)
    shoprite = offer_map["shoprite"]
    # chicken and salmon are on sale at ShopRite; bean and lentil are estimates
    ranked = rank_proteins(shoprite, foods, ["chicken", "salmon", "bean", "lentil"])
    chicken_pos = ranked.index("chicken")
    bean_pos = ranked.index("bean")
    assert chicken_pos < bean_pos


def test_plan_week_count(stores, recipes, foods, default_household):
    offer_map = build_offer_map(stores, foods, DATE)
    shoprite = offer_map["shoprite"]
    pool = filter_recipes(recipes, foods, [], "")
    week = plan_week(shoprite, pool, foods, default_household, [])
    assert len(week) == default_household["days"]


def test_plan_week_meatless_minimum(stores, recipes, foods, default_household):
    offer_map = build_offer_map(stores, foods, DATE)
    shoprite = offer_map["shoprite"]
    pool = filter_recipes(recipes, foods, [], "")
    week = plan_week(shoprite, pool, foods, default_household, [])
    meatless = sum(1 for r in week if is_meatless(r, foods))
    assert meatless >= default_household["minVeg"]


def test_plan_week_fish_before_raw_meat(stores, recipes, foods, default_household):
    offer_map = build_offer_map(stores, foods, DATE)
    shoprite = offer_map["shoprite"]
    pool = filter_recipes(recipes, foods, [], "")
    week = plan_week(shoprite, pool, foods, default_household, [])
    fish_days = [i for i, r in enumerate(week) if r["main"] in FISH_FOODS]
    meat_days = [i for i, r in enumerate(week) if r["main"] in RAW_MEAT_FOODS]
    if fish_days and meat_days:
        assert min(fish_days) < max(meat_days)
```

- [ ] **Step 2: Run to confirm failure**

```bash
pytest tests/test_plan_dinners.py -v
```

Expected: `ModuleNotFoundError: No module named 'src.plan_dinners'`

- [ ] **Step 3: Write plan_dinners.py**

Write `src/plan_dinners.py`:

```python
from src.prices import resolve_offer, portion_cost
from src.calories import cook_recipe
from src.filters import is_meatless
from src.cart import cart_cost

FISH_FOODS = {"salmon", "cod", "tunast", "shrimp", "scallop"}
RAW_MEAT_FOODS = {
    "chicken", "thigh", "legs", "turkey", "turkcut",
    "beef", "steak", "beeftend", "chuck", "pork", "porktend", "gpork",
}
MEAT_FOODS = {*FISH_FOODS, *RAW_MEAT_FOODS, "kielbasa", "clam"}


def _tier(store_map: dict, food_id: str, foods: dict) -> int:
    """Sort priority for a protein. Lower = picked first. Ports tier() from ui.js:34.

    0 = sale meat/fish, 1 = shelf meat/fish, 2 = other protein real price,
    3 = est meat/fish, 4 = est other.
    """
    offer = resolve_offer(store_map, food_id, foods)
    kind = offer.get("kind", "est")
    is_meat = food_id in MEAT_FOODS
    if kind == "est":
        return 3 if is_meat else 4
    return (0 if kind == "sale" else 1) if is_meat else 2


def rank_proteins(store_map: dict, foods: dict, protein_ids: list[str]) -> list[str]:
    """Sort proteins: on-sale meat first, cheapest portion within tier.

    Ports prots() from ui.js:35.
    """
    return sorted(
        protein_ids,
        key=lambda p: (
            _tier(store_map, p, foods),
            portion_cost(p, resolve_offer(store_map, p, foods), foods),
        ),
    )


def _extra_cost(
    store_map: dict,
    week: list[dict],
    candidate: dict,
    cooked: dict,
    foods: dict,
) -> float:
    """Extra cart cost of adding one dinner. Ports extra() from ui.js:78."""
    current = cart_cost(store_map, week, cooked, foods)
    new = cart_cost(store_map, [*week, candidate], cooked, foods)
    cuisine_penalty = 1.5 * sum(1 for m in week if m["cuisine"] == candidate["cuisine"])
    est_penalty = 0.75 * sum(
        1 for ing in candidate["ingredients"]
        if ing["counted"]
        and resolve_offer(store_map, ing["food"], foods).get("kind") == "est"
        and not any(
            ing["food"] == i["food"]
            for m in week
            for i in m["ingredients"]
            if i["counted"]
        )
    )
    return new - current + cuisine_penalty + est_penalty


def _pick_next(
    store_map: dict,
    week: list[dict],
    candidates: list[dict],
    cooked: dict,
    foods: dict,
) -> dict | None:
    """Pick the cheapest-to-add next dinner. Ports pickNext() from ui.js:79."""
    proteins = list({r["main"] for r in candidates})
    ranked = rank_proteins(store_map, foods, proteins)
    for cap in range(2, 8):
        for protein in ranked:
            if sum(1 for m in week if m["main"] == protein) >= cap:
                continue
            pool = [m for m in candidates if m["main"] == protein and m not in week]
            if pool:
                return min(pool, key=lambda m: _extra_cost(store_map, week, m, cooked, foods))
    return None


def _order_week(week: list[dict]) -> list[dict]:
    """Reorder: fish first, raw meat next, shelf-stable last. Ports order() from eng.js:62."""
    def key(item):
        i, r = item
        if r["main"] in FISH_FOODS:
            return (0, i)
        if r["main"] in RAW_MEAT_FOODS:
            return (1, i)
        return (9, i)
    return [r for _, r in sorted(enumerate(week), key=key)]


def plan_week(
    store_map: dict,
    pool: list[dict],
    foods: dict,
    household: dict,
    history: list[str],
) -> list[dict]:
    """Pick a week of dinners for one store. Ports week() from ui.js:83-86."""
    days = household["days"]
    min_veg = household["minVeg"]

    # Pre-cook all pool recipes for this household
    cooked: dict[str, dict] = {}
    fitted: list[dict] = []
    for r in pool:
        result = cook_recipe(r, foods, household)
        if result is not None:
            cooked[r["title"]] = result
            fitted.append(r)

    # Avoid recent repeats: skip titles in first 2/3 of history
    cutoff = int(len(fitted) * 0.66)
    recent = set(history[:cutoff])
    fresh = [r for r in fitted if r["title"] not in recent]
    use_pool = fresh if len(fresh) >= days else fitted

    week: list[dict] = []

    # Fill meatless minimum first
    ml_pool = [r for r in use_pool if is_meatless(r, foods)]
    ml_all = [r for r in fitted if is_meatless(r, foods)]
    while len(week) < days and sum(1 for m in week if is_meatless(m, foods)) < min_veg:
        m = (
            _pick_next(store_map, week, ml_pool, cooked, foods)
            or _pick_next(store_map, week, ml_all, cooked, foods)
        )
        if not m:
            break
        week.append(m)

    # Fill remaining slots
    while len(week) < days:
        m = (
            _pick_next(store_map, week, use_pool, cooked, foods)
            or _pick_next(store_map, week, fitted, cooked, foods)
        )
        if not m:
            break
        week.append(m)

    return _order_week(week)
```

- [ ] **Step 4: Run tests**

```bash
pytest tests/test_plan_dinners.py -v
```

Expected: All 4 tests pass.

- [ ] **Step 5: Commit**

```bash
git add src/plan_dinners.py tests/test_plan_dinners.py
git commit -m "feat: add week planner (port of week/pickNext from ui.js)"
```

---

## Task 10: src/compare.py + tests

Port `sumUp()`, `solid()`, `ranked()` from `ui.js:87-92`.

**Files:**
- Create: `src/compare.py`
- Create: `tests/test_compare.py`

- [ ] **Step 1: Write failing tests**

Write `tests/test_compare.py`:

```python
from src.compare import summarize_store, is_solid, rank_stores
from src.filters import filter_recipes
from src.plan_dinners import plan_week
from src.calories import cook_recipe
from src.prices import build_offer_map

DATE = "2026-12-31"


def test_summarize_has_positive_total(stores, recipes, foods, default_household):
    offer_map = build_offer_map(stores, foods, DATE)
    shoprite = offer_map["shoprite"]
    pool = filter_recipes(recipes, foods, [], "")
    week = plan_week(shoprite, pool, foods, default_household, [])
    cooked = {r["title"]: cook_recipe(r, foods, default_household) for r in week}
    summary = summarize_store(shoprite, week, cooked, foods)
    assert summary["total"] > 0
    assert 0 <= summary["real_fraction"] <= 1


def test_rank_stores_returns_all_8(stores, recipes, foods, default_household):
    offer_map = build_offer_map(stores, foods, DATE)
    ranked = rank_stores(list(offer_map.values()), recipes, foods, default_household, [])
    assert len(ranked) == 8


def test_aldi_ranks_first(stores, recipes, foods, default_household):
    offer_map = build_offer_map(stores, foods, DATE)
    ranked = rank_stores(list(offer_map.values()), recipes, foods, default_household, [])
    solid_stores = [s for s in ranked if is_solid(s, foods)]
    if solid_stores:
        assert solid_stores[0]["store"]["id"] == "aldi"
```

- [ ] **Step 2: Run to confirm failure**

```bash
pytest tests/test_compare.py -v
```

Expected: `ModuleNotFoundError: No module named 'src.compare'`

- [ ] **Step 3: Write compare.py**

Write `src/compare.py`:

```python
from src.cart import build_cart
from src.prices import resolve_offer, item_cost
from src.plan_dinners import plan_week, MEAT_FOODS
from src.filters import filter_recipes
from src.calories import cook_recipe


def summarize_store(
    store_map: dict,
    week: list[dict],
    cooked: dict,
    foods: dict,
) -> dict:
    """Cost summary for one store's week. Ports sumUp() from ui.js:87-88."""
    cart = build_cart(week, cooked, foods)
    total = real_total = 0.0
    real_count = 0

    for line in cart:
        offer = resolve_offer(store_map, line["food_id"], foods)
        cost = item_cost(line["food_id"], line["grams"], offer)
        total += cost
        if offer.get("kind") != "est":
            real_total += cost
            real_count += 1

    return {
        "store": store_map,
        "week": week,
        "total": total,
        "real_total": real_total,
        "real_count": real_count,
        "cart_count": len(cart),
        "real_fraction": real_total / total if total > 0 else 0.0,
    }


def is_solid(summary: dict, foods: dict) -> bool:
    """True if the store has enough real prices to trust its ranking.

    Ports solid() from ui.js:90.
    At least 45% of total is real, and at least 60% of main proteins have real prices.
    """
    if not summary["week"]:
        return False
    if summary["real_fraction"] < 0.45:
        return False
    proteins_real = sum(
        1 for r in summary["week"]
        if resolve_offer(summary["store"], r["main"], foods).get("kind") != "est"
    )
    return proteins_real / len(summary["week"]) >= 0.6


def rank_stores(
    store_maps: list[dict],
    recipes: list[dict],
    foods: dict,
    household: dict,
    history: list[str],
) -> list[dict]:
    """Rank all stores by total cart cost. Ports ranked() from ui.js:92."""
    pool = filter_recipes(
        recipes, foods,
        household.get("diet", []),
        household.get("avoid", ""),
    )
    summaries = []
    for store_map in store_maps:
        week = plan_week(store_map, pool, foods, household, history)
        if not week:
            continue
        cooked = {r["title"]: cook_recipe(r, foods, household) for r in week}
        summary = summarize_store(store_map, week, cooked, foods)
        summaries.append(summary)

    return sorted(summaries, key=lambda s: (not is_solid(s, foods), s["total"]))
```

- [ ] **Step 4: Run tests**

```bash
pytest tests/test_compare.py -v
```

Expected: All 3 tests pass.

- [ ] **Step 5: Commit**

```bash
git add src/compare.py tests/test_compare.py
git commit -m "feat: add store comparison (port of sumUp/ranked from ui.js)"
```

---

## Task 11: Integration test — reproduce all 8 store totals

This is the acceptance gate for the whole port. All 8 store totals from Section 10 of the handoff doc must match.

**Files:**
- Create: `tests/test_integration.py`

- [ ] **Step 1: Write the integration test**

Write `tests/test_integration.py`:

```python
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
```

- [ ] **Step 2: Run to see initial results**

```bash
pytest tests/test_integration.py -v
```

Expected: Tests run. If totals do not match, proceed to Step 3.

- [ ] **Step 3: Diagnose discrepancies if totals do not match**

For any failing store, compare cart lines against the prototype:

```bash
# Open the prototype's index.html in a browser and select the failing store
# (default household, Dec 31 date)
# Then compare each cart line's grams and package count against the Python output

python3 -c "
from src.loader import load_foods, load_recipes, load_prices
from src.prices import build_offer_map, resolve_offer, item_cost
from src.compare import summarize_store
from src.plan_dinners import plan_week
from src.filters import filter_recipes
from src.calories import cook_recipe
from src.cart import build_cart

foods = load_foods('data/foods.json')
recipes = load_recipes('data/recipes.json')
stores = load_prices('data/prices.json')
offer_map = build_offer_map(stores, foods, '2026-12-31')
household = {'adults':2,'kids':2,'kidsPortionFactor':0.5,'days':5,'minVeg':1,'calLimit':550,'diet':[],'avoid':''}

for store_id in ['aldi', 'shoprite']:
    sm = offer_map[store_id]
    pool = filter_recipes(recipes, foods, [], '')
    week = plan_week(sm, pool, foods, household, [])
    cooked = {r['title']: cook_recipe(r, foods, household) for r in week}
    cart = build_cart(week, cooked, foods)
    total = sum(item_cost(l['food_id'], l['grams'], resolve_offer(sm, l['food_id'], foods)) for l in cart)
    print(f'{store_id}: \${total:.2f}')
    for l in cart:
        offer = resolve_offer(sm, l['food_id'], foods)
        cost = item_cost(l['food_id'], l['grams'], offer)
        print(f'  {l[\"name\"]}: {l[\"grams\"]:.0f}g → \${cost:.2f} ({offer[\"kind\"]})')
"
```

Common causes of mismatch (from Section 5 of handoff doc):
- Cart merging hides extra packages: verify `are_same_product()` matches prototype
- Package rounding tolerance: check the 0.03/0.06/0.10 thresholds in `item_cost()`
- Week selection differs: compare which 5 dinners are chosen per store

- [ ] **Step 4: All 8 store totals pass**

```bash
pytest tests/test_integration.py -v
```

Expected: `9 passed` (1 presence check + 8 parametrized totals).

- [ ] **Step 5: Run the full test suite**

```bash
pytest -v
```

Expected: All tests pass, 0 failures.

- [ ] **Step 6: Final commit**

```bash
git add tests/test_integration.py
git commit -m "test: integration test reproducing all 8 store totals from handoff doc"
```

---

## Self-Review

**Spec coverage:**

| Requirement (Section 10) | Task |
|---|---|
| `kcalPerServing` correct for all 74 recipes | Task 5 — `test_source_calories_match_stored` |
| Fit counts at 350/400/500/550 | Task 5 — `test_fit_count_at_*` |
| Fitted recipes stay in [75%, limit] | Task 5 — `test_fitted_calories_within_limit` |
| All 8 store totals match | Task 11 |
| Diet filters (no alcohol, shellfish, etc.) | Task 6 |
| 24 meatless recipes identified correctly | Task 6 — `test_meatless_count` |
| Meatless minimum honored per week | Task 9 — `test_plan_week_meatless_minimum` |
| Fish scheduled before raw meat | Task 9 — `test_plan_week_fish_before_raw_meat` |
| Cart merges compatible pasta products | Task 8 — `test_compatible_pasta_merges` |
| Cart keeps red/green cabbage separate | Task 8 — `test_incompatible_cabbage_stays_separate` |
| Cart keeps frozen/fresh separate | Task 8 — `test_frozen_fresh_stays_separate` |
| Ingredients rounded to whole amounts | Task 4 |
| CLAUDE.md from Section 3 | Task 1 |
| Repo structure from Section 7 | Task 1 |
| Starter data in `data/` | Task 2 |

**No placeholders.**

**Type consistency:** `cook_recipe()` returns `{"kcal", "protein", "ingredients": list[dict], "scale", "score", "dev"}`. The `"ingredients"` list is indexed parallel to `recipe["ingredients"]` and used in `cart.py` as `cook["ingredients"][i]`. `cart_cost()` takes `cooked` as `{title: cook_result}` and `plan_dinners.py` builds `cooked` the same way. `summarize_store()` and `rank_stores()` use the same `cooked` shape. Consistent throughout.

---

*Phase 2 (the `/plan-week` Claude skill and circular reading subagents) is a separate plan. Build it after all integration tests pass.*
