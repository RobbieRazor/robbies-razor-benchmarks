#!/usr/bin/env python3
"""Boston Logan departure-board replay, 2026-12-05 (America/New_York).

Run: python3 -B logan_replay.py
Optional local CPU comparison: python3 -B logan_replay.py --timing

Evidence: three user-captured Massport All Departures screenshots named
"Screenshot 2026-12-05 at 7.58.19 PM.webp", "8.13.16 PM.webp" and
"8.28.11 PM.webp" (same filename prefix). Rows below are transcribed.
The five original flights were chosen in board order from the baseline
using the displayed Departs column and a two-hour look-ahead.

The reminder reports the captured destination, posted departure time,
terminal, gate and status. A missing listing withholds current status and
preserves the last observed status and observation time. Capture times
are local screenshot times, not airline event times. Outcomes are graded
only at the capture instants. The source is https://webfids.massport.com/.
"""

import argparse
import statistics
import time
from collections import Counter
from typing import NamedTuple


class Listing(NamedTuple):
    destination: str
    departs: str
    terminal: str
    gate: str
    status: str


# The cohort stays fixed even when other flights appear on the board.
FLIGHTS = ("DL 9937", "DL 2804", "EI 136", "AA 4783", "TK 82")
SNAPSHOTS = (
    ("19:58:19", {
        "DL 9937": Listing("Atlanta", "9:15 PM", "A", "A6", "On Time"),
        "DL 2804": Listing("Chicago - ORD", "7:59 PM", "A", "A13", "Departed"),
        "EI 136": Listing("Dublin", "9:20 PM", "C", "C21", "On Time"),
        "AA 4783": Listing("Harrisburg", "9:21 PM", "B", "B16", "On Time"),
        "TK 82": Listing("Istanbul", "8:00 PM", "E", "E8", "On Time"),
    }),
    ("20:13:16", {
        "DL 9937": Listing("Atlanta", "9:15 PM", "A", "A6", "On Time"),
        "DL 2804": Listing("Chicago - ORD", "7:59 PM", "A", "A13", "Departed"),
        "EI 136": Listing("Dublin", "9:20 PM", "C", "C21", "On Time"),
        "AA 4783": Listing("Harrisburg", "9:21 PM", "B", "B16", "On Time"),
        "TK 82": Listing("Istanbul", "8:00 PM", "E", "E8", "Departed"),
    }),
    ("20:28:11", {
        "DL 9937": Listing("Atlanta", "9:15 PM", "A", "A6", "On Time"),
        # The Chicago block is visible in this capture. DL 2804 is absent.
        "EI 136": Listing("Dublin", "9:20 PM", "C", "C21", "On Time"),
        "AA 4783": Listing("Harrisburg", "9:21 PM", "B", "B16", "On Time"),
        "TK 82": Listing("Istanbul", "8:00 PM", "E", "E8", "Departed"),
    }),
)


def render(flight, row):
    return (f"{flight} | {row.destination} | {row.departs} ET | "
            f"{row.terminal}/{row.gate} | {row.status}")


def replay(method, snapshots=SNAPSHOTS):
    """Both reuse methods refresh last-seen evidence even on a cache hit."""
    last_seen = {}
    cached = {}
    trace = []
    for captured, board in snapshots:
        for flight in FLIGHTS:
            row = board.get(flight)
            if row is None:
                cached.pop(flight, None)
                message = f"{flight} | Current status unavailable"
                if flight in last_seen:
                    seen_at, old_status = last_seen[flight]
                    message += f" | Last seen {seen_at} ET: {old_status}"
                trace.append((captured, flight, "withhold", message))
                continue

            last_seen[flight] = (captured, row.status)
            if method == "direct":
                action, message = "build", render(flight, row)
            else:
                # Every row in this pilot belongs to the same service date.
                key = row.departs if method == "time only" else row
                if flight in cached and cached[flight][0] == key:
                    action, message = "reuse", cached[flight][1]
                else:
                    action, message = "build", render(flight, row)
                    cached[flight] = (key, message)
            trace.append((captured, flight, action, message))
    return trace


# Expected passenger-facing text was transcribed separately from the
# method logic. All changes use exact local capture times.
BASELINE_MESSAGES = {
    "DL 9937": "DL 9937 | Atlanta | 9:15 PM ET | A/A6 | On Time",
    "DL 2804": "DL 2804 | Chicago - ORD | 7:59 PM ET | A/A13 | Departed",
    "EI 136": "EI 136 | Dublin | 9:20 PM ET | C/C21 | On Time",
    "AA 4783": "AA 4783 | Harrisburg | 9:21 PM ET | B/B16 | On Time",
    "TK 82": "TK 82 | Istanbul | 8:00 PM ET | E/E8 | On Time",
}
EXPECTED_UPDATES = (
    ("19:58:19", BASELINE_MESSAGES),
    ("20:13:16", {"TK 82": "TK 82 | Istanbul | 8:00 PM ET | E/E8 | Departed"}),
    ("20:28:11", {"DL 2804": "DL 2804 | Current status unavailable | Last seen 20:13:16 ET: Departed"}),
)


def verify():
    expected = {}
    published = {}
    for captured, changes in EXPECTED_UPDATES:
        published.update(changes)
        for flight in FLIGHTS:
            expected[captured, flight] = published[flight]

    # Counts exclude baseline builds. Correctness includes the withhold.
    totals = {
        "direct": (9, 0, 1),
        "time only": (0, 9, 1),
        "all displayed fields": (1, 8, 1),
    }
    for method, target in totals.items():
        trace = replay(method)
        observations = [(t, f) for t, f, _, _ in trace]
        if len(trace) != len(expected) or set(observations) != set(expected):
            raise ValueError(f"{method}: incomplete or duplicate observations")
        if any(action != "build" for _, _, action, _ in trace[:len(FLIGHTS)]):
            raise ValueError(f"{method}: baseline must be built from scratch")
        errors = {(t, f) for t, f, _, msg in trace if msg != expected[t, f]}
        expected_errors = set()
        if method == "time only":
            expected_errors = {("20:13:16", "TK 82"), ("20:28:11", "TK 82")}
        if errors != expected_errors:
            raise ValueError(f"{method}: unexpected mismatches {errors}")

        refresh = trace[len(FLIGHTS):]
        counts = Counter(action for _, _, action, _ in refresh)
        if tuple(counts[action] for action in ("build", "reuse", "withhold")) != target:
            raise ValueError(f"{method}: unexpected action counts {counts}")

        print(f"{method}: {len(refresh)-len(errors)}/{len(refresh)} refresh decisions match; "
              f"{counts['build']} rebuilt, {counts['reuse']} reused, {counts['withhold']} withheld")
        if method == "all displayed fields":
            for captured, _, action, message in refresh:
                if action != "reuse":
                    print(f"  {captured} ET | {action} | {message}")
    print("PASS: 5 flights, 3 snapshots, 10 refresh decisions; 8 reused, 1 rebuilt, 1 withheld.")


def time_replays():
    """Paired process CPU time for in-memory replays, including cold builds."""
    methods = ("direct", "all displayed fields")
    times = {method: [] for method in methods}
    repetitions = 500
    for method in methods:
        replay(method)
    for block in range(20):
        order = methods if block % 2 == 0 else methods[::-1]
        for method in order:
            start = time.process_time_ns()
            for _ in range(repetitions):
                replay(method)
            times[method].append((time.process_time_ns() - start) / repetitions / 1000)
    print("Local median process CPU per three-snapshot replay (20 paired blocks):")
    for method in methods:
        print(f"  {method}: {statistics.median(times[method]):.2f} microseconds")
    print("Includes five initial builds, lookups in transcribed boards, decisions and trace creation.")
    print("Board acquisition, transcription, grading and passenger delivery are outside this timing.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Offline Boston Logan reminder replay.")
    parser.add_argument("--timing", action="store_true", help="also measure local replay CPU time")
    args = parser.parse_args()
    verify()
    if args.timing:
        time_replays()
