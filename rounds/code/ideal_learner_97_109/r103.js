// Round 103. Standard JavaScript. No packages or external data.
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
// End-to-end distance to the closest representable labeling, for every target.
function exact(H,G){
 const d=new Int8Array(U+1).fill(-1),q=new Uint16Array(U+1);
 let top=0;
 for(const a of H)for(const b of H)for(const g of G){
  const v=gate(g,a,b);if(d[v]<0){q[top++]=v;d[v]=0;}
 }
 const n=top;
 for(let i=0;i<top;i++){
  const v=q[i];for(let p=1;p<=32768;p*=2){
   const u=v^p;if(d[u]<0){d[u]=d[v]+1;q[top++]=u;}
  }
 }
 check(top===65536);
 return {n,d};
}
// Given fixed sibling, identify loss-minimizing bit and sensitivity on each input.
function message(g,b,t,right){
 const z0=right?gate(g,b,0):gate(g,0,b),z1=right?gate(g,b,U):gate(g,U,b);
 return [z0^z1,z0^t]; // active mask; error if hidden value were 0
}
function learn(k,start=0){
 const A=table(k,4),B=table(k,2),H=unique(A),G=unique(B),ref=exact(H,G);
 check(H.includes(0)&&H.includes(U)&&G.length===10);
 // Direct validation for all masks, gate types, and candidate hidden outputs.
 let tests=0;
 for(const b of H)for(const g of G)for(const right of [false,true]){
  const [m,z]=message(g,b,0,right);
  for(const a of H){
   check((z^(a&m))===(right?gate(g,b,a):gate(g,a,b)));tests++;
  }
 }
 let solved=0,best=0,nsteps=0,changes=0,hscore=0,gscore=0,total=0,minimum=0,localFail=-1;
 for(let t=0;t<=U;t++){
  let a=A[id(1,0,1,start&1)],b=A[id(0,1,1,(start>>1)&1)],g=B[id(1,1,start?1:0)];
  let e=PC[t^gate(g,a,b)];
  for(;;){
   const was=e;nsteps++;
   for(let right=0;right<=1;right++){
    let fixed=right?a:b;
    const z=right?gate(g,fixed,0):gate(g,0,fixed);
    const m=z^(right?gate(g,fixed,U):gate(g,U,fixed)),v=t^z;
    let winner=right?b:a;
    if(m!==0){
     for(let i=0;i<H.length;i++){
      const u=H[i],s=PC[v^(u&m)];
      if(s<e){winner=u;e=s;}
     }
     hscore+=H.length;
    }
    if(right){changes+=+(b!==winner);b=winner;}
    else{changes+=+(a!==winner);a=winner;}
   }
   const old=g;
   for(let i=0;i<G.length;i++){
    let u=G[i],s=PC[t^gate(u,a,b)];
    if(s<e){g=u;e=s;}
   }
   changes+=+(old!==g);gscore+=G.length;
   check(PC[t^gate(g,a,b)]===e);
   if(!e||e===was)break;
  }
  check(e>=ref.d[t]);
  if(!e)solved++;
  if(e===ref.d[t])best++;
  if(e&&!ref.d[t]&&localFail<0)localFail=t;
  total+=e;minimum+=ref.d[t];
 }
 const info=H.reduce((z,h)=>z+2**PC[h],0);
 return {op:ops[k],start,hidden:H.length,gates:G.length,express:ref.n,solved,best,localFail,
   optErr:minimum/65536,localErr:total/65536,sweeps:nsteps/65536,changes:changes/65536,
   hscore,gscore,tests,info,bits:Math.ceil(Math.log2(info))};
}


// One-way code, ordered tables known at both ends. Distinguish all per-item differences.
// The Set below is used only for the audit of aggregate differences.
function codec(k){
 const H=unique(table(k,4)),G=unique(table(k,2)),masks=[];
 for(const b of H)for(const g of G)for(let r=0;r<2;r++)masks.push(message(g,b,0,r)[0]);
 check(unique(masks).length===H.length&&H.every(x=>masks.includes(x)));
 let top=0;
 const offsets=H.map(m=>{const start=top;top+=2**PC[m];return start;});
 function encode(i,v){
  let z=0,q=1;
  for(let p=1;p<=32768;p*=2)if(H[i]&p){if(v&p)z+=q;q*=2;}
  return offsets[i]+z;
 }
 function decode(code){
  let i=0;while(i+1<H.length&&offsets[i+1]<=code)i++;
  let z=code-offsets[i],v=0;
  for(let p=1;p<=32768;p*=2)if(H[i]&p){if(z&1)v|=p;z>>=1;}
  return [H[i],v];
 }
 let count=0;
 // refine equivalence classes via one integer per message instead of long strings
 let cls=new Uint32Array(top),masks16=new Uint16Array(top),negative=new Uint16Array(top);
 for(let i=0;i<H.length;i++){
  const m=H[i];let v=m;
  for(;;){
   const code=encode(i,v),[mm,vv]=decode(code);check(mm===m&&vv===v);
   masks16[code]=m;negative[code]=v;count++;
   if(!v)break;v=(v-1)&m;
  }
 }
 check(count===top);
 let classes=1;
 for(const h of H){
  if(classes===top)break;
  const codes=new Map();
  for(let i=0;i<top;i++){
   const dot=PC[h&masks16[i]]-2*PC[h&negative[i]];
   const key=33*cls[i]+dot+16;
   let n=codes.get(key);if(n===undefined){n=codes.size;codes.set(key,n);}
   cls[i]=n;
  }
  classes=codes.size;
 }
 return {op:ops[k],top,individualBits:Math.ceil(Math.log2(top)),classes,aggregateBits:Math.ceil(Math.log2(classes))};
}


// Recover a zero-loss solution via a pair of disjoint extra sets on top of required positives.
// Same architecture. Both H and the top gate set are closed under complement.
function pairCheck(k){
 const H=unique(table(k,4)),G=unique(table(k,2));
 const ref=exact(H,G),n=H.length;
 check(H.every(a=>H.includes(a^U))&&G.includes(8)&&G.includes(7));
 const cand=new Uint16Array(n);
 const baseline=n*n*G.length;
 let sum=0,max=0,pos=0,hitCost=0,negCost=0,plain=0;
 // Independent aggregate-of-profiles reference: both signs, unordered pairs.
 const mask=new Uint8Array(U+1);
 for(let i=0;i<n;i++)for(let j=i;j<n;j++){
   const p=H[i]&H[j];mask[p]=mask[p^U]=1;plain++;
 }
 for(let t=0;t<=U;t++){
   let work=0,ok=false;
   for(let flip=0;flip<2&&!ok;flip++){
    const r=flip?(U^t):t;let l=0;
    for(let i=0;i<n;i++){
     work++;if((H[i]&r)===r)cand[l++]=H[i];
    }
    for(let i=0;i<l&&!ok;i++)for(let j=i;j<l;j++){
      work++;
      if((cand[i]&cand[j])===r){
       check(gate(flip?7:8,cand[i],cand[j])===t);
       ok=true;break;
      }
    }
   }
   check(ok===(ref.d[t]===0)&&mask[t]===+ok);
   pos+=+ok;if(ok)hitCost+=work;else negCost+=work;sum+=work;max=Math.max(max,work);
 }
 return {op:ops[k],pos,raw:128**3,baseline,plain,avg:sum/65536,
         hit:hitCost/pos,miss:negCost/(65536-pos),max,cacheBits:23*n,scratchBits:16*n};
}


// Many queries on the same architecture: sorted list with a constructive witness.
// Normalize bit 15 of each target away. Save AND vs NAND for the canonical orientation.
function dictionary(k){
 const A=table(k,4),H=unique(A),G=unique(table(k,2)),ref=exact(H,G);
 const keys=new Map();let builds=0;
 for(let i=0;i<H.length;i++)for(let j=i;j<H.length;j++){
  const p=H[i]&H[j],flip=p>>15,u=flip?p^U:p;builds++;
  if(!keys.has(u))keys.set(u,[A.indexOf(H[i]),A.indexOf(H[j]),flip]);
 }
 const vec=Array.from(keys).sort((a,b)=>a[0]-b[0]);
 let sum=0,worst=0;
 for(let t=0;t<=U;t++){
  const flip=t>>15,u=flip?t^U:t;
  let lo=0,hi=vec.length-1,ok=false,n=0;
  while(lo<=hi){
   const j=(lo+hi)>>1,[v,[a,b,q]]=vec[j];n++;
   if(v===u){
    check(gate((q^flip) ? 7 : 8,A[a],A[b])===t);
    ok=true;break;
   }
   if(v<u)lo=j+1;else hi=j-1;
  }
  check(ok===(ref.d[t]===0));sum+=n;worst=Math.max(worst,n);
 }
 return {op:ops[k],builds,entries:vec.length,bits:30*vec.length,avg:sum/65536,worst};
}
// Four-layer full binary tree with 8 threshold leaves, then 4,2,1.
// Verify every alternative configuration at each of the 15 neurons per context.
// The leaf values are multi-valued inputs, hidden values are bits.
function tree(k){
 const L=8,T=table(k,4),G=table(k,2);
 let rnd=9217;
 function R(){rnd=(Math.imul(1664525,rnd)+1013904223)>>>0;return rnd>>>25;}
 let checks=0,work=0,saved=0,arc=0;
 for(let sample=0;sample<64;sample++){
  const cfg=seq(16).map(R),inp=seq(L).map(()=>R()%16),target=R()%2;
  const vals=new Int8Array(16),D=new Int8Array(16);
  function calc(i,c){
   if(i>=L)return (T[c]>>inp[i-L])&1;
   return (G[c]>>(2*vals[2*i]+vals[2*i+1]))&1;
  }
  for(let i=15;i;i--)vals[i]=calc(i,cfg[i]);
  const base=vals[1]^target;D[1]=1-2*target;
  for(let i=2;i<=15;i++){
   const parent=i>>1,old=vals[i];
   if(!D[parent]){D[i]=0;continue;}
   arc++;vals[i]=1-old;
   const alt=calc(parent,cfg[parent]);
   vals[i]=old;
   D[i]=(alt-vals[parent])*(1-2*old)*D[parent];
  }
  for(let i=1;i<=15;i++){
   let steps=0;for(let j=i;j;j>>=1)steps++;
   const old=vals[i];
   for(let c=0;c<128;c++)if(c!==cfg[i]){
    const u=calc(i,c),delta=(u-old)*D[i];
    vals[i]=u;
    for(let j=i>>1;j;j>>=1)vals[j]=calc(j,cfg[j]);
    check((vals[1]^target)-base===delta);
    vals[i]=old;
    for(let j=i>>1;j;j>>=1)vals[j]=calc(j,cfg[j]);
    checks++;work+=steps;saved+=+(D[i]===0);
   }
  }
 }
 return {op:ops[k],checks,baselinePerTree:work/64,bpPerTree:14+15*127,
   activeEdges:arc/64,skipPerTree:(arc+checks-saved)/64};
}


// A constructive 3-layer learner with 12 shared comparators, 16 conjunctions, 1 readout.
// For this construction alone, thresholds can lie between response levels.
function oneBit(k){
 const val=seq(4).map(x=>edge(k,1,x)),levels=val.slice().sort((a,b)=>a-b);
 check(unique(val).length===4);
 const cuts=seq(3).map(i=>(levels[i]+levels[i+1])/2);
 const order=val.map(t=>levels.indexOf(t));
 const masks=new Uint16Array(16);
 for(let x=0;x<16;x++){
  const ge=[],lt=[];
  for(const j of [x>>2,x&3])for(const t of cuts){
    const b=+(edge(k,1,j)>=t);ge.push(b);lt.push(1-b);
  }
  for(let p=0;p<16;p++){
   let n=0,s=0;
   for(let j=0;j<2;j++){
    const i=order[j ? (p&3) : (p>>2)];
    if(i>0){n++;s+=edge(k,1,ge[3*j+i-1]);}
    if(i<3){n++;s+=edge(k,1,lt[3*j+i]);}
   }
   if(s>=n-.5)masks[p]|=1<<x;
  }
 }
 for(let j=0;j<16;j++)check(masks[j]===(1<<j));
 for(let v=0;v<2;v++)for(let b=0;b<2;b++)check(edge(k,v,b)===v*b);
 // Only the evaluator sees t. The learner receives one comparison bit per proposal.
 function train16(better){
  let guess=0;
  for(let p=0;p<16;p++){
    const next=guess|masks[p];
    if(better(guess,next))guess=next;
  }
  return guess;
 }
 for(let t=0;t<=U;t++)check(train16((a,b)=>PC[t^b]<PC[t^a])===t);
 return {op:ops[k],val,exact:65536,queries:16};
}


// Numerical checks specific to the comparison with signaled changes in variant arithmetic.
function multi(){
 let e1=0,e2=0,rankExample=[];
 for(let x=0;x<4;x++)for(let w=0;w<8;w++)for(let a=0;a<8;a++){
  check(edge(1,plus(w,a,3),x)===plus(edge(1,w,x),edge(1,a,x),3));e1++;
  check(edge(1,w,x+a)===plus(edge(1,w,x),edge(1,w,a),3));e2++;
 }
 for(let k=0;k<5;k++){
  let cuts=0,nondecreasing=0;
  const counts=[];
  for(let w=0;w<4;w++){
    const v=seq(8).map(x=>edge(k,w,x));
    const records=new Set();
    for(const t of [...v,Math.max(...v)+1]){
      const p=v.map(x=>+(x>=t));records.add(p.join(""));
    }
    const suffixes=Array.from(records).every(a=>!a.includes("10"));
    const mono=v.every((s,i)=>!i||s>=v[i-1]);check(suffixes===mono);
    cuts+=records.size;nondecreasing+=+mono;counts.push(records.size);
  }
  rankExample.push([ops[k],nondecreasing,counts]);
 }
 return {e1,e2,thresholds:rankExample};
}
console.log("local laws",JSON.stringify(multi()));
let checked=0;
for(let k=0;k<5;k++){
 console.log("one bit",oneBit(k));
 const x=learn(k);console.log("base",x);
 const rest=[1,2,3].map(i=>learn(k,i));
 console.log("alternate starts",rest.map(z=>z.solved));
 const c=codec(k),p=pairCheck(k),d=dictionary(k),u=tree(k);
 check(c.top===x.info&&c.aggregateBits===18&&p.pos===x.express&&2*d.entries===x.express);
 console.log("code",c,"joint",p,"cache",d,"tree",u);
 checked+=u.checks;
}
check(checked===609600);
console.log("PASS R103",checked);
