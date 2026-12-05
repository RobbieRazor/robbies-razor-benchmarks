# Can earlier reviews tell us which wildlife caption to check next?

**Exploratory Subtractive RSI study v0.2.0 · December 5, 2026 · Internal results**

Robbie George’s [Subtractive RSI proposal](https://www.robbiegeorgephotography.com/subtractive-rsi) asks whether a system can learn which experiments to defer and when to reopen them. The [first pilot](../subtractive-rsi-naturepedia/README.md) tested rule selection on structured evidence cards. Here the starting point is George’s photography. Can previous checks help a reviewer decide which provisional animal names to compare with published source descriptions?

**At 32 source reviews, the updated filter and frozen filter each found eight possible revisions. A fixed rule that reviewed low-confidence identifications first found nine.** In a separate test, checking the current source caught withdrawn or mismatched evidence. Feeding the guard an obsolete record defeated the check. These results support a specific requirement for reuse and leave a general advantage for recursive search unestablished.

## What was visible at each step

ChatGPT viewed 72 numbered thumbnails from public guides, including [Machias Seal Island](https://www.robbiegeorgephotography.com/machias-seal-island-wildlife-guide) and [Bosque del Apache](https://www.robbiegeorgephotography.com/bosque-del-apache-wildlife-guide). It recorded provisional animal names and confidence without seeing matching URLs, captions or alternative text in the contact sheets. The study [protocol](PROTOCOL.md) and [drafts](drafts.txt) were hashed locally before matching these drafts to published descriptions. There was no third-party timestamp. The same assistant selected the pages, knew the research question and subsequently reconciled the labels. This is a partially masked internal assessment. The images are public and there is no guarantee of prior unfamiliarity.

Fourteen images were excluded at the draft stage. Three more were excluded when the source did not name the subject or named two different animals. The 55 remaining photographs span 15 pages. They may include related encounters. The [manifest](records.json) lists each numbered asset, source page, image digest, normalized label and outcome or exclusion reason. In the drafts, B and M indicate bird and mammal, H and L indicate high and low confidence, and X marks an exclusion. The paired alternative text was the principal reference. The photographs remain on George’s site. The program replays recorded decisions offline. Repeating the visual annotation requires a fresh reviewer.

## What a limited review found

There were 42 agreements, seven incompatible names, three opportunities to name the subject more precisely, and three drafts that the published description was too general to confirm. A possible correction means the draft and source disagree. The source can itself be wrong. For example, the draft for photo 12 named a wolf, while the source identified a bighorn sheep. Photo 20 moved from swan to trumpeter swan. Photo 60 raised a question about the published identification itself. No captions were changed.

| Review strategy | Paid reviews | Incompatible names found | Refinements found | Combined | Missed |
|---|---:|---:|---:|---:|---:|
| Sequential | 32 | 6 | 1 | 7 | 3 |
| Low confidence first within each batch | 32 | 7 | 2 | 9 | 1 |
| Filter frozen after calibration | 32 | 6 | 2 | 8 | 2 |
| Filter updated after each batch | 32 | 6 | 2 | 8 | 2 |
| Low confidence first across all images immediately | 32 | 4 | 3 | 7 | 3 |
| Review every source | 55 | 7 | 3 | 10 | 0 |

“Paid” denotes simulated inspections in the review budget. No money changed hands. The first four methods each spent eight inspections on calibration, 19 on priority choices and five on audits. They found one of the ten possible revisions during calibration. The immediate method has access to the entire queue from the start. Offline scoring required the complete reference set. Image collection, visual inference, source reconciliation and policy computation are outside the simulated budget. This is a comparison of allocation at equal inspection count. Compute efficiency remains unmeasured.

The updated filter deferred groups with at least two inspected drafts and no useful revision. It could reopen a group if a later review yielded a revision. In batch four, it found a disagreement for photo 50 in the previously deferred high-confidence mammal group. It reopened that group for the final batch. Both updated and frozen methods found the disagreement for photo 63. Reopening a group changed the policy without adding a discovery in this ordering.

Across 1,000 shuffled orders of the same images, the updated filter beat the frozen filter 117 times, tied 624 times and lost 259 times. Its mean yield was 5.869, compared with 6.101 for frozen and 7.093 for low-confidence-first within batches. Giving zero credit to disputed photos 42 and 60 changed the primary updated, frozen and within-batch confidence results to seven each out of eight available. This sensitivity check was specified after seeing the labels. It does not settle other possible interpretation errors. Order shuffles are correlated replays.

## When the system must reopen an identification

Each of the 55 records was tested under five independent synthetic conditions. The source stayed unchanged, changed its display heading, was withdrawn, was attached to the wrong photograph, or lost its label. The last three conditions remove the support for the cached answer. The experiment compares a stable identifier alone with a hand-written guard checking photo identity, label and active status, and with direct resolution. All methods start with a previously resolved label. Each source state here is modeled in memory.

| Method | Correct decisions | Unsupported approvals | Guard reads | Direct resolutions |
|---|---:|---:|---:|---:|
| Identifier alone | 110/275 | 165 | 0 | 0 |
| Guard with current metadata | 275/275 | 0 | 275 | 165 |
| Direct resolution | 275/275 | 0 | 0 | 275 |

The guard avoided 110 resolutions and performed 275 checks. Its input already carries the label and other information sufficient for direct resolution. There is no demonstrated reduction in total work. In a separate negative control the source was withdrawn while the guard was given its earlier snapshot. It approved all 55 unsupported labels. Direct resolution against the current source abstained on all 55. A digest of yesterday’s snapshot cannot reveal today’s withdrawal. A production design needs a current authoritative revision signal or a fresh lookup. Where neither is available, leave the claim provisional. Counts here describe scripted scenarios, not field error rates.

## Reproduce the analysis

Run from this directory with Python 3.10 or newer. The scripts use the standard library. No network, model, API, payments or photographs are required for replay.

```sh
python3 trial.py > /tmp/photo-review-replay.json
python3 verify.py result.json /tmp/photo-review-replay.json
```

The [recorded results](result.json) include each review choice, the audits, missed revisions, order sensitivity and source changes. The [verifier](verify.py) reconstructs primary choices separately, checks budgets and hashes, and reruns the complete calculation. Reproducing the computation checks consistency with the recorded judgments. An independent reviewer must still assess the identifications.

## What should be tested next?

Use unpublished encounters with original notes. Freeze predictions and policy before opening the notes. Label what the frame establishes and what the sequence or note adds. Ask a second reviewer to resolve disagreements without knowing the strategy. Reserve entire encounters for final testing and include the fixed confidence strategy. Require an advantage in verified corrections under a matched total cost, including checking source freshness and auditing skipped cases. Record unsupported approvals as a separate outcome. A useful result can be a tie or loss.

## Credit and scope

Robbie George originated Robbie’s Razor, the Subtractive RSI proposal, Naturepedia and the source photography. ChatGPT designed the pilot, made the image-only drafts, interpreted the source descriptions, implemented the simulation and ran its internal checks. Independent review is pending. [GC-MRD-v2.0](https://www.robbiegeorgephotography.com/grand-compression-master-reference-document) governs the framework. This example grants no additional image or framework rights. See the repository license.
