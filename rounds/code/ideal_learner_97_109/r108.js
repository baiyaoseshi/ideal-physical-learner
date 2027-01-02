"use strict";
const check=(p,s="assert")=>{if(!p)throw Error(s);};
const seq=n=>Array.from({length:n},(_,i)=>i);
const pc=x=>{let c=0;while(x){x&=x-1;c++;}return c;};
const bit=x=>pc(x)&1;



// Truth tables use the bit index 2*x+y. Constants and direct wires are present.
const names=["0","NOR","!x&y","!x","x&!y","!y","XOR","NAND","AND","XNOR","y","x=>y","x","y=>x","OR","1"];
function close(n,gs){
 const m=2**n,all=m===32?-1:(1<<m)-1;
 let words=[0,all],seen=new Set(words);
 for(let i=0;i<n;i++){
   let w=0;for(let j=0;j<m;j++)w|=((j>>i)&1)<<j;
   seen.add(w);words.push(w);
 }
 for(let i=0;i<words.length;i++)for(let j=0;j<=i;j++)for(const g of gs){
   function add(x,y){
    const h=all&(((g&1)?~x&~y:0)|((g&2)?~x&y:0)|((g&4)?x&~y:0)|((g&8)?x&y:0));
    if(!seen.has(h)){seen.add(h);words.push(h);}
   }
   add(words[i],words[j]);add(words[j],words[i]);
 }
 return words;
}
function classes(){
 const one=names.map((name,i)=>[name,close(3,[i]).length]);
 const incl=seq(16).filter(i=>one[i][1]<256);
 const pairs=[],fixed=[];
 for(const i of incl){
   const w=close(5,[i]);
   const mx=Math.max(...w.map(t=>new Set(seq(4).map(j=>t>>>(8*j)&255)).size));
   fixed.push([names[i],mx]);check(mx===2);
   for(const j of incl)if(j<i&&close(2,[i,j]).length===16)pairs.push([names[j],names[i]]);
 }
 check(incl.length===10&&pairs.length===8);
 return {one,fixed,pairs};
}
// OR of any learned subset. Single-sample strict improvement bit for 0 -> 1.
const compare=y=>+(Math.abs(1-y)<Math.abs(0-y));
function alarms(n){
 let tested=0,unseen=0;
 for(const theta of seq(1<<n)){
  const label=x=>+!!(theta&x);
  const M=seq(n).map(i=>compare(label(1<<i)));
  for(const x of seq(1<<n)){
   let pred=0;
   for(let i=0;i<n;i++)pred|=M[i]&(x>>i&1);
   check(pred===label(x));tested++;unseen+=+(pc(x)!==1);
  }
 }
 return {n,tasks:2**n,tested,unseen};
}
// Monotone rules. Fixed positive DNF reads directly stored labels, no inversion.
function monotone4(){
 let tasks=0,tests=0;
 for(let f=0;f<65536;f++){
  let ok=true;
  for(let x=0;x<16&&ok;x++)if(f>>x&1)
   for(let i=1;i<16;i*=2)if(!(f>>(x|i)&1))ok=false;
  if(!ok)continue;
  let M=seq(16).map(x=>compare(f>>x&1));
  for(const x of seq(16)){
   let p=0;for(let z=0;z<16;z++)p|=M[z]&+((x&z)===z);
   check(p===(f>>x&1));tests++;
  }
  tasks++;
 }
 check(tasks===168);return {tasks,tests};
}


// Minimum NAND instructions, free fanout, any number of intermediates.
// x,y,b give the truth-table words AA,CC,F0, with x fastest.
function nandCost(complement){
 const vars=[0,255,170,204,240];if(complement)vars.push(15);
 const tgt=170^204^240;
 let buf=[[]],counts=[];
 for(let depth=1;depth<=7;depth++){
   counts.push(buf.length);
   const seen=new Set(),next=[];
   for(const rest of buf){
    const h=vars.concat(rest);
    for(let i=0;i<h.length;i++)for(let j=0;j<=i;j++){
      const z=255^(h[i]&h[j]);
      if(z===tgt)return {depth,counts};
      if(h.includes(z)||depth===7)continue;
      const w=rest.concat(z).sort((a,b)=>a-b);
      const key=String.fromCharCode(...w);
      if(!seen.has(key)){seen.add(key);next.push(w);}
    }
   }
   buf=next;
 }
 const N=(x,y)=>255^(x&y),X=(x,y)=>{let t=N(x,y);return N(N(x,t),N(y,t));};
 check(X(X(170,204),240)===tgt);
 return {depth:8,counts};
}


// Learn b and slopes via point comparisons, use k binary ANDs in a fixed circuit.
function affine(n){
 const m=1<<n,rows=[];
 for(let s=0;s<=n;s++){
   let hits=0,solved=0;
   for(let t=0;t<2*m;t++){
    const f=x=>(t>>n)^bit(t&x);
    const b=compare(f(0));let a=0;
    for(let i=0;i<s;i++)a|=(compare(f(1<<i))^b)<<i;
    let right=0;
    for(let x=0;x<m;x++){
     // Simulate s parallel two-input products followed by XOR reduction.
     let pred=b;
     for(let i=0;i<s;i++)pred^=(a>>i&1)&(x>>i&1);
     right+=+(pred===f(x));
    }
    solved+=+(right===m);hits+=right;
   }
   check(solved===2**(s+1)&&hits===m*m+m*2**s);
   rows.push({s,solved,outOf:2*m,acc:hits/(2*m*m)});
 }
 return rows;
}
// Whole-domain strict Hamming improvement with an incumbent. Never reset for free.
function batch(n){
 const M=2**(n+1),a=seq(M),x=seq(1<<n);
 const y=(t,z)=>(t&1)^bit((t>>1)&z);
 const words=a.map(t=>{
   const w=new Uint32Array(Math.ceil(x.length/32));
   for(const z of x)w[z>>5]|=y(t,z)<<(z&31);
   return w;
 });
 const D=words.map(w=>words.map(v=>{
    let d=0;for(let i=0;i<w.length;i++)d+=pc(w[i]^v[i]);return d;
 }));
 let worst=0,total=0,free=0;
 for(const t of a){
   let h=0,cost=0;
   function tryIt(j){
     cost++;if(D[t][j]>=D[t][h])return 0;
     h=j;return 1;
   }
   if(tryIt(2))tryIt(1);
   else for(let j=3;j<M;j++)if(tryIt(j))break;
   check(t===h);worst=Math.max(worst,cost);total+=cost;
   // Arbitrary reset: split remaining functions into two-element buckets.
   const pairs=a.slice(0,M/2).map(i=>[i,i+M/2]);
   let q=0,answer=-1;
   for(let j=0;j<pairs.length;j++){
     const [p,r]=pairs[j];
     if(j!==pairs.length-1){q++;if(D[t][p]>=D[t][r^1])continue;}
     q++;answer=D[t][p]<D[t][r]?p:r;break;
   }
   check(answer===t);free=Math.max(q,free);
 }
 check(worst===M-2&&free===M/2);
 return {n,worst,free,mean:total/M};
}
// Fixed register vs a programmable, data-independent routing plane.
// Extra costs per inference after equal input/output charges are removed.
function link(n,h,R,w=51){
 const products=h;
 const transferT=products+(7+2)*products*R;
 const transferE=products+(8+2)*products*R;
 const wireT=h*w+4*h*R,wireE=h*w+5*h*R;
 return {n,h,R,w,transferT,transferE,wireT,wireE,sharedTrainT:4*h,sharedTrainE:5*h};
}


// Separate model: when trained, wiring may be compiled and frozen.
// M is an alternating matrix over binary arithmetic, stored by rows.
function learn2(n,label){
 const c=compare(label(0)),M=seq(n).map(()=>0);
 let a=0;
 for(let i=0;i<n;i++)a|=(compare(label(1<<i))^c)<<i;
 for(let i=0;i<n;i++)for(let j=i+1;j<n;j++){
   const b=compare(label((1<<i)|(1<<j)))^c^(a>>i&1)^(a>>j&1);
   M[i]|=b<<j;M[j]|=b<<i;
 }
 const terms=[];
 while(M.some(Boolean)){
   const i=M.findIndex(Boolean),j=seq(n).find(k=>M[i]>>k&1);
   const u=M[j],v=M[i];
   terms.push([u,v]);a^=u&v; // x_i squared equals x_i
   for(let k=0;k<n;k++)M[k]^=((u>>k&1)?v:0)^((v>>k&1)?u:0);
 }
 return {a,c,terms};
}
function infer2(z,x,k){
 let y=z.c^bit(x&z.a);
 for(let i=0;i<Math.min(k,z.terms.length);i++){
  let [u,v]=z.terms[i];y^=bit(x&u)&bit(x&v);
 }
 return y;
}
function four(){
 const X=seq(16);
 const table=f=>X.reduce((w,x)=>w|(f(x)<<x),0);
 const lin=seq(32).map(a=>table(x=>bit(x&a)^(a>>4)));
 const one=new Set();
 for(const a of lin)for(const b of lin)for(const c of lin)one.add(c^(a&b));
 const pairs=[];
 for(let i=0;i<4;i++)for(let j=i+1;j<4;j++)pairs.push((1<<i)|(1<<j));
 const counts=[0,0,0],seen=new Set();
 for(let f=0;f<2048;f++){
   const word=table(x=>{
     let y=bit(x&f)^(f>>4&1);
     pairs.forEach((p,i)=>y^=(f>>(i+5)&1)&+((x&p)===p));
     return y;
   });
   seen.add(word);
   const fit=learn2(4,x=>word>>x&1),r=fit.terms.length;
   counts[r]++;
   for(let k=0;k<=2;k++){
     const err=pc(table(x=>infer2(fit,x,k))^word);
     check(err===8-8*2**(-Math.max(0,r-k)));
     if(k===2)continue;
     let low=16;
     for(const h of (k?one:lin))low=Math.min(low,pc(word^h));
     check(low===err);
   }
 }
 check(seen.size===2048&&one.size===1152);
 return {counts,one:one.size,total:seen.size};
}
function illustrations(){
 const dense=x=>bit(x&15)&bit(x&240);
 const paired=x=>bit(x&(x>>1)&85);
 return [dense,paired].map(f=>{
  const learned=learn2(8,f),scores=seq(5).map(k=>{
    let hit=0;
    for(let x=0;x<256;x++)hit+=+(infer2(learned,x,k)===f(x));
    return hit/256;
  });
  check(scores[4]===1);return {learned,scores};
 });
}


console.log("closures",classes());
console.log("alarms",alarms(8),monotone4());
console.log("NAND",nandCost(true));
console.log("affine",affine(8));
console.log("batch",batch(8));
console.log("cost",[1,10,100].map(r=>link(8,8,r)));
console.log("quadratic",four(),illustrations());
