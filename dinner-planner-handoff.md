# Weekly sale dinners: project handoff

Status as of December 31, 2026. This file summarizes the prototype built in a Claude chat and proposes how to rebuild it as a Claude Code project: one orchestrator skill, a set of task skills, and plain scripts for the math.

Sections 1 to 6 describe what exists. Sections 7 to 11 are a proposal, and nothing in them is built yet.

## 1. What it does

Plans a week of family dinners around what is on sale nearby, then shows which single store is cheapest for the whole cart.

The six steps, in the order Matthew set:

1. **People:** adults and kids
2. **Diet:** restrictions, foods to avoid, calorie limit
3. **Sales:** current sale prices at nearby stores
4. **Dinners:** recipes built around the best-value sale proteins
5. **Cart:** everything the week needs, in whole amounts
6. **Stores:** each store's best week, compared by total

**Defaults:** ZIP 07090, 2 adults and 2 kids (a kid counts as half an adult portion), 5 dinners with at least 1 meatless, 550 calories per adult portion.

**Audience:** personal use. One friend outside 07090 has been invited to test it. Nothing should be built for public launch yet.

## 2. What exists today

A single web page (HTML and JavaScript, about 170 KB) with the recipes, food data and prices baked in. Browser storage remembers settings.

Live prototype: https://claude.ai/artifact/MZBR872Axu1oLmyWsmxiGv

| Piece | State |
|---|---|
| Recipes | 74, each written from an opened source page with a 4.5+ star rating and 50+ votes |
| Goal | 200 recipes |
| Foods | 128 with a USDA record number, plus one catch-all for seasonings |
| Stores | 8 near 07090, with 126 saved prices |
| Cuisines | 16 |

**Recipes by protein:** 24 meatless, 16 chicken, 14 beef, 8 fish and shrimp, 7 pork, 5 turkey.

**Recipes that fit each calorie limit** (2 adults, 2 kids):

| Limit | 350 | 400 | 500 | 550 | 600 | 700 |
|---|---|---|---|---|---|---|
| Fit, of 74 | 36 | 45 | 72 | 73 | 73 | 72 |

**Saved prices**

| Store | Miles | Prices | On sale | Good through |
|---|---|---|---|---|
| Trader Joe's, Westfield | 0.4 | 11 | 0 | recheck after Jan 12 |
| ShopRite, Garwood | 0.6 | 19 | 11 | sales end Jan 2 |
| Lidl, Garwood | 1.5 | 13 | 13 | Jan 5 |
| Acme, Clark | 2.1 | 21 | 21 | Jan 1 |
| Target, Clark | 2.5 | 10 | 0 | recheck after Jan 12 |
| Whole Foods, Clark | 2.5 | 10 | 0 | recheck after Jan 12 |
| Aldi, Springfield | 2.6 | 24 | 0 | recheck after Jan 12 |
| Stop & Shop, Watchung | about 4 | 18 | 18 | Jan 1 to 7 |

Miles are straight-line from the middle of Westfield, except Stop & Shop, which uses its own store locator. The Stop & Shop on Elm Street in Westfield closed in October 2026, though Google still lists it.

## 3. Rules the project must keep

These came from Matthew's requests and corrections. Treat them as requirements.

**Recipes**

- Every recipe cites a real page that was actually opened, with its star rating and vote count.
- Every change from the source is listed on the recipe.
- No recipe is written from general knowledge. An early set of 220 was, and all of it was removed.
- Every recipe has a cuisine tag. Keep a healthy share vegetarian.
- Matthew does not write or upload recipes himself.

**Calories**

- Calories come from ingredient weights and USDA values, never the recipe author's numbers.
- Every dinner shown fits the calorie limit entered, and the list changes when the limit changes.
- Calories are added up again after amounts are rounded.
- Anything not counted is named on the recipe.

**Amounts and cart**

- Whole, buyable amounts only. "1 lb 14 oz, buy 1 of 2 lb" was the example of what not to do.
- The cart names the exact product, such as penne or spaghetti, never just "pasta".
- Each cart line shows how much every recipe uses.
- This must work for any recipe added later, with no manual setup.

**Prices and stores**

- Use the closest open location of each chain.
- Search for both sale and regular prices, and never invent one. Label every price sale, regular or estimate.
- Each store gets its own best week, built on its own sales. Then compare totals.
- "Best value" protein means lowest cost per portion.
- The ideal result is one store with the lowest total.

**Using it**

- Testers finish everything inside the tool, without making a copy.
- Offer both US and metric units.
- Avoid long waits.

## 4. How the logic works

**Fitting a recipe to the calorie limit**

1. Portions needed = adults + kids × 0.5.
2. Try batch sizes from 0.65 to 1.5 of the source serving per adult, in steps of 0.05.
3. Round every ingredient to a whole amount: whole cans and pieces, meat by the half pound, standard cups and spoons.
4. Add up calories from the rounded grams.
5. Keep batches between 75% and 100% of the limit. Pick the one closest to the source recipe.
6. If none qualifies, don't offer the recipe.

**Diet filters:** each food carries allergen and diet flags. Seasonings without a food record are checked by name, because cooking wine, sake, kimchi and dashi slipped past the filters at first.

**Ranking proteins:** meat and fish on sale first, then at regular price, then other proteins with a real price, then estimates. Cheapest portion first within each group.

**Building a week:** pick dinners per store by added cart cost, honor the meatless minimum, avoid recent repeats, and schedule fresh fish first, then raw meat, then foods that keep.

**Building the cart**

- Read the product name from each recipe's ingredient text.
- Combine lines when one product satisfies both recipes. "Linguine or spaghetti" plus "spaghetti" becomes spaghetti.
- Keep lines apart when they don't match, such as red and green cabbage, or fresh and frozen spinach.
- Round up to whole packages at that store's package size.

**Food safety checks:** 165 °F for poultry, 160 °F for ground meat, 145 °F for fish and whole cuts, and a 3-minute rest for whole cuts of pork.

## 5. What went wrong, and the lesson

| Problem | Lesson for the project |
|---|---|
| 220 recipes were written first and linked to loosely related pages | Open the source before writing. Store the source record with the recipe |
| Oyster sauce was missed by "No shellfish", and wine by "No alcohol" | Give every ingredient flags, including uncounted sauces. Test each filter |
| Stop & Shop showed almost no sales | Too few items were saved, with no meat or fish. Flag any store with thin coverage |
| Cart totals were too low | Merging products hid extra packages. Aldi went from $32.80 to $40.04 once fixed |
| Picking a dinner could switch stores | Keep the chosen store in saved state |
| Black bean calories were wrong | Check every value against its USDA record, not just new ones |
| Some store sites blocked automated reading | Keep a fallback for each store, and say which source was used |

## 6. Known gaps

**Accuracy**

- Calories per 100 g come from USDA. Cup and piece weights have **not** been checked against USDA.
- Stop & Shop's sale turkey and beef are 85% lean, but calories assume leaner meat, so those dinners run high.
- Nobody has cooked these versions of the recipes.
- Some package sizes are assumed. Those are marked in the price notes.

**Prices**

- Nothing refreshes on its own. All prices were collected by hand from December 29 to 31.
- About half of the ShopRite total is estimated prices.
- One price covers a whole food type, so penne and spaghetti share one pasta price.
- 28 oz cans aren't handled. The cart counts cans as 14 to 15 oz.
- Acme, Lidl and some ShopRite prices come from a site that copies ads, not from the store.
- ZIPs 07016 and 11249, where the friend tested, have no saved prices.

**Recipes**

- 126 more are needed to reach 200. 29 candidate sources are saved, and any without a recipe needs its page opened.
- Beef bourguignon is on hold until chuck beef is confirmed in USDA.
- Thinnest areas: turkey, pork, fish, British, Vietnamese, French, Greek, Korean and Cajun.

## 7. Proposed architecture

**Main idea:** use Claude for reading messy web pages, and scripts for anything with a right answer. Calories, rounding, filters, cart and totals should give the same result every time.

```text
/plan-week  (orchestrator, runs in the main conversation)
   |
   |-- 1. household         people, diet, limit, ZIP
   |-- 2. find-stores       closest open location per chain
   |-- 3. read-circulars    one subagent per store, in parallel
   |        `-- check-prices   script: dates, sizes, coverage
   |-- 4. plan-dinners      script: rank proteins, fit calories, pick week
   |-- 5. build-cart        script: exact products, whole packages
   |-- 6. compare-stores    script: totals, share estimated
   `-- 7. publish-plan      page, shopping list, summary

/grow-recipes  (second orchestrator, run when wanted)
   |-- source-recipe        open page, write recipe, list changes
   |-- usda-lookup          confirm foods and weights
   `-- validate-recipe      script: ratings, steps, temperatures, calories
```

Planning a week and growing the recipe library are separate because they run on different schedules and fail in different ways.

### Skills

| Skill | Job | Claude or script | Writes |
|---|---|---|---|
| `plan-week` | Runs the steps in order, checks each result, decides whether to continue | Claude | run summary |
| `household` | Confirms people, diet, limit and ZIP | Claude | `household.json` |
| `find-stores` | Finds the closest open location, checks for closures | Claude | `stores.json` |
| `read-circulars` | Reads one store's ad and regular prices | Claude, as a subagent | `prices/<store>.json` |
| `check-prices` | Rejects expired, unsourced or badly sized prices | Script | `prices.json` |
| `plan-dinners` | Filters, fits calories, picks each store's week | Script | `weeks.json` |
| `build-cart` | Turns each week into whole packages | Script | `carts.json` |
| `compare-stores` | Ranks stores and flags close calls | Script | `comparison.json` |
| `publish-plan` | Makes the page and the shopping list | Both | `plan.html`, `plan.md` |
| `grow-recipes` | Runs the recipe steps in batches | Claude | batch report |
| `source-recipe` | Writes one recipe from one opened page | Claude, as a subagent | `recipes/drafts/` |
| `usda-lookup` | Fetches and saves USDA values | Script | `foods.json` |
| `validate-recipe` | Passes or rejects a draft | Script | `recipes.json` |

### Orchestrator rules

- **Pass files, not conversation.** Each step reads and writes JSON in `runs/<date>/`, so a run can stop and resume.
- **Check before moving on.** Each step has a pass test, listed below.
- **Skip fresh work.** Don't reread a circular that is still valid.
- **Degrade honestly.** If a store can't be read, continue without it and say so. Never fill the gap with a guess.
- **Ask only when it matters.** Use saved household settings unless told otherwise.

| Step | Pass test |
|---|---|
| Stores | Each has an address, a distance and evidence that it is open |
| Prices | Each has a source link, a date range for sales, and a package size. Warn if a store has fewer than 3 meat or fish prices |
| Dinners | Every dinner is at 75% to 100% of the limit and breaks no diet rule |
| Cart | Every counted ingredient appears once, as a named product |
| Comparison | The estimated share is shown. Totals within that share are called too close |

### Folder layout

```text
dinner-planner/
  CLAUDE.md                     rules from section 3, commands, conventions
  .claude/
    skills/<skill-name>/SKILL.md
    agents/circular-reader.md
    agents/recipe-sourcer.md
  src/                          calories, rounding, filters, cart, compare
  data/                         foods, recipes, sources, household
  runs/2027-01-02/              one folder per planned week
  tests/
  web/                          the page
```

### Claude Code details to know

Checked against the Claude Code docs on December 31, 2026:

- Project skills live in `.claude/skills/<name>/SKILL.md`, and subagents in `.claude/agents/`.
- Type `/plan-week` to run a skill. Claude can also load one when its description matches the request.
- The skills page doesn't describe one skill calling another directly. So the orchestrator should give Claude ordered steps, run scripts, and hand reading work to subagents.
- A subagent can have skills loaded at the start through its `skills` field. That doesn't work for a skill set to `disable-model-invocation: true`, so use that setting only on the two orchestrators.
- Keep each `SKILL.md` under 500 lines and move detail into supporting files.

Docs: https://code.claude.com/docs/en/skills and https://code.claude.com/docs/en/sub-agents

## 8. Starter files

`.claude/skills/plan-week/SKILL.md`

```markdown
---
name: plan-week
description: Plan a week of dinners from current grocery sales, build the cart, and compare stores.
argument-hint: "[start date] [calorie limit]"
disable-model-invocation: true
---

Run these steps in order. Save every result in runs/<start date>/.
Stop and report if a pass test fails twice.

1. Read data/household.json. Apply any changes in $ARGUMENTS.
2. Follow the find-stores skill. Reuse stores.json if it is under 30 days old.
3. Start one circular-reader subagent per store, in parallel. Skip stores whose
   saved prices are still valid on the start date.
4. Run the check-prices script. List any store with thin coverage.
5. Run the plan-dinners, build-cart and compare-stores scripts.
6. Follow the publish-plan skill.
7. Reply with the recommended store, the five dinners, the total, how much of it
   is estimated, and anything that could not be read.

Never invent a price, a recipe or a rating.
```

`.claude/agents/circular-reader.md`

```markdown
---
name: circular-reader
description: Reads one grocery store's current circular and regular prices and saves them as JSON.
skills:
  - read-circulars
---

You handle one store. Look for meat, poultry and fish first, then the other foods
in data/foods.json. Prefer the store's own site. If you use another site, record that.
Save only prices you saw on a page, with the link, dates, package size and any coupon
or limit. Return a short summary: number of prices, number of proteins, and gaps.
```

## 9. Data formats

**Food**

```json
{"id": "chicken", "name": "Chicken breast, boneless", "aisle": "p",
 "gramsPerCup": 140, "gramsEach": 200, "flags": "m",
 "kcalPer100g": 120, "proteinPer100g": 22.5, "fdcId": "171077"}
```

Flags: `m` meat, `k` pork, `b` beef, `f` fish, `h` shellfish, `d` dairy, `e` egg, `y` honey, `g` gluten, `n` nuts, `s` soy, `a` alcohol.

**Recipe:** title, cuisine, servings, minutes, main food, source (name, link, stars, votes), changes from the source, ingredients (food, quantity, unit, text, grams, counted), and steps.

**Price**

```json
{"food": "porktend", "price": 1.49, "grams": 453.6, "perLb": true, "kind": "sale",
 "validFrom": "2026-12-26", "validTo": "2027-01-01",
 "note": "Whole pork tenderloin, digital coupon", "url": "https://..."}
```

`kind` is `sale` for a dated ad price, `shelf` for a regular price, `area` for a price from another region, or `est` for a typical price used when nothing was found.

## 10. Build order

1. **Set up the repo.** Copy in the starter data. Write `CLAUDE.md` from section 3.
2. **Port the math to scripts, with tests.** Match the prototype before changing anything.
3. **Build `/plan-week` on saved prices.** Prove the flow works without touching the web.
4. **Add circular reading.** Start with Stop & Shop, whose own item list was readable, then ShopRite.
5. **Add `/grow-recipes`.** Work toward 200 in batches.
6. **Close the accuracy gaps.** Cup and piece weights, meat leanness, can sizes.
7. **Schedule it.** Run weekly, after the new ads start.

**Numbers the port should reproduce**

- Calories per serving for all 74 recipes, as saved in `recipes.json`
- The fit counts in section 2
- These totals, using the saved prices, the default household and the date December 31, 2026:

| Store | Total |
|---|---|
| Aldi | $40.04 |
| ShopRite | $43.99 |
| Stop & Shop | $53.99 |
| Acme | $56.08 |
| Lidl | $59.55 |
| Target | $64.18 |
| Whole Foods | $66.19 |
| Trader Joe's | $68.29 |

**USDA access:** request a free FoodData Central key and keep it in an environment variable, out of the repo. The shared demo key hit its hourly limit several times.

## 11. Decisions still open

1. **Language:** the prototype logic is JavaScript, so TypeScript is the shortest port. Python also works.
2. **Page or files:** keep the interactive page, or have `/plan-week` produce a plan and list each week?
3. **Your friend:** does he keep using the current page, or move to the new project?
4. **Sites that block reading:** skip those stores, enter prices by hand, or use a paid price source?
5. **Going public later:** review recipe and store site terms first. This was built for personal use only.

## Starter bundle

`dinner-planner-starter.zip` goes with this file:

- `data/recipes.json`, `foods.json`, `prices.json`, `source-candidates.json`
- `prototype/` with the page source. Run `python3 build_r.py`, then `python3 build.py`, to rebuild `index.html`. The first script prints "steps lack" notices for chicken thighs, cod and some pastas. Those are known false alarms.

**First prompt for Claude Code:** "Read dinner-planner-handoff.md. Set up the repo from section 7, copy in the starter data, and write CLAUDE.md from section 3. Then port the calorie and cart logic with tests that reproduce the numbers in section 10. Don't start on web reading yet."
