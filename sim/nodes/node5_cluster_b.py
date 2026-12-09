"""Node 5: GPU Cluster B (G/G/3, Erlang-3).  Owner: <name>"""
import config
from sim.node import Node


def make_node5(rng, departure_callback=None, servers=config.NODE5_SERVERS):
    k, mean = config.NODE5_ERLANG_K, config.NODE5_ERLANG_MEAN
    # Erlang-k = gamma(k, mean/k): k phases, total mean = `mean`
    service = lambda: rng.gamma(k, mean / k)
    return Node(5, servers, service, departure_callback)
