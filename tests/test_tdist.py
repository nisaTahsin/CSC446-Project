# Owner: Rahma
from analysis.tdist import t_critical, two_sided_p


def test_known_values():
    assert abs(t_critical(7) - 2.3646) < 1e-3       # 95%, 7 df
    assert abs(two_sided_p(2.3646, 7) - 0.05) < 1e-3
    assert abs(t_critical(7, 0.99) - 3.4995) < 1e-3