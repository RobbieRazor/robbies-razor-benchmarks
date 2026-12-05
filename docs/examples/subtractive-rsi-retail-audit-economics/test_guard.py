"""Independent behavioral checks, including deterministic accounting."""
import unittest
from concurrent.futures import ThreadPoolExecutor
from razor_guard import razor_guard


class TestClock:
    def __init__(self):
        self.tick = 0
    def __call__(self):
        self.tick += 10
        return self.tick
    def charge(self, n):
        self.tick += n


class GuardTests(unittest.TestCase):
    def test_dependencies_and_unrelated_edits(self):
        @razor_guard(logic_version='1',dependency_keys=['window'],audit_rate=0)
        def decide(ticket, policy):
            self.assertEqual(set(policy),{'window'})
            return ticket['age'] <= policy['window']
        self.assertTrue(decide({'age':20},{'window':30,'heading':'old'}))
        self.assertTrue(decide({'age':20},{'window':30,'heading':'new'}))
        self.assertFalse(decide({'age':20},{'window':14,'heading':'new'}))
        info=decide.guard.info()
        self.assertEqual((info['avoided_calls'],info['invalidations'],info['executions']),(1,1,2))

    def test_output_isolation_and_dict_order(self):
        @razor_guard(logic_version='1',dependency_keys=[],audit_rate=0)
        def func(x,deps):
            return [x['a']]
        func(dict(a=2,b='x'),{}).append(9)
        result=func(dict(b='x',a=2),{})
        self.assertEqual(result,[2])
        result.append('altered')
        self.assertEqual(func(dict(a=2,b='x'),{}),[2])
        self.assertEqual(func.guard.info()['executions'],1)

    def test_type_sensitive_inputs(self):
        @razor_guard(logic_version='1',dependency_keys=[],audit_rate=0)
        def func(x,deps):return type(x).__name__
        self.assertEqual([func(v,{}) for v in (True,1,1.0)],['bool','int','float'])
        with self.assertRaises(TypeError):func({1:'not a JSON key'}, {})
        with self.assertRaises(TypeError):func(float('nan'), {})

    def test_absent_or_unreadable_source(self):
        @razor_guard(logic_version='1',dependency_keys=['current'],audit_rate=0)
        def func(x,deps):return deps['current']
        self.assertTrue(func(0,{'current':True}))
        with self.assertRaises(KeyError):func(0,{})
        def offline():raise OSError('source unavailable')
        with self.assertRaises(OSError):func(0,offline)
        self.assertEqual(func.guard.info()['avoided_calls'],0)

    def test_version_reset(self):
        @razor_guard(logic_version='1',dependency_keys=[],audit_rate=0)
        def func(x,deps):return x
        func(1,{})
        func.guard.reset(logic_version='2')
        self.assertEqual(func.guard.info()['entries'],0)
        func(1,{})
        self.assertEqual(func.guard.info()['logic_version'],'2')
        self.assertEqual(func.guard.info()['executions'],1)

    def test_public_evidence_hash(self):
        @razor_guard(logic_version='1', dependency_keys=['receipt'], audit_rate=0)
        def check(ticket, terms):
            return terms['receipt']

        def fingerprint(ticket, term):
            check(ticket, {'receipt': term})
            return check.guard.info()['last_evidence_hash']

        first = fingerprint('A', True)
        self.assertEqual(len(first), 64)
        self.assertEqual(first, fingerprint('A', True))
        self.assertNotEqual(first, fingerprint('B', True))
        self.assertNotEqual(first, fingerprint('A', False))
        check.guard.reset(logic_version='2')
        self.assertIsNone(check.guard.info()['last_evidence_hash'])
        self.assertNotEqual(first, fingerprint('A', True))

    def test_authoritative_snapshot_limitation(self):
        @razor_guard(logic_version='1', dependency_keys=['waiver'], audit_rate=1)
        def check(ticket, terms):
            return terms['waiver']

        stale = {'waiver': False}
        current = {'waiver': True}
        self.assertFalse(check('A', stale))
        self.assertFalse(check('A', stale))
        self.assertEqual(check.guard.info()['mismatches'], 0)
        self.assertTrue(check('A', current))
        self.assertEqual(check.guard.info()['invalidations'], 1)

    def test_capacity(self):
        @razor_guard(logic_version='1',dependency_keys=[],max_entries=1,audit_rate=0)
        def func(x,deps):return x
        for x in [1,2,1]:func(x,{})
        self.assertEqual((func.guard.info()['entries'],func.guard.info()['evictions']),(1,2))

    def test_negative_economics_and_fallback(self):
        clock=TestClock()
        @razor_guard(logic_version='1',dependency_keys=[],min_calls=3,audit_rate=0,clock=clock)
        def cheap(x,deps):return x
        for _ in range(3):self.assertEqual(cheap(4,{}),4)
        info=cheap.guard.info()
        self.assertEqual(info['disabled_reason'],'estimated_nonpositive_savings')
        self.assertLessEqual(info['estimated_net_ns'],0)
        self.assertEqual(info['avoided_calls'],2)
        cheap(4,{})
        self.assertEqual(cheap.guard.info()['executions'],2)

    def test_positive_economics_and_reader_cost(self):
        clock=TestClock()
        @razor_guard(logic_version='1',dependency_keys=['v'],min_calls=4,audit_rate=0,clock=clock)
        def slow(x,deps):
            clock.charge(1_000_000)
            return deps['v']
        def source():
            clock.charge(900)
            return {'v':True}
        for _ in range(10):slow(1,source)
        info=slow.guard.info()
        self.assertTrue(info['enabled'])
        self.assertGreaterEqual(info['guard_eval_ns'],9000)
        self.assertGreater(info['estimated_net_ns'],0)

    def test_full_audit_cost(self):
        clock=TestClock()
        @razor_guard(logic_version='1',dependency_keys=[],audit_rate=1,clock=clock)
        def func(x,deps):
            clock.charge(100)
            return x
        for _ in range(4):func(1,{})
        info=func.guard.info()
        self.assertEqual(info['audits'],3)
        self.assertEqual(info['estimated_gross_hit_ns'],info['audit_ns'])
        self.assertEqual(info['estimated_net_ns'],-info['guard_eval_ns'])

    def test_mismatch_retires_cache(self):
        # Deliberate contract violation exercises the defense if undeclared external state changes.
        hidden=[1]
        @razor_guard(logic_version='1',dependency_keys=[],audit_rate=1)
        def func(x,deps):return hidden[0]
        self.assertEqual(func(0,{}),1)
        hidden[0]=2
        self.assertEqual(func(0,{}),2)
        self.assertEqual(func.guard.info()['disabled_reason'],'audit_mismatch')
        self.assertEqual(func.guard.info()['entries'],0)
        hidden[0]=3
        self.assertEqual(func(0,{}),3)

    def test_audit_failure_propagates(self):
        flag=[False]
        @razor_guard(logic_version='1',dependency_keys=[],audit_rate=1)
        def func(x,deps):
            if flag[0]:raise OSError('authoritative check failed')
            return 1
        func(0,{})
        flag[0]=True
        with self.assertRaises(OSError):func(0,{})
        self.assertEqual(func.guard.info()['disabled_reason'],'audit_error')

    def test_parallel_callers(self):
        @razor_guard(logic_version='1',dependency_keys=[],min_calls=200,audit_rate=0)
        def func(x,deps):return [x]
        with ThreadPoolExecutor(6) as pool:
            results=list(pool.map(lambda x:func(3,{}),range(100)))
        self.assertTrue(all(x==[3] for x in results))
        self.assertEqual(func.guard.info()['executions'],1)

if __name__=='__main__':unittest.main()
