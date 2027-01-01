"""
FastAPI server for the Dinner Planner web UI.

Run with:
    uvicorn src.server:app --reload --port 8000
"""

import asyncio
import datetime
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import AsyncGenerator

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from src import db

ROOT = Path(__file__).parent.parent

# On Railway: set PLANNER_PERSIST=/mnt/planner and mount a volume there.
# Locally: defaults to the project root (no change in behaviour).
_persist_val = os.environ.get("PLANNER_PERSIST", "").strip()
_PERSIST = Path(_persist_val) if _persist_val else ROOT
RUNS = _PERSIST / "runs"
DATA = _PERSIST / "data"

app = FastAPI(title="Dinner Planner")


@app.on_event("startup")
def _seed_persistent_dir():
    """Seed PLANNER_PERSIST/data from bundled defaults on first run."""
    DATA.mkdir(parents=True, exist_ok=True)
    RUNS.mkdir(parents=True, exist_ok=True)
    bundled = ROOT / "data"
    if bundled != DATA:
        for src in bundled.iterdir():
            dst = DATA / src.name
            if not dst.exists():
                shutil.copy2(src, dst)

    recipes_path = DATA / "recipes.json"
    if recipes_path.exists():
        try:
            with open(recipes_path) as f:
                db.sync_recipes(json.load(f))
        except Exception:
            pass

    try:
        db.restore_runs(RUNS)
    except Exception:
        pass


# ── Helpers ──────────────────────────────────────────────────────────────────

def _latest_run() -> str | None:
    dates = sorted(
        (d.name for d in RUNS.iterdir() if d.is_dir() and (d / "comparison.json").exists()),
        reverse=True,
    )
    return dates[0] if dates else None


def _load_plan(run_date: str) -> dict:
    path = RUNS / run_date / "comparison.json"
    if not path.exists():
        try:
            db.restore_runs(RUNS)
        except Exception:
            pass
    if not path.exists():
        raise HTTPException(404, f"No plan for {run_date}")
    with open(path) as f:
        return json.load(f)


async def _run_pipeline(run_date: str) -> tuple[bool, str]:
    proc = await asyncio.create_subprocess_exec(
        sys.executable, "-m", "src.write_plan", "--date", run_date,
        cwd=str(ROOT),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
    )
    out, _ = await proc.communicate()
    return proc.returncode == 0, out.decode("utf-8", errors="replace")


async def _run_and_save(run_date: str) -> tuple[bool, str]:
    ok, out = await _run_pipeline(run_date)
    if ok:
        comp_path = RUNS / run_date / "comparison.json"
        if comp_path.exists():
            try:
                with open(comp_path) as f:
                    db.save_run(run_date, json.load(f))
            except Exception:
                pass
    return ok, out


# ── API routes ────────────────────────────────────────────────────────────────

@app.get("/api/recipes")
def get_recipes():
    with open(DATA / "recipes.json") as f:
        return json.load(f)


@app.get("/api/runs")
def list_runs():
    local = {d.name for d in RUNS.iterdir() if d.is_dir() and (d / "comparison.json").exists()}
    try:
        remote = set(db.list_run_dates())
    except Exception:
        remote = set()
    dates = sorted(local | remote, reverse=True)
    return {"runs": dates, "latest": dates[0] if dates else None}


@app.get("/api/plan/{run_date}")
def get_plan(run_date: str):
    return _load_plan(run_date)


@app.post("/api/plan/{run_date}/refresh")
async def refresh_plan(run_date: str):
    ok, output = await _run_and_save(run_date)
    if not ok:
        raise HTTPException(500, f"Pipeline failed: {output}")
    return _load_plan(run_date)


@app.get("/api/plan/{run_date}/refresh-prices")
async def refresh_prices(run_date: str):
    """
    SSE stream that:
    1. Runs the pipeline to get per-store carts.
    2. Spawns fetch_prices agents (one per store) via ThreadPoolExecutor.
    3. Streams progress events as stores complete.
    4. Re-runs the pipeline and emits the final plan.
    """
    async def event_stream() -> AsyncGenerator[str, None]:
        def sse(payload: dict) -> str:
            return f"data: {json.dumps(payload)}\n\n"

        yield sse({"type": "status", "message": "Running baseline pipeline…"})

        ok, out = await _run_and_save(run_date)
        if not ok:
            yield sse({"type": "error", "message": f"Pipeline failed: {out}"})
            return

        yield sse({"type": "status", "message": "Launching store agents…"})

        # Run fetch_prices in a thread so we don't block the event loop.
        queue: asyncio.Queue = asyncio.Queue()
        loop = asyncio.get_event_loop()

        def on_start(store_id: str, store_name: str):
            loop.call_soon_threadsafe(
                queue.put_nowait,
                {"type": "agent_start", "store_id": store_id, "store_name": store_name},
            )

        def on_done(store_id: str, store_name: str, summary: str):
            loop.call_soon_threadsafe(
                queue.put_nowait,
                {"type": "agent_done", "store_id": store_id, "store_name": store_name,
                 "summary": summary},
            )

        def on_error(store_id: str, store_name: str, error: str):
            loop.call_soon_threadsafe(
                queue.put_nowait,
                {"type": "agent_error", "store_id": store_id, "store_name": store_name,
                 "error": error},
            )

        SENTINEL = object()

        def run_all():
            from src.fetch_prices import fetch_all_prices
            try:
                fetch_all_prices(
                    run_date,
                    on_store_start=on_start,
                    on_store_done=on_done,
                    max_workers=8,
                )
            except Exception as exc:
                loop.call_soon_threadsafe(queue.put_nowait, {"type": "error", "message": str(exc)})
            finally:
                loop.call_soon_threadsafe(queue.put_nowait, SENTINEL)

        thread_future = loop.run_in_executor(None, run_all)

        while True:
            try:
                item = await asyncio.wait_for(queue.get(), timeout=15.0)
            except asyncio.TimeoutError:
                yield ": keep-alive\n\n"
                continue
            if item is SENTINEL:
                break
            yield sse(item)

        await thread_future

        prices_dir = RUNS / run_date / "prices"
        if prices_dir.exists():
            for pf in prices_dir.glob("*.json"):
                try:
                    with open(pf) as f:
                        db.save_price_file(run_date, pf.stem, json.load(f))
                except Exception:
                    pass

        yield sse({"type": "status", "message": "Running final pipeline…"})
        ok, out = await _run_and_save(run_date)
        if not ok:
            yield sse({"type": "error", "message": f"Final pipeline failed: {out}"})
            return

        plan = _load_plan(run_date)
        yield sse({"type": "done", "plan": plan})

    return StreamingResponse(event_stream(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


# ── Household ─────────────────────────────────────────────────────────────────

@app.get("/api/household")
def get_household():
    with open(DATA / "household.json") as f:
        return json.load(f)


@app.put("/api/household")
async def update_household(data: dict):
    with open(DATA / "household.json", "w") as f:
        json.dump(data, f, indent=2)
    latest = _latest_run()
    if latest:
        ok, out = await _run_and_save(latest)
        if ok:
            return _load_plan(latest)
        raise HTTPException(500, f"Pipeline failed: {out}")
    return data


# ── Sales ─────────────────────────────────────────────────────────────────────

@app.get("/api/plan/{run_date}/sales")
def get_sales(run_date: str):
    prices_dir = RUNS / run_date / "prices"
    if not prices_dir.exists():
        return {"stores": []}
    with open(DATA / "foods.json") as f:
        foods = {food["id"]: food for food in json.load(f)}
    with open(DATA / "prices.json") as f:
        store_names = {s["id"]: s["name"] for s in json.load(f)["stores"]}
    stores = []
    for price_file in sorted(prices_dir.glob("*.json")):
        with open(price_file) as f:
            d = json.load(f)
        sid = d.get("store_id", price_file.stem)
        sales = []
        for offer in d.get("offers", []):
            if offer.get("kind") != "sale":
                continue
            fid = offer.get("food", "")
            food = foods.get(fid, {})
            sales.append({
                "food_id": fid,
                "food_name": food.get("name", fid),
                "price": offer.get("price"),
                "perLb": offer.get("perLb", False),
                "grams": offer.get("grams"),
                "validFrom": offer.get("validFrom"),
                "validTo": offer.get("validTo"),
                "note": offer.get("note", ""),
            })
        if sales:
            stores.append({
                "store_id": sid,
                "store_name": store_names.get(sid, sid),
                "sales": sorted(sales, key=lambda x: x["food_name"]),
            })
    return {"stores": stores}


# ── Ratings ───────────────────────────────────────────────────────────────────

@app.get("/api/ratings")
def get_all_ratings():
    try:
        return db.all_ratings()
    except Exception:
        return []


@app.get("/api/ratings/{recipe_id}")
def get_recipe_ratings(recipe_id: str):
    try:
        return db.get_ratings(recipe_id)
    except Exception:
        return []


@app.post("/api/ratings")
def create_rating(data: dict):
    today = str(datetime.date.today())
    return db.add_rating(
        recipe_slug=data["recipe_id"],
        rating=int(data["rating"]),
        notes=data.get("notes", ""),
        would_make_again=bool(data.get("would_make_again", True)),
        cooked_on=data.get("cooked_on", today),
    )


@app.delete("/api/ratings/{rating_id}")
def remove_rating(rating_id: int):
    db.delete_rating(rating_id)
    return {"ok": True}


# ── Static files (must be last) ───────────────────────────────────────────────

app.mount("/", StaticFiles(directory=str(ROOT / "static"), html=True), name="static")
