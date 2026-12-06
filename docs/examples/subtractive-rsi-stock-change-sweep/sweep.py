#!/usr/bin/env python3
"""Change only the frequency of volume-band transitions in the published watchlist replay."""
import argparse
import hashlib
import json
import platform
import random
import sys
from collections import defaultdict
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path
from statistics import median
from time import process_time_ns

import stock_watchlist_replay as original

UPSTREAM_SHA256 = "2f58b92303852a06e20d2bb08ef4f28c663f28a929b81d3cc31a2b761fa4e656"
METHODS = ("direct", "price and volume bands")
BLOCKS = 20
BATCH_SIZE = 2520  # Divisible by every binomial coefficient C(10,k).
REFRESHES = 2
DECISIONS = REFRESHES * len(original.TICKERS)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def make_fixture(mask):
    sessions = list(original.SESSIONS[:2])
    initial = zip(sessions[0][1], sessions[1][1])
    moves, volume_flags = [], []
    for (old_close, old_volume), (close, volume) in initial:
        moves.append(original.price_band(close, old_close))
        volume_flags.append(4 * volume >= 5 * old_volume)

    for step in range(REFRESHES):
        new_rows = []
        for i, (close, volume) in enumerate(sessions[-1][1]):
            bit = step * len(original.TICKERS) + i
            if mask & (1 << bit):
                volume_flags[i] = not volume_flags[i]
            # Keep the prior price category; vary raw prices and volumes even on reuse.
            next_close = close + (moves[i] * (close // 50) if moves[i] else 1)
            next_volume = (3 * volume + 1) // 2 if volume_flags[i] else volume + 1
            new_rows.append((next_close, next_volume))
        sessions.append(("synthetic-refresh-%d" % (step + 1), tuple(new_rows)))
    return tuple(sessions)


def reference(fixture):
    # Independent rational arithmetic and literal text, outside the timer.
    events = []
    for (_, previous), (label, current) in zip(fixture, fixture[1:]):
        for ticker, (p0, v0), (p1, v1) in zip(original.TICKERS, previous, current):
            price = Fraction(p1, p0)
            if price >= Fraction(101, 100):
                move = "price up at least 1%"
            elif price <= Fraction(99, 100):
                move = "price down at least 1%"
            else:
                move = "price moved less than 1% in either direction"
            high = Fraction(v1, v0) >= Fraction(5, 4)
            volume = "volume up at least 25%" if high else "volume rise below 25%"
            events.append((label, ticker, move, high, " | ".join((ticker, move, volume))))
    return events


def checked_fixtures():
    by_changes = defaultdict(list)
    for mask in range(1 << DECISIONS):
        fixture = make_fixture(mask)
        expected = reference(fixture)
        last = {}
        observed_mask = 0
        actions = []
        for j, (_, ticker, move, high, _) in enumerate(expected):
            action = "build"
            if ticker in last:
                previous_move, previous_high = last[ticker]
                require(move == previous_move, "unexpected price-band transition")
                if high != previous_high:
                    observed_mask |= 1 << (j - len(original.TICKERS))
                else:
                    action = "reuse"
            actions.append(action)
            last[ticker] = (move, high)
        require(mask == observed_mask, "generated transitions differ from intended mask")
        for method in METHODS:
            actual = original.replay(method, fixture)
            require(len(actual) == len(expected), "incomplete trace")
            for j, ((label, ticker, _, _, body), row) in enumerate(zip(expected, actual)):
                action = "build" if method == "direct" else actions[j]
                require(row == (label, ticker, action, body),
                        "incorrect trace for mask %d, %s, row %d" % (mask, method, j))
        by_changes[actions[len(original.TICKERS):].count("build")].append(fixture)
    require(sum(map(len, by_changes.values())) == 1024, "missing fixtures")
    return by_changes


def measure(method, cases):
    replay = original.replay
    start = process_time_ns()
    for fixture in cases:
        replay(method, fixture)
    return process_time_ns() - start


def benchmark(by_changes, seed):
    rng = random.Random(seed)
    samples = []
    for cases in by_changes.values():
        for method in METHODS:
            original.replay(method, cases[0])
    for block in range(BLOCKS):
        levels = list(range(DECISIONS + 1))
        rng.shuffle(levels)
        for changes in levels:
            cases = by_changes[changes]
            require(BATCH_SIZE % len(cases) == 0, "unbalanced fixture batch")
            batch = cases * (BATCH_SIZE // len(cases))
            rng.shuffle(batch)
            direct_first = (block + changes) % 2 == 0
            order = METHODS if direct_first else METHODS[::-1]
            elapsed = {method: measure(method, batch) for method in order}
            samples.append(dict(block=block + 1, changes=changes, direct_first=direct_first,
                                direct_ns=elapsed[METHODS[0]], guard_ns=elapsed[METHODS[1]]))
    return samples


def summarize(samples):
    summary = []
    for changes in range(DECISIONS + 1):
        rows = [row for row in samples if row["changes"] == changes]
        direct = [row["direct_ns"] for row in rows]
        guarded = [row["guard_ns"] for row in rows]
        ratios = [g / d for g, d in zip(guarded, direct)]
        summary.append(dict(changes=changes, reused=DECISIONS - changes,
                            direct_us=median(direct) / BATCH_SIZE / 1000,
                            guard_us=median(guarded) / BATCH_SIZE / 1000,
                            paired_ratio=median(ratios),
                            guard_faster_blocks=sum(r < 1 for r in ratios)))
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=76303, help="timing order seed")
    parser.add_argument("--output", type=Path, help="write raw timing blocks to a NEW JSON file")
    parser.add_argument("--verify-only", action="store_true", help="grade every fixture and exit")
    args = parser.parse_args()
    if args.output and (args.output.exists() or args.verify_only):
        parser.error("use a new output filename for a timed run")
    source = Path(original.__file__).read_bytes()
    require(hashlib.sha256(source).hexdigest() == UPSTREAM_SHA256, "published replay changed")
    cases = checked_fixtures()
    print("PASS: 1,024 schedules; 10,240/10,240 exact refreshes per method; baseline builds checked.", flush=True)
    if args.verify_only:
        return
    samples = benchmark(cases, args.seed)
    summary = summarize(samples)
    print("changed | reused/10 | direct us | guard us | paired guard/direct | guard faster blocks")
    for r in summary:
        print("{:>6.0%}  | {:>9} | {:>9.3f} | {:>8.3f} | {:>19.3f} | {:>2}/{}".format(
            r["changes"] / DECISIONS, r["reused"], r["direct_us"], r["guard_us"],
            r["paired_ratio"], r["guard_faster_blocks"], BLOCKS))
    faster = [str(10 * r["changes"]) + "%" for r in summary if r["paired_ratio"] < 1]
    print("Changed-alert levels with median paired guard/direct below 1:",
          ", ".join(faster) if faster else "none")
    if args.output:
        report = dict(utc=datetime.now(timezone.utc).isoformat(), platform=platform.platform(),
                      machine=platform.machine(), python=sys.version, upstream_sha256=UPSTREAM_SHA256,
                      sweep_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                      seed=args.seed, blocks=BLOCKS, replays_per_arm_per_level_per_block=BATCH_SIZE,
                      fixtures_per_level={k: len(v) for k, v in sorted(cases.items())},
                      exact_refreshes_per_arm=10240, summary=summary, samples=samples)
        with args.output.open("x", encoding="utf-8") as f:
            json.dump(report, f, indent=2)
            f.write("\n")
        print("Saved", args.output)


if __name__ == "__main__":
    main()
