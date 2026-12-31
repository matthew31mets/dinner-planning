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
