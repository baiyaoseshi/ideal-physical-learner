# 第101轮复算程序｜从成功接线归纳多位整数规则

[第 97 至 115 轮目录](../../README.md)　·　[本轮报告](../../notes/101.md)　·　[round101.js](round101.js)

在本文件所在目录执行 `node round101.js`。下文保留原复算说明和完整代码。

本页对应第 101 轮的多值整数元件实验。程序是标准 JavaScript，已在 V8 完整运行。可将下方代码保存为 `round101.js`，用 Node.js 18 或以上版本执行 `node round101.js`。无需网络和第三方依赖。程序末行应为 `PASS R101`。

## 模块与信息边界

| 入口 | 工作内容 |
| --- | --- |
| `newLearner` | 从成功配置计算相邻差、计数及两个端口的取值掩码，再用一位验收信号校准新任务 |
| `train`、`rowSearch` | 四轮交叉留出及直接试做、上次优先、历史频次优先等对照 |
| `truth`、`sensor` | 环境提供的判分器，学习器只能调用返回是或否的接口 |
| `arithmetic` | 对全部五位字逐门核验与非门加、减、相等电路 |
| `oracle` | 给足 16 个目标名称和完整表时，递归求最少平均和最少最坏试探数。仅作外部对照 |
| `exhaustive`、`orbit` | 检查所有短链状态、注入位置、较长轨迹的周期与触发次数 |
| `episode` | 同预算试卷，计入共同训练任务、清零、搜索、归纳、写表和提交 |

参数 `b`、`l`、`j` 分别是评测者使用的触发量、触发后留量、邻位方向。`j=1` 向高位，`j=2` 向低位。它们只出现在任务生成和事后核验中。`one` 是预设一处偏离点的早期对照，主实验用 `auto`。门计数不包含外部出题、评分、复核和程序打印，额外等待按试做次数计费。

## 完整程序

```javascript
// 第101轮。标准 JavaScript，不用第三方库。执行 node round101.js。
// 控制器可见的地址为 0..7，端口寄存器为 0..31。环境函数只在验收和审计时使用。
"use strict";
const seq=n=>Array.from({length:n},(_,i)=>i), A=seq(8), V=seq(32);
function check(x,msg="failed assertion"){if(!x)throw Error(msg);}
const sum=a=>a.reduce((x,y)=>x+y,0),avg=a=>sum(a)/a.length;
const stats=a=>[Math.min(...a),avg(a),Math.max(...a)];
const same=(a,b)=>a.length===b.length&&a.every((v,i)=>b[i]===v);
function meter(){return {N:0,ctrl:0,copy:0,Q:0,out:0};}
const add=(a,b)=>Object.fromEntries(Object.keys(a).map(k=>[k,a[k]+b[k]]));
const scaled=(a,n)=>Object.fromEntries(Object.keys(a).map(k=>[k,a[k]*n]));
// 一次 N 两拍两份。试做基价8拍20份。w为额外等待，每拍一份。
// 起末清空152个标量，开停两拍。每期只加一次610。测试只比增量时令 fresh=false。
const totals=(m,w=0,fresh=false)=>{
  const c=2*m.N+m.ctrl+m.copy+m.out+(fresh?610:0);
  return [c+(8+w)*m.Q,c+(20+w)*m.Q];
};
const choose=(m,signal)=>{m.ctrl++;return !!signal;};
const copy=(m,n,v)=>{m.copy+=n;return v;};
function eq(m,a,b,k=5){
  // 每位四次N做 XOR、一次N求反、各位以两次N做一次 AND。
  m.N+=5*k+2*(k-1);return a===b;
}
function plus(m,a,b){m.N+=45;return (a+b)&31;}
function sub(m,a,b){m.N+=50;return (a-b)&31;}
function putMask(m,r,x,n){
  for(let j=0;j<r.length;j++){
    const hit=eq(m,x,j,n);m.N+=3;r[j]=+(r[j]||hit);
  }
}
function probe(m,trial,x,y){m.Q++;return trial(x,y);}
function commit(m,row){
  check(row.length===8&&row.every(v=>Number.isInteger(v)&&v>=0&&v<32));
  m.copy+=40; m.out+=8; // 每行5个写位和一次交付，学习期为交付给下一阶段
  return row;
}
function rowSearch(m,trial,prior){
  const out=[];
  for(const x of A){
    for(const y of prior[x])if(probe(m,trial,x,y)){out.push(y);break;}
  }
  return commit(m,out);
}
const cold=A.map(()=>V);
function last(table){
  // 一次试上张表的同一行。若失败，再走完整固定顺序，允许重复。
  return A.map(x=>[table[x],...V]);
}
function byFrequency(training){
  // 强对照。免费赠送排序及所有统计记忆，相同频次按端口编号。
  return A.map(x=>{
    const weight=V.map(v=>sum(training.map(t=>+(t[x]===v))));
    return V.slice().sort((i,j)=>weight[j]-weight[i]||i-j);
  });
}
// 通用结构归纳器。只有相邻差、相等检测、两组物理引脚的取值掩码。
// 没有分支读取环境参数、数位权重、任务编号、下一张表或目标函数名。

// 归纳器有两种训练模式。auto从数据计数，one是已知只有一个偏离点的对照。
// 共同步长用5位整数差确定。七个相等标志由四个全加器精确计数。
function newLearner(mode="auto"){
 const base=[],low=seq(8).fill(0),high=seq(4).fill(0),enabled=[];
 let delta,started=false,support;
 function scan(m,row){
   const matches=[];
   for(let i=1;i<8;i++)matches.push(+eq(m,sub(m,row[i],row[i-1]),delta));
   m.N+=4*9;
   return [matches,sum(matches)];
 }
 function mark(m,u){
   putMask(m,low,u&7,3);putMask(m,high,u>>3,2);
 }
 function learn(m,row){
   if(mode==="one"){
     if(!started){
       base[0]=copy(m,5,row[0]);
       const a=sub(m,row[1],row[0]),b=sub(m,row[2],row[1]);
       delta=copy(m,5,choose(m,eq(m,a,b))?a:sub(m,row[3],row[2]));
       started=true;support=6;
     }else if(!choose(m,eq(m,row[0],base[0])))throw Error("no common origin");
     let found=copy(m,1,0);
     for(let i=1;i<8;i++){
       const dv=sub(m,row[i],row[i-1]);
       if(!choose(m,eq(m,dv,delta))){
         if(choose(m,found))throw Error("more than one deviation");
         found=copy(m,1,1);mark(m,row[i]);
       }
     }
     if(!choose(m,found))throw Error("no deviation");
     return;
   }
   let matches,count;
   if(!started){
     base[0]=copy(m,5,row[0]);
     for(let j=1;j<8;j++){
       delta=sub(m,row[j],row[j-1]);
       [matches,count]=scan(m,row);
       if(choose(m,count>>2))break;
     }
     if(count<4)return false;
     support=copy(m,3,count);started=true;
   }else{
     if(!choose(m,eq(m,row[0],base[0])))return false;
     [matches,count]=scan(m,row);
     if(!choose(m,eq(m,count,support,3)))return false;
   }
   for(let j=0;j<7;j++)if(!choose(m,matches[j]))mark(m,row[j+1]);
   return true;
 }
 function freeze(m){
   // 不满足已实现的快速校准条件时，用完整表。其他分段形状仍可存为例外列表。
   if(mode==="auto"){
     if(choose(m,eq(m,support,7,3)))return {form:"affine",delta};
     if(!choose(m,eq(m,support,6,3)))return {form:"literal",delta,support};
   }
   for(let i=1;i<8;i++)base[i]=plus(m,base[i-1],delta);
   for(const v of V){m.N+=2;enabled.push(low[v&7]&high[v>>3]);}
   return {form:"one change",support,base:base.slice(),delta,enabled:V.filter(j=>enabled[j])};
 }
 function predict(m,trial){
   // 若一张表与基线相等的行构成前缀，可由成功/失败二分定位首个变化。
   let l=1,h=8;const seen=new Set();
   while(l<h){
     const j=(l+h)>>1;seen.add(j);
     if(probe(m,trial,j,base[j]))l=j+1;else h=j;
   }
   const cut=l;let restart=-1;
   if(cut<8){
     for(const v of V){
       if(choose(m,enabled[v])&&probe(m,trial,cut,v)){restart=v;break;}
     }
     if(restart===-1)return {rejected:true,cut,seen:[...seen]};
   }
   const row=base.slice(0,cut);
   if(cut<8)row.push(restart);
   while(row.length<8)row.push(plus(m,row.at(-1),delta));
   return {rejected:false,cut,restart,seen:[...seen],row:commit(m,row)};
 }
 return {learn,freeze,predict};
}
// 为加减和相等计费的微电路另行逐门交叉验证。
function arithmetic(){
 for(const a of V)for(const b of V)for(const op of ["plus","sub","eq"]){
   let cost=0,r=0,c=+(op==="sub"),equal=1;
   function n(x,y){cost++;return 1-(x&y);}
   function xor(x,y){let p=n(x,y);return [n(n(x,p),n(y,p)),p];}
   for(let j=0;j<5;j++){
     const x=a>>j&1,v=b>>j&1,y=op==="sub"?n(v,v):v;
     const [p,b1]=xor(x,y);
     if(op==="eq"){
       const e=n(p,p);
       if(j){const u=n(equal,e);equal=n(u,u);}else equal=e;
     }else{
       const [s,b2]=xor(p,c);r|=s<<j;c=n(b1,b2);
     }
   }
   check(op==="eq"?(!!equal===(a===b)&&cost===33):
     r===((op==="sub"?a-b:a+b)&31)&&cost===(op==="sub"?50:45));
 }
 console.log("arithmetic PASS");
}
arithmetic();


// 外部环境。l 为触发后本位留量，j=1 向高邻位，2 向低邻位。
// 所有任务都允许相同的0..7注入后总量，观察一次反应；合法运行时不超过b。
const worlds=(bases,pairs)=>bases.flatMap(b=>pairs.map(([l,j])=>({b,l,j})));
const pairs=[[0,1],[1,1],[0,2],[1,2]];
const truth=({b,l,j})=>A.map(x=>x<b?x:(x-b+l+8*j));
function sensor(table){return (x,v)=>table[x]===v;}
const TEST=worlds([2,4,5,7],pairs);
function train(omit,mode='auto'){
 const trainSet=worlds([3,6],pairs.filter((_,k)=>k!==omit));
 const training=[],m=meter(),extra=meter(),learner=newLearner(mode);
 for(const item of trainSet){
    const row=rowSearch(m,sensor(truth(item)),cold);
    training.push(row);check(learner.learn(extra,row)!==false);
 }
 const info=learner.freeze(extra);
 const hist=byFrequency(training);
 return {trainSet,training,m,extra,info,hist,learner,lastRow:training.at(-1)};
}
const rows=[],heads=[];
for(const omit of seq(4)){
 const data=train(omit);const {learner,info,m,extra,hist,lastRow}=data;
 heads.push(data);
 console.log("train",omit,m,extra,info);
 check(same(info.base,A)&&info.delta===1&&same(info.enabled,[8,9,16,17]));
 for(const item of TEST){
   const hidden=truth(item);
   const out={omit,item};const read=sensor(hidden);
   for(const [tag,pri] of [["cold",cold],["recent",last(lastRow)],["freq",hist]]){
     const a=meter();check(same(rowSearch(a,read,pri),hidden));out[tag]=a;
   }
   // 即使预先赠送“相邻字加一”的规则，仍须确认每一行。失败时按固定顺序。
   const adj=meter(),values=[];
   for(const x of A){
     if(x)adj.N+=20;
     const u=x?(values.at(-1)+1)&31:0;
     for(const v of [u,...V])if(probe(adj,read,x,v)){values.push(v);break;}
   }
   check(same(commit(adj,values),hidden));out.adj=adj;
   const h=meter();const y=learner.predict(h,read);
   check(!y.rejected && y.cut===item.b && same(y.row,hidden));
   check(y.seen.length===3&&new Set(y.seen).size===3&&h.Q<=7&&h.Q>=4);
   check(y.seen.includes(y.cut)&&y.restart===(item.l+8*item.j));
   out.ind=h;
   out.newPair=pairs[omit][0]===item.l&&pairs[omit][1]===item.j;
   out.pred=y;
   rows.push(out);
 }
}
const tags=["cold","recent","freq","adj","ind"];
const meanMeter=m=>scaled(m.reduce(add,meter()),1/m.length);
const avgTrain=meanMeter(heads.map(d=>d.m)),init=meanMeter(heads.map(d=>d.extra));
const measures={};
for(const tag of tags){
 const M=rows.map(v=>v[tag]);measures[tag]=meanMeter(M);
 console.log("probes",tag,stats(M.map(a=>a.Q)),measures[tag],
             "test T W",totals(measures[tag]));
}
console.log("average acquisition, additional induction, extra T/W",avgTrain,init,totals(init));
console.log("held combination",rows.filter(y=>y.newPair).length);
const batch=(tag,n,w,includeCommon=true)=>totals(add(includeCommon?avgTrain:meter(),
  add(tag==="ind"?init:meter(),scaled(measures[tag],n))),w,includeCommon);
for(const w of [0,2,8,32,128]){
 for(const n of [16,64])console.log("wait, tasks, all-in T/W",w,n,tags.map(k=>batch(k,n,w)));
 const barriers=tags.slice(0,-1).map(k=>[0,1].map(j=>{
   const gain=totals(measures[k],w)[j]-totals(measures.ind,w)[j];
   return gain>0?Math.floor(totals(init)[j]/gain)+1:null;
 }));
 console.log("wait, first strict T/W savings against row methods",w,barriers);
}
for(const n of [16,64]){
 const w0=tags.slice(0,-1).map(k=>{
   for(let w=0;w<=500;w++){
     const u=batch("ind",n,w),v=batch(k,n,w);if(u[0]<v[0]&&u[1]<v[1])return w;
   }
 });
 console.log("first integer waiting for both",n,w0);
}

console.log("one preconditioned",totals(train(0,"one").extra));


// 仅供外部对照。赠送完整待测候选清单，递归计算整表无误时最小平均/最坏试做数。
// 不向归纳器暴露清单，也不把这个决策树的离线设计费用计入学习器。
function oracle(table){
 const L=table.length;
 const masks=[...new Set(A.flatMap(x=>V.map(v=>sum(table.map((a,i)=>+(a[x]===v)<<i)))))].filter(Boolean);
 const memo=new Map();
 function tree(S){
   if((S&(S-1))===0)return [0,0];
   if(memo.has(S))return memo.get(S);
   let n=0;for(let k=S;k;k&=k-1)n++;
   let total=Infinity,worst=Infinity;
   for(const mask of masks){
     const l=S&mask,h=S^l;if(!l||!h)continue;
     const p=tree(l),q=tree(h);total=Math.min(total,n+p[0]+q[0]);
     worst=Math.min(worst,1+Math.max(p[1],q[1]));
   }
   memo.set(S,[total,worst]);return [total,worst];
 }
 const [t,w]=tree((1<<L)-1);return [t/L,w,memo.size];
}
console.log("oracle with all 16 candidates",oracle(TEST.map(truth)));


// 外部稽核。先还原物理端子，再对全部合法数字及任意单点注入检查局部预测向整机传播。
// 数字编号 i 从低到高。只有外部实验台使用 b 的幂来显示结果。
function interpret(p){
 const z=p.restart>>3;
 check(z===1||z===2);
 return {b:p.cut,l:p.restart&7,j:z,dir:z===1?1:-1};
}
function applyRow(row,dig,i){
 let count=0;
 while(i>=0&&i<dig.length){
   const v=row[dig[i]+1];dig[i]=v&7;count++;
   const port=v>>3;if(!port)break;
   check((port===1||port===2)&&count<=dig.length);i+=port===1?1:-1;
 }
 return count;
}
function digits(k,b,w){return seq(w).map(i=>Math.floor(k/b**i)%b);}
function number(a,b){let k=0;for(let i=a.length-1;i>=0;i--)k=k*b+a[i];return k;}
function exhaustive(item,p,w){
 const {b,l,j}=item,dir=j===1?1:-1;
 let checks=0,activations=0;
 for(let k=0;k<b**w;k++){
   const a=digits(k,b,w);
   for(let h=0;h<w;h++){
     const v=a.slice(),u=a.slice();let n=0;
     for(let i=h;i>=0&&i<w;i+=dir){
       n++;if(++u[i]<b)break;u[i]=l;
     }
     const found=applyRow(p.row,v,h);
     check(same(v,u)&&n===found);
     checks++;activations+=found;
   }
 }
 return [checks,activations];
}
function orbit(p,w){
 const {b,l,dir}=interpret(p),c=b-l;
 const T=l*sum(seq(w).map(i=>c**i)),P=c**w;
 const seen=new Int32Array(b**w).fill(-1),v=seq(w).fill(0);
 let n=0,used=0;
 for(;;){
   const u=number(v,b);
   if(seen[u]>=0){check(seen[u]===T&&n-seen[u]===P);break;}
   if(l===0){
     const numeric=dir===1?u:number(v.slice().reverse(),b);check(numeric===n);
   }
   seen[u]=n;used+=applyRow(p.row,v,dir===1?0:w-1);n++;
 }
 let pred=0,q=n;
 for(let i=0;i<w;i++){pred+=q;q=Math.max(0,Math.floor((q-l)/c));}
 check(pred===used);return [T,P,used];
}
let allSteps=0,allCells=0;
for(const {item,pred} of rows){
 const m=interpret(pred);
 check(item.b===m.b&&item.l===m.l&&item.j===m.j);
 for(let w=1;w<=5;w++){
   const [s,e]=exhaustive(item,pred,w);allSteps+=s;allCells+=e;
 }
}
console.log("complete visits, counts with folds, unit pulses",allSteps,allCells);
const cycles=rows.slice(0,16).map(t=>[...Object.values(t.item),...orbit(t.pred,6)]);
console.log("w=6: b,l,j,T,P,activations",cycles);
// 盲区：不在训练中的写回状态，和只改未查一行的世界。
let abstain=0,skipped=0;
for(const d of heads)for(const v of worlds([4,5,7],[[2,1],[2,2]])){
 const p=d.learner.predict(meter(),sensor(truth(v)));
 if(p.rejected)abstain++;
}
for(const x of rows){
 const f=truth(x.item);
 const h=A.find(i=>!x.pred.seen.includes(i)&&i>0);
 f[h]=f[h]^1;
 const a=heads[x.omit].learner.predict(meter(),sensor(f));
 check(same(a.row,x.pred.row)&&same(a.seen,x.pred.seen)&&!same(f,a.row));
 skipped++;
}
console.log("new write field: rejected; modified unseen row: undetected",abstain,skipped);
check(skipped===64&&abstain===24);
// 独立生成非进位类型的反例，检查模板不强制套用。
for(const change of [[],[3],[3,5]]){
 const ll=newLearner(),a=A.map(i=>i+4*sum(change.map(j=>+(i>=j))));
 const z=meter();check(ll.learn(z,a));console.log("generic shape",change,ll.freeze(z).form);
}


// 相同承诺：六张训练表也必须正确交付。每折独立清空一次，冻结后测试16张。
function episode(tag,omit,wait,hardT=Infinity,hardW=Infinity){
 const d=heads[omit];
 let consumed=tag==="ind"?add(d.m,d.extra):d.m;
 let done=0;
 for(const y of rows.filter(y=>y.omit===omit)){
   const nxt=add(consumed,y[tag]),[t,w]=totals(nxt,wait,true);
   if(t>hardT||w>hardW)break;
   consumed=nxt;done++;
 }
 const [t,w]=totals(consumed,wait,true);
 return {done,t,w};
}
for(const wait of [0,35,36,64]){
 const full=tags.map(tag=>seq(4).map(i=>episode(tag,i,wait)));
 console.log("all 22: wait, min/mean/max T and W across folds",wait,
    full.map(a=>[stats(a.map(y=>y.t)),stats(a.map(y=>y.w))]));
}

for(const [wait,capT,capW] of [[0,18000,32000],[64,55000,61000]]){
 console.log("deadlines",wait,capT,capW,tags.map(tag=>seq(4).map(i=>{
 const v=episode(tag,i,wait,capT,capW);check(v.t<=capT&&v.w<=capW);return v.done;
 })));
}


// 取消写回端与连线端的独立组合，仅尝试训练中完整成功的重启字；不准回退时会拒答。
let seenOnly=0,combo=0;
const sixExamples=[];
for(const y of rows){
 const h=heads[y.omit];
 const known=new Set();
 for(const t of h.training)for(let i=1;i<t.length;i++)
    if(((t[i]-t[i-1])&31)!==h.info.delta)known.add(t[i]);
 const member=known.has(y.pred.restart);seenOnly+=+member;combo+=+(!member&&same(y.pred.row,truth(y.item)));
 check(member!==y.newPair);
 if(y.newPair&&y.item.b===2)sixExamples.push([y.item,y.pred.seen,y.pred.row,y.ind.Q]);
}
console.log("whole repeated codes vs new combinations",seenOnly,combo,sixExamples);
check(seenOnly===48&&combo===16&&rows.length===64);
check(measures.ind.Q===5.5&&init.N===5845&&totals(init)[0]===11753);
check(tags.every((k,i)=>batch(k,16,0).join()===[
 "13454,31136","12652,29131","11494,26236","12078,20976","21119,26945"][i]));
// 反接线与普通加法对照；局部观测不能固定外部给各位置赋予什么位权。
const demo=rows.slice(0,4).map(t=>{
 const v=seq(3).fill(0),p=t.pred,q=interpret(p),s=[];
 for(let j=0;j<9;j++){s.push(number(v,2));applyRow(p.row,v,q.dir===1?0:2);}
 return [q.l,q.dir,s];
});
console.log("binary demo w=3",demo);
check(same(demo[2][2],[0,4,2,6,1,5,3,7,0]));
console.log("PASS R101");
```

## 校验结果

| 检验 | 应有输出 |
| --- | --- |
| 归纳阶段 | 5,845 次与非门，另有 55 次控制、8 位复制，共 11,753 拍 |
| 平均试做 | 直接 67.25，上次优先 60.984375，历史频次 51.9375，相邻加一 21.5，规则归纳 5.5 |
| 完整重启码与新组合 | 48、16，共 64 次留出测试 |
| 全状态单步检查 | 1,919,328 次，含四轮重复 |
| 完整候选清单先知 | 平均最少 4.25 次，最坏最少 5 次 |
| 反例 | 新留量 24 次拒答，改动未观察行 64 次未检出 |

程序中的 64 张规模投影用等频重复且不跨任务缓存的假设。实际独立留出任务每轮只有 16 张。研究报告中的主要成本对照均按真实的 16 张计。
