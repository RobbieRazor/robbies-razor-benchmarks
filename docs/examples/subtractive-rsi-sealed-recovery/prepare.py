"""Coordinator only. Draw schedules once after assembling the groups privately."""
import json
from pathlib import Path
import secrets
import sys
from streams import validate

def prepare(groups):
    out=[]
    for g in groups:
        if set(g)!={'group','batches'}:raise ValueError('unexpected input')
        if not any(a is not None for batch in g['batches'][:2] for _,a in batch):
            raise ValueError('need a supported record in the first two batches')
        when=secrets.choice([i for i in range(25,76) if (i-1)%10])
        sources=sorted({a for batch in g['batches'][:(when-1)//10+1] for _,a in batch if a is not None})
        out.append(dict(g,withdraw_at=when,withdraw_source=secrets.choice(sources)))
    validate(out)
    return out

if __name__=='__main__':
    source,target=map(Path,sys.argv[1:])
    cases=prepare(json.loads(source.read_text()))
    with target.open('x') as f:json.dump(cases,f)
