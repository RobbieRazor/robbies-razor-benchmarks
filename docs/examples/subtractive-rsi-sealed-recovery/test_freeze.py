import copy
import json
import unittest
from policy import Search,valid_reason
from streams import expand,validate
from prepare import prepare
from practice import make
from run import JOBS,measure,check_manifest
from grade import oracle

class Tests(unittest.TestCase):
    def test_manifest(self):check_manifest()
    def test_schedule(self):
        cases=make()
        validate(cases)
        groups=[{k:v for k,v in c.items() if k in ('group','batches')} for c in cases]
        validate(prepare(groups))
    def test_inputs(self):
        cases=make()
        for k,v in [('group','DEV1'),('withdraw_at',21),('withdraw_at',31),('withdraw_source','absent')]:
            x=copy.deepcopy(cases)
            x[0][k]=v
            with self.assertRaises(ValueError):validate(x)
        x=copy.deepcopy(cases)
        x[0]['batches'][0].append([x[0]['batches'][0][0][0],None])
        with self.assertRaises(ValueError):validate(x)
        x=copy.deepcopy(cases)
        x[1]['batches'][0].append(x[0]['batches'][0][0])
        with self.assertRaises(ValueError):validate(x)
    def test_reasons(self):
        rows=[(['a','1'],'yes'),(['a','0'],None)]
        self.assertTrue(valid_reason(rows,(0,1),(0,)))
        self.assertFalse(valid_reason(rows,(0,1),(1,)))
        self.assertFalse(valid_reason(rows,(0,2),()))
        rows[0]=(rows[0][0],None)
        self.assertFalse(valid_reason(rows,(0,1),()))
    def test_newly_valid(self):
        frames=[json.dumps([[['a']*6,'yes'],[['b']*6,None]]),json.dumps([[['a']*6,None],[['b']*6,None]])]
        for job in JOBS:
            s=Search(*job.split('/'))
            self.assertNotEqual(s.step(frames[0])[0],0)
            out=s.step(frames[1])
            self.assertEqual(out[0],0)
            if job.startswith('selective'):self.assertGreater(out[5],0)
    def test_unchanged_and_shifted(self):
        c=make()[0]
        for shift in (False,True):
            frames=expand(c,shift)
            winners={f:oracle(f) for f in set(frames)}
            for job in JOBS:
                _,trace=measure(job,frames)
                self.assertEqual([winners[f] for f in frames],[t[0] for t in trace])
                self.assertEqual(sum(t[2] for t in trace),int(shift))
                self.assertEqual(sum(t[1] for t in trace),10+int(shift))
                if shift and job.startswith('selective'):self.assertGreater(sum(t[5] for t in trace),0)
    def test_prefix(self):
        c=make()[0]
        for job in JOBS:
            _,a=measure(job,expand(c,True))
            _,b=measure(job,expand(c,False))
            self.assertEqual(a[:c['withdraw_at']-1],b[:c['withdraw_at']-1])

if __name__=='__main__':unittest.main()
