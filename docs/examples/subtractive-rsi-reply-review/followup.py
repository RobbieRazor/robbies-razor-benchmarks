"""Post-result scoped learning experiment for saved customer replies."""
import argparse,hashlib,json,random,statistics,time,platform
from pathlib import Path
import replies as r
from verify import grade,check
JOBS=('full','dependency','updated','scoped')
def terms(old,new):
    return tuple(k for k in range(3) if any(a[k]!=b[k] for a,b in zip(old,new)))
def process(method,data,detailed=False):
    if method!='scoped':return r.process(method,data,detailed)
    memory={}
    _,old,new,rows=data[0]
    memory[terms(old,new)]=r.learn(None,[x for x,y in rows if y!=r.reply(new,x)])
    trace=[]
    for name,old,new,rows in data[1:]:
        family=terms(old,new)
        rule=memory.get(family)
        selected=[r.choose('updated',rule,old,new,x) for x,y in rows]
        answers=[r.reply(new,x) if z else y for (x,y),z in zip(rows,selected)]
        for i,pick in enumerate(selected):
            if not pick:
                checked=r.reply(new,rows[i][0])
                if checked!=answers[i]:answers[i]=checked
        changes=[i for i,((x,y),a) in enumerate(zip(rows,answers)) if y!=a]
        memory[family]=r.learn(rule,(rows[i][0] for i in changes))
        if detailed:
            trace.append(dict(bulletin=name,terms=list(family),rule_before=rule,selected=selected,
                final=answers,counts=r.counts([y for _,y in rows],selected,answers)))
    return trace
def summary(blocks):
    med=statistics.median
    ratios={}
    for other in JOBS[:-1]:
        values=[x['scoped']/x[other] for x in blocks]
        rng=random.Random(760)
        sims=sorted(med(rng.choices(values,k=len(values))) for _ in range(2000))
        ratios[other]=dict(ratio=med(values),interval95=[sims[49],sims[1949]])
    return dict(cpu_ms={m:med(x[m] for x in blocks) for m in JOBS},scoped_vs=ratios)
def hashes():
    h=r.hashes()
    for line in (r.ROOT/'FOLLOWUP_SHA256SUMS').read_text().splitlines():
        d,n=line.split()
        check(hashlib.sha256((r.ROOT/n).read_bytes()).hexdigest()==d,n)
        h[n]=d
    return h
def totals(traces):
    return {m:{k:sum(s['counts'][k] for s in path) for k in path[0]['counts']} for m,path in traces.items()}
def run(seed):
    data=r.cases()
    traces={m:process(m,data,True) for m in JOBS}
    rng=random.Random(seed)
    blocks=[]
    for m in JOBS:process(m,data)
    for _ in range(30):
        order=list(JOBS)
        rng.shuffle(order)
        block={}
        for m in order:
            c=time.process_time_ns()
            for j in range(10):process(m,data)
            block[m]=(time.process_time_ns()-c)/1e7
        blocks.append(block)
    return dict(seed=seed,source_hashes=hashes(),traces=traces,totals=totals(traces),
                blocks=blocks,summary=summary(blocks),python=platform.python_version(),platform=platform.platform())
def verify(path):
    report=json.loads(Path(path).read_text())
    check(report['source_hashes']==hashes(),'hashes')
    data=r.cases()
    expected={m:process(m,data,True) for m in JOBS}
    check(report['traces']==json.loads(json.dumps(expected)),'traces')
    check(report['totals']==totals(expected),'totals')
    past={}
    for j,(name,old,new,rows) in enumerate(data):
        cols=tuple(k for k in range(3) if (old[0][k],old[1][k])!=(new[0][k],new[1][k]))
        history=past.setdefault(cols,[])
        required=[i for i,(x,y) in enumerate(rows) if grade(old,x)!=grade(new,x)]
        if j:
            state=report['traces']['scoped'][j-1]
            check(state['final']==[grade(new,x) for x,y in rows],'audit')
            shared={str(k):history[0][k] for k in (0,2,3,4,5) if history and len({x[k] for x in history})==1}
            check(list(cols)==state['terms'] and shared==(state['rule_before'] or {}),'scope')
            selected=[]
            for x,y in rows:
                possible={'earlier':[0],'later':[1],'unknown':[0,1]}[x[0]]
                selected.append(any(old[k]!=new[k] for k in possible) and all(x[int(f)]==z for f,z in shared.items()))
            check(selected==state['selected'],'selection')
            check(state['counts']['missed']==sum(not selected[i] for i in required),'missed')
        history.extend(rows[i][0] for i in required)
    check(len(report['blocks'])==30 and summary(report['blocks'])==report['summary'],'summary')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--seed',type=int,default=761)
    p.add_argument('--verify',nargs='+')
    a=p.parse_args()
    if a.verify:
        for name in a.verify:verify(name);print('PASS',name)
    else:print(json.dumps(run(a.seed),indent=2))
