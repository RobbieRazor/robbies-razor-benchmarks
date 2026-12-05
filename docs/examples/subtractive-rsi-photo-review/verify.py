"""Internal consistency check with a separate reconstruction of policy selections."""
import hashlib
import json
from pathlib import Path
import sys
import trial

root=Path(__file__).resolve().parent

def check(x,msg):
    if not x:
        raise ValueError(msg)

def verify(r):
    for line in (root/'freeze.sha256').read_text().splitlines():
        digest,name=line.split()
        check(hashlib.sha256((root/name).read_bytes()).hexdigest()==digest,name)
    records=json.loads((root/'records.json').read_text())
    check([x['id'] for x in records]==list(range(1,73)),'manifest')
    check(len(set(x['sha256'] for x in records))==72,'duplicate data hash')
    groups={int(line.split()[0]):line.split()[1] for line in (root/'drafts.txt').read_text().splitlines()}
    kinds={x['id']:x['kind'] for x in records if 'kind' in x}
    ids=sorted(kinds)
    check(len(ids)==55,'sample size')
    for section in ('primary','sensitivity_no_credit_42_60'):
        credited={i for i in ids if kinds[i] in ('correction','refinement')}
        if section!='primary':
            credited.difference_update((42,60))
        for mode,out in r[section]['results'].items():
            picks=ids[:8]
            if mode=='exhaustive':
                picks=ids[:]
            elif mode=='confidence_immediate':
                picks=([i for i in ids if groups[i][1]=='L']+[i for i in ids if groups[i][1]=='H'])[:32]
            else:
                for j in range(8,len(ids),10):
                    batch=ids[j:j+10]
                    pool=picks if mode=='updated' else ids[:8]
                    early,late=[],[]
                    for i in batch:
                        peers={p for p in pool if groups[p]==groups[i]}
                        avoid=(len(peers)>=2 and not (peers & credited)) if mode in ('updated','frozen') else (mode=='confidence' and groups[i][1]=='H')
                        (late if avoid else early).append(i)
                    selected=(early+late)[:(len(batch)-1)//2]
                    pick=min(set(batch)-set(selected),key=lambda i:hashlib.sha256(('audit-'+str(i)).encode()).hexdigest())
                    picks+=selected+[pick]
            check(picks==out['selected'],mode+' choice order')
            check(len(set(picks))==(55 if mode=='exhaustive' else 32),mode+' budget')
            check(set(out['useful_ids'])==set(picks)&credited,mode+' credits')
            check(set(out['missed'])==credited-set(picks),mode+' missed')
            check(out['correction']+out['refinement']==len(out['useful_ids']),mode+' breakdown')
    for mode,cases in r['changes'].items():
        for name,x in cases.items():
            bad=(mode=='id_only' and name not in ('unchanged','display_edit')) or (mode=='guarded' and name=='stale_view')
            check(x['wrong']==x['unsupported']==(55 if bad else 0),'source change '+name)
    check(r==trial.report(),'complete deterministic replay including shuffles')

if __name__=='__main__':
    for arg in sys.argv[1:] or [root/'result.json']:
        verify(json.loads(Path(arg).read_text()))
    print('PASS · 55 photographs, matched review budgets, both scoring variants, source changes and exact replay.')
