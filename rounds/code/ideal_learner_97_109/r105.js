// R105. Standard JS. Five operators and small operand ranges follow R103/R104.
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
function id(a,b,t=1,flip=0){return a+4*b+16*t+64*flip;}
function node(k,c,x,y){
 const z=edge(k,c&3,x)+edge(k,(c>>2)&3,y);
 return +(z>=((c>>4)&3)+.5)^(c>>6);
}
function table(k,n){
 return seq(128).map(c=>{
  let mask=0;
  for(let a=0;a<n;a++)for(let b=0;b<n;b++)mask|=node(k,c,a,b)<<(n*a+b);
  return mask;
 });
}
const unique=v=>Array.from(new Set(v));
function gate(g,a,b){
 return ((g&1?~a&~b:0)|(g&2?~a&b:0)|(g&4?a&~b:0)|(g&8?a&b:0))&U;
}
function rev(x,b){
 let r=0;for(let i=0;i<b;i++){r=2*r+(x&1);x>>>=1;}
 return r;
}
// Reference: put one copy after another into bit positions.
// Upward overflow may be discarded immediately. Downward carries keep b fractional bits.
function literal(k,b,x,w){
 const n=2**b,M=n-1;
 if(!k)return (x*w)&M;
 let a=(k===1||k===3)?x:w,c=(k===1||k===3)?w:x,v=0;
 if(k<3){
  while(c-->0){
   let t=a;
   while(t){const collision=v&t;v|=t;t=(collision<<1)&M;}
  }
  return v;
 }
 a*=n;
 while(c-->0){
  let t=a;
  while(t){
   const collision=v&t;check(!(collision&1),"insufficient fractional bits");
   v^=t;t=collision>>>1;
  }
 }
 return Math.floor(v/n);
}
function step(i,b,x,w){
 const k=[0,2,1,4,3][i];
 const n=2**b,M=n-1;
 if(!k)return x*w&M;
 if(k===3)return rev(w*rev(x,b),b);
 if(k===4)return rev(rev(w,b)*x,b);
 // Independent column count for variant 3.
 let a=k===1?x:w,c=k===1?w:x,y=0,r=0;
 for(let i=0;i<b;i++){
  r+=((a>>i)&1)*c;if(r){y|=1<<i;r--;}
 }
 return y;
}

// Targets: cut starts at 0. Elements of masks are positive states i+1.
function hit16(k,dmax){
 const mask=32767;
 let list=[0x5555],all=[];
 const tabs=seq(16).map(w=>seq(15).map(j=>step(k,4,j+1,w)));
 for(let d=1;d<=dmax;d++){
  const next=new Set();
  for(const m of list)for(const q of tabs){
    let f=0;
    for(let i=0;i<15;i++)if(q[i]>0&&(m>>(q[i]-1)&1))f|=1<<i;
    next.add(f);
  }
  list=unique([...next]);check(next.has(0));
  const n=list.length-1;
  let sub=new Uint32Array(mask+1),sup=new Uint32Array(mask+1);
  for(let m of list)if(m)sub[m]=sup[m]=1;
  for(let bit=1;bit<=mask;bit*=2)for(let s=0;s<=mask;s++)if(s&bit){
   sub[s]+=sub[s^bit];sup[s^bit]+=sup[s];
  }
  const misses=seq(16).map(()=>n),witness=new Uint16Array(16);
  let best=16;
  for(let q=0;q<=mask;q++){
    const len=PC[q],bad=sub[mask^q];
    if(bad<misses[len]){misses[len]=bad;witness[len]=q;}
    if(!bad)best=Math.min(best,len+ +(sup[q]>0));
  }
  const tau=misses.indexOf(0);
  check(list.every(u=>u===0||(u&witness[tau])!==0));
  all.push({d,K:n+1,full:Math.ceil(Math.log2(2*n+1)),tau,
    adviceStates:best,oneMsg:Math.ceil(Math.log2(best)),hits:seq(15).filter(i=>witness[tau]>>i&1).map(i=>i+1),
    bestSuccess:misses.map(v=>+(1-v/n).toFixed(6))});
 }
 return all;
}
function parityChecks(){
 let tested=0,verified=0;
 for(let b=2;b<=8;b++){
  const N=1<<b;
  for(let k=0;k<5;k++)for(let w=0;w<N;w++){
   const f=x=>step(k,b,x,w)&1,sol=k<3?[1]:[k===3?1:N/2,N-1];
   let has=false;
   for(let x=0;x<N;x++){
    check(step(k,b,x,w)===literal([0,2,1,4,3][k],b,x,w));tested++;
    if(f(x))has=true;
   }
   check(has===sol.some(f));verified++;
  }
 }
 const N=256,n=N-1,curve=[];
 for(let q of [0,1,2,8,16,32,64,128,192,198,199,229,254]){
  let bad=0;
  for(let i=1;i<=n;i++)for(let j=i+1;j<=n;j++)bad+=+(i>q&&j>q);
  check(bad*2===(n-q)*(n-q-1));
  curve.push([q,1-bad/(n*(n-1)/2)]);
 }
 return {tested,verified,curve};
}


// R103 network. Each candidate table is backed by an actual 21-bit network configuration.
function bank(k){
 const A=table(k,4),B=table(k,2),H=unique(A),G=unique(B),config=new Map();
 for(const a of H)for(const b of H)for(const g of G){
  const v=gate(g,a,b);
  if(!config.has(v))config.set(v,[A.indexOf(a),A.indexOf(b),B.indexOf(g)]);
 }
 const P=[...config.keys()].sort((a,b)=>a-b);
 for(const p of P){
  const [a,b,c]=config.get(p);
  for(let i=0;i<16;i++){
   const u=node(k,a,i>>2,i&3),v=node(k,b,i>>2,i&3);
   check(node(k,c,u,v)===(p>>i&1));
  }
 }
 return {A,B,H,G,config,P};
}
function compareTarget(t){return (a,b)=>+(PC[t^b]<PC[t^a]);}
function active(P,reset){
 let work=0,pairs=0,leaves=0;
 function build(S,current){
  if(S.length===1){leaves++;return {answer:S[0]};}
  let best=-1,p=0,q=0;
  outer:for(const a of (reset?P:[current]))for(const b of P){
   if(a===b)continue;
   pairs++;let h=0;
   for(const t of S){h+=+(PC[b^t]<PC[a^t]);work++;}
   const s=Math.min(h,S.length-h);
   if(s>best){best=s;p=a;q=b;}
   if(2*best>=S.length-1)break outer;
  }
  check(best>0&&(!reset||best===Math.floor(S.length/2)),"split");
  const no=[],yes=[];
  for(const t of S)(PC[t^q]<PC[t^p]?yes:no).push(t);
  return {p,q,no:build(no,p),yes:build(yes,q)};
 }
 const root=build(P,0);
 function execute(feedback){
  let at=root,current=0,n=0;
  while(at.answer===undefined){
   check(reset||current===at.p);
   const improved=feedback(at.p,at.q);
   current=improved?at.q:at.p;n++;
   at=improved?at.yes:at.no;
  }
  if(!reset&&current!==at.answer){
   check(feedback(current,at.answer)===1);n++;current=at.answer;
  }
  return [reset?at.answer:current,n];
 }
 let maximum=0,total=0;
 for(const t of P){
   const [v,n]=execute(compareTarget(t));check(t===v);total+=n;maximum=Math.max(maximum,n);
 }
 check(leaves===P.length);
 if(reset)check(maximum===Math.ceil(Math.log2(P.length)));
 return {reset,leaves,maximum,total,mean:total/P.length,pairs,work};
}
// Recover all labels, including unrealizable ones. The comparator is the only teacher signal.
function allLabels(P){
 const has=new Set(P),queries=[],missing=[];
 function pair(delta){
  for(const p of P)if(has.has(p^delta))return [p,p^delta];
 }
 for(let i=0;i<16;i++){
   const u=pair(1<<i);if(!u){missing.push(i);continue;}
   queries.push({i,u,j:-1});
 }
 for(const i of missing){
   let ok=false;
   for(const {i:j} of queries){
     const u=pair((1<<i)|(1<<j));
     if(u){queries.push({i,u,j});ok=true;break;}
   }
   check(ok,"missing probe");
 }
 function recover(better){
  let guess=0;
  for(const {i,u,j} of queries){
    let [a,b]=u;
    if(j>=0&&((b^guess)&(1<<j)))[a,b]=[b,a];
    guess|=(better(a,b)?b:a)&(1<<i);
  }
  return guess;
 }
 // Index of nearest realizable table on the 16-dimensional Boolean cube.
 const dist=new Int8Array(65536).fill(-1),q=new Uint16Array(65536),nearest=new Uint16Array(65536);
 let tail=0;for(const p of P){dist[p]=0;q[tail++]=nearest[p]=p;}
 for(let i=0;i<tail;i++){
  const v=q[i];
  for(let j=1;j<=32768;j*=2){
   const u=v^j;
   if(dist[u]<0){dist[u]=dist[v]+1;nearest[u]=nearest[v];q[tail++]=u;}
  }
 }
 let all=0,errors=0;
 for(let t=0;t<=U;t++){
  const g=recover(compareTarget(t));check(g===t);
  const v=nearest[g];
  check(has.has(v)&&PC[t^v]===dist[t]);all++;errors+=dist[t];
 }
 return {queries:queries.length,missing,last:queries[15],all,errors};
}


// Strict block updates. Generate each candidate from the shared bank,
// retain only the one-bit result in the challenger path. Teacher is stationary.
function local(k){
 const {A,B,H,G}=bank(k),len=H.length,sweep=2*(len-1)+G.length-1;
 const per=[1,2,3,4].map(b=>{
  let n=2*Math.ceil((len-1)/(2**b-1))+Math.ceil((G.length-1)/(2**b-1));
  return [b,n,n*b];
 });
 let asks=0,blocks=0,won=0,errors=0,cycles=0,max=0,nfixed=0;
 const qs=[16,52,143,156],early=qs.map(()=>[0,0,0]),hbits=Math.ceil(Math.log2(len));
 for(let t=0;t<=U;t++){
   let a=A[id(1,0)],b=A[id(0,1)],g=B[id(1,1,0)],turns=0;
   const better=compareTarget(t);
   // Scores below in 'ref' and 'early' are audit-only. No halt signal for zero error.
   let out=gate(g,a,b),tested=0,when=out===t?0:Infinity,full=when,index=when;
   for(;;){
    let moved=false;turns++;
    for(let block=0;block<3;block++){
      const old=block===0?a:block===1?b:g,C=block===2?G:H;
      let champion=old,ref=old,best=PC[t^out];
      const left=block===0?gate(g,0,b):gate(g,a,0);
      const mask=left^(block===0?gate(g,U,b):gate(g,a,U));
      for(let j=0;j<C.length;j++){
        const v=C[j];if(v===old)continue;
        const newer=block===0?gate(g,v,b):block===1?gate(g,a,v):gate(v,a,b);
        // Bit-only procedure; no score read from the teacher here.
        if(better(out,newer)){out=newer;champion=v;won++;}
        asks++;
        // Independent exact loss-difference calculation with the other blocks frozen.
        const e=block<2?PC[(t^left)^(mask&v)]:PC[t^gate(v,a,b)];
        if(e<best){ref=v;best=e;}
        tested++;
        if(out===t&&when===Infinity)when=tested;

      }
      check(ref===champion&&best===PC[t^out],"block mismatch");blocks++;
      if(out===t&&full===Infinity){
        full=(turns-1)*52+[18,36,52][block];
        index=(turns-1)*(2*hbits+4)+[hbits,2*hbits,2*hbits+4][block];
      }
      if(old!==champion)moved=true;
      if(block===0)a=champion;else if(block===1)b=champion;else g=champion;
    }
    if(!moved)break;
   }
   check(turns<=17);
   for(let i=0;i<qs.length;i++){
    early[i][0]+=+(when<=qs[i]);
    early[i][1]+=+(full<=qs[i]);
    early[i][2]+=+(index<=qs[i]);
   }
   cycles+=turns;max=Math.max(max,turns);
   errors+=PC[out^t];nfixed+=+(out===t);
 }
 check(asks===cycles*sweep);
 return {len,sweep,per,indexBits:2*Math.ceil(Math.log2(len))+4,asks,blocks,won,
    nfixed,errors,meanCycles:cycles/65536,max,early};
}


// Adjacent-weight indistinguishability. Single-bit update edges only, no absolute scores.
function trap(k){
 const losses=[],feedback=[];
 for(const t of [0,4]){
  const l=seq(4).map(c=>{
   const p=edge(k,c>>1,1),q=edge(k,c&1,1);
   const z=4*(p&q)+3*(p^q);
   return PC[z^t];
  });
  losses.push(l);
  feedback.push(seq(4).flatMap(i=>[1,2].map(j=>+(l[i^j]<l[i]))));
 }
 check(feedback[0].join()===feedback[1].join());
 check(losses[0].join()==="0,2,2,1"&&losses[1].join()==="1,3,3,0");
 return {losses,reply:feedback[0]};
}
// Verify grouping for the full even-set family at N=16, t unknown.
function suggestions(){
 const result=[];
 for(const r of [0,1,2,3,4]){
  const groups=2**r,max=Math.ceil(15/groups)-1,verified=Math.ceil(14/groups);
  // Group 15 actions: 1..14 and 0 as an unverified fallback when t=0.
  let checks=0;
  for(let m=0;m<32768;m++){
   if(PC[m]%2)continue;
   for(const t of [0,1]){
    const loss=x=>(x?m>>(x-1)&1:0)^t;
    const items=[...seq(14).map(i=>i+1),0];
    const best=(!m||!t)?14:items.findIndex(x=>loss(x)===(m?0:t));check(best>=0);
    const advice=best%(2**r);
    const a=items.filter((x,i)=>i%(2**r)===advice);
    function decide(improve){
      for(let i=0;i<a.length-1;i++)if(improve(a[i]))return a[i];
      return a.at(-1);
    }
    check(a.length-1<=max&&loss(decide(x=>+(loss(x)<loss(0))))===(m?0:t));
    const g=m&&t?best%(2**r):0;
    const test=items.slice(0,14).filter((x,i)=>i%(2**r)===g);
    const y=test.find(x=>loss(x)<loss(0))||0;
    check(test.length<=verified&&loss(y)===(m?0:t));checks++;
   }
  }
  result.push({r,max,verified,checks});
 }
 return result;
}


// Compact end-to-end checks. console.log uses JSON so Node prints all nested arrays.
const print=(...a)=>console.log(JSON.stringify(a));
const expected=[346,248,274,1032,1032],fixed=[143,97,116,404,387];
let blocks=0,asked=0,correct=0;
print("parity",parityChecks());print("suggestions",suggestions());
for(let k=0;k<5;k++){
 const front=hit16(k,k===3?8:1);
 print("cut16",ops[k],front);
 if(k===3)check(front.map(v=>v.tau).join()==="2,5,7,11,12,14,14,14");
 const {P}=bank(k);
 const free=active(P,true),strict=active(P,false),arb=allLabels(P);
 check(P.length===expected[k]&&arb.queries===16);
 print("active",ops[k],free,strict,arb);
 print("counterexample",ops[k],trap(k));
 const a=local(k);
 check(a.nfixed===fixed[k]);blocks+=a.blocks;asked+=a.asks;correct+=a.nfixed;
 print("local",ops[k],a);
}
check(blocks===2062179&&asked===72730915&&correct===1147);
console.log("PASS R105",blocks,asked,correct);
