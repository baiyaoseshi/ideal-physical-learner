# 第99轮复算程序｜可调算子、学习容量与触点成本

[第 97 至 115 轮目录](../../README.md)　·　[本轮报告](../../notes/99.md)　·　[round99.js](round99.js)

在本文件所在目录执行 `node round99.js`。下文保留原复算说明和完整代码。

本页复算第 99 轮的固定双槽上界、改线学习机、隐藏规则辨认和正延迟压力测试。标准 JavaScript，无第三方依赖。代码可保存为 `round99.js`，使用 Node.js 18 或更高版本执行 `node round99.js`。完整代码已在 V8 运行。

## 程序结构

| 入口 | 对应问题 |
| --- | --- |
| `closure`、`both` | 以与非门为底层单位，核对面积和深度 |
| `mix`、`upper` | 允许跨槽混用、控制免费，穷举 136 种固定门对 |
| `box`、`run` | 四门右槽切换一条连线，学习固定或轮换规则，并按实测代价决定是否改线 |
| `identify` | 在 15 个窗口里识别 480 个独立的隐藏转移位，给出延迟预测 |
| `contact` | 正延迟下的另一组三类任务，右槽改为五个底门 |

`run` 的默认硬限制为 3,730 拍和 5,320 份。`T:Infinity` 与 `W:Infinity` 仅用于诊断跑完全程所需代价。`identify` 与 `contact` 返回完整执行代价。超限的敏感性诊断不计作预算内成绩。程序中的真状态、轮换方向、接线方向与盲测答案只供环境和断言使用。生产段不回读验收。学习器只能读已付费的成败或到位信号。

## 完整程序

```javascript
// 理想物理学习机第99轮。纯 JavaScript。Node.js 18+ 可执行，不联网、不读写文件。
// 1. 每个数字的第 i 位是一行真值。二输入行号 2x+y。
"use strict";
function ok(v,msg="assertion failed"){if(!v)throw Error(msg);}
const D=4,X=6,N=7,I=11,all=Array.from({length:16},(_,i)=>i);
const gate=(g,x,y,M=15)=>M&(
 ((g&1)?~(x|y):0)|((g&2)?~x&y:0)|((g&4)?x&~y:0)|((g&8)?x&y:0));
const base=[0,15,12,10];
// 最短程序，不限工作位。一次扩展只能产生一张新表。
function closure(g){
  const dist=all.map(()=>Infinity),seen=new Set(),q=[];
  function add(mask,n){
    if(seen.has(mask))return;
    seen.add(mask);q.push([mask,n]);
    for(const u of all)if((mask>>u)&1)dist[u]=Math.min(dist[u],n);
  }
  add(base.reduce((m,x)=>m|(1<<x),0),0);
  for(let i=0;i<q.length;i++){
    const [mask,k]=q[i],V=all.filter(x=>mask>>x&1);
    for(const x of V)for(const y of V)add(mask|1<<gate(g,x,y),k+1);
  }
  return dist;
}
const dist=all.map(closure),K=dist[N];
// 最短关键路径。允许整个上层并行。再核对面积和深度能同时达到。
const dep=all.map(x=>base.includes(x)?0:Infinity);
for(let k=1;k<=6;k++){
  const V=all.filter(x=>dep[x]<k);
  for(const x of V)for(const y of V){
    const z=gate(N,x,y);dep[z]=Math.min(dep[z],k);
  }
}
function both(a,depth,n){
  for(const x of a)if(depth[x]===dep[x]&&n===K[x])hit.add(x);
  if(n>=Math.max(...K))return;
  for(let i=0;i<a.length;i++)for(let j=0;j<=i;j++){
    const x=a[i],y=a[j],z=gate(N,x,y);
    if(a.includes(z))continue;
    both(a.concat(z),{...depth,[z]:1+Math.max(depth[x],depth[y])},n+1);
  }
}
const hit=new Set();both(base,Object.fromEntries(base.map(z=>[z,0])),0);
ok(hit.size===16);ok(K[D]===3&&K[X]===4&&dep[D]===3&&dep[X]===3);
console.log("gate k depth costD costX",all.map(g=>[g,K[g],dep[g],dist[g][D],dist[g][X]]));

// 对固定两槽放宽。两槽可免费混用，穷举最少串行发射时间。
// 直接计算单件最小时间和最小能量。正整数边权，动态规划到成本10即可。
function mix(ops,price,cap=10){
 const queue=Array.from({length:cap+1},()=>new Set()),best=all.map(()=>Infinity),seen=new Set();
 queue[0].add(base.reduce((m,x)=>m|(1<<x),0));
 for(let t=0;t<=cap;t++)for(const mask of queue[t]){
   if(seen.has(mask))continue;
   seen.add(mask);const v=all.filter(x=>mask>>x&1);
   for(const x of v)best[x]=Math.min(t,best[x]);
   for(const op of ops){
     const nt=t+price[op]+1;if(nt>cap)continue;
     for(const x of v)for(const y of v){
       const z=gate(op,x,y);
       if(!(mask>>z&1))queue[nt].add(mask|1<<z);
     }
   }
 }
 return best.map(x=>Math.min(x+2,13));
}

const names=[N,X,D],range=n=>Array.from({length:n},(_,i)=>i);
const sum=a=>a.reduce((x,y)=>x+y,0);
const pairs=[];
for(const i of all)for(const j of all)if(i<=j){
 const allCosts=mix([i,j],dep),cost=names.map(x=>allCosts[x]);
 ok(sum(cost.map(v=>Math.min(v,8)))>=18);
 pairs.push({i,j,cost,allCosts,k:K[i]+K[j]});
}
// 仅用 T，超过10个服务拍及无解统一放宽至11拍，未扣零件设计费。
function upper(counts,T=3730,Kmax=Infinity){
 let max=-1,which=[],tested=0;
 for(const o of pairs){
   if(o.k>Kmax)continue;tested++;
   const order=[0,1,2].sort((a,b)=>o.cost[a]-o.cost[b]);
   let rem=T,count=0;
   for(const j of order){
     const n=Math.min(counts[j],Math.floor(rem/o.cost[j]));
     rem-=n*o.cost[j];count+=n;
   }
   if(count>max){which=[];max=count;}
   if(count===max)which.push([o.i,o.j,...o.cost]);
 }
 return {max,tested,which};
}
for(const lim of [7,Infinity]){
 const z=upper([212,212,212],3730,lim);
 ok(z.max===625);console.log("fixed upper",lim,z);
}
const n=(a,b)=>~(a&b)&15;
function box(a,b,mode){
 const s=n(a,b),u=n(a,s),v=n(b,s);
 return n(u,mode?u:v);
}
const permute=a=>a.length?a.flatMap(v=>permute(a.filter(w=>v!==w)).map(u=>[v,...u])):[[]];
const rows=permute([0,1,2,3]).map(a=>{
 const vec=f=>sum(a.map((k,i)=>f(k)<<i));
 const x=vec(k=>k>>1),y=vec(k=>k&1);
 const answers=names.map(f=>gate(f,x,y));
 ok(n(x,y)===answers[0]&&box(x,y,0)===answers[1]&&box(x,y,1)===answers[2]);
 return {x,y,answers};
});
console.log("physical rewiring, lane permutations",rows.length);


// 第99轮主试验。物理接口采用四位锁步字，布尔真为15，假为0。
// N、X、D 顺序的三个试做结果编码当前状态。固定对照用 N 合成 D。
// 训练仅看时刻 0、1，生产 t=2..10 再也不看验收。
// r 是每次实际改线的时长；rho 是写入每拍的能量。
// delay 是触点造成的每次右槽调用额外拍数；extra 是每次右槽调用额外能量。
function run(a,g,opt={}){
 const {B=70,L=9,r=4,rho=2,delay=0,extra=0,policy="tune",T=3730,W=5320,
        lane=0,flip=0,hidden=null}=opt;
 const fixed=policy==="fixed";
 const reg=Array(38).fill(0),stop={};
 let t=0,w=0,io=0,ctrl=0,rewrites=0,mode=0,right=0,count=0;
 let epoch=0,phase=a,good=0,pilot=0,bad=0,cut=false,fee=0,forecast=[],replayed=[];
 const {x,y,answers}=rows[lane];
 // 关机保留 38 次清零和一次断电，若处于 D 状态，还要保留一条归位指令与写回。
 function pay(dt,de=dt,next=mode){
   if(t+dt+77+next*(1+r)>T || w+de+77+next*(1+rho*r)>W)throw stop;
   t+=dt;w+=de;
 }
 function port(){pay(1);io++;}
 function nand(k,u,v){pay(2);ctrl++;reg[k]=n(u,v);}
 function change(target){
   const act=target!==mode;
   pay(1+(act?r:0),1+(act?rho*r:0),target);io++;
   if(act){mode=target;rewrites++;}
   return act?r:0;
 }
 function advance(){
   port();epoch++;phase=hidden?hidden[epoch]:(phase+g)%3;
 }
 function piece(path,isPilot){
   port();let out;
   if(path===0){pay(2);out=n(x,y);}
   else if(path===3){
     pay(2);reg[36]=n(y,y);
     pay(2);reg[36]=n(x,reg[36]);
     pay(2);out=n(reg[36],reg[36]);
   }else{
     ok(mode===path-1);pay(4+delay,5+extra);right++;
     out=box(x,y,mode);
   }
   reg[37]=out;port();
   const s=+(out===answers[phase]);good+=s;bad+=1-s;count++;
   if(isPilot)pilot+=s;
   return s?15:0; // 正式生产时不读回
 }
 try{
   port();for(let k=0;k<38;k++)nand(k,15,15);
   for(let h=0;h<2;h++){
     if(h===1)advance();
     // 翻转试做顺序时仍然只在 X 和 D 之间实际改线两次。
     const order=h?(flip?[2,0,1]:[2,1,0]):(flip?[1,0,2]:[0,1,2]);
     for(const j of order){
       if(!fixed&&j!==0&&j-1!==mode){
         const elapsed=change(j-1);
         if(h===0){
           // 端口只返回到位是否早于 B 拍，测量包含在改线时间内，另付一次读取。
           port();reg[9]=elapsed<B?15:0;fee=reg[9];
         }
       }
       port();const s=piece(fixed&&j===2?3:j,true);port();
       reg[3*h+j]=policy==="noScore"?(j===0?15:0):s;port();
     }
   }
   // 0..5 是两次试做，6..8 为第三个相位。每个结果用6次 NAND。
   for(let j=0;j<3;j++){
     const k=(j+1)%3,l=(j+2)%3;
     nand(10,reg[j],reg[3+j]);nand(11,reg[k],reg[3+l]);nand(12,reg[l],reg[3+k]);
     nand(13,reg[10],reg[11]);nand(14,reg[13],reg[13]);nand(6+j,reg[14],reg[12]);
   }
   // 如果选 D，按试做实测到位标志分到改线或三次 N 合成。固定机无需此逻辑。
   if(!fixed)for(let j=0;j<3;j++){
     const s=reg[3*j+2],q=policy==="always"?15:policy==="never"?0:reg[9];
     nand(15,s,q);nand(16+2*j,reg[15],reg[15]);
     nand(22,s,reg[15]);nand(17+2*j,reg[22],reg[22]);
   }
   for(let b=0;b<L;b++){
     advance();
     const j=policy==="noG"?1:(b+2)%3; // 固定时序接线，顺序 2,0,1 重复
     const lines=[reg[3*j],reg[3*j+1],fixed?0:reg[16+2*j],fixed?reg[3*j+2]:reg[17+2*j]];
     ok(sum(lines)===15);
     const route=lines.indexOf(15);
     if(!fixed)change(route===2?1:0);
     port();forecast.push(route===3?2:route);replayed.push(phase);
     for(let k=0;k<B;k++)piece(route,false);
     port();if(!fixed)change(0);
   }
 }catch(e){if(e!==stop)throw e;cut=true;}
 if(mode){t+=1+r;w+=1+rho*r;rewrites++;io++;mode=0;}
 t+=77;w+=77;io++;ctrl+=38;
 for(let k=0;k<38;k++)reg[k]=n(15,15);
 ok(reg.every(v=>v===0)&&mode===0&&t<=T&&w<=W&&good+bad===count);
 return {good,pilot,bad,count,t,w,io,ctrl,rewrites,right,cut,fee,forecast,replayed};
}


// 只允许每个试件问一个二元问题。预先穷尽 9 个 (初态,步长)。
let zcount=0;
for(let a=0;a<3;a++)for(let g=0;g<3;g++)for(const lane of range(24))for(const flip of [0,1]){
 const z=run(a,g,{lane,flip}),f=run(a,g,{lane,flip,policy:"fixed"});
 const q=run(a,g,{lane,flip,T:Infinity,W:Infinity}),u=run(a,g,{lane,flip,policy:"fixed",T:Infinity,W:Infinity});
 ok(q.forecast.join()===q.replayed.join()&&q.forecast.join()===u.forecast.join()&&q.good===632);
 if(g){
   ok(!z.cut&&z.good===632&&z.t===3705&&z.w===4161&&z.io===1341&&z.ctrl===106&&z.rewrites===8);
   ok(u.t===4052&&u.w===4264);
 }
 zcount++;
}
console.log("phase,step,lane,order",zcount);
const stats=arr=>[Math.min(...arr),Math.max(...arr),sum(arr)/arr.length];
function output(options={}){
 const samples=[];
 for(const a of [0,1,2])for(const g of [1,2])samples.push(run(a,g,options));
 return stats(samples.map(s=>s.good));
}
for(const policy of ["tune","fixed","noG","noScore","never"])
 console.log("dynamic",policy,output({policy}));
for(const a of [0,1,2])console.log("fixed law",a,["tune","fixed"].map(policy=>run(a,0,{policy}).good));
for(const r of [1,4,7,8,10,12,16,30,69,70,80]){
 const u=run(1,1,{r,T:Infinity,W:Infinity});
 ok(u.t===(r<70?3673+8*r:4093+2*r));
 ok(u.w===(r<70?4097+16*r:4307+4*r));
 console.log("write cost, rewrites, unlimited T and W, hard caps",r,u.rewrites,u.t,u.w,output({r}));
}
for(const v of [1,2,3])console.log("delay, additional energy per right call",v,output({delay:v,extra:v}),output({extra:v}));
console.log("unlimited fixed N+X",run(0,1,{T:Infinity,W:Infinity,policy:"fixed"}));
const shocks=[];
for(const a of [0,1,2])for(const g of [1,2]){
 const hidden=range(11).map(i=>(a+g*Math.min(i,1))%3);
 // 两次试做完全一样，之后固定为第二次试做状态
 shocks.push(run(a,g,{hidden,T:Infinity,W:Infinity}).good);
}
console.log("structural break, no cap",stats(shocks));


// 纯学习测试。三组各160个独立隐藏转移位，分成15窗，每窗32项。
// 保持/交换只影响验收器。试做从 A 出发，延迟盲测从 B 出发。
// 两种配置的编号映射 wire 不对学习机公开，先校准一次。
const menus=[[7,8],[4,2],[6,9]];
const capped=pairs.map(o=>menus.map(([a,b])=>Math.min(8,o.allCosts[a],o.allCosts[b])));
ok(Math.min(...capped.map(sum))===18);
console.log("learning: min sum capped at 8",Math.min(...capped.map(sum)));
const fixedLearning=pairs.map(o=>{
 const ask=menus.map(([a,b])=>Math.min(o.allCosts[a],o.allCosts[b])+1);
 const order=ask.slice().sort((a,b)=>a-b);
 let rest=3730-480,got=0;
 for(const t of order){const k=Math.min(160,Math.floor(rest/t));rest-=k*t;got+=k;}
 return {i:o.i,j:o.j,got,ask};
});
ok(Math.max(...fixedLearning.map(x=>x.got))===467);
console.log("max fixed IDs with 480 required answers",fixedLearning.filter(x=>x.got===467));
function identify(wire,lane,source,r=4,d=0){
 const R=Array(38).fill(0),{x,y}=rows[lane];let addr=0,t=0,w=0,sw=0,score=0;
 function pay(a,b=a){t+=a;w+=b;}
 function inv(k,z){pay(2);R[k]=n(z,z);}
 function set(a){pay(1);if(a!==addr){pay(r,2*r);addr=a;sw++;}}
 function act(type){
   pay(1);let z;
   if(type===0){pay(2);z=n(x,y);}
   else {pay(4+d,5+d);z=box(x,y,wire^addr);}
   pay(1);R[37]=z;return z;
 }
 pay(1);for(let i=0;i<38;i++)inv(i,15);
 pay(1);const obs=act(1);pay(1);R[32]=obs===gate(D,x,y)?15:0;pay(1);
 inv(33,R[32]); // 地址接线仅由上面的实际结果选择
 for(let group=0;group<3;group++){
   if(group)set(R[group===1?33:32]?1:0);
   pay(1);
   for(let win=0;win<5;win++){
     pay(1); // 两个初态的环境分支走一步，另一支真相一直封存
     const truth=[];
     for(let k=0;k<32;k++){
       const h=source(group,win,k);
       const want=gate(menus[group][h],x,y);
       const z=act(group);pay(1);R[k]=(z===want)?15:0;
       // 只在外部评分。另一个初态 B 经过同一转移后是否保持 B。
       truth[k]=menus[group][1-h]===menus[group][1]?15:0;
     }
     for(let k=31;k>=0;k--){pay(1);score+=+(R[k]===truth[k]);}
   }
   pay(1);
 }
 set(0);for(let i=0;i<38;i++)inv(i,15);pay(1);
 ok(R.every(z=>z===0)&&addr===0);
 return {score,t,w,sw};
}
let idruns=0;
for(const wire of [0,1])for(const lane of range(24))for(let seed=0;seed<12;seed++){
 let v=seed;
 const z=identify(wire,lane,()=>{
   v=(Math.imul(1664525,v)+1013904223)>>>0;
   return seed<2?seed:v>>>31;
 });
 ok(z.score===480&&z.sw===2&&z.t===3717&&z.w===4046);idruns++;
}
console.log("ID tests",idruns,identify(1,0,()=>1));
// 样本必要性。每一坐标单独检查两种隐藏位和所有 16 种试探真值表。
for(const [a,b] of menus)for(const v of all)
 ok(((v===a)!==(v===b))===(v===a||v===b));


// 独立压力测试。换成另一组三类任务，控制仍全用 N。
// 新右槽需5个底门。即使每次调用都对触点另加一拍一份，改线另花12拍24份。
const extraMenus=[7,1,9],cappedAlt=pairs.map(o=>extraMenus.map(j=>Math.min(10,o.allCosts[j])));
const tmin=Math.min(...cappedAlt.map(sum));
ok(tmin===20);
const upperAlt=3*193-Math.ceil((20*193-3730)/10);
console.log("positive contact delay, fixed upper",tmin,upperAlt);
function contact(order,initial,lane){
 const {x,y}=rows[lane],R=Array(38).fill(0);
 let t=0,w=0,mode=initial,charges=0,score=0;
 function pay(a=1,b=a){t+=a;w+=b;}
 function ctrl(i,a,b){pay(2);R[i]=n(a,b);}
 function produce(left,want){
   pay();
   if(left){pay(2);R[37]=n(x,y);}
   else{
     pay(5,7);const o=n(n(x,x),n(y,y)),v=n(x,y);
     R[37]=n(o,mode?o:v);
   }
   pay();const pass=R[37]===gate(want,x,y);
   score+=+pass;return pass?15:0;
 }
 pay();for(let i=0;i<38;i++)ctrl(i,15,15);
 for(const want of order){
   pay();
   pay();R[0]=produce(true,want);pay();pay();
   pay();R[1]=produce(false,want);pay();pay();
   ctrl(2,R[0],R[0]);ctrl(3,R[1],R[1]);
   ctrl(4,R[2],R[3]);ctrl(5,R[4],R[4]);
   pay();if(R[5]){pay(12,24);charges++;mode^=1;}
   pay();for(let j=0;j<191;j++)ok(produce(R[0],want)===15);pay();
 }
 pay();pay(12,24);charges++;mode=initial;
 for(let i=0;i<38;i++)ctrl(i,15,15);pay();
 ok(R.every(x=>x===0)&&mode===initial&&t<=3730&&w<=5320);
 return {score,t,w,charges};
}
const results=[];
for(const seq of permute(extraMenus))for(const init of [0,1])for(const i of range(24))
 results.push(contact(seq,init,i));
for(const key of ["score","t","w","charges"])console.log("contact",key,stats(results.map(z=>z[key])));
ok(results.length===288&&results.every(z=>z.score>upperAlt));
// 额外成本和是否切换的边界
for(let r=1;r<=100;r++){
 const model=run(0,1,{r,T:Infinity,W:Infinity});
 const always=run(0,1,{r,policy:"always",T:Infinity,W:Infinity});
 const never=run(0,1,{r,policy:"never",T:Infinity,W:Infinity});
 ok(model.t===Math.min(always.t,never.t));
 ok(model.rewrites===(r<70?8:2));
}

// 核对可调 480 规则机的物理敏感性。固定提交全部 480 个答案。
for(const r of [4,10,11])console.log("ID: price",r,identify(0,0,()=>0,r));
console.log("ID: one additional tick",identify(0,0,()=>0,4,1));
console.log("write threshold", [7,8,9,10,11,12].map(r=>[r,...output({r})]));
console.log("PASS R99");
```

## 复算时应看到

| 输出 | 数值 |
| --- | --- |
| `fixed upper` | 限面积或不限面积均为 625 |
| `dynamic tune` | 632，消耗 3,705 拍、4,161 份，用断言核对 |
| `dynamic fixed` | 同一学习方法的固定 N+X 为 555 至 591 |
| `max fixed IDs` | 上界 467 个可辨认转移位 |
| `ID tests` | 576 次运行，完整识别 480 位需 3,717 拍、4,046 份 |
| `positive contact delay` | 新任务的固定上界 566，可调构造交付 574 至 575 |
| 末行 | `PASS R99` |

硬件真值表按 00、01、10、11 从低位到高位编码。N、X、D、或非与同或分别是 7、6、4、1、9。触点保持在一个位置时，另一种函数不对外开放。脚本中的循环和索引负责复现预置程序板、器件、端口与外部验收。控制器内部的逻辑运算只用 N。
