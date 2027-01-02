"""第113轮。Python 3.10+，无第三方依赖。
python -B r113.py --check .   复算并与本地结果逐字节比对
python -B r113.py --out 目录  输出另一份数据
"""
from __future__ import annotations
import argparse
import json
from collections import Counter
from fractions import Fraction as F
from itertools import product
from math import comb
from pathlib import Path

N = 8
M = (1 << N) - 1
TRAIN = [(i, (i+1) % N) for i in range(N)]
ARCS = [(i, j) for a,b in TRAIN for i,j in ((a,b),(b,a))]
TEST = [(i, (i+3) % N) for i in range(0,N,2)]
VERTICES = [0,1,3,2,6,7,5,4]  # Gray order around a physical cube
TIMES = (0,1,2,3,4,8,16,32,48,64,96,127,128,160,192,256,512)


def check(ok, message="invariant"):
    if not ok:
        raise AssertionError(message)


def bit(s,i):
    return (s >> i) & 1


def rel(s,i,j):
    return bit(s,i) ^ bit(s,j)


def gate(s,x):
    # One detent selects straight-through or reversing drive.
    return s ^ x


def stroke(s,i,j,x,stop=None,style="one"):
    """One arriving part, two independently powered accesses.
    Only the external workpiece produces back pressure. No target in either gate.
    stop=None means equal yielding exits. Writing is part of the loaded stroke.
    """
    impulse = gate(bit(s,i),x)
    y = gate(bit(s,j),impulse)
    stiff = int(stop is not None and y != stop)
    flips = 0
    if stiff:
        if style == "one":
            flips = 1 << j
        elif style == "both":
            flips = (1 << i) | (1 << j)
        else:
            check(style == "locked")
    return s ^ flips, impulse, y, stiff


def literal_checks():
    cube = set(tuple(sorted((i,j))) for i,j in TRAIN+TEST)
    check(len(cube)==12 and len(ARCS)==16 and len(TEST)==4)
    check(all((VERTICES[i]^VERTICES[j]).bit_count()==1 for i,j in cube))
    # Both classes of ports are equivariant under rotations by two / reflection.
    orbit=set()
    for rev in (False,True):
        for h in range(0,8,2):
            p = [(h+(3-i if rev else i))%8 for i in range(8)]
            orbit.add(p[0])
            for edges in (TRAIN,TEST):
                check({tuple(sorted((p[i],p[j]))) for i,j in edges} ==
                      {tuple(sorted(e)) for e in edges})
    check(len(orbit)==N)
    count=0
    for theta in range(256):
        for s in range(256):
            u = s ^ theta
            for i,j in ARCS:
                target = rel(theta,i,j)
                for x in (0,1):
                    new,mid,y,e=stroke(s,i,j,x,x^target)
                    check(y == x ^ rel(s,i,j) and mid == x ^ bit(s,i))
                    check(e == rel(u,i,j))
                    check(new ^ theta == u ^ (rel(u,i,j)<<j))
                    count+=1
            for i,j in TEST:
                for x in (0,1):
                    new,_,y,e=stroke(s,i,j,x)
                    check(new==s and e==0 and (y^(x^rel(theta,i,j)))==rel(u,i,j))
                    count+=1
    return count


def as_num(x):
    return round(float(x),12)


def path_seen(t,r):
    # Probability all r specified edges have had at least one contact.
    return F(sum((-1)**j*comb(r,j)*(8-j)**t for j in range(r+1)),8**t)


def oracle(t):
    return (1+path_seen(t,3)+path_seen(t,5)-path_seen(t,8))/2


def all_success(u):
    return all(not rel(u,i,j) for i,j in TEST)


def moves(u,both=False,broken=False):
    for i,j in ARCS:
        b = rel(u,i,j) ^ int(broken and {i,j}=={0,7})
        yield u ^ (b<<j) ^ ((b<<i) if both else 0)


def exact():
    # Forward path counts, not a simulation. u is used only by this verifier.
    mat = [Counter(moves(u)) for u in range(256)]
    bad = [sum(rel(u,i,j) for i,j in TEST) for u in range(256)]
    wall = [sum(rel(u,i,j) for i,j in TRAIN) for u in range(256)]
    potential = [u.bit_count()*(8-u.bit_count()) for u in range(256)]
    for u,row in enumerate(mat):
        check(wall[u] % 2==0)
        check(sum(potential[v]*c for v,c in row.items())==
              16*potential[u]-2*wall[u])
        check(all(wall[v]<=wall[u] for v in row))
    weights = [1]*256
    # Separate recurrence for errors of every pair distance; denominator 2*8^t.
    corr = [0]+[1]*7+[0]
    den = 2
    # Backward probability, to resolve all 256 individual initial conditions.
    backward = bad[:]
    sync = [int(u in (0,M)) for u in range(256)]
    pden=1
    first = {}
    summaries = []
    cost_acc=F(0)
    for t in range(max(TIMES)+1):
        z = 256*pden
        check(sum(weights)==z)
        one=1-F(sum(a*b for a,b in zip(weights,bad)),4*z)
        four=F(sum(w for w,b in zip(weights,bad) if not b),z)
        aligned=F(weights[0]+weights[-1],z)
        lo=1-F(max(backward),4*pden)
        worst_sync=F(min(sync),pden)
        check(one==1-F(corr[3],den))
        check(one==1-F(sum(backward),4*z))
        check(aligned==F(sum(sync),z))
        check(0<=worst_sync<=aligned<=four<=one<=1)
        spent=14-F(sum(w*v for w,v in zip(weights,potential)),z)
        check(cost_acc==spent)
        for name,p in (("pair",one),("all_test",four),("settled",aligned),
                       ("worst_pair_mean",lo),("worst_settled",worst_sync)):
            if p>=F(19,20):
                first.setdefault(name,t)
        if t in TIMES:
            opt=oracle(t)
            check(one<=opt)
            summaries.append(dict(t=t,test=as_num(one),joint=as_num(four),
                       settled=as_num(aligned),worst_pair_mean=as_num(lo),
                       worst_settled=as_num(worst_sync),full_history_bound=as_num(opt),
                       expected_writes=as_num(spent),next_train=as_num(1-F(corr[1],den)),
                       mean_energy_mJ=as_num(6*t+2*spent)))
        cost_acc += F(corr[1],den)
        nxt=[0]*256
        for u,row in enumerate(mat):
            for v,c in row.items():
                nxt[v] += weights[u]*c
        weights=nxt
        backward=[sum(c*backward[v] for v,c in row.items()) for row in mat]
        sync=[sum(c*sync[v] for v,c in row.items()) for row in mat]
        pden *= 16
        corr=[0]+[6*corr[i]+corr[i-1]+corr[i+1] for i in range(1,8)]+[0]
        den *= 8
    check(first["pair"]==128)
    return summaries,first


def quotient(u):
    rots = [((u>>j)|(u<<(N-j))) & M for j in range(N)]
    reverse = int(f"{u:08b}"[::-1],2)
    rots += [((reverse>>j)|(reverse<<(N-j))) & M for j in range(N)]
    return min(rots+[v^M for v in rots])


def mean_settle():
    # First-passage equations on rotation/reflection/complement classes.
    reps = sorted({quotient(u) for u in range(256)}-{0})
    rows = []
    for u in reps:
        count=Counter(quotient(v) for v in moves(u))
        rows.append([F(16*int(v==u)-count[v]) for v in reps]+[F(16)])
    for i in range(len(rows)):
        b = next(j for j in range(i,len(rows)) if rows[j][i])
        rows[i],rows[b]=rows[b],rows[i]
        factor=rows[i][i]
        rows[i]=[x/factor for x in rows[i]]
        for j in range(len(rows)):
            if i!=j:
                rows[j]=[x-rows[j][i]*y for x,y in zip(rows[j],rows[i])]
    h = {0:F(0), **{u:row[-1] for u,row in zip(reps,rows)}}
    H=[h[quotient(u)] for u in range(256)]
    for u in range(1,255):
        check(16*H[u]==16+sum(H[v] for v in moves(u)))
    return dict(mean=str(sum(H)/256),maximum=str(max(H)),classes=len(h))


def ablations():
    both=[0]*256
    for u in range(256):
        for v in moves(u,both=True):
            both[v]+=1
            check(u.bit_count()==v.bit_count())
    check(set(both)=={16})
    broken_min=8
    for u in range(256):
        b=sum(v!=u for v in moves(u,broken=True))//2
        check(b%2==1)
        broken_min=min(b,broken_min)
    check(broken_min==1)
    # No output for a target-loaded sample may change until the next part.
    # Flip one site of a fully trained machine. Exactly one unseen pair fails.
    for theta in range(256):
        for s in (theta,theta ^ M):
            check(all_success(s^theta))
            for i in range(N):
                v=s^(1<<i)^theta
                check(sum(rel(v,a,b) for a,b in TEST)==1)
    # Initial global reversal symmetry makes each physical bit fair given theta.
    for u in range(256):
        check(all((a ^ M) == b for a,b in zip(moves(u),moves(u^M))))
        # Either endpoint volunteering with equal chance = choosing a direction
        # uniformly, even if material always moves clockwise.
        check(Counter(moves(u)) == Counter(
            u^(rel(u,i,j)<<z) for i,j in TRAIN for z in (i,j)))
    return dict(locked=0.5,both=0.5,both_initially_settled=float(F(1,128)),
                inconsistent_min_wrong=broken_min,one_bit_injury=0.75,
                global_reverse=1,independent_replacement=0.5)


def scale(n):
    # Outward rounding, using a fixed decimal denominator. Training ring n=4m.
    # Pair distance d=n/2-1. All arithmetic below is integer.
    d=n//2-1
    unit=10**24
    lo=[0]+[unit//2]*(n-1)+[0]
    hi=lo[:]
    t=0
    while 20*hi[d]>unit:
        check(20*lo[d]>unit,"rounding interval straddled threshold")
        lo=[0]+[((n-2)*lo[j]+lo[j-1]+lo[j+1])//n for j in range(1,n)]+[0]
        hi=[0]+[((n-2)*hi[j]+hi[j-1]+hi[j+1]+n-1)//n for j in range(1,n)]+[0]
        t+=1
    return dict(n=n,distance=d,first95=t,correct_min_num=unit-hi[d],
                correct_max_num=unit-lo[d],denominator=unit)


def mixed():
    # All 12 edges arrive continuously. Eight fit-checking edges and four
    # yielding outlets. A fresh test item never flips a detent.
    q=[0]+[1]*7+[0]
    den=2
    first=None
    saved={}
    for t in range(513):
        p = 1-F(q[3],den)
        if first is None and p>=F(19,20):
            first=t
        if t in (0,32,64,128,192,256,512) or t==first:
            saved[str(t)]=as_num(p)
        q=[0]+[10*q[i]+q[i-1]+q[i+1] for i in range(1,8)]+[0]
        den *= 12
    return dict(first95=first, conditional_next_test=saved)


def write_budget(t=128):
    # Count paths with at most B latch flips. Paths that run out receive no credit.
    # Rotations by two and i -> 3-i preserve BOTH the ring and the four held pairs.
    def canon(u):
        vals = []
        for h in range(0,8,2):
            for rev in (0,1):
                v = sum(bit(u,i) << (((3-i if rev else i)+h)%8) for i in range(8))
                vals.extend((v,M^v))
        return min(vals)
    reps=[canon(u) for u in range(256)]
    mat={u:Counter((reps[v],int(u!=v)) for v in moves(u)) for u in set(reps)}
    for u in range(256):
        check(all_success(u)==all_success(reps[u]))
        check(mat[reps[u]]==Counter((reps[v],int(u!=v)) for v in moves(u)))
    w=Counter((u,0) for u in reps)
    for _ in range(t):
        nxt=Counter()
        for (u,a),cnt in w.items():
            for (v,add),m in mat[u].items():
                nxt[v,a+add]+=m*cnt
        w=nxt
    den=256*16**t
    check(sum(w.values())==den)
    output=[]
    for cap in (0,8,12,20,32,64,t):
        inside=sum(count for (u,a),count in w.items() if a<=cap)
        good=sum(count for (u,a),count in w.items() if a<=cap and all_success(u))
        output.append(dict(max_writes=cap,energy_mJ=(t+8)*6+2*cap,
                    finish=as_num(F(inside,den)),finish_and_all=as_num(F(good,den))))
    return output


def local_rules():
    # Select all deterministic one-bit truth tables Q(s,x) (16) and H(s)
    # under an overloaded stroke (4). Free strokes retain s. Q is shared.
    # Check representability on all training+test orientations of the cube.
    winners=[]
    representable=[]
    for g in range(16):
        def q(s,x):
            return bit(g,2*s+x)
        signatures=set()
        for s in range(256):
            outputs=[]
            valid=True
            for a,b in TRAIN+TEST:
                z=q(bit(s,b),q(bit(s,a),0))
                for i,j in ((a,b),(b,a)):
                    for x in (0,1):
                        if q(bit(s,j),q(bit(s,i),x))!=(x^z):
                            valid=False
                outputs.append(z)
            if valid:
                signatures.add(tuple(outputs))
        if all(tuple(rel(th,i,j) for i,j in TRAIN+TEST) in signatures
               for th in range(256)):
            representable.append(g)
            for h in range(4):
                # A wrong stroke that leaves state a unchanged gives an
                # adversarial homogeneous absorbing start (all sites a).
                if all(bit(h,a)!=a for a in (0,1)):
                    winners.append((g,h))
    check(representable==[6,9] and winners==[(6,1),(9,1)])
    return dict(computation_tables=16,back_pressure_tables=4,
                realize_all=representable,guarantee_all_initial_states=winners)


def specimen():
    # Chosen nontrivial illustrative world for visualization, not statistical evidence.
    seed=113
    state=0
    theta=0b01010110
    trace=[]
    for t in range(1,257):
        seed = (1664525*seed+1013904223) & 0xffffffff
        edge=seed>>28
        x=(seed>>27)&1
        i,j=ARCS[edge]
        y0=state
        state,mid,out,err=stroke(state,i,j,x,x^rel(theta,i,j))
        score=sum(rel(state^theta,i,j)==0 for i,j in TEST)
        trace.append([t,i,j,x,y0,mid,out,err,state,score])
    return trace


def demonstration_controls():
    # Repeat the same sequence with altered physics. The untouched exits are
    # truly used to push one part in each input direction, without a write.
    trace=specimen()
    theta=86
    cases={}
    for rule in ("one","both","locked","broken"):
        s=0
        writes=0
        first=None
        for t,i,j,x,*_ in trace:
            required=x^rel(theta,i,j)^int(rule=="broken" and {i,j}=={0,7})
            ns,mid,y,bad=stroke(s,i,j,x,required,rule if rule!="broken" else "one")
            writes+=(s^ns).bit_count()
            s=ns
            if rule=="one":
                check(s==trace[t-1][8])
            if first is None and (s^theta) in (0,M):
                first=t
        original=s
        correct=0
        for i,j in TEST:
            for x in (0,1):
                s,_,y,_=stroke(s,i,j,x)
                correct+=int(y==x^rel(theta,i,j))
        check(s==original)
        cases[rule]=dict(terminal=s,writes=writes,correct_of_8=correct,
                         first_true_alignment=first)
    return cases


def symmetric_pressure():
    """On a blocked piece each end independently crosses its threshold with
    probability 1/2. No end is assigned to update. No spontaneous memory drift.
    Count multiplicities of all 8 edge choices and 4 threshold outcomes."""
    kernel=[]
    V = [u.bit_count()*(8-u.bit_count()) for u in range(256)]
    hits = [sum(rel(u,a,b) for a,b in TEST) for u in range(256)]
    for u in range(256):
        r=Counter()
        d=0
        for i,j in TRAIN:
            bad=rel(u,i,j)
            d+=bad
            for a,b in product(range(2),repeat=2):
                r[u ^ ((bad*a)<<i) ^ ((bad*b)<<j)] += 1
        check(sum(r.values())==32)
        check(sum(k*V[v] for v,k in r.items())==32*V[u]-2*d)
        kernel.append(r)
    w=[1]*256
    result={}
    first=None
    for t in range(513):
        z=256*32**t
        check(sum(w)==z)
        p=1-F(sum(b*a for b,a in zip(hits,w)),4*z)
        if p>=F(19,20) and first is None:
            first=t
        if t in TIMES or t==first:
            spent=2*(14-F(sum(a*b for a,b in zip(w,V)),z))
            result[str(t)]=dict(test=as_num(p),settled=as_num(F(w[0]+w[-1],z)),
                                expected_writes=as_num(spent))
        nxt=[0]*256
        for u,r in enumerate(kernel):
            for v,k in r.items():
                nxt[v]+=w[u]*k
        w=nxt
    return dict(first95=first,points=result)


def study():
    raw=literal_checks()
    stats,first=exact()
    budgets=write_budget()
    check(budgets[-1]["finish_and_all"]==next(x["joint"] for x in stats if x["t"]==128))
    trace=specimen()
    result=dict(vertices=VERTICES,training=TRAIN,unseen=TEST,steps=stats,
                first95=first,settling_contacts=mean_settle(),
                controls=ablations(),scaling=[scale(n) for n in (8,12,16,24,32)],
                mixed=mixed(),symmetric=symmetric_pressure(),budget=budgets,
                rules=local_rules(),truth_checks=raw,
                specimen_theta=86,specimen_initial=0,specimen_seed=113,
                specimen_controls=demonstration_controls())
    curves=["\t".join(stats[0])]
    curves+=["\t".join(str(v) for v in row.values()) for row in stats]
    log=["t\tsource\tdest\tx\tbefore\timpulse\ty\tpressure\tafter\theld_correct"]
    log+=["\t".join(map(str,row)) for row in trace]
    return {"results.json":json.dumps(result,ensure_ascii=False,indent=2)+"\n",
            "learning.tsv":"\n".join(curves)+"\n","trajectory.tsv":"\n".join(log)+"\n"}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    opts=ap.add_mutually_exclusive_group()
    opts.add_argument("--out",type=Path)
    opts.add_argument("--check",type=Path)
    args=ap.parse_args()
    files=study()
    for name,data in files.items():
        if args.out:
            args.out.mkdir(parents=True,exist_ok=True)
            (args.out/name).write_bytes(data.encode("utf-8"))
        if args.check:
            check((args.check/name).read_bytes()==data.encode("utf-8"),name+" differs")
    r=json.loads(files["results.json"])
    print(r["first95"],r["settling_contacts"],r["truth_checks"])
    print("All checks passed.")


if __name__=="__main__":
    main()
