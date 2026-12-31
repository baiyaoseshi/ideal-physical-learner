# SPDX-FileCopyrightText: 2026 理想物理学习机研究项目
# SPDX-License-Identifier: LicenseRef-MITNC-1.0

"""Round 94: a seven-cell reversible physical observer, with two binary forks.
All permutations, paths, resets and full score distributions are checked exactly.
Run from the project root with python -B src/spin_adaptive94.py
"""
from fractions import Fraction as Q
from pathlib import Path
from collections import Counter
from itertools import product, permutations
from math import comb
import json

if not __debug__:
    raise RuntimeError("Keep assertions enabled")

def bit(n,k):
    return n >> k & 1

def parity(u):
    v=0
    for i,col in enumerate((3,5,6,7)):
        if bit(u,i):v^=col
    return v

def tag(u):
    n=0
    for i in range(4):
        if bit(u,i):n^=i+1
    return n

C=[u+(parity(u)<<4) for u in range(16)]
assert min((x^y).bit_count() for x in C for y in C if x!=y)==3
def label(w):
    q=[i for i,c in enumerate(C) if (c^w).bit_count()<=1]
    assert len(q)==1
    return q[0]

# D=0,1,3,5,7 on the five physical outputs. A total permutation is needed
# also on the other three values. All variables stored on the same 7 cells.
EDGE=(0,1,12,2,10,4,9,8)
HASH=(0,1,7,2,6,3,5,4)
assert sorted(HASH)==list(range(8)) and all(HASH[d]==tag(EDGE[d]) for d in range(8))
def math_gate(s):
    u,d=s&15,s>>4
    m=u^EDGE[d]
    return m|((HASH[d]^tag(m))<<4)

def address(t,s):
    # 0..6 are the only accessible source pins. -1 denotes the internal gate.
    r=s>>4
    if t in range(4):return t
    if t==4:return 4
    if t==5:return 6 if r&2 else 5
    if t==6:return 6 if r&1 else 4
    if t==7:return 5
    if t==8:return -1
    return t-9

def operation(t,s,b):
    """b is one literal raw pin (or None). Pin selection is made before contact."""
    if t<4:return s^(b<<t)
    if t==8:return math_gate(s)
    if t>8:return s^(((t-8)*b)<<4)
    u,r=s&15,s>>4
    pin=address(t,s)
    v=b^bit(parity(u),pin-4)
    if t==4:r^=v*2
    elif t==5:r^=v
    elif t==6:r^=v*(4 if r&1 else 2)
    elif t==7:
        if r in (0,1):r^=v
        elif r in (3,7):r^=(1-v)*4
    return u|(r<<4)

def step(w,t,s):
    a=address(t,s)
    return operation(t,s,None if a<0 else bit(w,a))

def verify_gates():
    gates=[]
    for t in range(13):
        perm=[]
        for b in [0,1]:
            arr=[operation(t,s,None if t==8 else b) for s in range(128)]
            assert sorted(arr)==list(range(128))
            assert all(address(t,r)==address(t,s) for s,r in enumerate(arr))
            perm.append(arr)
        addrs=[address(t,s) for s in range(128)]
        for w in range(128):
            # Permutation on all machine states even on unreachable branches.
            T=[step(w,t,s) for s in range(128)]
            assert sorted(T)==list(range(128))
            inv=[0]*128
            for i,j in enumerate(T):inv[j]=i
            assert all(inv[j]==i for i,j in enumerate(T))
        # Explicit reversible address ancilla. 0=home and pin+1=on contact.
        for s,h,b in product(range(128),range(8),range(2)):
            pin=addrs[s]+1
            head=h^pin
            # Outside h=0: act only if the head is where the selector wants it.
            new=perm[b][s] if head==pin else s
            assert head^(addrs[new]+1)==h
        gates.append(dict(slot=t+1,address_1based=[a+1 for a in addrs],
                          bit_zero=perm[0],bit_one=perm[1]))
    return gates

def reversible_lift(b,status):
    # 0: charged on ground, 1: left up, 2: right up
    if status==0:return 0,1+b
    if b==0:return status-1,0
    return b,status

def deliver(y):
    for b,L in product(range(2),range(3)):
        assert reversible_lift(*reversible_lift(b,L))==(b,L)
    s=y
    out=C[y]&112
    for i in range(4):
        m,L=reversible_lift(bit(s,i),0)
        s=(s&~(1<<i))|(m<<i)
        out|=(L-1)<<i
    assert s==0 and out==C[y]
    return out

def full_paths():
    traces=[]
    counts=Counter()
    for w in range(128):
        s=0; states=[0]; pins=[]
        for t in range(13):
            a=address(t,s)
            s=step(w,t,s)
            if a>=0:pins.append(a+1)
            states.append(s)
            if t==8:assert (s>>4)==tag(w&15)
        assert len(pins)==12 and len(set(pins))<=7
        assert s==label(w)
        if w==C[s]:
            assert sorted(pins)==[1,1,2,2,3,3,4,4,5,5,6,6]
        counts[tuple(pins[5:7])]+=1
        traces.append(dict(word=w,states=states,contacts=pins,label=s))
    assert sorted(counts.values())==[32]*4
    return traces,{str(k):v for k,v in counts.items()}

def fixed12(w):
    # Z X Y Z with X,Y ignored if z=0. Ideal code otherwise.
    u=w&15
    x,y,z=[bit((w>>4)^parity(u),k) for k in range(3)]
    return u if not z else label(w)

def score(fn):
    count=Counter()
    outputs=[deliver(y) for y in range(16)]
    for w in range(256):
        m=fn(w&127)
        for y,out in enumerate(outputs):
            count[w^out]+=1+112*(m==y)
    assert sum(count.values())==256*128
    freq={law:[0]*9 for law in "DPU"}
    for err,n in count.items():
        freq["D"][8-err.bit_count()]+=n
        freq["U"][min(8-(err^b).bit_count() for b in (0,1,2,4,8,16,32,64,128))]+=n
        for b in range(256):
            freq["P"][8-(err^b).bit_count()]+=n*7**(8-b.bit_count())
    result={}
    for law,a in freq.items():
        den=256*128*(8**8 if law=="P" else 1)
        assert sum(a)==den
        p=[Q(v,den) for v in a]
        result[law]=dict(mean=str(sum(i*v for i,v in enumerate(p))),
                         at_least_6=str(sum(p[6:])),all=str(p[-1]),pmf=list(map(str,p)))
    return result

def witnesses():
    # Verify full spheres and every ordered pair of center-neighbor flips.
    check=0
    for m,c in enumerate(C):
        assert sum(label(w)==m for w in range(128))==8
        for i,j in permutations(range(7),2):
            assert label(c^(1<<i))==label(c^(1<<j))==m
            assert label(c^(1<<i)^(1<<j))!=m
            check+=1
    return check

def trace_cube():
    rows=[]
    for x,y,z in product(range(2),repeat=3):
        w=(x+2*y+4*z)<<4
        s=0
        pins=[];r=[]
        for t in range(4,8):
            pins.append("xyz"[address(t,s)-4])
            s=step(w,t,s)
            r.append(s>>4)
        assert math_gate(s)==label(w)
        rows.append(dict(xyz=f'{x}{y}{z}',route=''.join(pins),R=r,m=label(w)))
    return rows

def frontiers():
    rows=[]
    # Charges per non-fixed address slot; common ordinary slot paid in full.
    for dt,de in [(0,0),(Q(1,4),Q(1,4)),(Q(1,2),Q(1,2)),
                   (Q(3,4),Q(3,4)),(0,1),(1,0)]:
        t=23+2*dt; e=39+2*de
        rows.append(dict(extra_time=str(dt),extra_fuel=str(de),T=str(t),W=str(e),
            heat=str(e-8),beats_fixed_in_both=(t<24 and e<40)))
    return rows

def main():
    gates=verify_gates()
    paths,route_counts=full_paths()
    cube=trace_cube()
    results={name:score(fn) for name,fn in (
        ("adaptive12",lambda w:paths[w]["label"]),("fixed13",label),
        ("fixed12_example",fixed12),("direct4",lambda w:w&15))}
    assert results['adaptive12']==results['fixed13']
    assert [results['adaptive12'][law]['mean'] for law in "DPU"]==["403/64","1465/256","10849/2048"]
    assert Counter((w^C[fixed12(w)]).bit_count() for w in range(128))=={0:16,1:96,2:16}
    print(cube)
    print(route_counts)
    for name,rows in results.items():print(name,[(r['mean'],r['at_least_6']) for r in rows.values()])
    result=dict(centers=C,cube=cube,pin_pair_counts=route_counts,full_sphere_witnesses=witnesses(),
        gates_checked_for_all_words=13*128,permutation_entries_checked=13*128**2,
        prices=frontiers(),scores=results,trajectories=paths,gates=gates)
    Path(__file__).with_suffix('.json').write_text(json.dumps(result,indent=1)+'\n',encoding='utf8')
if __name__=="__main__":main()
