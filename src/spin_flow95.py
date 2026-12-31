# SPDX-FileCopyrightText: 2026 理想物理学习机研究项目
# SPDX-License-Identifier: LicenseRef-MITNC-1.0

"""Round 95. Exact finite checks for continuous-flow identification examples.
Only Python standard library. No floating point for comparisons or certificates.
"""
from fractions import Fraction as Q
from itertools import product, combinations
from collections import defaultdict
from math import comb
from pathlib import Path
import json

if not __debug__:
    raise RuntimeError("Enable assertions")

def wheel():
    worlds=list(product(range(4), (1,-1)))
    def phase(m,s,k):
        return (m+s*k)%4
    counts=defaultdict(int)
    for mask in range(1,256):
        time=[i for i in range(8) if (mask>>i)&1]
        data=defaultdict(list)
        for m,s in worlds:
            data[tuple(phase(m,s,t) for t in time)].append((m,s))
        full=len(set(t%2 for t in time))==2
        assert len(data)==(8 if full else 4)
        for history,pairs in data.items():
            nxt={phase(m,s,time[-1]+1) for m,s in pairs}
            assert len(nxt)==(1 if full else 2)
            if full:
                i,j=next((i,j) for i,j in combinations(range(len(time)),2)
                         if (time[j]-time[i])%2)
                sign=(history[j]-history[i])*(time[j]-time[i])%4
                assert sign==pairs[0][1]%4
        counts['unique' if full else 'alias']+=1
    # Errors are measured in revolutions. The quarter-turn separation needs <1/8.
    jitter=Q(1,16)   # units of one nominal sample period
    sensor=Q(1,32)
    aperture=Q(1,8)-jitter/4-sensor
    assert aperture==Q(5,64)>0
    return dict(worlds=len(worlds),nonempty_masks=len(range(1,256)),
                sample_classes=dict(counts),margin_in_turns=str(aperture))

def det3(a,b,c):
    return (a[0]*(b[1]*c[2]-b[2]*c[1])-a[1]*(b[0]*c[2]-b[2]*c[0])
            +a[2]*(b[0]*c[1]-b[1]*c[0]))

def rank_check():
    # For a stationary reference and binary control directions in R^3.
    vectors=[v for v in product((0,1),repeat=3) if sum(v)]
    nnull=0
    for mask in range(128):
        U=[v for j,v in enumerate(vectors) if mask>>j&1]
        full=any(det3(*xyz) for xyz in combinations(U,3))
        null=next((z for z in product((-1,0,1),repeat=3)
                    if any(z) and all(sum(a*b for a,b in zip(z,u))==0 for u in U)),None)
        assert full==(null is None)
        if not full:nnull+=1
    return dict(designs=128,rank_deficient=nnull,spanning=128-nnull)

def readout():
    eps=Q(1,4)
    margin=min(s*(b+3*s*(1-j)+e)
               for b,s,j,e in product((-1,1),(-1,1),(Q(0),Q(1,8)),(-eps,eps)))
    assert margin==Q(11,8)
    assert 1-eps==Q(3,4)>0
    return dict(parked_margin='3/4',moving_margin=str(margin))

def sampled_jump():
    # q0=2/8, q1=3/8; no unverified float likelihoods.
    rates=[]
    for n in range(148):
        vals=[(2**k*6**(n-k),3**k*5**(n-k)) for k in range(n+1)]
        rates.append(Q(sum(comb(n,k)*max(u,v) for k,(u,v) in enumerate(vals)),2*8**n))
        if n==89:
            assert all((v>u if k>=28 else u>v) for k,(u,v) in enumerate(vals))
    assert all(a<=b for a,b in zip(rates,rates[1:]))
    out={}
    for t,m in ((Q(4,5),39),(Q(9,10),89),(Q(19,20),147)):
        assert next(j for j,p in enumerate(rates) if p>=t)==m
        out[str(t)]=dict(transitions=m,readings=m+1,before=str(rates[m-1]),at=str(rates[m]))
    # All possible residual response functions after 28 transitions.
    patterns={tuple(k+(last!=next_bit)+tail>=28
                    for next_bit in (0,1) for tail in range(61))
              for k in range(29) for last in (0,1)}
    assert len(patterns)==57
    return dict(thresholds=out,memory_states_for_89_intervals=len(patterns))

def command(task,bits):
    b=bits&1
    return (bits^15) if task=='A' else ((bits>>1)^(7*b))

def transfer(b,L):
    # 0=raised power store, 1=positive delivery, 2=negative delivery.
    if L==0:return 0,1+b
    if b==0:return L-1,0
    return b,L

def machine(task,bits,mask):
    n=4 if task=='A' else 3
    k=(mask>>1).bit_count()
    c=mask&1
    # Each single-axis pulse is followed by exact reverse stroke.
    z=0
    for i in range(3):
        if not mask>>(i+1)&1:continue
        rod=1-2*(bits&1)
        speed=3*(1-2*((bits>>(i+1))&1))
        rod+=speed
        z^=int(rod<0)<<(i+1 if task=='A' else i)
        rod-=speed
        assert rod==1-2*(bits&1)
    if task=='A':
        z^=(bits&1)*c
        toggle=15
    else:
        # Parked reference acts only as external control on the joint gate.
        toggle=(mask>>1)*(bits&1)*c
    assert sorted(t^toggle for t in range(1<<n))==list(range(1<<n))
    z^=toggle
    delivered=0
    for i in range(n):
        pre=(z>>i)&1
        post,L=transfer(pre,0)
        delivered|=(L-1)<<i
        z^=(post^pre)<<i
    assert z==0
    return delivered

def exact_value(task):
    n=4 if task=='A' else 3
    goals=[command(task,v) for v in range(16)]
    assert len(set(goals))==1<<n
    for bit,L in product(range(2),range(3)):
        assert transfer(*transfer(bit,L))==(bit,L)
    loss={}
    for err in range(1<<n):
        pd=sum((n-(err^flip).bit_count())*7**(n-flip.bit_count()) for flip in range(1<<n))
        worst=min(n-(err^flip).bit_count() for flip in [0]+[1<<i for i in range(n)])
        loss[err]=(Q(n-err.bit_count()),Q(pd,8**n),Q(worst))
    by_count={}
    for mask in range(16):
        c,k=mask&1,(mask>>1).bit_count()
        cells=defaultdict(list)
        for bits in range(16):cells[bits&mask].append(bits)
        a=c+k
        m=n-a
        assert len(cells)==2**a
        if task=='A':
            theory=(Q(n+a,2),Q(n,2)+Q(3*a,8),Q(n+a,2)-1+(Q(1,2**n) if not a else 0))
        else:
            pzero=Q(1,2**n) if k==0 else (0 if c else Q(1,2**(n-k+1)))
            theory=(Q(n+c*k,2),Q(n,2)+Q(3*c*k,8),Q(n+c*k,2)-1+pzero)
        for cell in cells.values():
            answers={machine(task,bits,mask) for bits in cell}
            assert len(answers)==1
            pred=answers.pop()
            for law in range(3):
                values=[sum(loss[cmd^goals[bits]][law] for bits in cell)/len(cell)
                        for cmd in range(1<<n)]
                assert max(values)==values[pred]==theory[law]
        key='reference_%d_probes_%d'%(c,k)
        row=dict(observations=a,actuations=k,stroke_segments=2*k,ticks=2*k+c+n+2,
                 work=2*k+c+3*n+2,stored_bits_before_lift=a if task=='A' else k,
                 scores=dict(zip('DPU',map(str,theory))))
        assert by_count.setdefault(key,row)==row
    return dict(task=task,required_retained_states=len(set(goals)),allocation=by_count)

def main():
    data=dict(rotor=wheel(),linear_rank=rank_check(),finite_probe=readout(),binary_jump=sampled_jump(),
              absolute=exact_value('A'),relative=exact_value('B'))
    for t in ('absolute','relative'):
        print(t)
        for k,row in data[t]['allocation'].items():print(k,row['scores'])
    print(data['rotor'],data['linear_rank'])
    Path(__file__).with_suffix('.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf8')

if __name__=='__main__':main()
