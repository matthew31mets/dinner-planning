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
