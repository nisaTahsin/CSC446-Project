# Owner: Rahma
"""Verify Node 3 blocking by shrinking Node 3 until Node 2 is forced to block.

Baseline never blocks (max inflow to Node 3 is under 1.0/ms vs. 1.71/ms capacity).
The stable rows block but stay stationary, so Little's Law is checkable at Node 2.
The overloaded row is unstable (Node 2's queue grows all run), so Little's Law
does not apply there; it is included to show the backpressure limit.

Run from the repo root:  python -m experiments.run_blocking_demo
"""
import config
from analysis.confidence import mean_ci
from experiments.run_baseline import littles_pct
from sim.network import run_replication

# (label, Node 3 buffer K, Node 3 threads)
SCENARIOS = [
    ("baseline: K=15, 4 threads", 15, 4),
    ("stable: K=3, 2 threads", 3, 2),
    ("stable: K=2, 2 threads", 2, 2),
    ("overloaded: K=15, 1 thread", 15, 1),
]


def ci(values, digits=3):
    m, h = mean_ci(values)
    return f"{m:.{digits}f} +/- {h:.{digits}f}"


def main():
    saved = (config.NODE3_BUFFER_SIZE, config.NODE3_SERVERS)
    try:
        for label, k, threads in SCENARIOS:
            config.NODE3_BUFFER_SIZE = k
            config.NODE3_SERVERS = threads
            reps = [run_replication(seed) for seed in config.SEEDS]
            print(f"\n=== {label} ===")
            print("Node 3 prob full:               ", ci([r["node3_prob_full"] for r in reps], 4))
            print("Node 2 completions blocked:     ", ci([r["node2_fraction_blocked"] for r in reps], 4))
            print("Node 2 utilization (with block):", ci([r["nodes"][2]["utilization"] for r in reps]))
            print("Node 2 utilization (excl block):", ci([r["node2_utilization_excl_blocked"] for r in reps]))
            print("Node 2 Lq:                      ", ci([r["nodes"][2]["Lq"] for r in reps]))
            print("Node 2 L:                       ", ci([r["nodes"][2]["L"] for r in reps]))
            print("Node 2 Little's Law diff (%):   ", ci([littles_pct(r["nodes"][2]) for r in reps], 2))
            print("Node 1 Lq:                      ", ci([r["nodes"][1]["Lq"] for r in reps]))
            print("Mean latency (ms):              ", ci([r["mean_latency"] for r in reps], 2))
            print("Throughput (packets/ms):        ", ci([r["throughput"] for r in reps], 4))
    finally:
        config.NODE3_BUFFER_SIZE, config.NODE3_SERVERS = saved


if __name__ == "__main__":
    main()