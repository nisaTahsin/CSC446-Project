# Owner: Rahma
import numpy as np
from sim.nodes.node5_cluster_b import make_node5
from sim.nodes.node7_database import make_node7


def mean_of(node, n=100_000):
    return np.mean([node.service_dist() for _ in range(n)])


def test_node5_erlang_total_mean_is_8ms():
    node = make_node5(np.random.default_rng(1))
    assert abs(mean_of(node) - 8.0) < 0.1


def test_node7_uniform_mean_is_3_5ms():
    node = make_node7(np.random.default_rng(1))
    assert abs(mean_of(node) - 3.5) < 0.05
