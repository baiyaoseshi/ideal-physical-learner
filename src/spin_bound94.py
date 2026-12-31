# SPDX-FileCopyrightText: 2026 理想物理学习机研究项目
# SPDX-License-Identifier: LicenseRef-MITNC-1.0

"""Round 94. Integer upper certificates and a reversible fixed 12-contact witness.
Run from project root with python -B -W error src/spin_bound94.py
"""
from collections import Counter
from fractions import Fraction as Q
from itertools import product
from math import comb
from pathlib import Path
import json

if not __debug__:
    raise RuntimeError("Use Python with assertions enabled.")

RHO = Q(7, 8)
N = 128


def means(cost):
    """An upper bound for each law whenever sum(d - [d=7]/2) >= cost."""
    d = RHO * (Q(15, 2) - Q(cost, N)) + (1-RHO)*4
    u = RHO * (Q(13, 2) - Q(cost, N)) + (1-RHO)*(3 + Q(1, 256))
    return dict(D=str(d), P=str(1 + Q(3, 4)*d), U=str(u))


def profiles(q, adaptive):
    for a, k in product(range(2), range(8)):
        b = max(0, (k+8-q)//2 if adaptive else k+7-q) if a else 0
        assert 0 <= b <= k
        far = sum(comb(b, j) for j in range(2, b+1))
        size = a + k + far
        # Twice the gain, allowing the U-law half-point correction at seven.
        score = 4*a + 2*k + sum((4 - 2*j + (j == 7)) * comb(b, j)
                                for j in range(3, b+1))
        yield size, score, (a, k, b)


def bound(q, adaptive):
    # capacity = 128 distinct source words, at most 16 nonempty fibers.
    states = {0: (0, ())}
    for _ in range(16):
        nxt = {}
        for w, v, info in profiles(q, adaptive):
            for n, (s, witness) in states.items():
                if w+n <= N:
                    nxt[w+n] = max(nxt.get(w+n, (-10**9, ())),
                                   (s+v, witness+(info,)))
        states = nxt
    total, witness, used = max((s, z, n) for n, (s, z) in states.items())
    cost = 2*N - Q(total, 2)
    # Fixed schedules omitting an entire source coordinate have cost >=160.
    if not adaptive:
        assert cost <= 160
    return dict(minimum_cost_bound=str(cost), mean_bounds=means(cost),
                relaxed_maximizer=[dict(a=a, k=k, b=b, multiplicity=m)
                                   for (a, k, b), m in sorted(Counter(witness).items())],
                capacity_used=used, twice_gain=total)


def lookup(u, columns):
    a = 0
    for i, col in enumerate(columns):
        if (u >> i) & 1:
            a ^= col
    return a


def parity(u):
    return lookup(u, (3, 5, 6, 7))


def tag(u):
    return lookup(u, (1, 2, 3, 4))


CENTERS = [u | (parity(u) << 4) for u in range(16)]
POSITIONS = (0, 1, 2, 3, 6, 4, 5, 6, None, 0, 1, 2, 3)
EDGE = (0, 2, 4, 8, 0, 0, 0, 0)
HASH = (0, 2, 3, 4, 1, 5, 6, 7)


def gate(t, s, raw):
    pos = POSITIONS[t]
    u, r = s & 15, s >> 4
    if t < 4:
        return s ^ (raw << pos)
    if t == 8:
        m = u ^ EDGE[r]
        return m | ((HASH[r] ^ tag(m)) << 4)
    if t > 8:
        return s ^ ((raw*(pos+1)) << 4)
    v = raw ^ ((parity(u) >> (pos-4)) & 1)
    if t in (4, 7):
        r ^= v << 2
    elif r & 4:
        r ^= v << (pos-4)
    return u | (r << 4)


def witness():
    assert min((x ^ y).bit_count() for x in CENTERS for y in CENTERS if x != y) == 3
    checked = 0
    for t, pos in enumerate(POSITIONS):
        for bit in ((None,) if pos is None else (0, 1)):
            assert sorted(gate(t, s, bit) for s in range(N)) == list(range(N))
            checked += 1
    labels, counts = [], Counter()
    for w in range(N):
        s = 0
        for t, pos in enumerate(POSITIONS):
            bit = None if pos is None else (w >> pos) & 1
            s = gate(t, s, bit)
            if t == 8:
                assert (s >> 4) == tag(w & 15)
        assert s < 16
        u, e = w & 15, (w >> 4) ^ parity(w & 15)
        expected = u if e < 4 else u ^ EDGE[e & 3]
        assert s == expected
        dist = (CENTERS[s] ^ w).bit_count()
        assert dist == (0 if e == 0 else 2 if e == 3 else 1)
        labels.append(s)
        counts[dist] += 1
    assert counts == {0: 16, 1: 96, 2: 16}
    return dict(contacts_one_based=[p+1 for p in POSITIONS if p is not None],
                permutations_checked=checked, centers=CENTERS, labels=labels,
                distances=dict(sorted(counts.items())), means=means(128))


def perfect_decoder_faces():
    # Two single contacts i then j. Conditional on the remaining five bits,
    # the two labels across i coincide in both rows or in neither row.
    # Optimize both cases separately. Gain = 2-d+[d=7]/2, stored doubled.
    totals = Counter()
    for other in range(32):
        face = [other | (ij << 5) for ij in range(4)]
        scores = [[4 - 2*d + (d == 7) for c in CENTERS
                   for d in [(x ^ c).bit_count()]] for x in face]
        gains = []
        for same in (False, True):
            gains.append(sum(max(scores[h][a] + scores[h+1][b]
                                 for a, b in product(range(16), repeat=2)
                                 if (a == b) == same) for h in (0, 2)))
        count = sum(w in CENTERS for w in face)
        totals[count] += 1
        assert max(gains) == 8
    assert totals == {0: 16, 1: 16}
    return dict(faces_by_center_count=dict(sorted(totals.items())),
                best_gain_per_face=4, total_cost_lower_bound=128)


# Arbitrary decoders, two distinct addresses touched once, i then j.
# A projected face is a vertex of Q_5. Each of its four suffixes (i,j)
# is called a color. All arrays below are integer or boolean.
import numpy as np
from itertools import permutations

EVEN = [v for v in range(32) if v.bit_count() % 2 == 0]
ODD = [v ^ 1 for v in EVEN]
ADJ = np.array([[(x ^ y).bit_count() == 1 for y in ODD] for x in EVEN],
               dtype=np.int32)
assert np.array_equal(ADJ, ADJ.T) and np.all(ADJ.sum(0) == 5)
POWERS = 1 << np.arange(16)
BINARY = ((np.arange(1 << 16)[:, None] >> np.arange(16)) & 1).astype(np.int32)
CARD = BINARY.sum(1)
NEIGHBORS = BINARY @ ADJ.T
HITS = NEIGHBORS > 0
NEG = -10000  # infeasible; every true side score is between -64 and 64


def symmetries():
    # Only even translations and permutations of the five external bits.
    group = []
    for order in permutations(range(5)):
        perm = [sum(1 << order[i] for i in range(5) if (x >> i) & 1)
                for x in EVEN]
        for translation in EVEN:
            left = [EVEN.index(x ^ translation) for x in perm]
            right = [ODD.index(x ^ translation ^ (1 << order[0])) for x in perm]
            assert np.array_equal(ADJ[np.ix_(left, right)], ADJ)
            group.append(left)
    assert len(set(map(tuple, group))) == 1920
    return np.array(group)


def representatives(k, group):
    """One occupied set on the sparse parity side per symmetry orbit."""
    pending = set(np.flatnonzero(CARD == k).tolist())
    count = 0
    while pending:
        mask = min(pending)
        orbit = set((BINARY[mask][group] @ POWERS).tolist())
        assert mask in orbit and orbit <= pending
        pending.difference_update(orbit)
        count += len(orbit)
        yield np.flatnonzero(BINARY[mask]), len(orbit)
    assert count == comb(16, k)


def designs(k, available):
    """Counts of i=0 and i=1 centers on each occupied face."""
    if k == 0:
        yield ()
        return
    for a, b in product(range(3), repeat=2):
        if 1 <= a+b <= available-k+1:
            for rest in designs(k-1, available-a-b):
                yield ((a, b),) + rest


def sparse_coverage(occupied):
    # T[J,n] = best coverage of empty X faces by one color from n Y
    # vertices, requiring coverage of every X face in J.
    k = len(occupied)
    marks = HITS[:, occupied]
    mask = marks @ POWERS[:k]
    value = HITS.sum(1) - marks.sum(1)
    T = np.full((1 << k, 17), NEG, dtype=np.int64)
    np.maximum.at(T, (mask, CARD), value)
    for bit in POWERS[:k]:
        ids = np.flatnonzero((np.arange(1 << k) & bit) == 0)
        T[ids] = np.maximum(T[ids], T[ids+bit])
    # W[A,n] = two colors sharing one i. Count at most one bonus per
    # eligible singleton in A, requiring both colors at that singleton.
    W = np.full_like(T, NEG)
    for n in range(17):
        W[:, n] = (T[:, :n+1] + T[:, n::-1]).max(1) + CARD[:1 << k]
    for bit in POWERS[:k]:
        ids = np.flatnonzero((np.arange(1 << k) & bit) != 0)
        W[ids] = np.maximum(W[ids], W[ids-bit])
    assert np.all(W >= 0)
    return W


def sparse_bounds(occupied, pattern, nx, ny):
    # Gains relative to 4 per face on X, relaxing the corresponding Y plan.
    W = sparse_coverage(occupied)
    single = pattern.sum(2) == 1
    ids = [((single * pattern[:, :, i]) @ POWERS[:len(occupied)]) for i in (0, 1)]
    # i=1 in Y serves singletons with i=0 in X and conversely.
    n1 = np.arange(17)[None, :]
    n0 = ny[:, None] - n1
    combined = W[ids[0]] + W[ids[1][:, None], np.maximum(0, n0)]
    best = np.where(n0 >= 0, combined, NEG).max(1)
    return best - 4*(16-len(occupied)) + nx - single.sum(1)


def dense_bounds(occupied, pattern, ny):
    # No Y positions preassigned. For each face with r centers, the excess
    # over 4 is bounded by -h if r=0, g if r=1, and r otherwise.
    d = pattern.transpose((0, 2, 1)) @ ADJ[occupied]
    h = 4 - np.minimum(2, d).sum(1)
    g = (d >= 2).any(1)
    table = np.full((len(h), 17), NEG, dtype=np.int64)
    table[:, 0] = 0
    for v in range(16):
        nxt = table - h[:, v, None]
        for r in range(1, 5):
            add = g[:, v, None] if r == 1 else r
            nxt[:, r:] = np.maximum(nxt[:, r:], table[:, :17-r] + add)
        table = nxt
    return table[np.arange(len(h)), ny], h, g


def joint_support(occupied, pattern, sparse_max, dense_max, h, g):
    # For each nonempty Y support B keep one center per face, distribute p
    # more centers. Extra gain above single occupancy is p plus at most
    # min(p, number of occupied faces with g=0).
    counts = pattern.sum(1)
    ny = 16 - counts.sum()
    p = ny - CARD
    feasible = (p >= 0) & (p <= 3*CARD)
    dense = (-h.sum() + BINARY @ (h+g) + p
             + np.minimum(p, BINARY @ (~g).astype(np.int32)))
    assert dense[feasible].max() == dense_max
    ids = np.flatnonzero(feasible & (dense+sparse_max > 0))
    empty = np.setdiff1d(np.arange(16), occupied)
    one = occupied[counts == 1]
    # Ignore colors. At most 5 extra incidences per extra Y center, each
    # worth at most 1 on X, including singleton bonuses.
    sparse = (np.minimum(4, NEIGHBORS[ids][:, empty]).sum(1) - 4*len(empty)
              + (NEIGHBORS[ids][:, one] >= 2).sum(1)
              + counts[counts >= 2].sum() + 5*p[ids])
    assert np.all(sparse + dense[ids] <= 0)
    return np.bincount(p[ids], minlength=17)


def local_face_check():
    # Independent local proof audit. Centers at distance >=2 can contribute
    # at most zero. Keep duplicate labels, capped at two since each row
    # has two entries and only within-row equality is constrained.
    n = 0
    for counts in product(range(3), repeat=4):
        for flags in product(range(2), repeat=4):
            local = [v for v,j in enumerate(counts) for _ in range(j)]
            colors = {v for v,j in enumerate(flags) if j}
            r = len(local)
            # Two copies of each neighbor color and two distinct dummy labels
            # only enlarge the possible gains.
            profiles = [[max(0,2-(c^w).bit_count()) for w in range(4)] for c in local]
            profiles.extend([[int(c==w) for w in range(4)] for c in colors for _ in range(2)])
            profiles.extend([[0]*4,[0]*4])
            if r == 0:
                upper = len(colors)
            elif r == 1:
                opposite = 1-(local[0]&1)
                upper = 4+int({opposite,2+opposite}<=colors)
            else:
                upper = 4+len(set(local))
            for merged in (True,False):
                val = sum(max(a[y]+b[y+1] for i,a in enumerate(profiles)
                    for j,b in enumerate(profiles) if (i==j)==merged) for y in (0,2))
                assert val<=upper
            n += 1
    assert n==1296
    return n


def arbitrary_decoder_faces():
    group = symmetries()
    # n=0 needs no search. Every empty Y face costs 4 and the multi-center
    # Y faces together gain at most twice the number of Y empty faces.
    cases = np.zeros(9, dtype=np.int64)
    orbits = np.zeros(9, dtype=np.int64)
    raw = np.zeros(9, dtype=np.int64)
    refine = np.zeros(9, dtype=np.int64)
    remaining = np.zeros((9, 17), dtype=np.int64)
    coarse = np.full(9, NEG, dtype=np.int64)
    for k in range(1, 9):
        pattern = np.array(list(designs(k, 8)), dtype=np.int32)
        nx = pattern.sum((1, 2))
        ny = 16 - nx
        for occupied, multiplicity in representatives(k, group):
            orbits[k] += 1
            cases += np.bincount(nx, minlength=9)
            raw += multiplicity * np.bincount(nx, minlength=9)
            sx = sparse_bounds(occupied, pattern, nx, ny)
            sy, h, g = dense_bounds(occupied, pattern, ny)
            np.maximum.at(coarse, nx, sx+sy)
            for idx in np.flatnonzero(sx+sy > 0):
                n = nx[idx]
                refine[n] += 1
                remaining[n] += joint_support(occupied, pattern[idx], sx[idx], sy[idx],
                                              h[idx], g[idx])
    # Counts before quotienting must match [z^n] (1+z+z^2)^32.
    coeff = [1] + [0]*8
    for _ in range(32):
        coeff = [sum(coeff[max(0, j-2):j+1]) for j in range(9)]
    assert raw[1:].tolist() == coeff[1:]
    assert coeff == [sum(comb(32,t)*comb(32-t,n-2*t) for t in range(n//2+1))
                     for n in range(9)]
    assert refine.tolist() == [0, 0, 0, 0, 0, 0, 2, 16, 500]
    return dict(orbits_by_occupied_face_count=orbits[1:].tolist(),
                counts_by_sparse_center_count=cases[1:].tolist(),
                raw_counts_by_sparse_center_count=raw[1:].tolist(),
                coarse_excess_maximum=coarse[1:].tolist(),
                configurations_for_joint_test=refine[1:].tolist(),
                supports_for_last_inequality=remaining[1:].sum(1).tolist(),
                support_counts_by_extra_centers=remaining[1:].tolist(),
                total_cost_lower_bound=128, best_means=means(128))


def main():
    rows = {name: {q: bound(q, flag) for q in range(7, 13)}
            for name, flag in [('fixed', False), ('adaptive', True)]}
    assert [int(r['minimum_cost_bound']) for r in rows['fixed'].values()] == [
        144, 144, 144, 144, 128, 120]
    assert [int(r['minimum_cost_bound']) for r in rows['adaptive'].values()] == [
        144, 141, 128, 123, 120, 112]
    result = dict(relaxation=rows, perfect_decoder=perfect_decoder_faces(),
                  local_face_patterns=local_face_check(),
                  arbitrary_decoder=arbitrary_decoder_faces(),
                  fixed12_construction=witness())
    for q in range(7, 13):
        print(q, *(r[q]['mean_bounds'] for r in rows.values()))
    print("fixed12 optimum with any decoder", means(128))
    print(result["arbitrary_decoder"])
    Path(__file__).with_suffix('.json').write_text(
        json.dumps(result, indent=2)+'\n', encoding='utf-8')


if __name__ == '__main__':
    main()
