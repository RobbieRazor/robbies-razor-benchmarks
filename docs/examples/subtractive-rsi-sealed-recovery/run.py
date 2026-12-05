"""One local submission. Run on the coordinator's machine after the freeze."""
import argparse
import hashlib
import json
import platform
import random
import sys
import time
from pathlib import Path
import streams
from policy import Search,METHODS,AUDITS

ROOT=Path(__file__).resolve().parent
REPEATS=21
JOBS=[m+'/'+a for a in AUDITS for m in METHODS]
def digest(data):return hashlib.sha256(data).hexdigest()
def check_manifest():
    lines=(ROOT/'SHA256SUMS').read_bytes()
    for line in lines.decode().splitlines():
        h,f=line.split()
        if h!=digest((ROOT/f).read_bytes()):raise ValueError('freeze mismatch '+f)
    return digest(lines)

def measure(job,frames):
    # Schedule, group ID and future frames never enter Search.step.
    clock=time.process_time_ns
    trace=[]
    per_step=[]
    wall=time.perf_counter_ns()
    c=clock()
    s=Search(*job.split('/'))
    for frame in frames:
        t=clock()
        decision=s.step(frame)
        per_step.append(clock()-t)
        trace.append(decision)
    del s
    total=clock()-c
    return dict(cpu_ns=total,wall_ns=time.perf_counter_ns()-wall,steps_ns=per_step),trace

def collect(cases,folder):
    rng=random.Random(75204)
    with (folder/'measurements.jsonl').open('x') as log:
        for case in cases:
            conditions=[False,True]
            rng.shuffle(conditions)
            for shift in conditions:
                frames=streams.expand(case,shift)
                traces={}
                for repetition in range(-1,REPEATS):
                    jobs=JOBS.copy()
                    rng.shuffle(jobs)
                    for job in jobs:
                        counters,trace=measure(job,frames)
                        if job in traces and traces[job]!=trace:raise ValueError('nondeterministic output')
                        traces[job]=trace
                        if repetition<0:continue
                        record=dict(group=case['group'],shift=shift,repeat=repetition,job=job,**counters)
                        if repetition==0:record['trace']=trace
                        log.write(json.dumps(record)+'\n')
                        log.flush()

def main():
    p=argparse.ArgumentParser()
    p.add_argument('corpus',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--mode',required=True,choices=['development','sealed'])
    p.add_argument('--commit',required=True)
    a=p.parse_args()
    if a.mode=='sealed':
        import re
        if not re.fullmatch('[0-9a-f]{40}',a.commit):raise ValueError('supply public freeze commit')
        if a.output.resolve().is_relative_to(ROOT) or a.corpus.resolve().is_relative_to(ROOT):raise ValueError('private paths required')
    manifest=check_manifest()
    raw=a.corpus.read_bytes()
    cases=json.loads(raw)
    streams.validate(cases)
    if a.mode=="sealed" and any(c["group"].startswith("DEV") for c in cases):raise ValueError("development fixture cannot be sealed")
    a.output.mkdir(exist_ok=False)
    meta=dict(mode=a.mode,commit=a.commit,corpus_sha256=digest(raw),manifest_sha256=manifest,
              python=sys.version,machine=platform.platform(),created_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()))
    (a.output/'start.json').write_text(json.dumps(meta,indent=2)+'\n')
    collect(cases,a.output)
    (a.output/'completed.sha256').write_text(digest((a.output/'measurements.jsonl').read_bytes())+'\n')
    print('Collection complete. Lock the logs before grading.')
if __name__=='__main__':main()
