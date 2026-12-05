"""Synthetic desk and rule admission. A proposal consists only of field names."""
from itertools import combinations, product
from operator import itemgetter

from vendor.policy import conflict, valid_reason

FIELDS = ("days", "receipt", "channel")
EPOCHS = ("required", "waived", "reinstated")
DOMAIN = tuple(product((10, 40), (False, True), ("shop", "web")))
DOMAIN_SET = frozenset(DOMAIN)
PROPOSALS = tuple(key for n in range(4) for key in combinations(FIELDS, n))
METHODS = ("admit_all", "reject_all", "conflict_only", "coverage_and_conflict")


def authoritative_label(epoch, record):
    days, receipt, _ = record
    if days > 30:
        return "outside_window"
    if epoch != "waived" and not receipt:
        return "ask_for_receipt"
    return "eligible"


def case_id(record):
    days, receipt, channel = record
    return f"{days}d-{'receipt' if receipt else 'no-receipt'}-{channel}"


def fixtures(epoch, missing_receipts):
    return [(record, authoritative_label(epoch, record)) for record in DOMAIN
            if not missing_receipts or record[1]]


def evaluate(method, rows, proposals=PROPOSALS):
    if method not in METHODS:
        raise ValueError(method)
    work = {"coverage_rows": 0, "projection_calls": 0, "witness_recheck_rows": 0}
    complete = False
    if method == "coverage_and_conflict":
        observed = {fields for fields, _ in rows}
        work["coverage_rows"] = len(rows)
        complete = observed == DOMAIN_SET

    decisions = []
    for key in proposals:
        if any(field not in FIELDS for field in key) or len(set(key)) != len(key):
            raise ValueError("proposal must be a subset of the declared fields")
        witness = []
        if method == "admit_all":
            verdict = "admit"
        elif method == "reject_all":
            verdict = "reject"
        else:
            indices = tuple(FIELDS.index(field) for field in key)
            project = itemgetter(*indices) if indices else lambda record: ()
            pair = conflict(project, rows)
            # conflict() projects once per row through the second witness, inclusive.
            work["projection_calls"] += len(rows) if pair is None else pair[1] + 1
            if pair is not None:
                if not valid_reason(rows, pair, indices):
                    raise RuntimeError("invalid contradiction in current rows")
                work["witness_recheck_rows"] += 2
                witness = [case_id(rows[index][0]) for index in pair]
                verdict = "reject"
            elif method == "coverage_and_conflict" and not complete:
                verdict = "defer"
            else:
                verdict = "admit"
        decisions.append({"key": list(key), "verdict": verdict, "witness": witness})
    return decisions, work
