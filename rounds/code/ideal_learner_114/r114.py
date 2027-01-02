"""Round 114. Run with --out DIR or --check DIR. Python 3.10+, no dependencies."""
from argparse import ArgumentParser
from itertools import combinations, product
from pathlib import Path
from decimal import Decimal
import json

A = ((0,1),(2,3),(4,5),(6,7))
B = ((1,2),(3,4),(5,6),(7,0))
C = ((0,3),(2,5),(4,7),(6,1))
MATCH = (A,B,C)
EDGES = A+B+C
PAIRS = list(combinations(range(8),2))
PI = [[0 if i==j else 1+PAIRS.index(tuple(sorted((i,j)))) for j in range(8)] for i in range(8)]
Q = 10**22
TOTAL = 4096                        # offers per edge in the equal-resource comparison
MAIN = 256
RESET_MS, RESET_MJ = 6, 80
def number(a,den=Q):
    return float(round(Decimal(a)/Decimal(den),10))

def contact_law(h,k,cold):
    """First trial cold (forced miss) or free (1/9 chance), k slots per miss.
    Given a first success, all subsequent work in this block stays connected.
    Returns integer numerators of P(any success), pushes and failed searches."""
    assert h%k==0 and k>=2
    m=h//k
    v=m-int(cold)
    den=9**m
    lost=8**v*9**(m-v)
    lock=den-lost
    fail=int(cold)*den+8*lock
    good=h*den-k*fail
    # Independently sum the first-success distribution.
    assert good==sum((h-k*f)*8**(f-int(cold))*9**(m-1-f+int(cold))
                     for f in range(int(cold),m))
    return lock,good,fail,den

def graph_for(p,b):
    return sum((1<<i)+(1<<j) for a,(i,j) in enumerate(MATCH[p]) if b>>a&1)

def kernel(p,h,k):
    """Previous mask -> new mask. Vertices on unlocked edges are independently uniform."""
    law=[contact_law(h,k,c) for c in (False,True)]
    d=law[0][-1]
    previous=[]
    for old in range(16):
        covered=graph_for((p-1)%3,old)
        rates=[law[int(bool(covered & (1<<i|1<<j)))] for i,j in MATCH[p]]
        weights=[1]
        for z,g,f,_ in rates:
            weights=[x*(d-z) for x in weights]+[x*z for x in weights]
        assert sum(weights)==d**4
        previous.append(([x*Q//(d**4) for x in weights],
                         [(PI[i][j],z*Q//d,g*Q//d,f*Q//d)
                          for (i,j),(z,g,f,_) in zip(MATCH[p],rates)]))
    return previous

def ancestry(p,b):
    """Four equally likely ancestral pairs. Zero index is the mass field, not a diagonal."""
    src=[(i,i) for i in range(8)]
    if p!=2:
        for t,e in enumerate(MATCH[p]):
            if b>>t&1:
                for i in e: src[i]=e
    return [() if src[i]==src[j] else tuple(PI[u][v] for u in src[i] for v in src[j])
            for i,j in PAIRS]

ANC=[[ancestry(p,b) for b in range(16)] for p in range(3)]
def propagate(vec,p,ker,learn):
    # vec[mask][0] stores mass. Other fields store joint mass with a disagreement.
    mix=[[0]*29 for _ in range(16)]
    touch=miss=flip=bad=0
    for a,x in enumerate(vec):
        if not x[0]: continue
        weights,rates=ker[a]
        for t,z,g,f in rates:
            touch+=x[0]*g
            miss+=x[0]*f
            if p==2 or not learn:
                bad+=x[t]*g
            else:
                flip+=x[t]*z
        for b,w in enumerate(weights):
            if not w: continue
            y=mix[b]
            for t in range(29): y[t]+=x[t]*w
    out=[]
    for b,y in enumerate(mix):
        if p==2 or not learn or not b or not y[0]:
            out.append([v//Q for v in y])
        else:
            out.append([y[0]//Q]+[(y[i]+y[j]+y[m]+y[n])//(4*Q) if indices else 0
                                    for indices in ANC[p][b]
                                    for i,j,m,n in [indices or (0,0,0,0)]])
    return out,tuple(t//Q for t in (touch,miss,flip,bad))

def solve(h=MAIN, k=2, total=TOTAL, learn=True, detail=False):
    """Deterministic fixed-point forward calculation. All histories including late misses."""
    assert total%h==0
    cycles=total//h
    ker=[kernel(p,h,k) for p in range(3)]
    vec=[[0]*29 for _ in range(16)]
    vec[15]=[Q]+[Q//2]*28     # all dashed, no initial reciprocal links, first request cold
    touch=miss=flip=bad=blind=0
    series=[]
    for t in range(1,cycles+1):
        for p in range(3):
            vec,(c,f,w,e)=propagate(vec,p,ker[p],learn)
            touch+=c
            miss+=f
            flip+=w
            bad+=e
            if p==2: blind+=c
        loss=Q-sum(v[0] for v in vec)
        assert 0<=loss<=32*3*t
        agreement=4*Q-sum(v[PI[i][j]] for v in vec for i,j in C)
        if detail:
            series.append(dict(cycle=t,blind_direction=number(agreement,4*Q),
                               blind_ok_in_block=number(c-e),blind_connected=number(c),
                               total_ok=number(touch-flip-bad),turn_pairs=number(miss),
                               writes=number(flip)))
    n=12*total
    assert abs(touch+k*miss-n*Q)<10**14
    assert 0<=flip+bad<=touch
    ok=touch-flip-bad
    assert 6*touch+16*miss+2*flip <=8*n*Q
    return dict(H=h,k=k,cycles=cycles,N=n,search_fail=number(miss),busy_lost=number((k-1)*miss),
                connected=number(touch),flips=number(flip),blind_errors=number(bad) if learn else None,
                wrong_connected=number(flip+bad),ok=number(ok),yield_fraction=number(ok,n*Q),
                blind_delivered=number(blind-bad) if learn else number(blind,2*Q),
                final_direction=number(agreement,4*Q),
                pushes=number(2*(touch+miss)+8*Q),mj=number(6*touch+16*miss+2*flip+RESET_MJ*Q),
                max_mj=8*n+RESET_MJ,ms=2*(n//4)+RESET_MS),series

def fixed_reference(cycles):
    """Evaluate every subset with <=6 links, retaining fair source and terminal-only updates.
    For each training graph track 28 pair disagreement probabilities with a common denominator.
    Blind edges contribute a separable loss and never alter this trajectory."""
    h=TOTAL//cycles
    best=None
    allowed=0
    best_masks=[]
    max_transfer=[0]*9
    matching_best=0
    for t in range(256):
        k=t.bit_count()
        labels=list(range(8))
        for z,(i,j) in enumerate(A+B):
            if t>>z&1:
                u,v=labels[i],labels[j]
                labels=[u if w==v else w for w in labels]
        max_transfer[k]=max(max_transfer[k],sum(labels[i]==labels[j] for i,j in C))
        if k>6: continue
        d=[0]+[1]*28
        den=2
        wrong=0
        blind=[0]*4
        for _ in range(cycles):
            for z,(i,j) in enumerate(A+B):
                if not (t>>z&1): continue
                wrong=2*(wrong+d[PI[i][j]])
                den*=2
                blind=[2*a for a in blind]
                new=[2*a for a in d]
                new[PI[i][j]]=0
                for r in range(8):
                    if r!=i and r!=j:
                        new[PI[i][r]]=new[PI[j][r]]=d[PI[i][r]]+d[PI[j][r]]
                d=new
            for r,(i,j) in enumerate(C): blind[r]+=h*d[PI[i][j]]
        for b in range(16):
            if k+b.bit_count()>6: continue
            allowed+=1
            bits=t+256*b
            val=bits.bit_count()*TOTAL*den-wrong-sum(a for r,a in enumerate(blind) if b>>r&1)
            if best is None or val*best[1]>best[0]*den:
                best=val,den
                best_masks=[bits]
            elif val*best[1]==best[0]*den:
                best_masks.append(bits)
            if len({i for r,e in enumerate(EDGES) if bits>>r&1 for i in e})==2*bits.bit_count():
                matching_best=max(matching_best,val/den)
    assert allowed==2510 and max_transfer==[0,0,0,1,1,2,3,4,4]
    assert matching_best==4*TOTAL-2
    return dict(subsets=4096,at_most_six=allowed,known_blind_relations=max_transfer,
                four_jaw_optimum=matching_best,max_six=6*TOTAL,max_eight=8*TOTAL,
                same_rule_six=number(*best),exact_score=f"{best[0]}/{best[1]}",
                best_masks=best_masks,
                with_relays={str(k):(24*TOTAL+24+k*TOTAL)//3 for k in (6,8)},
                fixed_floor_any_H=6*TOTAL-6)

def certificates(h,k,cycles):
    """Worst starting pose. Dominate the search loss by independent geometric counts."""
    from math import comb
    groups=8*cycles
    n=12*h*cycles
    # On the training edges count zero for every blind job and charge a flip in each group.
    threshold=(8*h*cycles-groups-n//2+k-1)//k
    d=threshold-1
    numerator=sum(comb(d,i)*8**(d-i) for i in range(groups))
    denominator=9**d
    assert 10**77*numerator<denominator
    return dict(expectation_floor=groups*(h-9*k-1),geometric_counts=groups,
                fail_from=threshold,loss_probability_bound=float(numerator/denominator))

def cross_checks():
    """Brute-force geometry and XOR tests. Independent 256-state check of ancestry."""
    count=0
    for p,edges in enumerate(MATCH):
        for b in range(16):
            mapping=ANC[p][b]
            opts=[((0,1) if b>>t&1 and p!=2 else (0,)) for t in range(4)]
            dirs=list(product(*opts))
            for s in range(256):
                a=[s>>i&1 for i in range(8)]
                disagreement=[0]+[a[i]^a[j] for i,j in PAIRS]
                sums=[0]*28
                for order in dirs:
                    after=a[:]
                    for t,(i,j) in enumerate(edges):
                        if p!=2 and b>>t&1:
                            if order[t]: i,j=j,i
                            if a[i]!=a[j]: after[j]^=1
                    for t,(i,j) in enumerate(PAIRS): sums[t]+=after[i]^after[j]
                    count+=1
                assert all(4*sums[r]==len(dirs)*sum(disagreement[z] for z in indices)
                           for r,indices in enumerate(mapping))
    # Give every free vertex all three angles. Check independence of the NEXT first contacts.
    positions=0
    for p in range(3):
        for b in range(16):
            covered=graph_for((p-1)%3,b)
            trials=[([1] if covered>>i&1 else [0,1,2]) for i in range(8)]
            hist=[0]*16
            for a in product(*trials):
                mask=sum(1<<t for t,(i,j) in enumerate(MATCH[p]) if a[i]==a[j]==0)
                hist[mask]+=1
                positions+=1
            # '0' stands for the desired angle at each end, '1' includes an old locked angle.
            for c in range(16):
                top=1
                for t,(i,j) in enumerate(MATCH[p]):
                    free=2-((covered>>i)&1)-((covered>>j)&1)
                    win=int(free==2)
                    top*=win if c>>t&1 else 3**free-win
                assert top==hist[c]
    for x,si,sj,ti,tj in product(range(2),repeat=5):
        y=(x^si)^sj
        wrong=y!=(x^ti^tj)
        assert (sj^wrong^tj)==(si^ti)
    return dict(copy_trajectories=count,geometry=positions,local_truth_table=32)

def full_fixture(h=MAIN):
    """Independent 256-state reference when all 12 links are permanently available."""
    dist=[1]*256
    flips=blind_errors=0
    for _ in range(TOTAL//h):
        for i,j in A+B:
            nxt=[0]*256
            flips*=2
            blind_errors*=2
            for s,a in enumerate(dist):
                if (s>>i ^ s>>j)&1:
                    nxt[s^(1<<i)]+=a
                    nxt[s^(1<<j)]+=a
                    flips+=2*a
                else: nxt[s]+=2*a
            dist=nxt
        blind_errors+=h*sum(a*((s>>i ^ s>>j)&1) for s,a in enumerate(dist) for i,j in C)
    den=sum(dist)
    return dict(ok=number(den*12*TOTAL-flips-blind_errors,den),flips=number(flips,den),
                blind_errors=number(blind_errors,den),
                final_direction=number(4*den-sum(a*((s>>i ^ s>>j)&1)
                                             for s,a in enumerate(dist) for i,j in C),4*den))

def trace(seed=114,h=MAIN,k=2,cycles=2):
    """Literal event-level simulator. Local jamming, not an edge-id, selects the response.
    Demo RNG is a deterministic LCG for replay only. No RNG enters the exact calculation."""
    def draw(n):
        nonlocal seed
        while True:
            seed=(1664525*seed+1013904223)&0xffffffff
            if seed<2**32//n*n: return (seed*n)>>32 if n==2 else seed%n
    theta=[draw(2) for _ in range(8)]
    signs=[0]*8
    # Jaw angles 0,1,2 indicate a physical direction in the three local guides at each vertex.
    jaw=[i%2 for i in range(8)]
    wait=[0]*8
    good=attempts=flips=mj=busy=wrong=0
    rows=[]
    for slot in range(3*h*cycles):
        p=slot//h%3
        events=[]
        for a,b in MATCH[p]:
            i,j=(a,b) if draw(2)==0 else (b,a)
            x=draw(2)
            if wait[i] or wait[j]:
                assert wait[i]==wait[j]
                wait[i]-=1
                wait[j]-=1
                busy+=1
                events.append('-')
            elif jaw[i]!=p or jaw[j]!=p:
                # Unloaded, both push the sprung stops. Neither gets any direction label.
                u=x^signs[i]
                v=0^signs[j]
                jaw[i]=draw(3)
                jaw[j]=draw(3)
                wait[i]=wait[j]=k-1
                attempts+=1
                mj+=16
                events.append('s')
            else:
                u=x^signs[i]
                v=u^signs[j]
                mj+=6
                if v==x^theta[i]^theta[j]:
                    good+=1
                    events.append('+')
                elif p==2:
                    wrong+=1
                    events.append('x')
                else:
                    signs[j]^=1
                    flips+=1
                    mj+=2
                    events.append('w')
        assert good+attempts+flips+busy+wrong==4*(slot+1)
        if (slot+1)%h==0: assert not any(wait)
        rows.append(dict(slot=slot+1,group=p,theta=''.join(map(str,theta)),jaw=''.join(map(str,jaw)),
                         signs=''.join(map(str,signs)),events=''.join(events),ok=good,search=attempts,
                         busy=busy,flips=flips,blind_errors=wrong,work_mj=mj))
    assert mj<=8*4*3*h*cycles
    return rows

def tsv(rows):
    return '\n'.join('\t'.join(str(v) for v in line) for line in
                     [list(rows[0])]+[list(x.values()) for x in rows])+'\n'

def outputs():
    primary,curve=solve(detail=True)
    frozen=solve(learn=False)[0]
    fixed=fixed_reference(TOTAL//MAIN)
    checks=cross_checks()
    full=full_fixture()
    assert abs(frozen['ok']-primary['connected']/2)<1e-6
    assert abs(full['final_direction']-primary['final_direction'])<192*(8/9)**127
    assert abs(full['flips']-primary['flips'])<128*192*(8/9)**127
    sweep=[solve(2**i)[0] if 2**i!=MAIN else primary for i in range(1,13)]
    costs=[primary]+[solve(k=2**i)[0] for i in range(2,9)]
    assert primary['ok']>fixed['with_relays']['8']
    assert sweep[3]['ok']<fixed['four_jaw_optimum']<fixed['max_six']<sweep[4]['ok']
    assert costs[2]['ok']>fixed['max_six']>fixed['fixed_floor_any_H']>costs[3]['ok']
    assert full['ok']>primary['ok']>fixed['max_six']>fixed['same_rule_six']>frozen['ok']
    cert=certificates(MAIN,2,TOTAL//MAIN)
    data=dict(model='114',primary=primary,static=fixed,all_12_fixed=full,frozen_signs=frozen,
              certificate=cert,checks=checks,scale=Q,
              replay=dict(seed=114,h=MAIN,k=2,cycles=2,reset_mj=RESET_MJ))
    return {'results.json':json.dumps(data,indent=2,ensure_ascii=False)+'\n',
            'batches.tsv':tsv(sweep),'costs.tsv':tsv(costs),'learning.tsv':tsv(curve),
            'replay.tsv':tsv(trace())}

def main():
    ap=ArgumentParser()
    action=ap.add_mutually_exclusive_group(required=True)
    action.add_argument('--out',type=Path)
    action.add_argument('--check',type=Path)
    args=ap.parse_args()
    if not __debug__: raise RuntimeError('Run without -O to keep checks enabled.')
    root=args.out or args.check
    result=outputs()
    if args.out: root.mkdir(exist_ok=True,parents=True)
    for name,value in result.items():
        path=root/name
        if args.out:
            path.write_bytes(value.encode('utf-8'))
        elif path.read_bytes()!=value.encode('utf-8'):
            raise SystemExit('Mismatch: '+name)
    print('Recomputed and '+('wrote' if args.out else 'verified')+' '+', '.join(result))

if __name__=='__main__': main()
