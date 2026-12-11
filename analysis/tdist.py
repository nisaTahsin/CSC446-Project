# Owner: Rahma
"""Student t-distribution using only math + numpy (no scipy)."""
import math
import numpy as np


def _pdf_const(df):
    return math.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2)) / math.sqrt(df * math.pi)


def _area_0_to(x, df, n=20001):
    """Integral of the t pdf from 0 to x (Simpson's rule)."""
    if x == 0:
        return 0.0
    t = np.linspace(0.0, x, n)           # n must be odd
    y = _pdf_const(df) * (1 + t * t / df) ** (-(df + 1) / 2)
    h = t[1] - t[0]
    return float(h / 3 * (y[0] + y[-1] + 4 * y[1:-1:2].sum() + 2 * y[2:-1:2].sum()))


def two_sided_p(t_stat, df):
    """P(|T| > |t_stat|) for a t distribution with df degrees of freedom."""
    return max(0.0, 1.0 - 2.0 * _area_0_to(abs(t_stat), df))


def t_critical(df, confidence=0.95):
    """Two-sided critical value, found by bisection on the CDF."""
    target = confidence / 2                # area between 0 and the critical value
    lo, hi = 0.0, 100.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if _area_0_to(mid, df) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2