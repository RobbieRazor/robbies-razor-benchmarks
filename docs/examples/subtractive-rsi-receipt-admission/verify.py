"""Check the bundle, replay both evidence arms and verify the frozen decision criteria."""
import hashlib
import json
from itertools import combinations
from pathlib import Path

from run import outcomes

ROOT = Path(__file__).resolve().parent
UPSTREAM = "4f9b73e5390a56ba881346f70b35b8640b6ba15629e29d7f7e3bf63f2f3723f7"
FIELDS = ("days", "receipt", "channel")
EPOCHS = ("required", "waived", "reinstated")
KEYS = {frozenset(key) for n in range(4) for key in combinations(FIELDS, n)}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify():
    for line in (ROOT / "SHA256SUMS").read_text().splitlines():
        expected, path = line.split("  ", 1)
        check(digest(ROOT / path) == expected, f"file checksum differs: {path}")
    check(digest(ROOT / "vendor/policy.py") == UPSTREAM, "upstream policy fingerprint")
    replay = outcomes()
    for name in ("run-1.json", "run-2.json"):
        archived = json.loads((ROOT / "results" / name).read_text())
        check(archived["version"] == "0.1.0", "version")
        check(archived["outcomes"] == replay, f"deterministic replay differs: {name}")
        t = archived["timing"]
        for samples in t["nanoseconds"].values():
            check(len(samples) == t["batches"] == 12 and all(x > 0 for x in samples),
                  f"invalid timing block: {name}")
    for arm, methods in replay.items():
        for method, data in methods.items():
            for epoch in EPOCHS:
                decisions = data["epochs"][epoch]
                check(len(decisions) == 8 and {frozenset(d["key"]) for d in decisions} == KEYS,
                      "missing or duplicate candidate")
                for d in decisions:
                    key = set(d["key"])
                    truly_valid = "days" in key and ("receipt" in key or epoch == "waived")
                    partial_consistent = "days" in key
                    if method == "admit_all":
                        expected = "admit"
                    elif method == "reject_all":
                        expected = "reject"
                    elif arm == "complete":
                        expected = "admit" if truly_valid else "reject"
                    elif not partial_consistent:
                        expected = "reject"
                    else:
                        expected = "defer" if method == "coverage_and_conflict" else "admit"
                    check(d["verdict"] == expected, f"unexpected {arm}/{method}/{epoch}/{key}")
                    if arm != "complete":
                        check(all("-no-receipt-" not in rid for rid in d["witness"]),
                              "witness used an unavailable record")
            check(data["counts"]["proposals"] == 24, "proposal count")
    full = replay["complete"]["coverage_and_conflict"]
    gap = replay["receipt_free_cases_omitted"]
    check(full["counts"]["valid_admissions"] == 8 and full["counts"]["checked_witnesses"] == 16,
          "complete-evidence outcomes")
    check(full["work"] == dict(coverage_rows=24, projection_calls=128, witness_recheck_rows=32),
          "full evidence costs")
    check(gap["conflict_only"]["counts"]["unsafe_admissions"] == 4, "missing-evidence control")
    c = gap["coverage_and_conflict"]["counts"]
    check((c["unsafe_admissions"], c["valid_deferred"], c["unsafe_deferred"]) == (0, 8, 4),
          "incomplete-evidence deferrals")
    print("PASS: 24 rule decisions per arm, missing-evidence controls, witnesses and two recorded runs")


if __name__ == "__main__":
    verify()
