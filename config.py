# Simulation configuration
import json
import os

# Time settings (milliseconds)
WARMUP_TIME = 0.0
MEASUREMENT_DURATION = 48000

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

# MSER-5 warm-up pilot
MSER5_RESULT_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "mser5_warmup.json"
)

# Seperate seeds for MSER-5 to avoid correlation with the main experiment seeds
MSER5_PILOT_SEEDS = [101, 202, 303, 404, 505, 111, 222, 333, 444, 555]
MSER5_PILOT_HORIZON = 60000.0  # ms

MSER5_MIN_DEPARTURES_PER_WINDOW = 50
MSER5_BATCH_SIZE = 5

# Only search the first half of the batches
MSER5_SEARCH_FRACTION = 0.5

# Safety margin applied to detected warm-up
MSER5_WARMUP_MARGIN = 1.2


def load_warmup_time():
    if not os.path.exists(MSER5_RESULT_PATH):
        return 0.0

    with open(MSER5_RESULT_PATH) as result_file:
        return float(json.load(result_file)["warmup_time"])


# Warm-up: MSER-5 pilot result, but never below a conservative floor.
# MSER-5 found no detectable bias; an earlier Welch pilot flattened at about 4.5-5.5 s.
WARMUP_FLOOR = 6000.0  # ms
WARMUP_TIME = max(load_warmup_time(), WARMUP_FLOOR)