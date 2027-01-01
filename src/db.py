"""
Supabase client for recipes, meal ratings, and run persistence.
Reads SUPABASE_URL and SUPABASE_KEY from environment variables.
All functions degrade gracefully (return empty data) when credentials are absent.
"""

import json
import os
import re
from pathlib import Path

import requests

SUPABASE_URL = os.environ.get("SUPABASE_URL", "").rstrip("/")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "")


def _ok() -> bool:
    return bool(SUPABASE_URL and SUPABASE_KEY)


def _headers(prefer: str = "") -> dict:
    h = {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": "application/json",
    }
    if prefer:
        h["Prefer"] = prefer
    return h


def recipe_id(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:80]


def sync_recipes(recipes: list) -> int:
    if not _ok():
        return 0
    rows = [
        {
            "id": recipe_id(r["title"]),
            "name": r["title"],
            "cuisine": r.get("cuisine"),
            "source_url": (r.get("source") or {}).get("url"),
            "source_rating": (r.get("source") or {}).get("stars"),
            "source_votes": (r.get("source") or {}).get("votes"),
            "ingredients": r.get("ingredients"),
            "steps": r.get("steps"),
            "cal_per_portion": r.get("kcalPerServing"),
            "tags": [r["cuisine"]] if r.get("cuisine") else [],
        }
        for r in recipes
    ]
    resp = requests.post(
        f"{SUPABASE_URL}/rest/v1/recipes",
        headers=_headers("resolution=merge-duplicates,return=minimal"),
        json=rows,
        timeout=20,
    )
    resp.raise_for_status()
    return len(rows)


def get_ratings(recipe_slug: str) -> list:
    if not _ok():
        return []
    resp = requests.get(
        f"{SUPABASE_URL}/rest/v1/meal_ratings",
        headers=_headers(),
        params={"recipe_id": f"eq.{recipe_slug}", "order": "cooked_on.desc"},
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json()


def add_rating(recipe_slug: str, rating: int, notes: str,
               would_make_again: bool, cooked_on: str) -> dict:
    if not _ok():
        return {}
    resp = requests.post(
        f"{SUPABASE_URL}/rest/v1/meal_ratings",
        headers=_headers("return=representation"),
        json={
            "recipe_id": recipe_slug,
            "rating": rating,
            "notes": notes,
            "would_make_again": would_make_again,
            "cooked_on": cooked_on,
        },
        timeout=10,
    )
    resp.raise_for_status()
    data = resp.json()
    return data[0] if data else {}


def delete_rating(rating_id: int) -> None:
    if not _ok():
        return
    resp = requests.delete(
        f"{SUPABASE_URL}/rest/v1/meal_ratings",
        headers=_headers(),
        params={"id": f"eq.{rating_id}"},
        timeout=10,
    )
    resp.raise_for_status()


def all_ratings() -> list:
    if not _ok():
        return []
    resp = requests.get(
        f"{SUPABASE_URL}/rest/v1/meal_ratings",
        headers=_headers(),
        params={"select": "*,recipes(name,cuisine)", "order": "cooked_on.desc"},
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json()


# ── Run persistence ───────────────────────────────────────────────────────────

def save_run(run_date: str, comparison: dict) -> None:
    if not _ok():
        return
    requests.post(
        f"{SUPABASE_URL}/rest/v1/run_plans",
        headers=_headers("resolution=merge-duplicates,return=minimal"),
        json={"run_date": run_date, "comparison": comparison},
        timeout=20,
    ).raise_for_status()


def save_price_file(run_date: str, store_id: str, data: dict) -> None:
    if not _ok():
        return
    requests.post(
        f"{SUPABASE_URL}/rest/v1/run_prices",
        headers=_headers("resolution=merge-duplicates,return=minimal"),
        json={"run_date": run_date, "store_id": store_id, "data": data},
        timeout=15,
    ).raise_for_status()


def list_run_dates() -> list:
    if not _ok():
        return []
    resp = requests.get(
        f"{SUPABASE_URL}/rest/v1/run_plans",
        headers=_headers(),
        params={"select": "run_date", "order": "run_date.desc"},
        timeout=10,
    )
    resp.raise_for_status()
    return [row["run_date"] for row in resp.json()]


def restore_runs(runs_dir: Path) -> int:
    """Write any runs stored in Supabase to local disk. Returns count of files written."""
    if not _ok():
        return 0

    written = 0

    resp = requests.get(
        f"{SUPABASE_URL}/rest/v1/run_plans",
        headers=_headers(),
        params={"select": "run_date,comparison", "order": "run_date.desc"},
        timeout=20,
    )
    resp.raise_for_status()
    for row in resp.json():
        path = runs_dir / row["run_date"] / "comparison.json"
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(row["comparison"]), encoding="utf-8")
            written += 1

    resp = requests.get(
        f"{SUPABASE_URL}/rest/v1/run_prices",
        headers=_headers(),
        params={"select": "run_date,store_id,data"},
        timeout=20,
    )
    resp.raise_for_status()
    for row in resp.json():
        path = runs_dir / row["run_date"] / "prices" / f"{row['store_id']}.json"
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(row["data"]), encoding="utf-8")
            written += 1

    return written
