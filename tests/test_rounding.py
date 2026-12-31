from src.rounding import round_ingredient


def test_lb_meat_rounds_to_half_pound():
    # 1.75 lb chicken, scale 1.0, h=1 → oz=28, big=True, step=8 → stp(28,8)=32oz
    r = round_ingredient({"qty": 1.75, "unit": "lb", "grams": 793.8}, 1.0, 1.0, "p", "chicken")
    assert r["unit"] == "oz"
    assert r["qty"] == 32


def test_lb_meat_smaller_scale():
    # 1.75 lb chicken, scale 0.5 → target oz=14, step=8 → stp(14,8)=16oz=1lb
    r = round_ingredient({"qty": 1.75, "unit": "lb", "grams": 793.8}, 0.5, 1.0, "p", "chicken")
    assert r["unit"] == "oz"
    assert r["qty"] == 16


def test_cup_half():
    # 1C cream, scale 0.5 → 0.5C → near([.25,1/3,.5,2/3,.75,1], 0.5) = 0.5
    r = round_ingredient({"qty": 1.0, "unit": "C", "grams": 238.0}, 0.5, 1.0, "f", "cream")
    assert r["unit"] == "C"
    assert r["qty"] == 0.5


def test_teaspoon_rounds_to_standard():
    r = round_ingredient({"qty": 1.0, "unit": "t", "grams": 5.0}, 1.0, 1.0, "sp", "sp")
    assert r["unit"] == "t"
    assert r["qty"] == 1.0


def test_can_whole():
    r = round_ingredient({"qty": 1.0, "unit": "can", "grams": 400.0}, 1.0, 1.0, "s", "bean")
    assert r["unit"] == "can"
    assert r["qty"] == 1.0


def test_zero_scale():
    r = round_ingredient({"qty": 1.0, "unit": "t", "grams": 5.0}, 0.0, 1.0, "sp", "sp")
    assert r["qty"] == 0
    assert r["grams"] == 0


def test_tablespoon_converts_to_cup():
    # 12T at scale 1.0 → t=36 tsp, t>=11 → cups mode: k=36/48=0.75 → near CUPS=0.75
    r = round_ingredient({"qty": 12.0, "unit": "T", "grams": 170.0}, 1.0, 1.0, "s", "flour")
    assert r["unit"] == "C"
    assert r["qty"] == 0.75


def test_grams_scale_with_rounded_oz():
    # 1.75lb chicken, scale=1.0 → 32oz. grams = base_per_oz * 32
    r = round_ingredient({"qty": 1.75, "unit": "lb", "grams": 793.8}, 1.0, 1.0, "p", "chicken")
    base_per_oz = 793.8 / (1.75 * 16)
    assert abs(r["grams"] - base_per_oz * 32) < 0.5
