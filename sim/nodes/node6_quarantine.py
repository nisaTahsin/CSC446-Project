import random

from sim.node import Node

class Node6(Node):
    def __init__(self, departure_callback=None, seed=None):
        self.rng = random.Random(seed)

        super().__init__(
            node_id = 6,
            servers = 1,
            service_dist = self.gamma_service_times,
            departure_callback = departure_callback
        )

    def gamma_service_times(self):
        return self.rng.gammavariate(2.0, 5.0)