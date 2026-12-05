"""Coordinator-only preparation. No hidden schedules or source records bundled."""
import json
import re

NAME=re.compile(r'[A-Za-z0-9_-]{1,48}')
def tag(x):
    return type(x) is str and bool(NAME.fullmatch(x))

def expand(case,shift):
    batches=case['batches']
    when,source=case['withdraw_at'],case['withdraw_source']
    if type(when) is not int or not 25<=when<=75 or (when-1)%10==0:
        raise ValueError('change review outside allowed window or coincides with addition')
    if not tag(source) or len(batches)!=10 or any(not b for b in batches):
        raise ValueError('need source and ten nonempty batches')
    known={}
    events=[]
    for batch in batches:
        for fields,a in batch:
            if len(fields)!=6 or not all(tag(v) for v in fields):
                raise ValueError('six coded string fields required')
            if a is not None and (not tag(a) or a!=fields[2]):
                raise ValueError('label must be source code or null')
            key=tuple(fields)
            if key in known and known[key]!=a:raise ValueError('inconsistent reference')
            known[key]=a
            events.append(fields[0])
    if not 10<=len(events)<=80:raise ValueError('row count')
    out=[]
    rows=[]
    for i in range(1,101):
        if (i-1)%10==0:rows.extend(batches[(i-1)//10])
        if i==when and not any(a==source for _,a in rows):raise ValueError('no support to withdraw')
        current=[[x,None if shift and i>=when and a==source else a] for x,a in rows]
        out.append(json.dumps(current,separators=(',',':')).encode())
    return out

def validate(cases):
    if len(cases)!=12:raise ValueError('need 12 independent groups')
    groups=set()
    events=set()
    sources=set()
    for case in cases:
        if set(case)!={'group','withdraw_at','withdraw_source','batches'}:raise ValueError('case fields')
        g=case['group']
        if not tag(g) or g in groups:raise ValueError('group identifier')
        groups.add(g)
        ev={f[0] for batch in case['batches'] for f,_ in batch}
        src={f[2] for batch in case['batches'] for f,_ in batch}
        if ev&events or src&sources:raise ValueError('encounter or source crosses groups')
        events.update(ev)
        sources.update(src)
        expand(case,True)
