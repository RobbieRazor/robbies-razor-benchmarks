"""Evidence-aware memoization for pure functions with explicit JSON dependencies.

Python 3.10+, standard library. The caller supplies current dependency values.
The cache, accounting, lock and circuit breaker belong to one decorated function.
"""
from collections import OrderedDict
from dataclasses import asdict, dataclass
from functools import wraps
import hashlib
import json
import math
import random
import threading
import time


def _validate(value):
    if type(value) in (str, int, bool) or value is None:
        return
    if type(value) is float and math.isfinite(value):
        return
    if type(value) is list:
        for item in value:
            _validate(item)
        return
    if type(value) is dict and all(type(k) is str for k in value):
        for item in value.values():
            _validate(item)
        return
    raise TypeError('Use JSON values with finite numbers and string object keys.')


def _encode(value):
    _validate(value)
    return json.dumps(value, sort_keys=True, ensure_ascii=True, allow_nan=False,
                      separators=(',', ':')).encode('ascii')


@dataclass
class _Entry:
    evidence_hash: str
    result: bytes
    direct_ns: int


@dataclass
class _Ledger:
    calls: int = 0
    hits: int = 0
    avoided_calls: int = 0
    executions: int = 0
    audits: int = 0
    mismatches: int = 0
    invalidations: int = 0
    evictions: int = 0
    errors: int = 0
    direct_ns: int = 0
    audit_ns: int = 0
    guard_eval_ns: int = 0
    estimated_gross_hit_ns: int = 0


class _Control:
    def __init__(self, function, version, keys, probability, capacity, minimum, seed, clock):
        self._function = function
        self._version = version
        self._keys = keys
        self._probability = probability
        self._capacity = capacity
        self._minimum = minimum
        self._random = random.Random(seed)
        self._clock = clock
        self._lock = threading.RLock()
        self._entries = OrderedDict()
        self._ledger = _Ledger()
        self._reason = None
        self._last_evidence_hash = None

    def reset(self, *, logic_version=None):
        """Start a fresh cache and cost window, optionally with a new logic version."""
        with self._lock:
            if logic_version is not None:
                if not isinstance(logic_version, str) or not logic_version:
                    raise ValueError('logic_version must be a nonempty string')
                self._version = logic_version
            self._entries.clear()
            self._ledger = _Ledger()
            self._reason = None
            self._last_evidence_hash = None

    def _net(self):
        ledger = self._ledger
        return ledger.estimated_gross_hit_ns - ledger.guard_eval_ns - ledger.audit_ns

    def info(self):
        """Return an independent snapshot. All durations are elapsed nanoseconds."""
        with self._lock:
            return dict(**asdict(self._ledger), estimated_net_ns=self._net(),
                        enabled=self._reason is None, disabled_reason=self._reason,
                        entries=len(self._entries), logic_version=self._version,
                        dependency_keys=self._keys, last_evidence_hash=self._last_evidence_hash)

    def _disable(self, why):
        self._reason = why
        self._entries.clear()

    def call(self, inputs, source_snapshot):
        # The function can consult only the declared values supplied in its second argument.
        start = self._clock()
        with self._lock:
            ledger = self._ledger
            self._last_evidence_hash = None
            ledger.calls += 1
            direct_elapsed = 0
            audit = False
            success = False
            try:
                snapshot = source_snapshot() if callable(source_snapshot) else source_snapshot
                deps = {key: snapshot[key] for key in self._keys}
                disabled = self._reason is not None
                if disabled:
                    _validate(inputs)
                    _validate(deps)
                else:
                    encoded_inputs = _encode(inputs)
                    input_key = hashlib.sha256(encoded_inputs).digest()
                    fingerprint = hashlib.sha256(input_key + _encode([self._version, deps])).hexdigest()
                    self._last_evidence_hash = fingerprint
                    entry = self._entries.get(input_key)
                    if entry is not None and entry.evidence_hash != fingerprint:
                        ledger.invalidations += 1
                        del self._entries[input_key]
                        entry = None
                    if entry is not None:
                        ledger.hits += 1
                        self._entries.move_to_end(input_key)
                        audit = self._random.random() < self._probability
                        if not audit:
                            result = json.loads(entry.result)
                            ledger.avoided_calls += 1
                            ledger.estimated_gross_hit_ns += entry.direct_ns
                            success = True
                            return result
                if audit:
                    ledger.audits += 1
                ledger.executions += 1
                begin = self._clock()
                try:
                    value = self._function(inputs, deps)
                finally:
                    direct_elapsed = max(0, self._clock() - begin)
                    if audit:
                        ledger.audit_ns += direct_elapsed
                    else:
                        ledger.direct_ns += direct_elapsed
                if disabled:
                    _validate(value)
                    success = True
                    return value
                payload = _encode(value)
                if audit:
                    # Actual sampled direct time is credited and debited once, so an audit
                    # contributes zero avoided function time before accounting for overhead.
                    ledger.estimated_gross_hit_ns += direct_elapsed
                    if entry.result != payload:
                        ledger.mismatches += 1
                        self._disable('audit_mismatch')
                    else:
                        entry.direct_ns = direct_elapsed
                else:
                    self._entries[input_key] = _Entry(fingerprint, payload, direct_elapsed)
                    if len(self._entries) > self._capacity:
                        self._entries.popitem(last=False)
                        ledger.evictions += 1
                success = True
                return value
            except Exception:
                ledger.errors += 1
                if audit:
                    self._disable('audit_error')
                raise
            finally:
                elapsed = max(0, self._clock() - start - direct_elapsed)
                ledger.guard_eval_ns += elapsed
                if success and self._reason is None and ledger.calls >= self._minimum and self._net() <= 0:
                    self._disable('estimated_nonpositive_savings')


def razor_guard(*, logic_version, dependency_keys, audit_rate=0.05, max_entries=256,
                min_calls=64, seed=None, clock=time.perf_counter_ns):
    """Wrap f(inputs, dependencies). Call it with an authoritative source snapshot.

    The economic breaker latches until f.guard.reset(). The breaker's time estimate
    includes time inside a supplied zero-argument snapshot reader. If the caller
    supplies a preloaded mapping, its acquisition is outside the timer. Inputs and snapshots
    must be stable during each call, and f must have no side effects.
    """
    if not isinstance(logic_version, str) or not logic_version:
        raise ValueError('logic_version must be a nonempty string')
    if isinstance(dependency_keys, str):
        raise TypeError('supply a sequence of dependency keys')
    keys = tuple(dependency_keys)
    if not all(type(k) is str and k for k in keys) or len(set(keys)) != len(keys):
        raise ValueError('dependency keys must be unique nonempty strings')
    if not isinstance(audit_rate, (float, int)) or not 0 <= audit_rate <= 1:
        raise ValueError('audit_rate must be between 0 and 1')
    if type(min_calls) is not int or min_calls < 1 or type(max_entries) is not int or max_entries < 1:
        raise ValueError('min_calls and max_entries must be positive integers')

    def decorate(function):
        control = _Control(function, logic_version, keys, audit_rate, max_entries, min_calls, seed, clock)
        @wraps(function)
        def wrapped(inputs, source_snapshot):
            return control.call(inputs, source_snapshot)
        wrapped.guard = control
        return wrapped
    return decorate
