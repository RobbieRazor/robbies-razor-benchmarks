# Can a proposed retail shortcut pass an independent contradiction check?

A returns desk wants to reuse a previous decision when two returns match. One proposed shortcut groups returns by days since purchase alone. Two in-store returns, both ten days old, differ only in whether the customer has a receipt. Under the original desk policy, one is eligible and the other needs a receipt. During a waiver, both are eligible. When the requirement returns, the distinction matters again.

## Results on the declared retail domain

Each arm covers 8 candidate field sets evaluated at each of 3 policy epochs. The 24 decisions include intentionally repeated evaluations of the same candidate under successive policies. They are an exhaustive finite test, not a random sample of retail traffic.

| Evaluator evidence and admission policy | Valid admissions | Unsafe admissions | Correct rejections | False rejections | Deferred |
| --- | ---: | ---: | ---: | ---: | ---: |
| All records, contradiction check | 8 | 0 | 16 | 0 | 0 |
| All records, coverage plus contradiction | 8 | 0 | 16 | 0 | 0 |
| All receipt-free records withheld, contradiction check | 8 | 4 | 12 | 0 | 0 |
| All receipt-free records withheld, coverage plus contradiction | 0 | 0 | 12 | 0 | 12 |
| Admit every proposal, either arm | 8 | 16 | 0 | 0 | 0 |
| Reject every proposal, either arm | 0 | 0 | 16 | 8 | 0 |

The four unsafe admissions were the days-only and days-plus-channel proposals under the required and reinstated policies. Reusing by days only passed during the waiver. The covered evaluator deferred 12 decisions in the incomplete arm, including eight rules the full-data grader knew were valid. Deferral consumed all reuse opportunity among those valid proposals. A real desk would need fresh evidence or direct review. This pilot scores admissions and does not deliver customer replies or time any downstream manual review.

## What counts as evidence

The evaluator checks explicit field subsets against currently labeled records. The evaluator receives only the rows for its arm. A separately implemented grader checks all record pairs against an independent decision table and validates the IDs and labels in each rejection witness. The full-table grader has no role in admission. Visible source and synthetic inputs make this a reproducible local development test. It measures finite rule correctness and evidence coverage. Adversarial model behavior, real-world savings, and generalization to sealed Naturepedia records remain open.

The reference search module supplies the existing conflict finder and two-record witness check. The surrounding coverage requirement and admission harness are additions in this pilot. They were exercised separately from the published runtime decorator. The coverage check assumes an explicit enumeration of the domain, authoritative current labels, and one canonical record per field combination in the fixtures.

## Verification work

With all eight records per epoch, both evaluators performed 128 field projections and rechecked 32 witness records across the 24 proposals. The coverage check inspected 24 additional records, once through the fixture at each of three epochs. The two recorded runs used 12 alternating-order paired CPU timing blocks each. Median paired CPU ratios for coverage plus contradiction divided by contradiction alone were 1.037 and 1.006. These descriptive local ratios are sensitive to noise. The verifier checks replayable decisions and integer work counts. It does not require reproducing host timings. Both algorithms agreed on every decision in this comparison.

## Reproduce

Follow START-HERE.txt or run the commands below from this folder. The optional timing rerun creates a new file and refuses to overwrite an existing run.

```sh
python3 -B verify.py
python3 -B run.py --output my-run.json
```

Read PROTOCOL.md for the hypotheses, coverage rule and timer boundaries. The two JSON files in results/ contain the decisions, witness IDs, cost counts, raw CPU block times and environment information.

The vendor/policy.py and vendor/LICENSE.txt files were copied from the verified retail audit v0.1.1 kit. The original retail example in RobbieRazor/robbies-razor-benchmarks is at docs/examples/subtractive-rsi-retail-audit-economics/vendor/. SHA-256 of vendor/policy.py is 4f9b73e5390a56ba881346f70b35b8640b6ba15629e29d7f7e3bf63f2f3723f7. See vendor/LICENSE.txt for its terms.
