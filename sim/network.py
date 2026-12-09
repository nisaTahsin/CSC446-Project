"""Wires the 8 nodes together and runs one replication.  Owner: <name>

Topology:
  1 -> 2 -(90%)-> 3 -(60%)-> 4 -> 7 -> 8
            \\            \\-(40%)-> 5 -> 7
             -(10%)-> 6 --------------> 7
"""
import random

import numpy as np

import config
from scheduler import Scheduler
from sim.nodes.node1_ingress import Node1
from sim.nodes.node2_dpi import DPINode
from sim.nodes.node3_balancer import LoadBalancerNode
from sim.nodes.node4_cluster_a import Node4
from sim.nodes.node5_cluster_b import make_node5
from sim.nodes.node6_quarantine import Node6
from sim.nodes.node7_database import make_node7
from sim.nodes.node8_sink import Node8


def build_network(seed, extra_servers=None, warmup=config.WARMUP_TIME,
                  duration=config.MEASUREMENT_DURATION):
    """extra_servers: {node_id: n_extra}, used by the upgrade experiments."""
    s = Scheduler()
    sub = lambda k: seed * 100 + k            # a distinct stream for each component

    sink = Node8()
    send_to_sink = lambda p: sink.arrive(p, s)

    node7 = make_node7(np.random.default_rng(sub(7)), send_to_sink)
    to7 = lambda p: node7.arrive(p, s)
    node4 = Node4(departure_callback=to7, seed=sub(4))
    node5 = make_node5(np.random.default_rng(sub(5)), to7)
    node6 = Node6(departure_callback=to7, seed=sub(6))

    # Node 3 -> 4 (60%) or 5 (40%)
    rng_lb = random.Random(sub(33))
    def after_node3(p):
        dest = node4 if rng_lb.random() < config.NODE3_NODE4_PROBABILITY else node5
        dest.arrive(p, s)

    rng3 = np.random.default_rng(sub(3))
    node3 = LoadBalancerNode(
        3, config.NODE3_SERVERS,
        lambda: rng3.triangular(config.NODE3_SERVICE_MIN, config.NODE3_SERVICE_MODE,
                                config.NODE3_SERVICE_MAX),
        config.NODE3_BUFFER_SIZE, after_node3)

    # Node 2 -> 3 (90%) or 6 (10%); only the route to Node 3 can block
    rng_dpi = random.Random(sub(22))
    route_dpi = lambda p: node6 if rng_dpi.random() < config.NODE2_SUSPECT_PROBABILITY else node3
    rng2 = np.random.default_rng(sub(2))
    node2 = DPINode(
        2, config.NODE2_SERVERS,
        lambda: rng2.exponential(1.0 / config.NODE2_SERVICE_RATE),
        route_dpi, node3)

    node1 = Node1(
        scheduler=s, warmup_time=warmup, measurement_duration=duration,
        baseline_rate=config.NODE1_BASELINE_RATE, peak_rate=config.NODE1_PEAK_RATE,
        departure_callback=lambda p: node2.arrive(p, s), seed=sub(1))

    nodes = {1: node1, 2: node2, 3: node3, 4: node4, 5: node5, 6: node6, 7: node7}
    for nid, extra in (extra_servers or {}).items():
        nodes[nid].servers += extra            # upgrade: more servers at that node
    return s, nodes, sink, node1


def _reset(nodes, sink, now):
    """Throw away warm-up statistics but keep the system state."""
    for n in nodes.values():
        n.update_statistics(now)
        n.arrivals = n.departures = 0
        n.total_waiting_time = n.total_service_time = 0.0
        n.queue_area = n.population_area = n.busy_area = 0.0
        if isinstance(n, DPINode):
            n.blocked_area = n.total_blocked_time = 0.0
            n.completions_blocked = 0
        if isinstance(n, LoadBalancerNode):
            n.full_area = 0.0
    sink.arrivals = 0
    sink.total_latency = 0.0
    sink.latency_samples.clear()


def _summarize(nodes, sink, now, since):
    T = now - since
    lat = np.array(sink.latency_samples)
    out = {
        "throughput": sink.arrivals / T,                       # packets per ms
        "mean_latency": float(lat.mean()) if len(lat) else 0.0,
        "p99_latency": float(np.percentile(lat, 99)) if len(lat) else 0.0,
        "nodes": {},
    }
    for nid, n in nodes.items():
        n.update_statistics(now)
        time_in_node = n.total_waiting_time + n.total_service_time
        if isinstance(n, DPINode):
            time_in_node += n.total_blocked_time               # blocked time counts for Node 2
        out["nodes"][nid] = {
            "utilization": n.busy_area / (n.servers * T),
            "Lq": n.queue_area / T,
            "L": n.population_area / T,
            "arrival_rate": n.arrivals / T,
            "W": time_in_node / n.departures if n.departures else 0.0,
            "departures": n.departures,
        }
    n2, n3 = nodes[2], nodes[3]
    completions = n2.departures + n2.blocked_cores
    out["node2_utilization_excl_blocked"] = (n2.busy_area - n2.blocked_area) / (n2.servers * T)
    out["node2_fraction_blocked"] = n2.completions_blocked / completions if completions else 0.0
    out["node3_prob_full"] = n3.full_area / T
    return out


def run_replication(seed, extra_servers=None, warmup=config.WARMUP_TIME,
                    duration=config.MEASUREMENT_DURATION):
    s, nodes, sink, node1 = build_network(seed, extra_servers, warmup, duration)
    s.schedule_at(warmup, lambda: _reset(nodes, sink, s.current_time))
    node1.start_arrivals()
    s.run(until=node1.end_time)
    return _summarize(nodes, sink, node1.end_time, warmup)
