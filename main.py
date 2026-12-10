import json
import os
import sys

import config
from sim.network import run_replication
from mser5_warmup import run_mser5_pilot

# If warmup time has previously been saved, read that instead of running pilot again
def read_saved_warmup_time():
    if not os.path.exists(config.MSER5_RESULT_PATH):
        return None

    with open(config.MSER5_RESULT_PATH) as result_file:
        return float(json.load(result_file)["warmup_time"])

def main():
    # Run the MSER-5 warm-up pilot to determine the warm-up time
    warmup_time = read_saved_warmup_time()
    if warmup_time is None:
        run_mser5_pilot()
        warmup_time = config.WARMUP_TIME

    r = run_replication(seed=config.EXPERIMENT_SEED, warmup=warmup_time, duration=config.MEASUREMENT_DURATION)
    print(f"Throughput:   {r['throughput']:.4f} packets/ms")
    print(f"Mean latency: {r['mean_latency']:.2f} ms")
    print(f"P99 latency:  {r['p99_latency']:.2f} ms")
    print(f"Node 3 full:  {r['node3_prob_full']:.4f} of the time")
    print(f"Node 2 completions blocked: {r['node2_fraction_blocked']:.4f}")
    print("\nnode  util    Lq       L        lambda   W")
    for nid, st in r["nodes"].items():
        print(f"{nid:>4}  {st['utilization']:.3f}  {st['Lq']:7.3f}  {st['L']:7.3f}  "
              f"{st['arrival_rate']:.4f}  {st['W']:.2f}")


if __name__ == "__main__":
    main()
