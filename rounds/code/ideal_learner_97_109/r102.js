// R102. Deterministic standard JavaScript with no packages.
// Grid values are exact for the finite tests. Six fractional binary places suffice for S<=4.
"use strict";
const seq=n=>Array.from({length:n},(_,i)=>i), F=n=>new Float64Array(n);
const check=(x,msg)=>{if(!x)throw Error(msg||"failed check");};
function rng(seed){
 let a=seed>>>0;
 return ()=>{a=(a+0x6D2B79F5)|0;let t=a;t=Math.imul(t^t>>>15,t|1);
 t^=t+Math.imul(t^t>>>7,t|61);return ((t^t>>>14)>>>0)/4294967296;};
}
function add(a,b,r){
 if(r===3){while(b){const c=a&b; a|=b;b=c<<1;}return a;}
 if(r===.5){a*=64;b*=64;while(b){const c=a&b;check(!(c&1));a^=b;b=c>>>1;}return a/64;}
 return a+b;
}
function mul(a,b,r){let z=0;for(let i=0;i<b;i++)z=add(z,a,r);return z;}
function table(r,flip,S,unit=false){
 const L=S+1,T=F(L*L);let ref=0,ss=0;
 for(let i=0;i<L;i++)for(let j=0;j<L;j++){
  const v=flip?mul(j,i,r):mul(i,j,r);
  T[i*L+j]=v;ss+=v*v;ref+=(i*j/(S*S))**2;
 }
 const C=unit?S*S:Math.sqrt(ss/ref);
 for(let i=0;i<T.length;i++)T[i]/=C;
 return {T,C,S,L};
}
// Linear continuation outside the last cell. There is no hidden-state clipping.
// gx and gw get the partial derivatives even when an operand is zero.
let gx=0,gw=0;
function edge(g,x,w){
 const {T,S,L}=g;
 const a=Math.abs(x)*S,b=Math.abs(w)*S;
 const i=Math.min(S-1,Math.floor(a)),j=Math.min(S-1,Math.floor(b));
 const u=a-i,v=b-j,z=i*L+j;
 const A=T[z],B=T[z+L],C=T[z+1],D=T[z+L+1];
 const e=B-A,f=C-A,h=D-C-e,s=x<0?-1:1,t=w<0?-1:1;
 gx=t*S*(e+v*h);gw=s*S*(f+u*h);
 return s*t*(A+e*u+(f+h*u)*v);
}
const flags=typeof process==="object"&&process.argv ? process.argv.slice(2) : [];
const small=flags.includes("--corners");
const H=small?1:8,P=4*H+1;
function model(name,r,flip=false,act=0,S=4,unit=false){
 return {name,tab:table(r,flip,S,unit),act};
}
function models(S=4,unit=false){return [
 model("ordinary",2,false,0,S,unit),model("ReLU",2,false,1,S,unit),
 model("tanh",2,false,2,S,unit),
 model("3(x,w)",3,false,0,S,unit),model("3(w,x)",3,true,0,S,unit),
 model(".5(x,w)",.5,false,0,S,unit),model(".5(w,x)",.5,true,0,S,unit)
];}
const names=["line","xor","disk","tiles"];
function data(n,seed,task){
 const R=rng(seed),arr=[];
 for(let i=0;i<n;i++){
  let x=2*R()-1,y=2*R()-1;
  let t=task===0?x+.5*y>0:task===1?x*y<0:task===2?x*x+y*y<2/Math.PI:
    ((Math.floor(2*(x+1))+Math.floor(2*(y+1)))&1)===1;
  arr.push([x,y,+t]);
 }
 return arr;
}
function init(seed){
 const R=rng(35000+seed),p=F(P);
 for(let k=0;k<P;k++)p[k]=(2*R()-1)*(k===P-1||k%4===2 ? .25 : .75);
 return p;
}
function engine(m){
 const {tab,act}=m,a=F(P);
 let out=0,visits=0;
 function sample(p,X,grad=null){
  const x=X[0],y=X[1];let z=p[P-1];
  for(let k=0;k<P-1;k+=4){
   const u=edge(tab,x,p[k]),ux=gw;
   let h=u+edge(tab,y,p[k+1])+p[k+2],uy=gw;
   let dh=1;
   if(act===1){dh=+(h>0);h=Math.max(0,h);}
   if(act===2){h=Math.tanh(h);dh=1-h*h;}
   if(!grad){out+=+(Math.abs(h)>1);visits++;}
   z+=edge(tab,h,p[k+3]);
   if(grad){a[k]=gx*dh*ux;a[k+1]=gx*dh*uy;a[k+2]=gx*dh;a[k+3]=gw;}
  }
  if(grad){
   const err=1/(1+Math.exp(-z))-X[2];
   for(let j=0;j<P-1;j++)grad[j]+=err*a[j];
   grad[P-1]+=err;
  }
  return z;
 }
 function score(p,X){
  let ok=0,loss=0;visits=out=0;
  for(let row of X){
   const z=sample(p,row);check(Number.isFinite(z));
   ok+=Number(+(z>=0)===row[2]);loss+=bce(z,row[2]);
  }
  return [ok/X.length,loss/X.length,out/visits];
 }
 return {sample,score};
}
function bce(z,t){return Math.max(0,z)-z*t+Math.log1p(Math.exp(-Math.abs(z)));}

const N=512,K=4096,STEPS=480,BATCH=32;
function train(m,task,seed,steps=STEPS){
 const tr=data(N,11000+seed,task),te=data(K,22000+seed,task);
 const E=engine(m),p=init(seed),R=rng(44000+seed);
 const a=F(P),b=F(P),d=F(P);
 const start=p.slice();let move=0;
 for(let k=1;k<=steps;k++){
  d.fill(0);
  for(let i=0;i<BATCH;i++)E.sample(p,tr[Math.floor(R()*N)],d);
  const lr=.015*(.55+.45*Math.cos(Math.PI*k/steps));
  const one=1/(1-.9**k),two=1/(1-.999**k);
  for(let j=0;j<P;j++){
   const g=d[j]/BATCH;
   a[j]=.9*a[j]+.1*g;b[j]=.999*b[j]+.001*g*g;
   p[j]-=lr*a[j]*one/(Math.sqrt(b[j]*two)+1e-8);
   // Only the trainable weights are projected. Biases and hidden outputs are unrestricted.
   if(j!==P-1&&j%4!==2)p[j]=Math.max(-1,Math.min(1,p[j]));
  }
 }
 for(let j=0;j<P-1;j++)if(j%4<2)move+=(start[j]-p[j])**2;
 const t=E.score(p,tr),v=E.score(p,te);
 return [t[0],v[0],v[1],v[2],Math.sqrt(move)];
}
const mean=a=>a.reduce((x,y)=>x+y,0)/a.length;
const sd=a=>Math.sqrt(a.reduce((s,y)=>s+(y-mean(a))**2,0)/(a.length-1));
function suite(M,seeds,tasks=seq(4)){
 const res=[];
 for(let m of M)for(let t of tasks){
  const rows=seq(seeds).map(i=>train(m,t,i+1)),col=k=>rows.map(v=>v[k]);
  const stats=[mean(col(1)),sd(col(1)),mean(col(0)),mean(col(2)),mean(col(3)),mean(col(4))];
  res.push({name:m.name,task:names[t],stats,rows});
 }
 return res;
}

function verify(){
 const R=rng(9034281),eps=1e-6;
 let plain=0,count=0,grid=0,net=0,partial=0,pc=0;
 check(mul(3,2,3)===15&&mul(2,3,3)===14&&mul(1,2,.5)===.5);
 for(const m of models()){
  const g=m.tab;
  for(let i=0;i<=4;i++)for(let j=0;j<=4;j++)
   grid=Math.max(grid,Math.abs(edge(g,i/4,j/4)-g.T[5*i+j]));
  for(let k=0;k<400;k++){
   const x=k===0?0:3*R()-1.5,w=k===1?0:2*R()-1;
   if([x,w].some(q=>q!==0&&Math.abs(4*q-Math.round(4*q))<.0001))continue;
   let y=edge(g,x,w),a=gx,b=gw;
   if(m.name==="ordinary")plain=Math.max(plain,Math.abs(y-x*w),Math.abs(a-w),Math.abs(b-x));
   const u=(edge(g,x+eps,w)-edge(g,x-eps,w))/(2*eps);
   const v=(edge(g,x,w+eps)-edge(g,x,w-eps))/(2*eps);
   partial=Math.max(partial,Math.abs(a-u),Math.abs(b-v));pc+=2;
  }
  const E=engine(m);
  for(let s=1;s<=5;s++){
   let p=init(100+s),row=data(1,500+s,1)[0],d=F(P);
   E.sample(p,row,d);
   for(let j=0;j<P;j++){
    const old=p[j];
    p[j]=old+eps;const up=bce(E.sample(p,row),row[2]);
    p[j]=old-eps;const dn=bce(E.sample(p,row),row[2]);p[j]=old;
    net=Math.max(net,Math.abs((up-dn)/(2*eps)-d[j]));count++;
   }
  }
 }
 const g=models()[3].tab,C=g.C,e=2/C;
 const xor=[0,1,2,3].map(q=>{
  const h=edge(g,q>>1,1/8)+edge(g,q&1,1/8)+.75-e;
  return edge(g,h,.5)-(15-6*e)/C;
 });
 check(xor.map(x=>+(x>0)).join()==="0,1,1,0");
 check(Math.max(grid,partial,plain,net)<1e-6,"gradient check");
 return {grid,plain,pc,partial,count,net,xor};
}

function withTanh(){
 return models().slice(3).map(m=>({...m,act:2,name:m.name+"+tanh"}));
}

function report(label,res){
 console.log(label);
 console.log("mean test, SD test, mean training, test BCE, extrapolation fraction, first-layer movement");
 for(const r of res)console.log(r.name,r.task,...r.stats.map(z=>+z.toFixed(7)));
 return res;
}
// Separate capacity/training diagnostic: one hidden unit and all four binary corners.
function corners(m,count=64){
 check(H===1);
 const data4=[[0,0,0],[0,1,1],[1,0,1],[1,1,0]],E=engine(m);
 let hist=[0,0,0,0,0],bestLoss=Infinity;
 for(let seed=1;seed<=count;seed++){
  const p=init(seed),d=F(P),a=F(P),b=F(P);
  for(let step=1;step<=480;step++){
   d.fill(0);
   for(const row of data4) E.sample(p,row,d);
   const lr=.015*(.55+.45*Math.cos(Math.PI*step/480));
   for(let j=0;j<P;j++){
    const g=d[j]/4;
    a[j]=.9*a[j]+.1*g;b[j]=.999*b[j]+.001*g*g;
    p[j]-=lr*(a[j]/(1-.9**step))/(Math.sqrt(b[j]/(1-.999**step))+1e-8);
    if(j!==P-1&&j%4!==2)p[j]=Math.max(-1,Math.min(1,p[j]));
   }
  }
  const [acc,loss]=E.score(p,data4);
  hist[4*acc]++;bestLoss=Math.min(bestLoss,loss);
 }
 return [m.name,hist,bestLoss];
}

if(small){
 for(const m of models()) console.log(...corners(m));
 console.log("PASS CORNERS");
}else if(flags.includes("--check")){
 console.log(verify());
 console.log("PASS CHECK");
}else{
console.log("Gradients and XOR",verify());
const main=report("S=4",suite(models(),8));
const alt=report("S=3",suite(models(3).slice(3),8));
const activated=report("S=4 plus tanh",suite(withTanh(),8));
const all=[...main,...alt,...activated];
check(all.length===60);
for(const r of all){
 check(r.rows.length===8 && r.rows.every(a=>a.every(Number.isFinite)&&a[4]>0));
}
console.log("PASS R102");
}
