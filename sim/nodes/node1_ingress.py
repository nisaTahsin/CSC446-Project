# Owner: Nisa (arrivals, service times); Rahma (bug fixes)
import math
import random

import config
from sim.node import Node
from sim.packet import Packet


class Node1(Node):
    def __init__(self, scheduler, warmup_time=0, measurement_duration=None,
                 baseline_rate=config.NODE1_BASELINE_RATE, peak_rate=config.NODE1_PEAK_RATE, departure_callback=None, seed=None):
        # separate streams so arrivals and service times never interleave (CRN)
        self.arrival_rng = random.Random(f"{seed}-arrivals")
        self.service_rng = random.Random(f"{seed}-service")

        self.warmup_time = warmup_time
        self.measurement_duration = measurement_duration
        self.end_time = warmup_time + measurement_duration

        self.baseline_rate = baseline_rate
        self.peak_rate = peak_rate

        self.packet_id = 0
        self.scheduler = scheduler

        super().__init__(
            node_id=1,
            servers=config.NODE1_SERVERS,
            service_dist=self.lognormal_service_times,
            departure_callback=departure_callback,
        )

    # lognormal service times with mean 4 ms and stddev 1.2 ms
    def lognormal_service_times(self):
        mean = config.NODE1_SERVICE_MEAN  # mean = 4.0
        stddev = config.NODE1_SERVICE_STDDEV
        sigma2 = math.log((stddev / mean) ** 2 + 1.0)
        mu = math.log(mean) - sigma2 / 2.0
        return self.service_rng.lognormvariate(mu, math.sqrt(sigma2))

    # non-homogeneous Poisson arrival rate at a given time
    def arrival_rate(self, current_time):
        # constant baseline while warming up
        if current_time < self.warmup_time:
            return self.baseline_rate

        frac = (current_time - self.warmup_time) / self.measurement_duration

        # linear increase to peak over the first half of the measurement window
        if frac < 0.5:
            return self.baseline_rate + (self.peak_rate - self.baseline_rate) * (frac / 0.5)
        # stay at peak for the next quarter
        if frac < 0.75:
            return self.peak_rate
        # linear decrease over the last quarter
        return self.peak_rate - (self.peak_rate - self.baseline_rate) * ((frac - 0.75) / 0.25)

    # thinning: propose a candidate arrival at the peak rate
    def generate_arrivals(self):
        u = self.arrival_rng.random()
        interarrival_time = -math.log(u) / self.peak_rate
        if self.scheduler.current_time + interarrival_time > self.end_time:
            return
        self.scheduler.schedule(interarrival_time, self.process_candidate)

    # accept or reject the candidate
    def process_candidate(self):
        current_time = self.scheduler.current_time
        acceptance_prob = self.arrival_rate(current_time) / self.peak_rate
        if self.arrival_rng.random() < acceptance_prob:
            packet = Packet(self.packet_id, current_time)
            self.packet_id += 1
            self.arrive(packet, self.scheduler)
        self.generate_arrivals()      # always schedule the next candidate

    def start_arrivals(self):
        self.generate_arrivals()
