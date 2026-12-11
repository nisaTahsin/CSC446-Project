# Owner: Rahma
import math

import pytest

from analysis.ttest import paired_t_test

X = [10, 12, 14, 16]
Y = [9, 10, 11, 12]


def test_matches_hand_calculation():
    # d = X - Y = [1, 2, 3, 4]: mean 2.5, sd sqrt(5/3), se sqrt(5/12), t = sqrt(15), df = 3
    r = paired_t_test(X, Y)
    assert abs(r["mean_diff"] - 2.5) < 1e-12
    assert r["df"] == 3
    assert abs(r["t"] - math.sqrt(15)) < 1e-9
    assert abs(r["p_value"] - 0.0304) < 2e-3        # two-sided p for t = 3.873, df = 3
    assert abs(r["ci_half_width"] - 2.054) < 0.01   # t(0.975, 3 df) = 3.1824


def test_sign_is_a_minus_b():
    r = paired_t_test(X, Y)
    assert r["mean_diff"] > 0 and r["t"] > 0
    flipped = paired_t_test(Y, X)
    assert flipped["mean_diff"] < 0 and flipped["t"] < 0
    assert abs(flipped["p_value"] - r["p_value"]) < 1e-12


def test_no_difference_gives_p_of_one():
    r = paired_t_test([1, 2, 3, 4], [1, 2, 3, 4])
    assert r["mean_diff"] == 0 and r["p_value"] == 1.0


def test_constant_nonzero_difference_is_infinitely_significant():
    r = paired_t_test([3, 4, 5, 6], [1, 2, 3, 4])
    assert r["mean_diff"] == 2 and r["t"] == math.inf and r["p_value"] == 0.0


def test_rejects_bad_input():
    with pytest.raises(ValueError):
        paired_t_test([1, 2, 3], [1, 2])
    with pytest.raises(ValueError):
        paired_t_test([1], [2])