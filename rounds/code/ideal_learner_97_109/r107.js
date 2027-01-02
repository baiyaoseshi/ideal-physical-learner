// R107. Standard JS. All experimental code and assertions, no dependencies.
"use strict";
const seq=n=>Array.from({length:n},(_,i)=>i);
const check=(a,msg="check failed")=>{if(!a)throw Error(msg);};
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



// Independent digit recurrence to cross-check the finite arithmetic on 1..8.
function slow(k,w,x){
 if(!k)return w*x;
 if(k===2||k===4)[x,w]=[w,x];
 let s=0;
 for(let z=0;z<x;z++){
   let t=0,c=0;
   for(let i=0;i<50;i++){
     const q=2**(k<=2?i-8:32-i);
     const n=(Math.floor(s/q)%2)+(Math.floor(w/q)%2)+c;
     if(k<=2){t+=(n?1:0)*q;c=n?n-1:0;}
     else {t+=n%2*q;c=Math.floor(n/2);}
   }
   check(!c);s=t;
 }
 return s;
}
const H=seq(32),raw=seq(8).map(x=>x+1),lo=raw.slice(0,4),hi=raw.slice(4);
const other=A=>raw.filter(x=>!A.includes(x));
// Simulate the 32-bit population-count primitive without a stored lookup table.
function pop(x){let n=0;while(x){x&=x-1;n++;}return n;}
function residues(k,shift=0){
 return [null,...raw.map(u=>[null,...raw.map(v=>{
  const z=edge(k,u,v);
  check(z===slow(k,u,v),"digit mismatch");
  return Math.floor(z/(2**shift))&7;
 })])];
}
// Phase-shifted one-hot output over the eight inputs. Off or single gives no output.
// A physical local address resolves to an unknown (operand, phase).
function bank(V,R){
 return shuffle(H,R).map(i=>[V[i>>3],i&7]);
}
function score(D,[u,p],[v,q]){
 const a=(D[u][v]+p+q)&7;
 return +(pop((1<<a)^1)<1);
}


// Learner API. No hidden operand, permutation, operator or table is supplied.
// Each training action is unique. All codes and priority lists freeze before testing.
function fit(G,probe){
 const profile=(g,i)=>{
  let w=0;for(const j of H)w|=probe(g,i,0,j)<<j;
  check(pop(w)===4);return w;
 };
 const ref=H.map(i=>profile(0,i));
 const match=seq(G).map((_,t)=>H.map(i=>{
  const w=profile(t+1,i);
  let best=-1,a=-1;
  for(const r of H){
   const s=pop(w&ref[r]);
   if(s>best){a=r;best=s;}
  }
  return a;
 }));
 const choice=seq(G).map((_,t)=>H.map(a=>{
  let n=0,pack=0;
  for(const j of H)if(probe(0,a,t+1,j))pack|=j<<(5*n++);
  check(n===4);return pack;
 }));
 return (g,i,h)=>choice[h-1][match[g-1][i]];
}
function world(D,G,seed,mode=0){
 // 0: unseen operand pairs. 1: same operand ranges, new elements.
 // 2: identical calibration, independently rewire test right banks.
 const R=rng(seed),P=rng(seed+90723);
 const A=seq(G+1).map(g=>bank(!g||mode===1?lo:hi,R));
 const B=seq(G+1).map(h=>bank(!h||mode===1?lo:hi,R));
 const Z=mode===2?B.map(b=>shuffle(b,P)):B;
 const n=32*(G+1),visited=new Uint8Array(n*n);
 const L=new Int32Array(n),J=new Int32Array(n);
 let C=0;
 const idx=(g,i,h,j)=>(32*g+i)*n+32*h+j;
 const probe=(g,i,h,j)=>{
   check(!g||!h);
   const id=idx(g,i,h,j);
   check(!visited[id]);visited[id]=1;C++;
   const y=score(D,A[g][i],B[h][j]);
   L[32*g+i]+=y;J[32*h+j]+=y;return y;
 };
 const plan=fit(G,probe);
 check(C===(2*G+1)*1024);
 for(let i=32;i<n;i++)check(L[i]===4&&J[i]===4);
 const hit=[0,0,0];let N=0,attempts=0;
 for(let g=1;g<=G;g++)for(const i of H)for(let h=1;h<=G;h++){
   const pack=plan(g,i,h);
   let ok=0;
   for(let r=0;r<3;r++){
    const j=pack>>>(5*r)&31,id=idx(g,i,h,j);
    check(!visited[id]);visited[id]=2; // audit even unused slots
    if(mode!==1)check(A[g][i][0]>4&&Z[h][j][0]>4);
    if(!ok){ok=score(D,A[g][i],Z[h][j]);attempts++;}
    hit[r]+=ok;
   }
   N++;
 }
 check(N===G*G*32&&attempts===3*N-hit[0]-hit[1]);
 return {C,N,hit,attempts,rate:hit.map(x=>x/N)};
}


// rank CDF for c good candidates among n, sampling without replacement
function success(n,c,r){
 let f=1;
 for(let t=0;t<r;t++)f*=Math.max(0,(n-c-t)/(n-t));
 return 1-f;
}
// A single left phase can be fixed to zero by a cyclic relabeling.
// Enumerate all closest rows and analytically average over random address order.
function exact(D,U,V,same=false){
 const testU=same?U:other(U),testV=same?V:other(V);
 const rows=[],rate=[0,0,0];
 for(const a of testU){
   let best=-1,cs=[];
   for(const b of U)for(let delta=0;delta<8;delta++){
    const count=W=>W.reduce((s,x)=>s+ +(((D[a][x]-D[b][x])&7)===delta),0);
    const k=count(V);
    if(k>best){best=k;cs=[];}
    if(k===best)cs.push(count(testV));
   }
   for(const c of cs)for(let r=1;r<=3;r++)
     rate[r-1]+=success(4,c,r)/(testU.length*cs.length);
   rows.push({a,best,cs});
 }
 return {rows,rate};
}
const partitions=seq(256).filter(x=>pop(x)===4).map(t=>raw.filter(u=>t>>(u-1)&1));
function sweep(D){
 const out=seq(3).map(()=>({lo:1,hi:0,above:0,tie:0,below:0,mean:0,perfect:0,zero:0}));
 for(const U of partitions)for(const V of partitions){
   const {rate}=exact(D,U,V);
   rate.forEach((p,i)=>{
    const b=success(32,4,i+1),z=out[i];
    z.lo=Math.min(z.lo,p);z.hi=Math.max(z.hi,p);z.mean+=p/4900;
    if(p<1e-10)z.zero++;if(p>1-1e-10)z.perfect++;
    if(Math.abs(p-b)<1e-10)z.tie++;else if(p>b)z.above++;else z.below++;
   });
 }
 for(const z of out)check(z.above+z.tie+z.below===4900);
 return out;
}


function givenMap(D,U=lo,V=lo){
 const L=H.map(i=>[other(U)[i>>3],i&7]);
 const R=H.map(j=>[other(V)[j>>3],j&7]);
 function groups(W,code){
  const h=new Map();
  for(const w of W){const key=code(w).join("");if(!h.has(key))h.set(key,[]);h.get(key).push(w);}
  return [...h.values()];
 }
 const A=groups(L,([u,p])=>V.map(v=>(D[u][v]+p)&7));
 const B=groups(R,([v,q])=>U.map(u=>(D[u][v]+q)&7));
 let sum=0;const levels=[];
 for(const a of A){
  let best=0;
  for(const b of B){
    let w=0;for(const i of a)for(const j of b)w+=score(D,i,j);
    best=Math.max(best,w/(a.length*b.length));
  }
  levels.push(best);sum+=a.length*best;
 }
 return {nL:A.length,nR:B.length,p:sum/32,levels:[...new Set(levels)]};
}


// Caps on fixed rankings even with a clairvoyant scheduler.
function size(G,q=3,u=1,price=1){
 const N=32*G*G,C=(2*G+1)*32*32;
 const words=32+2*32*G+16;
 const fixed=3*C+32*G*(32*5+2)+2*words,ctrl=fixed+4*q*N;
 const T=76*price*(C+q*N)+u*ctrl,E=104*price*(C+q*N)+2*u*ctrl;
 const B=Math.min(Math.floor(T/(76*price)),Math.floor(E/(104*price)));
 let alive=1,F=0,dual=1,cut=0,avg=0;
 for(let r=1;r<=29;r++){
  avg+=alive;
  const cand=(B/N+F)/r;
  if(cand<dual){dual=cand;cut=r;}
  alive*=(29-r)/(33-r);
  F+=1-alive;
 }
 check(Math.abs(avg-6.6)<1e-8);
 return {G,q,u,price,N,C,words,fixed,ctrl,T,E,B,per:B/N,dual,cut};
}


// Independent check via explicit 32-bit response words and all candidate rows.
function direct(D,U,V){
 function words(A,B){
   return H.map(i=>{
    let m=0;
    for(const j of H)m|=score(D,[A[i>>3],i&7],[B[j>>3],j&7])<<j;
    check(pop(m)===4);return m;
   });
 }
 const a=words(U,V),b=words(U,other(V)),c=words(other(U),V),d=words(other(U),other(V));
 const q=[0,0,0];
 for(const i of H){
   const w=a.map(x=>pop(x&c[i])),top=Math.max(...w),ties=H.filter(j=>w[j]===top);
   for(const j of ties){
    const z=pop(b[j]&d[i]);
    q[0]+=z/4/ties.length/32;
    q[1]+=(1-(4-z)*(3-z)/12)/ties.length/32;
    q[2]+=(z===0?0:z===1 ? .75 : 1)/ties.length/32;
   }
 }
 const expected=exact(D,U,V).rate;
 check(q.every((v,i)=>Math.abs(v-expected[i])<1e-9));
 return q;
}
function example(D){
 const phase=(u,p)=>raw.map(v=>(-D[u][v]-p)&7);
 const x=phase(5,0);
 const refs=H.map(i=>{
   const u=1+(i>>3),p=i&7,y=phase(u,p);
   return {u,p,y,overlap:lo.filter(v=>x[v-1]===y[v-1]).length};
 });
 return {x,nearest:refs.filter(a=>a.overlap===Math.max(...refs.map(b=>b.overlap)))};
}


function study(k){
 const d=residues(k),half=residues(k,1);
 const exp=exact(d,lo,lo),s=exact(half,lo,lo);
 direct(d,lo,lo);direct(half,lo,lo);
 for(let i=0;i<70;i++)direct(d,partitions[i],partitions[(i*17+3)%70]);
 const one=world(d,32,107),replay=world(d,32,107,1);
 const checkShift=world(half,32,107);
 check(replay.hit[0]===replay.N);
 const controls=seq(12).map(z=>world(d,32,107+z,2).rate);
 const shuffled=seq(3).map(i=>controls.reduce((t,row)=>t+row[i],0)/controls.length);
 const budget=size(32),actualT=76*one.C+budget.fixed+(76+4)*one.attempts;
 const actualE=104*one.C+2*budget.fixed+(104+8)*one.attempts;
 check(actualT<=budget.T&&actualE<=budget.E);
 if(k<=2)check(one.hit[2]===one.N);
 if(k===4)check(one.hit[2]===0);
 for(const q of [0,1,2]){
   if(exp.rate[q]===1||exp.rate[q]===0)check(one.rate[q]===exp.rate[q]);
   if(s.rate[q]===1||s.rate[q]===0)check(checkShift.rate[q]===s.rate[q]);
 }
 return {op:ops[k],trace:example(d),exp,one,actualT,actualE,shuffled,known:givenMap(d),
   same:replay.rate,shift:s.rate,shiftRun:checkShift.rate,partitions:sweep(d)};
}
const sizes=[8,12,13,16,20,21,32,64].map(g=>[size(g,1),size(g,3)]);
const fees=[1,2,3,4,5,6].map(m=>size(32,3,m));
console.log({fixed:seq(5).map(x=>success(32,4,x+1)),sizes,fees});
for(let k=0;k<5;k++)console.log(study(k));
