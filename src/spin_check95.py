# SPDX-FileCopyrightText: 2026 理想物理学习机研究项目
# SPDX-License-Identifier: LicenseRef-MITNC-1.0

"""Direct checks of round 95. Avoid reuse of the optimization functions."""
import json
from functools import lru_cache
from itertools import product, combinations
from pathlib import Path
from fractions import Fraction as Q
import numpy as np

if not __debug__:
    raise RuntimeError("Avoid -O")

ROOT = Path(__file__).parent
Z = (1,-1)
ALL = tuple(product(Z, repeat=3))
def read(name):
    return json.loads((ROOT/name).read_text(encoding='utf-8'))


def slips(law,n):
    if law == 'D':
        yield (1,)*n, Q(1)
    elif law == 'U':
        for j in range(-1, n):
            yield tuple(-1 if i==j else 1 for i in range(n)), None
    else:
        for path in product(Z,repeat=n):
            yield path, Q(7**path.count(1),8**n)


def aggregate(law, rows):
    if law == 'U':
        return min(x for x,p in rows)
    return sum(x*p for x,p in rows)


@lru_cache(None)
def batch(law, pair, plan):
    s,g = pair
    jig = (s,g,s*g)
    return sum(aggregate(law, [(sum(d==a*y for y in path),p)
                 for path,p in slips('D' if k==0 else law,3)])
                 for k,(a,d) in enumerate(zip(jig,plan)))


def witness(law,route,n,K):
    # A on entry, B thereafter. A constant + breaks ties.
    use_a = route in ('F','FG') and n>0
    m = n-int(use_a)
    scores = []
    for s,g in product(Z,repeat=2):
        rows = []
        for path,p in slips(law,m):
            x = s if use_a else 1
            y = 1 if sum(g*z for z in path)>=0 else -1
            plan = (x,y,x*y)
            rows.append(((K-n)*batch(law,(s,g),plan),p))
        scores.append(aggregate(law,rows))
    return sum(scores)*Q(1,4)


def check_unload():
    # Physical order C, B, A. Each third stroke is an information outlet.
    checked = 0
    for m in range(1,5):
        for book in combinations(ALL,m):
            code = {p[::-1] for p in book}
            for _ in range(3):
                left = {p[1:] for p in code}
                io = {(p[1:],p[0]) for p in code}
                assert len(code) == len(io) and len(left)<=m
                code = left
            assert code=={()}
            checked += 1
    return checked


def check_optional(data):
    calls = 0
    for k,entry in data['P'].items():
        K = int(k)
        for route in ('none','F','G','FG'):
            row = entry[route]
            tree = row['tree']
            def traverse(prefix,s,g):
                step = tree[prefix]
                if step.startswith('stop'):
                    plan = ALL[int(step.split(':')[1])]
                    return (K-len(prefix))*batch('P',(s,g),plan)
                a = (s,g,s*g)['ABC'.index(step)]
                return sum(p*traverse(prefix+('+' if a*t[0]>0 else '-'),s,g)
                           for t,p in slips('D' if step=='A' else 'P',1))
            val = sum(traverse('',s,g) for s,g in product(Z,repeat=2))/4
            assert val == Q(row['total'])
            calls += 1
    return calls


def sample(size=100000):
    # P, K=24. Independent calibration error, then 132 actual B/C lifts.
    rng = np.random.default_rng(952412)
    s,g = rng.choice(Z, (2,size))
    read_g = g*np.where(rng.integers(8,size=size)==0,-1,1)
    correct = np.full(size,66)
    for i in range(132):
        sign = s if i<66 else 1
        target = g*sign*np.where(rng.integers(8,size=size)==0,-1,1)
        correct += (target == sign*read_g)
    # Total variance = binomial conditional variance + variance of the conditional means.
    var = Q(132*7,64) + Q(7,64)*99**2
    return dict(seed=952412, campaigns=size, trials_per_campaign=198,
                observed_mean=float(correct.mean()), se=float(var/size)**0.5,
                exact_variance=str(var), exact_mean='1353/8')


def main():
    front = read('spin_learning95.json')
    variable = read('spin_policy95.json')
    counts = 0
    totals = {}
    for law,rows in front['laws'].items():
        totals[law] = {}
        for route in ('none','F','G','FG'):
            diag = rows['diagnostics']['24'][route]
            n = diag['observations']
            val = witness(law,route,n,24)
            assert val == Q(diag['total'])
            assert val == Q(variable[law]['24'][route]['total'])
            assert 21*n + 12*(24-n) + 3 + 9*(24-n) == 507
            assert 12*n + 12*(24-n) + 3 == 291
            totals[law][route] = str(val)
            counts += 1
    out = {'K24_cases':counts,'K24_totals':totals,'unloading_books':check_unload(),
           'probability_trees':check_optional(variable),'numerical_experiment':sample()}
    print(out)
    Path(__file__).with_suffix('.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')


if __name__ == '__main__':
    main()
