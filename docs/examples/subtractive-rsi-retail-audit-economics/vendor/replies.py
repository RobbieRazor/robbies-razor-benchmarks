"""Saved customer reply review. Synthetic returns policies. Python 3.10+."""
import argparse,hashlib,itertools,json,platform,random,statistics,time
from pathlib import Path

ROOT=Path(__file__).resolve().parent
METHODS=('full','scope','dependency','frozen','updated')
A=(30,True,False)
B=(14,True,False)
W=(30,False,False)
F=(30,True,True)
BULLETINS=[
 ('calibrate',(A,A),(A,B)),
 ('wording_only',(A,A),(A,A)),
 ('prospective',(A,A),(A,B)),
 ('extension',(A,B),(A,A)),
 ('proof_waiver',(A,A),(A,W)),
 ('proof_reinstated',(A,W),(A,A)),
 ('final_exception',(A,A),(F,F)),
 ('final_exception_ends',(F,F),(A,A)),
 ('combined',(A,B),((21,False,False),(30,True,True)))]
def segments(x):
    return (0,1) if x[0]=='unknown' else ((0,) if x[0]=='earlier' else (1,))
def segment(rule,x):
    window,proof,final_ok=rule
    if proof and not x[3]:return 'ask_proof'
    if x[2] and not final_ok:return 'decline_final'
    if x[1]>window:return 'decline_window'
    return 'approve_'+str(window) if x[4] else 'approve'
def reply(policy,x):
    groups=segments(x)
    first=segment(policy[groups[0]],x)
    if len(groups)>1 and first!=segment(policy[1],x):return 'ask_date'
    return first

def cases():
    rng=random.Random(757)
    grid=list(itertools.product(('earlier','later','unknown'),(0,10,14,15,20,21,22,30,31),
        (False,True),(False,True),(False,True),('store','email')))
    fixed=[(g,20,False,True,False,'store') for g in ('earlier','later','unknown')]+[
        ('later',10,False,True,True,'email'),('later',10,False,False,False,'email'),
        ('earlier',10,True,True,False,'store')]
    others=[x for x in grid if x not in fixed]
    out=[]
    for name,old,new in BULLETINS:
        tickets=fixed+rng.sample(others,100-len(fixed))
        out.append((name,old,new,[(x,reply(old,x)) for x in tickets]))
    return out

def dependency(old,new,x):
    for g in segments(x):
        a,b=old[g],new[g]
        if not x[3]:
            if a[1]!=b[1]:return True
            if a[1]:continue
        if x[2]:
            if a[2]!=b[2]:return True
            if not a[2]:continue
        if a[0]!=b[0]:return True
    return False

FIELDS=(0,2,3,4,5)
def learn(rule,positives):
    for x in positives:
        if rule is None:rule={k:x[k] for k in FIELDS}
        else:rule={k:v for k,v in rule.items() if x[k]==v}
    return rule

def choose(method,rule,old,new,x):
    if method=='full':return True
    if method=='dependency':return dependency(old,new,x)
    if not any(old[g]!=new[g] for g in segments(x)):return False
    return not rule or all(x[k]==v for k,v in rule.items())

def counts(previous,selected,final):
    required=[a!=b for a,b in zip(previous,final)]
    missed=[i for i,(y,z) in enumerate(zip(required,selected)) if y and not z]
    return dict(required=sum(required),reopened=sum(selected),missed=len(missed),
        unnecessary=sum(not y and z for y,z in zip(required,selected)),
        skipped_audits=len(previous)-sum(selected),repairs=len(missed),
        missed_date=sum(final[i]=='ask_date' for i in missed),
        false_approvals=sum(previous[i].startswith('approve') and not final[i].startswith('approve') for i in missed),
        false_denials=sum(previous[i].startswith('decline') and final[i].startswith('approve') for i in missed))

def process(method,data,detailed=False):
    rule=None
    trace=[]
    if method in ('frozen','updated'):
        _,old,new,rows=data[0]
        rule=learn(None,[x for x,y in rows if y!=reply(new,x)])
    for name,old,new,rows in data[1:]:
        before=rule
        # Lock the choice before opening any new reply.
        if method=='full':
            selected=[True]*len(rows)
            answers=[reply(new,x) for x,y in rows]
        else:
            selected=[choose(method,rule,old,new,x) for x,y in rows]
            answers=[reply(new,x) if z else y for (x,y),z in zip(rows,selected)]
            for i,pick in enumerate(selected):
                if not pick:
                    checked=reply(new,rows[i][0])
                    if checked!=answers[i]:answers[i]=checked
        # Produce the corrections the desk would send in every arm.
        changes=[i for i,((x,y),a) in enumerate(zip(rows,answers)) if y!=a]
        if method=='updated':
            rule=learn(rule,(rows[i][0] for i in changes))
        if detailed:
            old_replies=[y for x,y in rows]
            trace.append(dict(bulletin=name,rule_before=before,selected=selected,final=answers,
                              counts=counts(old_replies,selected,answers)))
    return trace

def summary(blocks):
    med=statistics.median
    ratios={}
    for other in METHODS[:-1]:
        values=[x['updated']/x[other] for x in blocks]
        rng=random.Random(760)
        sims=sorted(med(rng.choices(values,k=len(values))) for _ in range(2000))
        ratios[other]=dict(ratio=med(values),interval95=[sims[49],sims[1949]])
    return dict(cpu_ms={m:med(x[m] for x in blocks) for m in METHODS},updated_vs=ratios)
def hashes():
    out={}
    for line in (ROOT/'SHA256SUMS').read_text().splitlines():
        h,n=line.split()
        if hashlib.sha256((ROOT/n).read_bytes()).hexdigest()!=h:raise ValueError(n)
        out[n]=h
    return out

def run(seed):
    h=hashes()
    data=cases()
    traces={m:process(m,data,True) for m in METHODS}
    totals={m:{k:sum(stage['counts'][k] for stage in path) for k in path[0]['counts']} for m,path in traces.items()}
    rng=random.Random(seed)
    blocks=[]
    for m in METHODS:process(m,data)
    for _ in range(30):
        order=list(METHODS)
        rng.shuffle(order)
        block={}
        for m in order:
            c=time.process_time_ns()
            for j in range(10):process(m,data)
            block[m]=(time.process_time_ns()-c)/1e7
        blocks.append(block)
    return dict(seed=seed,source_hashes=h,python=platform.python_version(),platform=platform.platform(),
                corpus_sha256=hashlib.sha256(json.dumps(data).encode()).hexdigest(),traces=traces,
                totals=totals,blocks=blocks,summary=summary(blocks))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--seed',type=int,default=758)
    print(json.dumps(run(p.parse_args().seed),indent=2))
