"""Welch's procedure for choosing the warm-up length, with cross-checks.

The pilot runs baseline-only replications with no statistics reset, so the
transient from an empty network is visible. Window-mean latencies are averaged
across replications, and the warm-up is chosen by three methods:

  * Welch's moving average, using the settings in config.py (primary method)
  * MSER-5, an automatic truncation rule applied to the same window means
  * A sensitivity grid that reruns Welch's step with other smoothing settings

Two sanity checks run as well: a horizon check (the curve must have settled
within the pilot) and an agreement check (the methods should give similar answers).
The warm-up used is the later of the Welch and MSER-5 points.
The result is saved to welch_warmup.json and copied into config.WARMUP_TIME.
"""

import json
import math

import numpy as np

import config
from sim.network import build_network


def collect_window_mean_latencies(pilot_seed, pilot_horizon_ms, window_length_ms):
    # Run one baseline-only replication and return the mean latency of the
    # packets that depart in each consecutive window of window_length_ms.
    #
    # warmup=pilot_horizon_ms keeps Node 1 at its baseline arrival rate for the
    # whole pilot, because Node1.arrival_rate only starts ramping at warmup_time.
    # No statistics reset is scheduled, so the start-up transient is kept.
    scheduler, nodes_by_id, sink_node, ingress_node = build_network(
        pilot_seed, warmup=pilot_horizon_ms, duration=pilot_horizon_ms)

    number_of_windows = int(pilot_horizon_ms // window_length_ms)
    window_mean_latencies = np.full(number_of_windows, np.nan)

    # Cumulative sink counters as they stood at the end of the previous window
    total_latency_at_previous_window_end = 0.0
    departure_count_at_previous_window_end = 0

    def close_window(window_index):
        # Called at the end of each window. Departures in this window are the
        # difference between the sink's cumulative counters now and at the last close.
        nonlocal total_latency_at_previous_window_end
        nonlocal departure_count_at_previous_window_end

        departures_in_window = sink_node.arrivals - departure_count_at_previous_window_end
        latency_sum_in_window = sink_node.total_latency - total_latency_at_previous_window_end
        if departures_in_window > 0:
            window_mean_latencies[window_index] = latency_sum_in_window / departures_in_window

        total_latency_at_previous_window_end = sink_node.total_latency
        departure_count_at_previous_window_end = sink_node.arrivals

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


def welch_moving_average(window_mean_latencies, half_width_in_windows):
    # Welch's moving average. Near the start the window grows from one point to the
    # full width (2 * half_width + 1); further along it stays at full width.
    # The last half_width windows are left as NaN, since the full window is not available.
    number_of_windows = len(window_mean_latencies)
    smoothed_latencies = np.full(number_of_windows, np.nan)

    for window_index in range(number_of_windows - half_width_in_windows):
        current_half_width = min(window_index, half_width_in_windows)
        first_window_in_average = window_index - current_half_width
        one_past_last_window_in_average = window_index + current_half_width + 1
        smoothed_latencies[window_index] = np.nanmean(
            window_mean_latencies[first_window_in_average:one_past_last_window_in_average])

    return smoothed_latencies


def find_settled_window(smoothed_latencies, half_width_in_windows, tolerance):
    # Return (index of the first window after which the curve stays on its plateau,
    #         plateau latency in ms).
    # Only the windows where the full smoothing window exists are used.
    usable_latencies = smoothed_latencies[:len(smoothed_latencies) - half_width_in_windows]
    usable_window_count = len(usable_latencies)

    # Plateau estimate: mean of the second half of the usable curve
    plateau_latency = np.nanmean(usable_latencies[usable_window_count // 2:])

    # Windows that fall outside the tolerance band around the plateau
    outside_band_indices = np.where(
        np.abs(usable_latencies - plateau_latency) > tolerance * abs(plateau_latency)
    )[0]

    # The settled point comes right after the last window outside the band
    if len(outside_band_indices):
        settled_window_index = int(outside_band_indices[-1]) + 1
    else:
        settled_window_index = 0

    return settled_window_index, plateau_latency


def check_pilot_reached_steady_state(smoothed_latencies, half_width_in_windows, tolerance):
    # Horizon check: the plateau from the second half of the curve should match the
    # plateau from the last quarter. If it does not, the curve was still moving,
    # so the pilot horizon is too short. Returns the relative difference.
    usable_latencies = smoothed_latencies[:len(smoothed_latencies) - half_width_in_windows]
    usable_window_count = len(usable_latencies)

    plateau_second_half = np.nanmean(usable_latencies[usable_window_count // 2:])
    plateau_last_quarter = np.nanmean(usable_latencies[3 * usable_window_count // 4:])
    relative_difference = abs(plateau_last_quarter - plateau_second_half) / abs(plateau_second_half)

    if relative_difference > tolerance:
        raise RuntimeError(
            f"Pilot did not reach steady state: plateaus differ by {relative_difference:.1%}. "
            "Increase WELCH_PILOT_HORIZON in config.py.")
    return relative_difference


def find_truncation_by_mser5(window_mean_latencies, batch_size, search_fraction):
    # MSER-5 (Marginal Standard Error Rule). Group the window means into batches,
    # then pick the truncation point that minimizes the standard error of the
    # mean of the batches that remain. The search covers only the first
    # search_fraction of the batches, so it cannot truncate almost everything.
    # Returns the truncation point in windows.
    number_of_complete_batches = len(window_mean_latencies) // batch_size
    usable_window_means = window_mean_latencies[:number_of_complete_batches * batch_size]
    batch_means = usable_window_means.reshape(number_of_complete_batches, batch_size).mean(axis=1)

    last_candidate_batch = max(1, int(number_of_complete_batches * search_fraction))
    best_truncation_batch = 0
    smallest_mser_value = np.inf

    for candidate_batch_index in range(last_candidate_batch):
        remaining_batch_means = batch_means[candidate_batch_index:]
        remaining_batch_count = len(remaining_batch_means)
        squared_deviations = (remaining_batch_means - remaining_batch_means.mean()) ** 2
        mser_value = squared_deviations.sum() / remaining_batch_count ** 2

        if mser_value < smallest_mser_value:
            smallest_mser_value = mser_value
            best_truncation_batch = candidate_batch_index

    return best_truncation_batch * batch_size


def run_sensitivity_grid(averaged_window_means, number_of_windows):
    # Rerun Welch's settling step on the same averaged data with each combination
    # of smoothing half-width and tolerance. No new simulation runs are needed.
    sensitivity_results = []
    for half_width_divisor in config.WELCH_HALF_WIDTH_DIVISOR_OPTIONS:
        half_width_in_windows = max(1, number_of_windows // half_width_divisor)
        smoothed_latencies = welch_moving_average(averaged_window_means, half_width_in_windows)

        for tolerance in config.WELCH_TOLERANCE_OPTIONS:
            settled_window_index, _ = find_settled_window(
                smoothed_latencies, half_width_in_windows, tolerance)
            sensitivity_results.append({
                "half_width_divisor": half_width_divisor,
                "half_width_in_windows": half_width_in_windows,
                "tolerance": tolerance,
                "settled_window_index": settled_window_index,
            })
    return sensitivity_results


def run_welch_pilot():
    # Run the full pilot, run all checks, save the result, and set
    # config.WARMUP_TIME for this process.
    window_length_ms = config.WELCH_MIN_DEPARTURES_PER_WINDOW / config.NODE1_BASELINE_RATE
    number_of_windows = int(config.WELCH_PILOT_HORIZON // window_length_ms)

    # One row per pilot replication, one column per window
    window_means_by_replication = np.array([
        collect_window_mean_latencies(pilot_seed, config.WELCH_PILOT_HORIZON, window_length_ms)
        for pilot_seed in config.WELCH_PILOT_SEEDS
    ])

    # Average across replications for each window
    averaged_window_means = np.nanmean(window_means_by_replication, axis=0)
    if np.isnan(averaged_window_means).any():
        raise RuntimeError("Some windows had no departures; raise WELCH_PILOT_HORIZON "
                           "or lower WELCH_MIN_DEPARTURES_PER_WINDOW in config.py.")

    # Method 1: Welch's moving average at the main settings
    primary_half_width = max(1, number_of_windows // config.WELCH_HALF_WIDTH_DIVISOR)
    smoothed_latencies = welch_moving_average(averaged_window_means, primary_half_width)
    welch_window_index, plateau_latency = find_settled_window(
        smoothed_latencies, primary_half_width, config.WELCH_TOLERANCE)

    # Horizon check: the pilot must have reached steady state
    horizon_plateau_difference = check_pilot_reached_steady_state(
        smoothed_latencies, primary_half_width, config.WELCH_TOLERANCE)

    # The settled point must fall in the first half of the usable curve
    usable_window_count = len(smoothed_latencies) - primary_half_width
    if welch_window_index > 0.5 * usable_window_count:
        raise RuntimeError("Welch warm-up falls in the second half of the pilot; "
                           "increase WELCH_PILOT_HORIZON in config.py.")

    # Method 2: MSER-5 on the same window means
    mser5_window_index = find_truncation_by_mser5(
        averaged_window_means,
        config.WELCH_MSER_BATCH_SIZE,
        config.WELCH_MSER_SEARCH_FRACTION)

    # Sensitivity grid around the primary method
    sensitivity_results = run_sensitivity_grid(averaged_window_means, number_of_windows)
    sensitivity_indices = [result["settled_window_index"] for result in sensitivity_results]
    sensitivity_spread_in_windows = max(sensitivity_indices) - min(sensitivity_indices)

    # Agreement checks
    method_gap_in_windows = abs(welch_window_index - mser5_window_index)
    if method_gap_in_windows > config.WELCH_MAX_METHOD_GAP_FRACTION * number_of_windows:
        print(f"WARNING: Welch ({welch_window_index}) and MSER-5 ({mser5_window_index}) "
              f"disagree by {method_gap_in_windows} windows. Check the pilot.")
    if sensitivity_spread_in_windows > config.WELCH_MAX_SENSITIVITY_SPREAD_FRACTION * number_of_windows:
        print(f"WARNING: the warm-up estimate moves by {sensitivity_spread_in_windows} windows "
              "across smoothing settings. The estimate is not robust.")

    # Use the later of the two methods, so the warm-up is not too short
    chosen_window_index = max(welch_window_index, mser5_window_index)
    detected_warmup_ms = chosen_window_index * window_length_ms
    warmup_time_ms = math.ceil(
        detected_warmup_ms * config.WELCH_WARMUP_MARGIN / 100.0) * 100.0

    welch_result = {
        "warmup_time": warmup_time_ms,
        "detected_warmup": detected_warmup_ms,
        "welch_window_index": welch_window_index,
        "mser5_window_index": mser5_window_index,
        "method_gap_in_windows": method_gap_in_windows,
        "sensitivity_spread_in_windows": sensitivity_spread_in_windows,
        "sensitivity_results": sensitivity_results,
        "horizon_plateau_relative_difference": float(horizon_plateau_difference),
        "plateau_latency_ms": float(plateau_latency),
        "window_length_ms": window_length_ms,
        "number_of_windows": number_of_windows,
        "primary_half_width_in_windows": primary_half_width,
        "primary_tolerance": config.WELCH_TOLERANCE,
        "mser5_batch_size": config.WELCH_MSER_BATCH_SIZE,
        "pilot_seeds": config.WELCH_PILOT_SEEDS,
        "pilot_horizon_ms": config.WELCH_PILOT_HORIZON,
    }

    # Save the result so later runs can read it, and update the value for this process
    with open(config.WELCH_RESULT_PATH, "w") as result_file:
        json.dump(welch_result, result_file, indent=2)
    config.WARMUP_TIME = warmup_time_ms

    print(f"Welch: window {welch_window_index}, MSER-5: window {mser5_window_index}, "
          f"sensitivity spread: {sensitivity_spread_in_windows} windows")
    print(f"Warm-up detected {detected_warmup_ms:.0f} ms, using {warmup_time_ms:.0f} ms")
    return welch_result


if __name__ == "__main__":
    run_welch_pilot()
