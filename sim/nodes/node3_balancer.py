"""Node 3: finite-buffer load balancer (M/G/s/K).  Owner: <name>

K counts every packet in the node (in service + waiting). Upstream nodes must
call has_room() before sending; if the node is full they hold the packet
(manufacturing blocking) and register with block().
"""
from collections import deque
from sim.node import Node


class LoadBalancerNode(Node):
    def __init__(self, node_id, servers, service_dist, capacity,
                 departure_callback=None):
        super().__init__(node_id, servers, service_dist, departure_callback)
        self.capacity = capacity
        self.blocked = deque()      # FIFO of (upstream_node, packet)
        self.full_area = 0.0        # time spent with population == K

    def population(self):
        return len(self.waiting_queue) + self.busy_servers

    def has_room(self):
        # blocked packets go first, so nobody jumps the FIFO
        return self.population() < self.capacity and not self.blocked

    def block(self, upstream, packet):
        self.blocked.append((upstream, packet))

    def update_statistics(self, current_time):
        elapsed = current_time - self.last_update
        if self.population() >= self.capacity:
            self.full_area += elapsed
        super().update_statistics(current_time)

    def arrive(self, packet, scheduler):
        if self.population() >= self.capacity:
            raise RuntimeError("Node 3 is full: sender must check has_room() first")
        super().arrive(packet, scheduler)

    def complete_service(self, packet, scheduler):
        result = super().complete_service(packet, scheduler)
        # a slot just opened: release the longest-blocked upstream core
        if self.blocked and self.population() < self.capacity:
            upstream, blocked_packet = self.blocked.popleft()
            upstream.unblock(blocked_packet, scheduler)
        return result

    def get_statistics(self, current_time):
        stats = super().get_statistics(current_time)
        stats["prob_full"] = self.full_area / current_time if current_time > 0 else 0.0
        return stats