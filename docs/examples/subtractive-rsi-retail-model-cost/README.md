# Can three reused return decisions pay for a spot check?

On December 5, 2026, a live gpt-6-luna pilot evaluated eight synthetic retail returns under a receipt waiver and its reinstatement. Direct review and guarded review each delivered eight correct answers. Guarded review made five generations, including one spot check, and reduced the estimated generation cost by 36.67% at the run's standard token rates.

| Measure | Direct review | Guarded review |
| --- | ---: | ---: |
| Correct final decisions | 8 of 8 | 8 of 8 |
| Model generations | 8 | 5 |
| Input tokens | 904 | 565 |
| Output tokens | 45 | 30 |
| Total generation tokens | 949 | 595 |
| Estimated generation cost (USD) | 0.00011290 | 0.00007150 |

Both arms began with the same eight previously verified replies. A fixed, hand-written rule flagged four returns affected by the receipt policy change. A predetermined spot check on a fifth return matched the saved answer. The system reused the three remaining answers, each of which matched its reference label. For example, during the waiver, a missing receipt led to approval for a customer known to belong to the later purchase cohort. For a customer whose cohort was unknown, the correct reply requested the purchase date.

## What the cost covers

The absolute difference was USD 0.00004140 across the eight decisions. Standard prices frozen in the run were USD 0.10 per million ordinary input tokens and USD 0.50 per million output tokens. Every completed generation reported zero provider cache reads and writes. The eight preliminary input-count requests are recorded separately. The generation subtotal excludes those requests, acquisition of the saved replies, local orchestration, and taxes or credits. A comparison of total operating costs would need to account for differences in those costs. Actual account charges would require reconciliation with billing records.

This was one live run on eight deliberately selected tickets from two policy bulletins. Four had changed decisions and four were eligible for reuse. These results describe a fixed dependency rule on those cases. The earlier 800-reply learned-filter experiment used a different policy. Unseen Naturepedia cases and learned cross-domain rules remain separate questions.

## Recheck this evidence offline

Run the following from this directory. Python's standard library is sufficient.

```sh
python3 -B verify.py
```

The verifier reconstructs the final labels using the original saved decisions and each completed response. It checks the audit, matches attempts to responses, sums input and output tokens, applies the run's recorded token rates and checks the results against the ledger summary.

The public ledger has the same event sequence and values as the preserved original with request IDs and response IDs omitted. JSON whitespace differs. The original has SHA-256 `f63bd99b4b7c572df03a38bf9d59f284b54a2add785e6706d5144ac969daa408`. A holder of the original can also compare the two representations with `python3 -B verify.py --original /path/to/live-run.jsonl`.

The eight fixture records and their saved and expected decisions were cross-checked against the original retail generator. The pilot runner and fixture are byte-identical to those distributed before the live run. The protocol describes case selection, audit behavior, and spending assumptions.

- [Recorded events](results/ledger.public.jsonl)
- [Eight retail cases](cases.json)
- [Original pilot protocol and runner instructions](PROTOCOL.md)
- [Published retail fixture generator](https://github.com/RobbieRazor/robbies-razor-benchmarks/blob/fd583d262c2dd7b9ae598e398421869c1d1d304e/docs/examples/subtractive-rsi-retail-audit-economics/vendor/replies.py)
