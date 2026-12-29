"""Every test of the tool, in parallel.

    python3 tests/test_spry.py                     # every test file in tests/, test_site.py aside
    python3 tests/test_spry.py Falsify Pace.test_x # only these classes or tests
    python3 tests/test_spry.py --part 2/4          # the second of four shares, for four machines at once

Each test file runs alone too (`python3 tests/test_falsify.py`). The tests go out in batches of a few,
each batch its own process, as many at once as the machine has cores; a test that measures time (`TIMED`)
runs alone after the rest, with nothing beside it to slow it.
"""
import concurrent.futures
import os
import re
import subprocess
import sys
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SKIP = {"test_spry.py", "test_site.py"}
BATCH = 6
SLOW = {"Build"}   # whole builds, each long: a batch of its own, and started first
# Tests that wait for a lock with a deadline: under a full machine they time out for the load, not the code.
TIMED = ["test_falsify.Falsify.test_a_gate_waits_for_the_lock_and_says_who_holds_it",
         "test_falsify.Falsify.test_a_gate_of_unknown_time_waits_for_the_first_slot_and_a_short_one_goes_on"]
POOL = "SPRY_TESTS_POOL"   # set in the pooled runs; a TIMED test skips itself there


def tests(names) -> list:
    """(module, class, test) of every test asked for."""
    sys.path.insert(0, HERE)
    found = []
    for file in sorted(f for f in os.listdir(HERE) if f.startswith("test_") and f.endswith(".py") and f not in SKIP):
        module = file[:-3]
        suite = unittest.defaultTestLoader.loadTestsFromName(module)
        stack = [suite]
        while stack:
            for t in stack.pop():
                if isinstance(t, unittest.TestSuite):
                    stack.append(t)
                else:
                    found.append((module, type(t).__name__, t._testMethodName))
    if names:
        found = [t for t in found if any(n in (t[1], f"{t[1]}.{t[2]}", t[0]) for n in names)]
    return found


def batches(found) -> list:
    """Lists of test IDs, the largest classes first so the longest work starts first."""
    by_class = {}
    for module, cls, name in found:
        by_class.setdefault((module, cls), []).append(f"{module}.{cls}.{name}")
    out = []
    for (_module, cls), ids in sorted(by_class.items(), key=lambda kv: (kv[0][1] in SLOW, len(kv[1])), reverse=True):
        size = 1 if cls in SLOW else BATCH
        out += [ids[i:i + size] for i in range(0, len(ids), size)]
    return out


def share(work, part) -> list:
    """The batches of one part, `2/4`: dealt out in turn, so every part gets its share of the long ones."""
    if not part:
        return work
    m = re.fullmatch(r"(\d+)/(\d+)", part)
    if not m or not 1 <= int(m[1]) <= int(m[2]):
        raise SystemExit(f"--part {part}: write it as 2/4, the second of four")
    return work[int(m[1]) - 1::int(m[2])]


def run(ids, pool=True):
    env = {**os.environ, POOL: "1"} if pool else {k: v for k, v in os.environ.items() if k != POOL}
    done = subprocess.run([sys.executable, "-m", "unittest", *ids], cwd=HERE, env=env, capture_output=True, text=True)
    ran = re.search(r"^Ran (\d+) tests?", done.stderr, re.M)
    return done.returncode, int(ran.group(1)) if ran else 0, done.stderr


def main(names) -> int:
    started = time.time()
    part = ""
    if names and names[0] == "--part":
        part, names = (names[1] if len(names) > 1 else "?"), names[2:]
    found = tests(names)
    if not found:
        print(f"no test named {' '.join(names)}")
        return 1
    work = share(batches(found), part)
    ids = {t for batch in work for t in batch}
    timed = [t for t in TIMED if t in ids]
    failed, count = [], 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=os.cpu_count() or 4) as pool:
        for code, ran, out in pool.map(run, work):
            count += ran
            if code != 0:
                failed.append(out)
    for t in timed:  # after the pool, alone
        code, _ran, out = run([t], pool=False)  # counted once already, skipped in the pool
        if code != 0:
            failed.append(out)
    for out in failed:
        print(out.rstrip() + "\n", file=sys.stderr)
    print(f"Ran {count} tests in {time.time() - started:.1f}s, {len(work)} batches in parallel"
          + (f", {len(timed)} timed alone" if timed else "") + (f", part {part}" if part else ""))
    print("FAILED" if failed else "OK")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
