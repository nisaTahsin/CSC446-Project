# Owner: Nisa
# Sink does not have serveres or service time, so generic Node code cannot be used

class Node8:
    def __init__(self):
        self.node_id = 8
        self.arrivals = 0
        self.total_latency = 0.0
        self.latency_samples = []

    # Handle packets arriving at sink
    def arrive(self, packet, scheduler):

        # mark packet as having arrived at sink and finished system
        current_time = scheduler.current_time
        packet.enter_node(self.node_id)
        packet.finish_system(current_time)

        # Update end to end latency 
        self.total_latency += packet.total_time_in_system
        self.latency_samples.append(packet.total_time_in_system)
        self.arrivals += 1

    def sink_statistics(self):
        if self.arrivals == 0:
            return {
                "completed_packets": 0,
                "average_latency": 0.0
            }

        return {
            "completed_packets": self.arrivals,
            "average_latency": self.total_latency / self.arrivals
        }

    