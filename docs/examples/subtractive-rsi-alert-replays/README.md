# When does reusing a customer alert save work?

Two offline replays compare rebuilding every alert with checking whether its displayed information still applies. Each starts with five messages and scores the next two refreshes. On Robbie George’s iMac, checking the full set of fields saved some local CPU in the Boston Logan replay. Rebuilding each short message used less CPU in the stock watchlist replay. Both approaches matched all ten expected decisions in each workload.

## Results

The counts below cover refresh decisions. The timing measurements also include the five initial builds. A correct decision can include withholding a current status when a listing disappears.

| Workflow | Reuse condition | Exact | Rebuilt | Reused | Withheld |
|---|---|---:|---:|---:|---:|
| Boston Logan | Direct recalculation | 10/10 | 9 | 0 | 1 |
| Boston Logan | Posted time matches | 8/10 | 0 | 9 | 1 |
| Boston Logan | All displayed fields match | 10/10 | 1 | 8 | 1 |
| Stock watchlist | Direct recalculation | 10/10 | 10 | 0 | 0 |
| Stock watchlist | Price category matches | 8/10 | 5 | 5 | 0 |
| Stock watchlist | Price and volume categories match | 10/10 | 8 | 2 | 0 |

### Boston Logan departure reminders

The baseline cohort comprised the first five flights in board order with a listed departure in the following two hours, regardless of status. Three screenshots taken in Boston on December 5, 2026 document 29 minutes and 52 seconds. Both methods use the same manual transcription. A correct message matches the board at that checkpoint. The captures establish when a status was observed.

TK 82’s posted time remained 8:00 p.m. when its status changed to Departed. A time-only check missed that change on both refreshes. Checking all fields rebuilt the message once. DL 2804 was last seen as Departed at 8:13:16 p.m. and was absent from the visible Chicago listings on the final capture. The replay withheld its current status and retained the timestamp of its last observation. The study recorded flight listings only. Weather attribution is outside its scope.

Board captures in order: [7:58:19 p.m.](evidence/logan-195819.webp), [8:13:16 p.m.](evidence/logan-201316.webp), [8:28:11 p.m.](evidence/logan-202811.webp). [Massport departure board](https://webfids.massport.com/)

### Stock watchlist alerts

The five symbols are AAPL, AMZN, GOOGL, META and MSFT. December 2, 2024 supplies the prior session, December 3 the baseline, and December 4 and 5 the two refreshes. Each alert reports a price category (up at least 1%, down at least 1%, or a smaller move) and whether volume rose by at least 25% from the prior session. The date updates separately from the reusable text. This tests alert rendering on historical data.

A price-only rule missed Amazon’s volume increase on December 4 and repeated an outdated volume flag for Microsoft on December 5. The full guard recomputed both categories at each refresh and reused the text twice. A separate synthetic control removed one Amazon observation. All three methods withheld the alert when either the current or prior session’s observation was unavailable. The control is scored separately from the ten observed refresh decisions. Frozen closes, volumes and links to all five source tables are in [the stock replay](stock_watchlist_replay.py).

## iMac timings

Median process CPU time per complete in-memory replay, in microseconds. Each run used 20 paired blocks, alternating which method ran first. Logan used 500 replays per method per block and the watchlist used 2,000. The figures below were transcribed from the operator’s terminal output. The available record contains run summaries only.

| Workload | Run | Direct (µs) | Full guard (µs) | Relative cost of guarded reuse |
|---|---:|---:|---:|---|
| Logan | 1 | 3.51 | 3.35 | 4.6% lower |
| Logan | 2 | 3.61 | 3.29 | 8.9% lower |
| Watchlist | 1 | 4.643 | 6.011 | 30.3% higher |
| Watchlist | 2 | 4.652 | 6.027 | 29.5% higher |

The Logan percentages use the two rounded method medians in each run. The watchlist percentages use the reported median of the within-block guarded/direct ratios (1.303 and 1.295). These are different summary statistics. Both runs of each workflow use the same cases. Timing covers in-memory work, including the starting builds and output trace. Source acquisition, transcription, grading and message delivery are outside the timing. The two workflows differ in both inputs and processing costs, so they cannot establish a universal break-even reuse rate. [Reported timing summaries](imac-timings.csv)

## Reproduce the decisions

With Python 3.7 or later, run these commands inside this folder. Both replays use only the Python standard library.

```bash
shasum -a 256 -c SHA256SUMS
python3 -B logan_replay.py
python3 -B stock_watchlist_replay.py
```

Each script reports the decisions for all three methods and checks the expected behavior of the deliberately incomplete rule. The watchlist script also checks the separate missing-data control. To measure local process CPU on your own machine, append `--timing` to each Python command. Timing varies by host and does not determine whether the decision checks pass.
