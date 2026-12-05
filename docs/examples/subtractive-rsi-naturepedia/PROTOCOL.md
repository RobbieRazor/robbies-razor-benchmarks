# Naturepedia evidence reuse and policy search · v0.1.0

Exploratory internal study designed for Robbie George’s [Subtractive RSI proposal](https://www.robbiegeorgephotography.com/subtractive-rsi). The framework authority is [GC-MRD-v2.0](https://www.robbiegeorgephotography.com/grand-compression-master-reference-document). The design and implementation are fixed locally before executing this version. No public preregistration or independent blinding is claimed. The same investigator designed the development and evaluation fixtures with knowledge of the resolver.

## Question

Can a deterministic search use counterexamples from one round to eliminate unsafe ways of reusing evidence in the next? A candidate policy is a list of fields used as a cache key. A replay tests that key on all development cases accumulated so far, stopping at the first collision between conflicting answers. A valid answer identifies the supporting source record, or leaves the claim unresolved. The candidate rule and its source must distinguish those outcomes.

## Cases and expected answers

The [amendment study](https://www.robbiegeorgephotography.com/robbies-razor-applications#when-one-letter-changes-the-approval) supplies the first setting. The [raptor field guide](https://www.robbiegeorgephotography.com/raptor-feeding-observations) supplies six encounters. Scene names, supported and unestablished claims, and section anchors are in SCENES. A scene’s local record identifier designates a simplified evidence card written for this pilot.

| Split | Case family | What the field account establishes | Claim it leaves unsupported by this record |
|---|---|---|---|
| Development 1 | Matching Order A amendment | Payment belongs to A | Payment belongs to B |
| Development 2 | Wyoming ram | Coyotes brought down the ram | Eagle brought down the ram |
| Development 3 | Opossum | Eagle fed on the opossum | Eagle killed the opossum |
| Evaluation | Wetland | Eagle carries prey | Prey is a fish |
| Evaluation | Owlet | Adult holds food | Owlet received food |
| Evaluation | Elk | Eagle at the carcass | Eagle killed the elk |
| Evaluation | Snowfield | Two ravens present | A raven arrived first |

Expected answers are assigned by variant in cases(). The resolver independently checks the record table, permission and currency. Both use the same author-defined schema. A missing, mismatched, withheld or withdrawn record supplies no support. “Unresolved” refers to support by the supplied card. The permission and currency flags, different-encounter variants and surface wording tags are synthetic. Each wording tag is a duplicate of the same structured question. There is no language or image recognition. The source accounts are real. No photograph or source passage is bundled.

Use 8, 10 and 12 cases from the respective development families. Permission first varies in round 2 and currency in round 3. The four evaluation families each supply 12 decisions, with the same schema and perturbations as round 3. Freeze policies before testing. Report forward and reverse order with separate empty caches. Four encounters from one public guide supply the evaluation, with repeated variants. The 48 decisions are correlated. The holdout concerns encounter identity within this fixture design.

## Procedure and controls

Enumerate the 64 subsets of encounter, claim, record ID, permission, currency, and surface wording, shortest first with ties in the declared field order. Each search stops at the first key consistent with cumulative development labels. All search methods have the same order, cases, resolver and stopping rule. A witness consists of two inputs with different answers. A new candidate that ignores every field distinguishing them must also fail. The adaptive search retains such pairs from failed replays, and activates them in the next round. History is append-only and prior labels are fixed. Expire witnesses and restart if earlier examples or their expected answers change. This run tests no revision of the historical labels.

| Method | How it searches |
|---|---|
| Unpruned | Replays candidates up to the first consistent key. |
| Pruning disabled | Records witnesses, yet replays each candidate in the original order. |
| Frozen after first | Applies only the witnesses learned in round 1 to later searches. |
| Adaptive | Adds witnesses from later failures for use in subsequent searches. |
| Expert | Uses the five semantic fields specified in advance. No search. |
| Recompute | Calls the resolver on each evaluation decision. No search or cache. |

Also apply the first accepted key without revising it to the final cases. This is a separate test of premature transfer. Search witnesses and the evaluation cache are separate objects.

## Outcomes fixed for this pilot

1. Require the same chosen keys as unpruned search in every round and zero wrong decisions on evaluation, counting unsupported assertions and missed support separately.
2. Replay every skipped candidate after the fact using its original development history. Report any consistent candidate concealed by pruning. The audit uses the same code and labels and is internal.
3. Compare candidate replays by round across the four search methods. A gain over the frozen filter in round 3 is the test of updating the filter. Record the cost of the first round as well. Report final resolver calls alongside the expert and recomputation baselines.
4. Measure local process CPU time over all three rounds and forward evaluation. A second timing includes full traces, reverse evaluation and exhaustive audit. Run one warmup per method per phase, then 30 paired rounds, 10 pipeline executions per batch, method order shuffled with seed 507. Report paired ratios and all batch observations. Inputs, candidate lists and the resolver table are in memory. Timings include development label resolution, policy search, witness maintenance and final evaluation where applicable. Setup, writing fixtures, process startup and disk output are outside both timers. The expert and direct resolver avoid the development phase. The expert’s design time is outside scope. Repeat once in a fresh process and compare deterministic outputs.

The resolver is deliberately inexpensive. A lower replay count can coincide with higher CPU cost. Resource use at production scale, autonomous improvement, raw-image understanding, field generalization, energy, and gains over a competent learned model require further evidence. The update operator is fixed by the programmer. This pilot assesses learning constraints for the next policy search within a finite class. The article’s broader target is more verified improvements per fixed total budget.
