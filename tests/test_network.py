# Owner: Rahma
from sim.network import run_replication


def test_runs_and_is_reproducible():
    a = run_replication(seed=1, warmup=500, duration=5000)
    b = run_replication(seed=1, warmup=500, duration=5000)
    assert a["throughput"] > 0
    assert a["throughput"] == b["throughput"]
    assert a["p99_latency"] == b["p99_latency"]
