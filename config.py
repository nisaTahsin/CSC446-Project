# Simulation configuration

# Time settings (milliseconds)
WARMUP_TIME = 1000       # Placeholder until Welch's method is implemented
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
