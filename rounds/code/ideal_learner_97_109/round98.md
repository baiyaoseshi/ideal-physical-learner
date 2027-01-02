# 第98轮复算程序｜算子物理成本、记忆与动态选路

[第 97 至 115 轮目录](../../README.md)　·　[本轮报告](../../notes/98.md)　·　[round98.js](round98.js)

在本文件所在目录执行 `node round98.js`。下文保留原复算说明和完整代码。

本页复算第 98 轮的逻辑下界、算子内部成本、动态试做、同构单脑基线、反馈消融与最小算子面积。程序使用标准 JavaScript，完整版本已在 V8 执行。复制代码到 `round98.js`，可用 Node.js 18 或更新版本运行 `node round98.js`。无需联网和第三方依赖。

## 复核入口

| 代码 | 检验内容 |
| --- | --- |
| `closure`、`both` | 从与非门合成全部 16 个二输入门，核对最小面积与深度可同时达到 |
| `steps` | 按可覆盖工作位穷举短程序。输出 Infinity 表示在给定深度内没找到 |
| `test`、`survey` | 估计相位与规则，比较到位脉冲，模拟抑制门和异或门的 10,080 种配置 |
| `upper`、`homogeneous` | 分别计算全知单脑的放宽上界与可运行的与非单脑 |
| `ablate` | 去掉规则、成败或耗时信号，另对右侧能价施压 |
| `mix`、`portfolio` | 允许跨芯片逐门混用。枚举两槽面积与门型，放宽控制开销 |
| `five` | 验证与非加异或的五门构造及另 10,080 个配置 |
| `paired` 输出 | 同一初相和时序下七门构造与可执行同构单脑逐项比较 |

输出中 D、X、N、I 分别编号 4、6、7、11。`g=0` 表示规则固定，`g=1` 表示每个环境步翻转。每批生产开始前环境走一步或两步。`p` 是异或槽价格倍率。硬上限为 3,730 拍和 5,320 份，程序另跑不限预算的诊断，交付数始终单独统计。

## 代码

```javascript
// 理想物理学习机第98轮。纯 JavaScript。Node.js 18+ 可执行，不联网、不读写文件。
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
// 变体只为候选来源。两个二值输入的可见整数结果分别为 0,1,1,r。
// r=0.5 取 2 倍定点编码。每条输出线分别当候选，不能免费读取第二条。
for(const r of [0,0.5,1,2,3]){
  const m=r===0.5?2:1,values=[0,m,m,r*m];
  const cols=[0,1].map(i=>values.reduce((a,x,j)=>a|(((x>>i)&1)<<j),0));
  ok(cols.every(g=>all.includes(g)));console.log("candidate",r,cols);
}
// 2. 指定工作位数的最短程序。每步可写空位或覆盖旧位，来源次序不受限。
function steps(g,limit,A,M,t,max=6){
  const q=[[[],0]], seen=new Set([""]);
  for(let i=0;i<q.length;i++){
    const [s,k]=q[i];if(k===max)break;
    const V=A.concat(s);
    for(const a of V)for(const b of V){
      const x=gate(g,a,b,M);
      if(x===t)return k+1;
      if(V.includes(x)||k+1>=max)continue;
      for(let j=0;j<Math.min(limit,s.length+1);j++){
        const v=s.slice();v[j]=x;v.sort((a,b)=>a-b);
        const key=v.join();if(!seen.has(key)){seen.add(key);q.push([v,k+1]);}
      }
    }
  }
  return Infinity; // 未在深度上限内命中
}
const B4=[0,65535,0xff00,0xf0f0,0xcccc,0xaaaa];
const B3=[0,255,170,204,240];
const e4=[N,D,I].map(g=>[1,2].map(l=>steps(g,l,B4,65535,0xaa2a)));
ok(e4.flat().join()==="6,4,4,4,5,5");console.log("four inputs N D I",e4);
const e3=[N,D,I,1].map(g=>[1,2,5].map(l=>steps(g,l,B3,255,171,5)));
ok(e3.flat().join()==="Infinity,5,5,5,4,4,3,3,3,3,3,3");
console.log("three inputs, >5 is Infinity, N D I NOR",e3);
for(let a=0;a<2;a++)for(let b=0;b<2;b++)for(let c=0;c<2;c++)for(let d=0;d<2;d++){
 const n=(x,y)=>1-(x&y),s=(x,y)=>x&~y,i=(x,y)=>1-s(x,y);
 const t=d&(a|n(b,c));
 ok(n(1,n(d,n(c,n(1,n(b,n(1,a))))))===t);
 ok(n(n(a,d),n(d,n(b,c)))===t);
 ok(s(d,s(s(c,s(1,b)),a))===t);
 ok(i(i(d,i(i(c,i(b,a)),0)),0)===t);
}
console.log("program checks PASS");


// 3. 同构单脑的放宽上界。免费预知、控制、归零、放弃、无限工作位和全 16 种门任选。
// 四路锁步，每件都要做全表，不跨件共享。两槽同构，仍共用串行发射总线。
function upper(numD,numX,T=3730,W=5320){
  let best=-1,witness,table=[];
  for(const g of all){
    const t=1+dep[g],w=1+K[g],u=dist[g][D],v=dist[g][X];
    let hi=-1;
    for(let a=0;a<=numD;a++){
      const st=a?(2+t*u)*a:0,sw=a?(2+w*u)*a:0;
      if(st>T||sw>W)break;
      const b=Number.isFinite(v)?Math.min(numX,Math.floor((T-st)/(2+t*v)),Math.floor((W-sw)/(2+w*v))):0;
      hi=Math.max(hi,a+b);
      if(a+b>best){best=a+b;witness={g,a,b};}
    }
    table.push(hi);
  }
  return {best,witness,table};
}
const caps=upper(243,243);console.log("balanced single upper",caps);
ok(caps.best===421 && caps.witness.g===7);
const orders=Array.from({length:256},(_,i)=>Array.from({length:8},(_,j)=>(i>>j)&1))
  .filter(s=>s.reduce((a,v)=>a+v,0)===4);
const perms=[[0,1,2],[1,0,2],[2,1,0],[1,2,0],[2,0,1],[0,2,1]];
// f_t 只能取 D 或 X。a0=0 对应 D。g=1 每个环境步交换二者。
// seq 是离线生成的八个观测时刻的奇偶性，在线只读一次到两次步进的间隔奇偶。
// 训练与生产均用四行真值表。控制状态的一个标量按一整字计费。
function test(a0,g,p,seq,perm,opt={}){
  const {B=60,T=3730,W=5320,mode="learn",tax=0}=opt;
  const r=Array(38).fill(0),stop={};
  let t=0,w=0,io=0,ctrl=0,pilot=0,wrong=0,good=0,n=0,cut=false;
  let data=[0,0,0],trans=[0,0,0],epoch=0,phase=a0,log=[];
  let needD=0,needX=0,selected=-1,learned=-1;
  // 先锁定终止、断电归位 38 个 D 及一个端口动作。余量不足时整步不做。
  function pay(dt,dw){
    if(t+dt>T-153||w+dw>W-153)throw stop;
    t+=dt;w+=dw;
  }
  function port(k=1){pay(k,k);io+=k;}
  function d(i,x,y){pay(4,4);ctrl++;r[i]=x&~y&1;}
  function xctrl(i,x,y){
    d(26,x,y);d(27,y,x);d(26,1,r[26]);d(26,r[26],r[27]);d(i,1,r[26]);
  }
  function step(){phase^=g;epoch++;} // 外部环境，不允许控制器读取
  function realX(x,y){return x^y;}
  // u=0,1,2 分别代表 D 原生、D 合成 X、X 原生。试做多留六个到位采样点。
  function job(u,trial){
    port();
    let k=0;
    function tap(done){
      if(trial){port();r[6*u+k]=(mode==="noTime")?1:+done;}
      k++;
    }
    const x=12,y=10; // 各通道执行完全同一程序，位序可整体置换
    function unit(i,a,b,last){pay(4,4);r[i]=a&~b&15;tap(last);}
    if(u===0)unit(36,x,y,true);
    if(u===1){
      unit(36,x,y,false);unit(37,y,x,false);unit(36,15,r[36],false);
      unit(36,r[36],r[37],false);unit(36,15,r[36],true);
    }
    if(u===2)for(let j=1;j<=p;j++){
      pay(4,5+tax);if(j===p)r[36]=realX(x,y);tap(j===p);
    }
    if(trial)while(k<6){pay(4,4);tap(true);}
    port();const pass=+(r[36]===(phase?X:D));
    good+=pass;wrong+=1-pass;n++;
    if(phase)needX++;else needD++;
    if(trial)pilot+=pass;else data[u]++;
    return pass;
  }
  try{
    port();for(let i=0;i<38;i++)d(i,0,0);
    // 两次完整试做。0..17 为时间到位，18..20 为成败，21、22 为状态。
    for(let h=0;h<2;h++){
      if(h){port();step();}
      for(const u of perm){
        port();const s=job(u,true);port();r[18+u]=(mode==="noScore")?1:s;port();
      }
      d(21+h,r[18],r[19]);d(21+h,r[21+h],r[20]);
    }
    xctrl(23,r[21],r[22]);
    if(mode==="noG")r[23]=0; // 消融时断开学习的转移信号，照付原价
    // 比较第二次的六对到位线。24 初值为零，右侧严格更快才置一。
    for(let j=0;j<6;j++){
      d(28,r[12+j],r[6+j]);d(24,1,r[24]);d(24,r[24],r[28]);d(24,1,r[24]);
    }
    d(29,1,r[24]);d(30,1,r[23]);d(31,r[23],r[24]);d(32,r[23],r[29]);
    selected=r[24];learned=r[23];ok(r[30]+r[31]+r[32]===1);
    for(const parity of seq){
      // 这一段是环境时序。总计两拍，短间隔另付一拍空等。只给控制器 e。
      const count=((epoch&1)===parity)?2:1;
      port(2);for(let j=0;j<count;j++)step();port();r[33]=count&1;
      port();
      if(r[31]){xctrl(22,r[22],r[33]);trans[1]++;}
      else if(r[32]){pay(4*p,(5+tax)*p);r[22]=realX(r[22],r[33]);trans[2]++;}
      else trans[0]++;
      port();
      d(34,r[29],r[22]);d(35,r[24],r[22]);
      const lines=[r[22],r[34],r[35]];ok(lines.reduce((a,b)=>a+b,0)===1);
      const path=lines.indexOf(1); // 电路只闭合唯一有效线，索引仅为仿真
      if(mode==="learn")ok((path===0)===(phase===0));
      log.push([count,r[22],phase,path]);port();
      for(let j=0;j<B;j++)job(path,false);
      port();
    }
  }catch(e){if(e!==stop)throw e;cut=true;}
  t+=153;w+=153;ctrl+=38;io++;
  for(let i=0;i<38;i++)r[i]=0&~0;
  ok(r.every(v=>v===0)&&t<=T&&w<=W&&good+wrong===n);
  return {t,w,ctrl,io,selected,learned,good,wrong,n,pilot,cut,data,trans,needD,needX,log};
}


// 4. 每个成功必须已退出。对照只替换送入机器的反馈，实际验收不改。
const list=[0,1],sum=a=>a.reduce((s,x)=>s+x,0);
function range(a){return [Math.min(...a),Math.max(...a),sum(a)/a.length];}
function survey(){
  let count=0;ok(orders.length===70);
  for(const g of list)for(let p=1;p<=6;p++){
    const samples=[[],[]];let cut=0;
    for(const a of list)for(const seq of orders)for(const perm of perms){
      const z=test(a,g,p,seq,perm);count++;samples[a].push(z.good);cut+=+z.cut;
      const f=test(a,g,p,seq,perm,{T:Infinity,W:Infinity});
      const nx=g?240:480*a,nd=480-nx,tau=4*Math.min(5,p),cost=Math.min(20,5*p);
      ok(f.t===785+8*g*tau+6*nd+(2+tau)*nx);
      ok(f.w===785+2*p+8*g*cost+6*nd+(2+cost)*nx);
      ok(f.good===480+(g?3:2+a*2)&&f.pilot===f.good-480);
      ok(f.learned===g && f.selected===+(p<5));
      ok(f.trans[g?(p<5?2:1):0]===8 && f.data[0]===nd && f.data[p<5?2:1]===nx);
      ok(z.good===z.pilot+sum(z.data)&&z.wrong===6-z.pilot);
      if(p===1)ok(!z.cut && z.t===f.t&&z.w===f.w);
    }
    console.log("g,p,range for each initial state,cut",g,p,samples.map(range),cut);
  }
  ok(count===10080);console.log("checked configurations",count);
}
survey();
function ablate(){
  for(const mode of ["learn","noG","noScore","noTime"]){
    const tot=[];
    for(const a of list)for(const seq of orders)for(const perm of perms){
      const z=test(a,1,1,seq,perm,{mode});tot.push(z.good);
    }
    console.log("balanced p=1, ablation",mode,range(tot));
  }
  for(const tax of [0,5,6,10,15,16]){
    const tot=[];
    for(const a of list)for(const seq of orders)
      tot.push(test(a,1,1,seq,perms[0],{tax}).good);
    console.log("extra energy per X pulse, min max mean",tax,range(tot));
  }
}
ablate();


// 5. 可运行的同构机，只能发射 NAND。用两个相位各自的试做成败表示动态规律。
// 即使某批没完成，初次与末次清零都收费。最后一拍保留，和异构机一致。
function homogeneous(a0,g,seq,T=3730,W=5320){
  const r=Array(38).fill(0),stop={};let t=0,phase=a0,epoch=0,good=0,bad=0,cut=false;
  function pay(n){if(t+n>Math.min(T,W)-77)throw stop;t+=n;}
  function n(i,x,y){pay(2);r[i]=~(x&y)&15;}
  function testOne(isD){
    pay(1);const x=12,y=10;
    if(isD){
      n(10,y,y);n(10,x,r[10]);n(10,r[10],r[10]);
    }else{
      n(10,x,y);n(11,x,r[10]);n(10,y,r[10]);n(10,r[11],r[10]);
    }
    pay(1);const pass=r[10]===(phase?X:D);good+=+pass;bad+=+!pass;return pass?15:0;
  }
  try{
    pay(1);for(let i=0;i<38;i++)n(i,15,15);
    for(let h=0;h<2;h++){
      if(h){pay(1);epoch++;phase^=g;}
      for(let j=0;j<3;j++){
        pay(1);const verdict=testOne(true);pay(1);r[h]=verdict;pay(1);
      }
    }
    for(let b=0;b<8;b++){
      const gap=((epoch&1)===seq[b])?2:1;
      pay(2);epoch+=gap;if(gap===1)phase^=g;
      pay(1);const e=gap===1?15:0, last=b===0?15:r[2];
      n(3,e,last);n(4,e,r[3]);n(5,last,r[3]);n(2,r[4],r[5]);
      n(3,r[2],r[2]);n(4,r[0],r[3]);n(5,r[1],r[2]);n(6,r[4],r[5]);n(7,r[6],r[6]);
      ok(r[6]+r[7]===15 && !!r[6]===!phase);
      pay(1);for(let k=0;k<60;k++)testOne(r[6]);pay(1);
    }
  }catch(e){if(e!==stop)throw e;cut=true;}
  t+=77;for(let i=0;i<38;i++)r[i]=~(15&15)&15;
  ok(r.every(x=>x===0)&&t<=T&&t<=W);
  return {t,w:t,good,bad,cut};
}
for(const g of list){
  const z=[[],[]],un=[];
  for(const a of list)for(const seq of orders){
    const h=homogeneous(a,g,seq);z[a].push(h.good);
    const inf=homogeneous(a,g,seq,Infinity,Infinity);un.push(inf.t);
    ok(inf.t===405+(g?4320:480*(a?10:8)));
    ok(inf.good===480+(g?3:a?0:6));
  }
  console.log("NAND baseline g, initial state ranges, uncapped time",g,z.map(range),range(un));
}
// 6. 给总能耗单独设上限。时间完全免费，相同指令的单位能耗不变。
const energy=upper(243,243,Infinity,3947);
ok(energy.best===443&&energy.table.every(Number.isFinite));
console.log("energy alone",energy);
const allB=[];
for(let b=1;b<=60;b++){
  const t=817+48*b,w=827+52*b;
  const limit=upper(4*b+3,4*b+3,t,w);
  if(limit.best<8*b+3)allB.push(b);
}
ok(allB[0]===34&&allB.length===27);
console.log("first certified B when fast budgets resize",allB[0]);
// 两世界的相对顺序相同、转移规则不同。四种 (a0,g) 对未来奇/偶相位的两项行动。
// 穷举试做后只保留一个比特的所有编码和解码方案。
let top=0,topBlock=0;
for(let enc=0;enc<16;enc++)for(let dec=0;dec<16;dec++){
 let correct=0,blocks=0;
 for(let world=0;world<4;world++){
   const a=world>>1,g=world&1,s=(enc>>world)&1;
   const pair=list.map(j=>((dec>>(2*s+j))&1)===(a^(g&j)));
   correct+=pair.filter(Boolean).length;blocks+=+pair.every(Boolean);
 }
 top=Math.max(top,correct);topBlock=Math.max(topBlock,blocks);
}
ok(top===6&&topBlock===2);console.log("one bit, correct of 8, complete pairs of 4",top,topBlock);
// 固定耗费的验证。所有 24 通道排列的 4 个输出都必须正确。
const permute=a=>a.length?a.flatMap(x=>permute(a.filter(y=>y!==x)).map(v=>[x,...v])):[[]];
for(const row of permute([0,1,2,3])){
 const pack=f=>sum(row.map((v,i)=>f(v)<<i)),x=pack(v=>v>>1),y=pack(v=>v&1);
 const d=(a,b)=>gate(D,a,b),n=(a,b)=>gate(N,a,b);
 const u=d(x,y),v=d(y,x),w=n(x,y);
 ok(u===pack(k=>+(k===2)));ok(d(15,d(d(15,u),v))===(x^y));
 ok(n(n(x,n(y,y)),n(x,n(y,y)))===u);
 ok(n(n(x,w),n(y,w))===(x^y));
}
console.log("24 lane permutations PASS");


// 允许把所有单独完备的门装到同一台机器上，容许逐门混用、免费换路。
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
 return [best[D],best[X]];
}
const universal=all.filter(g=>dist[g].every(Number.isFinite));
console.log("all universal operators",universal,mix(universal,dep),mix(universal,K));

ok(universal.join()==="1,2,4,7,11,13");
ok(mix(universal,dep).join()==="4,8"&&mix(universal,K).join()==="4,8");


// 逐对限定两槽面积。即使全知、无限工作位、跨槽混用免费，只按每件最少时间。
// 成本搜到 10，超过则按 11 乐观估计。精确最优值未必等于这个上界。
function portfolio(area,exclude){
 let hi=-1,pairs=[],n=0;
 for(const i of all)for(const j of all){
  if(i>j||K[i]+K[j]>area||exclude(i)||exclude(j))continue;
  const [d,x]=mix([i,j],dep).map(v=>Math.min(v,11)+2);
  const cheap=Math.min(d,x),dear=Math.max(d,x);
  const first=Math.min(243,Math.floor(3730/cheap));
  const q=first+Math.min(243,Math.floor((3730-cheap*first)/dear));
  n++;
  if(q>hi){hi=q;pairs=[];}
  if(q===hi)pairs.push([i,j,d,x]);
 }
 return [n,hi,pairs];
}
for(const [s,ex] of [[7,g=>g===X],[8,g=>g===X],[7,g=>false],[6,g=>false],[5,g=>false]])
 console.log("two slots",s,ex(X),portfolio(s,ex));

const tiny=portfolio(4,()=>false),mini=portfolio(5,()=>false),without=portfolio(10,g=>g===6);
ok(tiny[0]===84&&tiny[1]===470&&without[0]===120&&without[1]===470);
ok(mini[1]===486 && JSON.stringify(mini[2])==="[[6,7,8,6]]");
console.log("at most 4, at most 5, without X",tiny,mini,without);


// 7. 五个底门的构造。D 用 N 三步合成，X 用 N 四步或原生。
// 试做后接入一套固定程序板，Q 和非 Q 驱动两个互斥触点，付接、断各一次。
// 每套板内只按已算出的 G 和当前规则 H 接通动作，两套完整线路均占程序位置。
function five(a0,g,p,seq,perm,opt={}){
 const {T=3730,W=5320}=opt,r=Array(38).fill(0),stop={};
 let t=0,w=0,phase=a0,epoch=0,bad=0,good=0,cut=false,bank=false;
 function pay(dt,dw=dt){if(t+dt>T-77-Number(bank)||w+dw>W-77-Number(bank))throw stop;t+=dt;w+=dw;}
 function n(i,x,y){pay(2);r[i]=~(x&y)&15;}
 function xorN(i,x,y,sample=false){
   n(10,x,y);n(11,x,r[10]);
   if(sample){pay(1);r[2]=0;} // 已用四服务拍，尚未完成
   n(10,y,r[10]);n(i,r[11],r[10]);
 }
 function xorR(i,x,y,sample=false){
   for(let j=1;j<=p;j++){
     pay(4,5);if(j===p)r[i]=x^y;
     if(j===1&&sample){pay(1);r[3]=j===p?15:0;}
   }
 }
 function work(u,sample=false){
   pay(1);
   if(u===0){n(10,10,10);n(10,12,r[10]);n(12,r[10],r[10]);}
   if(u===1)xorN(12,12,10,sample);
   if(u===2)xorR(12,12,10,sample);
   pay(1);const pass=r[12]===(phase?X:D);bad+=+!pass;good+=+pass;
   return pass?15:0;
 }
 try{
   pay(1);for(let i=0;i<38;i++)n(i,15,15);
   for(let h=0;h<2;h++){
     if(h){pay(1);epoch++;phase^=g;}
     for(const u of perm){
       pay(1);const s=work(u,h===1);pay(1);r[u===0?h:12+u]=s;pay(1);
     }
   }
   xorN(4,r[0],r[1]);n(5,r[4],r[4]); // g 及非 g
   n(6,r[2],r[2]);n(7,r[3],r[6]);n(8,r[7],r[7]); // 非 Q, Q
   ok(r[4]+r[5]===15&&r[7]+r[8]===15&&!!r[4]===!!g&&!!r[8]===(p===1));
   pay(1);bank=true;
   const action=r[8]?2:1,transition=r[8]?xorR:xorN;
   for(const parity of seq){
     const gap=((epoch&1)===parity)?2:1;
     pay(2);epoch+=gap;if(gap===1)phase^=g;
     pay(1);const e=gap===1?15:0;
     pay(1);if(r[4])transition(1,r[1],e);pay(1);
     n(9,r[1],r[1]);ok(r[1]+r[9]===15&&!!r[1]===!phase);
     pay(1);const u=r[1]?0:action;
     for(let k=0;k<60;k++)work(u);pay(1);
   }
 }catch(e){if(e!==stop)throw e;cut=true;}
 t+=77+Number(bank);w+=77+Number(bank);
 for(let i=0;i<38;i++)r[i]=~(15&15)&15;
 ok(t<=T&&w<=W&&r.every(v=>v===0));
 return {t,w,good,bad,cut};
}
for(const g of list)for(const p of [1,2,3,4,5,6]){
 const vals=[[],[]];let one;
 for(const a of list)for(const seq of orders)for(const perm of perms){
   const m=five(a,g,p,seq,perm);vals[a].push(m.good);one=m;
   if(g===1&&p===1)ok(!m.cut&&m.good===483&&m.t===3705&&m.w===3955);
 }
 console.log("five g,p,ranges,one example",g,p,vals.map(range),one);
}


// 匹配同一个环境序列逐一比较，避免只看两组范围。
for(let p=1;p<=6;p++){
  const margin=[];
  for(const a of list)for(const s of orders){
    const z=test(a,1,p,s,perms[0]),v=homogeneous(a,1,s);
    margin.push(z.good-v.good);
    if(p===1)ok(z.t===3697&&z.w===3947&&z.ctrl===129&&z.io===1085&&z.good===483);
  }
  console.log("paired p, margin, wins/ties/losses",p,range(margin),
   [1,0,-1].map(s=>margin.filter(x=>Math.sign(x)===s).length));
}
// 同一批长 B=128 在新的物理计价和原硬上限下，不再保证全做完。
const same=[];
for(const a of list)for(const s of orders)same.push(test(a,1,1,s,perms[0],{B:128}).good);
console.log("B=128, new prices, old caps",range(same),upper(515,515).best);
console.log("PASS R98");
```

## 可快速对照的输出

| 检验 | 应得到的结果 |
| --- | --- |
| 两工作位对一工作位 | 四输入任务 N 为 4 对 6 步，D 为 4 对 4 步 |
| 快档动态任务 | 两种异构构造都是 483 件，单脑放宽上界 421 件 |
| 同构单脑实际构造 | 363 至 385 件 |
| 仅保留 3,947 份能量限制 | 同构单脑至多 443 件 |
| 总面积至多 4 的 84 组配置 | 至多 470 件 |
| 排除原生异或的 120 组配置 | 至多 470 件 |
| 运行末行 | `PASS R98` |

代码里的循环用于模拟已经展开的程序板。`phase`、`a0`、`g` 只供环境、验收和外部断言使用。`p` 控制器件何时完成，选路电路只使用真实验收位和到位记录。布尔值、按位取反和索引在仿真器中还承担离线枚举及物理触点的表达，计入控制逻辑的运算均按指定门型执行。
