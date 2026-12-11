"""Re-run the MSER-5 warm-up pilot and save mser5_warmup.json.

Run from the repo root:  python -m experiments.run_warmup
"""
import config
from mser5_warmup import run_mser5_pilot

if __name__ == "__main__":
    run_mser5_pilot()
    detected = config.load_warmup_time()
    print(f"MSER-5 warm-up: {detected:.0f} ms; "
          f"used by experiments: {max(detected, config.WARMUP_FLOOR):.0f} ms")