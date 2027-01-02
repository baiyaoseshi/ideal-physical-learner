"""Round 110. Python >= 3.10, standard library only.

Run python -B r110.py [--out DIR | --check DIR]. No files are written by
default. All arithmetic used for the cost comparisons is integer arithmetic.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
from itertools import combinations
from pathlib import Path

AREA = 80
W = 51
H, K = 2, 4
BUDGET = 1_000_000
CYCLES = 16
EDGES = (0, 0, 1, 0, 2, 0, 3, 1, 1, 2, 1, 3, 2, 2, 3, 3)
PERM = ((0, 1, 2, 3), (2, 0, 1, 3), (1, 2, 0, 3), (0, 2, 1, 3))
Block = tuple[str, int]  # type, mask of wires
Layout = tuple[Block, ...]
Pair = tuple[int, int]


def check(flag, message="check failed"):
    if not flag:
        raise AssertionError(message)


def plus(*args: Pair) -> Pair:
    return sum(t for t, e in args), sum(e for t, e in args)


def times(n: int, cost: Pair) -> Pair:
    return n * cost[0], n * cost[1]


def deadline(pair: Pair) -> int:
    return max(pair[0], (20 * pair[1] + 22) // 23)


def wires(mask):
    return [i for i in range(8) if (mask >> i) & 1]


@lru_cache(None)
def partitions(mask=255):
    if mask == 0:
        return ((),)
    ans = []
    i, *rest = wires(mask)
    for b, kinds in ((1, ("P", "W")), (2, ("F",)), (4, ("F",)), (8, ("F",))):
        for subset in combinations(rest, b-1):
            m = (1 << i) + sum(1 << j for j in subset)
            for tail in partitions(mask ^ m):
                for z in kinds:
                    ans.append(((z, m),) + tail)
    return tuple(ans)


def label(layout):
    return " ".join(f"{z}{m.bit_count() if z=='F' else ''}[{m:02x}]" for z, m in layout)


def signature(layout, h):
    private = (1 << h)-1
    # Counts suffice for joint changes, and for a full balanced private cycle.
    return tuple(sorted((z, m.bit_count(), (m & private).bit_count()) for z, m in layout))


@lru_cache(None)
def classes(h):
    grouped = {}
    for lay in partitions():
        sig = signature(lay, h)
        if sig not in grouped:
            grouped[sig] = [lay, 0]
        grouped[sig][1] += 1
    return tuple((sig, *vals) for sig, vals in grouped.items())


def write(z, b, w=W):
    if z == "P":
        return 1, 1
    if z == "W":
        return w, w
    q = 1 << b
    return 5*(q-1) + w*(q//2), 6*(q-1) + w*(q//2)


@dataclass(frozen=True)
class Board:
    layout: Layout
    mult: int
    area: int
    infer: Pair
    local: Pair  # all h private coefficients change in one context
    cold: Pair   # zero to all ones, no old-state reads
    global_change: Pair  # all s+Kh independent coefficients change
    fixed: Pair  # local identification, readback and routing, before commits
    sig: tuple

    def info(self):
        return dict(layout=label(self.layout), area=self.area, infer=self.infer,
                    update=self.local, cold=self.cold, refresh=self.global_change,
                    copies=self.mult)


def board(sig, lay, mult, h, k, w=W):
    depth = (k-1).bit_length()
    area = 10 * any(z == "P" for z, _, _ in sig) + depth + k-1
    t = 2 + 2*depth + 4*(len(sig)-1)
    e = t + len(sig)-1
    read_local = read_all = 0
    commit_local = commit_all = (0, 0)
    for z, b, v in sig:
        banks = k if v else 1
        cell = {"P": 1, "W": 2, "F": 2*(1 << b)+b}[z]
        area += banks * cell + (banks-1)
        mux = depth if v else 0
        dt = {"P": 5, "W": 0, "F": b+1}[z] + mux
        t += dt
        e += dt
        # Read the old coefficient from the execution representation.
        read = (b+1 if z == "F" else 1) + mux
        read_local += v * read
        read_all += (b-v + k*v)*read
        cost = write(z, b, w)
        if v:
            commit_local = plus(commit_local, cost)
        commit_all = plus(commit_all, times(banks, cost))
    free_bits = 8-h+k*h
    fixed = plus(times(h, (8, 9)), times(2*depth+read_local, (1, 1)))
    cold = plus(times(free_bits, (8, 9)), times(2*k*depth, (1, 1)), commit_all)
    return Board(lay, mult, area, (t, e), plus(fixed, commit_local), cold,
                 plus(cold, (read_all, read_all)), fixed, sig)


@lru_cache(None)
def catalogue(h, k, w=W, a=AREA):
    return tuple(d for row in classes(h) if (d := board(*row, h, k, w)).area <= a)


def best(pool, key):
    return min(pool, key=lambda d: (key(d), d.area, d.cold, label(d.layout)))


def extrema(h, k, a=AREA, w=W):
    ds = catalogue(h, k, w, a)
    if not ds:
        return None
    # For ties in deadline, minimize the other deadline, then area.
    fast = best(ds, lambda d: (deadline(d.infer), deadline(d.local)))
    plastic = best(ds, lambda d: (deadline(d.local), deadline(d.infer)))
    return dict(h=h, K=k, A=a, w=w, count=sum(d.mult for d in ds),
                classes=len(ds), fastest=fast.info(), fastest_at_min_update=plastic.info(),
                joint=deadline(fast.infer) == deadline(plastic.infer))


def pareto(ds):
    pairs = sorted(set((deadline(d.local), deadline(d.infer)) for d in ds))
    ans = []
    record = 10**9
    for u, i in pairs:
        if i < record:
            ties = [d for d in ds if (deadline(d.local), deadline(d.infer)) == (u, i)]
            ans.append(dict(U=u, I=i, count=sum(d.mult for d in ties),
                            example=best(ties, lambda d: 0).info()))
            record = i
    return ans


def changed(d, delta, w=W):
    return plus(d.fixed, *(write(z, m.bit_count(), w)
                            for z, m in d.layout if m & delta))


def trace():
    """All 16 ordered transitions once per tag. The cold initial value is 3."""
    prev = [3]*K
    events = []
    for v in EDGES:
        for j, p in enumerate(PERM):
            nxt = p[v]
            events.append((j, nxt, prev[j] ^ nxt))
            prev[j] = nxt
    check(prev == [3]*K)
    for j in range(K):
        check(len({(v ^ delta, v) for c, v, delta in events if c == j}) == 16)
    return events


def cycle_costs(d):
    costs = [changed(d, delta) for delta in range(4)]
    return [costs[delta] for j, v, delta in trace()]


def whole_cycles(d, r, cap=BUDGET):
    # One-time cold start, no other warm-up. End only after a balanced cycle.
    cycle = plus(*cycle_costs(d), times(64*r, d.infer))
    n = max(0, min((cap-d.cold[0])//cycle[0], (23*cap//20-d.cold[1])//cycle[1]))
    check(deadline(plus(d.cold, times(n+1, cycle))) > cap)
    if n:
        check(deadline(plus(d.cold, times(n, cycle))) <= cap)
    return dict(cycles=n, queries=64*r*n, cost_per_cycle=cycle,
                total=plus(d.cold, times(n, cycle)))


def cost(d, r, mode, n=0):
    if mode == "local":
        return plus(d.local, times(r, d.infer))
    if mode == "balanced":
        return plus(d.cold, times(CYCLES, plus(*cycle_costs(d), times(64*r, d.infer))))
    if mode == "drift":
        # n private events and one simultaneous refresh, R queries after each.
        return plus(d.global_change, times(n, d.local), times((1+n)*r, d.infer))
    raise ValueError(mode)


def intervals(ds, mode, end=100):
    results = []
    # Group by slope and intercept exactly, retaining all ties.
    intercept = {d: cost(d, 0, mode) for d in ds}
    unit = 1 if mode == "local" else 64*CYCLES
    for r in range(1, end+1):
        vals = [(deadline(plus(intercept[d], times(unit*r, d.infer))), d) for d in ds]
        lo = min(v for v, _ in vals)
        winners = [d for v, d in vals if v == lo]
        front = sorted({(d.local, d.infer) for d in winners})
        if results and front == results[-1]["prices"]:
            results[-1]["last"] = r
        else:
            results.append(dict(first=r, last=r, prices=front,
                                example=best(winners, lambda d: 0).info()))
    return results


# Independent, bit-parallel functional checker. No target is exposed to the
# simulated chip except for the prescribed queries. truth() is the external
# verifier's truth table, not a storage resource or a source of feedback.
def parity(n):
    return n.bit_count() & 1


@lru_cache(None)
def truth(mask):
    return sum(parity(x & mask) << x for x in range(256))


def project(x, m):
    return sum(((x >> i) & 1) << j for j, i in enumerate(wires(m)))


@lru_cache(None)
def block_truth(z, m, state):
    if z != "F":
        return truth(m) if state else 0
    return sum(((state >> project(x, m)) & 1) << x for x in range(256))


def apply(z, m, state, delta):
    """Commit by literal Gray scan. Return new physical bits and metered work."""
    if not delta & m:
        return state, (0, 0)
    if z != "F":
        price = 1 if z == "P" else W
        return state ^ 1, (price, price)
    prev = flag = ticks = energy = 0
    diff = project(delta, m)
    before = state
    for i in range(1, 1 << m.bit_count()):
        g = i ^ (i >> 1)
        flag ^= int(bool((prev ^ g) & diff))
        ticks += 5
        energy += 6
        if flag:
            state ^= 1 << g
            ticks += W
            energy += W
        prev = g
    check((state ^ before).bit_count() == 1 << (m.bit_count()-1))
    return state, (ticks, energy)


def simulate(d, repeats):
    # Main workload only. Private bits at input addresses 0,1.
    private = (1 << H) - 1
    dep = (K-1).bit_length()
    target = [255]*K
    banks = [[0]*(K if m & private else 1) for z, m in d.layout]
    cold = (2*K*dep,)*2
    shared_obs = sum(parity(target[0] & (1 << i)) << i for i in range(H, 8))
    cold = plus(cold, times(8-H, (8, 9)))
    for c in range(K):
        probe = sum(parity(target[c] & (1 << i)) << i for i in range(H))
        cold = plus(cold, times(H, (8, 9)))
        for (z, m), mem in zip(d.layout, banks):
            if not m & private and c:
                continue
            j = c if m & private else 0
            mem[j], fee = apply(z, m, 0, shared_obs | probe)
            cold = plus(cold, fee)
    check(cold == d.cold, "cold costs")

    def verify():
        for j in range(K):
            actual = 0
            for (z, m), mem in zip(d.layout, banks):
                actual ^= block_truth(z, m, mem[j if m & private else 0])
            check(actual == truth(target[j]), "wrong function or interference")

    verify()
    first = [row[:] for row in banks]
    actual_updates = (0, 0)
    for _ in range(repeats):
        for c, v, expected_delta in trace():
            target[c] = (target[c] & ~private) | v
            # Observe only the h unit inputs and read back the addressed cells.
            delta = 0
            bill = (2*dep,)*2
            for i in range(H):
                x = 1 << i
                obs = parity(target[c] & x)
                for (z, m), mem in zip(d.layout, banks):
                    if x & m:
                        if z == "F":
                            old = (mem[c] >> project(x, m)) & 1
                            read = m.bit_count()+1+dep
                        else:
                            old = mem[c]
                            read = 1+dep
                        delta |= (obs ^ old) << i
                        bill = plus(bill, (8+read, 9+read))
                        break
            for (z, m), mem in zip(d.layout, banks):
                if m & private:
                    mem[c], fee = apply(z, m, mem[c], delta)
                    bill = plus(bill, fee)
            check(delta == expected_delta and bill == changed(d, delta), "update costs")
            actual_updates = plus(actual_updates, bill)
            verify()
        check(first == banks, "cycle failed to restore the initial banks")
    check(actual_updates == times(repeats, plus(*cycle_costs(d))))
    return dict(events=repeats*64, correct_updated=256*repeats*64,
                correct_other=256*(K-1)*repeats*64, errors=0, training=actual_updates)


def main_boards(ds):
    def get(pat):
        matches = [d for d in ds if Counter(d.sig) == Counter(pat)]
        check(len(matches) == 1, pat)
        return matches[0]
    core = [("F", 4, 0), ("F", 2, 0)]
    pp, ww = ("P", 1, 1), ("W", 1, 1)
    return {"P": get([pp]*2+[("P", 1, 0)]*6),
            "W": get([ww]*2+[("W", 1, 0)]*6),
            "F": get([("F", 2, 2)]+[("F", 2, 0)]*3),
            "core_PP": get(core+[pp, pp]),
            "core_WP": get(core+[pp, ww]),
            "core_WW": get(core+[ww, ww])}


def direct_checks(ds):
    # Direct address-level enumeration, independent of symmetry multiplicities.
    direct = Counter()
    for lay in partitions():
        area = 10 * any(z == "P" for z, m in lay) + 5
        t = 6 + (len(lay)-1)*4
        u = 4 + 8*2
        eu = u+2
        for z, m in lay:
            b = m.bit_count()
            private = (m & 3).bit_count()
            size = 2**(b+1)+b if z == "F" else (2 if z=="W" else 1)
            area += size if private == 0 else 4*size+3
            t += (5 if z=="P" else 0 if z=="W" else b+1) + 2*bool(private)
            if private:
                read = (3+b*(z=="F")) * private
                price = {"P": (1, 1), "W": (51, 51), "F": write(z, b)}[z]
                u += price[0]+read
                eu += price[1]+read
        if area <= AREA:
            direct[(area, (t, t+len(lay)-1), (u, eu))] += 1
    quotient = Counter()
    for d in ds:
        quotient[(d.area, d.infer, d.local)] += d.mult
    check(direct == quotient, "grouped vs ungrouped enumeration")
    raw = {(d.local[0], d.local[1], d.infer[0], d.infer[1]) for d in ds}
    nd = sorted(x for x in raw if not any(y != x and all(a <= b for a, b in zip(y, x)) for y in raw))
    check(nd == [(28, 30, 40, 43), (78, 80, 35, 38), (128, 130, 30, 33)])
    return nd


def tests(ds):
    check(len(set(partitions())) == len(partitions()) == 10239)
    check(sum(d.mult for d in catalogue(2, 1)) == 10238)
    check(sum(d.mult for d in ds) == 4433)
    check(all(truth(m).bit_count() == 128 for m in range(1, 256)))
    check(all((truth(m) ^ truth(n)).bit_count() == 128
              for m in range(256) for n in range(m)))
    check(len({tuple(parity((1 << i) & m) for i in range(8))
               for m in range(256)}) == 256)
    # Exhaustively test all legal initial tables and deltas on F2 and F4.
    tested = 0
    for b in (2, 4):
        m = (1 << b)-1
        for old in range(1 << b):
            for diff in range(1 << b):
                stored = truth(old) & ((1 << (1 << b))-1)
                after, bill = apply("F", m, stored, diff)
                check(after == truth(old ^ diff) & ((1 << (1 << b))-1))
                check(bill == (write("F", b) if diff else (0, 0)))
                tested += 1
    # Detect an illegal, task-specific change in one shared coefficient.
    # With only two private degrees of freedom no local value solves it.
    mismatch = [(truth(255 ^ 4) ^ truth(252 | v)).bit_count() for v in range(4)]
    check(mismatch == [128]*4)
    check(not catalogue(H, 13) and catalogue(H, 12))
    nd = direct_checks(ds)
    for d in ds:
        simulate(d, 1)
    return dict(total_layouts=len(partitions()), legal=sum(d.mult for d in ds),
                grouped=len(ds), all_group_representatives_verified_one_cycle=True,
                raw_pareto_Ut_Ue_It_Ie=nd, checked_gray_transitions=tested,
                distinct_parity_pairs=256*255//2, old_context_mismatch=mismatch)


def sweep_csv(rows):
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["h", "K", "A", "w", "layouts", "classes", "joint",
                     "best_I", "U_at_best_I", "area_fast", "layout_fast",
                     "min_U", "I_at_min_U", "area_plastic", "layout_plastic"])
    for o in rows:
        f, p = o["fastest"], o["fastest_at_min_update"]
        writer.writerow([o[k] for k in ("h", "K", "A", "w", "count", "classes", "joint")]
                        + [deadline(f["infer"]), deadline(f["update"]), f["area"], f["layout"],
                           deadline(p["update"]), deadline(p["infer"]), p["area"], p["layout"]])
    return out.getvalue()


def certify_tail(ds, champion, start, evaluate):
    """Once T binds and the candidate has least T and least T-slope,
    no other linear bill can win at a larger integer argument."""
    t, e = evaluate(champion, start)
    t1, e1 = evaluate(champion, start+1)
    dt, de = t1-t, e1-e
    check(20*e <= 23*t and 20*de <= 23*dt)
    for d in ds:
        other = evaluate(d, start)[0]
        check(other >= t and evaluate(d, start+1)[0]-other >= dt)
    return dict(layout=label(champion.layout), start=start,
                base=[t, e], per_step=[dt, de], verified=True)


def verify_boundaries(ds, main):
    # Verify all finite prefixes and the nontruncated tails independently.
    local = lambda d, r: cost(d, r, "local")
    stream = lambda d, r: cost(d, r, "balanced")
    drift = lambda d, n: cost(d, 4, "drift", n)
    for r in range(1, 11):
        v = min(deadline(local(d, r)) for d in ds)
        check(v == 28+40*r)
        for key in ("core_WP", "core_WW"):
            check((deadline(local(main[key], r)) == v) == (r == 10))
    for r in range(1, 6):
        check(deadline(stream(main["core_PP"], r)) ==
              min(deadline(stream(d, r)) for d in ds))
    for n in range(12):
        target = (78, 85) if n < 2 else (48, 55) if n < 4 else (45, 49)
        val = min(deadline(drift(d, n)) for d in ds)
        check({d.infer for d in ds if deadline(drift(d, n)) == val} == {target})
    return dict(worst=certify_tail(ds, main["core_WW"], 11, local),
                balanced=certify_tail(ds, main["core_WW"], 6, stream),
                drift=certify_tail(ds, main["core_PP"], 12, drift))


def study():
    ds = catalogue(H, K)
    main = main_boards(ds)
    checks = tests(ds)
    rows = [extrema(h, k) for h in range(1, 9) for k in range(1, 81//h+1)]
    rows = [row for row in rows if row]
    summary = dict(area=AREA, write_price=W, private_bits=H, tags=K,
                   coverage_bound=max(x["K"] for x in rows if x["h"] == H),
                   checks=checks, pareto=pareto(ds), designs={}, budget=BUDGET,
                   intervals_worst=intervals(ds, "local"),
                   intervals_stream=intervals(ds, "balanced"), capacity={},
                   drift={}, prices={}, area_sweep={}, stream_cycles=CYCLES)
    for name, d in main.items():
        summary["designs"][name] = dict(**d.info(), simulation=simulate(d, CYCLES),
                                      cycle_updates=plus(*cycle_costs(d)),
                                      stream={r: cost(d, r, "balanced") for r in (1, 4, 5, 6, 12, 32)})
    for r in (1, 4, 6, 12, 32):
        table = {n: whole_cycles(d, r) for n, d in main.items()}
        alt = best(ds, lambda d: (-whole_cycles(d, r)["cycles"], deadline(cost(d, r, "balanced"))))
        table["best"] = dict(**whole_cycles(alt, r), **alt.info())
        summary["capacity"][r] = table
    summary["tail_certificates"] = verify_boundaries(ds, main)
    for n in (*range(17), 31, 32, 63, 127, 255):
        fn = lambda d: deadline(cost(d, 4, "drift", n))
        alt = best(ds, fn)
        summary["drift"][n] = dict(**alt.info(), D=fn(alt),
                                   named={z: fn(d) for z, d in main.items()})
    for w in (1, 6, 11, 26, 51, 101):
        pool = catalogue(H, K, w)
        summary["prices"][w] = dict(extrema=extrema(H, K, w=w), front=pareto(pool),
                                    intervals=intervals(pool, "local", 35))
    for a in (35, 50, 64, 72, 73, 74, 75, 79, 80, 94, 128, 200):
        summary["area_sweep"][a] = extrema(H, K, a)
    return {"results.json": json.dumps(summary, ensure_ascii=False, indent=2)+"\n",
            "frontier.csv": sweep_csv(rows)}


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    opt = parser.add_mutually_exclusive_group()
    opt.add_argument("--out", type=Path, help="write results.json and frontier.csv")
    opt.add_argument("--check", type=Path, help="compare regenerated outputs with reference files")
    args = parser.parse_args()
    outputs = study()
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        for name, data in outputs.items():
            (args.out/name).write_bytes(data.encode("utf-8"))
    if args.check:
        for name, data in outputs.items():
            check((args.check/name).read_bytes() == data.encode("utf-8"), name+" differs")
    for row in json.loads(outputs["results.json"])["pareto"]:
        print("U", row["U"], "I", row["I"], row["example"]["layout"])
    print("All checks passed.")


if __name__ == "__main__":
    run()
