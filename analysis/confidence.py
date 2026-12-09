"""Confidence intervals across independent replications."""
import numpy as np
from scipy import stats


def mean_ci(values, confidence=0.95):
    """Return (mean, half_width) using a t-interval (n-1 degrees of freedom)."""
    x = np.asarray(values, dtype=float)
    n = len(x)
    m = float(x.mean())
    if n < 2:
        return m, 0.0
    t = stats.t.ppf(0.5 + confidence / 2, n - 1)
    return m, float(t * x.std(ddof=1) / np.sqrt(n))