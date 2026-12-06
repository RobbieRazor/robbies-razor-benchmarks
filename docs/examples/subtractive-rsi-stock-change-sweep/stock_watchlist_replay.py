#!/usr/bin/env python3
"""Offline US stock-watchlist replay. Python 3.7+, standard library.

Run: python3 -B stock_watchlist_replay.py --timing

Five tickers; Dec 2, 2024 is the prior session for the Dec 3 baseline.
Dec 4 and 5 are the two scored refreshes. All methods read the same
historical inputs in date order. The alert body contains only a ticker,
a price-move band and a volume band. The session date belongs to the
outer record and is updated even when the body is reused.

Historical daily CLOSE and VOLUME as displayed in the StatMuse Money
tables linked below, frozen for reproducibility. Closes are encoded as
integer US cents, volumes as shares. These are retrospective vendor
values, which can be revised or adjusted; this is not a recording of
quotes delivered in real time. The replay does not use a market API.
"""

import argparse
from collections import Counter
from fractions import Fraction
from statistics import median
from time import process_time_ns


# Rows in ticker order. Each pair is (close in cents, share volume).
TICKERS = ("AAPL", "AMZN", "GOOGL", "META", "MSFT")
SOURCES = {
    "AAPL": "https://www.statmuse.com/money/ask/apple-stock-price-december-2024-chart",
    "AMZN": "https://www.statmuse.com/money/ask/amzn-stock-price-dec-2024",
    "GOOGL": "https://www.statmuse.com/money/ask/googl-stock-price-in-december-2024",
    "META": "https://www.statmuse.com/money/ask/meta-stock-price-dec-2024",
    "MSFT": "https://www.statmuse.com/money/ask/msft-stock-price-december-2024",
}
SESSIONS = (
    ("2024-12-02", ((23786, 48137103), (21071, 39523191), (17029, 23789080),
                    (58897, 12522370), (42431, 20207223))),
    ("2024-12-03", ((24090, 38861017), (21344, 32214830), (17015, 22248711),
                    (60966, 14907160), (42452, 18301987))),
    ("2024-12-04", ((24126, 44383935), (21816, 48745719), (17315, 31615141),
                    (60979, 14697010), (43065, 26009429))),
    ("2024-12-05", ((24129, 40033878), (22055, 41140219), (17144, 21356240),
                    (60497, 8081212), (43577, 21697775))),
)
METHODS = ("direct", "price band only", "price and volume bands")
PRICE_TEXT = {
    1: "price up at least 1%",
    0: "price moved less than 1% in either direction",
    -1: "price down at least 1%",
}
VOLUME_TEXT = {True: "volume up at least 25%", False: "volume rise below 25%"}


def price_band(close, prior_close):
    change = (close - prior_close) * 100
    if change >= prior_close:
        return 1
    if change <= -prior_close:
        return -1
    return 0


def render(ticker, move, volume_up):
    return f"{ticker} | {PRICE_TEXT[move]} | {VOLUME_TEXT[volume_up]}"


def replay(method, sessions=SESSIONS):
    if method not in METHODS:
        raise ValueError(method)
    cache = {}
    events = []
    previous = sessions[0][1]
    for date, current in sessions[1:]:
        for index, ticker in enumerate(TICKERS):
            before, now = previous[index], current[index]
            if before is None or now is None:
                cache.pop(ticker, None)
                events.append((date, ticker, "withhold", None))
                continue
            old_close, old_volume = before
            close, volume = now
            move = price_band(close, old_close)
            if method == "direct":
                body = render(ticker, move, 4 * volume >= 5 * old_volume)
                action = "build"
            else:
                if method == "price band only":
                    key = move
                else:
                    volume_up = 4 * volume >= 5 * old_volume
                    key = (move, volume_up)
                saved = cache.get(ticker)
                if saved is not None and saved[0] == key:
                    action, body = "reuse", saved[1]
                else:
                    if method == "price band only":
                        volume_up = 4 * volume >= 5 * old_volume
                    body = render(ticker, move, volume_up)
                    action = "build"
                    cache[ticker] = (key, body)
            events.append((date, ticker, action, body))
        previous = current
    return events


def reference():
    # Independent arithmetic and literal alert text. No calls to the replay
    # classifier or renderer; the verifier runs outside the timed region.
    expected = {}
    for (_, previous), (date, current) in zip(SESSIONS, SESSIONS[1:]):
        for ticker, (p0, v0), (p1, v1) in zip(TICKERS, previous, current):
            price_ratio = Fraction(p1, p0)
            if price_ratio >= Fraction(101, 100):
                price = "price up at least 1%"
            elif price_ratio <= Fraction(99, 100):
                price = "price down at least 1%"
            else:
                price = "price moved less than 1% in either direction"
            volume = ("volume up at least 25%" if Fraction(v1, v0) >= Fraction(5, 4)
                      else "volume rise below 25%")
            expected[date, ticker] = " | ".join((ticker, price, volume))
    return expected


def verify():
    expected = reference()
    expected_misses = {("2024-12-04", "AMZN"), ("2024-12-05", "MSFT")}
    target_builds = {"direct": 10, "price band only": 5, "price and volume bands": 8}
    for method in METHODS:
        events = replay(method)
        actual_keys = [(date, ticker) for date, ticker, _, _ in events]
        if len(actual_keys) != 15 or len(expected) != 15 or set(actual_keys) != set(expected):
            raise ValueError(f"{method}: incomplete or duplicate ticker/session")
        if any(action != "build" for _, _, action, _ in events[:5]):
            raise ValueError(f"{method}: unexpected baseline")
        misses = {(date, ticker) for date, ticker, _, body in events if body != expected[date, ticker]}
        if misses != (expected_misses if method == "price band only" else set()):
            raise ValueError(f"{method}: unexpected mismatches {misses}")
        counts = Counter(action for _, _, action, _ in events[5:])
        if counts["build"] != target_builds[method] or counts["build"] + counts["reuse"] != 10:
            raise ValueError(f"{method}: unexpected action counts {counts}")
        print(f"{method:22} {10-len(misses):2}/10 exact | {counts['build']:2} rebuilt | "
              f"{counts['reuse']:2} reused")
        for date, ticker in sorted(misses):
            print(f"  Stale volume flag: {ticker} on {date}")
    # Separate synthetic control: drop AMZN's Dec 4 row. Dec 5 also loses
    # the prior-session denominator. Neither case is in the scored ten.
    missing = list(SESSIONS)
    date, rows = missing[2]
    rows = list(rows)
    rows[TICKERS.index("AMZN")] = None
    missing[2] = (date, rows)
    for method in METHODS:
        withheld = [(d, t) for d, t, a, body in replay(method, missing)
                    if a == "withhold" and body is None]
        if withheld != [("2024-12-04", "AMZN"), ("2024-12-05", "AMZN")]:
            raise ValueError(f"{method}: missing-data control failed")
    print("PASS: 5 stocks, 10 refresh decisions, 8 full-guard rebuilds, 2 exact reuses.")
    print("Separate missing-data control passed for all three methods.")


def time_replays():
    methods = ("direct", "price and volume bands")
    samples = {name: [] for name in methods}
    repetitions = 2000
    for name in methods:
        replay(name)
    for block in range(20):
        for name in (methods if block % 2 == 0 else methods[::-1]):
            start = process_time_ns()
            for _ in range(repetitions):
                replay(name)
            samples[name].append((process_time_ns() - start) / repetitions / 1000)
    print("Local median process CPU per replay (20 paired blocks, 2,000 replays/arm/block):")
    for name in methods:
        print(f"  {name}: {median(samples[name]):.3f} us")
    ratios = [g / d for g, d in zip(samples[methods[1]], samples[methods[0]])]
    print(f"  median paired guarded/direct ratio: {median(ratios):.3f}")
    print("Includes in-memory row reads, classification, initial builds, refreshes, and trace.")
    print("Market-data acquisition, grading and message delivery are outside the timing.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Verify the historical stock-watchlist pilot.")
    parser.add_argument("--timing", action="store_true", help="also time direct and guarded replay")
    if parser.parse_args().timing:
        verify()
        time_replays()
    else:
        verify()
