"use strict";
// R109. Single-issue, no overlap. Physical slots are abstract area units.
const seq=n=>Array.from({length:n},(_,i)=>i);
const check=(p,msg="failed check")=>{if(!p)throw Error(msg);};
const pop=x=>{let c=0;while(x){x&=x-1;c++;}return c;};
const par=x=>pop(x)&1;
const X=seq(256),freq=(a,f)=>a.reduce((n,x)=>n+ +f(x),0);
const options=[];
for(let m=1;m<256;m++){
 const b=pop(m);
 if(b===1)options.push({m,b,id:"P"},{m,b,id:"W"});
 if([2,4,8].includes(b))options.push({m,b,id:"F"+b});
}
function layouts(t=255){
 if(!t)return [[]];
 const a=[];
 for(const s of options)if((s.m&t)===s.m&&(s.m&(t&-t)))
   for(const z of layouts(t^s.m))a.push([s,...z]);
 return a;
}
const all=layouts();
function spec(L){
 const np=freq(L,s=>s.id==="P");
 let area=np?10:0;
 for(let s of L)area+=s.id==="P"?1:s.id==="W"?2:2*(1<<s.b)+s.b;
 const name=L.map(s=>s.id).sort().join(".");
 return {L,area,name,np,kind:L.every(s=>s.id==="P")?"P":
   L.every(s=>s.id==="W")?"W":L.every(s=>s.b>1)?"F":"mix"};
}
const boards=all.map(spec);
function cost(y,delta=255,w=51,link=1){
 // Common 8 point queries. Per input: 3 interface + one XOR + one dirty pulse.
 let T=64,E=72,t=2,e=2,writes=0;
 for(let z of y.L){
  const q=1<<z.b;
  if(z.id==="P"){t+=3+2*link;e+=3+2*link;}
  if(z.b>1){t+=z.b+1;e+=z.b+1;}
  if(!(delta&z.m))continue;
  if(z.id==="P"){T+=link;E+=link;writes++;}
  else if(z.id==="W"){T+=w;E+=w;writes++;}
  else{
   T+=5*(q-1)+w*q/2;
   E+=6*(q-1)+w*q/2;
   writes+=q/2;
  }
 }
 t+=4*(y.L.length-1);e+=5*(y.L.length-1);
 return {T,E,t,e,writes};
}
function capacity(c,T,E){
 return Math.max(0,Math.min(Math.floor((T-c.T)/c.t),Math.floor((E-c.E)/c.e)));
}
function compact(y){return y.L.map(s=>s.id+"["+s.m.toString(16)+"]").join(" ");}
function optimize(A,T,E,delta=255,w=51,link=1){
 const best={},counts={};
 for(const y of boards)if(y.area<=A){
  const c=cost(y,delta,w,link),n=capacity(c,T,E);
  for(const k of [y.kind,y.np?"dual":"solo","all"]){
   counts[k]=(counts[k]||0)+1;
   if(!best[k]||best[k].n<n||(best[k].n===n&&best[k].area>y.area))
     best[k]={n,area:y.area,name:y.name,design:compact(y),c};
  }
 }
 return {best,counts};
}


// Only the teacher knows the new mask. On a chosen input the learner asks
// whether output 1 is strictly better than output 0.
function learn(compare){
 let m=0;
 for(let i=0;i<8;i++)m|=compare(1<<i)<<i;
 return m;
}
function extract(mask,x){
 let p=0,u=0;
 for(let i=0;i<8;i++)if(mask>>i&1)u|=(x>>i&1)<<p++;
 return u;
}
function compile(b,d){
 const q=1<<b,a=new Uint8Array(q);
 let g=0,p=0;
 for(let i=1;i<q;i++){
    const next=i^(i>>1);
    p^=+!!(d&(next^g));g=next;a[g]=p;
 }
 return a;
}
function validate(){
 const byB={};
 for(const b of [2,4,8]){
   const V=seq(1<<b);
   const tables=V.map(d=>compile(b,d));
   for(const d of V){
     check(tables[d].reduce((s,x)=>s+x,0)===(d?V.length/2:0));
     for(const x of V)check(tables[d][x]===par(d&x));
   }
   for(const m of V)for(const d of V)for(const x of V)
     check((tables[m][x]^tables[d][x])===tables[m^d][x]);
   byB[b]=tables;
 }
 for(const m of X){
   const learned=learn(x=>+(par(x&m)===1));
   check(learned===m);
   for(const x of X)check(par(x&learned)===par(x&m));
 }
 // For affine targets the full-batch loss depends only on XOR difference.
 const reach=Array(9).fill(0);
 for(const d of X)if(d){
   check(freq(X,x=>par(x&d))===128);
   for(let j=1;j<=8;j++)reach[j]+=+(pop(d)<=j);
 }
 // Verify the actual transfer, routing and compiled representations for
 // each layout, cycling the masks, sweeping all 256 data inputs.
 const extracts=X.map(a=>X.map(x=>extract(a,x)));
 for(let k=0;k<boards.length;k++){
   const y=boards[k],m=(107*k+13)&255;
   const cells=y.L.map(z=>[z,extract(z.m,m)]);
   for(const x of X){
    let acc=0;
    for(const [z,v] of cells){
     const a=extracts[z.m][x];
     acc^=z.id==="W"?(v?a:0):z.id==="P"?(v&a):byB[z.b][v][a];
    }
    check(acc===par(x&m));
   }
 }
 return {families:boards.length,layoutInputs:boards.length*256,
    maskInputs:65536,reach,deltaTableCases:[2,4,8].map(b=>2**(3*b))};
}


const specKeys=[...new Map(boards.map(y=>[y.name,y])).values()];
const required=(T,E)=>Math.max(T,Math.ceil(20*E/23));
function target(R,A=80,w=51,link=1){
 let D=Infinity,names=[];
 for(const y of specKeys)if(y.area<=A){
   const v=cost(y,255,w,link),d=required(v.T+R*v.t,v.E+R*v.e);
   if(d<D){D=d;names=[y.name];}else if(d===D)names.push(y.name);
 }
 return {R,D,names};
}
function regimes(A=80,w=51,link=1,end=1600){
 const result=[];
 for(let R=1;R<=end;R++){
   const {D,names}=target(R,A,w,link);
   if(!result.length||result[result.length-1].names.join()!==names.join())
    result.push({start:R,end:R,D,names});
   else result[result.length-1].end=R;
 }
 return result;
}
function sequence(changes,uses,A=80,w=51,link=1){
 const best={};
 for(const y of boards)if(y.area<=A){
  let T=0,E=0;
  for(let i=0;i<changes.length;i++){
   const z=cost(y,changes[i],w,link);T+=z.T+uses[i]*z.t;E+=z.E+uses[i]*z.e;
  }
  const D=required(T,E);
  for(const k of [y.kind,y.np?"dual":"solo","all"])
   if(!best[k]||best[k].D>D||best[k].D===D&&best[k].area>y.area)
    best[k]={T,E,D,area:y.area,name:y.name,design:compact(y)};
 }
 return best;
}


// A separate causal board, not a member of the static partition sweep.
// P + four F2, cached mask, count to 11, selector. 18+40+8+4+10=80.
function online(changes,uses){
 const P=boards.find(y=>y.kind==="P");
 const F=boards.find(y=>y.name==="F2.F2.F2.F2");
 let T=0,E=0,theta=0,cache=0,last=0,actions="";
 for(let i=0;i<changes.length;i++){
  const mode=last>=11;actions+=mode?"F":"P";theta^=changes[i];
  const c=mode?cost(F,theta^cache):cost(P,255);
  T+=c.T+4;E+=c.E+4; // choose and reset counter. P always reloaded.
  if(mode){
    T+=40;E+=48; // 8 additional XORs and 8 writes to mirror
    cache=theta;
  }
  const r=uses[i];T+=r*(1+c.t);E+=r*(1+c.e);last=Math.min(r,11);
 }
 return {T,E,D:required(T,E),actions};
}
function dynamic(uses,changes){
 const b=sequence(changes,uses);
 return {fixed:b.all,solo:b.solo,online:online(changes,uses)};
}


// Separate threshold example, exact integers. Carry 3: leave a 1, carry a 1.
function variant(){
 const plus=(a,b)=>{while(b){const c=a&b;a|=b;b=c<<1;}return a;};
 const res=[];
 for(const k of [0,3]){
   const rules=seq(8).map(w=>{
    let z=0;const f=seq(4).map(x=>{
     if(x)z=k?plus(z,w):z+w;return z;
    });
    const y=f.map(x=>+(x>=7)).join("");
    return {w,f,y,newErrors:freq(seq(4),x=>y[x]!=="0001"[x])};
   });
   const options=rules.filter(a=>a.newErrors===0);
   const minJump=Math.min(...options.map(a=>Math.abs(4-a.w)));
   check(rules[4].y==="0011"&&minJump===(k?2:1));
   res.push({k,rules,minJump});
 }
 return res;
}
function retention(){
 // y = x OR (z AND all four memory bits)
 const masks=seq(16),p=.01;
 return masks.map(w=>{
   const old=[0,1,0,1],now=[0,1,1,1];
   const err=(v,r)=>freq(seq(4),i=>+!!((i&1)||((i&2)&&v===15))!==r[i]);
   let damage=0,dist=5;
   for(const v of masks){
    const d=pop(w^v);
    if(err(v,old))damage+=p**d*(1-p)**(4-d);
    if(!err(v,now))dist=Math.min(dist,d);
   }
   check(dist===4-pop(w));
   return {w,damage,dist,old:err(w,old),now:err(w,now)};
 });
}
function oneChange(){
 // Each query is 0 vs 1 at one input, and the old rule is in memory.
 for(const m of X)for(let i=0;i<8;i++){
   const secret=m^(1<<i);
   const ask=x=>par(x&secret);
   const points=[170,204,240];
   const id=points.reduce((z,x,l)=>z|((ask(x)^par(x&m))<<l),0);
   check(id===i);
 }
 return X.length*8;
}


// Genuinely different assignments are enumerated, not just block sizes.
check(boards.length===10239&&specKeys.length===36);
const eligible=boards.filter(y=>y.area<=80);
const sample=optimize(80,4000,4600);
const frontier=[600,840,1600,4000].map(T=>{
 const E=Math.floor(23*T/20),{best:b}=optimize(80,T,E);
 return [T,E,b.P.n,b.W.n,b.F.n,b.all.n,b.all.name];
});
const areas=[16,18,32,40,72,80,520].map(A=>{
 let z=optimize(A,4000,4600);return [A,z.counts.all,z.best.all.n,z.best.all.name];
});
const rows=["P.P.P.P.P.P.P.P","W.W.W.W.W.W.W.W","F2.F2.F2.F2","F4.F4","F8"].map(name=>{
 const y=specKeys.find(z=>z.name===name);
 return {name,area:y.area,all:cost(y),single:cost(y,1)};
});
console.log("validation",validate(),oneChange(),sample.counts);
console.log("costs",rows,frontier,areas);
console.log("thresholds",regimes(),regimes(520),regimes(80,12),regimes(80,51,4));
const changes=[255,...seq(15).map(i=>[3,2,1][i%3])];
console.log("uneven",sequence(changes,Array(16).fill(4)),sequence(changes,Array(16).fill(7)));
const drifts=seq(32).map(i=>255^(1<<(i%8)));
console.log("causal",[1,2,4,8,16].map(g=>[g,dynamic(seq(32).map(i=>Math.floor(i/g)%2?40:2),drifts)]));
console.log("plasticity",variant(),retention());
