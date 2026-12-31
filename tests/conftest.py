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
