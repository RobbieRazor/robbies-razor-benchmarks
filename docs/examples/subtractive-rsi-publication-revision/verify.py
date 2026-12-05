"""Verify the archived publication outcomes and timings, then run the schedules afresh."""
import json
import math
import statistics
from pathlib import Path

from study import run_cases

ROOT = Path(__file__).resolve().parent
SUCCESS = "PASS: 3 schedules, 2 publication methods, 1 stale write blocked and corrected; recorded timings verified."


def check(condition, message):
    if not condition:
        raise ValueError(message)


def check_cases(cases):
    observed = {}
    for case in cases:
        key = (case["schedule"], case["conditional"])
        check(key not in observed, "Duplicate schedule/method")
        observed[key] = (case["decision"], case["first_write"], case["final_log"])
    expected = {}
    for conditional in (False, True):
        for schedule, used, label, head in [
            ("unchanged", 2, "supported", 2),
            ("withdraw_before_check", 3, "unresolved", 3),
            ("withdraw_after_check", 2, "supported", 3),
        ]:
            first = [[used, label, head]]
            final = first
            if conditional and used != head:
                first = []
                final = [[3, "unresolved", 3]]
            expected[schedule, conditional] = ([used, label], first, final)
    check(observed == expected, "Unexpected decision, first write, or final publication")


def check_timing(record):
    blocks = record["paired_blocks"]
    check(record["calls_per_block"] == 1000 and len(blocks) == 21, "Wrong timing dimensions")
    for row in blocks:
        check(set(row) == {"guard", "reread"}, "Incomplete pair")
        check(all(math.isfinite(v) and v > 0 for v in row.values()), "Invalid time")
    med = statistics.median
    expected = {"median_reread_ns": med(row["reread"] for row in blocks),
                "median_guard_ns": med(row["guard"] for row in blocks),
                "median_paired_guard_over_reread": med(row["guard"]/row["reread"] for row in blocks)}
    check(expected == record["summary"], "Recorded timing summaries disagree with paired blocks")


if __name__ == "__main__":
    data = json.loads((ROOT / "recorded-run.json").read_text())
    check(data["version"] == "0.1.0", "Unexpected record version")
    check_cases(data["publication"])
    check_cases(run_cases())
    check_timing(data["unchanged_read_timing"])
    print(SUCCESS)
