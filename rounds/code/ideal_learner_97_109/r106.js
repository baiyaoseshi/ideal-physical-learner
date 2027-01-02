// R106. Standard JS, same five edge operations as R103-R105, new small circuit.
// The tables in this file are for small operands. No 32-bit overflow on these cases.
"use strict";
const seq=n=>Array.from({length:n},(_,i)=>i);
const check=(a,msg="check failed")=>{if(!a)throw Error(msg);};
const U=65535,PC=new Uint8Array(65536);
for(let n=1;n<=U;n++)PC[n]=PC[n>>1]+(n&1);
const ops=["mul","3(w,x)","3(x,w)",".5(w,x)",".5(x,w)"];
function plus(a,b,r){
 if(r===3){while(b){let c=a&b;a|=b;b=c<<1;}return a;}
 a*=128;b*=128;
 while(b){let c=a&b;check(!(c&1));a^=b;b=c>>>1;}
 return a/128;
}
function edge(k,w,x){
 if(k===0)return w*x;
 if(k===2||k===4)[w,x]=[x,w];
 let z=0;for(let i=0;i<x;i++)z=plus(z,w,k<=2?3:.5);
 return z;
}

const S=seq(16),masks=S.slice(1),singles=[1,2,4,8];
function model(k,i1=1,i2=2,i3=1){
 const words=S.map(s=>{
  const w=seq(4).map(i=>1+(s>>i&1));let word=0;
  for(let x=0;x<4;x++)for(let y=0;y<4;y++){
   const a=Math.floor(edge(k,w[0],x)+y+i1)&3;
   const b=Math.floor(edge(k,w[1],y)+x+i2)&3;
   const z=Math.floor(edge(k,w[2],a)+edge(k,w[3],b)+i3)&3;
   word|=(z>>1)<<(4*x+y);
  }
  return word;
 });
 const D=words.map(p=>words.map(q=>PC[p^q]));
 const better=S.map(s=>S.map(u=>S.reduce((a,t)=>a|((D[u][t]<D[s][t])<<t),0)));
 const stuck=S.map(s=>S.map(t=>D[s][t]>0&&singles.every(h=>D[s^h][t]>=D[s][t])));
 return {words,D,better,stuck};
}
// Exact dynamic program. A configuration and the compatible set of teachers
// are observable to a one-task policy. No transfer of experience across tasks.
function oracle(M,depth,candidates=masks){
 const {better,D}=M,cache=new Map(),path=new Map();
 function opt(s,set,d){
  if(!set)return [0,0];
  if(!d||PC[set]===1&&((set>>s)&1)){
   let e=0;for(let t=0;t<16;t++)if(set>>t&1)e+=D[s][t];
   return [(set>>s)&1,e];
  }
  let key=(d*16+s)*65536+set;
  const z=cache.get(key);if(z)return z;
  let hit=-1,err=Infinity,hm,em;
  for(const m of candidates){
   const u=s^m,yes=set&better[s][u];
   const a=opt(u,yes,d-1),b=opt(s,set^yes,d-1);
   if(hit<a[0]+b[0]){hit=a[0]+b[0];hm=m;}
   if(err>a[1]+b[1]){err=a[1]+b[1];em=m;}
  }
  cache.set(key,[hit,err]);path.set(key,[hm,em]);
  return [hit,err];
 }
 let hits=0,errors=0,blocked=0,esc=0;
 for(const s of S){
  const set=U^(1<<s),[a,b]=opt(s,set,depth);hits+=a;errors+=b;
  let ha=0,eb=0;
  for(const t of S)if(t!==s)for(let j=0;j<2;j++){
   let cur=s,left=set;
   for(let d=depth;d>0;d--){
    const z=path.get((16*d+cur)*65536+left);if(!z)break;
    const u=cur^z[j],yes=better[cur][u];
    if(D[u][t]<D[cur][t]){left&=yes;cur=u;}else left&=~yes;
    check((left>>t&1)===1);
   }
   if(j)eb+=D[cur][t];else{
    ha+=+(D[cur][t]===0);
    if(M.stuck[s][t]){blocked++;esc+=+(D[cur][t]===0);}
   }
  }
  check(a===ha&&b===eb);
 }
 return {depth,hits,errors,rate:hits/240,acc:1-errors/3840,blocked,esc};
}
function rng(seed){
 let a=seed>>>0;
 return ()=>{a=(a+0x6D2B79F5)|0;let t=a;t=Math.imul(t^t>>>15,t|1);
 t^=t+Math.imul(t^t>>>7,t|61);return ((t^t>>>14)>>>0)/4294967296;};
}
function shuffle(A,R){
 const a=A.slice();
 for(let i=a.length-1;i>0;i--){const j=Math.floor(R()*(i+1));[a[i],a[j]]=[a[j],a[i]];}
 return a;
}


// Per-task hard deadlines. Net state is reset for each problem.
// Selection uses its own settings, elapsed time/energy and one strict improvement bit only.
const Tmax=588,Emax=784;
function controller(p,c,u,trial,mode=0,dt=Tmax,de=Emax){
 // mode 1: forget between tasks; mode 2: only physically single-bit modifications;
 // mode 3: create joint edits ONLY by composing previously accepted edits.
 let T=144+6*u,E=184+12*u,r=0,tries=0,first=0,yesCount=0;
 let jointWin=0,firstKept=false;
 const entry=p,oldC=c;
 let paid=0;
 while(T+134+10*u<=dt&&E+172+20*u<=de){
   let z,c2=c;
   if(tries===0&&entry!==0)z=entry;
   else if(mode===2||mode===3){
     z=r^(1<<(c%4));c2=(c+1)%4;
   }else{
     // Propose each offset in a rotating order. Skip the incumbent and the first trial.
     z=c2;
     while(z===r||z===first){z=z===15?1:z+1;}
     c2=z===15?1:z+1;
   }
   const m=r^z,n=PC[m];
   T+=10*u;E+=20*u; // selected even if the rollback reserve is insufficient
   if(T+132+4*n>dt||E+168+8*n>de)break;
   if(!tries)first=z;
   c=c2;
   const ok=trial(m);
   if(!tries)paid=168+4*n*(2-ok)+20*u;
   T+=132+2*n*(2-ok);E+=168+4*n*(2-ok);
   if(ok){
     r=z;yesCount++;if(n>1)jointWin++;
     if(!tries&&entry)firstKept=true;
   }
   tries++;
 }
 // Cache the best displacement, not the teacher settings.
 // Single-only mode never replays multi-bit changes.
 const saved=mode===1?0:mode===2&&PC[r]>1?0:r;
 check(T<=dt&&E<=de&&tries<=3&&oldC>=0);
 return {p:saved,c:mode===1?oldC:c,T,E,r,tries,first,jointWin,yesCount,firstKept,paid};
}
function stats(){
 return {n:0,hit:0,err:0,stuck:0,escape:0,solvedStuck:0,tries:0,time:0,energy:0,
    count3:0,oldJoint:0,jointTask:0,firstRight:0,combo:0,comboWin:0,asNew:0};
}
function absorb(a,x,D,s,t,blind,h,composite){
 a.n++;a.hit+=+(x.r===h);a.err+=D[s^x.r][t];a.tries+=x.tries;
 a.time+=x.T;a.energy+=x.E;a.count3+=+(x.tries===3);
 if(blind){a.stuck++;a.escape+=+(x.r!==0);a.solvedStuck+=+(x.r===h);}
 if(PC[h]>1){a.jointTask++;a.oldJoint+=+(x.first===h);}
 a.firstRight+=+(x.first===h);
 a.combo+=+composite;a.comboWin+=+(composite&&x.first===h);
 a.asNew+=+(x.yesCount>1&&x.p===h);
}
function stat(a){
 let f=x=>+x.toFixed(6);
 return {N:a.n,rate:f(a.hit/a.n),acc:f(1-a.err/(16*a.n)),escape:f(a.escape/a.stuck),
  solvedStuck:f(a.solvedStuck/a.stuck),tries:f(a.tries/a.n),T:f(a.time/a.n),E:f(a.energy/a.n),
  pct3:f(a.count3/a.n),first:f(a.firstRight/a.n),jointFirst:f(a.oldJoint/a.jointTask),
  combined:a.combo,combinedRight:a.comboWin,newCombo:a.asNew};
}
// Streams are isolated. Every position contains all 16 starts x 15 relative targets.
// Starting states are different within each group of 16 (env 0) or 15 (env 1-3) tasks.
// Each stream's latent offset is redrawn at a hidden boundary (a repeat is possible).
function run(M,L,u=1,mode=0,seed=106,epochs=8,env=0){
 // env 0: fixed displacement. 1: fixed endpoint. 2: mixed, balanced in pairs of blocks. 3: displacement, 15 tasks.
 // mode 4: choose relative or absolute replay using scores. 5: absolute only.
 // mode 6: same as 4 with a flat first-trial energy in the score.
 const period=env?15:16;check(period%L===0&&(!env||L===15));
 const style=rng(seed+9800),coin=rng(seed+7300);
 let endpoint=false,usedRel=0,usedAbs=0,aligned=0,decisions=0;
 const {D,stuck}=M,R=rng(seed),C=rng(30000+seed);
 const tot=stats(),ages=seq(L).map(stats);
 const mem=seq(16).map(()=>seq(15).map(()=>({p:0,v:0,ss:[0,0],tie:+(coin()<.5),c:(mode===2||mode===3)?Math.floor(4*C()):1+Math.floor(C()*15),combo:false})));
 let targets=[],xs=[];
 for(let n=0;n<period*epochs;n++){
  if(n%period===0){
   xs=shuffle(S,R);
   endpoint=env===1||env===2&&(n%(2*period)===0?style()<.5:!endpoint);
  }
  if(n%L===0)targets=S.map(()=>shuffle(masks,R));
  for(let i=0;i<16;i++){
   const start=xs[n%period]^i;
   for(let j=0;j<15;j++){
    const h=targets[i][endpoint?(j+n%L)%15:j];
    const s=endpoint?(xs[0]^i^h):start,t=s^h,b=mem[i][j],blind=stuck[s][t];
    let cur=s;
    const trial=m=>{
      if(D[cur^m][t]<D[cur][t]){cur^=m;return 1;}
      return 0;
    };
    let arm=0;
    if(mode===5)arm=1;
    if((mode===4||mode===6)&&b.p){
      if(b.ss[0]===b.ss[1]){arm=b.tie;b.tie^=1;}
      else arm=+(b.ss[1]>b.ss[0]);
    }
    const entry=arm&&b.p?(b.v^s):b.p;
    const x=controller(entry,b.c,u,trial,mode);
    if(mode===2)check(x.jointWin===0);
    if(mode===3&&x.jointWin)check(PC[entry]>1&&x.firstKept);
    if((mode===4||mode===6)&&entry&&x.tries){
      const fee=mode===4?x.paid:180+20*u;
      b.ss[arm]=Math.floor(b.ss[arm]/2)+(x.firstKept?2*(200+20*u):0)-fee;
      check(Math.abs(b.ss[arm])<1024);
      decisions++;aligned+=+(arm===+endpoint);
      if(arm)usedAbs++;else usedRel++;
    }
    b.v=s^x.r;
    check((s^x.r)===cur);
    if(blind&&x.r)check(x.jointWin>0,"single escape");
    absorb(tot,x,D,s,t,blind,h,b.combo);
    absorb(ages[n%L],x,D,s,t,blind,h,b.combo);
    b.p=x.p;b.c=x.c;b.combo=x.yesCount>1&&PC[x.p]>1;
   }
  }
 }
 return {main:stat(tot),age:ages.map(stat),tot,decisions,aligned,usedRel,usedAbs};
}


// Geometry diagnostics and a reproducible two-task trace.
function geometry(M){
 const {D}=M;
 let paths=0,finish=0;
 for(const s of S)for(const t of S)for(const a of singles)for(const b of singles){
   if(D[s][t]>D[s^a][t]&&D[s^a][t]>D[s^a^b][t]){
    paths++;finish+=+((s^a^b)===t);
   }
 }
 const signals=S.map(t=>S.map(s=>singles.map(m=>+(D[s^m][t]<D[s][t])).join("")).join(""));
 return {paths,finish,distinct:new Set(signals).size};
}
function example(){
 const M=model(1),steps=[];
 let p=0,c=0;
 for(const s of [3,4]){
   let cur=s,t=s^3;
   const x=controller(p,c,1,m=>{
    const a=M.D[cur][t],b=M.D[cur^m][t];
    steps.push([s,cur,m,cur^m,a,b,+(b<a)]);
    if(b<a){cur^=m;return 1;}return 0;
   },3);
   check(x.r===3);p=x.p;c=x.c;
 }
 check(M.stuck[4][7]);
 return {steps,second:[0,...singles,3].map(m=>M.D[4^m][7])};
}
// Six hidden pair targets, identical responses to every single-element probe.
// The fixed decoder uses six indicators, three parity outputs and seven zeros.
function blindTest(k,mode=0){
 const H=masks.filter(m=>PC[m]===2);
 const W=S.map(s=>{
  const v=seq(4).reduce((z,i)=>z|(edge(k,s>>i&1,1)<<i),0);
  check(v===s);
  return (H.includes(v)?1<<H.indexOf(v):0)|((PC[v]&1)*448);
 });
 const D=S.map(s=>S.map(t=>PC[W[s]^W[t]]));
 const replies=moves=>new Set(H.map(t=>S.map(s=>moves.map(m=>+(D[s^m][t]<D[s][t])).join("")).join(""))).size;
 check(replies(singles)===1&&replies(masks)===6);
 let success=0,last=0,tests=0;
 const age=seq(16).map(()=>0);
 for(const h of H)for(const phase of masks){
   let p=0,c=mode===3?phase%4:phase,first=0;
   for(let a=0;a<16;a++){
     let s=0;
     const x=controller(p,c,1,m=>{
       if(D[s^m][h]<D[s][h]){s^=m;return 1;}return 0;
     },mode);
     p=x.p;c=x.c;tests+=x.tries;check(s===x.r);
     if(s===h){age[a]++;success++;if(!first)first=a+1;}
   }
   last=Math.max(last,first);
   if(mode===0)check(first>0);
 }
 return {success,total:1440,last,tests,age};
}
function separable(){
 const good=[];
 for(let a=0;a<4;a++)for(let b=0;b<4;b++)for(let c=0;c<4;c++){
   if(seq(5).every(k=>new Set(model(k,a,b,c).words).size===16))good.push([a,b,c]);
 }
 return good;
}


function study(k,offsets){
 const M=model(k);
 check(new Set(M.words).size===16);
 const fixed=oracle(M,3),single=oracle(M,3,singles);
 const main={},cost={},control={},transfer={},extra=[],robust=[];
 for(const L of [1,2,4,8,16]){
   const a=run(M,L,1,0,106,16);
   main[L]={...a.main,exact:a.tot.hit,age:a.age.map(z=>[z.rate,z.jointFirst])};
   check(a.tot.stuck===fixed.blocked*256);
 }
 for(const u of [0,1,2,4,5,6,8,12,16]){
   const a=run(M,16,u,0,106,16).main;
   cost[u]=[a.rate,a.tries];
 }
 for(const m of [1,2,3,5]){
   const a=run(M,16,1,m,106,16);
   control[m]={...a.main,stuck:a.tot.stuck,solved:a.tot.solvedStuck};
 }
 for(const e of [3,1,2]){
   transfer[e]={};
   for(const m of [0,5,4,6]){
    const a=run(M,15,2,m,106,24,e);
    transfer[e][m]={rate:a.main.rate,aligned:a.aligned,decisions:a.decisions,rel:a.usedRel,abs:a.usedAbs};
   }
 }
 for(const pars of offsets){
   const N=model(k,...pars),a=oracle(N,3);
   const b=run(N,16,1,0,106,4).main;
   const d=run(N,16,1,3,106,4).main;
   robust.push([pars,a.rate,b.rate,d.solvedStuck,geometry(N).paths]);
 }
 for(const seed of [107,108,109,110]){
   extra.push([seed,...[1,4,8,16].map(L=>run(M,L,1,0,seed,8).main.rate)]);
 }
 return {op:ops[k],fixed,single,geo:geometry(M),main,cost,control,transfer,robust,extra,
    blind:blindTest(k),blindAtomic:blindTest(k,3)};
}
const offsets=separable();check(offsets.length===8);
console.log({offsets,example:example()});
for(let k=0;k<5;k++)console.log(study(k,offsets));

// Stronger comparator for a DIFFERENT restriction: choose a permanent number of
// elements per change. Give the opponent the exact target, history, and free planning.
function fixedSize(M){
 const {D}=M;
 return [1,2,3,4].map(n=>{
   const moves=masks.filter(m=>PC[m]===n);
   function can(s,t,d){
     return s===t||d>0&&moves.some(m=>D[s^m][t]<D[s][t]&&can(s^m,t,d-1));
   }
   return S.reduce((z,s)=>z+S.filter(t=>s!==t&&can(s,t,3)).length,0);
 });
}
function extraCheck(k){
 const M=model(k),size=fixedSize(M),hist={};
 for(const s of S)for(const t of S)if(s!==t){
   const d=M.D[s][t];hist[d]=(hist[d]||0)+1;
 }
 const seeds=[];
 for(const seed of [106,107,108,109,110]){
   const a=run(M,16,1,3,seed,16);
   seeds.push([seed,a.main.rate,a.main.solvedStuck]);
 }
 return {size,hist,seeds};
}
for(let k=0;k<5;k++)console.log(extraCheck(k));
