# SPDX-FileCopyrightText: 2026 理想物理学习机研究项目
# SPDX-License-Identifier: LicenseRef-MITNC-1.0

"""Round 95. Set-valued dynamics. All branches are universal, never weighted.
Run python -B -W error src/spin_set95.py from the project root.
"""
from fractions import Fraction as Q
from functools import lru_cache
from itertools import combinations, product
from pathlib import Path
import json

if not __debug__:
    raise RuntimeError("Use assertions")

M = 2  # Optional exits per branch
GAUGES = tuple('C'+str(j) for j in range(M))
BASIC = ('F', 'V', 'P0', 'P1')
WORLD = tuple(product(range(2), range(2), range(1 << M)))
ACTIONS = tuple(range(4))
POINTS = tuple(range(1 + 4*(M+1)))


def allowed(theta, x):
    u, v, c = theta
    a = 2*(x ^ u) + v
    first = 1 + (1+M)*a
    return frozenset([0, first] + [first+j+1 for j in range(M) if (c >> j) & 1])


def platform(a):
    return frozenset([0] + [1 + (1+M)*a + k for k in range(1+M)])


def signals(theta, probe):
    u,v,c = theta
    if probe == 'F':return (u,)
    if probe == 'V':return (v,)
    if probe in GAUGES:return ((c >> int(probe[1:])) & 1,)
    return tuple(sorted(allowed(theta, int(probe[1:]))))


def check_actions():
    for theta in WORLD:
        u,v,c=theta
        for x,a in product(range(2), ACTIONS):
            outcomes = allowed(theta, x)
            assert 0 in outcomes and outcomes.issubset(POINTS)
            assert min(int(z in platform(a)) for z in outcomes)==(a==2*(x^u)+v)
            observed={((z-1)//(M+1))%2 for z in outcomes if z}
            assert observed=={v}
        for j in range(M):
            theta2=(u,v,c^(1<<j))
            for probe in BASIC+GAUGES:
                overlap=set(signals(theta,probe)) & set(signals(theta2,probe))
                assert bool(overlap)==(probe!=GAUGES[j])
    # All 16 legal support pairs differ, but only four action pairs differ.
    assert len({tuple(allowed(t,x) for x in range(2)) for t in WORLD})==len(WORLD)
    assert len({tuple(2*(t[0]^x)+t[1] for x in range(2)) for t in WORLD})==4


def action_value():
    # Cap the final deployed table at 2**b action patterns. To upper bound a
    # fixed future x=0 we allow a different table for that x. Passive trials
    # take the legal common reply 0, not an average over possible replies.
    @lru_cache(None)
    def best(world,q,i,codebook):
        ans=max(sum(2*t[0]+t[1]==a for t in world) for a in codebook)
        if not q:return ans
        for p in BASIC+GAUGES:
            active=int(p=='V' or p in GAUGES)
            if active>i:continue
            groups={}
            for t in world:
                y=signals(t,p)[0]  # common 0 for all passive probes
                groups.setdefault(y,[]).append(t)
            if len(groups)==1:continue
            ans=max(ans,sum(best(tuple(g),q-1,i-active,codebook)
                            for g in groups.values()))
        return ans
    rows=[]
    for q,i,b in product(range(5),range(5),range(3)):
        if i>q:continue
        ans=max(best(WORLD,q,i,cb) for cb in combinations(ACTIONS,1<<b))
        assert Q(ans,len(WORLD))==Q(1<<min(q,b,1+i,2),4)
        rows.append(dict(q=q,interventions=i,bits=b,score=str(Q(ans,len(WORLD)))))
    return rows


def depth_table():
    # The verifier checks all possible individual replies. The controller
    # sees only the one reply selected on its current history.
    @lru_cache(None)
    def solvable(world,q,i,mode,allow):
        if mode=='joint':ids=set(world)
        elif mode=='G':ids={(v,c) for u,v,c in world}
        else:ids={2*u+v for u,v,c in world}
        if len(ids)<=1:return True
        if q==0:return False
        for p in BASIC+(GAUGES if allow else ()):
            active=int(p=='V' or p in GAUGES)
            if active>i:continue
            groups={}
            for t in world:
                for y in signals(t,p):groups.setdefault(y,[]).append(t)
            if any(len(g)==len(world) for g in groups.values()):continue
            if all(solvable(tuple(g),q-1,i-active,mode,allow)
                   for g in groups.values()):
                return True
        return False
    rows=[]
    for mode,allow,q,i in product(('joint','G','action'),(False,True),range(6),range(6)):
        if i>q:continue
        ok=solvable(WORLD,q,i,mode,allow)
        expect=(q>=2 and i>=1) if mode=='action' else (
            allow and q>=M+1+int(mode=='joint') and i>=M+1)
        assert ok==expect
        rows.append(dict(target=mode,extra_gauges=allow,q=q,interventions=i,possible=ok))
    return rows


def verify_thermal():
    # Exact MAP search at p=3/4. Nuisance c is fixed and even revealed for
    # the upper bound. Enumerate every mapping from known signs to two bits.
    rows={}
    for mask in (0,1,2,3):
        states=sorted(set(v&mask for v in ACTIONS))
        best=Q(-1)
        for outputs in product(ACTIONS,repeat=len(states)):
            enc=dict(zip(states,outputs))
            score=Q(sum(max(3**(2-(enc[a&mask]^y).bit_count()) for a in ACTIONS)
                        for y in ACTIONS),4*16)
            best=max(best,score)
        assert best==[Q(1,4),Q(3,8),Q(3,8),Q(9,16)][mask]
        rows[mask]=dict(encoders=4**len(states),best=str(best))
    return rows


def reversible_end(knowledge,command,load,x,final,shift=0):
    # 0 = charged and on ground, 1..4 = one raised comb.
    if load==0 and command==(knowledge^(2*x)^shift):
        return (0 if final else knowledge),0,1+command
    if load and command==0:
        y=load-1
        k=y^(2*x)^shift
        if knowledge==(0 if final else k):
            return k,y,0
    return knowledge,command,load


def trace_all():
    for z in product(ACTIONS,ACTIONS,range(5),range(2),(False,True)):
        assert reversible_end(*reversible_end(*z),*z[-2:])==z[:3]
    rows=[]
    for heat,mask in product((0,1),range(4)):
        hold=heat
        p=Q(3,4) if heat else Q(1)
        totals={xs:Q(0) for xs in product(range(2),repeat=4)}
        for theta,xs,e in product(WORLD,product(range(2),repeat=4),ACTIONS):
            u,v,c=theta
            prepared=(2*u+v)&mask
            knowledge=prepared^e
            pe=p**(2-e.bit_count())*(1-p)**e.bit_count()
            command=0
            score=0
            for k,x in enumerate(xs):
                command^=knowledge^(2*x)
                knowledge,command,load=reversible_end(knowledge,command,0,x,k==3)
                score+=min(int(z in platform(load-1)) for z in allowed(theta,x))
                assert command==0
            assert knowledge==command==0
            totals[xs]+=score*pe
        # No distribution is needed for the visible input sequence.
        assert len(set(totals.values()))==1
        total=next(iter(totals.values()))/len(WORLD)
        assert total==4*p**mask.bit_count()/2**(2-mask.bit_count())
        ticks=3+hold+4*2+1
        fuel=3+hold+4*(M+4)+1
        assert (ticks,fuel)==(12+hold,28+hold)
        rows.append(dict(heat=heat,learned_mask=mask,guaranteed_mean=str(total),ticks=ticks,
                         fuel=fuel,load_energy=4*(M+2),other_energy=fuel-4*(M+2)))
    return rows


def rotating_guesses():
    # Phase wiring can rotate the unknown signs without using an outcome.
    rows=[]
    for h,mask in product((0,1),ACTIONS):
        p=Q(3,4) if h else Q(1)
        cycle=[z for z in ACTIONS if not (z&mask)]
        totals=set()
        for theta,xs in product(WORLD,product(range(2),repeat=4)):
            u,v,c=theta
            value=0
            for error in ACTIONS:
                pe=p**(2-error.bit_count())*(1-p)**error.bit_count()
                if not pe:continue
                knowledge=((2*u+v)&mask)^error
                count=0
                for k,x in enumerate(xs):
                    shift=cycle[k%len(cycle)]
                    cmd=knowledge^(2*x)^shift
                    knowledge,cmd,load=reversible_end(knowledge,cmd,0,x,k==3,shift)
                    assert cmd==0
                    count+=min(int(z in platform(load-1)) for z in allowed(theta,x))
                    if h==0:
                        assert count>=(k+1)//len(cycle)
                assert knowledge==0
                value+=pe*count
            totals.add(value)
        assert totals=={4*p**mask.bit_count()/len(cycle)}
        rows.append(dict(heat=h,learned_mask=mask,guesses=cycle,
                         guaranteed_mean_each_setting=str(next(iter(totals)))))
    return rows


def lifetime():
    rows=[]
    for h,p in [(0,Q(1)),(1,Q(3,4))]:
        for n in range(1,10):
            scores={}
            for mask,cost in enumerate((0,2,1,3)):
                maxjobs=min((2*n-cost)//2,((M+4)*n-cost)//(M+4))
                maxjobs=max(0,maxjobs)
                val=maxjobs*p**mask.bit_count()/2**(2-mask.bit_count())
                scores[mask]=val
            rows.append(dict(heat=h,n=n,blank=str(scores[0]),only_G=str(scores[1]),
                             only_f=str(scores[2]),both=str(scores[3])))
            assert (scores[3]>max(scores[0],scores[1],scores[2]))==(n>=(5 if h else 4))
    return rows


if __name__=='__main__':
    check_actions()
    result=dict(optional_branches=M, action_bound=action_value(),identification=depth_table(),
                encoders_at_p_three_quarters=verify_thermal(),closed_cycles=trace_all(),
                all_settings=rotating_guesses(),equal_deadline=lifetime())
    print('Checked',len(result['action_bound']),'budget cases,',
          len(result['identification']),'identification cases')
    for row in result['closed_cycles']:print(row)
    Path(__file__).with_suffix('.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
