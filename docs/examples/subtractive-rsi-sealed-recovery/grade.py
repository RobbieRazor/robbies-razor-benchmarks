"""Independent pairwise oracle for the first consistent key. Run after collection."""
import itertools
import json
from pathlib import Path
import random
import statistics
import sys
from run import check_manifest,digest,REPEATS,JOBS
import streams

def oracle(raw):
    rows=json.loads(raw)
    # For each conflicting pair, a valid key must include an index on which they differ.
    constraints={frozenset(i for i in range(6) if x[i]!=y[i])
                 for (x,a),(y,b) in itertools.combinations(rows,2) if a!=b}
    keys=[set(c) for n in range(7) for c in itertools.combinations(range(6),n)]
    return next(i for i,key in enumerate(keys) if all(key & d for d in constraints))

def require(check,message):
    if not check:raise ValueError(message)
def ci(values):
    med=statistics.median
    r=random.Random(75205)
    sims=sorted(med(r.choices(values,k=len(values))) for _ in range(5000))
    return dict(median=med(values),interval95=[sims[124],sims[4874]],group_ratios=values)

def grade(path,folder):
    meta=json.loads((folder/'start.json').read_text())
    require(check_manifest()==meta['manifest_sha256'],'manifest mismatch')
    raw=path.read_bytes()
    require(digest(raw)==meta['corpus_sha256'],'corpus changed')
    cases=json.loads(raw)
    streams.validate(cases)
    results=(folder/'measurements.jsonl').read_bytes()
    require(digest(results)==(folder/'completed.sha256').read_text().strip(),'incomplete or changed log')
    observations={}
    for line in results.splitlines():
        x=json.loads(line)
        key=x['group'],x['shift'],x['job'],x['repeat']
        require(key not in observations,'duplicate')
        require(len(x['steps_ns'])==100 and min(x['steps_ns'])>0 and x['cpu_ns']>=sum(x['steps_ns']),'timing')
        observations[key]=x
    require(len(observations)==len(cases)*2*len(JOBS)*REPEATS,'wrong size')
    streams_out=[]
    med=statistics.median
    for case in cases:
        g=case['group']
        pos=case['withdraw_at']-1
        for shift in [False,True]:
            frames=streams.expand(case,shift)
            # Independently check paired static/withdrawal construction from the input batches.
            for i,frame in enumerate(frames):
                rows=[(f,a) for batch in case['batches'][:i//10+1] for f,a in batch]
                expect=[[f,None if shift and i>=pos and a==case['withdraw_source'] else a] for f,a in rows]
                require(json.loads(frame)==expect,'stream construction')
            winners={f:oracle(f) for f in set(frames)}
            record=dict(group=g,shift=shift,methods={})
            for job in JOBS:
                runs=[observations[(g,shift,job,j)] for j in range(REPEATS)]
                trace=runs[0]['trace']
                require(len(trace)==100,'missing decisions')
                for i,(f,entry) in enumerate(zip(frames,trace)):
                    n,changed,alarm,trials,skips,expired,audits=entry
                    require(n==winners[f],'incorrect key')
                    require(changed==(i==0 or frames[i-1]!=f),'wrong change signal')
                    require(alarm==(shift and i==pos),'missed or spurious revision')
                    require(trials+skips==(n+1 if changed else 0),'coverage')
                    require(audits==(skips if job.endswith('/replay') else 0),'audit accounting')
                record['methods'][job]=dict(cpu_ns=med(x['cpu_ns'] for x in runs),
                      wall_ns=med(x['wall_ns'] for x in runs),event_cpu_ns=med(x['steps_ns'][pos] for x in runs),
                      full_tests=sum(t[3] for t in trace),verified_skips=sum(t[4] for t in trace),
                      invalidated=sum(t[5] for t in trace),audit_replays=sum(t[6] for t in trace),
                      event_trace=trace[pos])
            streams_out.append(record)
    contrasts={}
    for shift in [True,False]:
        for audit in ['pair','replay']:
            for denominator in ['reset_on_revision','reset_on_change','unpruned']:
                for timing in ['cpu_ns','event_cpu_ns']:
                    values=[]
                    for x in streams_out:
                        if x['shift']!=shift:continue
                        v=x['methods']
                        values.append(v['selective/'+audit][timing]/v[denominator+'/'+audit][timing])
                    name=f'{shift}/{audit}/{denominator}/{timing}'
                    contrasts[name]=ci(values)
    primary='True/pair/reset_on_revision/cpu_ns'
    expired=sum(x['methods']['selective/pair']['invalidated'] for x in streams_out if x['shift'])
    upper=contrasts[primary]['interval95'][1]
    return dict(meta=meta,primary=primary,all_keys_correct=True,expired_reasons=expired,
                primary_saving_observed=bool(meta['mode']=='sealed' and expired>0 and upper<1),
                contrasts=contrasts,streams=streams_out)
if __name__=='__main__':
    print(json.dumps(grade(Path(sys.argv[1]),Path(sys.argv[2])),indent=2))
