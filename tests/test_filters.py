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
