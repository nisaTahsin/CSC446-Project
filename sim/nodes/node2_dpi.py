"""Node 2: DPI / firewall with manufacturing blocking.  Owner: <name>

route(packet) must return the destination node object (Node 3 or Node 6).
A core that finishes a packet bound for a full Node 3 keeps the packet and
stays busy until Node 3 releases it via unblock().
"""
from sim.node import Node


class DPINode(Node):
    def __init__(self, node_id, servers, service_dist, route, balancer):
        super().__init__(node_id, servers, service_dist)
        self.route = route
        self.balancer = balancer
        self.blocked_cores = 0           # cores holding a finished packet right now
        self.blocked_area = 0.0          # core-time spent blocked
        self.total_blocked_time = 0.0    # per-packet blocked time, summed
        self.completions_blocked = 0
        self._blocked_since = {}         # packet_id -> time blocking started

    def update_statistics(self, current_time):
        elapsed = current_time - self.last_update
        self.blocked_area += self.blocked_cores * elapsed
        super().update_statistics(current_time)

    def complete_service(self, packet, scheduler):
        now = scheduler.current_time
        self.update_statistics(now)
        dest = self.route(packet)
        if dest is self.balancer and not self.balancer.has_room():
            self.blocked_cores += 1
            self.completions_blocked += 1
            self._blocked_since[packet.packet_id] = now
            self.balancer.block(self, packet)
            return packet                 # core stays busy, packet held
        self._finish(packet, dest, scheduler)
        return packet

    def unblock(self, packet, scheduler):
        """Called by Node 3 when a slot opens for this held packet."""
        now = scheduler.current_time
        self.update_statistics(now)
        self.blocked_cores -= 1
        self.total_blocked_time += now - self._blocked_since.pop(packet.packet_id)
        self._finish(packet, self.balancer, scheduler)

    def _finish(self, packet, dest, scheduler):
        self.busy_servers -= 1
        self.departures += 1
        if self.waiting_queue:
            nxt, entry_time = self.waiting_queue.popleft()
            self.start_service(nxt, scheduler, entry_time)
        dest.arrive(packet, scheduler)

    def get_statistics(self, current_time):
        stats = super().get_statistics(current_time)
        t = current_time
        completions = self.departures + self.blocked_cores
        stats["utilization_excl_blocked"] = (
            (self.busy_area - self.blocked_area) / (self.servers * t) if t > 0 else 0.0)
        stats["fraction_completions_blocked"] = (
            self.completions_blocked / completions if completions else 0.0)
        stats["total_blocked_time"] = self.total_blocked_time
        return stats