# SPDX-FileCopyrightText: 2026 理想物理学习机研究项目
# SPDX-License-Identifier: LicenseRef-MITNC-1.0

"""Round 96. Exact robust learning from successful or failed finished products.

No sampling. Rows correspond to the four initial settings, columns to the
number of remaining bypass permissions (zero or one). Costs are ticks.
"""
import json
from fractions import Fraction
from functools import lru_cache
from pathlib import Path

if not __debug__:
    raise RuntimeError("Please keep assertions enabled")

M = 4
MODES = {"N": 3, "R": 4, "C": 6, "L": 7}
EMPTY = ((0, 0),) * M


def dominates(left, right):
    # Sufficient test in the current simultaneous labelling, intentionally
    # conservative if additional permutations would also prove dominance.
    return all(a >= x and b >= y for (a, b), (x, y) in zip(left, right))


def solve(t, q, i):
    return frontier(t, min(q, t // 4), min(i, t // 6))


@lru_cache(None)
def frontier(t, q, i):
    candidates = {}
    for mode, cost in MODES.items():
        read = mode in "RL"
        close = mode in "CL"
        if t < cost or q < read or i < close:
            continue
        rem = t - cost
        # Only a failed or unread stroke can require more search. A read win
        # reveals the setting; repeating the winning group normally is optimal.
        win = 1 + rem // 3, 1 + max(0, rem // 3 - 1)
        for old, path in solve(rem, q - read, i - close).items():
            for j, (x, y) in enumerate(old):
                if j and old[j - 1] == old[j]:
                    continue
                if mode == "N":
                    new = (x + 1, min(y + 1, x))
                elif mode == "R":
                    new = (win[0], min(win[1], x))
                elif mode == "C":
                    new = (x + 1, y + 1)
                else:
                    new = win
                rows = old[:j] + (new,) + old[j + 1:]
                order = sorted(range(M), key=rows.__getitem__)
                key = tuple(rows[a] for a in order)
                if key not in candidates:
                    candidates[key] = tuple((k, order.index(a))
                                            for k, a in ((mode, j),) + path)
    if not candidates:
        return {EMPTY: ()}
    keep = {}
    for key in sorted(candidates, key=lambda r: sum(x+y for x, y in r),
                      reverse=True):
        if not any(dominates(w, key) for w in keep):
            keep[key] = candidates[key]
    return keep


def direct(t, path, theta, slip):
    """Independent physical path simulator. slip is a stroke index or -1."""
    steps = wins = reads = closed = 0
    locked = None
    while t >= 3:
        if locked is not None:
            mode, port = "N", locked
        else:
            mode, port = path[steps]
        success = port == theta and (mode in "CL" or steps != slip)
        wins += success
        reads += mode in "RL"
        closed += mode in "CL"
        if success and mode in "RL":
            locked = port
        t -= MODES[mode]
        assert t >= 0
        steps += 1
    return wins, steps, reads, closed, t


def verify(t, q, i, path):
    rows = []
    for theta in range(M):
        trials = []
        # One allowed slip anywhere in the batch. A slip scheduled on
        # a protected stroke has the same result as never using the bypass.
        for slip in range(-1, t//3):
            w, n, r, c, idle = direct(t, path, theta, slip)
            assert r <= q and c <= i
            assert 3*n + r + 3*c + idle == t
            heat = 4 + 5*n + 2*r + 6*c + 2*idle
            assert heat + n == 2*(t+2)
            trials.append(w)
        rows.append((trials[0], min(trials)))
    return tuple(rows)


def summary(t, q, i, objective="average"):
    rows = solve(t, q, i)

    def order(row):
        w = [b for _, b in row]
        costs = [-sum(m in z for m, a in rows[row]) for z in ("RL", "CL")]
        return ((sum(w), min(w)) if objective == "average" else
                (min(w), sum(w))) + tuple(costs)

    best = max(rows, key=order)
    path = rows[best]
    assert verify(t, q, i, path) == best
    vals = [b for _, b in best]
    return dict(guarantee_sum=sum(vals),
                mean=str(Fraction(sum(vals), M)),
                floor=min(vals),
                per_setting=vals,
                all_misses=[f"{m}{a}" for m, a in path],
                kept=len(rows))


def enumerate_short(t):
    # No dominance or label symmetry here. Directly walk every unsuccessful
    # prefix, exhaust legal bypass placements and score each resulting plan.
    best_sum, best_floor, count = -1, -1, 0

    def extend(rem, path):
        nonlocal best_sum, best_floor, count
        if rem < 3:
            v = [b for _, b in verify(t, t, t, path)]
            best_sum = max(best_sum, sum(v))
            best_floor = max(best_floor, min(v))
            count += 1
            return
        for m, cost in MODES.items():
            if cost <= rem:
                for a in range(M):
                    extend(rem - cost, path + ((m, a),))

    extend(t, ())
    assert best_sum == summary(t, t, t)["guarantee_sum"]
    assert best_floor == summary(t, t, t, "floor")["floor"]
    return count


def main():
    cases = {}
    for t in range(32):
        cases[t] = {}
        for name, q, i in (("no_read", 0, t), ("read", t, 0), ("all", t, t)):
            a = summary(t, q, i)
            f = summary(t, q, i, "floor")
            cases[t][name] = dict(average=a, strict=f)
            if not q:
                assert a["guarantee_sum"] == max(0, t // 3 - 1)
                assert f["floor"] == max(0, t // 12 - 1)
    thresholds = [
        next(t for t in cases if cases[t][x]["average"]["guarantee_sum"]
             > cases[t][y]["average"]["guarantee_sum"])
        for x, y in (("read", "no_read"), ("all", "read"))]
    assert thresholds == [14, 16]
    assert [cases[31][x]["average"]["guarantee_sum"]
            for x in cases[31]] == [9, 18, 19]
    assert [cases[31][x]["strict"]["floor"] for x in cases[31]] == [1, 1, 2]
    caps = [[summary(31, q, i)["guarantee_sum"] for i in (0, 1, 2, 5)]
            for q in (0, 1, 2, 3, 4, 7)]
    assert caps[3][-1] < 19 and caps[-1][1] < 19 and caps[4][2] == 19
    checks = {t: enumerate_short(t) for t in range(15)}
    direct_checks = 0
    for t in range(32):
        for row, path in solve(t, t, t).items():
            assert verify(t, t, t, path) == row
            direct_checks += 1
    sample = tuple((k[0], int(k[1])) for k in ("L3","R2","R2","L1","N0","N0","N0"))
    assert verify(31, 4, 2, sample) == ((3, 2), (4, 3), (7, 6), (9, 8))
    result = dict(ticks_excluding_start_reset=True, costs=MODES,
                  first_strict_ticks=thresholds, cases=cases,
                  T31_feedback_caps=[0, 1, 2, 3, 4, 7],
                  T31_closure_caps=[0, 1, 2, 5], T31_guarantee_sums=caps,
                  enumerated_short=checks, independent_front_checks=direct_checks)
    Path(__file__).with_suffix(".json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print("thresholds", thresholds, "short", sum(checks.values()), "checks", direct_checks)
    print(caps, cases[31])


if __name__ == "__main__":
    main()
