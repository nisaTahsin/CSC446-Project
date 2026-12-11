# Owner: Rahma
from analysis.confidence import mean_ci


def test_mean_ci_matches_hand_calculation():
    m, half = mean_ci([1, 2, 3, 4, 5, 6, 7, 8])
    assert abs(m - 4.5) < 1e-9
    assert abs(half - 2.0478) < 0.01