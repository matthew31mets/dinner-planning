---
name: plan-week
description: Plan a week of dinners from current grocery sales, build the cart, and compare stores.
argument-hint: "[date YYYY-MM-DD] [limit CAL]"
disable-model-invocation: true
---

Run these steps in order. Stop and report if a pass test fails.

## Step 1 — Household

Read `data/household.json`. Apply any overrides from $ARGUMENTS:
- A date like `2027-01-07` sets the planning date (default: today).
- A number like `500` sets the calorie limit per adult.

Confirm the date and limit before continuing if the user gave explicit values.

## Step 2 — Prepare run folder

Create `runs/<date>/` and `runs/<date>/prices/` if they don't exist.

## Step 3 — First pipeline run (baseline)

```
python -m src.write_plan --date <date>
```

This uses saved prices from `data/prices.json` (plus any existing fresh files in
`runs/<date>/prices/`) to produce an initial `runs/<date>/comparison.json`.

## Step 4 — Extract per-store food lists

Read `runs/<date>/comparison.json`. For each store, collect the unique `food_id`
values from its `cart` array. Each store gets its own targeted food list — only
the foods that actually appear in that store's recommended week.

## Step 5 — Refresh prices (targeted)

For each store, run a `circular-reader` agent with:
- The store's id, name, address, and URL hints from `data/prices.json`
- The store's food list from Step 4
- The run date

Run up to 4 stores in parallel. Each agent follows the `read-circulars` skill and
writes (or merges) to `runs/<date>/prices/<store_id>.json`.

If a store can't be read at all, continue without it and note the gap.

## Step 6 — Second pipeline run (with fresh prices)

```
python -m src.write_plan --date <date>
```

This merges the fresh prices from Step 5 with the saved baseline and writes the
final outputs:

- `runs/<date>/price_check.json` — expiry and coverage warnings
- `runs/<date>/comparison.json` — ranked stores with weeks and carts
- `runs/<date>/plan.md` — markdown shopping plan
- `runs/<date>/plan.html` — HTML page

## Step 7 — Pass tests

Before reporting, check `runs/<date>/comparison.json`:
- Every dinner is at 75%–100% of the calorie limit and breaks no diet rule.
- The cart has no duplicate keys (all `key` values in the best store's cart are unique).
- All 8 stores appear, or missing ones are explained.
- The estimated share is shown for the best store.

If a check fails, re-run Step 5 for the affected store before giving up.

## Step 8 — Report

Reply with:
- Recommended store, total cost, estimated share, solid or not.
- The five dinner titles in day order. Mark any meatless dinner.
- Any warnings from `price_check.json` (thin coverage, stale prices).
- Paths: `runs/<date>/plan.html` and `runs/<date>/plan.md`.

Never invent a price, a recipe, or a rating.
