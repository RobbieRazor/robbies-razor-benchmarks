"""Compare the decorator with two pure functions at the same inputs and policy change."""
import hashlib
import json
import platform
import random
import statistics
import sys
import time

from razor_guard import razor_guard


def cheap(ticket, terms):
    return ticket <= terms['window']


def costly(ticket, terms):
    value = bytes([ticket, terms['window']])
    for _ in range(1000):
        value = hashlib.sha256(value).digest()
    return value.hex()


def sequence(function, guarded, seed):
    start = time.perf_counter_ns()
    if guarded:
        function = razor_guard(logic_version='1', dependency_keys=['window'], audit_rate=.05,
                               min_calls=32, seed=seed)(function)
    answers = []
    for i in range(128):
        terms = {'window': 2 if i < 64 else 1}
        answers.append(function(i % 4, terms))
    elapsed = time.perf_counter_ns() - start
    return elapsed, answers, function.guard.info() if guarded else None


def benchmark():
    data = {}
    for name, function in [('cheap', cheap), ('costly', costly)]:
        blocks = []
        for seed in range(25):
            order = [True, False]
            random.Random(seed).shuffle(order)
            runs = {g: sequence(function, g, seed) for g in order}
            if runs[True][1] != runs[False][1]:
                raise ValueError('Output mismatch')
            blocks.append({'direct_ns': runs[False][0], 'guarded_ns': runs[True][0],
                           'ledger': runs[True][2]})
        data[name] = {
            'blocks': blocks,
            'median_elapsed_ratio': statistics.median(b['guarded_ns']/b['direct_ns'] for b in blocks),
            'disabled': sum(not b['ledger']['enabled'] for b in blocks),
        }
    return {'python': sys.version, 'platform': platform.platform(), 'workloads': data}


if __name__ == '__main__':
    print(json.dumps(benchmark()))
