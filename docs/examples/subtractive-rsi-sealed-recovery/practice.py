"""Twelve relabelings of one artificial fixture. Development smoke tests only."""
import json
def make():
    groups=[]
    for g in range(12):
        batches=[]
        for j in range(10):
            s=f'DEV{g}-s{j}'
            row=[f'DEV{g}-event{j}',f'claim{j}',s,'yes','yes','plain']
            batch=[[row,s]]
            for k in [0,1,3,4]:
                if k==4 and j<2:continue
                x=list(row)
                x[k]=x[k]+'X'
                batch.append([x,None])
            batches.append(batch)
        groups.append(dict(group=f'DEV{g}',batches=batches,withdraw_at=26+10*(g%5),withdraw_source=f'DEV{g}-s0'))
    return groups
if __name__=='__main__':print(json.dumps(make()))
