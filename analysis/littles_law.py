# Owner: Rahma
"""Little's Law check (L = lambda * W) per node."""
from analysis.confidence import mean_ci


def littles_law(node_stats):
    """node_stats: one node's dict from run_replication(...)["nodes"][node_id].

    Returns L (time-average number in node), lambda (arrivals per ms),
    W (mean time in node, ms), lambda*W, and the % difference (L - lambda*W) / L.
    For Node 2, W already includes blocked time (see sim/network.py).
    """
    L = node_stats["L"]
    lam = node_stats["arrival_rate"]
    W = node_stats["W"]
    pct = 100.0 * (L - lam * W) / L if L else 0.0
    return {"L": L, "lambda": lam, "W": W, "lambda_W": lam * W, "pct_diff": pct}


def littles_pct(node_stats):
    return littles_law(node_stats)["pct_diff"]


def littles_table(reps):
    """reps: list of run_replication() results.
    Returns {node_id: {metric: (mean, 95% CI half-width)}} across replications."""
    table = {}
    for nid in sorted(reps[0]["nodes"]):
        per_rep = [littles_law(r["nodes"][nid]) for r in reps]
        table[nid] = {k: mean_ci([p[k] for p in per_rep]) for k in per_rep[0]}
    return table