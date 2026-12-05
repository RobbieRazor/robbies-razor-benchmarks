"""v0.2.0. Offline simulation using recorded photo judgments. Python 3.10+."""
import json
import random
from collections import Counter, defaultdict
from pathlib import Path
from hashlib import sha256

ROOT = Path(__file__).resolve().parent
MODES = ('sequential','confidence','frozen','updated','confidence_immediate','exhaustive')
USEFUL = ('correction','refinement')

def load():
    drafts = {}
    for line in (ROOT/'drafts.txt').read_text().splitlines():
        i,g,name = line.split(' ',2)
        drafts[int(i)] = (g,name)
    rows = json.loads((ROOT/'records.json').read_text())
    return {r['id']: dict(r,group=drafts[r['id']][0],draft=drafts[r['id']][1])
            for r in rows if 'exclusion' not in r}

def batches(order):
    return [order[i:i+10] for i in range(8,len(order),10)]

def audit_id(i):
    return sha256(f'audit-{i}'.encode()).digest()

def choose(batch,groups,observed,mode):
    # Only revealed outcomes enter observed. Each group has its own count.
    deferred = sorted(g for g,v in observed.items() if len(v)>=2 and not any(v))
    if mode in ('sequential','confidence'):
        deferred = []
    def priority(i):
        if mode=='confidence':
            return groups[i].endswith('H')
        return groups[i] in deferred
    slots=(len(batch)+1)//2
    pick=sorted(batch,key=priority)[:slots-1]
    probe=min((i for i in batch if i not in pick), key=audit_id)
    return pick+[probe],probe,deferred

def run(order,groups,labels,mode,trace=False):
    blocks=batches(order)
    budget=8+sum((len(b)+1)//2 for b in blocks)
    history=defaultdict(list)
    rounds=[]
    if mode=='exhaustive':
        chosen=list(order)
    elif mode=='confidence_immediate':
        chosen=sorted(order,key=lambda i:groups[i].endswith('H'))[:budget]
    else:
        chosen=order[:8]
        for i in chosen:
            history[groups[i]].append(labels[i] in USEFUL)
        for b in blocks:
            pick,probe,deferred=choose(b,groups,history,mode)
            if trace:
                rounds.append(dict(batch=b,selected=pick,audit=probe,deferred_groups=deferred))
            chosen.extend(pick)
            if mode=='updated':
                for i in pick:
                    history[groups[i]].append(labels[i] in USEFUL)
    if not trace:
        return sum(labels[i] in USEFUL for i in chosen)
    counts=Counter(labels[i] for i in chosen)
    useful=[i for i in chosen if labels[i] in USEFUL]
    return dict(review_count=len(chosen),correction=counts['correction'],
                refinement=counts['refinement'],unconfirmed=counts['unconfirmed'],
                after_calibration=(None if mode in ('confidence_immediate','exhaustive')
                                   else sum(labels[i] in USEFUL for i in chosen[8:])),
                useful_ids=useful,missed=[i for i in order if i not in chosen and labels[i] in USEFUL],
                selected=chosen,rounds=rounds)

def evaluate(rows,discount=False):
    groups={i:r['group'] for i,r in rows.items()}
    labels={i:('disputed' if discount and i in (42,60) else r['kind']) for i,r in rows.items()}
    results={m:run(list(rows),groups,labels,m,True) for m in MODES}
    comparisons={m:dict(win=0,tie=0,loss=0) for m in MODES if m not in ('updated','exhaustive')}
    sums=Counter()
    for seed in range(1000):
        order=list(rows)
        random.Random(seed).shuffle(order)
        yields={m:run(order,groups,labels,m) for m in MODES}
        sums.update(yields)
        for m,c in comparisons.items():
            delta=yields['updated']-yields[m]
            c['win' if delta>0 else 'loss' if delta<0 else 'tie']+=1
    return dict(results=results,updated_vs=comparisons,mean_yield={m:n/1000 for m,n in sums.items()})

def resolve(subject,record):
    return record[1] if subject==record[0] and record[2] else None

def decision(mode,i,base,current,view):
    if mode=='direct':
        return resolve(i,current),0,1
    if mode=='id_only':
        return base[1],0,0
    if base[:3]==view[:3]:
        return base[1],1,0
    return resolve(i,current),1,1

def changes(rows):
    output={}
    ids=list(rows)
    for m in ('direct','id_only','guarded'):
        output[m]={}
        for n,i in enumerate(ids):
            j=ids[(n+1)%len(ids)]
            label=rows[i]['reference']
            base=(i,label,True,'heading')
            withdrawn=(i,label,False,'heading')
            for name,current,want in [
                ('unchanged',base,label),('display_edit',(i,label,True,'new'),label),
                ('withdrawn',withdrawn,None),('wrong_photo',(j,rows[j]['reference'],True,'heading'),None),
                ('empty_label',(i,None,True,'heading'),None),('stale_view',withdrawn,None)]:
                got,checks,calls=decision(m,i,base,current,base if name=='stale_view' else current)
                c=output[m].setdefault(name,dict(n=0,wrong=0,unsupported=0,guard_reads=0,resolutions=0))
                c['n']+=1
                c['wrong']+=int(want!=got)
                c['unsupported']+=int(want is None and got is not None)
                c['guard_reads']+=checks
                c['resolutions']+=calls
    return output

def report():
    rows=load()
    return dict(version='0.2.0',hashes={n:sha256((ROOT/n).read_bytes()).hexdigest() for n in
               ('PROTOCOL.md','drafts.txt','records.json','trial.py')},n=len(rows),
               kinds=dict(Counter(r['kind'] for r in rows.values())),primary=evaluate(rows),
               sensitivity_no_credit_42_60=evaluate(rows,True),changes=changes(rows))

if __name__=='__main__':
    print(json.dumps(report(),indent=2))
