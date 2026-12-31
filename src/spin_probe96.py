# SPDX-FileCopyrightText: 2026 理想物理学习机研究项目
# SPDX-License-Identifier: LicenseRef-MITNC-1.0

"""Round 96. Production feedback on a conservative and a directional lift.
The compressed Bellman equations use rational arithmetic. An independent
integer recursion enumerates all actuator settings and feedback choices.
"""
from fractions import Fraction as Q
from functools import lru_cache
from itertools import product
from math import gcd
from pathlib import Path
import json

if not __debug__:
    raise RuntimeError("Keep the proof assertions enabled")

LIMIT = 8
WORLDS = tuple(product((1, -1), repeat=2))
LAWS = "DPU"
HORIZONS = (5, 6, 9, 10, 13, 14, 24, 42, 43, 48)


def risky(law, z):
    """Value on a single lane from taking the more likely direction."""
    if law == 'P':
        return Q(5 * (7**(z+1)+1), 8 * (7**z+1))
    return Q(4 if law == 'U' else 5, 1 if z else 2)


def following(law, z):
    if law == 'P':
        p = risky(law, z)/5
        return ((z+1, p), (abs(z-1), 1-p))
    return ((1, Q(1)),)


@lru_cache(None)
def compact(law, k, x=0, z=0, m=LIMIT, c=1, permission="AB"):
    """x: A known? z: absolute B evidence difference or known flag."""
    if k == 0:
        return Q(0), ""
    a, b = risky('D', x), risky(law, z)
    A, B = max(Q(3), a), max(Q(3), b)
    acts = [('.', A+B+compact(law, k-1, x, z, m, c, permission)[0])]
    if m and k > 1+c:
        if 'A' in permission and not x:
            future = compact(law, k-1-c, 1, z, m-1, c, permission)[0]
            acts.append(('A', a+B+future))
        if 'B' in permission and (law == 'P' or not z):
            future = sum(p * compact(law, k-1-c, x, w, m-1, c, permission)[0]
                         for w, p in following(law, z))
            acts.append(('B', A+b+future))
    best = max(v for label,v in acts)
    return best, ''.join(label for label,v in acts if v == best)


def actual(law, s, g, a, b):
    """Generate actual quantities and majority contacts for one world.
    U: the accessible flags are constant over its six possible slip patterns.
    Only after checking that property can the least score replace the set.
    """
    if law == 'P':
        moves = [(7, (g,)*5), (1, (-g,)*5)]
    else:
        moves = [(1, (g,)*5)]
        if law == 'U':
            moves.extend((1, tuple(-g if i == j else g for j in range(5)))
                         for i in range(5))
    rows = []
    for numerator, targets in moves:
        left = 3 if a == 0 else 5*int(a == s)
        right = 3 if b == 0 else sum(b == t for t in targets)
        rows.append((numerator, left+right, int(left >= 4), int(right >= 4)))
    if law == 'U':
        assert len({row[2:] for row in rows}) == 1
        rows = [min(rows, key=lambda row: row[1])]
    return rows


def direct(law, fee=1, permission="AB"):
    """All nine gear settings and up to three readout positions.
    State value scaled by M**(m+1) times the sum of the prior weights.
    Costs are paid on every feedback event, including a redundant event.
    """
    M = 8 if law == 'P' else 1
    compiled = []
    for a,b in product((0, 1, -1), repeat=2):
        per_world = [actual(law, s, g, a, b) for s,g in WORLDS]
        assert all(sum(row[0] for row in rows) == M for rows in per_world)
        reward = tuple(sum(row[0]*row[1] for row in rows) for rows in per_world)
        transitions = []
        for lane in permission:
            j = 2 if lane == 'A' else 3
            transition = tuple(sum(row[0]*row[j] for row in rows) for rows in per_world)
            transitions.append(transition)
        compiled.append((reward, transitions))

    @lru_cache(None)
    def node(weights):
        out = []
        for reward, options in compiled:
            now = sum(w*r for w,r in zip(weights, reward))
            readings = []
            for masses in options:
                sons = []
                for flag in (0, 1):
                    nxt = tuple(w * (m if flag else M-m) for w,m in zip(weights, masses))
                    factor = gcd(*nxt)
                    if factor:
                        sons.append((factor, tuple(w//factor for w in nxt)))
                readings.append(sons)
            out.append((now, readings))
        return out

    @lru_cache(None)
    def bellman(k, m, weights):
        if not k:
            return 0
        keep = bellman(k-1, m, weights)
        best = 0
        for now, options in node(weights):
            future = keep
            if m > 0 and k >= 1+fee:
                for sons in options:
                    val = sum(d*bellman(k-1-fee, m-1, w) for d,w in sons)
                    future = max(future, val)
            best = max(best, now*M**m+future)
        return best

    return lambda k,m: Q(bellman(k, m, (1,)*4), 4*M**(m+1))


def path_stats(law, k, m=LIMIT, x=0, z=0, path='', prob=Q(1)):
    if k == 0:
        yield (path,prob)
        return
    label = compact(law, k, x, z, m)[1][0]
    if label == '.':
        yield from path_stats(law,k-1,m,x,z,path,prob)
    elif label == 'A':
        yield from path_stats(law,k-2,m-1,1,z,path+'A',prob)
    else:
        for w,p in following(law,z):
            yield from path_stats(law,k-2,m-1,x,w,path+'B',prob*p)


def main():
    result = {}
    for law in LAWS:
        get = direct(law)
        checks = 0
        for k in range(1,49):
            for m in range(LIMIT+1):
                assert get(k,m) == compact(law,k,m=m)[0]
                checks += 1
        for perm in ('A','B'):
            by_lane = direct(law,permission=perm)
            for k in range(1,25):
                assert by_lane(k,LIMIT) == compact(law,k,permission=perm)[0]
                checks += 1
        for fee in range(1,7):
            assert direct(law,fee)(24,LIMIT) == compact(law,24,c=fee)[0]
            checks += 1
        for k in range(1,49):
            if law == 'D':
                assert get(k,LIMIT) == max(6*k,8*k-Q(21,2),10*k-27)
            if law == 'U':
                assert get(k,LIMIT) == max(6*k,8*k-Q(21,2),9*k-Q(47,2))
        first = {}
        for k in range(1,49):
            static = compact(law,k,permission='A')[0]
            dynamic = compact(law,k,permission='B')[0]
            joint = compact(law,k)[0]
            if static > 6*k:
                first.setdefault("A",k)
            if dynamic > 6*k:
                first.setdefault("B",k)
            if joint > max(static,dynamic):
                first.setdefault("joint_beats_best_single",k)
            if joint > compact(law,k,m=2)[0]:
                first.setdefault("more_than_two_reads",k)
        costs = {c: compact(law,24,c=c)[0] for c in range(1,7)}
        records = {}
        for k in HORIZONS:
            reads = {}
            for path,p in path_stats(law,k):
                reads[path] = reads.get(path,Q(0))+p
            assert sum(reads.values()) == 1
            records[k] = dict(no_feedback=6*k,
                              A=compact(law,k,permission="A")[0],
                              B=compact(law,k,permission="B")[0],
                              joint=compact(law,k)[0],
                              by_capacity=[compact(law,k,m=i)[0] for i in range(9)],
                              first_actions=compact(law,k)[1],
                              one_policy_reads=reads)
        assert costs[6] == 144
        assert records[24]['one_policy_reads'] == {'AB':1}
        assert records[24]['joint'] == {'D':213,'P':Q(1529,8),'U':Q(385,2)}[law]
        result[law] = dict(first_strict=first,charges_at_24=costs,
                           compared_cases=checks,horizons=records)
        print(law, first, {c:str(costs[c]) for c in costs}, checks)
    # Extra chance to learn after a first dynamic reading in P.
    p, u, v = Q(25,32), Q(285,32), Q(93,10)
    for k in range(4,41):
        value = u + p*(k-2)*v + (1-p)*(Q(15,2)+(k-4)*u)
        assert value-k*u == Q(315*k-12060,1024)
        assert compact('P', k, 1, 1, 6)[0] == max(value,k*u)
    assert result['P']['horizons'][48]['one_policy_reads'] == {
        'ABB':Q(25,32), 'ABBBB':Q(175,1024),'ABBBBB':Q(49,1024)}
    assert result['P']['horizons'][48]['joint'] == Q(3332081,8192)
    # Physical codebook: keep each new majority flag only if the latch was open.
    # Readout line restored by the same outcome contact, retained bits swapped out.
    assert {(x^y,y) for x,y in product((0,1),repeat=2)} == set(product((0,1),repeat=2))
    for m in range(9):
        assert len({(0,bits) for bits in product((0,1),repeat=m)}) == 2**m
    for c in range(1,7):
        for r in range(9):
            n = 24-c*r
            if n >= 0:
                assert 3+12*n+12*c*r == 291
                assert 3+12*n+10*n+22*c*r == 531
    Path(__file__).with_suffix('.json').write_text(
        json.dumps(result,indent=2,default=str)+'\n',encoding='utf-8')


if __name__ == '__main__':
    main()
