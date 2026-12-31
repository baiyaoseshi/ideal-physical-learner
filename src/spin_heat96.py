# SPDX-FileCopyrightText: 2026 理想物理学习机研究项目
# SPDX-License-Identifier: LicenseRef-MITNC-1.0

"""Round 96. Integer envelope proof for a one-spin machine with causal outcome gates."""
from fractions import Fraction as Q
from itertools import product
import json
from pathlib import Path

if not __debug__:
    raise RuntimeError('run without -O')

BUDGET = 96
SIGNS = (1, -1)
MODES = ('N', 'NT', 'NF', 'NFT')
SCALE = tuple(1 << (2*t) for t in range(BUDGET+1))


def cost(d, feedback):
    return {'N': 4, 'T': 4*d + 2, 'F': feedback}


def reduce_frontier(pool):
    # Keep extremal suffixes on both hidden signs y=+1,-1.
    best_neg = -1
    out = {}
    for u, v in sorted(pool, key=lambda pair: (sum(pair), pair[0]-pair[1]), reverse=True):
        if u-v > best_neg:
            out[(u, v)] = pool[(u, v)]
            best_neg = u-v
    return out


def extend(law, op, d, t, step, pair, plus_only):
    # Output integer A,B in V(y)=A+B*y, both scaled by 4**t.
    k = 2*step
    A, B = (x << k for x in pair)
    half = SCALE[t] >> 1
    alpha = (7*B) >> (3 if op == 'N' else 5)
    beta0 = 0 if op == 'N' else (63*B) >> 7
    if op == 'T' and d == 2:
        alpha = (7*alpha) >> 3
    aa = (1,) if plus_only or op == 'T' else SIGNS
    ee = (1,) if plus_only or op == 'N' else SIGNS
    for a, e in product(aa, ee):
        beta = e * beta0
        if op == 'T':
            p = (A+beta, alpha)
        elif law == 'U':
            c = min(half, max(-half, beta))
            p = (A + half + (3*beta-max(half, abs(beta)))//4,
                 alpha + a*((3*half-c)//4))
        else:
            f = 4 if law == 'D' else 3
            p = (A+half+f*beta//4, alpha+a*(f*half//4))
        assert p[0] >= abs(p[1])
        yield p, (op, a, e)


def optimize(law, d, feedback, mode, plus_only=False, limit=BUDGET):
    costs = cost(d, feedback)
    fronts = []
    maxima = []
    for t in range(limit+1):
        pool = {(0, 0): ()}
        for op in mode:
            step = costs[op]
            if t < step:
                continue
            for pair, word in fronts[t-step].items():
                for point, label in extend(law, op, d, t, step, pair, plus_only):
                    pool.setdefault(point, (label,)+word)
        f = reduce_frontier(pool)
        (A, B), plan = max(f.items(), key=lambda x: x[0][0])
        maxima.append((Q(A, SCALE[t]), plan, Q(B, SCALE[t]), len(f)))
        fronts.append(f)
    return maxima


def check_word(law, d, word):
    # Independent two-state enumeration using actual transition probabilities.
    # The loose branch chooses its sign before future thermal randomness.
    values = {y: Q(0) for y in SIGNS}
    adversary = 0
    for op, a, e in reversed(word):
        prev = {}
        for y in SIGNS:
            rows = {}
            for eta in SIGNS:
                reward = int(op != 'T' and a*y == eta)
                z = y*Q(7, 8)**(d-1) if op == 'T' else y
                if op != 'N':
                    z = Q(z, 4)+Q(9, 16)*eta*e
                yp = z*Q(7, 8)
                rows[eta] = reward + sum(Q(1+s*yp, 2)*values[s] for s in SIGNS)
            if op == 'T' or law == 'D':
                prev[y] = rows[1]
            elif law == 'P':
                prev[y] = (7*rows[1]+rows[-1])/8
            else:
                prev[y] = (3*rows[1]+min(rows.values()))/4
                if rows[a*y] < rows[-a*y]:
                    adversary += 1
        values = prev
    return (values[1]+values[-1])/2, (values[1]-values[-1])/2, adversary


def net_work(law, word, d):
    # Expected input for stochastic and deterministic models, including actuator.
    x = Q(0)
    fields = Q(0)
    result = Q(0)
    for op, a, e in word:
        b = Q(3, 4) if law == 'P' and op != 'T' else Q(1)
        if op != 'T':
            result += (1 + a*b*x) / 2
        if op == 'T':
            x *= Q(7,8)**(d-1)
        if op != 'N':
            fields += Q(3,8)*(Q(3,4)-e*b*x)
            x = x/4 + Q(9,16)*b*e
        x *= Q(7,8)
    return fields, result


def describe(law, d, f, entry):
    score, word, b, size = entry
    assert all(a == e == 1 for op, a, e in word)
    assert not word or word[-1][0] == 'N'
    A, B, tricks = check_word(law, d, word)
    assert (score, b) == (A, B)
    w = ''.join(op for op, a, e in word)
    ticks = sum(cost(d, f)[op] for op in w)
    mech = ticks - w.count('T') - w.count('F')
    n = len(w) - w.count('T')
    row = dict(score=A, word=w, produced=n, failed=n-A, reserved=ticks, mechanical=mech,
               worst_sign_prefers_success=tricks)
    if law != 'U':
        heat, reward = net_work(law, word, d)
        assert reward == score
        row.update(mean_fields=heat, mean_net=mech+heat)
    return row


def main():
    out = {}
    for law, d in product('DPU', (1,2)):
        key = law+str(d)
        out[key] = {}
        for f in range(6, 11):
            vals = {}
            report = {}
            for mode in MODES:
                norms = optimize(law, d, f, mode, True)
                # The sign lemma removes all inverse wirings. Independently
                # enumerate them on the prefix through 32 ticks as a check.
                signed = optimize(law, d, f, mode, limit=32)
                if mode == 'N':
                    base = Q(3,8) if law=='U' else Q(1,2)
                    assert all(row[0]==base*(i//4) for i, row in enumerate(norms))
                assert [x[0] for x in signed] == [x[0] for x in norms[:33]]
                vals[mode] = [x[0] for x in norms]
                report[mode] = describe(law, d, f, norms[-1])
                report[mode]['max_frontier'] = max(x[-1] for x in norms)
            solo = [max(x,y) for x,y in zip(vals['NT'],vals['NF'])]
            def first(v, base):
                return next((k for k in range(4, BUDGET+1, 4) if v[k]>base[k]), None)
            report['strict_mix_gain'] = vals['NFT'][-1]-solo[-1]
            report['first_feedback'] = first(vals['NF'], vals['N'])
            report['first_mix'] = first(vals['NFT'], solo)
            out[key][f] = report
            if f == 6 or report['strict_mix_gain']:
                print(key,f,[(mode,round(float(report[mode]['score']),7),report[mode]['word'])
                         for mode in MODES],float(report['strict_mix_gain']), report['first_feedback'],
                         report['NFT']['worst_sign_prefers_success'])
    assert out['D1'][9]['strict_mix_gain']>0
    assert out['P1'][7]['strict_mix_gain']>0
    assert out['U2'][9]['strict_mix_gain']>0
    dest = Path(__file__).with_suffix('.json')
    dest.write_text(json.dumps(out, default=str, indent=2)+'\n', encoding='utf-8')


if __name__ == '__main__':
    main()
