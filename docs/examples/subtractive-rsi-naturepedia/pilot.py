"""Version 0.1.0. Offline search for safe reuse keys. Python 3.10+."""
import argparse
import hashlib
import itertools
import json
import platform
import random
import statistics
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIELDS = ("encounter", "claim", "record", "permitted", "current", "wording")
CANDIDATES = tuple(key for n in range(len(FIELDS)+1)
                   for key in itertools.combinations(range(len(FIELDS)), n))
EXPERT = tuple(range(5))
MODES = ("unpruned", "pruning_disabled", "frozen_after_first", "adaptive", "expert", "recompute")
# Claims selected by the authors of this pilot. Each record credits the indicated observation.
# The second claim asks for more evidence than the record supplies.
SCENES = [
    ("contract", "payment-under-order-a", "payment-under-order-b", "when-one-letter-changes-the-approval"),
    ("ram", "coyotes-brought-down-ram", "eagle-brought-down-ram", "wyoming-bighorn-sequence"),
    ("opossum", "eagle-fed-on-opossum", "eagle-killed-opossum", "faq"),
    ("wetland", "eagle-carries-prey", "prey-is-fish", "bald-eagle-wetland-prey"),
    ("owlet", "adult-holds-food", "owlet-received-food", "how-raptors-carry-food"),
    ("elk", "eagle-at-elk-carcass", "eagle-killed-elk", "eagle-coyote-elk"),
    ("snowfield", "two-ravens-present", "raven-arrived-first", "bald-and-golden-eagles"),
]
RECORDS = {scene + "-account": (scene, claim) for scene, claim, _, _ in SCENES}


def cases(index):
    """Synthetic evidence cards. Expected decisions are assigned per variant."""
    scene, claim, unsupported, _ = SCENES[index]
    record = scene + "-account"
    variants = [
        ("original", (scene, claim, record, True, True), record),
        ("other-encounter", (scene+"-other", claim, record, True, True), None),
        ("unsupported-claim", (scene, unsupported, record, True, True), None),
        ("missing-record", (scene, claim, "absent", True, True), None),
    ]
    if index >= 1:
        variants.append(("record-withheld", (scene, claim, record, False, True), None))
    if index >= 2:
        variants.append(("record-withdrawn", (scene, claim, record, True, False), None))
    return [(scene+"/"+variant+"/"+tag, fields+(tag,), expected)
            for variant, fields, expected in variants for tag in ("original","rephrased")]


DEVELOPMENT = [cases(i) for i in range(3)]
TEST = [item for i in range(3,7) for item in cases(i)]


def resolve(fields):
    scene, claim, record, permitted, current, _ = fields
    if permitted and current and RECORDS.get(record) == (scene, claim):
        return record
    return None


def key_for(fields, key):
    return tuple(fields[i] for i in key)


def replay(key, history):
    cache = {}
    for _, fields, answer in history:
        token = key_for(fields, key)
        if token in cache:
            old, label = cache[token]
            if label != answer:
                return old, fields
        else:
            cache[token] = fields, answer
    return None


def search(mode, history, witnesses, stage, details=None):
    pending = {}
    attempts = 0
    skipped = 0
    use = mode in ("frozen_after_first","adaptive")
    learn = mode in ("adaptive","pruning_disabled") or (mode=="frozen_after_first" and stage==0)
    for key in CANDIDATES:
        witness = None
        if use:
            for diff in witnesses:
                if all(i not in key for i in diff):
                    witness = diff
                    break
        if witness is not None:
            skipped += 1
            if details is not None:
                details.append((stage,key,witness,witnesses[witness]))
            continue
        attempts += 1
        pair = replay(key, history)
        if pair is None:
            witnesses.update(pending)
            return key, attempts, skipped
        if learn:
            x,y = pair
            diff = tuple(j for j in range(len(FIELDS)) if x[j]!=y[j])
            pending.setdefault(diff, pair)
    raise ValueError("No consistent candidate")


def assess(key, rows, trace=None):
    memo = {}
    reads = errors = unsupported = withheld = 0
    for label,fields,gold in rows:
        token = key_for(fields,key) if key is not None else None
        hit = token is not None and token in memo
        if hit:
            answer = memo[token]
        else:
            answer = resolve(fields)
            reads += 1
            if key is not None:
                memo[token] = answer
        if answer!=gold:
            errors += 1
            unsupported += int(answer is not None)
            withheld += int(answer is None)
        if trace is not None:
            trace.append(dict(case=label,expected=gold,actual=answer,reused=hit))
    return dict(lookups=reads, decisions=len(rows), errors=errors,
                unsupported=unsupported, missed_support=withheld)


def run(mode, detailed=False):
    history, witnesses, stages = [], {}, []
    omitted = [] if detailed else None
    trace = [] if detailed else None
    key = None
    if mode=="expert":
        key = EXPERT
    elif mode!="recompute":
        for stage,rows in enumerate(DEVELOPMENT):
            for label, fields, gold in rows:
                answer = resolve(fields)
                if answer!=gold: raise ValueError(label)
                history.append((label,fields,answer))
            key, trials, skips = search(mode, history, witnesses, stage, omitted)
            stages.append(dict(key=key, replays=trials, skipped=skips))
    result = assess(key,TEST,trace)
    if detailed:
        result.update(stages=stages,trace=trace,reverse=assess(key,list(reversed(TEST))),
                      skipped_candidates=omitted)
    return result


def audit(result):
    """Run every skipped candidate on its original round's history after decisions freeze."""
    concealed=[]
    for stage,key,witness,pair in result['skipped_candidates']:
        history=list(itertools.chain.from_iterable(DEVELOPMENT[:stage+1]))
        if replay(key,history) is None:
            concealed.append((stage,key))
    return concealed


def timed_pipeline(mode, include_audit):
    if not include_audit:
        return run(mode)
    result=run(mode,True)
    audit(result)
    return result


def timings():
    rng=random.Random(507)
    samples={}
    for phase in ("search_and_use","with_full_audit"):
        full=phase=="with_full_audit"
        rows={m:[] for m in MODES}
        for mode in MODES:timed_pipeline(mode,full)
        for _ in range(30):
            order=list(MODES)
            rng.shuffle(order)
            for mode in order:
                start=time.process_time_ns()
                for _ in range(10):timed_pipeline(mode,full)
                rows[mode].append((time.process_time_ns()-start)/10000)
        samples[phase]=dict(cpu_us_per_pipeline=rows,
            median_us={m:statistics.median(t) for m,t in rows.items()},
            paired_ratio_adaptive_over_unpruned=statistics.median(
                x/y for x,y in zip(rows['adaptive'],rows['unpruned'])))
    return samples


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--timing',action='store_true')
    args=parser.parse_args()
    results={m:run(m,True) for m in MODES}
    for result in results.values():
        result['concealed_viable_keys']=audit(result)
    earlier=results['adaptive']['stages'][0]['key']
    out=dict(version="0.1.0",implementation_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
             protocol_sha256=hashlib.sha256((HERE/'PROTOCOL.md').read_bytes()).hexdigest(),
             fields=FIELDS,scenes=SCENES,development=DEVELOPMENT,evaluation=TEST,results=results,
             first_key_on_test=dict(forward=assess(earlier,TEST),reverse=assess(earlier,list(reversed(TEST)))))
    if args.timing:
        out.update(environment=dict(python=platform.python_version(),machine=platform.machine(),os=platform.system()),
                   timings=timings())
    print(json.dumps(out,indent=2))


if __name__=='__main__':
    main()
