from scheduler import Scheduler
from sim.packet import Packet
from sim.nodes.node2_dpi import DPINode
from sim.nodes.node3_balancer import LoadBalancerNode


def test_node2_blocks_when_node3_full():
    s, done = Scheduler(), []
    # tiny Node 3: 1 server, K=2, slow (10 ms); fast Node 2 (1 ms, 2 cores)
    n3 = LoadBalancerNode(3, 1, lambda: 10.0, capacity=2,
                          departure_callback=done.append)
    n2 = DPINode(2, 2, lambda: 1.0, route=lambda p: n3, balancer=n3)

    for i in range(4):
        n2.arrive(Packet(i, 0.0), s)

    s.run(until=5)                        # p0, p1 filled Node 3; p2, p3 stuck
    assert n3.population() == 2
    assert n2.blocked_cores == 2 and n2.busy_servers == 2

    s.run()                               # everything drains
    assert len(done) == 4
    assert n2.blocked_cores == 0
    assert n2.completions_blocked == 2
    assert n2.total_blocked_time > 0