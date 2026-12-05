"""Eight synthetic, paired retail decisions. Run without arguments for an offline check."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import getpass
import hashlib
import json
import os
from pathlib import Path
from time import perf_counter_ns, process_time_ns
from urllib import error, request

ROOT = Path(__file__).resolve().parent
CASE_SHA = 'f9292cc553e4eb040da3a16143c6f647822e4d90d8b448324e45d67ed0f92cc6'
MODEL = 'gpt-6-luna'
ENDPOINT = 'https://api.openai.com/v1/responses'
AUDIT_ID = 'proof_waiver:1'
MAX_INPUT = 512
MAX_OUTPUT = 32
MAX_GENERATIONS = 16
# Units are one billionth of a US dollar per token (standard, global pricing).
INPUT_RATE, CACHED_RATE, WRITE_RATE, OUTPUT_RATE = 100, 10, 125, 500
RESERVE_PER_CALL = MAX_INPUT * max(INPUT_RATE, CACHED_RATE, WRITE_RATE) + MAX_OUTPUT * OUTPUT_RATE
RUN_RESERVE = MAX_GENERATIONS * RESERVE_PER_CALL
LEDGER = ROOT / 'live-run.jsonl'
LABELS = {'approve', 'ask_proof', 'ask_date'}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def dollars(nanodollars):
    return f"${nanodollars / 1_000_000_000:.8f}"


def load_cases():
    b = (ROOT / 'cases.json').read_bytes()
    require(hashlib.sha256(b).hexdigest() == CASE_SHA, 'fixture fingerprint changed')
    rows = json.loads(b)
    require(len(rows) == 8 and len({c['id'] for c in rows}) == 8, 'expected eight unique cases')
    return rows


def prompt(c):
    a, b = c['new_requires_receipt']
    return (
        'You review a synthetic retail return. Return exactly one label: approve, ask_proof, or ask_date. '
        'All items here can be returned within 30 days inclusive. A required missing receipt gives ask_proof; '
        'otherwise the return is approved. Apply the receipt rule for the purchase cohort. If the cohort is '
        'unknown, evaluate earlier and later independently. If their answers differ, return ask_date. '
        f'Current receipt rule: earlier cohort {"required" if a else "waived"}, '
        f'later cohort {"required" if b else "waived"}. '
        f'Customer: cohort {c["cohort"]}, age {c["days"]} days, '
        f'receipt {"present" if c["receipt"] else "absent"}, channel {c["channel"]}.'
    )


def affected(c):
    if c['receipt']:
        return False
    cohorts = (0, 1) if c['cohort'] == 'unknown' else (int(c['cohort'] == 'later'),)
    return any(c['old_requires_receipt'][g] != c['new_requires_receipt'][g] for g in cohorts)


def compare(rows, classify):
    # Both arms start with the same saved replies and current bulletin. Grade after all decisions.
    answers = {'direct': {}, 'guarded': {}}
    calls = {'direct': 0, 'guarded': 0}
    held = []
    audit_failed = False
    guard_ns = 0
    for i, c in enumerate(rows):
        start = process_time_ns()
        reread = affected(c)
        audit = not reread and c['id'] == AUDIT_ID
        guard_ns += process_time_ns() - start
        for arm in (('direct', 'guarded') if i % 2 == 0 else ('guarded', 'direct')):
            if arm == 'direct' or reread or audit:
                label = classify(arm, c)
                calls[arm] += 1
            else:
                label = c['saved']
                held.append(c)
            answers[arm][c['id']] = label
            if arm == 'guarded' and audit and label != c['saved']:
                audit_failed = True
    if audit_failed:
        for c in held:
            answers['guarded'][c['id']] = classify('guarded', c)
            calls['guarded'] += 1
    errors = {arm: [c['id'] for c in rows if v[c['id']] != c['expected']]
              for arm, v in answers.items()}
    return dict(answers=answers, calls=calls, errors=errors, audit_mismatch=audit_failed,
                reused_without_recheck=0 if audit_failed else len(held),
                guard_selection_cpu_ns=guard_ns)


def offline(rows):
    # Test the comparator using a fixture oracle; the paid model never receives these labels.
    outcome = compare(rows, lambda arm, c: c['expected'])
    require(outcome['calls'] == {'direct': 8, 'guarded': 5}, 'unexpected normal call plan')
    require(not any(outcome['errors'].values()) and outcome['reused_without_recheck'] == 3,
            'oracle dry run failed')
    altered = [dict(c, saved='ask_proof') if c['id'] == AUDIT_ID else c for c in rows]
    reopened = compare(altered, lambda arm, c: c['expected'])
    require(reopened['audit_mismatch'] and reopened['calls']['guarded'] == 8
            and not any(reopened['errors'].values()), 'queue repair failed')
    bad = compare(rows, lambda arm, c: 'unrecognized' if c['id'] == AUDIT_ID else c['expected'])
    require(AUDIT_ID in bad['errors']['direct'] and AUDIT_ID in bad['errors']['guarded'],
            'unexpected label should count as wrong')
    print('PASS: 8 cases verified | direct 8 | guarded 5 with a clean audit | API calls 0 | cost $0.00')


def post(url, key, body):
    req = request.Request(url, data=json.dumps(body).encode(), method='POST',
                          headers={'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'})
    try:
        with request.urlopen(req, timeout=75) as response:
            return json.load(response), response.headers.get('x-request-id')
    except error.HTTPError as e:
        raise RuntimeError(f'OpenAI returned HTTP {e.code}; request ID {e.headers.get("x-request-id")}.') from None


def price(usage):
    n = usage['input_tokens']
    o = usage['output_tokens']
    details = usage.get('input_tokens_details') or {}
    read = details.get('cached_tokens', 0)
    write = details.get('cache_write_tokens', 0)
    require(all(type(x) is int and x >= 0 for x in (n, o, read, write)) and read+write <= n,
            'unrecognized token usage; inspect recorded response')
    return (n-read-write)*INPUT_RATE + read*CACHED_RATE + write*WRITE_RATE + o*OUTPUT_RATE


def record(stream, event):
    stream.write(json.dumps(event, ensure_ascii=True) + '\n')
    stream.flush()
    os.fsync(stream.fileno())


def live(rows):
    require(not LEDGER.exists(), 'live-run.jsonl already exists; inspect that run first')
    print(f'Model {MODEL}. Eight input-count requests, then at most {MAX_GENERATIONS} generations.')
    print(f'Standard model-token spend limit {dollars(RUN_RESERVE)} at the bundled rates; '
          f'maximum {MAX_INPUT} input and {MAX_OUTPUT} output tokens per generation.')
    print('Totals cover model generations. Project billing is authoritative for charges, taxes and credits.')
    if input('To run on your OpenAI project, type RUN: ').strip() != 'RUN':
        print('Cancelled before any API call.')
        return
    key = os.environ.get('OPENAI_API_KEY') or getpass.getpass('OpenAI API key (hidden): ').strip()
    require(bool(key), 'an OpenAI API key is required')
    with LEDGER.open('x', encoding='utf-8') as stream:
        record(stream, dict(event='start', utc=datetime.now(timezone.utc).isoformat(), model=MODEL, fixture_sha=CASE_SHA,
                            spend_limit_usd=dollars(RUN_RESERVE), prices_nano_usd_per_token=
                            dict(input=INPUT_RATE, cached=CACHED_RATE, cache_write=WRITE_RATE, output=OUTPUT_RATE)))
        cpu_start = process_time_ns()
        for c in rows:
            inputs = dict(input=prompt(c), model=MODEL, reasoning={'effort':'none'})
            reply, rid = post(ENDPOINT + '/input_tokens', key, inputs)
            count = reply['input_tokens']
            record(stream, dict(event='input_count', case=c['id'], input_tokens=count, request_id=rid))
            require(type(count) is int and 0 < count <= MAX_INPUT, 'input exceeds pilot budget')
        count_phase_cpu_ns = process_time_ns() - cpu_start
        totals = {'direct': 0, 'guarded': 0}
        tokens = {'direct': Counter(), 'guarded': Counter()}
        generations = 0
        returned_models = set()

        def classify(arm, c):
            nonlocal generations
            require(generations < MAX_GENERATIONS and sum(totals.values()) + RESERVE_PER_CALL <= RUN_RESERVE,
                    'generation budget exhausted')
            generations += 1
            record(stream, dict(event='attempt', generation=generations, arm=arm, case=c['id']))
            start = perf_counter_ns()
            out, rid = post(ENDPOINT, key, dict(model=MODEL, input=prompt(c), reasoning={'effort':'none'},
                                                store=False, service_tier='default', max_output_tokens=MAX_OUTPUT))
            elapsed = perf_counter_ns() - start
            # Retain usage even for an invalid label, incomplete response or unexpected service tier.
            usage = out.get('usage')
            parts = [p.get('text', '') for item in out.get('output', []) if item.get('type') == 'message'
                     for p in item.get('content', []) if p.get('type') == 'output_text']
            label = ''.join(parts).strip()
            record(stream, dict(event='response', arm=arm, case=c['id'], response_id=out.get('id'),
                                request_id=rid, status=out.get('status'), model=out.get('model'), usage=usage,
                                service_tier=out.get('service_tier'), elapsed_ns=elapsed, output=label))
            require(out.get('service_tier') in ('default','standard'), 'unexpected service tier; inspect ledger')
            returned_models.add(out['model'])
            require(len(returned_models) == 1, 'model version changed between calls')
            amount = price(usage)
            require(usage['input_tokens'] <= MAX_INPUT and usage['output_tokens'] <= MAX_OUTPUT
                    and amount <= RESERVE_PER_CALL, 'reported usage exceeded reservation; inspect ledger')
            totals[arm] += amount
            tokens[arm].update(input=usage['input_tokens'], output=usage['output_tokens'])
            return label if out.get('status') == 'completed' and label in LABELS else '<invalid>'

        outcome = compare(rows, classify)
        quality = not any(outcome['errors'].values())
        summary = dict(event='summary', utc=datetime.now(timezone.utc).isoformat(), **outcome,
                       usage_tokens=tokens, count_phase_cpu_ns=count_phase_cpu_ns,
                       both_exact=quality, standard_generation_usd={k:dollars(v) for k,v in totals.items()},
                       direct_minus_guarded_usd=dollars(totals['direct']-totals['guarded']),
                       cheaper_and_both_exact=quality and totals['direct'] > totals['guarded'])
        record(stream, summary)
        print(json.dumps({k:v for k,v in summary.items() if k!='answers'}, indent=2))
        print('Saved live-run.jsonl. Match this project and time window in the OpenAI Usage dashboard.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', nargs='?', choices=('check','live'), default='check')
    args = parser.parse_args()
    try:
        cases = load_cases()
        if args.mode == 'check':
            offline(cases)
        else:
            live(cases)
    except (OSError, RuntimeError, ValueError, KeyError, TypeError, EOFError) as exc:
        raise SystemExit(str(exc))
