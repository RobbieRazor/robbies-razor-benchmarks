# Can a search recover cheaply when a supporting record is withdrawn?

**Naturepedia · Subtractive RSI · v0.4.0 protocol candidate · No sealed result**

Robbie George’s [Subtractive RSI proposal](https://www.robbiegeorgephotography.com/subtractive-rsi) asks whether a system can improve later search by learning which tests it can safely skip. This experiment isolates the cost of recovering when the evidence behind an earlier decision changes. Two records once required different answers, which justified rejecting a rule that treated them as identical. An observation is then withdrawn. Can the program recover by discarding just the reasons that no longer hold?

The primary comparison is selective recovery against clearing all learned reasons on a detected revision. Both methods learn immediately and retain memory through additions. Both verify every skip. The outcome is CPU time to return the first consistent reuse rule for each current evidence table. Quality requires the correct rule on every review, including immediately after withdrawal. An external coordinator must select new records after the public freeze. Only development fixtures are included here.

- [Protocol and success criteria](PROTOCOL.md)
- [Independent coordinator instructions](COORDINATOR.md)
- [File fingerprints](SHA256SUMS)
- [Earlier structured evidence pilot](../subtractive-rsi-naturepedia/README.md)
- [Earlier wildlife photograph pilot](../subtractive-rsi-photo-review/README.md)

## Local development checks

Run from this directory in Python 3.10 or later. Only standard library modules are required. Temporary files stay outside the checkout.

```sh
python3 -m unittest -v test_freeze
work=$(mktemp -d)
python3 practice.py > "$work/test.json"
python3 run.py "$work/test.json" "$work/dev" --mode development --commit LOCAL
python3 grade.py "$work/test.json" "$work/dev" > "$work/grade.json"
```

The practice generator relabels a single artificial pattern. Its timings have no standing as evidence about unseen records. A freeze becomes effective when the coordinator records the public commit and validates the files before selecting the corpus. Any subsequent method change requires a newly identified freeze and a fresh holdout. There is no public corpus, schedule or test result in this directory.

## Credit and scope

Robbie George originated Robbie’s Razor, Subtractive RSI and Naturepedia. ChatGPT developed the experimental implementation, protocol and development checks for George’s review. GC-MRD-v2.0 governs the framework. This example adds no canonical claim. See the [repository license](../../../LICENSE.txt). Independent execution and grading on new records are pending. The proposed contract-to-wildlife cold transfer test remains separate.
