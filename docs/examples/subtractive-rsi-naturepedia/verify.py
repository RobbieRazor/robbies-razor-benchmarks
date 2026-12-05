"""Check saved pilot records using pairwise comparisons, independently of pilot.replay."""
from pathlib import Path
import hashlib
import itertools
import json
import statistics
import sys


def require(condition, note):
    if not condition:
        raise ValueError(note)


def check(path):
    root = Path(__file__).resolve().parent
    report = json.loads(Path(path).read_text())
    for source, digest in [('pilot.py','implementation_sha256'),('PROTOCOL.md','protocol_sha256')]:
        require(hashlib.sha256((root/source).read_bytes()).hexdigest()==report[digest],source)
    keys = [list(key) for n in range(7) for key in itertools.combinations(range(6),n)]
    dev = report['development']
    test = report['evaluation']
    require([len(x) for x in dev]==[8,10,12] and len(test)==48,'split sizes')
    training = {label.split('/')[0] for block in dev for label,_,_ in block}
    reserved = {label.split('/')[0] for label,_,_ in test}
    require(len(reserved)==4 and not training.intersection(reserved),'encounter split')
    for label,_,expected in sum(dev,[])+test:
        scene,variant,_=label.split('/')
        require(expected==(scene+'-account' if variant=='original' else None),'label rule')

    def conflict(key, rows):
        return any(a[2]!=b[2] and all(a[1][j]==b[1][j] for j in key)
                   for a,b in itertools.combinations(rows,2))

    def verify_decisions(rows,key,stats,log=None):
        cache={}
        predicted=[]
        for i,(label,fields,expected) in enumerate(rows):
            token=i if key is None else tuple(fields[j] for j in key)
            hit=token in cache
            actual=cache.setdefault(token,expected)
            if log is not None:
                require(log[i]==dict(case=label,expected=expected,actual=actual,reused=hit),'decision trace')
            predicted.append((expected,actual))
        require(stats['lookups']==len(cache) and stats['decisions']==len(rows),'resolver count')
        wrong=[p for p in predicted if p[0]!=p[1]]
        require(len(wrong)==stats['errors'],'error count')
        require(sum(a is not None for _,a in wrong)==stats['unsupported'],'unsupported')
        require(sum(a is None for _,a in wrong)==stats['missed_support'],'missed support')

    for mode,m in report['results'].items():
        mandatory=mode not in ('expert','recompute')
        require(len(m['stages'])==(3 if mandatory else 0),'number of stages')
        for i,stage in enumerate(m['stages']):
            history=sum(dev[:i+1],[])
            best=next(k for k in keys if not conflict(k,history))
            require(stage['key']==best,'first valid key')
            skipped=[v for v in m['skipped_candidates'] if v[0]==i]
            require(len(skipped)==len({tuple(v[1]) for v in skipped})==stage['skipped'],'skip count')
            require(stage['replays']+len(skipped)==keys.index(best)+1,'candidate total')
            prior=dev[0] if mode=='frozen_after_first' and i else sum(dev[:i],[])
            answers={tuple(fields):gold for _,fields,gold in prior}
            for _,key,delta,(x,y) in skipped:
                require(keys.index(key)<keys.index(best),'skip order')
                require(answers[tuple(x)]!=answers[tuple(y)],'witness from previous rounds')
                require([j for j in range(6) if x[j]!=y[j]]==delta,'witness detail')
                require(not set(delta).intersection(key) and conflict(key,history),'invalid skip')
        require(not m['concealed_viable_keys'],'audit')
        key=m['stages'][-1]['key'] if mandatory else (list(range(5)) if mode=='expert' else None)
        require(len(m['trace'])==48,'forward trace')
        verify_decisions(test,key,m,m['trace'])
        verify_decisions(test[::-1],key,m['reverse'])
    first=report['results']['adaptive']['stages'][0]['key']
    verify_decisions(test,first,report['first_key_on_test']['forward'])
    verify_decisions(test[::-1],first,report['first_key_on_test']['reverse'])
    for phase in report.get('timings',{}).values():
        series=phase['cpu_us_per_pipeline']
        for name,samples in series.items():
            require(len(samples)==30 and min(samples)>0 and statistics.median(samples)==phase['median_us'][name],'timing samples')
        require(statistics.median(x/y for x,y in zip(series['adaptive'],series['unpruned']))==phase['paired_ratio_adaptive_over_unpruned'],'paired ratio')
    return {k:v for k,v in report.items() if k not in ('environment','timings')}


if __name__=='__main__':
    runs=[check(p) for p in sys.argv[1:]]
    require(bool(runs),'supply result JSON paths')
    require(all(run==runs[0] for run in runs),'deterministic run parity')
    print('Verified labels, candidate keys, witnesses, audits, decisions and reported aggregate statistics.')
