"""第111轮。标准库。运行 python -B r111.py --check . 或 --out <目录>。"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from collections import Counter
from functools import lru_cache
from pathlib import Path

sys.dont_write_bytecode = True
base = Path(__file__).resolve().parents[1]/"ideal_learner_110"
assert hashlib.sha256((base/"r110.py").read_bytes()).hexdigest() == (
    "2e63d32a12c142b809b943c987f3d3ec71c807307d988a884e1b5bc6539e0664")
sys.path.insert(0, str(base))
import r110 as old

check, truth, parity = old.check, old.truth, old.parity
D, plus, times = old.deadline, old.plus, old.times
N = 4096
ORD = (3, 12, 48, 192)
PROFILES = {1: ORD, 2: ORD[:2], 3: ORD[:1], 4: (1,)}
U = (1, 1)


def area(k, masks):
    # The two shared control cells are a divide-by-two bit and a serial carry.
    l = (k-1).bit_length()
    p = 10 + 8*k + l + 9*(k-1)
    return p, p + 2 + sum((10 if m.bit_count()==2 else 2)+1+4 for m in masks)


def use(d):
    return dict(T=d[0], E=d[1], D=D(d))


@lru_cache(None)
def static_list(k):
    # Do not reduce by permutation: the actual address changes matter.
    a = []
    for lay in old.partitions():
        d = old.board(old.signature(lay,8), lay, 1, 8, k)
        if d.area > 80:
            continue
        charges = [(m, *old.write(z, m.bit_count())) for z,m in lay]
        a.append((old.label(lay), d.area, d.infer, d.fixed, tuple(charges)))
    return tuple(a)


def stat(stream, k):
    previous = [0]*k
    hist = Counter()
    q = 0
    for c, target, r in stream:
        check(0 <= c < k and 0 <= target < 256 and r > 0)
        hist[target ^ previous[c]] += 1
        previous[c] = target
        q += r
    return (k, len(stream), q, tuple(sorted(hist.items())))


@lru_cache(None)
def fixed(k, n, q, hist):
    # First event has a known-zero old bank. Later updates read all eight bits.
    changes = {m:sum(cnt for delta,cnt in hist if delta & m) for m in range(1,256)}
    first = (64+2*(k-1).bit_length(),72+2*(k-1).bit_length())
    best = None
    for name, size, (t,e), (u,v), costs in static_list(k):
        T = first[0] + (n-1)*u + q*t
        E = first[1] + (n-1)*v + q*e
        for m,wt,we in costs:
            T += changes[m]*wt
            E += changes[m]*we
        key = (D((T,E)), size, T, E, name)
        if best is None or key < best:
            best = key
    deadline, size, T, E, name = best
    return dict(D=deadline,T=T,E=E,area=size,layout=name,layouts=len(static_list(k)))


def dynamic(stream, k=1, eager=False, masks=None, audit=True, capture=False, rate=1):
    """Event handoff supplies only the tag and eight one-bit feedback replies.
    The request callback sees neither the event's duration nor its successor.
    rate multiplies the time and energy of control actions, not physical writes.
    """
    if masks is None:
        masks = PROFILES[k]
    p, a = area(k, masks)
    check(a <= 80 and len(masks)>0 and sum(masks)==sum(set(masks)))
    check(all(m.bit_count() in (1,2) and all(m==b or not m&b for b in masks)
              for m in masks))
    l = (k-1).bit_length()
    params = [0]*k
    # Cache state is only the physical W bit or the four physical F2 entries.
    cell = [0]*len(masks)
    # Each integer represents one high route flag and a three-bit count.
    count = [0]*len(masks)
    phase = 0
    last = None
    checkset = set()
    bills = {s:[0,0] for s in ("train","execute","mux","control","compare","program")}
    metrics = Counter()
    moments = []

    def bill(key, t, e=None):
        if e is None:
            e = t
        if key == "control":
            t,e = rate*t,rate*e
        bills[key][0] += t
        bills[key][1] += e

    def compare(i,c,install):
        m = masks[i]
        b = m.bit_count()
        diff = 0
        for z, pos in enumerate(old.wires(m)):
            val = ((cell[i] >> (1<<z)) & 1) if b==2 else cell[i]
            bit = (params[c] >> pos) & 1
            diff |= (val ^ bit) << pos
        bill("compare", b*(1+l+(3 if b==2 else 1)+5),
             b*(1+l+(3 if b==2 else 1)+6))
        metrics["compares"] += 1
        if diff and not install:
            return
        if diff:
            kind = "F" if b==2 else "W"
            cell[i], fee = old.apply(kind, m, cell[i], diff)
            bill("program", *fee)
            metrics["programs"] += 1
            metrics["writes"] += 2 if b==2 else 1
        else:
            metrics["matched"] += 1
        count[i] = 8
        bill("control",1)
        metrics["promotions"] += 1

    def learn(c, observed):
        nonlocal last
        delta = params[c] ^ observed
        fee = (0 if last is None else 8*(1+l)) + 2*l + delta.bit_count()
        bill("train", 64+fee,72+fee)
        params[c] ^= delta
        switch = last is not None and last!=c
        if last is not None:
            bill("control",5*l,6*l)
        for i,m in enumerate(masks):
            bill("control",m.bit_count())
            if switch or (m & delta):
                active = count[i]==8
                if active:
                    metrics["thaws"] += 1
                # Pay a full reset even when all bits were zero.
                bill("control",4)
                count[i] = 0
                # If the formerly valid local version just changed it cannot hit.
                if eager and (switch or not active):
                    compare(i,c,False)
        last = c

    def request(c):
        nonlocal phase
        # Each request uses the pre-request route. Promotion follows it.
        t,e = 70+10*l,77+10*l
        for i,m in enumerate(masks):
            if count[i]==8:
                metrics["fast_"+str(i)] += 1
                if m.bit_count()==2:
                    t -= 11+2*l
                    e -= 12+2*l
                else:
                    t -= 5+l
                    e -= 5+l
        bill("execute",t,e)
        bill("mux",len(masks))
        phase ^= 1
        bill("control",1)
        if phase==0:
            for i in range(len(count)):
                if count[i] != 8:
                    # one serial read/toggle per trailing one, then zero or carry out
                    bill("control",min(3, (count[i] ^ (count[i]+1)).bit_length()))
                    count[i] += 1
                    if count[i]==8:
                        compare(i,c,True)
        metrics["queries"] += 1

    def verify(c,target):
        # External verifier checks every routed input at once, never fed back.
        state = (params[c],tuple(cell),tuple(count[i]==8 for i in range(len(masks))))
        if state not in checkset:
            remaining = 255
            out = 0
            for i,m in enumerate(masks):
                if count[i] == 8:
                    remaining ^= m
                    kind = "F" if m.bit_count()==2 else "W"
                    out ^= old.block_truth(kind,m,cell[i])
            out ^= truth(params[c] & remaining)
            check(out==truth(target), "stale route")
            checkset.add(state)
        check(params[c]==target)

    ref = [0]*k
    for j,(c,target,amount) in enumerate(stream):
        # Unit probes yield improvement replies, independent of amount.
        observed = sum(parity(target & (1 << z)) << z for z in range(8))
        learn(c,observed)
        ref[c] = target
        if audit:
            verify(c,target)
            # Other tags can be read by dropping every overlay and selecting P.
            check(ref==params,"old task lost")
        for _ in range(amount):
            request(c)
            if audit:
                verify(c,target)
        if capture and (j < 20 or j % 16 in (0,15) or j==len(stream)-1):
            moments.append([j+1,c,target,list(count),list(cell)])
    check(metrics["promotions"]==metrics["programs"]+metrics["matched"])
    total = plus(*bills.values())
    if audit:
        check(metrics["queries"]==sum(r for c,v,r in stream))
    return dict(**use(total), k=k, area=a, p_area=p, candidates=masks, eager=eager,
                control_rate=rate, bill=bills, metrics=dict(metrics), trace=moments)


def events(deltas, k=1, repeat=1, tag_span=1):
    # Only used by the environment. A change is expressed relative to its tag.
    states = [0]*k
    out = []
    for i,d in enumerate(deltas):
        c = (i//tag_span)%k
        states[c] ^= d
        out.append((c,states[c],repeat))
    return tuple(out)


def markov(mean, seed):
    """At each opportunity change the moving pair with probability 1/mean."""
    gen = random.Random(seed)
    i = gen.randrange(4)
    changes = []
    for _ in range(N):
        if gen.randrange(mean)==0:
            i = (i+1+gen.randrange(3))%4
        changes.append(gen.randrange(1,4) << (2*i))
    return events(changes)


def row(stream, k=1, capture=False):
    s = stat(stream,k)
    f = fixed(*s)
    a = dynamic(stream,k,capture=capture)
    b = dynamic(stream,k,eager=True)
    return dict(events=s[1],queries=s[2],deltas=s[3],fixed=f,online=a,early=b,
                savings=f["D"]-a["D"])


def fresh(h=256, seed=110, n=N):
    gen = random.Random(seed)
    return [gen.randrange(1,4) << (2*((i//h)%4)) for i in range(n)]


def pairings(mask=255):
    if mask==0:
        yield ()
        return
    i = mask & -mask
    for j in old.wires(mask ^ i):
        p = i | (1<<j)
        for rest in pairings(mask ^ p):
            yield (p,)+rest


def credit_test():
    """An independent switching problem. Exact arithmetic. Four versions.
    Time surcharge only, no bookkeeping fee, fixed block, symmetric price."""
    C, rent = 117, 11
    count = 0
    maximum = (0, 1)
    sample = ()
    def visit(seq, f, a, active, paid, added, lost, switches):
        nonlocal count, maximum, sample
        p = min(f)
        check(a==tuple(p+C-x for x in f) and p==added)
        check(max(a)==C and min(a)>=0 and lost<=added)
        check(C*switches<=lost and paid<=3*p)
        count += 1
        if p and paid*maximum[1]>maximum[0]*p:
            maximum = (paid,p)
            sample = seq
        if len(seq)==6:
            return
        for r in range(4):
            for n in (1,13):
                # Consecutive identical requests, cost delta = n*rent.
                # A full DP independently enumerates the best transition
                # to every end state, including switching after service.
                d = rent*n
                g = [x + (0 if i==r else d) for i,x in enumerate(f)]
                nf = tuple(min(g[j],min(g)+C) for j in range(4))
                h = min(d,C-a[r])
                na = tuple(x+h if i==r else max(0,x-d+h) for i,x in enumerate(a))
                gone = sum(a)+h-sum(na)
                switch = na[active]==0
                cost = C if switch else d*(active!=r)
                visit(seq+((r,n),), nf, na, r if switch else active, paid+cost,
                      added+h, lost+gone, switches+switch)
    visit((),(0,C,C,C),(C,0,0,0),0,0,0,0,0)
    check(count==sum(8**i for i in range(7)))
    # One by one, no length information: 22 consecutive misses force a switch.
    check(21*rent<2*C<=22*rent)
    return dict(prefixes=count, max_tested=maximum, sample=sample,
                cold_switch_at=22, online_at_22=21*rent+C, offline_at_22=C)


def digest(values):
    v = sorted(values)
    return dict(n=len(v),min=min(v),median_twice=v[(len(v)-1)//2]+v[len(v)//2],max=max(v),
                wins=sum(u>0 for u in v),ties=sum(u==0 for u in v))


def max_prefix(seq, cap):
    # Increasing costs make both optimized fixed and online prefix bills monotone.
    def count(fn):
        lo,hi = 0,len(seq)+1
        while hi-lo>1:
            m = (lo+hi)//2
            if fn(seq[:m])<=cap:
                lo = m
            else:
                hi = m
        return lo
    ref = lambda x: fixed(*stat(x,1))["D"]
    dyn = lambda x: dynamic(x)["D"]
    ans = {}
    for name,fn in (("fixed",ref),("online",dyn)):
        n = count(fn)
        check(0<n<len(seq) and fn(seq[:n])<=cap<fn(seq[:n+1]))
        ans[name] = dict(completed=n,cost=fn(seq[:n]),next=fn(seq[:n+1]))
    return ans


def checks(seq, shuffled):
    check(len(set(pairings()))==105)
    check([len(static_list(k)) for k in range(1,5)]==[10238,5828,452,37])
    check([area(k,PROFILES[k])[1] for k in range(1,5)]==[80,68,71,80])
    check(stat(seq,1)==stat(shuffled,1))
    for stream in (seq,shuffled):
        # The winning all-P hardware has an independent per-event bill.
        flips = sum(n*m.bit_count() for m,n in stat(stream,1)[-1])
        fee = plus((64,72),times(N-1,(72,80)),(flips,flips),times(N,(70,77)))
        ans = fixed(*stat(stream,1))
        check((ans['T'],ans['E'])==fee and ans['area']==18)
    # Check base P price against training and independent fixed catalog.
    for k in range(1,5):
        trace = events(fresh(5,7,32),k,tag_span=3)
        for m in (False,True):
            sim = dynamic(trace,k,m)
            check(sum(z[0] for z in sim["bill"].values())==sim["T"])
            check(sum(z[1] for z in sim["bill"].values())==sim["E"])
            l = (k-1).bit_length()
            check(sim["bill"]["train"][0]==64+2*l+31*(72+10*l)
                  +sum(i.bit_count()*n for i,n in stat(trace,k)[-1]))
    # The final request still pays promotion even if no next query arrives.
    for r in (14,15,16,17):
        sim = dynamic([(0,255,r)])
        check(sim["metrics"].get("programs",0)==4*(r>=16))
        check(sim["metrics"].get("fast_0",0)==int(r>=17))
    # Version A comes back after a short B excursion. No rewrite on a match.
    ret = dynamic([(0,255,20),(0,0,2),(0,255,18)])
    check(ret["metrics"]["programs"]==4 and ret["metrics"]["matched"]==4)
    # Re-evaluate one prefix while changing only the unseen suffix.
    prefix = seq[:50]
    a = dynamic(prefix+seq[50:70],capture=True)
    b = dynamic(prefix+shuffled[50:70],capture=True)
    check([t for t in a["trace"] if t[0]<=50]==[t for t in b["trace"] if t[0]<=50])
    return dict(probes=8,pairings=105,verified=True)


def study():
    changes = fresh()
    seq = events(changes)
    perm = changes.copy()
    random.Random(111).shuffle(perm)
    shuffled = events(perm)
    audit = checks(seq,shuffled)
    central = row(seq,capture=True)
    ctrl = {str(i):dynamic(seq,rate=i)["D"] for i in (0,1,2,3,4)}
    raw = central["online"]
    check(raw["metrics"]["programs"]==12 and central["fixed"]["D"]==587113)
    data = dict(checks=audit,main=central,shuffled=row(shuffled),
                static_rule=row([(0,255,N)]),fast_change=row(events([255]*N)),
                returning=row([(0,255,32),(0,0,2),(0,255,32)]),
                prefix_budget_500000=max_prefix(seq,500000),
                control_multiplier=ctrl,credit=credit_test(),k_sweep={},lengths={})
    # The multi-task runs have the same aggregate delta histogram.
    for k in range(1,5):
        data["k_sweep"][str(k)] = {}
        for span in (1,256):
            s = events(changes,k,tag_span=span)
            data["k_sweep"][str(k)][str(span)] = row(s,k)
    for h in (1,4,8,12,16,24,32,64,128,256,512,1024):
        entry = row(events(fresh(h)))
        data["lengths"][str(h)] = [entry[t]["D"] for t in ("fixed","online","early")]
    ref = central["fixed"]["D"]
    ordered_by_group = []
    for m in pairings():
        d = dynamic(seq,masks=m)
        ordered_by_group.append([list(m),len(set(m)&set(ORD)),ref-d["D"]])
    data["pairings"] = dict(rows=ordered_by_group,summary={
        str(n):digest([gain for masks, shared, gain in ordered_by_group if shared==n])
        for n in (0,1,2,4)})
    samples = []
    for seed in range(32):
        ch = fresh(256,seed)
        z = events(ch)
        u = fixed(*stat(z,1))["D"]
        v = dynamic(z)["D"]
        random.Random(seed+1000).shuffle(ch)
        mix = events(ch)
        check(stat(mix,1)==stat(z,1))
        samples.append([seed,u,u-v,u-dynamic(mix)["D"]])
    data["replications"] = dict(rows=samples,ordered=digest([v[2] for v in samples]),
                                shuffled=digest([v[3] for v in samples]))
    data["markov"] = {}
    for length in (8,16,32,64,128,256,512):
        trials = []
        for seed in range(12):
            s = markov(length,seed)
            f = fixed(*stat(s,1))
            q = dynamic(s)
            trials.append([seed,f["D"],q["D"],f["D"]-q["D"],f["layout"]])
        data["markov"][str(length)] = dict(rows=trials,summary=digest([s[3] for s in trials]))
    return data


def main():
    p = argparse.ArgumentParser(description=__doc__)
    a = p.add_mutually_exclusive_group()
    a.add_argument("--check",type=Path)
    a.add_argument("--out",type=Path)
    args=p.parse_args()
    data=study()
    body=json.dumps(data,ensure_ascii=False,indent=2)+"\n"
    tab = ["phase_length\tbest_fixed_D\tonline_D\tearly_recheck_D"]
    for n,vals in data["lengths"].items():
        tab.append("\t".join([n]+list(map(str,vals))))
    paths = {"results.json":body, "phase_sweep.tsv":"\n".join(tab)+"\n"}
    for name,s in paths.items():
        if args.out:
            args.out.mkdir(parents=True,exist_ok=True)
            (args.out/name).write_bytes(s.encode("utf-8"))
        if args.check:
            check((args.check/name).read_bytes()==s.encode("utf-8"),name+" differs")
    for key in ("main","shuffled","static_rule","fast_change"):
        print(key, *(data[key][z]["D"] for z in ("fixed","online","early")))
    print("All checks passed.")


if __name__=="__main__":
    main()
