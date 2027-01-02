"""第 115 轮。Python 3.10+ 标准库。--out DIR 导出，--check DIR 复算并逐字节检查。
依赖项目原有的 ../jot_operators.py，备份保留相对目录。
"""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
from itertools import permutations, product, islice
from math import comb, factorial
from pathlib import Path
from random import Random
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import jot_operators as jot

JHASH="cf150729c13c91bdb1cfff438af1516ea2f19c50c70fc125c377b8123c1ee41a"
N = 32
PERMS=list(permutations(range(5)))
SLOTS = 1200
PRICE=3*755+8*SLOTS+8+1+1  # candidate write, decode, erase, 8 runs, comparisons, verdict, advance
OVERHEAD=8*32+3*(120*64+320)
SEED=115
RUNS=4096
I=(("S","K"),"K")
TRUE=(I,"K")
FALSE=("K",I)
def occurs(x,t):
    if isinstance(t,str): return x==t
    return occurs(x,t[0]) or occurs(x,t[1])

def abstract(x,t):
    if t==x: return I
    if not occurs(x,t): return ("K",t)
    a,b=t
    if b==x and not occurs(x,a): return a
    return (("S",abstract(x,a)),abstract(x,b))

def encode(t):
    if t=="S": return "11111000"
    if t=="K": return "11100"
    return "1"+encode(t[0])+encode(t[1])

def make_jot(table):
    """Bit i is the output on the 3-bit input i. Both constant leaves cost the same."""
    v=[TRUE if table>>i&1 else FALSE for i in range(8)]
    for x in "zyx":
        v=[((x,v[i+1]),v[i]) for i in range(0,len(v),2)]
    t=v[0]
    for x in "zyx":
        t=abstract(x,t)
    return encode(t)

def truth(table):
    return "".join(str(table>>i&1) for i in range(8))

def validate_jot():
    assert sha256((HERE.parent/"jot_operators.py").read_bytes()).hexdigest()==JHASH
    data=[]
    x0,x1=jot.decode("10"),jot.decode("100")
    # Measure the direct natural-number prefix, without using it as the strong baseline.
    prefix={}
    for i,_,s in jot.boolean_tables("10","100",1023,SLOTS):
        prefix.setdefault(s,i)
    costs=Counter()
    for table in range(256):
        code=make_jot(table)
        fn=jot.decode(code)
        counts=[]
        out=[]
        for args in product([x0,x1],repeat=3):
            value,steps=jot.head(fn,*args,"1","0",steps=SLOTS)
            assert value in ("0","1")
            out.append(value)
            counts.append(steps)
            costs[steps]+=1
        assert ''.join(out)==truth(table)
        assert len(code)==755 and sum(counts)==9300
        data.append(dict(table_index=table,tag=table&7,body=table>>3,
                         output=''.join(out),reductions=sum(counts),jot=code))
    assert len(set(p["jot"] for p in data))==256
    # Verify that a fixed 755-cell template can stream every code one bit per cell.
    sources=Counter()
    for column in zip(*(p["jot"] for p in data)):
        if len(set(column))==1:
            sources["constant"]+=1
            continue
        matches=[j for j in range(8) if all((int(v)^int(column[0]))==((i>>j)&1)
                                             for i,v in enumerate(column))]
        assert len(matches)==1
        sources[str(matches[0])]+=1
    assert sources["constant"]==707 and all(sources[str(i)]==6 for i in range(8))
    first={}
    for n,b,fn in islice(jot.operators(),1023):
        out=[]
        for args in product([x0,x1],repeat=3):
            try: v,_=jot.head(fn,*args,"1","0",steps=SLOTS)
            except TimeoutError: break
            if v not in ('0','1'): break
            out.append(v)
        if len(out)==8: first.setdefault(''.join(out),n)
    return data,dict(semantic_count=len(data),code_bits=755,full_cost=9300,
        row_costs=dict(sorted(costs.items())),template_counts=dict(sorted(sources.items())),
        raw_jot_1_to_1023_arity3=first,
        raw_jot_1_to_1023_arity2=prefix,compiler_sha256=JHASH)

def permute(x,p):
    return sum(((x>>i)&1)<<j for j,i in enumerate(p))

# Host cache for batch verification. In the price model each permute call is billed,
# there is no table of the answers or of all 3840 output transformations on the learner.
ROWS=[[permute(x,p) for x in range(N)] for p in PERMS]

def posterior(old,new):
    """Prior receives k+1 completed A bodies and ONLY the k accepted B bodies."""
    assert len(old)==len(new)+1 and 1<=len(new)<=3
    possible=Counter()
    for row in ROWS:
        flip=row[old[0]] ^ new[0]
        if all(row[old[i]] ^ flip == new[i] for i in range(1,len(new))):
            possible[row[old[-1]] ^ flip]+=1
    if possible:
        assert len(set(possible.values()))==1 and set(possible).isdisjoint(new)
    return possible

def bucket_k(u,d):
    """Alternative count from normalized column signatures, no wiring search."""
    if len(u)==1: return 1<<d
    base=u[0]
    bins={}
    for pos in range(d):
        key=tuple((a^base)>>pos&1 for a in u[1:-1])
        bins.setdefault(key,[]).append((u[-1]^base)>>pos&1)
    result=1
    for col in bins.values(): result*=comb(len(col),sum(col))
    return result

def compositions(n,k):
    if k==1:
        yield (n,)
    else:
        for i in range(n+1):
            for rest in compositions(n-i,k-1):
                yield (i,)+rest

def multiset_hist(d,k):
    """Exact distribution using exchangeability of the d columns, after forcing u0=0."""
    if not k: return Counter({1<<d:1})
    hist=Counter()
    for counts in compositions(d,1<<k):
        cols=[c for c,n in enumerate(counts) for _ in range(n)]
        states=[0]+[sum(((c>>i)&1)<<j for j,c in enumerate(cols)) for i in range(k)]
        if len(set(states))!=len(states): continue
        w=factorial(d)
        for n in counts: w//=factorial(n)
        hist[bucket_k(states,d)]+=w
    return hist

def simple_frac(x):
    return dict(ratio=str(x),value=round(float(x),9))

def exact(d):
    hist=[]
    for k in range(4):
        h=multiset_hist(d,k)
        if d==5:
            brute=Counter(bucket_k((0,)+z,5) for z in permutations(range(1,N),k))
            assert brute==h
        assert sum(h.values())==factorial(2**d-1)//factorial(2**d-1-k)
        hist.append(h)
    means=[F(sum(n*v for n,v in h.items()),sum(h.values())) for h in hist]
    hits=[F(sum(h.values()),1) for h in hist]
    at1=[sum(F(v,n) for n,v in h.items())/mass for h,mass in zip(hist,hits)]
    cost=[(n+1)/2 for n in means]
    cold=[F((1<<d)-k+1,2) for k in range(4)]
    old=sum(cold)
    course=old+sum(cost)
    base=old*2
    if d==5:
        assert means==[32,F(251,31),F(133,31),F(75,31)]
        assert course==F(5481,62) and base==126
    return dict(bits=d,hist=[dict(sorted(h.items())) for h in hist],
        mean_choices=list(map(simple_frac,means)),first_success=list(map(simple_frac,at1)),
        mean_B=list(map(simple_frac,cost)),mean_cold_B=list(map(simple_frac,cold)),
        total=simple_frac(course),cold=simple_frac(base),
        raw_gain=simple_frac(base-course),B_total=simple_frac(sum(cost)))

def charge(stats):
    cold=F(stats["cold"]["ratio"])
    learned=F(stats["total"]["ratio"])
    a=cold*PRICE
    b=learned*PRICE+OVERHEAD
    extra=(cold-learned)*PRICE
    independent=a+OVERHEAD
    assert PRICE==11875 and OVERHEAD==24256
    return dict(slot=PRICE,extra=OVERHEAD,base_ticks=simple_frac(a),active_ticks=simple_frac(b),
        net_fraction=simple_frac(1-b/a),break_even_ticks=simple_frac(extra),
        min_structured_fraction=simple_frac(F(OVERHEAD)/extra),
        unrelated_ticks=simple_frac(independent),last_deadline_ticks=7*PRICE,
        last_worst=6*PRICE+120*64+320+32,last_cold_success="7/29",
        naive_from_scratch=132,max_active_ticks=(122+32+10+10+6)*PRICE+OVERHEAD,
        max_cold_ticks=244*PRICE)

def check_fibers():
    """Normalize past poses to identity; exhaust all ordered prefixes with U0=0."""
    count=0
    for k in (1,2,3):
        for rest in permutations(range(1,32),k):
            u=(0,)+rest
            ways=posterior(u,u[:-1])
            assert len(ways)==bucket_k(u,5) and u[-1] in ways
            count+=1
    return count

def order_for(old,new,k,method):
    """All observations are completed preceding tasks. No access to hidden T or the next answer."""
    pool=[z for z in range(32) if z not in new]
    prefix=()
    weights={}
    if method=="copy":
        prefix=(old[k],)
    if k and method=="patch":
        prefix=(old[k]^old[k-1]^new[-1],)
    if k and method=="learn":
        weights=posterior(old[:k+1],new)
        prefix=weights
    result=[z for z in pool if z in prefix]+[z for z in pool if z not in prefix]
    assert sorted(result)==pool
    return result,weights

def run_game(u,v,method,record=False):
    """Verifier cache is outside the machine; the candidate chosen by it is never shown.
    An attempted template is charged its full cost even when an early input is wrong.
    """
    a=[]
    b=[]
    counts=[]
    log=[]
    for tag in range(8):
        k=tag%4
        if tag<4:
            order=[x for x in range(32) if x not in a]
            weights={}
        else:
            order,weights=order_for(a,b,k,method)
        # Build the challenge only inside the verifier.
        answer=tag | ((u if tag<4 else v)[k]<<3)
        for r,x in enumerate(order,1):
            candidate=tag | (x<<3)
            passed=(candidate==answer)       # valid after exhaustive independent Jot audit
            if record:
                log.append(dict(stage='AB'[tag//4]+str(k),trial=r,tag=tag,
                    prior_maps=sum(weights.values()) if weights else (3840 if tag==4 else 0),
                    prior_bodies=len(weights) if weights else (32 if tag==4 else 0),
                    candidate=x,table_index=candidate,outputs=truth(candidate),verdict=int(passed)))
            if passed:
                (a if tag<4 else b).append(x)
                counts.append(r)
                break
        else: raise AssertionError('no fallback')
    assert tuple(a)==tuple(u) and tuple(b)==tuple(v)
    return counts,log

def stream(rng):
    u=tuple(rng.sample(range(32),4))
    p=rng.randrange(120)
    mask=rng.randrange(32)
    v=tuple(ROWS[p][x]^mask for x in u)
    null=tuple(rng.sample(range(32),4))
    return u,v,null,p,mask

def simulation():
    rng=Random(SEED)
    groups={name:[] for name in ('linked','linked_disjoint_bodies','unlinked')}
    for _ in range(RUNS):
        u,v,null,p,mask=stream(rng)
        for name,w in [('linked',v),('unlinked',null)]:
            row={}
            for method in ('cold','copy','patch','learn'):
                n,_=run_game(u,w,method)
                row[method]=sum(n)
                if method=='learn':
                    row["final_trials"]=n[-1]
                    row["first_hit"]=int(n[-1]==1)
            row['win_net']=int((row['cold']-row['learn'])*PRICE>OVERHEAD)
            groups[name].append(row)
            if name=='linked' and set(u).isdisjoint(w):
                groups['linked_disjoint_bodies'].append(row)
    result={}
    for name,rows in groups.items():
        result[name]=dict(games=len(rows),**{x:round(sum(r[x] for r in rows)/len(rows),6)
                                             for x in rows[0]})
    return result

def tsv(rows):
    return '\n'.join('\t'.join(map(str,line)) for line in
                     [list(rows[0])]+[list(row.values()) for row in rows])+'\n'

def real_replay(programs):
    """One complete end-to-end run. Rebuild and execute every candidate with raw SKI steps."""
    u,v,_,p,mask=stream(Random(SEED))
    counts,log=run_game(u,v,'learn',True)
    total=0
    bit=[jot.decode('10'),jot.decode('100')]
    seen=set()
    for line in log:
        tag=line['tag']
        candidate=line['table_index']
        assert candidate not in seen
        seen.add(candidate)
        code=make_jot(candidate)
        assert code==programs[candidate]['jot']
        program=jot.decode(code)
        actual=[]
        for args in product(bit,repeat=3):
            value,time=jot.head(program,*args,'1','0',steps=SLOTS)
            actual.append(value)
            total+=time
        target=truth(tag | ((u+v)[tag]<<3))
        assert int(''.join(actual)==target)==line['verdict']
    assert total==len(log)*9300
    return dict(A=u,B=v,wiring=PERMS[p],flip=mask,trials=counts,
                cold=run_game(u,v,'cold')[0],reductions=total,paid_ticks=PRICE*len(log)+OVERHEAD),log

def outputs():
    programs,summary=validate_jot()
    summary["prefixChecks"]=check_fibers()
    stats=exact(5)
    costs=charge(stats)
    extended=exact(8)
    sim=simulation()
    replay,log=real_replay(programs)
    info=dict(round=115,verification=summary,primary=stats,price=costs,without_tags=extended,
              seed=SEED,simulations=sim,replay=replay)
    out=[]
    for i in range(4):
        for k,n in stats['hist'][i].items():
            out.append(dict(stage='B'+str(i),possible=k,frequency=n,
                            total=sum(stats['hist'][i].values()),mean_attempts=(k+1)/2))
    return {'results.json':json.dumps(info,ensure_ascii=False,indent=2)+'\n',
            'choices.tsv':tsv(out),'jot256.tsv':tsv(programs),'replay.tsv':tsv(log)}

def main():
    parser=ArgumentParser()
    g=parser.add_mutually_exclusive_group(required=True)
    g.add_argument('--check',type=Path)
    g.add_argument('--out',type=Path)
    args=parser.parse_args()
    if not __debug__: raise RuntimeError('Please run without -O')
    root=args.out or args.check
    if args.out: root.mkdir(exist_ok=True,parents=True)
    for name,data in outputs().items():
        p=root/name
        if args.out: p.write_bytes(data.encode('utf-8'))
        elif p.read_bytes()!=data.encode('utf-8'): raise SystemExit('Mismatch: '+name)
        print(('Wrote' if args.out else 'Verified'),name)
if __name__=='__main__': main()
