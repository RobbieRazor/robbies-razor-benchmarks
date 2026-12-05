"""Local revision-at-publication example. Run with Python 3.8+."""
import hashlib
import hmac
import json
import os
import platform
import random
import sqlite3
import statistics
import struct
import tempfile
import time
from contextlib import closing, contextmanager
from pathlib import Path

ORIGINAL = "Observer recorded the stream crossing on outing A."
CORRECTION = "Correction: the crossing was on outing B."
NOTE_ID = 1
CACHED = (2, "supported")
SCHEDULES = ("unchanged", "withdraw_before_check", "withdraw_after_check")
BLOCKS, CALLS, SEED = 21, 1000, 760


@contextmanager
def note_store():
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "notes.sqlite"
        with closing(sqlite3.connect(path, isolation_level=None)) as desk, \
                closing(sqlite3.connect(path, isolation_level=None)) as author:
            author.execute("PRAGMA journal_mode=WAL")
            author.execute("CREATE TABLE notes (id INTEGER PRIMARY KEY, rev INTEGER, body TEXT)")
            author.execute("CREATE TABLE publications (used_rev INTEGER, label TEXT, head_at_write INTEGER)")
            author.execute("INSERT INTO notes VALUES (?, 2, ?)", (NOTE_ID, ORIGINAL))
            yield desk, author


def withdraw(author):
    # One autocommitted instruction changes both the body and revision.
    author.execute("UPDATE notes SET rev=3, body=? WHERE id=?", (CORRECTION, NOTE_ID))


def reread(desk):
    rev, body = desk.execute("SELECT rev, body FROM notes WHERE id=?", (NOTE_ID,)).fetchone()
    return rev, "supported" if body == ORIGINAL else "unresolved"


def checked_decision(desk, secret):
    # The issuer and verifier run in one process. A fresh SELECT sees any prior commit.
    nonce = os.urandom(16)
    head, = desk.execute("SELECT rev FROM notes WHERE id=?", (NOTE_ID,)).fetchone()
    message = struct.pack(">QQQ16s", NOTE_ID, head, time.time_ns(), nonce)
    tag = hmac.digest(secret, message, hashlib.sha256)
    if not hmac.compare_digest(tag, hmac.digest(secret, message, hashlib.sha256)):
        return reread(desk)
    note_id, revision, issued, echoed = struct.unpack(">QQQ16s", message)
    if note_id != NOTE_ID or echoed != nonce or abs(time.time_ns() - issued) > 5_000_000_000:
        return reread(desk)
    return CACHED if revision == CACHED[0] else reread(desk)


def publish(desk, decision, conditional):
    # The third column records the actual head at the database write for independent scoring.
    sql = "INSERT INTO publications SELECT ?, ?, rev FROM notes WHERE id=?"
    params = (*decision, NOTE_ID)
    if conditional:
        sql += " AND rev=?"
        params += (decision[0],)
    return desk.execute(sql, params).rowcount


def publication_log(desk):
    return [list(row) for row in desk.execute("SELECT * FROM publications ORDER BY rowid")]


def run_cases():
    cases = []
    for schedule in SCHEDULES:
        for conditional in (False, True):
            with note_store() as (desk, author):
                secret = os.urandom(32)
                if schedule == "withdraw_before_check":
                    withdraw(author)
                decision = checked_decision(desk, secret)
                if schedule == "withdraw_after_check":
                    withdraw(author)
                inserted = publish(desk, decision, conditional)
                first = publication_log(desk)
                if not inserted:
                    # Exactly one fresh evaluation and one new conditional write.
                    publish(desk, reread(desk), conditional=True)
                cases.append(dict(schedule=schedule, conditional=conditional,
                                  decision=list(decision), first_write=first,
                                  final_log=publication_log(desk)))
    return cases


def summarize(blocks):
    return {
        "median_reread_ns": statistics.median(row["reread"] for row in blocks),
        "median_guard_ns": statistics.median(row["guard"] for row in blocks),
        "median_paired_guard_over_reread": statistics.median(
            row["guard"] / row["reread"] for row in blocks),
    }


def timings():
    with note_store() as (desk, _author):
        secret = os.urandom(32)
        methods = {"guard": lambda: checked_decision(desk, secret), "reread": lambda: reread(desk)}
        rng = random.Random(SEED)
        blocks = []
        for block in range(BLOCKS + 1):
            names = list(methods)
            rng.shuffle(names)
            samples = {}
            for name in names:
                method = methods[name]
                start = time.perf_counter_ns()
                for _ in range(CALLS):
                    answer = method()
                elapsed = time.perf_counter_ns() - start
                if answer != CACHED:
                    raise ValueError("Unchanged-note answer disagrees with the fixture")
                samples[name] = elapsed / CALLS
            if block:
                blocks.append(samples)
    return {"clock": "perf_counter_ns", "unit": "elapsed ns per decision",
            "seed": SEED, "calls_per_block": CALLS, "paired_blocks": blocks,
            "summary": summarize(blocks)}


if __name__ == "__main__":
    print(json.dumps({"version": "0.1.0", "environment": {
        "os": platform.system(), "architecture": platform.machine(),
        "python": platform.python_version(), "sqlite": sqlite3.sqlite_version},
        "publication": run_cases(), "unchanged_read_timing": timings()}, indent=2))
