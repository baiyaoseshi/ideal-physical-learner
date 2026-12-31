# SPDX-FileCopyrightText: 2026 理想物理学习机研究项目
# SPDX-License-Identifier: LicenseRef-MITNC-1.0

"""Round 96. Certificates for the adversarial shared-rotor bounds.
Pair worlds until crossing a resource threshold. No probability on reversals.
"""
import json
from pathlib import Path
from fractions import Fraction as Q
from itertools import product,combinations
from functools import lru_cache

if not __debug__:
    raise RuntimeError('Assertions must be on')
S=(1,-1)
H=tuple((s,g,s*g) for s,g in product(S,repeat=2))
D=tuple(product(S,repeat=3))
MASKS=tuple(product(range(2),range(4),range(4)))
K=24


@lru_cache(None)
def paths(k):
    if k==0:
        return ((1,1,1),)
    return tuple(tuple(-1 if i==a else 1 for i in range(3)) for a in (-1,0,1,2))


def local(h,d,m):
    """Min score at individual groups and at common raw target prefixes."""
    sets=[]
    for k in range(3):
        table={}
        for path in paths(k):
            y=tuple(t*h[k] for t in path)
            v=sum(t==d[k] for t in y)
            key=y[:m[k]]
            table[key]=min(table.get(key,4),v)
        sets.append(table)
    return sets


def common_check():
    counts=0
    for i,j in combinations(range(4),2):
        a,b=H[i],H[j]
        for d in D:
            for m in MASKS:
                if sum(m)>3 or any(m[k]==3 and a[k]!=b[k] for k in (1,2)):
                    continue
                if m[0] and a[0]!=b[0]:
                    continue
                x,y=local(a,d,m),local(b,d,m)
                blind=sum(min(t.values()) for t in x+y)
                united=sum(min(p[u]+q[u] for u in p.keys()&q.keys())
                           for p,q in zip(x,y))
                assert blind<=10
                assert united<=blind+int(2 in m)
                counts+=1
    return counts


def cal_trace(h,seq):
    flip=True
    record=[]
    for k in seq:
        if k and flip:
            record.append(-h[k])
            flip=False
        else:
            record.append(h[k])
    return tuple(record)


def cal_check():
    checks=0
    for n in (1,2,3):
        for seq in product(range(3),repeat=n):
            for a in H:
                y=cal_trace(a,seq)
                partners=[]
                for b in H:
                    if a==b or (n<=2 and a[0]!=b[0]):
                        continue
                    cost=sum((1 if k else 2)*(x!=b[k]) for x,k in zip(y,seq))
                    if cost<=1:
                        partners.append(b)
                assert partners
                checks+=1
    return checks


def worst(h,d):
    return sum(min(tab.values()) for tab in local(h,d,(0,0,0)))


def actual(c,kind):
    # Units are read credits. Full capacity is K*c after three header ticks.
    n,q={'blind':(0,0),'cal':(4,0),'live':(0,4),'mix':(1,3)}[kind]
    t,w={1:(12,21),2:(6,10),3:(4,7),4:(3,5),6:(2,3)}[c]
    p=K-n-(q+c-1)//c
    T,W=3+12*(n+p)+t*q,3+21*(n+p)+w*q
    assert T<=291 and W<=507 and n+q<=8
    results=[]
    for h in H:
        s,g,z=h
        if kind=='blind':
            val=worst(h,(1,1,1))*p
        elif kind=='cal':
            for eta in paths(1):
                assert sum(g*x for x in eta)*g>0
            val=p*worst(h,h)
        else:
            d=(s,1,s) if n else (1,1,1)
            scores=[]
            for b,zeta in product(paths(1),paths(2)):
                targets=((s,)*3,tuple(g*x for x in b),tuple(z*x for x in zeta))
                outcomes=[tuple(int(x==a) for x in y) for a,y in zip(d,targets)]
                ss=s if n else d[0]*(2*outcomes[0][0]-1)
                gg=1 if sum(d[1]*(2*x-1) for x in outcomes[1])>0 else -1
                assert (ss,gg)==(s,g)
                scores.append(sum(map(sum,outcomes))+(p-1)*worst(h,(ss,gg,ss*gg)))
            val=min(scores)
        results.append(val)
    return dict(by_world=results,total=Q(sum(results),4),n=n,q=q,p=p,T=T,W=W,
                lifts=9*p,loss=W-9*p)


def certify():
    out={'pair_local_tests':common_check(),'calibration_prefixes':cal_check(),'K':K,'costs':{}}
    assert all(sum(worst(h,d) for h in H)==14 for d in D)
    for c in (1,2,3,4,6):
        d={tag:actual(c,tag) for tag in ('blind','cal','live','mix')}
        h=(4+c-1)//c
        # Crossing four read bits on some paired paths, or never crossing.
        # Compare the tail AFTER the first batch for each pair separately.
        target=7*(K-h-1)
        assert 5+Q(1,2)+7*(K-h-2)<=target
        assert 5*(K-2)+Q(1,2)<=target
        assert d['live']['total']==Q(7,2)+target
        # K=24: no unobserved machine random source. The c=1 case is a
        # contradiction if one world's guarantee exceeded the given bound.
        if c==1:
            assert 10*(K-1)+1+2*7*(K-1)<4*d['cal']['total']
            ceiling=d['cal']['total']
        else:
            ceiling=max(7*(K-3),5*(K-1)+Q(1,2),5+7*(K-3) if c>=3 else 0)
        ceiling=max(ceiling,d['live']['total'])
        feasible=max(v['total'] for v in d.values())
        assert ceiling==feasible
        out['costs'][c]=dict(both=ceiling,**d)
        print(c,[str(v['total']) for v in d.values()],str(ceiling))
    return out


if __name__=='__main__':
    data=certify()
    Path(__file__).with_suffix('.json').write_text(json.dumps(data,default=str,indent=2)+'\n',encoding='utf-8')
