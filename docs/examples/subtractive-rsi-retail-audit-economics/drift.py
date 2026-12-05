"""Carry the unmodified frozen search through a ten-edit policy path."""
import argparse
import itertools
import json
import random
import statistics
import time
from vendor.policy import Search, KEYS

EDITS = (('late',0,14),('late',1,False),('early',2,True),('early',0,21),
         ('late',2,True),('early',2,False),('late',0,21),('early',1,False),
         ('late',2,False),('early',0,30))
JOBS=tuple(f'{m}/{a}' for m in ('selective','reset_on_revision','unpruned') for a in ('pair','replay'))

def frames():
    policy={'early':[30,True,False],'late':[30,True,False]}
    grid=list(itertools.product(policy,(10,14,15,20,22,31),(False,True),(False,True),
                                ('store','email'),('red','blue')))
    out=[]
    for edit in (None,)+EDITS:
        if edit:
            group,field,value=edit
            policy[group][field]=value
        rows=[]
        for x in grid:
            window,proof_required,final_allowed=policy[x[0]]
            if proof_required and not x[3]: label='ask_proof'
            elif x[2] and not final_allowed: label='decline_final'
            elif x[1]>window: label='decline_time'
            else: label='approve'
            rows.append((x,label))
        out.append(json.dumps(rows,separators=(',',':')).encode())
    return out

def grade(frame):
    rows=json.loads(frame)
    constraints={frozenset(k for k in range(6) if x[k]!=z[k])
                 for (x,y),(z,w) in itertools.combinations(rows,2) if y!=w}
    return next(i for i,key in enumerate(KEYS) if all(set(key)&d for d in constraints))

def run(job,snapshots):
    clock=time.process_time_ns
    start=clock()
    engine=Search(*job.split('/'))
    epochs=[]
    for snapshot in snapshots:
        t=clock()
        decision=engine.step(snapshot)
        epochs.append((clock()-t,decision,len(engine.why)))
    del engine
    return clock()-start,epochs

def benchmark(seed):
    snapshots=frames()
    winners=[grade(f) for f in snapshots]
    traces={}
    for job in JOBS:
        _,rows=run(job,snapshots)
        if [x[1][0] for x in rows]!=winners:raise RuntimeError('winning key')
        if any(not x[1][2] for x in rows[1:]):raise RuntimeError('missing revision')
        traces[job]=[{'decision':x[1],'witnesses':x[2]} for x in rows]
    jobs=list(JOBS)
    rng=random.Random(seed)
    blocks=[]
    for _ in range(30):
        order=rng.sample(jobs,len(jobs))
        block={}
        for j in order:
            runs=[run(j,snapshots) for _ in range(10)]
            block[j]={'cpu_us':sum(x[0] for x in runs)/10000,
                      'epoch_us':[sum(x[1][i][0] for x in runs)/10000 for i in range(len(snapshots))]}
        blocks.append(block)
    med=statistics.median
    ratios={}
    for audit in ('pair','replay'):
        ratios[audit]={}
        for other in ('reset_on_revision','unpruned'):
            pairs=[(b['selective/'+audit],b[other+'/'+audit]) for b in blocks]
            ratios[audit][other]=dict(whole=med(x['cpu_us']/y['cpu_us'] for x,y in pairs),
                epochs=[med(x['epoch_us'][i]/y['epoch_us'][i] for x,y in pairs) for i in range(11)],
                cumulative=[med(sum(x['epoch_us'][:i+1])/sum(y['epoch_us'][:i+1]) for x,y in pairs) for i in range(11)])
    return dict(seed=seed,edits=EDITS,traces=traces,ratios=ratios,blocks=blocks)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--seed',type=int,default=7612)
    print(json.dumps(benchmark(p.parse_args().seed)))
