"""Capacity planning: paired t-tests of +2-server upgrade designs (CRN).

The difference is d = alternative - proposed on P99 latency, so d > 0 means
the proposed design has lower P99 latency.

Run from the repo root:  python -m experiments.run_capacity
"""
import csv
import os

import config
from analysis.confidence import mean_ci
from analysis.ttest import paired_t_test
from sim.network import run_replication

REFERENCE = "No upgrade (reference)"
PROPOSED = "Proposed: +1 N1, +1 N6"

# Each design maps node_id -> number of extra servers (total extra = 2)
DESIGNS = {
    REFERENCE: {},
    PROPOSED: {1: 1, 6: 1},
    "Alt A: +1 N1, +1 N5": {1: 1, 5: 1},
    "Alt B: +1 N1, +1 N2": {1: 1, 2: 1},
    "Alt C: +1 N1, +1 N7": {1: 1, 7: 1},
    "Alt D: +1 N2, +1 N6": {2: 1, 6: 1},
    "Alt E: +2 N1": {1: 2},
}


def main():
    # Same seeds for every design, so replication i shares its arrival stream
    p99 = {}
    for name, extra in DESIGNS.items():
        reps = [run_replication(seed, extra_servers=extra) for seed in config.SEEDS]
        p99[name] = [r["p99_latency"] for r in reps]
        m, h = mean_ci(p99[name], 0.95)
        print(f"{name:<28} P99 = {m:8.2f} +/- {h:.2f} ms")

    alternatives = [n for n in DESIGNS if n not in (REFERENCE, PROPOSED)]
    k = len(alternatives)                       # for Bonferroni correction

    print(f"\nPaired t-tests vs. proposed (d = alt - proposed, df = "
          f"{len(config.SEEDS) - 1}, Bonferroni k = {k})\n")
    header = f"{'Alternative':<22}{'mean d (ms)':>12}{'95% CI':>22}{'t':>8}{'p':>9}{'p_bonf':>9}  Verdict"
    print(header)
    print("-" * len(header))

    rows = []
    for name in alternatives:
        res = paired_t_test(p99[name], p99[PROPOSED], confidence=0.95)
        lo = res["mean_diff"] - res["ci_half_width"]
        hi = res["mean_diff"] + res["ci_half_width"]
        p_bonf = min(1.0, res["p_value"] * k)

        if lo > 0:
            verdict = "proposed lower P99"
        elif hi < 0:
            verdict = "alternative lower P99"
        else:
            verdict = "no significant difference"

        ci_str = f"[{lo:.2f}, {hi:.2f}]"
        print(f"{name:<22}{res['mean_diff']:>12.2f}{ci_str:>22}"
              f"{res['t']:>8.2f}{res['p_value']:>9.4f}{p_bonf:>9.4f}  {verdict}")
        rows.append([name, res["mean_diff"], res["ci_half_width"], res["t"],
                     res["df"], res["p_value"], p_bonf, verdict])

    os.makedirs("results", exist_ok=True)
    with open("results/capacity_paired_tests.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["alternative", "mean_diff_ms", "ci_half_width", "t", "df",
                    "p_value", "p_bonferroni", "verdict"])
        w.writerows(rows)
    print("\nSaved results/capacity_paired_tests.csv")


if __name__ == "__main__":
    main()
