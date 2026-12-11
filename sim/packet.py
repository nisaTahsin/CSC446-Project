# Owner: Nisa
class Packet:
    def __init__(self, packet_id, arrival_time):
        self.packet_id = packet_id
        self.system_arrival_time = arrival_time # Time packet first arrives in system
        self.current_node = None
        self.waiting_time = 0.0 # Cumulative time spent waiting in queues
        self.service_time = 0.0  # Cumulative time spent being processed
        self.departure_time = None # Time packet leaves the entire network
        self.routing_history = []  # Nodes visited by this packet
        self.service_times = {}    # node_id -> pre-drawn service time (for CRN)

    def enter_node(self, node_id):
        self.current_node = node_id
        self.routing_history.append(node_id)

    def finish_system(self, departure_time):
        self.departure_time = departure_time

    @property
    def total_time_in_system(self):
        if self.departure_time is None:
            return None
        return self.departure_time - self.system_arrival_time
