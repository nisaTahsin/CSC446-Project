from scheduler import Scheduler
from sim.nodes.node1_ingress import Node1
from sim.nodes.node4_cluster_a import Node4

def main():
    scheduler = Scheduler()
    experiment_seed = 3

    node1 = Node1(
        scheduler = scheduler,
        warmup_time = 1000, # placeholder warm up time until welch's implemented
        measurement_duration = 48000,
        baseline_rate = 0.4,
        peak_rate = 0.7,
        seed = experiment_seed
    )

    node4 = Node4 ( 
        departure_callback = lambda packet: node7.arrive(packet, scheduler),
        seed = experiment_seed
    )

    node1.start_arrivals()
    scheduler.run(until=node1.end_time)
    
if __name__ == "__main__":
    main()