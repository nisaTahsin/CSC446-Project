# Owner: Rahma
"""Print every report table as markdown and save all per-run data.

Run from the repo root:
    python -m experiments.report_tables > results/report_tables.md
Per-run data for every scenario is also written to results/per_run_stats.csv.
"""
import csv
import os
import sys

import numpy as np

import config
from analysis.confidence import mean_ci
from analysis.littles_law import littles_law
from analysis.ttest import paired_t_test
from experiments.run_upgrades import DESIGNS, PROPOSED, REFERENCE
from sim.network import run_replication

PEAK_RATES = [0.4, 0.5, 0.6, 0.7]
ROWS = []


def pm(values, d=3):
    m, h = mean_ci(values)
    return f"{m:.{d}f} ± {h:.{d}f}"


def fmt_p(p):
    return "< 0.0001" if p < 1e-4 else f"{p:.4f}"


def run(scenario, seed, extra_servers=None):
    """One replication; also records its row for the per-run CSV."""
    r = run_replication(seed, extra_servers=extra_servers)
    row = {
        "scenario": scenario,
        "seed": seed,
        "throughput": r["throughput"],
        "mean_latency": r["mean_latency"],
        "p99_latency": r["p99_latency"],
        "node3_prob_full": r["node3_prob_full"],
        "node2_blocked": r["node2_fraction_blocked"],
    }
    for n, st in r["nodes"].items():
        row[f"util_{n}"] = st["utilization"]
        row[f"Lq_{n}"] = st["Lq"]
    ROWS.append(row)
    return r


def baseline_tables():
    reps = [run("baseline", s) for s in config.SEEDS]
    nodes = sorted(reps[0]["nodes"])

    print("### Per-run system statistics (baseline)\n")
    print("| Run | Seed | Throughput (packets/ms) | Mean latency (ms) | P99 latency (ms) | Node 3 P(full) | Node 2 completions blocked |")
    print("|---|---|---|---|---|---|---|")
    for i, (s, r) in enumerate(zip(config.SEEDS, reps), 1):
        print(f"| {i} | {s} | {r['throughput']:.4f} | {r['mean_latency']:.2f} | {r['p99_latency']:.2f} | {r['node3_prob_full']:.4f} | {r['node2_fraction_blocked']:.4f} |")
    print(f"| **Mean ± CI** | | {pm([r['throughput'] for r in reps], 4)} | {pm([r['mean_latency'] for r in reps], 2)} | {pm([r['p99_latency'] for r in reps], 2)} | {pm([r['node3_prob_full'] for r in reps], 4)} | {pm([r['node2_fraction_blocked'] for r in reps], 4)} |")

    for key, title in (("utilization", "utilization"), ("Lq", "average queue length Lq")):
        print(f"\n### Per-run {title} by node (baseline)\n")
        print("| Run | " + " | ".join(f"Node {n}" for n in nodes) + " |")
        print("|---|" + "---|" * len(nodes))
        for i, r in enumerate(reps, 1):
            print(f"| {i} | " + " | ".join(f"{r['nodes'][n][key]:.3f}" for n in nodes) + " |")

    print("\n### Per-node summary, mean ± 95% CI over 8 runs (baseline)\n")
    print("| Node | Utilization | Lq | L | λ (packets/ms) | W (ms) | λW | Little's Law diff (%) |")
    print("|---|---|---|---|---|---|---|---|")
    for n in nodes:
        ll = [littles_law(r["nodes"][n]) for r in reps]
        print(f"| {n} | {pm([r['nodes'][n]['utilization'] for r in reps])} | {pm([r['nodes'][n]['Lq'] for r in reps])} | {pm([x['L'] for x in ll])} | {pm([x['lambda'] for x in ll], 4)} | {pm([x['W'] for x in ll], 2)} | {pm([x['lambda_W'] for x in ll])} | {pm([x['pct_diff'] for x in ll], 2)} |")


def arrival_sweep():
    saved = config.NODE1_PEAK_RATE
    print("\n### Effect of the peak arrival rate (baseline rate stays at 0.4 packets/ms)\n")
    print("| Peak rate (packets/ms) | Throughput (packets/ms) | Mean latency (ms) | P99 latency (ms) | Node 1 utilization | Node 6 utilization | Node 6 W (ms) | Node 3 P(full) |")
    print("|---|---|---|---|---|---|---|---|")
    try:
        for peak in PEAK_RATES:
            config.NODE1_PEAK_RATE = peak
            reps = [run(f"peak {peak}", s) for s in config.SEEDS]
            print(f"| {peak} | {pm([r['throughput'] for r in reps], 4)} | {pm([r['mean_latency'] for r in reps], 2)} | {pm([r['p99_latency'] for r in reps], 2)} | {pm([r['nodes'][1]['utilization'] for r in reps])} | {pm([r['nodes'][6]['utilization'] for r in reps])} | {pm([r['nodes'][6]['W'] for r in reps], 2)} | {pm([r['node3_prob_full'] for r in reps], 4)} |")
    finally:
        config.NODE1_PEAK_RATE = saved


def upgrade_tables():
    p99 = {name: [run(name, s, extra)["p99_latency"] for s in config.SEEDS]
           for name, extra in DESIGNS.items()}
    names = list(DESIGNS)
    alts = [n for n in names if n not in (REFERENCE, PROPOSED)]
    k = len(alts)

    print("\n### Per-run P99 latency (ms) by design\n")
    print("| Run | Seed | " + " | ".join(names) + " |")
    print("|---|---|" + "---|" * len(names))
    for i, s in enumerate(config.SEEDS):
        print(f"| {i + 1} | {s} | " + " | ".join(f"{p99[n][i]:.2f}" for n in names) + " |")
    print("| **Mean ± CI** | | " + " | ".join(pm(p99[n], 2) for n in names) + " |")

    print("\n### Per-run differences d = alternative − proposed (ms)\n")
    print("| Run | Seed | " + " | ".join(alts) + " |")
    print("|---|---|" + "---|" * len(alts))
    for i, s in enumerate(config.SEEDS):
        print(f"| {i + 1} | {s} | " + " | ".join(f"{p99[a][i] - p99[PROPOSED][i]:.2f}" for a in alts) + " |")

    print(f"\n### Paired t-tests vs. proposed (df = {len(config.SEEDS) - 1}, Bonferroni over {k} comparisons)\n")
    print("| Alternative | Mean d (ms) | SD of d (ms) | t | p (raw) | p (Bonferroni) | Adjusted CI for d (ms) |")
    print("|---|---|---|---|---|---|---|")
    for a in alts:
        r = paired_t_test(p99[a], p99[PROPOSED], confidence=1 - 0.05 / k)
        diffs = np.array(p99[a]) - np.array(p99[PROPOSED])
        lo = r["mean_diff"] - r["ci_half_width"]
        hi = r["mean_diff"] + r["ci_half_width"]
        print(f"| {a} | {r['mean_diff']:.2f} | {diffs.std(ddof=1):.2f} | {r['t']:.2f} | {fmt_p(r['p_value'])} | {fmt_p(min(1.0, r['p_value'] * k))} | [{lo:.2f}, {hi:.2f}] |")


def main():
    baseline_tables()
    arrival_sweep()
    upgrade_tables()
    os.makedirs("results", exist_ok=True)
    with open("results/per_run_stats.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(ROWS[0].keys()))
        w.writeheader()
        w.writerows(ROWS)
    print("Wrote results/per_run_stats.csv", file=sys.stderr)


if __name__ == "__main__":
    main()