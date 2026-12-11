import config
from sim.network import run_replication


def main():
    # Warm-up comes from config.WARMUP_TIME (MSER-5 result file, with a floor).
    # To redo the pilot:  python -m experiments.run_warmup
    r = run_replication(seed=config.EXPERIMENT_SEED, warmup=config.WARMUP_TIME,
                        duration=config.MEASUREMENT_DURATION)
    print(f"Warm-up used: {config.WARMUP_TIME:.0f} ms")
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