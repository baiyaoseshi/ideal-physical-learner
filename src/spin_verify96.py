# SPDX-FileCopyrightText: 2026 理想物理学习机研究项目
# SPDX-License-Identifier: LicenseRef-MITNC-1.0

"""Independent forward, actual-result replay of D and P. No Bellman imports."""
from itertools import product
from fractions import Fraction as Q
from pathlib import Path
import json
import numpy as np

if not __debug__:
    raise RuntimeError('Enable assertions')

ROOT=Path(__file__).parent
SIGNS=(1,-1)
ZERO=(0,0,0)


def symbol(h,i,law):
    if law=='D' or i==0:
        return ((h[i],Q(1)),)
    return ((h[i],Q(7,8)),(-h[i],Q(1,8)))


def code(d):
    a,b,c=d
    assert a*b==c
    return 2*int(a==1)+int(b==1)


def replay(policy,c,prices,law):
    joints=[]
    nodes=policy['states']
    used=set()
    for s,g in product(SIGNS,repeat=2):
        h=(s,g,s*g)
        def walk(key,prob,raw,trial,read,batches,word,score,variance):
            z=nodes[key]
            used.add(key)
            assert len(raw)+z['free']==8
            assert z['units']==c*(24-trial-batches)-read
            m=z['mask']
            d=z['action']
            reps=z['batches']
            live=z['phase']=='production'
            if live:
                assert word==code(d)
            if not m:
                assert live
                ext=score
                var=variance
                for k in range(3):
                    p=sum((p for y,p in symbol(h,k,law) if y==d[k]),Q())
                    ext+=3*reps*p
                    var+=3*reps*p*(1-p)
                p=batches+reps
                T=3+12*(p+trial)+prices[0]*read
                W=3+21*(p+trial)+prices[1]*read
                assert T<=291 and W<=507 and W==9*p+12*p+21*trial+3+read*prices[1]
                # A final controlled XOR with code from the retained tray.
                assert word ^ code(d)==0
                joints.append((prob,ext,ext**2+var,p,trial,read,T,W))
                return
            items=tuple(k for k,n in enumerate(m) for _ in range(n))
            add,spread=Q(0),Q(0)
            if live:
                assert reps==1
                for k in range(3):
                    ok=sum((p for y,p in symbol(h,k,law) if y==d[k]),Q())
                    add+=(3-m[k])*ok
                    spread+=(3-m[k])*ok*(1-ok)
            else:
                assert sum(m)==1 and reps==word==0
            # Each production result reaching the controller is just equality.
            for ys in product(*(symbol(h,k,law) for k in items)):
                seen=[0,0,0]
                pins=[]
                likelihood=prob
                earned=0
                for k,(target,chance) in zip(items,ys):
                    likelihood*=chance
                    if live:
                        feedback=int(target==d[k])
                        earned+=feedback
                        sign=d[k]*(2*feedback-1)
                    else:
                        sign=target
                    assert sign==target
                    pins.append(sign)
                    seen[k]+=sign==1
                nxt=z['children'][''.join(map(str,seen))]
                new=nodes[nxt]['action']
                delta=(code(d) if live else 0)^(code(new) if new else 0)
                assert len({i^delta for i in range(4)})==4
                walk(nxt,likelihood,raw+pins,trial+int(not live),read+(sum(m) if live else 0),
                     batches+reps,word^delta,score+earned+add,variance+spread)
        entry=nodes[policy['root']]
        walk(policy['root'],Q(1,4),[],0,0,0,code(entry['action']) if entry['action'] else 0,Q(),Q())
    assert used==set(nodes)
    assert sum(r[0] for r in joints)==1
    mean,m2,p,n,q,T,W=[sum(r[0]*r[i] for r in joints) for i in range(1,8)]
    assert mean==Q(policy['total'])
    return dict(mean=mean,variance=m2-mean**2,batches=p,cal=n,read=q,ticks=T,energy=W,
                failures=9*p-mean,paths=len(joints),states=len(used))


def physical_sample(size=200000):
    # P at credit density three. Simulate every dynamic lift of every attempted batch.
    rng=np.random.default_rng(962412)
    s,g=rng.choice(SIGNS,(2,size))
    def turn(base):
        return base*np.where(rng.integers(8,size=size)==0,-1,1)
    def batch(a,b):
        out=[b==turn(g) for _ in range(3)]
        others=[a*b==turn(s*g) for _ in range(3)]
        return 3*(a==s).astype(np.int32)+np.sum(out+others,axis=0),out
    one=np.ones_like(g)
    scores,bells=batch(one,one)
    f_read=2*(one==s)-1
    g1,g2=[2*v-1 for v in bells[:2]]
    clash=g1!=g2
    d=np.where(clash,one,g1)
    # Batch two is scored on both paths. Only clashes pay for the three results.
    v,bells=batch(f_read,d)
    scores+=v
    vote=d*np.sign(sum(2*x-1 for x in bells))
    final=np.where(clash,vote,d)
    for k in range(20):
        scores+=batch(f_read,final)[0]
    scores+=(~clash)*batch(f_read,final)[0]
    return dict(seed=962412,campaigns=size,mean=float(scores.mean()),
                conflict=float(clash.mean()),standard_error=float(scores.std(ddof=1)/np.sqrt(size)),
                pair_rate=float(np.mean((final==g)&(f_read==s))))


def main():
    data=json.loads((ROOT/'spin_policy96.json').read_text(encoding='utf8'))
    table={}
    for law,blocks in data['laws'].items():
        table[law]={}
        for c,row in blocks.items():
            replay_set={**row['policies'],'once':row['once']}
            table[law][c]={tag:replay(z,int(c),data['costs'][c],law)
                           for tag,z in replay_set.items()}
    x=table['P']['3']['live']
    assert x['mean']==Q(9,2)+Q(25,32)*22*Q(204,25)+Q(7,32)*(6+20*Q(4125,512))
    assert x['read']==Q(117,32) and x['failures']==Q(97161,4096)
    sim=physical_sample()
    print(x,sim)
    ports={name:{law:replay(z,3,data['costs']['3'],law) for law,z in both.items()}
           for name,both in data['ports'].items()}
    out={'exact':table,'ports':ports,'numerical':sim}
    (ROOT/'spin_verify96.json').write_text(json.dumps(out,default=str,indent=2)+'\n',encoding='utf8')


if __name__=='__main__':
    main()
