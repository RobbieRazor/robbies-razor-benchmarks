"""Candidate v0.4.0. Search for the first consistent evidence key on current records."""
import itertools
import json
import operator

METHODS=('selective','reset_on_revision','reset_on_change','unpruned')
AUDITS=('pair','replay')
KEYS=tuple(k for size in range(7) for k in itertools.combinations(range(6),size))

def conflict(fn,rows):
    seen={}
    for j,(fields,label) in enumerate(rows):
        token=fn(fields)
        if token in seen:
            i=seen[token]
            if rows[i][1]!=label:
                return i,j
        else:
            seen[token]=j
    return None

def valid_reason(rows,pair,key):
    i,j=pair
    if i==j or not (0<=i<len(rows) and 0<=j<len(rows)):
        return False
    (x,a),(y,b)=rows[i],rows[j]
    return a!=b and all(x[k]==y[k] for k in key)

class Search:
    def __init__(self,method,audit):
        if method not in METHODS or audit not in AUDITS:raise ValueError('configuration')
        self.method,self.audit=method,audit
        self.rows=[]
        self.why={}
        self.winner=None
        self.project=[operator.itemgetter(*k) if k else lambda x: () for k in KEYS]
        self.masks=[sum(1<<i for i in k) for k in KEYS] if method!='unpruned' else []

    def step(self,raw):
        # Only the records visible in this review enter this function.
        rows=json.loads(raw)
        if rows==self.rows and self.winner is not None:
            return (self.winner,False,False,0,0,0,0)
        revised=rows[:len(self.rows)]!=self.rows
        if self.method=='reset_on_change' or (self.method=='reset_on_revision' and revised):
            self.why.clear()
        self.rows=rows
        attempts=skips=expired=replays=0
        for n,key in enumerate(KEYS):
            if self.method!='unpruned':
                reason=None
                for bits,pair in self.why.items():
                    if not bits & self.masks[n]:
                        reason=pair
                        break
                if reason is not None:
                    if valid_reason(rows,reason,key):
                        if self.audit=='replay':
                            replays+=1
                            if conflict(self.project[n],rows) is None:raise ValueError('bad skip')
                        skips+=1
                        continue
                    del self.why[bits]
                    expired+=1
            attempts+=1
            pair=conflict(self.project[n],rows)
            if pair is None:
                # Independent projection in final consistency check.
                labels={}
                for fields,label in rows:
                    token=tuple(fields[i] for i in key)
                    if token in labels and labels[token]!=label:raise ValueError('bad winner')
                    labels[token]=label
                self.winner=n
                return (n,True,revised,attempts,skips,expired,replays)
            if self.method!='unpruned':
                x,y=(rows[i][0] for i in pair)
                bits=sum(1<<j for j in range(6) if x[j]!=y[j])
                self.why.setdefault(bits,pair)
        raise ValueError('no consistent key')
