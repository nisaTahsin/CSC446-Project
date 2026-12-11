# Owner: Rahma
"""Baseline: 8 replications, 95% CIs, Little's Law.
Run from the repo root:  python -m experiments.run_baseline
"""
import csv
import os

import config
from analysis.confidence import mean_ci
from sim.network import run_replication


def littles_pct(node_stats):
    """% difference between time-average L and lambda * W for one node."""
    L = node_stats["L"]
    if L == 0:
        return 0.0
    return 100.0 * (L - node_stats["arrival_rate"] * node_stats["W"]) / L


def main():
    reps = [run_replication(seed) for seed in config.SEEDS]
    rows = []

    def show(label, values, digits=4):
        m, h = mean_ci(values)
        print(f"{label:<40}{m:.{digits}f} +/- {h:.{digits}f}")
        rows.append([label, m, h])

    print(f"{len(reps)} replications, 95% CI (t, {len(reps) - 1} df)\n")
    show("Throughput (packets/ms)", [r["throughput"] for r in reps])
    show("Mean latency (ms)", [r["mean_latency"] for r in reps], 2)
    show("P99 latency (ms)", [r["p99_latency"] for r in reps], 2)
    show("Node 3 prob full (time fraction)", [r["node3_prob_full"] for r in reps])
    show("Node 2 fraction of completions blocked", [r["node2_fraction_blocked"] for r in reps])

    print("\nPer node")
    for nid in sorted(reps[0]["nodes"]):
        print(f"-- Node {nid}")
        show("  utilization", [r["nodes"][nid]["utilization"] for r in reps], 3)
        show("  avg queue length Lq", [r["nodes"][nid]["Lq"] for r in reps], 3)
        show("  avg time in node W (ms)", [r["nodes"][nid]["W"] for r in reps], 2)
        show("  Little's Law diff (%)", [littles_pct(r["nodes"][nid]) for r in reps], 2)

    os.makedirs("results", exist_ok=True)
    with open("results/baseline_summary.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["metric", "mean", "ci_half_width"])
        w.writerows(rows)
    print("\nSaved results/baseline_summary.csv")


if __name__ == "__main__":
    main()