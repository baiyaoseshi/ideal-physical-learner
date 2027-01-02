// R104. Standard JavaScript. No dependencies. Explicit integer checks use b<=8.
"use strict";
const seq=n=>Array.from({length:n},(_,i)=>i);
const check=(ok,msg="check failed")=>{if(!ok)throw Error(msg);};
const names=["regular","3(x,w)","3(w,x)",".5(x,w)",".5(w,x)"];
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
function step(k,b,x,w){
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
function checkEdges(){
 let checks=0;
 for(let b=1;b<=8;b++){
  const N=2**b;
  for(let k=0;k<5;k++)for(let w=0;w<N;w++)for(let x=0;x<N;x++){
   const y=step(k,b,x,w);
   check(y===literal(k,b,x,w),"integer operator");
   if(k===0)check((y&1)===((x&w)&1));
   if(k===1)check((y&1)===(x&1)*+(w>0));
   if(k===2)check((y&1)===(w&1)*+(x>0));
   if(k===1||k===2)check((y!==0)===(w!==0&&x!==0));
   if(k>=3&&x>0&&(x&(x-1))===0)check((y&1)===+!!(x&w));
   checks++;
  }
 }
 return checks;
}
// Mask of the terminal classifier on every possible replacement of the cut value.
// f(0)=0. Unknown label doubles all nonzero masks and leaves zero unchanged.
function counts(k,b,maxD){
 const N=2**b,A=seq(N),Q=A.map(w=>Uint16Array.from(A,x=>step(k,b,x,w)));
 const initial=Uint8Array.from(A,x=>x&1);let queue=[],start=-1,seen=new Set();
 function key(v){
  let s="";for(let j=0;j<N;j+=16){
   let c=0;for(let h=0;h<16&&j+h<N;h++)c|=v[j+h]<<h;
   s+=String.fromCharCode(c);
  }return s;
 }
 
 const masks=[],bits=[];
 for(let d=1;d<=maxD;d++){
  const end=queue.length;
  for(;start<end;start++){
   const p=start<0?initial:queue[start];
   for(const q of Q){
    const f=new Uint8Array(N);let parity=0;
    for(let i=0;i<N;i++){f[i]=p[q[i]];parity^=f[i];}
    check(!f[0]);if(k===4&&b>=2)check(!parity);
    const z=key(f);if(!seen.has(z)){queue.push(f);seen.add(z);}
   }
  }
  // Once one layer is present, every obtained function can be kept at the next depth.
  // In 3(w,x) the two one-layer masks are closed. In .5(w,x) w=1 preserves parity.
  masks.push(seen.size);bits.push(Math.ceil(Math.log2(2*seen.size-1)));
  if(queue.length===end)break;
 }
 if(k===4&&b<=4)check(seen.size===(b===1?2:2**(N-2)));
 if(k===3)check(seen.size===N);
 if(k<3)check(seen.size===2);
 return {masks,bits,closed:queue.length===start};
}


// Exact backward processors. Input is a replacement for a scalar state.
// Only the adjacent layer's weight is used during each backward step.
function protocol(k,b,ws,t){
 const N=1<<b,sign=1-2*t;
 let c=sign,P=1,truth=k===4?Uint8Array.from(seq(N),x=>x&1):null;
 for(let i=ws.length-1;i>=0;i--){
  const w=ws[i];
  if(k===0)c*=w&1;
  if(k===1)c*=+(w!==0);
  if(k===2)c*=(i===ws.length-1?w&1:+(w!==0));
  if(k===3)P=P*w%N;
  if(k===4){
   const f=truth;
   truth=Uint8Array.from(seq(N),x=>f[step(4,b,x,w)]);
   // Encode the sign and positions 1..N-2, then decode by parity.
   const wire=[t,...truth.slice(1,N-1)];
   let v=0;
   const recovered=new Uint8Array(N);
   for(let j=1;j<N-1;j++){recovered[j]=wire[j];v^=wire[j];}
   recovered[N-1]=v;
   check(wire.length===N-1&&truth.every((q,j)=>recovered[j]===q));
   truth=recovered;
  }
 }
 if(k<=2){
  const wire=c+1;check(wire>=0&&wire<3);
  return x=>(wire-1)*(k===2?+(x!==0):x&1);
 }
 if(k===3){
  const wire=P===0?0:2*P-1+t;
  check(wire>=0&&wire<2*N-1);
  return x=>wire===0?0:((wire&1)?1:-1)*(step(3,b,x,Math.ceil(wire/2))&1);
 }
 return x=>sign*truth[x];
}
function compare(){
 let trials=0,changes=0;
 let z=104;
 function rng(){z=(Math.imul(z,1664525)+1013904223)>>>0;return z>>>8;}
 for(let b=2;b<=8;b++)for(let depth of [1,2,4,8,16])for(let h=0;h<16;h++){
  const N=1<<b,ws=seq(depth).map(()=>rng()%N);
  if(h===0)ws.fill(0);if(h===1)ws.fill(1);
  const x0=rng()%N;
  for(let k=0;k<5;k++){
   const end=seq(N).map(x=>ws.reduce((s,w)=>step(k,b,s,w),x)&1);
   for(let t of [0,1]){
    const d=protocol(k,b,ws,t);trials++;
    for(let x=0;x<N;x++){
      check(d(x)-d(x0)===(end[x]^t)-(end[x0]^t),"reverse pass");changes++;
    }
   }
  }
 }
 return {trials,changes};
}
// Small finite checks of constructions used in the large-depth theorem.
function groups(){
 const summary=[];
 for(let b=3;b<=10;b++){
  const N=2**b,H=N/2,I=seq(N),R=I.map(i=>rev(i,b));
  const comp=(f,g)=>g.map(x=>f[x]);
  function inv(f){let a=[];f.forEach((y,x)=>a[y]=x);return a;}
  function pow(f,n){let p=I;while(n-->0)p=comp(f,p);return p;}
  const mul=k=>I.map(i=>k*i%N);
  const A=mul(H+1),B=comp(R,comp(A,R));
  const swap=comp(A,comp(B,A));
  const J=comp(R,swap),T=comp(R,comp(mul(3),R));
  const bridge=comp(inv(T),comp(A,T));
  const v=inv(T)[N-1];
  check(bridge[H]===H&&((bridge[v]^v)&1)===1);
  check(J[H]===H&&J[1]===1);
  let f;
  if(b===3)f=pow(comp(R,mul(7)),4);
  else{
   const C=comp(B,mul(1+N/4));
   f=pow(comp(B,comp(C,comp(B,inv(C)))),10);
  }
  const moved=I.filter(x=>f[x]!==x);
  check(moved.length===(b===3?3:3*N/16)&&pow(f,3).every((x,j)=>x===j));
  for(let m=4;m<=moved.length;m++)
   check(3*(1+(m-1)*(m-2)/(N-1-m))<m);
  summary.push([b,moved.length]);
 }
 return summary;
}
function continuous(){
 let cases=0;
 for(let i=0;i<=64;i++)for(let j=0;j<=64;j++){
  const x=i/64,w=1+j/64;
  for(const k of [0,1,3]){
   const v=k===0?w:k===1?2*w-1:(3-w)/2;
   const b1=1;
   const b2=k===0?2:k===1?literal(1,2,1,2):.5;
   const y=x*((2-w)*b1+(w-1)*b2);
   check(y===v*x&&+(y>0)===+(x>0));cases++;
  }
 }
 return cases;
}


// Two allowed weights {1,2}, second-argument count, terminal parity.
function restricted(){
 let cases=0;
 for(let b=2;b<=8;b++){
  const N=1<<b;
  let p=seq(N).map(i=>i&1),seen=new Set();
  for(let j=0;j<=b+1;j++){
   check(p.every((v,x)=>v===((x>>j)&1)));
   seen.add(p.join(""));cases++;
   check(seen.size===Math.min(b+1,j+1));
   p=seq(N).map(x=>p[step(3,b,x,2)]);
  }
 }
 return cases;
}
console.log("literal checks",checkEdges());
for(let b=1;b<=8;b++){
 for(let k=0;k<5;k++){
  const r=counts(k,b,k===4?[0,10,10,10,10,4,3,2,2][b]:4);
  console.log(b,names[k],r);
 }
}
console.log("deep",compare());
console.log("support",groups());
console.log("interpolation",continuous());
console.log("two weights",restricted());
console.log("PASS R104");
