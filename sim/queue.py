from collections import deque
class Node:
    def __init__(self, node_id, servers, service_dist):
        self.node_id = node_id
        self.servers = servers # Number of servers in this node
        self.busy_servers = 0
        self.service_dist = service_dist
        self.waiting_queue = deque() # FIFO Queue
        self.arrivals = 0
        self.departures = 0
        self.total_waiting_time = 0.0
        self.total_service_time = 0.0

        # Time-weighted statistics
        self.last_update = 0.0
        self.queue_area = 0.0
        self.busy_area = 0.0
      

    # Updates node statistics before changing state
    def update_statistics(self, current_time):
        elapsed = current_time - self.last_update

        self.queue_area += len(self.waiting_queue) * elapsed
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
    def start_service(self, packet, scheduler):
        current_time = scheduler.current_time

        # Record how long packet waited, 0 if it did not wait in waiting queue
        if hasattr(packet, "_queue_entry_time"):
            wait = current_time - packet._queue_entry_time
            packet.waiting_time += wait
            self.total_waiting_time += wait
            del packet._queue_entry_time # Deletes queue wait before packet goes into its next node

        # Generate service time
        service_time = self.service_dist()
        if service_time <= 0:
            raise ValueError("Service time must be positive.")

        packet.service_time += service_time
        self.total_service_time += service_time

        self.busy_servers += 1

        # Schedule service completion
        scheduler.schedule_after(service_time, "SERVICE_COMPLETE", {"node_id": self.node_id, "packet": packet})


    # Handle departure from node
    def complete_service(self, packet, scheduler):
        current_time = scheduler.current_time
        self.update_statistics(current_time)

        self.busy_servers -= 1
        self.departures += 1

        # If another packet is waiting, start its service
        if self.waiting_queue:
            next_packet, entry_time = self.waiting_queue.popleft()
            next_packet._queue_entry_time = entry_time
            self.start_service(next_packet, scheduler)

        # Return completed packet for routing
        return packet
      
    # Calculates some queue statistics
    def get_statistics(self, current_time):
        # Include the time since the last state change
        self.update_statistics(current_time)

        # If no time has passed for queue to add up values
        if current_time == 0:
            return {"average_queue_length": 0.0, "utilization": 0.0, "arrivals": self.arrivals, "departures": self.departures}
        # else if time has passed, calculate statistics
        return {"average_queue_length": self.queue_area / current_time,
                "utilization": (self.busy_area / (self.servers * current_time)),
                "arrivals": self.arrivals,
                "departures": self.departures,
                "total_waiting_time": self.total_waiting_time,
                "total_service_time": self.total_service_time
        }
