# Owner: Nisa
import numpy as np

from analysis.tdist import t_critical, two_sided_p


def paired_t_test(values_a, values_b, confidence=0.95):
    a = np.asarray(values_a, dtype=float)
    b = np.asarray(values_b, dtype=float)
    if a.shape != b.shape:
        raise ValueError("Paired samples must have the same length")
    n = len(a)
    if n < 2:
        raise ValueError("Need at least 2 pairs")

    d = a - b
    mean_d = float(d.mean())
    se = float(d.std(ddof=1) / np.sqrt(n))
    df = n - 1

    if se == 0.0:                      # degenerate case: identical differences
        if mean_d == 0.0:
            t_stat, p_value = 0.0, 1.0
        else:
            t_stat, p_value = float(np.copysign(np.inf, mean_d)), 0.0
        half_width = 0.0
    else:
        t_stat = mean_d / se
        p_value = two_sided_p(t_stat, df)
        half_width = t_critical(df, confidence) * se

    return {
        "mean_diff": mean_d,
        "ci_half_width": half_width,
        "t": t_stat,
        "df": df,
        "p_value": p_value,
    }
