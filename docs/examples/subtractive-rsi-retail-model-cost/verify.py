"""Reconstruct the archived pilot from its responses, without calling a model."""
import argparse
import hashlib
import json
from collections import Counter
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ORIGINAL_SHA = 'f63bd99b4b7c572df03a38bf9d59f284b54a2add785e6706d5144ac969daa408'
FIXTURE_SHA = 'f9292cc553e4eb040da3a16143c6f647822e4d90d8b448324e45d67ed0f92cc6'
AUDIT = 'proof_waiver:1'
ARMS = ('direct', 'guarded')


def check(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_events(data):
    return [json.loads(line) for line in data.splitlines()]


def reference(c, policy):
    # All archived tickets are in-window, non-final-sale items. With unknown cohort
    # a disagreement between the two policy branches requires the purchase date.
    check(0 <= c['days'] <= 30, 'outside the defined case domain')
    applicable = {'later': (1,), 'unknown': (0, 1)}[c['cohort']]
    labels = {'ask_proof' if c[policy][i] and not c['receipt'] else 'approve' for i in applicable}
    return labels.pop() if len(labels) == 1 else 'ask_date'


def dollars(nano):
    return f"${Decimal(nano) / Decimal(1_000_000_000):.8f}"


def reconstruct(events, cases):
    start, summary = events[0], events[-1]
    check(start['event'] == 'start' and summary['event'] == 'summary', 'incomplete run')
    check(start['model'] == 'gpt-6-luna' and start['fixture_sha'] == FIXTURE_SHA, 'model or fixture')
    rates = {'input': 100, 'output': 500, 'cached': 10, 'cache_write': 125}
    check(start['prices_nano_usd_per_token'] == rates, 'rate card')
    ids = [c['id'] for c in cases]
    check(len(ids) == len(set(ids)) == 8, 'expected eight distinct cases')
    prior = {c['id']: reference(c, 'old_requires_receipt') for c in cases}
    expected = {c['id']: reference(c, 'new_requires_receipt') for c in cases}
    check(all(c['saved'] == prior[c['id']] and c['expected'] == expected[c['id']]
              for c in cases), 'fixture answer differs from independently evaluated policy')
    counts = {}
    for cid, row in zip(ids, events[1:9]):
        check(row['event'] == 'input_count' and row['case'] == cid, 'input-count events')
        counts[cid] = row['input_tokens']
    changed = {cid for cid in ids if prior[cid] != expected[cid]}
    check(len(changed) == 4 and AUDIT not in changed, 'case mix')
    plan = [(arm, cid) for i, cid in enumerate(ids)
            for arm in (ARMS if i % 2 == 0 else ARMS[::-1])
            if arm == 'direct' or cid in changed or cid == AUDIT]
    check(len(events) == 2 + len(counts) + 2 * len(plan), 'unexpected or missing events')
    answers = {'direct': {}, 'guarded': dict(prior)}
    calls, costs = Counter(), Counter()
    tokens = {arm: Counter() for arm in ARMS}
    total_cache = Counter()
    for i, (arm, cid) in enumerate(plan):
        attempt, response = events[9 + 2*i:11 + 2*i]
        check(attempt['event'] == 'attempt' and attempt['generation'] == i + 1 and
              response['event'] == 'response', 'attempt/response order')
        check(all(r['arm'] == arm and r['case'] == cid for r in (attempt, response)), 'case pairing')
        check(response['status'] == 'completed' and response['model'] == start['model']
              and response['service_tier'] == 'default', 'failed completion, changed tier or model')
        usage = response['usage']
        n, m = usage['input_tokens'], usage['output_tokens']
        details = usage['input_tokens_details']
        cached, written = details['cached_tokens'], details['cache_write_tokens']
        check(all(type(v) is int and v >= 0 for v in (n, m, cached, written)), 'token fields')
        check(n == counts[cid] and 0 < n <= 512 and 0 < m <= 32 and n + m == usage['total_tokens']
              and cached + written <= n, 'inconsistent token count')
        costs[arm] += ((n-cached-written)*rates['input'] + m*rates['output']
                       + cached*rates['cached'] + written*rates['cache_write'])
        total_cache.update(read=cached, write=written)
        calls[arm] += 1
        tokens[arm].update(input=n, output=m)
        answers[arm][cid] = response['output']
    check(answers['guarded'][AUDIT] == prior[AUDIT], 'audit outcome needs a different call plan')
    check(all(answers[arm] == expected for arm in ARMS), 'at least one incorrect final decision')
    money = {arm: dollars(costs[arm]) for arm in ARMS}
    delta = costs['direct'] - costs['guarded']
    check(summary['answers'] == answers and summary['errors'] == {'direct': [], 'guarded': []}
          and summary['both_exact'] is True and summary['audit_mismatch'] is False, 'summary labels')
    reused = len(ids) - calls['guarded']
    check(summary['calls'] == calls and summary['usage_tokens'] == tokens
          and summary['reused_without_recheck'] == reused, 'summary counts')
    check(summary['standard_generation_usd'] == money and summary['direct_minus_guarded_usd'] == dollars(delta)
          and summary['cheaper_and_both_exact'] == (delta > 0), 'summary costs')
    print(f"PASS: {len(ids)} exact decisions per arm, {len(plan)} completed generations, "
          f"one matching audit, {reused} saved replies reused without a generation")
    for arm in ARMS:
        print(f"{arm}: {calls[arm]} generations, {tokens[arm]['input']} input + "
              f"{tokens[arm]['output']} output tokens, {money[arm]}")
    print(f"Generation-cost difference: {dollars(delta)} ({100*Decimal(delta)/costs['direct']:.2f}%)")
    print(f"Provider cache tokens: {total_cache['read']} read and {total_cache['write']} written")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--original', type=Path, help='optional private live-run.jsonl')
    args = parser.parse_args()
    for line in (ROOT / 'SHA256SUMS').read_text().splitlines():
        hash_hex, name = line.split('  ', 1)
        check(digest((ROOT/name).read_bytes()) == hash_hex, f'package checksum differs: {name}')
    raw_cases = (ROOT / 'cases.json').read_bytes()
    check(digest(raw_cases) == FIXTURE_SHA, 'fixture fingerprint')
    public = read_events((ROOT / 'results/ledger.public.jsonl').read_bytes())
    if args.original:
        data = args.original.read_bytes()
        check(digest(data) == ORIGINAL_SHA, 'private ledger fingerprint')
        original = read_events(data)
        trimmed = [{k:v for k,v in row.items() if k not in ('request_id', 'response_id')}
                   for row in original]
        check(trimmed == public, 'public records differ beyond identifier removal')
        print('PASS: original SHA-256 and identifier-stripped records')
    reconstruct(public, json.loads(raw_cases))


if __name__ == '__main__':
    main()
