# When does verified reuse pay for itself?

Three local development experiments for Robbie’s Razor, December 5, 2026. The inputs are synthetic. The independent sealed Naturepedia recovery study still requires a coordinator and unseen records.

## 1. Sampling saved customer replies

A returns desk has 800 saved drafts in eight queues of 100. Across eight published policy bulletins, 209 drafts need correction. Start with the original learned filter that missed 34 drafts when the receipt requirement was waived. An additional 100-reply bulletin calibrates the learned filter. Its cost is included in the time for the learned approaches. The separately published change-scoped follow-up filter is outside this comparison.

For every queue the learned filter selects some drafts to recalculate. For the remainder we compare two actions. The first corrects only drafts selected by independent random sampling. The second uses the same sampling procedure and reopens all remaining skipped drafts in the queue whenever a sampled reply is wrong. Both use only discovered corrections to update the filter for later queues. This assumes drafts can be held until the queue audit finishes.

| Audit rate | Waiver detected | Mean wrong drafts, sample repairs | Mean wrong drafts, reopen queue | Reopen queue CPU ÷ direct, runs 1 / 2 |
|---:|---:|---:|---:|---:|
| 0% | 0% | 164.00 | 164.00 | 4.50 / 4.61 |
| 2% | 50.50% | 85.00 | 37.51 | 4.39 / 4.58 |
| 5% | 82.25% | 51.26 | 7.78 | 4.47 / 4.44 |
| 10% | 97.75% | 35.27 | 0.77 | 4.35 / 4.37 |
| 25% | 100% | 25.65 | 0.00 | 4.38 / 4.53 |
| 100% | 100% | 0.00 | 0.00 | 4.49 / 4.55 |

Errors count final drafts across all 800. Detection counts finding at least one initially missed waiver reply across 400 audit seeds on this single workload. At 0% the filter misses feedback it would have learned from under full auditing, so additional errors persist beyond the waiver. At 25%, 400 of 400 runs with queue expansion produced correct replies, at an average of 154.32 audited skips. At 10%, 9 of 400 still had errors, and the worst had 34. Timing used two separate processes, 25 randomized paired blocks per process. Direct review recalculated all 800 in roughly 0.17 ms per pipeline on this machine. None of the tested methods beat direct CPU. The ratio measures the entire in-memory review pipeline. These fixtures establish neither token costs nor customer-service labor savings.

If exactly 34 drafts are wrong and each skip is sampled independently with probability p, the chance of detecting at least one is 1 − (1 − p)³⁴. At 25% this is 99.994% for that queue. With only one wrong draft it is 25%. Sampling outcomes depend on error prevalence, the repair response and how quickly feedback changes later decisions.

**Hash trigger.** On a change in the canonical policy hash, rerun every skipped draft in that queue. At 0% other sampling, an accurate upstream hash triggered on seven of eight bulletins, audited 277 skips, and delivered zero wrong replies. Reporting the old hash on the waiver bulletin left 34 wrong. The policy used to calculate the authoritative reply stayed current in this fault injection. A fresh hash used 4.59–4.70 times direct CPU. A hand-written dependency filter also corrected every reply at 0% sampling, at 1.96–2.01 times direct CPU.

![Retail audit error and CPU curves](results/audit-economics.png)

## 2. Ten consecutive changes to return policy

The second workload asks which fields suffice to identify a reply on the current evidence table. The same live search instance receives an initial 192-row table followed by ten one-term edits. It either keeps and revalidates prior reasons for skipping candidate rules or clears all stored reasons on each revision. Every decision must match an independent grader for the smallest consistent key. Each stored reason consists of two records that rule out a candidate key. Every skip rechecks that pair against the current table.

| Whole sequence, including initialization | Selective | Reset |
|---|---:|---:|
| Full candidate tests with pair checks | 23 | 49 |
| Candidate skips with current evidence | 351 | 325 |
| Correct minimum keys | 11/11 | 11/11 |
| Selective CPU ÷ reset, pair checks | 0.947 and 0.945 | 1.000 |
| Selective CPU ÷ reset, additionally replay every skipped test | 0.993 and 1.008 | 1.000 |

Selective retirement discarded six invalid reasons over the path. Its stored reasons ranged from two to four. With pair checks, selective reuse used 5.3% and 5.5% less CPU in the two processes. Replaying every skipped test put the two runs on opposite sides of break-even. Across the ten updates there was no epoch where resetting beat selective reuse in both pair-check runs. The state carried across every edit. This one authored sequence with six known fields cannot establish a reset interval or quantify risk from a genuinely unobserved dependency.

## 3. A reference guard developers can run

Copy razor_guard.py and see example.py. Python 3.10+ and the standard library suffice. The wrapper is for deterministic, side-effect-free JSON functions whose behavior is independent of object member order. Use current snapshots that remain stable during each call. Each decorated function owns a bounded, process-local cache, a lock and a ledger. Calls to the same wrapped function are serialized. This is useful for evaluating function-level reuse. Throughput under concurrent production load needs its own measurement.

- Supply a stable logic_version and explicit dependency_keys. The wrapped function receives only the declared keys in its second argument. Hidden globals, time, I/O and other undeclared inputs violate the function contract.
- Inputs, logic version, dependency names and values contribute to a SHA-256 evidence hash. A changed fingerprint forces direct evaluation. A missing required dependency raises an error. A sampled mismatch returns the recalculated value, clears the cache and switches future calls to direct evaluation. Previously delivered outputs require application-level repair.
- Pass a zero-argument reader as the second argument to include source acquisition in the guard timer. Passing a preloaded mapping leaves earlier retrieval costs outside. The reader must get authoritative current values. Even a 100% audit using the same stale source can repeat the same wrong answer.
- Inspect function.guard.info() for last_evidence_hash, dependency_keys, avoided_calls, measured direct_ns, audit_ns, guard_eval_ns, estimated_gross_hit_ns, estimated_net_ns and disabled_reason. last_evidence_hash describes the most recent guarded fingerprint. Bypass evaluations and unsuccessful reads before hashing leave it empty.
- The ledger uses elapsed nanoseconds. For unaudited hits it estimates avoided function time from the last measured direct calculation for that input and evidence. It credits and debits sampled recalculations once each. Estimated net savings equal gross estimated hit time minus guard overhead and audit time. After min_calls, a nonpositive estimate latches the wrapper into direct execution and clears the cache. Call function.guard.reset() to start a new measurement window, optionally supplying a new logic_version. Reported guard time omits final bookkeeping after its last clock read. The independent end-to-end comparison includes that cost.
- Bypass still uses the wrapper, validates inputs and keeps counters. For consistently inexpensive functions, calling the original function directly avoids this overhead. The decorator does not measure energy, storage bytes, remote costs or a counterfactual exact runtime for a skipped call.

**Guard microbenchmark.** Each of 25 paired runs compared 128 direct calls with 128 guarded calls producing identical answers. Four ticket values recur and one dependency changes halfway through. The cheap function is an integer comparison. The synthetic expensive function takes 1,000 successive SHA-256 hashes. The guard disabled reuse in all 25 cheap runs and stayed enabled in all 25 expensive runs. Whole-sequence median elapsed-time ratios were 34.45 for the cheap case and 0.157 for the expensive case. The first ratio includes warmup and the ongoing direct-wrapper overhead. These are illustrative cost regimes. The retail and drift programs time their own original search mechanisms separately.

## Verifier update in kit v0.1.1

The verifier now uses math.fsum to add the stored per-epoch CPU values. For these measurements, left-to-right addition can round a cumulative timing ratio differently from the published value by up to two floating-point steps. The new verifier reproduces all 88 published cumulative ratios exactly from the original timing blocks. The original study code and recorded measurements retain their original digests.

## Reproduce on your machine

Open Terminal in the extracted directory. Python 3.10 or newer is sufficient for every command below except the optional chart renderer.

```sh
python3 -m unittest -q test_guard
python3 verify_results.py --all-seeds
python3 example.py
```

To generate fresh measurements, use new output filenames so you can compare them with the included raw measurements. Run timing jobs one at a time. Each is a new process.

```sh
python3 audit.py --safety > my-sampling.json
python3 audit.py --seed 7610 > my-audit-1.json
python3 audit.py --seed 7611 > my-audit-2.json
python3 drift.py --seed 7612 > my-drift-1.json
python3 drift.py --seed 7613 > my-drift-2.json
python3 guard_demo_bench.py > my-guard-demo.json
```

The study protocol and source digests appear in PROTOCOL.md and STUDY_SHA256SUMS. The full kit is covered by SHA256SUMS. The verifier checks original fingerprints, retail outcomes against an independently written decision function, drift decisions against a separate minimum-key grader, accounting identities and recorded timing summaries. It does not expect timings from another machine to match. The environment here was Linux x86-64 with Python 3.12.16. Audit and drift measurements use process CPU. The decorator microbenchmark uses elapsed wall time. plot_results.py optionally rebuilds the graphic and CSV from the two timing records and the saved safety outcomes with Matplotlib installed.

## Origin

Robbie George originated Robbie’s Razor, Subtractive RSI and Naturepedia. ChatGPT prepared these exploratory implementations, analyses and local measurements for his review. The vendor directory contains byte-identical snapshots of two previously published study files and a copy of the repository license. No independent sealed recovery result is claimed.

- [Published retail reply fixture and filter](https://github.com/RobbieRazor/robbies-razor-benchmarks/blob/de79e3cf7335839c346e6bbd20774907f9825702/docs/examples/subtractive-rsi-reply-review/replies.py)
- [Frozen recovery search policy](https://github.com/RobbieRazor/robbies-razor-benchmarks/blob/8140aa18f5b715ce6eb3cec361347ded0d114e65/docs/examples/subtractive-rsi-sealed-recovery/policy.py)
