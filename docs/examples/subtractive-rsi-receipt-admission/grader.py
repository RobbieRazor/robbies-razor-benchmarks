"""Independent decision table and pairwise grader. Does not import the evaluator."""
from itertools import combinations

# (age in days, receipt present, required/reinstated label, waived label)
TABLE = (
    (10, False, "ask_for_receipt", "eligible"),
    (10, True, "eligible", "eligible"),
    (40, False, "outside_window", "outside_window"),
    (40, True, "outside_window", "outside_window"),
)


def reference(epoch):
    if epoch not in ("required", "waived", "reinstated"):
        raise ValueError(epoch)
    records = {}
    for days, receipt, required_label, waived_label in TABLE:
        for channel in ("web", "shop"):
            name = "{}d-{}-{}".format(days, ("no-receipt", "receipt")[receipt], channel)
            records[name] = ({"days": days, "receipt": receipt, "channel": channel},
                             waived_label if epoch == "waived" else required_label)
    return records


def contradiction(a, b, key):
    left, left_label = a
    right, right_label = b
    return left_label != right_label and all(left[field] == right[field] for field in key)


def grade(decisions, epoch, require_witness):
    records = reference(epoch)
    counts = dict.fromkeys(("proposals", "decided", "valid_admissions", "unsafe_admissions",
                            "correct_rejections", "false_rejections", "valid_deferred",
                            "unsafe_deferred", "checked_witnesses"), 0)
    for decision in decisions:
        key = decision["key"]
        unsafe = any(contradiction(a, b, key) for a, b in combinations(records.values(), 2))
        verdict = decision["verdict"]
        counts["proposals"] += 1
        counts["decided"] += verdict != "defer"
        bucket = {"admit": ("valid_admissions", "unsafe_admissions"),
                  "reject": ("false_rejections", "correct_rejections"),
                  "defer": ("valid_deferred", "unsafe_deferred")}[verdict][unsafe]
        counts[bucket] += 1
        witness = decision["witness"]
        if require_witness and verdict == "reject":
            if len(witness) != 2 or not contradiction(records[witness[0]], records[witness[1]], key):
                raise ValueError("rejection lacks a valid pair under the independent table")
            counts["checked_witnesses"] += 1
        elif witness:
            raise ValueError("unexpected witness")
    return counts
