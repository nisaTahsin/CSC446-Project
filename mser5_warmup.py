import json
import math

import numpy as np

import config
from sim.network import build_network


def collect_window_mean_latencies(pilot_seed, pilot_horizon_ms, window_length_ms):
    # Run a single pilot replication, collecting the mean latency in each window
    scheduler, nodes_by_id, sink_node, ingress_node = build_network(
        pilot_seed, warmup=pilot_horizon_ms, duration=pilot_horizon_ms)

    number_of_windows = int(pilot_horizon_ms // window_length_ms)
    window_mean_latencies = np.full(number_of_windows, np.nan)

    # Track the cumulative sink counters at the end of each window
    total_latency_previous_window = 0.0
    departure_count_previous_window = 0

    # Schedule the close of each window, which computes the mean latency for that window
    def close_window(window_index):
        # Update the mean latency for this window, based on the cumulative counters
        nonlocal total_latency_previous_window
        nonlocal departure_count_previous_window

        departures_in_window = sink_node.arrivals - departure_count_previous_window
        latency_sum_in_window = sink_node.total_latency - total_latency_previous_window

        #
        if departures_in_window > 0:
            window_mean_latencies[window_index] = latency_sum_in_window / departures_in_window

        total_latency_previous_window = sink_node.total_latency
        departure_count_previous_window = sink_node.arrivals

        # Schedule the close of the next window, if there is one
        next_window_index = window_index + 1
        if next_window_index < number_of_windows:
            next_window_end_time = (next_window_index + 1) * window_length_ms
            scheduler.schedule_at(next_window_end_time, close_window, next_window_index)

    # The first window closes at time window_length_ms
    scheduler.schedule_at(window_length_ms, close_window, 0)
    
    ingress_node.start_arrivals()
    scheduler.run(until=pilot_horizon_ms)
    
    return window_mean_latencies


# Find the truncation point (in number of windows) using the MSER-5 method.
def find_truncation_by_mser5(window_mean_latencies, batch_size, search_fraction):
    number_of_complete_batches = (
        len(window_mean_latencies) // batch_size
    )

    if number_of_complete_batches < 2:
        raise RuntimeError(
            "Not enough complete batches for MSER-5."
        )

    # Discard incomplete batch at the end
    usable_window_means = window_mean_latencies[
        :number_of_complete_batches * batch_size
    ]

    # Calculate the mean of each batch
    batch_means = usable_window_means.reshape(
        number_of_complete_batches,
        batch_size
    ).mean(axis=1)

    if not np.isfinite(batch_means).all():
        raise RuntimeError(
            "Invalid values in the MSER-5 batch means."
        )

    # Only search the first portion of the batches
    last_candidate_batch = max(
        1,
        int(number_of_complete_batches * search_fraction)
    )

    best_truncation_batch = 0
    smallest_mser_value = np.inf

    for candidate_batch_index in range(last_candidate_batch):

        # Remaining batches after the candidate truncation
        remaining_batch_means = batch_means[
            candidate_batch_index:
        ]

        remaining_batch_count = len(remaining_batch_means)

        # MSER-5 objective function
        squared_deviations = (
            remaining_batch_means -
            remaining_batch_means.mean()
        ) ** 2

        mser_value = (
            squared_deviations.sum() /
            remaining_batch_count**2
        )

        if mser_value < smallest_mser_value:

            smallest_mser_value = mser_value

            best_truncation_batch = candidate_batch_index

    # Convert batch index into number of windows
    return best_truncation_batch * batch_size


# check whether pilot horizon is sufficiently long
def check_pilot_horizon(averaged_window_means):

    number_of_windows = len(averaged_window_means)

    second_half = averaged_window_means[
        number_of_windows // 2:
    ]

    last_quarter = averaged_window_means[
        3 * number_of_windows // 4:
    ]

    second_half_mean = np.mean(second_half)
    last_quarter_mean = np.mean(last_quarter)

    if abs(second_half_mean) < 1e-12:
        raise RuntimeError(
            "Cannot calculate the pilot horizon diagnostic."
        )

    relative_difference = (
        abs(last_quarter_mean - second_half_mean) /
        abs(second_half_mean)
    )

    print(
        f"Pilot horizon relative difference: "
        f"{relative_difference:.2%}"
    )

    return relative_difference

# Runs the MSER-5 warm-up pilot and saves the results to a JSON file.
def run_mser5_pilot():
    print("\nStarting MSER-5 warm-up pilot...\n")

    window_length_ms = (
        config.MSER5_MIN_DEPARTURES_PER_WINDOW /
        config.NODE1_BASELINE_RATE
    )

    number_of_windows = int(
        config.MSER5_PILOT_HORIZON // window_length_ms
    )

    print(f"Pilot replications: {len(config.MSER5_PILOT_SEEDS)}")
    print(f"Pilot horizon: {config.MSER5_PILOT_HORIZON:.0f} ms")
    print(f"Window length: {window_length_ms:.2f} ms")
    print(f"Number of windows: {number_of_windows}")

    # Run each pilot replication
    window_means_by_replication = np.array([

        collect_window_mean_latencies(
            pilot_seed,
            config.MSER5_PILOT_HORIZON,
            window_length_ms
        )

        for pilot_seed in config.MSER5_PILOT_SEEDS

    ])

    # Average window means across pilot replications.
    # nanmean ignores windows with no departures in an individual run.
    with np.errstate(invalid="ignore"):
        averaged_window_means = np.nanmean(
            window_means_by_replication,
            axis=0
        )

    if not np.isfinite(averaged_window_means).all():

        raise RuntimeError(
            "Some pilot windows have no valid latency measurements "
            "across all replications. Increase the window length "
            "or investigate the pilot simulation."
        )

    # Check whether the pilot horizon is sufficiently long
    horizon_difference = check_pilot_horizon(
        averaged_window_means
    )

    # Apply MSER-5
    truncation_window_index = find_truncation_by_mser5(
        averaged_window_means,
        config.MSER5_BATCH_SIZE,
        config.MSER5_SEARCH_FRACTION
    )

    # Convert truncation point to milliseconds
    detected_warmup_ms = (
        truncation_window_index * window_length_ms
    )

    # Apply safety margin and round up to nearest 100 ms
    warmup_time_ms = math.ceil(
        detected_warmup_ms *
        config.MSER5_WARMUP_MARGIN / 100.0
    ) * 100.0

    # Prepare results
    result = {
        "method": "MSER-5",
        "warmup_time": warmup_time_ms,
        "detected_warmup": detected_warmup_ms,
        "truncation_window_index": truncation_window_index,
        "batch_size": config.MSER5_BATCH_SIZE,
        "search_fraction": config.MSER5_SEARCH_FRACTION,
        "window_length_ms": window_length_ms,
        "number_of_windows": number_of_windows,
        "horizon_relative_difference": horizon_difference,
        "pilot_seeds": config.MSER5_PILOT_SEEDS,
        "pilot_horizon_ms": config.MSER5_PILOT_HORIZON,
        "safety_margin": config.MSER5_WARMUP_MARGIN
    }

    # Save the result
    with open(config.MSER5_RESULT_PATH, "w") as result_file:
        json.dump(result, result_file, indent=2)

    # Update config for the current Python process
    config.WARMUP_TIME = warmup_time_ms

    print("\nMSER-5 pilot completed.")
    print(f"Truncation window: {truncation_window_index}")
    print(f"Detected warm-up: {detected_warmup_ms:.2f} ms")
    print(f"Safety-adjusted warm-up: {warmup_time_ms:.2f} ms")
    print(f"Results saved to: {config.MSER5_RESULT_PATH}\n")

    return result