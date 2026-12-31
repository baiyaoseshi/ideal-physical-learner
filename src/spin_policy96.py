# SPDX-FileCopyrightText: 2026 理想物理学习机研究项目
# SPDX-License-Identifier: LicenseRef-MITNC-1.0

"""Round 96. Exact Bellman solver for a shared rotor with paid binary outcomes.
All comparisons use integers. A state retains exact reduced likelihoods.
"""
import json
from fractions import Fraction as Q
from functools import lru_cache
from itertools import product
from math import comb, gcd
from pathlib import Path

if not __debug__:
    raise RuntimeError("Run with assertions enabled")

SIGNS = (1, -1)
WORLDS = tuple((s, g, s*g) for s, g in product(SIGNS, repeat=2))
ROOT = (1,)*4
MASKS = sorted((m for m in product(range(2), range(4), range(4)) if any(m)),
               key=lambda m:(sum(m), -m[0], -m[1]))
CAL = ((1,0,0), (0,1,0), (0,0,1))
BOARDS = 8


@lru_cache(None)
def gain(law, w):
    """Return 8 times unnormalised score. Relaxation permits all eight signs."""
    def score(d):
        total = 0
        for p,h in zip(w,WORLDS):
            a,b,c = (int(i==j) for i,j in zip(d,h))
            total += p*3*(8*(a+b+c) if law=='D' else 8*a+2+6*(b+c))
        return total
    v,d = max((score(d),d) for d in WORLDS)
    assert v == max(score(d) for d in product(SIGNS, repeat=3))
    return v, d


@lru_cache(None)
def branches(law, w, mask):
    """Statistical children. Only counts of positive actual targets matter."""
    out = []
    for obs in product(*(range(q+1) for q in mask)):
        multiplicity = 1
        for n,p in zip(mask,obs):
            multiplicity *= comb(n,p)
        a = []
        for i,h in enumerate(WORLDS):
            z = w[i]
            for j,(n,t) in enumerate(zip(mask,obs)):
                same = t if h[j]==1 else n-t
                if j==0 or law=='D':
                    z *= 8**n if same==n else 0
                else:
                    z *= 7**same
            a.append(z)
        factor = gcd(*a)
        if factor:
            out.append((factor*multiplicity,tuple(v//factor for v in a),obs))
    assert sum(f*sum(v) for f,v,_ in out)==sum(w)*8**sum(mask)
    return tuple(out)


class Machine:
    def __init__(self,law,credits=3,limit=8,updates=8,ports=(1,3,3)):
        self.law = law
        self.c = credits
        self.limit = limit
        self.packets = min(updates,limit)
        self.masks = [v for v in MASKS if all(x<=y for x,y in zip(v,ports))]
        # Scale in each node = sum(weights)*8**(free_pins+1).
        self.run = lru_cache(None)(self._run)
        self.cal = lru_cache(None)(self._cal)

    def _run(self,units,r,w,m):
        n = units//self.c
        g,_ = gain(self.law,w)
        slot = g*8**r
        best = (n*slot, ())
        if n<=1 or r==0 or not m:
            return best
        for mask in self.masks:
            k = sum(mask)
            if k>r or units < 2*self.c+k:
                break
            val = slot + sum(f*self.run(units-self.c-k,r-k,v,min(m-1,r-k))[0]
                             for f,v,_ in branches(self.law,w,mask))
            if val>best[0]:
                best = (val,mask)
        return best

    def _cal(self,units,r,w,m):
        best = (self.run(units,r,w,m)[0], ())
        if r and units>=2*self.c:
            for mask in CAL:
                v = sum(f*self.cal(units-self.c,r-1,z,min(m,r-1))[0]
                        for f,z,_ in branches(self.law,w,mask))
                if v>best[0]:
                    best = (v,mask)
        return best

    def optimum(self,k,route='both',slack=0,tree=False):
        assert route in ('blind','cal','live','both')
        assert 0<=slack<self.c
        w,u,r = ROOT,k*self.c+slack,self.limit
        m = self.packets if route in ('live','both') else 0
        stage = route in ('cal','both')
        fun = self.cal if stage else self.run
        raw, mask = fun(u,r,w,m)
        val = Q(raw,4*8**(r+1))
        if not tree:
            return val
        nodes = {}
        def trace(stage,u,r,w,m):
            index = str((stage,u,r,w,m))
            if index in nodes:
                return index
            fun = self.cal if stage else self.run
            value, mask = fun(u,r,w,m)
            if stage and not mask:
                return trace(False,u,r,w,m)
            _,d = gain(self.law,w)
            node = dict(phase='trial' if stage else 'production',units=u,free=r,weights=w,
                        value=Q(value,sum(w)*8**(r+1)),mask=mask,action=None if stage else d,
                        batches=0 if stage else (1 if mask else u//self.c),children={})
            nodes[index] = node
            if mask:
                rem = r-sum(mask)
                units = u-self.c-(0 if stage else sum(mask))
                for f,v,obs in branches(self.law,w,mask):
                    node['children'][''.join(map(str,obs))] = trace(stage,units,rem,v,min(m-int(not stage),rem))
            return index
        root = trace(stage,u,r,w,m)
        return dict(total=val,root=root,states=nodes)

    def clear(self):
        self.cal.cache_clear()
        self.run.cache_clear()


def brief(sol):
    start = sol['states'][sol['root']]
    return str(sol['total']),start['phase'],start['mask'],len(sol['states'])

def cases():
    data = {'worlds': WORLDS, 'base_K':24, 'costs':{1:(12,21),2:(6,10),3:(4,7),4:(3,5),6:(2,3)}}
    assert all(12==c*t and c*w<=21 for c,(t,w) in data['costs'].items())
    rows = {}
    for law in 'DP':
        rows[law]={}
        for c in data['costs']:
            a=Machine(law,c)
            two=Machine(law,c,updates=1)
            b={route:a.optimum(24,route,tree=True) for route in ('blind','cal','live','both')}
            vals={k:v['total'] for k,v in b.items()}
            one=two.optimum(24,'live',tree=True)
            assert vals['both']>=max(vals['live'],vals['cal'])>=vals['blind']
            assert vals['live']>=one['total']
            assert vals['cal']==(198 if law=='D' else Q(1353,8))
            if law=='D':
                assert vals['live']==(Q(405,2) if c>=2 else Q(387,2))
            print(law,c,' '.join(map(str,vals.values())),one['total'],flush=True)
            rows[law][c]=dict(totals=vals,once=one,policies=b)
            if c==3:
                rows[law][c]['horizon']={k:{tag:a.optimum(k,tag) for tag in ('blind','cal','live','both')}
                                       for k in range(1,33)}
            a.clear()
            two.clear()
    assert rows['P'][3]['totals']['both']==Q(742647,4096)
    assert rows['P'][2]['totals']['both']>rows['P'][2]['totals']['live']
    for c in (2,3):
        row=rows['P'][c]
        a=Machine('P',c)
        row['strict_mix_at']=[]
        for k in range(1,33):
            v={tag:a.optimum(k,tag) for tag in ('cal','live','both')}
            if v['both']>max(v['cal'],v['live']):
                row['strict_mix_at'].append(k)
        print('Mixed P',c,row['strict_mix_at'],flush=True)
        a.clear()
    data['laws']=rows
    data['ports']={}
    for name,masks in dict(A=(1,0,0),B=(0,3,0),BC=(0,3,3),AB=(1,3,0)).items():
        data['ports'][name]={}
        for law in 'DP':
            a=Machine(law,ports=masks)
            data['ports'][name][law]=a.optimum(24,'live',tree=True)
            a.clear()
    data['pins']={}
    for r in range(9):
        a=Machine('P',limit=r)
        data['pins'][r]={tag:a.optimum(24,tag) for tag in ('cal','live','both')}
        a.clear()
    return data


if __name__=='__main__':
    out=cases()
    Path(__file__).with_suffix('.json').write_text(json.dumps(out,default=str,indent=2)+'\n',encoding='utf-8')
