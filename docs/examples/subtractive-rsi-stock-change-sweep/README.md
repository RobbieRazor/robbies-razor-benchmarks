# Does stock alert reuse pay when every alert stays the same?

In the [five-stock alert replay](https://github.com/RobbieRazor/robbies-razor-benchmarks/blob/280027a2493a6054ad6cbfe1f4e201e85a5f1f5e/docs/examples/subtractive-rsi-alert-replays/README.md), price-and-volume checks avoided two rebuilds but used more local CPU than rebuilding ten alerts. This follow-up asks whether that outcome changes when more alerts qualify for reuse.

Both methods matched all 10,240 expected refresh decisions across 1,024 controlled schedules. Even when all ten refreshes qualified for reuse, checking and reusing took 12.5% and 10.6% more process CPU on the iMac, and 3.4% and 1.6% more on Linux. Direct rebuilding had the lower median paired CPU time at each of the eleven tested change rates in all four runs.

## How the comparison works

The prior and baseline observations for AAPL, AMZN, GOOGL, META and MSFT come from December 2–3, 2024. Two generated refreshes follow that baseline. A stock's displayed price band stays fixed, while its volume flag can switch or stay the same on each refresh. The underlying prices and volumes still move. Five stocks times two refreshes give ten opportunities for a change and 1,024 possible schedules. The published alert renderer and both replay methods were used byte-for-byte. The sweep grades dates, tickers, text, and rebuild/reuse decisions against a separate reference that uses exact rational thresholds.

Each timed replay starts with five initial builds and includes the ten refreshes. Direct rebuilding classifies and renders the short alert each time. Guarded reuse still classifies price and volume and looks up the cached alert, even on a hit. The timer includes the in-memory replay and decision trace. Fixture generation, grading, obtaining market data, and delivering alerts are outside the measurement.

## Results by change rate

Each cell shows the percentage of extra CPU used by guarded reuse. For each change rate, each run took the median of 20 within-block ratios of guarded to direct process CPU, then converted the ratio to a percentage. Each block included 2,520 replays per method, with every schedule at that change rate equally represented. The arms alternated which went first. The two runs per host used different seeds for fixture and change-rate order.

| Alerts changed | Refreshes reused out of 10 | Linux 1 | Linux 2 | iMac 1 | iMac 2 |
|---:|---:|---:|---:|---:|---:|
| 0% | 10 | +3.4% | +1.6% | +12.5% | +10.6% |
| 10% | 9 | +5.6% | +6.2% | +16.0% | +13.9% |
| 20% | 8 | +7.1% | +9.2% | +18.6% | +16.6% |
| 30% | 7 | +10.8% | +12.5% | +21.8% | +19.5% |
| 40% | 6 | +13.7% | +15.6% | +24.6% | +22.4% |
| 50% | 5 | +19.5% | +17.4% | +27.6% | +25.0% |
| 60% | 4 | +18.8% | +23.9% | +30.0% | +27.2% |
| 70% | 3 | +22.9% | +24.9% | +32.1% | +29.8% |
| 80% | 2 | +28.1% | +26.5% | +33.9% | +31.1% |
| 90% | 1 | +30.2% | +31.2% | +36.6% | +33.5% |
| 100% | 0 | +30.9% | +30.0% | +38.7% | +35.8% |

Direct rebuilding used less CPU in all 440 iMac timing pairs. On Linux, guarded reuse won 38 of 440 individual pairs, including eight of twenty pairs in each run at zero changes. The iMac used arm64 macOS 27.0.1 and Python 3.9.6. Linux used x86-64 and Python 3.12.16. The measurements describe each machine and interpreter together.

For this five-stock, two-refresh workload, the measured choice is direct rebuilding across the full range of change rates. This conclusion applies to the short renderer, initial builds, and volume-only transitions tested here. Longer-lived caches or more expensive outputs would require separate measurements.

## Verify or repeat

Run in this directory with Python 3.9 or later. All steps work offline with the standard library.

```sh
shasum -a 256 -c SHA256SUMS
python3 -B verify.py
```

The verifier replays the 1,024 schedules, checks that each archived run identifies the same source files, and independently recomputes the four sets of timing summaries from the 880 saved timing pairs. To collect new timings on your own host, use a new filename:

```sh
python3 -B sweep.py --seed 76305 --output local-run.json
```

The four JSON files preserve the original run outputs, including environment metadata, seed, and elapsed nanoseconds for every pair. The included [original replay](https://github.com/RobbieRazor/robbies-razor-benchmarks/blob/280027a2493a6054ad6cbfe1f4e201e85a5f1f5e/docs/examples/subtractive-rsi-alert-replays/stock_watchlist_replay.py) and its license come from Robbie George’s repository. The new sweep, timing analysis, and offline record verifier were prepared for this follow-up. Robbie George supplied both iMac runs.
