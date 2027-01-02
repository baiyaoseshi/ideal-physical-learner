# 第100轮复算程序｜自主接线、存算转换与固定结构上界

[第 97 至 115 轮目录](../../README.md)　·　[本轮报告](../../notes/100.md)　·　[round100.js](round100.js)

在本文件所在目录执行 `node round100.js`。下文保留原复算说明和完整代码。

纯 JavaScript，完整程序已在 V8 中运行。可复制到 `round100.js`，用 Node.js 18 或更高版本执行 `node round100.js`。无需安装依赖，不联网、不读写数据文件。运行成功时最后一行为 `PASS R100`。

## 复核入口

| 程序 | 检验对象 |
| --- | --- |
| `closure`、`both`、`mix` | 与非门工艺、固定结构的最短时间与混用下界 |
| `grammar`、`apply`、`depth` | 只根据接线结构生成候选。外部验算器遍历所有二输入真值表 |
| `stream`、`latch` | 训练与盲测的环境，以及四个底门组成的两个锁存器 |
| `machine` | 结算失败后扩充记忆，交付后释放，搜索新接线，再按实际到位信号决策 |
| `pinned` | 固定 N+X 的可执行对照，核验整卷全对率恰好能达到 1/4 |
| `shuffled` | 固定随机种子打乱探索顺序，用于判断结果对顺序的敏感性 |

默认 `method` 为 `preview`，表示先在左侧逐门试算。`physical` 表示每个候选都改线，`virtual` 表示右侧只转成过记忆，后续一直用左侧逐门算。`width` 为第一窗口实际需要保留的答案数，控制器只接收结算请求的成败。`slope` 控制额外需要显式计算的动力参数数量。

隐藏状态、目标表、评测答案、初相和步长只由环境生成并判分。`tables`、`idx` 和 `minFees` 是外部核验数据，控制器不查询。`T:Infinity` 和 `W:Infinity` 用于诊断完整运行的开销，报告的按时成绩单独执行。真值表按 00、01、10、11 从低位到高位编号，N 为 7，X 为 6。

## 完整程序

```javascript
// 理想物理学习机第100轮。纯 JavaScript。Node.js 18+ 可执行，不联网、不读写文件。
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


const range=n=>Array.from({length:n},(_,i)=>i);
const nand=(a,b)=>(~(a&b))&15, sum=a=>a.reduce((v,x)=>v+x,0);
const permute=a=>a.length?a.flatMap(v=>permute(a.filter(w=>v!==w)).map(u=>[v,...u])):[[]];
const lanes=permute([0,1,2,3]).map(a=>{
  const word=f=>sum(a.map((k,i)=>f(k)<<i));return [word(k=>k>>1),word(k=>k&1)];
});
// 离线展开通用结构文法，纯连线检查，不计算目标，也不读反馈。
// 0=x,1=y，其余依次为早先底门。末门可将同一条线接到两个输入。
function grammar(max=4){
 const out=[];
 for(let size=1;size<=max;size++){
  function rec(path){
   const v=path.length;
   if(v===size){
     const used=new Set([size+1]);
     for(let i=size-1;i>=0;i--)if(used.has(i+2))for(const x of path[i])used.add(x);
     if(range(size).every(j=>used.has(j+2)))out.push(path);
     return;
   }
   for(let i=0;i<v+2;i++)for(let j=0;j<=i;j++){
     if(i===j&&v<size-1)continue;
     if(path.some(([a,b])=>a===i&&b===j))continue;
     rec(path.concat([[i,j]]));
   }
  }
  rec([]);
 }
 return out;
}
const plans=grammar();
function apply(plan,x,y){
 const out=[x,y];
 for(const [i,j] of plan)out.push(nand(out[i],out[j]));
 return out[out.length-1];
}
const depth=plan=>{
 const level=[0,0];for(const [i,j] of plan)level.push(1+Math.max(level[i],level[j]));
 return level.at(-1);
};
const tables=plans.map(p=>apply(p,12,10));
const idx=all.map(a=>tables.indexOf(a)+1);
console.log("graphs by size", [1,2,3,4].map(k=>plans.filter(p=>p.length===k).length));
console.log("tables",tables,"first (+1; 0=unreachable)",idx);
console.log("X wiring",plans[idx[X]-1]);
for(const [x,y] of lanes)for(const [k,p] of plans.entries())ok(apply(p,x,y)===gate(tables[k],x,y));
// 固定存算机的放宽：用同样的面积，即使赠送两组额外 NAND，存40位后最多3门。
// 所有单独可合成的门都同时赠送，允许逐门切换，无限中间量。
const minFees=range(6).map(k=>mix(all.filter(j=>K[j]<=k),dep));
console.log("K=1..5, min N/AND, X/XNOR",minFees.slice(1).map(a=>[Math.min(a[7],a[8]),Math.min(a[6],a[9])]));


// 每个时刻的数据有四条隔离通道。成败信号按整字广播，记忆为一个标量。
// 负载序列值只用于外部验收。order 只是无语义的结构扫描顺序。
const normal=plans.map((_,i)=>i);
const stats=a=>[Math.min(...a),Math.max(...a),sum(a)/a.length];
const bit=b=>b?15:0;
function stream(kind,width,blocks,seed){
 let v=seed;
 const toss=()=>{v=(Math.imul(v,1664525)+1013904223)>>>0;return seed<2?seed:v>>>31;};
 function window(m){
   if(kind==="f"){
     const truth=range(m).map(toss);
     return {obs:truth,answers:truth.slice().reverse()};
   }
   // 每个独立系统 a(0) 与 g 各一位。只在环境中演化。观测0、1，考3、4。
   const z=range(m/2).map(()=>{
     const a=[toss()],g=toss();
     for(let k=1;k<=4;k++)a.push(a.at(-1)^g);
     return a;
   });
   return {obs:[...z.map(a=>a[0]),...z.map(a=>a[1])],
           slopes:z.map(a=>a[1]^a[0]),answers:[...z.map(a=>a[3]).reverse(),...z.map(a=>a[4]).reverse()]};
 }
 const first=window(38);
 if(width===40){const e=window(2);first.obs.push(...e.obs);first.answers.unshift(...e.answers);}
 return [first,...range(blocks).map(()=>window(30))];
}
// 双轨 SR 存储。低有效 S,R，先一端后另一端，置位/清零后进入保持。
// 计费按一次完整写入4拍4份，包括总线、双轨驱动与稳定。
// 两个锁存分别占有右侧4个与非，存储时没有任何右侧计算。
function latch(old,v){
 const s=nand(v,v),r=v;
 let [q,qb]=old;
 for(let k=0;k<2;k++){q=nand(s,qb);qb=nand(r,q);}
 ok(q===v&&qb===(v^15)&&nand(15,qb)===q&&nand(15,q)===qb);
 return [q,qb];
}
function machine(opts={}){
 const {kind="G",width=40,blocks=11,seed=12,lane=0,target=6,order=normal,
        r=4,d=1,T=3730,W=5320,force="auto",method="preview",noFeedback=false,slope=0}=opts;
 const [x,y]=lanes[lane],sequence=stream(kind,width,blocks,seed);
 const reg=Array(38).fill(0),sr=[[0,0],[0,0]],book={},stop={};
 let useSerial=false,service=0;
 let t=0,w=0,score=0,answers=0,tries=0,okGraph=-1,mode="off",converted=0,cut=false;
 const settled=[], trace=[];
 const rt=1+r,rw=1+16*r; // 8个触点并写，每个每拍2份，另有一个命令位置
 function pay(label,c=1,e=c,after=mode){
   // 每步均保证能清空38字和归停。按当前角色另留锁存清零和拆线费。
   const ts=77+(after==="off"?0:rt)+(after==="mem"?8:0);
   const ws=77+(after==="off"?0:rw)+(after==="mem"?8:0);
   if(t+c+ts>T||w+e+ws>W)throw stop;
   t+=c;w+=e;
   const a=book[label]||(book[label]=[0,0]);a[0]+=c;a[1]+=e;
 }
 function wire(v){pay("wire",rt,rw,v);mode=v;converted++;}
 function save(i,v){ok(mode==="mem");pay("latches",4);sr[i]=latch(sr[i],v);}
 function off(){
   if(mode==="mem"){save(0,0);save(1,0);}
   if(mode!=="off")wire("off");
 }
 function right(p){
   ok(mode==="logic");service=depth(p)+1+d;pay("right",service,p.length+1+d);
   return apply(p,x,y);
 }

 // 左槽按拓扑执行，不暴露任何右槽中间值。三个暂存够用，末门覆盖目的。
 function seq(p,dest){
   const slots=[30,31,dest,dest];
   const get=j=>j===0?x:j===1?y:reg[slots[j-2]];
   for(let i=0;i<p.length;i++){
     const [a,b]=p[i];pay("serial",2);reg[i===p.length-1?dest:slots[i]]=nand(get(a),get(b));
   }
   return reg[dest];
 }

 function action(p,expected,dest,serial=false){
   pay("load");
   if(p===null){pay("left",2);reg[dest]=nand(x,y);}
   else reg[dest]=serial?seq(p,dest):right(p);
   pay("exit");const s=reg[dest]===gate(expected,x,y);
   pay("feedback");reg[dest]=bit(s); // 只有一位成败，立即覆盖工件结果
 }
 function ticks(label,m){for(let k=0;k<m;k++)pay(label);}
 function submit(v,truth){
    pay("submit");answers++;score+=+(v===bit(!truth));
 }
 function timeBeforeQueries(){if(kind==="G")ticks("env",3);}
 function first(){
   const data=sequence[0];pay("connect");
   if(force==="early"){wire("mem");save(0,0);save(1,0);}
   for(let i=0;i<38;i++){
     if(kind==="G"&&i===19)pay("env");
     action(null,data.obs[i]?8:7,i);
   }
   // 只读结算请求的成败。额外两位若未到齐，不释放任何一条记录。
   pay("request");const ready=data.obs.length===38;pay("ack");
   if(!ready){
      if(mode!=="mem"&&force!=="locked"){wire("mem");save(0,0);save(1,0);}
      for(let j=0;j<2;j++){
         if(kind==="G"&&j===1)pay("env");
         if(mode==="mem"){pay("copy");save(j,reg[j]);}
         action(null,data.obs[38+j]?8:7,j);
      }
      pay("request");pay("ack");
   }
   pay("disconnect");timeBeforeQueries();if(!ready)timeBeforeQueries();
   for(let k=data.obs.length-1;k>=0;k--){
     const v=k>=38?reg[k-38]:(!ready&&k<2?(mode==="mem"?sr[k][0]:0):reg[k]);
     submit(v,data.answers[data.obs.length-1-k]);
   }
   off();settled.push([answers,score,t,w]); // 仅审计
 }
 function search(){
   for(const id of order){
     const p=plans[id];tries++;
     if(method==="physical")wire("logic");
     pay("connect");action(p,target,26,method!=="physical");pay("disconnect");
     if(noFeedback)reg[26]=0;
     pay("control",2);reg[27]=nand(reg[26],reg[26]);
     trace.push([id,reg[26]]);
     if(reg[26]){
       // 6个有价标量保存当前程序位置，地址也是学习到的状态。
       for(let q=0;q<6;q++){
         pay("control",2);reg[32+q]=nand(15,bit(!((id>>q)&1)));
       }
       okGraph=id;
       if(method==="virtual"){useSerial=true;return;}
       if(method!=="physical"){
         wire("logic");pay("connect");action(p,target,26);pay("disconnect");
       }
       // 实际服务时间小于左槽已执行的 2n 拍才保留右路。到位线直接与定时触点取样。
       pay("early");reg[27]=bit(service<2*p.length);
       pay("control",2);reg[28]=nand(reg[26],reg[27]);
       pay("control",2);reg[29]=nand(reg[28],reg[28]);
       useSerial=!!reg[28];
       if(useSerial)off();
       return;
     }
   }
 }
 try{
   pay("start");for(let i=0;i<38;i++){pay("reset",2);reg[i]=nand(15,15);}
   first();
   search();
   if(okGraph!==-1){
     const address=sum(range(6).map(j=>+(!!reg[32+j])<<j));ok(address===okGraph);
     pay("connect");
     for(let b=0;b<blocks;b++){
       const batch=sequence[b+1];
       for(let i=0;i<30;i++){
         if(kind==="G"&&i===15)pay("env");
         action(plans[address],batch.obs[i]?(15^target):target,i,useSerial);
       }
       timeBeforeQueries();
       // 附加动力盲测。直接输出未给出的变化参数 g，计四次 N 和一次提交。
       if(kind==="G"&&b<slope){
         pay("inferG",2);reg[30]=nand(reg[0],reg[15]);
         pay("inferG",2);reg[31]=nand(reg[0],reg[30]);
         pay("inferG",2);reg[30]=nand(reg[15],reg[30]);
         pay("inferG",2);reg[30]=nand(reg[31],reg[30]);
         submit(reg[30],1-batch.slopes[0]);
       }
       for(let i=29;i>=0;i--)submit(reg[i],batch.answers[29-i]);
     }
     pay("disconnect");
   }
 }catch(e){if(e!==stop)throw e;cut=true;}
 // 终止费用已预留，未交付不计。关闭连接用断电归停，恢复默认空接线。
 if(mode==="mem"){for(let j=0;j<2;j++)sr[j]=latch(sr[j],0);t+=8;w+=8;book.endSR=[8,8];}
 if(mode!=="off"){t+=rt;w+=rw;book.endWire=[rt,rw];converted++;mode="off";}
 t+=77;w+=77;book.end=[77,77];for(let k=0;k<38;k++)reg[k]=nand(15,15);
 ok(t<=T&&w<=W&&reg.every(z=>z===0)&&mode==="off");
 ok(sum(Object.values(book).map(p=>p[0]))===t&&sum(Object.values(book).map(p=>p[1]))===w);
 return {useSerial,t,w,score,answers,tries,okGraph,converted,cut,book,settled};
}


// 核对计数与原始时钟。程序板只固化结构语法和搜索顺序。
ok(plans.length===46&&new Set(tables).size===13&&idx[X]===15);
for(const k of [1,2,3])ok(Math.min(minFees[k][6],minFees[k][9])>=9);
const need=40*(4+1+1)+330*(9+1+1);
console.log("relaxed fixed time floor, missing observations",need,Math.ceil((need-3730)/10));
ok(need===3870&&Math.ceil((need-3730)/10)===14);
for(const q of [0,15])for(const qb of [0,15])for(const v of [0,15]){
 const val=latch([q,qb],v);
 ok(val[0]===v&&val[1]===(v^15));
}
for(const a of [0,1])for(const g of [0,1]){
 const z=[a];for(let i=1;i<=4;i++)z.push(z.at(-1)^g);
 ok(z[3]===z[1]&&z[4]===z[0]&&(z[1]^z[0])===g);
}
for(const kind of ["f","G"]){
 for(const method of ["preview","physical","virtual"]){
  let tested=0,lo=1e9,hi=0;
  for(const lane of range(24))for(const seed of range(14))for(const width of [38,40]){
    const z=machine({lane,seed,width,kind,method});tested++;
    ok(z.tries===15&&z.okGraph===14);
    if(method!=="virtual")ok(z.score===330+width&&z.answers===z.score&&!z.cut);
    if(width===40){lo=Math.min(lo,z.score);hi=Math.max(hi,z.score);}
  }
  const q=machine({kind,method}),un=machine({kind,method,T:Infinity,W:Infinity});
  console.log("runs",kind,method,tested,[lo,hi],q.t,q.w,q.converted,"unlimited",un.t,un.w);
  if(method==="preview")console.log("ledger",kind,q.book);
 }
}
for(const width of [38,40])for(const force of ["auto","early","locked"]){
 const z=machine({width,force,seed:0});
 console.log("role control",width,force,z.score,z.t,z.w,z.converted);
}
for(const kind of ["f","G"]){
 let table=[];
 for(const target of all){
   const z=machine({kind,target});
   ok(z.okGraph===tables.indexOf(target));
   table.push([target,z.tries,z.score,z.t,z.w,z.useSerial]);
 }
 console.log("all targets",kind,table);
}
for(const d of [0,1,2,3,4,5]){
 const z=machine({d}),u=machine({d,T:Infinity,W:Infinity});
 console.log("contact penalty d, left?, completed, uncapped T/W",d,z.useSerial,z.score,u.t,u.w);
}
for(const r of [1,4,5,8,12,16,20]){
 const z=machine({r}),u=machine({r,T:Infinity,W:Infinity});
 console.log("reconfiguration r",r,z.score,u.t,u.w);
}
for(const method of ["preview","physical"]){
 const z=machine({noFeedback:true,method});
 console.log("no acceptance",method,z.score,z.okGraph);
}


// 固定 N+X 的达到构造。实际程序没有任何可改写接线，38字，末两项覆盖前两项。
// 逐一强制前两条可观测状态的四种组合，动态时同步改掉对应的第三、四时刻真相。
function pinned(kind,missing,seed,lane){
 const groups=stream(kind,40,11,seed),r=Array(38).fill(0);
 const {obs,answers}=groups[0];
 for(let i=0;i<2;i++){
   obs[i]=(missing>>i)&1;
   answers[39-i]=obs[i]; // G 中保持 t=1 不变，初态改变后相应改变 g
 }
 let t=0,w=0,score=0;
 const [x,y]=lanes[lane];
 function pay(a=1,b=a){t+=a;w+=b;}
 function reset(){pay();for(let i=0;i<38;i++){pay(2);r[i]=nand(15,15);}}
 function trial(left,h,slot){
   pay();const j=left?N:X;
   if(left){pay(2);r[slot]=nand(x,y);}
   else{pay(5,6);const m=nand(x,y);r[slot]=nand(nand(x,m),nand(y,m));}
   pay();pay();r[slot]=bit(r[slot]===gate(h?15^j:j,x,y));
 }
 reset();pay();
 for(let i=0;i<40;i++){
   if(kind==="G"&&(i===19||i===39))pay();
   if(i===38)pay(2);
   trial(true,obs[i],i%38);
 }
 pay(2);pay();if(kind==="G")pay(6);
 for(let i=39;i>=0;i--){
   pay();score+=+((i<2?0:r[i%38])===bit(!answers[39-i]));
 }
 pay();trial(false,0,0);pay(); // 也做一次参考件
 pay();for(const g of groups.slice(1)){
   for(let i=0;i<30;i++){if(kind==="G"&&i===15)pay();trial(false,g.obs[i],i);}
   if(kind==="G")pay(3);
   for(let i=29;i>=0;i--){pay();score+=+(r[i]===bit(!g.answers[29-i]));}
 }
 pay();reset();ok(t<=3730&&w<=5320);
 return {score,t,w};
}
for(const kind of ["f","G"]){
 const z=range(4).map(i=>pinned(kind,i,17,0));console.log("fixed attained",kind,z);
 ok(z.filter(x=>x.score===370).length===1);
 for(let row=0;row<24;row++)for(let b=0;b<4;b++)
    ok(pinned(kind,b,33,row).score===368+(b&1)+(b>>1));
}


// 同一程序不换目标表，改变枚举顺序；每次重置随机来源。
function shuffled(seed){
 const p=normal.slice();let a=seed;
 for(let i=p.length-1;i>0;i--){
   a=(Math.imul(1664525,a)+1013904223)>>>0;
   const j=Math.floor((a/4294967296)*(i+1));[p[i],p[j]]=[p[j],p[i]];
 }
 return p;
}
for(const kind of ["f","G"]){
 const trials=[],scores=[];
 for(const seed of range(1000)){
   const order=shuffled(10001+seed);
   const q=machine({kind,order,seed});
   scores.push(q.score);trials.push(q.tries);
 }
 console.log("random orders",kind,scores.filter(y=>y===370).length,stats(scores),stats(trials));
}
for(const a of [0,1,2,3,4,5,6,7]){
 const q=machine({slope:a});console.log("direct G queries",a,q.t,q.w,q.answers,q.score);
 if(a===4)ok(q.score===374&&q.t===3712&&q.w===4283);
}
for(const k of range(14))for(const i of range(24))ok(machine({seed:k,lane:i,slope:4}).score===374);
const checkF=machine({kind:"f"}),checkG=machine({kind:"G"});
ok(checkF.score===370&&checkF.t===3624&&checkF.w===4195);
ok(checkG.score===370&&checkG.t===3676&&checkG.w===4247);
console.log("PASS R100");
```

## 关键预期结果

| 复核项目 | 输出 |
| --- | --- |
| 候选图规模 | 3、3、8、32，共 46 张，13 种不同真值表 |
| 默认搜索 | 第 15 个成功，固定 f 用 3,624 拍，动态 G 用 3,676 拍 |
| 逐个实物改线 | 动态 G 用 3,728 拍、5,139 份能量 |
| 固定 N+X | 四种被覆盖的两位历史分别得到 368、369、369、370 分 |
| 额外输出四个动力参数 | 374 项全对，3,712 拍，4,283 份 |
| 搜索顺序压力测试 | 1,000 个种子下，固定 f 有 697 次全对，动态 G 有 594 次全对 |

随机输入仅用于查实现错误。固定结构的 1/4 和默认构造的 1 是给定条件下的计数与等价证明。打乱顺序的结果是样本频数。
