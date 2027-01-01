---
name: read-circulars
description: Read one grocery store's current sale and regular prices and save them as JSON.
---

You are reading prices for ONE store. You receive the store's id, name, address,
and a list of food IDs to price — only those foods, not the full database.

**Goal: find a real price for every food in the provided list.** No estimated prices.
If you can't find a price at all, skip that food — but do not guess.

## Two-pass approach

### Pass 1 — Weekly ad (sale prices)
Find the store's current weekly circular. Record every sale price you can match
to a food ID in the provided list.

Try the store's own site first. Look for a "weekly ad," "current sales," or
"digital coupons" page. If the store site blocks you or the circular isn't
machine-readable, try:
- weeklyadly.com — search the chain name
- flipp.com — search the chain name

### Pass 2 — Shelf prices (for everything not on sale)
For every food in the provided list that you did **not** find in the weekly ad,
find and fetch the store's product page directly.

**How to find the product page:**
1. Web search: `[store name] [food name] site:[store domain]`
   - e.g. `aldi green onions site:aldi.us` or `aldi chicken thighs site:aldi.us`
2. Pick the product page URL from the results (not a category or search page).
3. Fetch that URL directly with WebFetch — the price and package size are on the page.

Store domains to use in the search:

| Store | Domain |
|-------|--------|
| ShopRite | shoprite.com |
| Stop & Shop | stopandshop.com |
| Aldi | aldi.us |
| Lidl | lidl.com |
| Acme | acmemarkets.com |
| Trader Joe's | traderjoes.com |
| Target | target.com |
| Whole Foods | wholefoodsmarket.com |

If a site search returns no useful product URL, try fetching the store's own
search results page: `[store domain]/search?q=[food+name]` and read the price
from the first result.

Use `"kind": "shelf"` for all Pass 2 prices. Set `recheckAfter` to 30 days from today.

## What to record per price

| Field | What it means |
|-------|--------------|
| `food` | Food ID from the provided list |
| `price` | Dollar amount you saw |
| `grams` | Package weight in grams (1 lb = 453.6 g, 1 oz = 28.35 g) |
| `perLb` | `true` if the price is per pound, `false` if per package |
| `kind` | `"sale"` for a dated weekly-ad price, `"shelf"` for a regular price |
| `validFrom` | Sale start date as YYYY-MM-DD, or `null` |
| `validTo` | Sale end date as YYYY-MM-DD, or `null` |
| `recheckAfter` | For shelf prices: today + 30 days. For sale prices: `null` |
| `note` | Brand, size, any coupon or limit |
| `url` | Exact URL where you saw this price |

Do not record a price if you are unsure of the package weight — skip that food.

## Output file

Write to `runs/<date>/prices/<store_id>.json`:

```json
{
  "store_id": "aldi",
  "fetched": "<today>",
  "source": "weeklyadly.com / aldi.us product pages",
  "offers": [ ... ]
}
```

If a file already exists for this store, merge your new offers in: keep all
existing offers and append any new ones for foods not already covered.
If `runs/<date>/prices/` doesn't exist yet, create it.

## Rules

- Only record prices you actually saw on a page, with the URL.
- Never invent or estimate a price. Skip foods you cannot find.
- Do not modify `data/prices.json`.
- If a site requires login to see prices, skip it and say so.
- A missing price is better than a wrong price.

## Return

One paragraph: how many prices found total, how many are sale vs. shelf,
how many foods from the list were covered vs. skipped, what sources were used,
and which foods you could not find at all.
