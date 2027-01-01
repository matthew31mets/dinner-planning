"""
Runs the read-circulars skill for each store using the Anthropic API.
Implements web_search, web_fetch, write_file, read_file as tool handlers.
"""

import json
import os
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Callable

import anthropic
import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).parent.parent
SKILL_PATH = ROOT / ".claude" / "skills" / "read-circulars" / "SKILL.md"

_persist_val = os.environ.get("PLANNER_PERSIST", "").strip()
_PERSIST = Path(_persist_val) if _persist_val else ROOT
RUNS = _PERSIST / "runs"
DATA = _PERSIST / "data"

TOOLS = [
    {
        "name": "web_search",
        "description": "Search the web. Returns a JSON list of {title, url, snippet}.",
        "input_schema": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
        },
    },
    {
        "name": "web_fetch",
        "description": "Fetch a URL. Returns the page text (first 6000 chars).",
        "input_schema": {
            "type": "object",
            "properties": {"url": {"type": "string"}},
            "required": ["url"],
        },
    },
    {
        "name": "write_file",
        "description": "Write text content to a file path.",
        "input_schema": {
            "type": "object",
            "properties": {
                "file_path": {"type": "string"},
                "content": {"type": "string"},
            },
            "required": ["file_path", "content"],
        },
    },
    {
        "name": "read_file",
        "description": "Read a file by path. Returns its text content.",
        "input_schema": {
            "type": "object",
            "properties": {"file_path": {"type": "string"}},
            "required": ["file_path"],
        },
    },
]

_UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"


def _web_search(query: str) -> str:
    try:
        resp = requests.get(
            "https://html.duckduckgo.com/html/",
            params={"q": query},
            headers={"User-Agent": _UA},
            timeout=15,
        )
        soup = BeautifulSoup(resp.text, "html.parser")
        results = []
        for div in soup.select(".result")[:8]:
            a = div.select_one(".result__a")
            snip = div.select_one(".result__snippet")
            url_span = div.select_one(".result__url")
            if a:
                results.append({
                    "title": a.get_text(strip=True),
                    "url": a.get("href", url_span.get_text(strip=True) if url_span else ""),
                    "snippet": snip.get_text(strip=True) if snip else "",
                })
        return json.dumps(results)
    except Exception as e:
        return json.dumps({"error": str(e)})


def _web_fetch(url: str) -> str:
    try:
        resp = requests.get(url, headers={"User-Agent": _UA}, timeout=20, allow_redirects=True)
        soup = BeautifulSoup(resp.text, "html.parser")
        for tag in soup(["script", "style", "nav", "header", "footer", "iframe", "aside"]):
            tag.decompose()
        return soup.get_text(separator="\n", strip=True)[:6000]
    except Exception as e:
        return f"Error fetching {url}: {e}"


def _write_file(file_path: str, content: str) -> str:
    resolved = (_PERSIST / file_path).resolve()
    if not str(resolved).startswith(str(_PERSIST.resolve())):
        return "Error: path outside project root"
    resolved.parent.mkdir(parents=True, exist_ok=True)
    resolved.write_text(content, encoding="utf-8")
    return f"Written {len(content)} bytes to {file_path}"


def _read_file(file_path: str) -> str:
    # Check _PERSIST first (mutable data, runs), then ROOT (bundled read-only files).
    for base in (_PERSIST, ROOT):
        candidate = (base / file_path).resolve()
        if str(candidate).startswith(str(base.resolve())) and candidate.exists():
            return candidate.read_text(encoding="utf-8")[:8000]
    return f"File not found: {file_path}"


def _execute_tool(name: str, inputs: dict) -> str:
    if name == "web_search":
        return _web_search(inputs["query"])
    if name == "web_fetch":
        return _web_fetch(inputs["url"])
    if name == "write_file":
        return _write_file(inputs["file_path"], inputs["content"])
    if name == "read_file":
        return _read_file(inputs["file_path"])
    return f"Unknown tool: {name}"


def run_store_agent(
    store: dict,
    food_list: list[tuple[str, str]],
    run_date: str,
    on_progress: Callable[[str], None] | None = None,
) -> str:
    """Run the read-circulars skill for one store. Returns the agent's summary."""
    client = anthropic.Anthropic()
    skill_text = SKILL_PATH.read_text(encoding="utf-8")

    foods_str = "\n".join(f"- {fid}: {fname}" for fid, fname in food_list)
    prompt = (
        f"Run the read-circulars skill for this store.\n\n"
        f"Store id: {store['id']}\n"
        f"Store name: {store['name']}\n"
        f"Address: {store.get('where', '')}\n\n"
        f"Foods to price ({len(food_list)} items):\n{foods_str}\n\n"
        f"Run date: {run_date}\n"
        f"Output file: runs/{run_date}/prices/{store['id']}.json\n\n"
        f"If a price file already exists for this store, merge: keep existing offers "
        f"and add new ones for foods not already covered."
    )

    messages = [{"role": "user", "content": prompt}]

    for _ in range(20):
        resp = client.messages.create(
            model="claude-haiku-4-5-20251001",
            system=skill_text,
            messages=messages,
            tools=TOOLS,
            max_tokens=4096,
        )

        messages.append({"role": "assistant", "content": resp.content})

        if resp.stop_reason == "end_turn":
            summary = next(
                (b.text for b in resp.content if hasattr(b, "text")), "Done"
            )
            if on_progress:
                on_progress(summary)
            return summary

        if resp.stop_reason != "tool_use":
            break

        tool_results = []
        for block in resp.content:
            if block.type == "tool_use":
                result = _execute_tool(block.name, block.input)
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": result,
                })

        messages.append({"role": "user", "content": tool_results})

    return "Agent finished"


def fetch_all_prices(
    run_date: str,
    on_store_start: Callable[[str, str], None] | None = None,
    on_store_done: Callable[[str, str, str], None] | None = None,
    max_workers: int = 4,
) -> None:
    """
    Fetch prices for all 8 stores in parallel.
    Reads per-store cart food lists from runs/<date>/comparison.json.
    """
    with open(DATA / "prices.json") as f:
        prices_data = json.load(f)
    stores = {s["id"]: s for s in prices_data["stores"]}

    comp_file = RUNS / run_date / "comparison.json"
    if not comp_file.exists():
        raise FileNotFoundError(f"No comparison.json for {run_date}. Run the pipeline first.")
    with open(comp_file) as f:
        comp = json.load(f)

    with open(DATA / "foods.json") as f:
        foods_index = {food["id"]: food["name"] for food in json.load(f)}

    per_store: dict[str, list[tuple[str, str]]] = {}
    for ranked in comp["ranked"]:
        sid = ranked["store_id"]
        food_ids = sorted({line["food_id"] for line in ranked["cart"]})
        per_store[sid] = [(fid, foods_index.get(fid, fid)) for fid in food_ids]

    def _run_one(store_id: str):
        store = stores.get(store_id)
        if not store:
            return store_id, "Store not found"
        if on_store_start:
            on_store_start(store_id, store["name"])
        food_list = per_store.get(store_id, [])
        summary = run_store_agent(store, food_list, run_date)
        if on_store_done:
            on_store_done(store_id, store["name"], summary)
        return store_id, summary

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = {pool.submit(_run_one, sid): sid for sid in per_store}
        for fut in as_completed(futures):
            fut.result()
