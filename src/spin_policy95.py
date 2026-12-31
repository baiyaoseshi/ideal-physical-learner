# SPDX-FileCopyrightText: 2026 理想物理学习机研究项目
# SPDX-License-Identifier: LicenseRef-MITNC-1.0

"""Round 95. Independent optimization with an optional early switch at a paid probe.
Relax the policy to eight outputs, then verify attainment with four retained
words at the reported budgets. Integers are scaled by 8^remaining.
"""
from functools import lru_cache
from fractions import Fraction as Q
from pathlib import Path
import json
import spin_learning95 as core

if not __debug__:
    raise RuntimeError("Run without -O")

ROUTES = {'none': (), 'F': (0,), 'G': (1,), 'FG': (0, 1, 2)}
N = core.N


def stochastic(law, K, route, toll=0):
    end = min(N, K - 1)
    choices = {}

    @lru_cache(None)
    def opt(j, weights):
        val, d = max((sum(w * core.value(law, k, i) for i, w in enumerate(weights)), k)
                     for k in range(8))
        best = val * max(0, K - j - (toll if j else 0)) * 8**(end-j)
        code = ('stop', d)
        if j < end:
            for k in ROUTES[route]:
                sons = tuple(core.update(law, weights, k, x) for x in core.SIGNS)
                v = sum(opt(j+1, child) for child in sons)
                if v > best:
                    best, code = v, (k, sons)
        choices[j, weights] = code
        return best

    root = (1,)*4
    total = Q(opt(0, root), 4*8**(end+(law=='P')))
    hist, steps, tree = {}, {}, {}

    def extract(weights, addr):
        j = len(addr)
        k, nxt = choices[j, weights]
        if k == 'stop':
            tree[addr] = 'stop:' + str(nxt)
            hist[j] = hist.get(j, Q(0)) + Q(sum(weights), 4*8**j)
        else:
            tree[addr] = 'ABC'[k]
            steps.setdefault(j, set()).add(k)
            for child, x in zip(nxt, '+-'):
                if sum(child):
                    extract(child, addr+x)

    extract(root, '')
    assert sum(hist.values()) == 1
    assert len({v for v in tree.values() if v.startswith('stop:')}) <= 4
    return {'total': total, 'hist': hist, 'mean': sum(j*v for j, v in hist.items()),
            'tree': tree, 'probes': {j: sorted(v) for j,v in steps.items()}}


def robust(K, route):
    end = min(N, K - 1)
    # Each component is the worst total for a feasible true sign pair.
    # A ruled-out world always gets the neutral element for min.
    high = 7*K
    @lru_cache(None)
    def opt(j, errors):
        feasible = tuple(i for i,v in enumerate(errors) if v<2)
        if not feasible:
            return ((high,)*4,)
        pool = [tuple((K-j)*core.value('U', k, i) if i in feasible else high
                      for i in range(4)) for k in range(8)]
        if len(feasible) > 1 and j < end:
            for k in ROUTES[route]:
                sons = []
                for x in core.SIGNS:
                    err = tuple(min(2, u + (2 if k==0 else 1)*(x!=h[k]))
                                for h,u in zip(core.H, errors))
                    sons.append(opt(j+1, err))
                pool.extend(tuple(map(min,a,b)) for a in sons[0] for b in sons[1])
        return core.maxima(pool)
    rows = opt(0, (0,)*4)
    return Q(max(map(sum, rows)), 4)


def campaign(law, K):
    out = {}
    for route in ROUTES:
        fixed = core.optimal(law, K, None, route)
        free = ({'total': robust(K, route)} if law=='U' else stochastic(law, K, route))
        assert free['total'] >= fixed['total']
        if law == 'U':
            assert free['total'] == fixed['total']
        out[route] = {'fixed': fixed['total'], **free, 'gain': free['total'] - fixed['total']}
    return out


def main():
    data = {law:{K:campaign(law, K) for K in (5,12,24,28,32,48,128,512)} for law in 'DPU'}
    for law, rows in data.items():
        print(law, [(k,str(row['FG']['gain'])) for k,row in rows.items()])
    data['FG_prefix'] = {}
    for law, bound in [('D', 5), ('U', 12)]:
        prefix = []
        for K in range(1, bound+1):
            v = robust(K, 'FG') if law == 'U' else stochastic(law, K, 'FG')['total']
            assert v == core.optimal(law, K, None, 'FG')['total']
            prefix.append(v)
        data['FG_prefix'][law] = prefix
        print('FG',law, list(map(str, prefix)))
    for K in (24,28,32,48,128):
        print(K, data['P'][K]['FG']['total'],data['P'][K]['FG']['hist'], data['P'][K]['FG']['probes'])
    for K in range(1,513):
        r = stochastic('P', K, 'FG')
        fixed = core.optimal('P', K, None, 'FG')['total']
        if r['total'] > fixed:
            data['first_P_strict'] = K
            print('first strict', K)
            break
    for K in (24,32,48,128,512):
        data['P'][K]['FG_with_one_lost_slot'] = stochastic('P', K, 'FG', 1)['total']
    Path(__file__).with_suffix('.json').write_text(json.dumps(data,indent=2,default=str)+'\n',encoding='utf-8')


if __name__ == '__main__':
    main()
