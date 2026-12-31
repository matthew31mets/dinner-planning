from src.calories import source_calories, cook_recipe


def test_source_calories_match_stored(recipes, foods):
    """source_calories() must reproduce kcalPerServing for all 74 recipes."""
    for r in recipes:
        expected = r["kcalPerServing"]
        got = source_calories(r, foods)
        assert abs(got - expected) < 1.0, (
            f"{r['title']}: expected {expected}, got {got:.1f}"
        )


def test_fit_count_at_550(recipes, foods, default_household):
    """73 of 74 recipes fit at 550 cal (from handoff doc section 2)."""
    fitted = [r for r in recipes if cook_recipe(r, foods, default_household) is not None]
    assert len(fitted) == 73


def test_fit_count_at_500(recipes, foods, default_household):
    """72 of 74 recipes fit at 500 cal."""
    h = {**default_household, "calLimit": 500}
    fitted = [r for r in recipes if cook_recipe(r, foods, h) is not None]
    assert len(fitted) == 72


def test_fit_count_at_400(recipes, foods, default_household):
    """45 of 74 recipes fit at 400 cal."""
    h = {**default_household, "calLimit": 400}
    fitted = [r for r in recipes if cook_recipe(r, foods, h) is not None]
    assert len(fitted) == 45


def test_fit_count_at_350(recipes, foods, default_household):
    """36 of 74 recipes fit at 350 cal."""
    h = {**default_household, "calLimit": 350}
    fitted = [r for r in recipes if cook_recipe(r, foods, h) is not None]
    assert len(fitted) == 36


def test_fitted_calories_within_limit(recipes, foods, default_household):
    """Every fitted recipe must be in [75%, 100%] of the calorie limit."""
    low = default_household["calLimit"] * 0.75
    high = default_household["calLimit"]
    for r in recipes:
        result = cook_recipe(r, foods, default_household)
        if result is not None:
            assert low <= result["kcal"] <= high + 0.5, (
                f"{r['title']}: {result['kcal']:.1f} outside [{low:.0f}, {high}]"
            )
