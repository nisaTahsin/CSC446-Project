import math
import random

from sim.node import Node
from sim.packet import Packet


class Node1(Node):
    def __init__(self, scheduler, warmup_time=0, measurement_duration=None, 
                baseline_rate=0.4, peak_rate=0.7, departure_callback=None, seed=None):

                self.rng = random.Random(seed)
                self.warmup_time = warmup_time
                self.measurement_duration = measurement_duration
                self.end_time = warmup_time + measurement_duration
                
                self.baseline_rate = baseline_rate
                self.peak_rate = peak_rate
                
                self.packet_id = 0
                self.scheduler = scheduler

                super().__init__(
                    node_id = 1,
                    servers = 3,
                    service_dist = self.lognormal_service_times,
                    departure_callback = departure_callback
                )


# generates lognormal distribution service times with mean 4ms and stddev 1.2ms
def lognormal_service_times():
    mean = 4 # in ms
    stddev = 1.2 # in ms

    sigma2 = math.log((stddev / mean) ** 2 + 1.0)
    mu = math.log(mean) - sigma2 / 2.0

    return self.rng.lognormvariate(mu, math.sqrt(sigma2))

# determines non-homogenous poisson arrival rate at given point in time
def arrival_rate(self, current_time):

    # constant baseline while warming up
    if current_time < self.warmup_time:
        return self.baseline_rate

    time_elapsed = current_time - self.warmup_time
    time_elapsed_fraction = time_elapsed / self.measurement_duration

    # linear increase to peak rate over first half of measurement duration
    if (time_elapsed_fraction) < 0.5:
        return self.baseline_rate + (self.peak_rate - self.baseline_rate) * (time_elapsed_fraction / 0.5)

    # stays at peak rate for next quarter of measurement duration
    if (time_elapsed_fraction) < 0.75:
        return self.peak_rate

    # linear decrease over last quarter of measurement duration
    return self.peak_rate - (self.peak_rate - self.baseline_rate) * ((time_elapsed_fraction - 0.75) / 0.25)

# Use thinning algorithm to generate non-homogenous poisson arrivals
def generate_arrivals(self):
    current_time = self.scheduler.current_time

    # use exponential distribution to generate inter-arrival times
    u = self.rng.random()
    interarrival_time = -math.log(u) / self.peak_rate
    candidate_time = current_time + interarrival_time

    # if candidate time beyond measurememt duration, stop generating arrivals
    if candidate_time > self.end_time:
        return

    self.scheduler.schedule(interarrival_time, self.process_candidate)

# Accept or reject candidate arrival
def process_candidate(self):
    current_time = self.scheduler.current_time
    current_rate = self.arrival_rate(current_time)
    acceptance_prob = current_rate / self.peak_rate

    # if candidate accepted, create packet and schedule next arrival
    if self.rng.random() < acceptance_prob:
        packet = Packet(self.paket_id, current_time)
        self.packet_id += 1
        self.arrive(packet, self.scheduler) # sends accepted packet to node 1
        self.generate_arrivals() # schedules next candidate arrival

# starts arrival generation process
def start_arrivals(self):
    self.generate_arrivals()


