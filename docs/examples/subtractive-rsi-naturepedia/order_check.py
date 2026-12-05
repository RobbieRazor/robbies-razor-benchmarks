"""Post hoc sensitivity analysis, added after the primary pilot runs."""
from itertools import combinations, permutations
from collections import Counter
import json
import pilot


def main():
    # Keep shorter keys first. Change the order of fields to break ties.
    rows=[]
    for order in permutations(range(6)):
        pilot.CANDIDATES=tuple(tuple(sorted(k)) for n in range(7) for k in combinations(order,n))
        counts=[]
        for mode in ('unpruned','frozen_after_first','adaptive'):
            r=pilot.run(mode,True)
            if r['errors'] or r['reverse']['errors'] or r['stages'][-1]['key']!=pilot.EXPERT:
                raise ValueError((order,mode))
            counts.append(sum(x['replays'] for x in r['stages']))
        rows.append([''.join(map(str,order)),*counts])
    gains=Counter(frozen-adaptive for _,_,frozen,adaptive in rows)
    print(json.dumps(dict(status='post hoc',columns=['field_order','unpruned','frozen','adaptive'],
                          extra_replays_avoided_vs_frozen=gains,rows=rows)))


if __name__=='__main__':
    main()
