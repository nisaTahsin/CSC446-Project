# Owner: Rahma
from analysis.littles_law import littles_law


def test_exact_when_L_equals_lambda_W():
    r = littles_law({"L": 2.0, "arrival_rate": 0.5, "W": 4.0})
    assert abs(r["pct_diff"]) < 1e-9


def test_reports_percent_gap():
    r = littles_law({"L": 2.0, "arrival_rate": 0.5, "W": 3.0})   # lambda*W = 1.5
    assert abs(r["pct_diff"] - 25.0) < 1e-9