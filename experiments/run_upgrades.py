# Owner: Nisa
"""Paired t-tests of +2-server upgrade designs (CRN).

d = alternative - proposed on P99 latency.
  d > 0  -> proposed design has LOWER P99 (better)
  d < 0  -> alternative has LOWER P99 (better)

Bonferroni-adjusted confidence intervals are used for the family
of comparisons against the proposed design.

Run from the repo root: python3 -m experiments.run_upgrades
"""

import csv
import os

import numpy as np

import config
from analysis.confidence import mean_ci
from analysis.ttest import paired_t_test
from sim.network import run_replication


# Experiment settings
ALPHA = 0.05
REFERENCE = "No upgrade (reference)"
PROPOSED = "Proposed: +1 Node 1, +1 Node 6"

# Each design maps node_id -> number of additional servers.
DESIGNS = {
    REFERENCE: {},
    PROPOSED: {1: 1, 6: 1},
    "Alt 1: +1 Node 1, +1 Node 5": {1: 1, 5: 1},
    "Alt 2: +1 Node 1, +1 Node 2": {1: 1, 2: 1},
    "Alt 3: +2 Node 1": {1: 2},
}


# Run all designs and collect P99 latency results
def run_all_designs():
    p99_results = {}
    for design_name, extra_servers in DESIGNS.items():
        replication_results = []

        for seed in config.SEEDS:
            result = run_replication(
                seed,
                extra_servers=extra_servers
            )

            replication_results.append(result["p99_latency"])

        p99_results[design_name] = replication_results

    return p99_results


# Print a summary of the mean P99 latency for each design
def print_design_summary(p99_results):

    print("P99 latency by design\n")

    # Sort designs from lowest to highest mean P99.
    ranked_designs = sorted(
        DESIGNS,
        key=lambda name: np.mean(p99_results[name])
    )

    for design_name in ranked_designs:
        mean_latency, ci_half_width = mean_ci(p99_results[design_name], 0.95)
        print(f"  {design_name:<26}" f"{mean_latency:8.2f} +/- {ci_half_width:.2f} ms")

    print()


# Prints whether propopsed or alternative is better
def get_verdict(mean_difference, ci_half_width):

    ci_lower = mean_difference - ci_half_width
    ci_upper = mean_difference + ci_half_width

    if ci_lower > 0:
        return "Proposed better"

    if ci_upper < 0:
        return "Alternative better"

    return "Tie"


# Calculates the Bonferroni-adjusted confidence level for a given number of comparisons
def get_adjusted_confidence(number_of_comparisons):
    return 1 - ALPHA / number_of_comparisons


# Compares each alternative against proposed design
def compare_to_proposed(p99_results, alternatives, confidence):

    print("Paired t-tests vs. proposed (d = alternative - proposed)\n")

    print(
        f"df = {len(config.SEEDS) - 1}, "
        f"Bonferroni-adjusted CI level = {confidence:.3f}\n"
    )

    header = (
        f"{'Alternative':<26}"
        f"{'Mean d (ms)':>12}"
        f"{'Adjusted CI':>22}"
        f"{'t':>8}"
        f"{'p_bonf':>9}  "
        f"Verdict"
    )

    print(header)
    print("-" * len(header))

    comparison_rows = []

    number_of_comparisons = len(alternatives)

    for alternative in alternatives:

        # Perform paired t-test.
        test_results = paired_t_test(
            p99_results[alternative],
            p99_results[PROPOSED],
            confidence=confidence
        )

        mean_difference = test_results["mean_diff"]
        ci_half_width = test_results["ci_half_width"]

        # Calculate adjusted confidence interval.
        ci_lower = mean_difference - ci_half_width
        ci_upper = mean_difference + ci_half_width

        # Apply Bonferroni correction to the p-value.
        adjusted_p_value = min(
            1.0,
            test_results["p_value"] * number_of_comparisons
        )

        verdict = get_verdict(
            mean_difference,
            ci_half_width
        )

        # Print comparison results.
        print(
            f"{alternative:<26}"
            f"{mean_difference:>12.2f}"
            f"{f'[{ci_lower:.2f}, {ci_upper:.2f}]':>22}"
            f"{test_results['t']:>8.2f}"
            f"{adjusted_p_value:>9.4f}  "
            f"{verdict}"
        )

        # Save results for CSV export.
        comparison_rows.append([
            alternative,
            mean_difference,
            ci_lower,
            ci_upper,
            test_results["t"],
            test_results["df"],
            adjusted_p_value,
            verdict
        ])

    print()

    return comparison_rows


# Recommend the best design based on lowerst mean P99 and paired t-tests
def recommend_design(p99_results, alternatives, confidence):
    # Find the upgrade with the lowest mean P99.
    upgrade_names = [
        name for name in DESIGNS
        if name != REFERENCE
    ]

    best_design = min(
        upgrade_names,
        key=lambda name: np.mean(p99_results[name])
    )

    print("Recommendation")

    # The proposed design has the lowest mean P99.
    if best_design == PROPOSED:
        print(
            "  Proposed design has the lowest mean P99."
        )
        return PROPOSED

    # Compare the best alternative against the proposed design.
    test_results = paired_t_test(
        p99_results[best_design],
        p99_results[PROPOSED],
        confidence=confidence
    )

    verdict = get_verdict(
        test_results["mean_diff"],
        test_results["ci_half_width"]
    )

    print(f"  Lowest mean P99: {best_design}")

    print(
        f"  Paired test against proposed: {verdict}"
        f" (mean d = {test_results['mean_diff']:.2f} ms)"
    )

    if verdict == "Alternative better":

        print(f"  -> Recommend {best_design}.")

        return best_design

    print(
        f"  -> Keep {PROPOSED}. "
        "The alternative is not significantly better."
    )

    return PROPOSED


# Save the comparison results to a CSV file
def save_comparison_results(comparison_rows):
    os.makedirs("results", exist_ok=True)

    output_path = "results/capacity_paired_tests.csv"

    with open(output_path, "w", newline="") as output_file:

        writer = csv.writer(output_file)

        writer.writerow([
            "alternative",
            "mean_diff_ms",
            "ci_low",
            "ci_high",
            "t",
            "df",
            "p_bonferroni",
            "verdict"
        ])

        writer.writerows(comparison_rows)

    print(f"Saved results to {output_path}")


def main():
    p99_results = run_all_designs()
    print_design_summary(p99_results)

    alternatives = [
        name for name in DESIGNS
        if name not in (REFERENCE, PROPOSED)
    ]

    number_of_comparisons = len(alternatives)

    adjusted_confidence = get_adjusted_confidence(
        number_of_comparisons
    )

    comparison_rows = compare_to_proposed(
        p99_results,
        alternatives,
        adjusted_confidence
    )

    chosen_design = recommend_design(
        p99_results,
        alternatives,
        adjusted_confidence
    )

    save_comparison_results(comparison_rows)

    print(f"Chosen design: {chosen_design}")


if __name__ == "__main__":
    main()
