"""Reconstruct decisions and learned rules with a second implementation."""
import hashlib,json,sys
from pathlib import Path
import replies as r

def check(v,msg):
    if not v:raise ValueError(msg)

def grade(policy,x):
    g,day,final,receipt,numeric,channel=x
    outcomes=set()
    for i,name in enumerate(['earlier','later']):
        if g not in (name,'unknown'):continue
        limit,required,allowed=policy[i]
        code='approve_'+str(limit) if numeric else 'approve'
        if day>limit:code='decline_window'
        if final and not allowed:code='decline_final'
        if required and not receipt:code='ask_proof'
        outcomes.add(code)
    return outcomes.pop() if len(outcomes)==1 else 'ask_date'

def verify(record):
    data=r.cases()
    check(record['source_hashes']==r.hashes(),'source hashes')
    check(record['corpus_sha256']==hashlib.sha256(json.dumps(data).encode()).hexdigest(),'corpus hash')
    for method in r.METHODS:
        positive=[]
        expected=r.process(method,data,True)
        stages=record['traces'][method]
        check(stages==json.loads(json.dumps(expected)) and len(stages)==8,'replay')
        total={}
        for index,(name,old,new,rows) in enumerate(data):
            check(len(rows)==len({x for x,_ in rows})==100,'queue')
            labels=[grade(new,x) for x,y in rows]
            old_labels=[grade(old,x) for x,y in rows]
            check(old_labels==[y for x,y in rows],'original replies')
            changed={i for i in range(100) if labels[i]!=old_labels[i]}
            if index:
                stage=stages[index-1]
                check(stage['final']==labels,'post audit')
                chosen={i for i,z in enumerate(stage['selected']) if z}
                missed=changed-chosen
                if method in ('frozen','updated'):
                    common={str(k):positive[0][k] for k in (0,2,3,4,5)
                            if positive and len({p[k] for p in positive})==1}
                    check((stage['rule_before'] or {})==common,'learned from past')
                    picks=set()
                    for i,(x,_) in enumerate(rows):
                        groups={'earlier':[0],'later':[1],'unknown':[0,1]}[x[0]]
                        if any(old[g]!=new[g] for g in groups) and all(x[int(k)]==v for k,v in common.items()):picks.add(i)
                    check(picks==chosen,'selection')
                else:check(not missed,'fixed filter missed')
                cnt=dict(required=len(changed),reopened=len(chosen),missed=len(missed),
                    unnecessary=len(chosen-changed),skipped_audits=100-len(chosen),repairs=len(missed),
                    missed_date=sum(labels[i]=='ask_date' for i in missed),
                    false_approvals=sum(old_labels[i][:7]=='approve' and labels[i][:7]!='approve' for i in missed),
                    false_denials=sum(old_labels[i][:7]=='decline' and labels[i][:7]=='approve' for i in missed))
                check(stage['counts']==cnt,'counts')
                for k,v in cnt.items():total[k]=total.get(k,0)+v
            if not index or method=='updated':positive.extend(rows[i][0] for i in sorted(changed))
        check(record['totals'][method]==total,'totals')
    check(len(record['blocks'])==30 and all(set(b)==set(r.METHODS) and min(b.values())>0 for b in record['blocks']),'blocks')
    check(record['summary']==r.summary(record['blocks']),'timing summaries')
if __name__=='__main__':
    for name in sys.argv[1:] or ['run-1.json','run-2.json']:
        verify(json.loads(Path(name).read_text()))
        print('PASS',name)
