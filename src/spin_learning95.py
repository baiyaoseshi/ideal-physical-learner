# SPDX-FileCopyrightText: 2026 理想物理学习机研究项目
# SPDX-License-Identifier: LicenseRef-MITNC-1.0

"""Round 95. Exact finite calibration trees versus a physical open-loop witness.
No floating point in the optimization. Run with python -B -W error.
"""
from fractions import Fraction as Q
from collections import Counter
from functools import lru_cache
from itertools import combinations,product
from math import comb
from pathlib import Path
import json

if not __debug__:raise RuntimeError('Assertions must be on')
N=8
SIGNS=(1,-1)
H=tuple((s,g,s*g) for s,g in product(SIGNS,repeat=2))
D=tuple(product(SIGNS,repeat=3))
BOOK=tuple(a for m in range(1,5) for a in combinations(range(8),m))
IDS={m:[i for i,c in enumerate(BOOK) if len(c)==m] for m in range(1,5)}
MATCH=tuple(tuple(tuple(int(x==y) for x,y in zip(d,h)) for h in H) for d in D)
def value(law,d,i):
    a,b,c=MATCH[d][i]
    if law=='D':return 3*(a+b+c)
    if law=='P':return 3*(8*a+2+6*(b+c)) # numerator /8
    return 3*a+2*(b+c)
def datum(law,k,i,x):
    ok=int(H[i][k]==x)
    return 8*ok if k==0 or law=='D' else 1+6*ok
@lru_cache(None)
def err(m):
    if not m:return Q(1,2)
    return sum(Q(comb(m,b)*7**(m-b),8**m)*(1 if 2*b>m else Q(1,2) if 2*b==m else 0)
              for b in range(m+1))
def bias(law,m):
    if law=='P':return 1-2*err(m)
    return int(m>=(3 if law=='U' else 1))
base={'D':Q(9,2),'P':Q(9,2),'U':Q(7,2)}
mult={'D':Q(3),'P':Q(9,4),'U':Q(2)}
@lru_cache(None)
def fixed_values(law,n):
    b=base[law];a=mult[law]
    return {'none':b,'F':b+(Q(3,2) if n else 0),
            'G':b+a*bias(law,n)/2,
            'FG':b+Q(3,2)+a*bias(law,n-1) if n else b}

@lru_cache(None)
def update(law,b,k,x):
    return tuple(p*datum(law,k,i,x) for i,p in enumerate(b))

@lru_cache(None)
def tree(law,n,b,mode):
    # Each output of this vector corresponds to a fixed set of response triples.
    if n==0:
        vals=[sum(p*value(law,j,i) for i,p in enumerate(b)) for j in range(8)]
        return tuple(max(vals[j] for j in c) for c in BOOK)
    cs=[]
    for k in (range(3) if mode=='any' else [1]):
        a,z=[tree(law,n-1,update(law,b,k,x),mode) for x in SIGNS]
        cs.append(tuple(i+j for i,j in zip(a,z)))
    return tuple(map(max,zip(*cs)))

@lru_cache(None)
def id_tree(law,n,b):
    if n==0:return max(b)
    return max(sum(id_tree(law,n-1,update(law,b,k,x)) for x in SIGNS) for k in range(3))

def bd(law):
    data={}
    for n in range(N+1):
        init=(1,)*4
        full=tree(law,n,init,'any')
        if n==0:given=full
        else:
            a,z=[tree(law,n-1,update(law,init,0,x),'B') for x in SIGNS]
            given=[i+j for i,j in zip(a,z)]
        div=4*8**(n+(law=='P'))
        plans={}
        for m,idx in IDS.items():
            u=max(full[i] for i in idx)
            v,i=max((given[i],i) for i in idx)
            assert u==v
            plans[m]=(Q(v,div),BOOK[i])
        assert plans[4][0]==fixed_values(law,n)['FG']
        rec=Q(id_tree(law,n,init),4*8**n)
        assert rec==(Q(1,4) if not n else (1+bias(law,n-1))/2)
        data[n]=dict(caps=plans,pair_identification=rec)
    tree.cache_clear();id_tree.cache_clear();update.cache_clear()
    return data

# U: take the worst allowed path for each complete underlying sign pair FIRST.
# A vector has one component for each of the four underlying worlds.
def maxima(vectors):
    keep=[]
    for row in sorted(set(vectors),key=lambda x:(sum(x),x),reverse=True):
        if not any(all(x>=y for x,y in zip(big,row)) for big in keep):keep.append(row)
    return tuple(keep)

def u_tree(book):
    @lru_cache(None)
    def work(n,used,order):
        if n==0:
            return maxima(tuple(value('U',j,i) if v<2 else 7 for i,v in enumerate(used)) for j in book)
        choices=[]
        for k in ((0,1,2) if order=='any' else [int(order[0])]):
            branches=[]
            for x in SIGNS:
                nxt=tuple(min(2,u+(2 if k==0 else 1)*(x!=h[k])) for h,u in zip(H,used))
                branches.append(work(n-1,nxt,'any' if order=='any' else order[1:]))
            choices.extend(tuple(map(min,a,b)) for a in branches[0] for b in branches[1])
        return maxima(choices)
    return work

def bu():
    data={}
    many=u_tree(tuple(range(8)))
    init=(0,)*4
    for n in range(5):
        overall=many(n,init,'any')
        assert Q(max(map(sum,overall)),4)==fixed_values('U',n)['FG']
        plans={}
        for m,idx in IDS.items():
            cand=[]
            for i in idx:
                book=BOOK[i]
                # n>=4 perfect input is attainable. n<=3 bounded by all outputs.
                f=u_tree(book)
                rows=f(n,init,('0'+'1'*(n-1)) if n else '')
                v=max(map(sum,rows))
                upper=sum(max(value('U',j,k) for j in book) for k in range(4))
                cand.append((v,i,upper))
            v,i,_=max(cand)
            assert v==min(max(a[2] for a in cand),max(map(sum,overall)))
            plans[m]=(Q(v,4),BOOK[i])
        data[n]=dict(caps=plans,front=list(overall),pair_guaranteed=n>=4)
    for n in range(5,N+1):data[n]=dict(caps=data[4]['caps'],pair_guaranteed=True)
    return data

def optimal(law,K,cap,route):
    if str(route).startswith('M'):
        tab=[cap[n]['caps'][int(route[1])][0] for n in range(N+1)]
    else:tab=[fixed_values(law,n)[route] for n in range(N+1)]
    val,n=max(((K-n)*tab[n],-n) for n in range(min(K,N+1)))
    return {'observations':-n,'per_batch':tab[-n],'total':val}
def full_run(law,cap):
    routes=['none','F','G','FG','M1','M2','M3','M4']
    cross={}
    switch=[]
    for K in range(1,1001):
        r={tag:optimal(law,K,cap,tag) for tag in routes}
        assert r['M4']==r['FG'] and r['M1']==r['none']
        z=r['FG']['observations']
        if not switch or z!=switch[-1][1]:switch.append([K,z])
        for h,l in [('F','none'),('G','none'),('FG','F'),('FG','none'),('FG','G')]:
            if r[h]['total']>r[l]['total']:cross.setdefault(h+'_beats_'+l,K)
    return dict(frontier=switch,first_strict=cross,
          diagnostics={K:{tag:optimal(law,K,cap,tag) for tag in routes} for K in (4,5,8,12,24,48,64,128,512)})

def main():
    out={'laws':{},'truth':H,'actuation_book':D,'trial_limit':N}
    for law in 'DPU':
        c=bu() if law=='U' else bd(law)
        r=full_run(law,c)
        out['laws'][law]=dict(by_depth=c,**r)
        print(law,r['frontier'],r['first_strict'])
        for K in [24,128]:
            print(K,[(t,x['observations'],str(x['per_batch']),str(x['total'])) for t,x in r['diagnostics'][K].items()])
        print('caps',[list(str(x[0]) for x in c[n]['caps'].values()) for n in range(N+1)])
    Path(__file__).with_suffix('.json').write_text(json.dumps(out,indent=2,default=str)+'\n',encoding='utf-8')
if __name__=='__main__':main()
