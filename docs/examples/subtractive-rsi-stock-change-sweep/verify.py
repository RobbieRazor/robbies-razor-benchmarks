"""Replay correctness and recompute every archived timing summary offline (Python 3.9+)."""
from hashlib import sha256
from itertools import groupby
import json
from math import comb
from pathlib import Path
from statistics import median

import sweep

ROOT = Path(__file__).resolve().parent
RUNS = (("linux-run-1.json", 76301, "Linux", "x86_64"),
        ("linux-run-2.json", 76302, "Linux", "x86_64"),
        ("imac-run-1.json", 76303, "macOS", "arm64"),
        ("imac-run-2.json", 76304, "macOS", "arm64"))
LEVELS = range(11)
BATCH = 2520
BLOCKS = 20


def check(value, why):
    if not value:
        raise ValueError(why)


def verify_record(record, seed, host, machine, fixtures, source_hashes):
    check(record["platform"].startswith(host + "-") and record["machine"] == machine,
          "unexpected platform")
    check(record["seed"] == seed and record["blocks"] == BLOCKS
          and record["replays_per_arm_per_level_per_block"] == BATCH, "run configuration")
    check(record["fixtures_per_level"] == fixtures and record["exact_refreshes_per_arm"] == 10240,
          "fixture coverage")
    for key, digest in source_hashes.items():
        check(record[key] == digest, "source mismatch: " + key)

    ordered = sorted(record["samples"], key=lambda p: (p["changes"], p["block"]))
    check([(p["changes"], p["block"]) for p in ordered]
          == [(k, b) for k in LEVELS for b in range(1, BLOCKS + 1)], "missing or duplicate pair")
    summaries = []
    for k, group in groupby(ordered, key=lambda p: p["changes"]):
        pairs = list(group)
        for p in pairs:
            check(p["direct_first"] is ((p["block"] - 1 + k) % 2 == 0), "arm order")
            check(all(type(p[key]) is int and p[key] > 0 for key in ("direct_ns", "guard_ns")),
                  "CPU times must be positive integer nanoseconds")
        ratios = [p["guard_ns"] / p["direct_ns"] for p in pairs]
        summaries.append(dict(changes=k, reused=10-k,
                              direct_us=median(p["direct_ns"] for p in pairs) / BATCH / 1000,
                              guard_us=median(p["guard_ns"] for p in pairs) / BATCH / 1000,
                              paired_ratio=median(ratios),
                              guard_faster_blocks=sum(p["guard_ns"] < p["direct_ns"] for p in pairs)))
    check(summaries == record["summary"], "recorded summary differs from the timing pairs")
    return summaries


def main():
    source_hashes = {key: sha256((ROOT / name).read_bytes()).hexdigest()
                     for key, name in (("sweep_sha256", "sweep.py"),
                                       ("upstream_sha256", "stock_watchlist_replay.py"))}
    check(source_hashes["upstream_sha256"] == sweep.UPSTREAM_SHA256, "upstream file mismatch")
    fixtures = {str(k): len(v) for k, v in sweep.checked_fixtures().items()}
    check(fixtures == {str(k): comb(10, k) for k in LEVELS}, "change schedule counts")
    print("PASS: 1,024 schedules and 10,240 exact refresh decisions per method")
    for name, seed, host, machine in RUNS:
        record = json.loads((ROOT / name).read_bytes())
        rows = verify_record(record, seed, host, machine, fixtures, source_hashes)
        wins = sum(r["guard_faster_blocks"] for r in rows)
        faster = [str(r["changes"] * 10) + "%" for r in rows if r["paired_ratio"] < 1]
        print(f"{name}: 220 pairs verified; guard faster in {wins}/220 blocks; "
              f"change rates with median guard/direct below 1: {', '.join(faster) or 'none'}")
    print("PASS: 880 timing pairs and 44 per-rate summaries recomputed across four runs")


if __name__ == "__main__":
    main()
