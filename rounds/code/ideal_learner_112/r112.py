"""第112轮。按载荷反作用决定是否写入的模拟比特。仅使用 Python 标准库。
一个时间价格单位为 0.01 ms，能量价格单位为 0.01 mJ。价格均为假设。
运行 python -B r112.py --check . 复算，或用 --out 指定另一个目录。
"""
from __future__ import annotations

import argparse
import json
from fractions import Fraction
from itertools import product
from pathlib import Path


def require(ok, message="invariant"):
    if not ok:
        raise AssertionError(message)


# The ram advances 2 mm against a 1 N effective resistance on either side.
# Corrective travel is 1 mm. Its two possible destinations cost 2 or 1 mJ.
PUSH, LOSS = 200, 100
LATCH, JIG = 200, 100
TICK, RESET_T, RESET_E = 100, 100, 100
# Link surcharge (time, energy) per contact and optional disengage/re-arm.
CHEAP, DEAR, SWITCH = (5, 20), (20, 100), (10, 50)
BUDGET = (950, 3100)
WORK = (PUSH + LOSS)
DIRECT = "RWA"  # R hold, W write on error, A load-dependent write


def contact(s, theta, x, mobile, mode):
    """The load produces the mismatch pulse e. No controller lookup of theta.
    A uses one corrective displacement. Lower breakaway force wins.
    1, 2 and 6 are prescribed yield forces in N, not measured parameters.
    """
    y = s ^ x
    target = theta ^ x
    e = y ^ target
    db = dj = 0
    if e:
        if mode == "A":
            fj = 1 if mobile else 6
            fb = 2
            require(min(fj, fb) < 4 and fj != fb)
            dj = int(fj < fb)
            db = 1 - dj
        else:
            require(mode in "RW")
            dj = mobile
            db = int(mode == "W")
    return y, e, s ^ db, theta ^ dj, db, dj


def run(word, mobile, theta0=1, xs=None, link=(0, 0), switching=(0, 0),
        trace=False):
    """Return actual bill including one final reset. Fixed word, no future data."""
    if xs is None:
        xs = [i & 1 for i in range(len(word))]
    require(len(xs) == len(word))
    s, theta, good = 0, theta0, 0
    t = e = latch = jig = 0
    steps = []
    for i, (mode, x) in enumerate(zip(word, xs)):
        y, bad, ss, tt, db, dj = contact(s, theta, x, mobile, mode)
        good += 1 - bad
        latch += db
        jig += dj
        t += TICK + (link[0] if mode == "A" else 0)
        e += WORK + db*LATCH + dj*JIG + (link[1] if mode == "A" else 0)
        if trace:
            steps.append([i+1, mode, x, s, theta, y, bad, db, dj, ss, tt])
        s, theta = ss, tt
    # A physical home stop returns the two detents. Products are not reclaimed.
    # An optional one-shot link pays a combined disengage + rearm charge.
    reset_e = RESET_E + s*LATCH + (theta ^ theta0)*JIG
    t += RESET_T + switching[0]
    e += reset_e + switching[1]
    check_e = (len(word)*WORK + (latch+s)*LATCH +
               (jig+(theta ^ theta0))*JIG + RESET_E +
               word.count("A")*link[1] + switching[1])
    require(e == check_e)
    out = dict(good=good, misses=len(word)-good, t=t, e=e,
               latch_moves=latch, jig_moves=jig,
               pre_reset=[s, theta], home=[0,theta0], reset_e=reset_e)
    if trace:
        out["steps"] = steps
    return out


def truth_checks():
    rows = []
    for s, theta, x, mobile, mode in product(range(2),range(2),range(2),
                                             range(2),DIRECT):
        y, e, ss, tt, db, dj = contact(s, theta, x, mobile, mode)
        require(y == s^x and e == s^theta)
        require((ss^tt) == {"R":e*(1-mobile),"W":e*mobile,"A":0}[mode])
        require(mode != "A" or db+dj == e)
        rows.append([mode,s,theta,x,mobile,y,e,ss,tt])
    # All 256 raw material sequences per word; x only relabels left and right.
    checked = 0
    for w in ("R"*8, "W"*8, "R"+"W"*7, "W"+"R"*7, "A"*8, "A"+"R"*7):
        for m, q in product(range(2),repeat=2):
            base = run(w,m,q)
            for xs in product(range(2), repeat=8):
                require(run(w,m,q,xs) == base)
                checked += 1
    return dict(rows=rows, full_runs=checked)


def unconstrained():
    # The blind interface can choose R or W before learning the current
    # reaction. Evaluate both initial alignments and both unreported jig types.
    # Costs here exclude link surcharge. Readable traces use initial mismatch.
    traces = {}
    for w in ("R"*8,"W"*8,"R"+"W"*7,"W"+"R"*7,"A"*8):
        traces[w] = [run(w,c,1,trace=True) for c in (0,1)]
    by_n = []
    for n in range(1,13):
        best = -1
        n_opt = 0
        for word in product("RW", repeat=n):
            g = min(run(word,c)["good"] for c in (0,1))
            if g>best:
                best, n_opt = g, 1
            elif g==best:
                n_opt += 1
        require(best == max(0,n-2))
        require(min(run("A"*n,c)["good"] for c in (0,1)) == n-1)
        by_n.append([n,best,n_opt,n-1])
    return dict(traces=traces, blind_words=sum(2**n for n in range(1,13)),
                by_n=by_n)


def possible(result):
    return result["t"]<=BUDGET[0] and result["e"]<=BUDGET[1]


def guaranteed(word, link=(0,0), switch=(0,0)):
    cases = [run(word,c,b,link=link,switching=switch)
             for c,b in product(range(2),repeat=2)]
    return dict(word=word,good=min(z["good"] for z in cases),
                t=max(z["t"] for z in cases),e=max(z["e"] for z in cases))


def priced():
    # Same external time/energy limits. All profiles are prespecified machines.
    # A switchable link is only used on the first contact, then bypassed.
    ans = {}
    for title, alphabet, link, fee in (
        ("blind_RW","RW",(0,0),(0,0)),
        ("permanent_low","A",CHEAP,(0,0)),
        ("permanent_high","A",DEAR,(0,0)),
        ("first_only_high","first",DEAR,SWITCH)):
        vals = []
        for n in range(1,1+(BUDGET[0]-RESET_T)//TICK):
            words = (["A"+"R"*(n-1)] if alphabet=="first" else
                     ("".join(w) for w in product(alphabet,repeat=n)))
            for w in words:
                stats = guaranteed(w,link,fee)
                if possible(stats):
                    vals.append(stats)
        ans[title] = min(vals,key=lambda z:(-z["good"],z["e"],z["t"],z["word"]))
    require([z["good"] for z in ans.values()]==[6,7,5,7])
    # A zero-delay, zero-loss split machine with identical post-contact feedback
    # can duplicate A. It is intentionally granted this extra observation.
    for s,t,x,c in product(range(2),repeat=4):
        y,e,ss,tt,db,dj = contact(s,t,x,c,"A")
        moved = c*e
        require((s ^ (e ^ moved), t ^ moved) == (ss,tt))
    ans["ideal_split_with_post_feedback"] = guaranteed("A"*8)
    # Guaranteed k good parts with unknown fixed c require k+2 blind contacts
    # vs k+1 load-coupled. Verify both completion bills directly for k=1..8.
    bills = []
    for k in range(1,9):
        opt = []
        for w in product("RW",repeat=k+2):
            z = guaranteed("".join(w))
            if z["good"]>=k:
                opt.append(z)
        non = min(opt,key=lambda z:z["e"])
        hit = guaranteed("A"*(k+1))
        require(non["e"]==(k+2)*WORK+RESET_E+2*LATCH)
        require(hit["e"]==(k+1)*WORK+RESET_E+2*LATCH)
        bills.append([k,non["t"],non["e"],hit["t"],hit["e"]])
    return dict(centi_units=True,budget=BUDGET,low=CHEAP,high=DEAR,
                switch=SWITCH,capacity=ans,guaranteed_costs=bills)


def retention():
    """Remove one saved change, then do a real R stroke on a separate replica.
    Four independent interventions are diagnostics, outside the production bill.
    """
    out = {}
    for mobile in (0,1):
        outcomes = {}
        for name,reset_bit,reset_jig in (("keep",0,0),("bit_only",1,0),
                                       ("jig_only",0,1),("both",1,1)):
            good = []
            for s in (0,1):
                for x1,x2 in product(range(2),repeat=2):
                    theta = 1-s
                    _,err,ss,tt,_,_ = contact(s,theta,x1,mobile,"A")
                    require(err==1 and ss==tt)
                    _,bad,*_ = contact(s if reset_bit else ss,
                                       theta if reset_jig else tt,x2,mobile,"R")
                    good.append(1-bad)
            require(len(set(good))==1)
            outcomes[name] = good[0]
        require(list(outcomes.values()) == [1,mobile,1-mobile,0])
        out["mobile" if mobile else "fixed"] = outcomes
    return out


def reverse_test():
    # Reversible slotted rail with mandatory +/- one tooth per access.
    # R(x) holds state; explicit W(x) sets s to s XOR x. Signed movement
    # equals 2*(s XOR x)-1 in both cases. Extra reads can choose either sign.
    checks = 0
    for n in range(1,7):
        for word in product(range(4),repeat=n):
            s = d = 0
            for op in word:
                y = s^(op&1)
                d += 2*y-1
                if op>=2:
                    s = y
            require((d-n)%2==0)
            # Reachable positions independently generated by literal read pulses.
            rem = set(range(-3,4))
            seen = {d}
            for t in range(n+4):
                for goal in rem & seen:
                    require(t == abs(goal-d))
                    rem.remove(goal)
                    checks += 1
                if not rem:
                    break
                seen = {q+2*(s^x)-1 for q in seen for x in (0,1)}
            require(not rem)
    return checks


def continuous():
    # Use rational numbers to avoid round-off at the stability boundary.
    counts = {"one_step":0, "contract":0, "neutral":0, "expand":0}
    for i,j in product(range(13),repeat=2):
        a,b = Fraction(i,10),Fraction(j,10)
        s,t = Fraction(-2),Fraction(3)
        for _ in range(6):
            err = t-s
            s,t = s+a*err,t-b*err
            require(t-s==(1-a-b)*err)
        ratio = abs(1-a-b)
        key = ("one_step" if ratio==0 else "contract" if ratio<1
               else "neutral" if ratio==1 else "expand")
        counts[key] += 1
    return counts


def main():
    p = argparse.ArgumentParser(description=__doc__)
    group = p.add_mutually_exclusive_group()
    group.add_argument("--out",type=Path)
    group.add_argument("--check",type=Path)
    args = p.parse_args()
    obj = dict(truth=truth_checks(),steps=unconstrained(),prices=priced(),retention=retention(),
               rail_tests=reverse_test(),gain_grid=continuous())
    files = {"results.json": json.dumps(obj,ensure_ascii=False,indent=2)+"\n"}
    tab = ["sequence\tjig\tstroke\tmode\tx\ts\ttheta\ty\tmiss\tbit_flip\tjig_flip\ts_next\ttheta_next"]
    for w, worlds in obj["steps"]["traces"].items():
        for name,z in zip(("fixed","mobile"),worlds):
            for entry in z["steps"]:
                tab.append("\t".join(map(str,[w,name]+entry)))
    files["strokes.tsv"] = "\n".join(tab)+"\n"
    for name,body in files.items():
        if args.out:
            args.out.mkdir(exist_ok=True,parents=True)
            (args.out/name).write_bytes(body.encode())
        if args.check:
            require((args.check/name).read_bytes()==body.encode(),name+" differs")
    print(obj["prices"])
    print(obj["gain_grid"],obj["rail_tests"])
    print("All checks passed.")


if __name__ == "__main__":
    main()
