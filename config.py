# Simulation configuration
import json
import os

# Time settings (milliseconds)
# WARMUP_TIME is read from welch_warmup.json, which the Welch pilot writes.
# Until that file exists, it falls back to 0.0.
MEASUREMENT_DURATION = 48000

def load_warmup_time_from_welch_result():
    # Return the warm-up time saved by the Welch pilot, or 0.0 if no result exists yet
    if not os.path.exists(WELCH_RESULT_PATH):
        return 0.0
    with open(WELCH_RESULT_PATH) as result_file:
        return float(json.load(result_file)["warmup_time"])


# Random seed
EXPERIMENT_SEED = 3


# Node 1: Ingress Edge Router
NODE1_SERVERS = 3
NODE1_BASELINE_RATE = 0.4
NODE1_PEAK_RATE = 0.7
NODE1_SERVICE_MEAN = 4.0
NODE1_SERVICE_STDDEV = 1.2


# Node 2: DPI / Firewall
NODE2_SERVERS = 2
NODE2_SERVICE_RATE = 0.5
NODE2_CLEAN_PROBABILITY = 0.90
NODE2_SUSPECT_PROBABILITY = 0.10


# Node 3: Central Load Balancer
NODE3_SERVERS = 4
NODE3_BUFFER_SIZE = 15
NODE3_SERVICE_MIN = 1.0
NODE3_SERVICE_MODE = 2.0
NODE3_SERVICE_MAX = 4.0
NODE3_NODE4_PROBABILITY = 0.60
NODE3_NODE5_PROBABILITY = 0.40


# Node 4: CPU Cluster A
NODE4_SERVERS = 5
NODE4_WEIBULL_ALPHA = 1.5
NODE4_WEIBULL_BETA = 6.0


# Node 5: GPU Cluster B
NODE5_SERVERS = 3
NODE5_ERLANG_K = 3
NODE5_ERLANG_MEAN = 8.0


# Node 6: Security Quarantine
NODE6_SERVERS = 1
NODE6_GAMMA_ALPHA = 2.0
NODE6_GAMMA_BETA = 5.0


# Node 7: Database Ingestion
NODE7_SERVERS = 4
NODE7_SERVICE_MIN = 2.0
NODE7_SERVICE_MAX = 5.0


# Replications (same seeds are reused for every design: CRN)
N_REPLICATIONS = 8
SEEDS = [11, 22, 33, 44, 55, 66, 77, 88]


# Welch warm-up pilot (see welch_warmup.py)
WELCH_RESULT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "welch_warmup.json")
WELCH_PILOT_SEEDS = list(range(1001, 1011))   # kept disjoint from SEEDS
WELCH_PILOT_HORIZON = 60000.0                 # ms; several times the expected warm-up
WELCH_MIN_DEPARTURES_PER_WINDOW = 50          # sets the window length
WELCH_WARMUP_MARGIN = 1.2                     # safety factor on the detected warm-up

# Welch's method: primary settings
WELCH_HALF_WIDTH_DIVISOR = 8                  # smoothing half-width = windows / this
WELCH_TOLERANCE = 0.02                        # relative band around the plateau

# Sensitivity grid: other settings checked on the same data
WELCH_HALF_WIDTH_DIVISOR_OPTIONS = [16, 8, 4]
WELCH_TOLERANCE_OPTIONS = [0.01, 0.02, 0.05]

# MSER-5 cross-check
WELCH_MSER_BATCH_SIZE = 5
WELCH_MSER_SEARCH_FRACTION = 0.5              # search only the first half of the batches

# Agreement checks (warnings only)
WELCH_MAX_METHOD_GAP_FRACTION = 0.10          # Welch and MSER-5 disagreement, share of windows
WELCH_MAX_SENSITIVITY_SPREAD_FRACTION = 0.10  # sensitivity spread, share of windows


# Warm-up length, read from the Welch result file (placeholder 0.0 until it exists)
WARMUP_TIME = load_warmup_time_from_welch_result()
