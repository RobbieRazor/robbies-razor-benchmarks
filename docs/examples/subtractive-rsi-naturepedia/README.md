# Subtractive RSI and Naturepedia evidence reuse

**Exploratory example v0.1.0 · Internal runs, December 5, 2026**

[Robbie George’s Subtractive RSI proposal](https://www.robbiegeorgephotography.com/subtractive-rsi) asks whether learning which experiments to skip helps a system find its next improvement. This pilot tests one part of that question. Its program searches for a rule governing when an answer about a source record can be reused. Each time a candidate wrongly treats two decisions as equivalent, the program can save the conflicting pair and use it to rule out other candidates in a later round.

Robbie George originated Robbie’s Razor and the Subtractive RSI proposal and supplied the published field observations. ChatGPT designed and implemented the synthetic cases, executed the comparisons, and prepared the internal verification for George’s review. [GC-MRD-v2.0](https://www.robbiegeorgephotography.com/grand-compression-master-reference-document) governs the framework and RC-01. The proposed application has its own evidence boundary. Refer to the repository license for reuse terms. The case cards contain structured descriptions derived from George’s observations. The original photographs remain on his site.

## What the pilot found

Three rounds searched for a key that safely identifies a reusable answer. A candidate replay checks one proposed key on accumulated development examples. Some replays end at the first error. The counts below measure search attempts. The 48 evaluation decisions concern four reserved wildlife encounters.

| Method | Round 1 | Round 2 | Round 3 | Total candidate replays | Correct evaluation decisions | Evaluation source lookups |
|---|---:|---:|---:|---:|---:|---:|
| Unpruned search | 23 | 43 | 58 | 124 | 48/48 | 24 |
| Witnesses recorded, pruning disabled | 23 | 43 | 58 | 124 | 48/48 | 24 |
| Filter frozen after round 1 | 23 | 2 | 5 | 30 | 48/48 | 24 |
| Filter updated between rounds | 23 | 2 | 2 | 27 | 48/48 | 24 |
| Expert key supplied in advance | 0 | 0 | 0 | 0 | 48/48 | 24 |
| Direct source lookup | 0 | 0 | 0 | 0 | 48/48 | 48 |

The four search methods selected the same key each round. Their first key checked encounter, claim, and record. Their second added permission, and their third added currency. Exhaustively replaying the 97 candidate tests skipped by the adaptive filter confirmed that every skipped candidate failed on the history available in its own round. Retaining the first filter explained 94 of the 97 avoided replays. Updating it after round 2 explained three. All six final methods also answered all 48 decisions correctly in reverse order.

**A failure worth preserving.** Applying the first accepted answer key directly to the final wildlife cases produced 16 unsupported answers in forward order and eight missed supported answers in reverse order. It lacked checks for permission and currency. In the frozen-filter control above, only the filter for selecting candidates is frozen. That control still searches for a new answer key each round.

## How much did checking cost?

These are paired median ratios of adaptive to unpruned process CPU time. A ratio below one favors adaptive search. Inputs were in memory and the workload was very small. See [the protocol](PROTOCOL.md) for what each timer includes.

| Measurement | Run 1 | Run 2 |
|---|---:|---:|
| Search and forward evaluation | 0.6078 | 0.5871 |
| Search, both evaluation orders, traces, and exhaustive audit | 1.4065 | 1.3678 |

The second timing counts reconstructing and replaying every skipped candidate. It includes tracing and reverse evaluation as well, so it measures the combined burden of that reporting procedure. Direct lookup was the fastest method on this inexpensive resolver, followed by the preselected expert key. In run 1 the search-and-use CPU medians were about 6.0 microseconds for direct lookup, 23.7 for the expert key, 167.5 for adaptive search, and 278.1 for unpruned search. The cost of human design of the expert key falls outside this measurement. Energy, tokens, and production cost were outside the study.

**Follow-up after the primary runs.** Across all 720 orders of the six fields used to break ties between equally short candidates, updating the filter saved three replays over the frozen filter for 360 orders and four for the other 360. This [sensitivity check](order-check.json) reuses the same examples and labels.

## Which claim does this support?

The observed advantage is fewer candidate replays to reach the same policy in a finite, deterministic search with fixed labels. A replay can be ruled out because it collapses two earlier inputs with different answers. The experiment illustrates the four steps of the Razor. A conflicting pair captures a relevant difference, that difference becomes a condition on future keys, the system retains it, and a later search uses it. All methods ultimately returned the same correct decisions. The update procedure was written by a human-directed coding assistant and stays fixed.

The evidence cards use a common schema and repeated synthetic variants. The four held-out encounters share a source guide with development cases. The word “rephrased” is a tag, and the program receives structured fields instead of text or pixels. Claims about language comprehension, wildlife recognition, independently selected evidence, greater discovery at a fixed total cost, and autonomous recursive self-improvement need separate trials. Independent execution is pending.

## Reproduce locally

Use Python 3.10 or later from this directory. The scripts use the standard library and run offline.

```sh
python3 pilot.py --timing > local-run.json
python3 verify.py run-1.json run-2.json local-run.json
python3 order_check.py > local-order-check.json
```

[Run 1](run-1.json) and [run 2](run-2.json) contain the source hashes, case labels, all forward decisions, the skipped candidates and their witnesses, and the raw CPU samples. The separate verifier reconstructs the first consistent key by checking all pairs, validates the witnesses against earlier rounds, and checks the timing summaries. Use the recorded hashes for byte-level identification. The protocol and implementation were frozen locally before execution. The verifier and the sensitivity analysis were added after the first results.

## A stronger field trial

Freeze the policy and the comparison rules before a photographer selects unpublished encounters. For each encounter, record what the single frame establishes, what the contemporaneous field note adds, and what remains unresolved. Reserve whole encounters for final evaluation. Have a second reviewer label the support for each claim before seeing the system’s answers. Give each search method the same budget and charge it for audits. Count distinct verified corrections, unsupported claims, missed observations, and total cost. Include a method that directly checks the available evidence. Report how often skipping helped, tied, or failed at the encounter level.
