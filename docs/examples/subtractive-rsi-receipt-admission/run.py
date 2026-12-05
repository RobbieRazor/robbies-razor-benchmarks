"""Run the finite rule-admission experiment using Python's standard library."""
import argparse
import json
import platform
import sys
from collections import Counter
from pathlib import Path
from time import process_time_ns

from admission import EPOCHS, METHODS, case_id, evaluate, fixtures
from grader import grade, reference

CHECKED = ("conflict_only", "coverage_and_conflict")


def outcomes():
    result = {}
    for arm, missing in (("complete", False), ("receipt_free_cases_omitted", True)):
        summaries = {}
        for method in METHODS:
            epochs = {}
            total = Counter()
            work = Counter()
            for epoch in EPOCHS:
                rows = fixtures(epoch, missing)
                truth = reference(epoch)
                for record, label in rows:
                    if truth[case_id(record)][1] != label:
                        raise ValueError("fixture disagrees with independent table")
                decisions, ledger = evaluate(method, rows)
                total.update(grade(decisions, epoch, method in CHECKED))
                work.update(ledger)
                epochs[epoch] = decisions
            summaries[method] = {"counts": dict(total), "work": dict(work), "epochs": epochs}
        result[arm] = summaries
    return result


def profile():
    batches, repetitions = 12, 100
    epochs = [fixtures(epoch, False) for epoch in EPOCHS]
    times = {method: [] for method in CHECKED}

    def batch(method):
        for _ in range(repetitions):
            for rows in epochs:
                evaluate(method, rows)

    for method in CHECKED:
        batch(method)
    for index in range(batches):
        for method in (CHECKED if index % 2 == 0 else CHECKED[::-1]):
            start = process_time_ns()
            batch(method)
            times[method].append(process_time_ns() - start)
    return {"time_unit": "process CPU nanoseconds", "batches": batches,
            "repetitions_per_batch": repetitions, "nanoseconds": times,
            "system": platform.system(), "machine": platform.machine(),
            "python": platform.python_version()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, help="write a new JSON record")
    args = parser.parse_args()
    data = {"version": "0.1.0", "outcomes": outcomes(), "timing": profile()}
    if args.output:
        with args.output.open("x", encoding="utf-8") as f:
            json.dump(data, f, indent=2, sort_keys=True)
            f.write("\n")
    else:
        json.dump(data, sys.stdout, indent=2, sort_keys=True)
        print()


if __name__ == "__main__":
    main()
