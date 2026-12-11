# Owner: Nisa

# Generic node implementation. NOTE: Cannot use this for Node 3 as Node 3 has a finite buffer size

from collections import deque
import math

class Node:
    def __init__(self, node_id, servers, service_dist, departure_callback=None):
        self.node_id = node_id
        self.servers = servers # Number of servers in this node
        self.busy_servers = 0
        self.service_dist = service_dist
        self.departure_callback = departure_callback
        self.waiting_queue = deque() # FIFO Queue
        self.arrivals = 0
        self.departures = 0
        self.total_waiting_time = 0.0
        self.total_service_time = 0.0

        # Time-weighted statistics
        self.last_update = 0.0
        self.queue_area = 0.0
        self.population_area = 0.0
        self.busy_area = 0.0

        if servers <= 0:
            raise ValueError("A node must have at least one server.")

        if not callable(service_dist):
            raise TypeError("service_dist must be a callable function.")
      

    # Updates node statistics before changing state
    def update_statistics(self, current_time):
        elapsed = current_time - self.last_update

        if elapsed < 0: raise ValueError("Simulation time cannot move backwards.")

        self.queue_area += len(self.waiting_queue) * elapsed

        # Track packets waiting and currently being served
        population = len(self.waiting_queue) + self.busy_servers
        self.population_area += population * elapsed
        self.busy_area += self.busy_servers * elapsed
        self.last_update = current_time

  
    # Handles packet arrivals
    def arrive(self, packet, scheduler):
        current_time = scheduler.current_time
        self.update_statistics(current_time)
        self.arrivals += 1
        packet.enter_node(self.node_id)

        # If a server is available, begin service
        if self.busy_servers < self.servers:
            self.start_service(packet, scheduler)

        # Otherwise, place packet in waiting queue
        else:
            self.waiting_queue.append((packet, current_time))


    # start processing a packet and schedule service completion
    def start_service(self, packet, scheduler, queue_entry_time=None):
        current_time = scheduler.current_time

        # Record how long packet waited, 0 if it did not wait in waiting queue
        if queue_entry_time is not None:
            wait = current_time - queue_entry_time
            packet.waiting_time += wait
            self.total_waiting_time += wait

        # Generate service time
        service_time = self.service_dist()

        if not math.isfinite(service_time) or service_time <= 0:
            raise ValueError("Service time must be positive and finite.")

        packet.service_time += service_time
        self.total_service_time += service_time

        self.busy_servers += 1

        # Schedule service completion
        scheduler.schedule(service_time, self.complete_service, packet, scheduler)


    # Handle departure from node
    def complete_service(self, packet, scheduler):
        current_time = scheduler.current_time
        self.update_statistics(current_time)

        self.busy_servers -= 1
        self.departures += 1

        # If another packet is waiting, start its service
        if self.waiting_queue:
            next_packet, entry_time = self.waiting_queue.popleft()
            self.start_service(next_packet, scheduler, entry_time)

        # Return completed packet for routing
        if self.departure_callback is not None:
            self.departure_callback(packet)

        return packet
      
    # Calculates some queue statistics
    def get_statistics(self, current_time):
        # Include the time since the last state change
        self.update_statistics(current_time)

        # If no time has passed for queue to add up values
        if current_time <= 0:
            return {
                "average_queue_length": 0.0,
                "average_number_in_node": 0.0,
                "utilization": 0.0,
                "arrivals": self.arrivals,
                "departures": self.departures,
                "total_waiting_time": self.total_waiting_time,
                "total_service_time": self.total_service_time
            }

        # else if time has passed, calculate statistics
        return {
            "average_queue_length": self.queue_area / current_time,
            "average_number_in_node": self.population_area / current_time,
            "utilization": self.busy_area / (self.servers * current_time),
            "arrivals": self.arrivals,
            "departures": self.departures,
            "total_waiting_time": self.total_waiting_time,
            "total_service_time": self.total_service_time
        }
