# Owner: Nisa
import random

import config
from sim.node import Node

class Node4(Node):
    def __init__(self, departure_callback=None, seed=None):
        self.rng = random.Random(seed)
        
        super().__init__(
            node_id = 4,
            servers = config.NODE4_SERVERS,
            service_dist = self.weibull_service_times,
            departure_callback = departure_callback
        )

    # generates weibull distribution service times with shape 1.5, scale 6ms
    def weibull_service_times(self):
        return self.rng.weibullvariate(config.NODE4_WEIBULL_BETA, config.NODE4_WEIBULL_ALPHA)
