"""Sampling policy experiment on the published retail queues; standard library only."""
import argparse
import hashlib
import json
import random
import statistics
import time
from pathlib import Path
from vendor import replies as retail

RATES = (0, 2, 5, 10, 25, 100)
MODES = ('sample', 'expand', 'dependency', 'hash', 'stale_hash')
WAIVER = 'proof_waiver'

def fingerprint(policy):
    raw = json.dumps(policy, separators=(',', ':')).encode()
    return hashlib.sha256(raw).digest()

def execute(data, mode, pct, seed, detailed=False):
    rng = random.Random(seed) if mode != 'full' else None
    rule = None
    if mode not in ('full', 'dependency'):
        _, _, new, rows = data[0]
        rule = retail.learn(None, [x for x, y in rows if retail.reply(new, x) != y])
    output = []
    stages = []
    for name, old, new, rows in data[1:]:
        if mode == 'full':
            answers = [retail.reply(new, x) for x, _ in rows]
            output.append(answers)
            continue
        method = 'dependency' if mode == 'dependency' else 'updated'
        selected = [retail.choose(method, rule, old, new, x) for x, _ in rows]
        answers = [retail.reply(new, x) if pick else y for (x, y), pick in zip(rows, selected)]
        trigger = False
        if mode in ('hash', 'stale_hash'):
            old_hash = fingerprint(old)
            observed_hash = old_hash if mode == 'stale_hash' and name == WAIVER else fingerprint(new)
            trigger = old_hash != observed_hash
        remainder = []
        found = audits = 0
        for i, pick in enumerate(selected):
            if pick:
                continue
            inspect = trigger or pct == 100 or (pct > 0 and rng.random() < pct/100)
            if inspect:
                audits += 1
                result = retail.reply(new, rows[i][0])
                if result != answers[i]:
                    found += 1
                    answers[i] = result
            else:
                remainder.append(i)
        escalated = mode == 'expand' and bool(found)
        if escalated:
            for i in remainder:
                answers[i] = retail.reply(new, rows[i][0])
            audits += len(remainder)
        if mode != 'dependency':
            rule = retail.learn(rule, [x for (x, y), result in zip(rows, answers) if result != y])
        if detailed:
            stages.append((name, sum(selected), audits, bool(found), trigger, escalated))
        output.append(answers)
    return output, stages

def safety(data):
    expected = execute(data, 'full', 0, 0)[0]
    summaries = {}
    for mode in MODES:
        for pct in RATES:
            counts = []
            for seed in range(400):
                answers, stages = execute(data, mode, pct, seed, True)
                errors = sum(sum(a != b for a,b in zip(queue,truth)) for queue,truth in zip(answers,expected))
                waiver = next(s for s in stages if s[0] == WAIVER)
                counts.append([errors, int(waiver[3]), sum(s[2] for s in stages),
                               sum(s[4] for s in stages), sum(s[5] for s in stages)])
            summaries[f'{mode}/{pct}'] = dict(
                mean_errors=statistics.mean(x[0] for x in counts),
                worst_errors=max(x[0] for x in counts),
                fraction_clean=statistics.mean(int(x[0]==0) for x in counts),
                waiver_detection=statistics.mean(x[1] for x in counts),
                mean_audits=statistics.mean(x[2] for x in counts),
                mean_hash_triggers=statistics.mean(x[3] for x in counts),
                mean_escalations=statistics.mean(x[4] for x in counts),
                per_seed=counts)
    return summaries

def timings(data, seed):
    rng=random.Random(seed)
    jobs=[(mode,pct) for mode in MODES for pct in RATES]+[('full',0)]
    for pair in jobs:
        execute(data,*pair,seed)
    blocks=[]
    for block in range(25):
        rng.shuffle(jobs)
        row={}
        for mode,pct in jobs:
            c=time.process_time_ns()
            for j in range(3):
                execute(data,mode,pct,block*3+j)
            row[f'{mode}/{pct}']=(time.process_time_ns()-c)/3e6
        blocks.append(row)
    med=statistics.median
    return dict(blocks=blocks,median_ms={k:med(x[k] for x in blocks) for k in blocks[0]},
                paired_vs_direct={k:med(x[k]/x['full/0'] for x in blocks) for k in blocks[0]})
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--safety',action='store_true')
    p.add_argument('--seed',type=int,default=7610)
    args=p.parse_args()
    data=retail.cases()
    print(json.dumps(safety(data) if args.safety else timings(data,args.seed)))
