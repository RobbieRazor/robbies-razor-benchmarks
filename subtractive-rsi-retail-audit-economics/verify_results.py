"""Rebuild the deterministic checks and re-aggregate the original timing blocks."""
import argparse
import hashlib
import json
from math import fsum
from pathlib import Path
from statistics import mean, median

import audit
import drift
from vendor import replies


def check(condition, label):
    if not condition:
        raise ValueError(label)


def read(name):
    return json.loads(Path('results', name).read_text())


def reply_oracle(policy, ticket):
    cohort, age, final_sale, receipt, show_window, _ = ticket
    cohorts = {'earlier': [0], 'later': [1], 'unknown': [0, 1]}[cohort]
    options = set()
    for i in cohorts:
        window, need_receipt, accept_final = policy[i]
        rules = [(need_receipt and not receipt, 'ask_proof'),
                 (final_sale and not accept_final, 'decline_final'),
                 (age > window, 'decline_window')]
        default = f'approve_{window}' if show_window else 'approve'
        options.add(next((msg for condition, msg in rules if condition), default))
    return options.pop() if len(options) == 1 else 'ask_date'


def verify_sampling(all_seeds):
    data = replies.cases()
    expected = [[reply_oracle(new, x) for x, _ in rows] for _, _, new, rows in data[1:]]
    check(sum(map(len, expected)) == 800, '800 replies')
    check(sum(msg != before for stages, (_, _, _, rows) in zip(expected, data[1:])
              for msg, (_, before) in zip(stages, rows)) == 209, '209 required repairs')
    recorded = read('sampling-safety.json')
    for mode in audit.MODES:
        for rate in audit.RATES:
            entry = recorded[f'{mode}/{rate}']
            counts = entry['per_seed']
            check(len(counts) == 400, 'seed count')
            for field, column in [('mean_errors', 0), ('waiver_detection', 1), ('mean_audits', 2),
                                  ('mean_hash_triggers', 3), ('mean_escalations', 4)]:
                check(mean(row[column] for row in counts) == entry[field], field)
            check(max(row[0] for row in counts) == entry['worst_errors'], 'worst case')
            check(mean(int(row[0] == 0) for row in counts) == entry['fraction_clean'], 'clean fraction')
            for seed in (range(400) if all_seeds else (0, 17, 399)):
                answers, trace = audit.execute(data, mode, rate, seed, True)
                check(list(map(len, answers)) == list(map(len, expected)), 'queue sizes')
                wrong = sum(a != b for qa, qb in zip(answers, expected) for a, b in zip(qa, qb))
                waiver = next(t for t in trace if t[0] == 'proof_waiver')
                observed = [wrong, int(waiver[3]), sum(t[2] for t in trace),
                            sum(t[4] for t in trace), sum(t[5] for t in trace)]
                check(observed == counts[seed], f'{mode}/{rate} seed {seed}')
    check(recorded['hash/0']['mean_errors'] == 0, 'fresh policy')
    check(recorded['stale_hash/0']['mean_errors'] == 34, 'stale waiver')
    for i in (1, 2):
        timing = read(f'audit-time-{i}.json')
        blocks = timing['blocks']
        check(len(blocks) == 25, 'timing blocks')
        for job, ratio in timing['paired_vs_direct'].items():
            check(median(b[job] / b['full/0'] for b in blocks) == ratio, job)
            check(median(b[job] for b in blocks) == timing['median_ms'][job], job)


def verify_drift():
    frames = drift.frames()
    check(len(frames) == 11 and all(len(json.loads(f)) == 192 for f in frames), 'frame count')
    winners = [drift.grade(f) for f in frames]
    for i in (1, 2):
        recorded = read(f'drift-{i}.json')
        blocks = recorded['blocks']
        check(len(blocks) == 30, 'drift timing blocks')
        for job in drift.JOBS:
            _, rows = drift.run(job, frames)
            for epoch, ((_, decision, witnesses), saved) in enumerate(zip(rows, recorded['traces'][job])):
                winner, _, revised, tries, skips, _, replays = decision
                check(list(decision) == saved['decision'] and witnesses == saved['witnesses'], job)
                check(winner == winners[epoch] and tries + skips == winner + 1, 'candidate correctness')
                check(revised == (epoch > 0), 'policy revision')
                check(replays == (skips if job.endswith('/replay') else 0), 'verification cost')
        for method, comparisons in recorded['ratios'].items():
            for baseline, ratio in comparisons.items():
                pairs = [(b[f'selective/{method}'], b[f'{baseline}/{method}']) for b in blocks]
                check(median(x['cpu_us']/y['cpu_us'] for x, y in pairs) == ratio['whole'], baseline)
                for k in range(11):
                    check(median(x['epoch_us'][k]/y['epoch_us'][k] for x, y in pairs) ==
                          ratio['epochs'][k], 'epoch ratio')
                    # Use accurate addition for the recorded floating-point durations.
                    # Built-in sum can round these totals differently between runtimes.
                    cumulative = median(
                        fsum(x['epoch_us'][:k + 1]) / fsum(y['epoch_us'][:k + 1])
                        for x, y in pairs
                    )
                    check(cumulative == ratio['cumulative'][k],
                          f'cumulative ratio, run {i}, {method}/{baseline}, epoch {k}: '
                          f'calculated {cumulative!r}, recorded {ratio["cumulative"][k]!r}')


def verify_guard_demo():
    for name, workload in read('guard-demo.json')['workloads'].items():
        blocks = workload['blocks']
        check(len(blocks) == 25, name)
        check(sum(not b['ledger']['enabled'] for b in blocks) == workload['disabled'], 'guard status')
        check(median(b['guarded_ns']/b['direct_ns'] for b in blocks)
              == workload['median_elapsed_ratio'], name)
        for b in blocks:
            l = b['ledger']
            check(l['avoided_calls'] + l['executions'] == l['calls'] == 128, 'call balance')
            check(l['estimated_net_ns'] == l['estimated_gross_hit_ns'] - l['guard_eval_ns'] -
                  l['audit_ns'], 'ledger balance')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--all-seeds', action='store_true')
    args = parser.parse_args()
    for line in Path('STUDY_SHA256SUMS').read_text().splitlines():
        digest, name = line.split('  ')
        check(hashlib.sha256(Path(name).read_bytes()).hexdigest() == digest, name)
    verify_sampling(args.all_seeds)
    verify_drift()
    verify_guard_demo()
    print('PASS: study fingerprints, retail outcomes, drift decisions, timing blocks and guard ledgers')
