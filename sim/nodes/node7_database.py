"""Node 7: Database ingestion (G/G/4, Uniform).  Owner: <name>"""
import config
from sim.node import Node


def make_node7(rng, departure_callback=None, servers=config.NODE7_SERVERS):
    lo, hi = config.NODE7_SERVICE_MIN, config.NODE7_SERVICE_MAX
    service = lambda: rng.uniform(lo, hi)
    return Node(7, servers, service, departure_callback)
