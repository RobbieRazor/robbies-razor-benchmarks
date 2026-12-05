# Can a checked caption go stale before publication?

**Subtractive RSI engineering example · v0.1.0 · December 5, 2026**

A field note supports the claim that an animal crossed a stream on outing A. An author corrects the note: the observation belonged to outing B. The claim about outing A is now unresolved. We tested what happens when the author commits this correction between the last source check and the database write that represents publication.

## Two publication methods

Both methods start with the same saved decision, supported at revision 2. The author changes the note body and advances its revision to 3 in one committed SQLite statement. There is one note, two independent database connections, and a fresh database for each method and schedule. Each source check reads the current head in autocommit mode. A message authentication code, request nonce and timestamp bind the returned revision to the local check. A revision mismatch prompts a full reread. Both methods use this same check and decision logic.

The ordinary publication method writes the checked decision. The conditional method inserts it only if the authoritative revision still equals the revision used to decide. The comparison and insert are one database statement. A blocked attempt triggers one fresh evaluation and one more conditional write. Each publication row records the decision, its revision and the source head at the instant of writing.

| Timing of correction | Ordinary publication | Revision-matched publication |
| --- | --- | --- |
| Source stays at revision 2 | Published supported, revision 2 | Published supported, revision 2 |
| Author commits revision 3 before the check | Published unresolved, revision 3 | Published unresolved, revision 3 |
| Author commits revision 3 after the check and before the write | Published supported from revision 2 while the head was 3 | Wrote zero rows on the first attempt. A fresh read yielded unresolved and the new write used revision 3. |

For a claim presented as current at publication, the ordinary method produced one stale publication across the three prescribed schedules. The conditional method produced zero. These are deterministic orderings chosen to test correctness. Their counts do not estimate how often corrections occur in field use.

## Cost of the unchanged-note check

We timed the read-and-decide paths on a warm local database. One arm reread the short note and evaluated the fixture label. The other read just its revision, issued and verified a local HMAC-SHA256 response with a fresh nonce, validated the timestamp and reused the saved decision. One warmup block per arm preceded 21 paired blocks of 1,000 decisions per arm. Method order varied by block with a fixed random seed. The raw block averages and environment are in [the archived run](recorded-run.json).

| Archived elapsed time per decision | Median |
| --- | ---: |
| Direct reread and evaluation | 1.89 µs |
| Authenticated revision check and reuse | 5.31 µs |

The median paired guard-to-reread ratio was 2.81. These timings exclude writes, retries, network calls, model inference and external publication. They compare two decision paths on this inexpensive fixture. They do not measure the cost of the conditional write itself. The source of the observation here is the authoritative SQLite record. Coordinating that record with a separate CMS, queue or CDN would require its own publication contract.

## Reproduce locally

Requires Python 3.8 or later with its standard sqlite3 module. From this directory:

    shasum -a 256 -c SHA256SUMS
    python3 -B verify.py

The verifier checks all six archived decision and write traces, reruns the six cases against fresh temporary databases and recomputes the timing summaries from the recorded pairs. Host timings vary. To collect a fresh timing sample, run the following and keep its output separately:

    python3 -B study.py

The two scripts use generated local test keys. The fixtures contain invented observations. The prior [sealed recovery study](../subtractive-rsi-sealed-recovery/README.md) addresses a different question about search over structured records. This example tests publication order and makes no sealed-trial or model-learning claim.

Robbie George originated Robbie’s Razor and the Subtractive RSI proposal. This engineering example grew out of George’s review of revision freshness with Grok and ChatGPT. ChatGPT implemented the fixture and recorded this internal run. [Subtractive RSI article](https://www.robbiegeorgephotography.com/subtractive-rsi) · [Repository license](../../../LICENSE.txt) · [SQLite isolation](https://www.sqlite.org/isolation.html)
