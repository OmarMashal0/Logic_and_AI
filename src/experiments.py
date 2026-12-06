"""Summarise solver runs for a single graph in comparable groups."""

from collections import Counter
from statistics import mean

from .reporting import is_success, lowest_unsuccessful_conflicts, summarize_results


# Hasnaa - 260759 - MA Part 2 | Algorithm comparison
def comparison_groups(results):
    """Group by goal, target and budget.

    Minimum-colour proof and fixed-target colouring measure different goals.
    Use the first non-cancelled outcome per seed and all non-cancelled timings.
    """
    groups = {}
    for result in results:
        target = result.target_k if result.goal == "fixed_k" else None
        scenario = (result.goal, target, result.time_limit_s)
        setup = (result.algorithm, result.max_calls, result.parameters)
        groups.setdefault(scenario, {}).setdefault(setup, []).append(result)

    for scenario, setups in sorted(groups.items()):
        rows = []
        for algorithm, max_calls, parameters in sorted(
            setups, key=lambda setup: (setup[0], setup[1] or 0, repr(setup[2])),
        ):
            trials = setups[algorithm, max_calls, parameters]
            reasons = Counter(result.termination_reason for result in trials)
            completed = [result for result in trials if result.termination_reason != "cancelled"]
            samples = []
            seen_seeds = set()
            for result in completed:
                if result.seed is not None:
                    if result.seed in seen_seeds:
                        continue
                    seen_seeds.add(result.seed)
                samples.append(result)
            summary = summarize_results(samples)
            conflicts = [result.conflicts for result in samples if result.conflicts is not None]
            colours = [result.colours_used for result in samples if is_success(result)]
            rows.append({
                "Solver": {"backtracking": "BT", "ga": "GA", "ma": "MA"}[algorithm],
                "Settings": ", ".join(f"{key.replace('_', ' ')}={value}" for key, value in parameters)
                or (f"Call limit {max_calls}" if max_calls is not None else "No call limit"),
                "Runs": summary["runs"],
                "Timed runs": len(completed),
                "Successful": summary["successes"],
                "Success rate (%)": summary["success_rate_percent"] if completed else None,
                "Mean time (ms)": mean(result.elapsed_ms for result in completed) if completed else None,
                "Mean successful time (ms)": summarize_results(completed)["successful_runtime_ms"]["mean"],
                "Lowest conflicts": min(conflicts, default=None),
                "Fewest colours in success": min(colours, default=None),
                "Lowest unsuccessful conflicts": lowest_unsuccessful_conflicts(samples),
                "Mean calls (BT)": mean(result.recursive_calls for result in samples)
                if algorithm == "backtracking" and samples else None,
                "Mean generations": mean(result.generations_completed for result in samples)
                if algorithm != "backtracking" and samples else None,
                "Termination": ", ".join(f"{reason.replace('_', ' ')}: {count}"
                                         for reason, count in sorted(reasons.items())),
            })
        yield scenario, rows
