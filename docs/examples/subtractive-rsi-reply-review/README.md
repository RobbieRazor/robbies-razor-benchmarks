# Which saved customer replies need to be reopened?

**Retail support · Exploratory application of Robbie’s Razor · v0.1.0 · December 5, 2026**

A customer has a saved reply saying “Please send your receipt.” The retailer changes its return window. That customer may still need to send a receipt. Later the retailer waives the receipt requirement. Now the saved reply can send the customer on an unnecessary errand. A useful shortcut from the first bulletin fails on the second.

This experiment asks whether a system can learn which existing replies need review after a policy update. It is an example of the question in [Robbie George’s Subtractive RSI proposal](https://www.robbiegeorgephotography.com/subtractive-rsi). The retail simulation is independent of the [frozen Naturepedia protocol](https://github.com/RobbieRazor/robbies-razor-benchmarks/tree/8140aa18f5b715ce6eb3cec361347ded0d114e65/docs/examples/subtractive-rsi-sealed-recovery). It uses a new filter that learns from prior reply corrections. All tickets and policies are fictional. The stored replies are structured decision codes. No live customer, language model, or business system was involved.

## What the team would see

Eight bulletins each affect a queue of 100 drafts. Of the 800 drafts, 209 need a different answer or next action. A missing purchase date can be consequential. If the customer's eligibility depends on when they bought the item, the correct next step is to request that date. A changed promise of “30 days” can also need correction even if the item is currently eligible. A cosmetic change leaves all replies intact. Learned filters receive a separate 100-ticket calibration queue, charged in their CPU totals.

| Method | Initially reopened | Needed corrections found | Needed corrections missed | Unnecessary reopenings |
|---|---:|---:|---:|---:|
| Review everything | 800 | 209 | 0 | 591 |
| Review affected purchase groups | 564 | 209 | 0 | 355 |
| Track which policy terms the original reply used | 233 | 209 | 0 | 24 |
| Freeze the first learned filter | 161 | 45 | 164 | 116 |
| Update one filter after each bulletin | 423 | 175 | 34 | 248 |
| Keep a separate filter for each set of changed terms, follow-up | 370 | 209 | 0 | 161 |

These counts are locked before the audit. Every skipped reply is recomputed once during the audit, and any missed change is repaired. All methods end with 800 correct replies after repair. Reporting only that last number would conceal 164 errors in the frozen strategy and 34 in the updated one. The dependency filter identified all 209 changes with 24 unnecessary reopenings. These numbers represent initial selection for review. They do not measure staff hours or actual customer contacts.

## The receipt waiver exposes a brittle lesson

The first bulletin used for learning changed a return window. Its corrected replies were all for ordinary items with proof of purchase. The learned rule limited review to that group. With the later receipt waiver, the replies requiring correction belonged to customers with no proof on file. The rule skipped all 34 of them. Twenty needed a purchase date request before their eligibility could be determined. The audit found the errors. Updating the filter after the waiver prevented later misses in these scenarios. The unchanged frozen filter continued to miss cases.

After observing the failure, we tested a separate filter for each set of changed policy terms. The earlier window lesson stayed associated with window changes. A new type of bulletin triggered broader review. That change eliminated all misses on the same development queues and reduced unnecessary reopenings from 248 to 161. It was designed after inspecting the original results. It remains a candidate for a fresh test. The hand-written filter based on the terms consulted by the original reply was more selective. It did not require training.

## Counting the cost of checking the work

The primary audit required recalculating every skipped reply once. Selected replies were also calculated once. This requirement gives full review a low cost and removes any reduction in the total number of reply calculations. The learning arms additionally paid for calibration, selection and updates. No artificial inference delay was used.

| Full pipeline | CPU in run 1 | CPU in run 2 |
|---|---:|---:|
| Full review, primary | 0.221 ms | 0.207 ms |
| Dependency filter, primary | 0.491 ms | 0.474 ms |
| Updated filter, primary | 0.807 ms | 0.790 ms |
| Full review, follow-up | 0.204 ms | 0.212 ms |
| Filter by set of changed terms, follow-up | 0.875 ms | 0.903 ms |

The updated filter took 3.60 and 3.78 times the CPU of full review using median paired ratios. The follow-up took 4.29 and 4.16 times the CPU of full review. **The primary adoption criterion failed.** Every answer here is a cheap deterministic calculation. When full replay is mandatory, direct recalculation is the practical choice. If the goal is deciding which cases deserve later staff attention, track the dependencies of the saved reply and evaluate staff effort in a separate trial. No labor savings were measured.

## Reproduce

Run from this directory with Python 3.10 or newer. No packages or network required. The first two commands verify all four recorded reports. The remaining commands run fresh comparisons. Timings vary across machines.

```sh
python3 verify.py
python3 followup.py --verify followup-1.json followup-2.json
work=$(mktemp -d)
python3 replies.py --seed 758 > "$work/primary.json"
python3 verify.py "$work/primary.json"
python3 followup.py --seed 761 > "$work/scoped.json"
python3 followup.py --verify "$work/scoped.json"
```

Read the [primary protocol](PROTOCOL.md) and [post-result follow-up](FOLLOWUP.md) in that order. The primary reports [one](run-1.json) and [two](run-2.json) and follow-up reports [one](followup-1.json) and [two](followup-2.json) preserve initial selections, final decisions, bulletin counts and timing samples. The source checksums were recorded locally before their respective comparisons. There was no public preregistration or independent evaluator. The verifier reconstructs the expected responses and learned selections, including which examples were available before each decision. Customer attributes can recur between the eight synthetic policy bulletins. Timing repetitions measure variation on this one workload.

## What to test next

Use an independently authored set of policy bulletins with unfamiliar combinations, including unchanged terms that preserve old promises and explicit exceptions that revise them. Keep the strong dependency filter and direct review. Freeze the policy, representation and acceptance criteria before selecting cases. A studio promotion trial would need its own mapping of booking date, eligibility and prior written offers to decision fields. Learn that mapping only from development examples. Measure review time directly if the claim concerns staff work. Separate verification by dependency evidence from exhaustive replay and record errors before repair. No studio cases or hidden records have been used.

Robbie George originated Robbie’s Razor and Subtractive RSI. ChatGPT designed the synthetic rules, implemented the simulations and ran internal checks. GC-MRD-v2.0 governs the framework. This example adds no canonical claim. See the repository license.
