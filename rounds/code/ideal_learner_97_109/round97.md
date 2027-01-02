# 第97轮复算程序｜单算子芯片与自主分配

[第 97 至 115 轮目录](../../README.md)　·　[本轮报告](../../notes/97.md)　·　[round97.js](round97.js)

在本文件所在目录执行 `node round97.js`。下文保留原复算说明和完整代码。

**复核目的**　重算单一算子的存算下界、学习与分配开销、固定预算下的交付、反馈消融、保底配额，以及多值整数模拟比特的检验。完整程序已在 V8 中执行，无需网络和第三方依赖。

复制下方完整代码为 `round97.js`，用 Node.js 18 或以上版本执行 `node round97.js`。正常运行末行是 `PASS R97`。D、I、X、N 的二值门编号依次为 4、11、6、7。`upper` 计算放宽后的单脑上界，`blind` 模拟三路试做和可选的保底控制，`run` 模拟有额外先验的简化版。`ternary` 逐一检查全部 19,683 张三值算子表。

```javascript
// 第97轮。Node 18+，无依赖。保存为 round97.js，运行 node round97.js。
"use strict";
function check(ok,why){ if(!ok) throw Error(why||"check failed"); }
function sum(row){ return row.reduce((s,x)=>s+x,0); }
function gate(g,x,y){
  return ((g&1)?~(x|y):0) | ((g&2)?~x&y:0)
       | ((g&4)?x&~y:0) | ((g&8)?x&y:0);
}
// 函数按真值表编码，最低位对应全零行。空位用 M+1 代表。
function bfs(n,g,r,inv=false){
  const rows=1<<n, M=(1<<rows)-1, E=M+1, base=E+1;
  const norm=x=>inv?Math.min(x,M^x):x;
  const fresh=new Set([0,norm(M)]);
  for(let i=0;i<n;i++){
    let v=0;
    for(let j=0;j<rows;j++) v|=((j>>i)&1)<<j;
    fresh.add(norm(v));
  }
  const A=Array.from(fresh), best=Array(E).fill(Infinity);
  function note(v,k){best[v]=Math.min(best[v],k);
    if(inv) best[M^v]=best[v];}
  A.forEach(v=>note(v,0));
  const depth=new Int16Array(base*base).fill(-1), q=[];
  function push(a,b,k){
    const id=Math.min(a,b)*base+Math.max(a,b);
    if(depth[id]<0){depth[id]=k; q.push(id);}
  }
  push(E,E,0);
  for(let idx=0;idx<q.length;idx++){
    const id=q[idx],a=Math.floor(id/base),b=id%base,k=depth[id]+1;
    const V=A.slice(); if(a<E)V.push(a); if(b<E)V.push(b);
    const U=inv?V.concat(V.map(v=>M^v)):V;
    for(const x of U)for(const y of U){
      const v=norm(gate(g,x,y)&M);
      if(V.includes(v)) continue;
      note(v,k); push(v,E,k);
      if(r===2){ if(a<E)push(v,a,k); if(b<E)push(v,b,k); }
    }
  }
  return best;
}
// 编码按 (0,0),(0,1),(1,0),(1,1) 顺序从最低位到最高位。
const D=4,I=11,X=6,N=7;
const gates=Array.from({length:16},(_,i)=>i);
const two=gates.map(g=>bfs(2,g,2)), one=gates.map(g=>bfs(2,g,1));
const finite=a=>a.filter(Number.isFinite).length;
const minRow=(a,b)=>a.map((v,i)=>Math.min(v,b[i]));
const universal=gates.filter(g=>finite(two[g])===16);
check(universal.join()==="1,2,4,7,11,13");
const three={};
for(const g of [N,D,I]){
  const u=bfs(3,g,1),v=bfs(3,g,2);
  three[g]={u,v};
  console.log("gate, 2-input total, 3-input total, 3-input 1-reg coverage",g,sum(two[g]),sum(v),finite(u));
  check(sum(bfs(2,g,2,true))===14);
  check(sum(bfs(3,g,2,true))===806);
}
const saved=three[D].u.map((v,i)=>!isFinite(three[N].u[i])&&v<three[N].v[i]?i:-1).filter(i=>i>=0);
check(saved.length===17);
check(three[D].u[16]===2 && three[N].v[16]===6);
check(sum(minRow(three[D].v,three[I].v))===1134);
check([N,D,I].map(g=>sum(three[g].v)).join()==="1323,1207,1207");
check([N,D,I].map(g=>finite(three[g].u)).join()==="52,96,96");
console.log("NAND -> D, 2 to 1 register and fewer gates",saved);
console.log("2-input functions, independent costs",universal.map(g=>[g,two[g]]));
// 重新核对上一轮的低估口径
const ideal=sum(minRow(two[D],two[I]));
check(ideal===22 && sum(two[D])+sum(two[I])+8*ideal===230);
console.log("16 functions, 10 rounds",10*sum(two[D]),230,220);


// 两片实际机器。真值表4行就是4条隔离通道。顺序任意。
// S,Q 的产生在工件端口和一次触点采样处，只有这两项进入学习器。
// bank[0..5] 为两个标签的三选一记忆。全机17个可写字。
// 0..5 记忆，6 S，7 Q，8 c，9 非c，10..12 选线，13..14 临时，15..16 载荷。
// mode 0=D，1=由D合成第二类，2=右芯片原生。每次调用都先读后写。
function run(g,B,h,p,seq,mono=false){
  let io=0, control=0, payload=0, yields=0, bad=0;
  let R=Array(17).fill(0), paths=[0,0,0];
  const left=(a,b)=>a&(~b)&15;
  function ctrl(k,a,b){control++; R[k]=left(a,b);}
  function clean(){for(let k=0;k<17;k++)ctrl(k,0,0);}
  function item(c,m){
    // 数据入口与工件退出（包括交付及产生验收触点）
    io+=2;paths[m]++;
    const a=12,b=10; let pulses=0;
    function d(k,x,y){pulses++;R[k]=left(x,y);}
    if(m===2){
      check(!mono);
      pulses+=p;R[15]=gate(g,a,b)&15;
    }else if(m===0)d(15,a,b);
    else if(g===I){
      d(15,a,b);d(15,15,R[15]);
    }else{
      d(15,a,b);d(16,b,a);d(15,15,R[15]);
      d(15,R[15],R[16]);d(15,15,R[15]);
    }
    payload+=pulses;
    // 隐藏置换仅用于外部验收。程序看不到g所对应的标签。
    const needed=(c^h)?g:D;
    const S=Number(R[15]===needed);
    yields+=S;bad+=1-S;
    return [S,Number(pulses===1)];
  }
  io++;clean();
  for(let c=0;c<2;c++){
    io+=4; // 试用接通、断开、实测首拍完成标志Q、回读验收S
    [R[mono?c:6],R[7]]=item(c,mono?0:2);
    if(!mono){
      ctrl(3*c,1,R[6]);                  // 失败 -> 左原生
      ctrl(3*c+1,R[6],R[7]);             // 成功但慢 -> 左合成
      ctrl(3*c+2,R[6],R[3*c+1]);         // 成功且快 -> 右原生
    }
  }
  for(const c of seq){
    io+=3;R[8]=c; // 读取类别、接通和断开
    ctrl(9,1,R[8]);
    function mux(k,a,b){
      ctrl(13,a,R[8]);ctrl(14,b,R[9]);ctrl(13,1,R[13]);
      ctrl(13,R[13],R[14]);ctrl(k,1,R[13]);
    }
    if(mono){mux(10,R[0],R[1]);ctrl(11,1,R[10]);}
    else for(let j=0;j<3;j++)mux(10+j,R[j],R[3+j]);
    check(sum(R.slice(10,13))===1);
    // 一条已选定的实体路径对整批保持；模拟器索引不参与计算。
    const m=R[10]?0:(R[11]?1:2);
    for(let k=0;k<B;k++)item(c,m);
  }
  clean();io++;check(R.every(v=>v===0));
  check(io===2*(8*B+2)+34 && control===(mono?90:168));
  return {io,control,payload,t:io+control+payload,w:io+2*(control+payload),good:yields,bad,paths};
}


// 给同构机更多能力。穷尽单包无限寄存器闭包，不要求2位。
function unlimited(g,inv){
  const direct=[0,15,12,10];
  const best=Array(16).fill(Infinity), q=[], seen=new Set();
  function put(S,k) {
    if(seen.has(S))return;
    q.push([S,k]);seen.add(S);
    for(const t of gates) if(S>>t&1)best[t]=Math.min(best[t],k);
  }
  function add(S,v){return S|(1<<v)|(inv?(1<<(15^v)):0);}
  put(direct.reduce(add,0),0);
  for(let i=0;i<q.length;i++){
    const [set,k]=q[i], avail=gates.filter(j=>set>>j&1);
    for(const a of avail)for(const b of avail)put(add(set,gate(g,a,b)&15),k+1);
  }
  return best;
}
const full=[false,true].map(inv=>gates.map(g=>unlimited(g,inv)));
for(const g of gates){
  check(full[0][g].every((c,i)=>c===two[g][i]));
  const neg=bfs(2,g,2,true);
  check(full[1][g].every((c,i)=>c===neg[i]));
}
// 对每个算子、各类可任意放弃的件数上界。允许先知、免费路由和寄存器。
function upper(g,B,T,W,inv=0,parallel=false,noIO=false){
  // 两试件版每类4B+1，六试件版用等效参数B+0.5，令上限为4B+3。
  const cap=4*B+1, io=noIO?0:2, mul=(v,n)=>n?v*n:0;
  let high=-1, example;
  for(let op=0;op<16;op++){
    const a=full[inv][op][D],b=full[inv][op][g];
    for(let m=0;m<=cap;m++){
      const t=T-mul(io+a,m),w=W-mul(io+2*a,m);
      if(w<0||(!parallel&&t<0))continue;
      let n=Math.min(cap,Math.floor(w/(io+2*b)));
      if(!parallel)n=Math.min(n,Math.floor(t/(io+b)));
      if(m+n>high){high=m+n;example={op,m,n};}
    }
  }
  return {high,example};
}
const orders=[];
for(let j=0;j<256;j++){
  let seq=Array.from({length:8},(_,i)=>j>>i&1);
  if(sum(seq)===4)orders.push(seq);
}
check(orders.length===70);
const fastT=b=>24*b+208,fastW=b=>32*b+378;
for(const g of [I,X]){
  let cases=0;
  for(const mono of [false,true]) for(const h of [0,1]) for(const p of [1,6]){
    let first;
    for(const seq of orders){
      const z=run(g,64,h,p,seq,mono);cases++;
      first=first||z; check(JSON.stringify(first)===JSON.stringify(z));
      check(z.good===513&&z.bad===1);
      const k=(g===I?2:5);
      const q=mono?2+256*(1+k):p===1?514:12+256*(1+k);
      check(z.payload===q);check(z.paths[1]===(mono||p===6?256:0));
    }
    if(!h)console.log("run",g,mono,p,first);
  }
  console.log("cases",g,cases);
  const u=(b,i=0,par=false,nio=false)=>upper(g,b,fastT(b),fastW(b),i,par,nio);
  console.log("homogeneous",g,u(64),u(64,1),u(64,0,true,true));
  for(const inv of [0,1]){
    const strong=[];
    for(let b=1;b<=128;b++)if(u(b,inv).high<8*b+1)strong.push(b);
    console.log("first certified within 1..128",g,inv,strong[0]||null);
  }
  for(const b of [1,4,5,11,12,19,20,23,24,46,47,64]){
    const m=run(g,b,0,1,orders[0],true);
    console.log("B,T,W,correct,oracle upper,free inv upper,mono T,mono W",b,fastT(b),fastW(b),8*b+1,u(b).high,u(b,1).high,m.t,m.w);
  }
}


// 扩展：不用“成功且一拍完成”捷径。每个标签各试三路，在六个服务脉冲窗口内记录到位线。
// 38字版。按原语计价，机内决策只使用D。伪随机/操作选择与最小值均不进入学习逻辑。
function blind(g,B,h,p,seq,perm,T=Infinity,W=Infinity,ablate="none",reserve=false){
  const r=Array(38).fill(0),ticket={},data=[0,0,0],picks=[-1,-1];
  let t=0,w=0,io=0,control=0,work=0,good=0,bad=0,cut=false;
  function pay(kind){
    const energy=kind===0?1:2;
    if(t+1>T-39 || w+energy>W-77)throw ticket;
    t++;w+=energy;
    if(!kind)io++;else if(kind===1)control++;else work++;
  }
  function d(k,x,y){pay(1);r[k]=x&~y&15;}
  function either(k,v){d(k,1,r[k]);d(k,r[k],v);d(k,1,r[k]);}
  // u 为物理程序，trial 是采样记录的起点，-1 表示正常生产
  function packet(c,u,trial=-1){
    pay(0);
    const a=12,b=10;
    let j=0;
    function tap(done){
      if(trial>=0){pay(0);r[trial+j]=ablate==="noTime"?1:+done;}
      j++;
    }
    function xD(k,x,y,last){pay(2);r[k]=x&~y&15;tap(last);}
    if(u===0)xD(15,a,b,true);
    else if(u===1 && g===I){
      xD(15,a,b,false);xD(15,15,r[15],true);
    }else if(u===1){
      xD(15,a,b,false);xD(16,b,a,false);xD(15,15,r[15],false);
      xD(15,r[15],r[16],false);xD(15,15,r[15],true);
    }else {
      for(let i=1;i<=p;i++){
        pay(2);if(i===p)r[15]=gate(g,a,b)&15;tap(i===p);
      }
    }
    if(trial>=0)while(j<6){pay(2);tap(true);}
    pay(0);
    const success=+(r[15]===((c^h)?g:D));
    good+=success;bad+=1-success;
    if(trial<0)data[u]++;
    return success;
  }
  try {
    pay(0);for(let i=0;i<38;i++)d(i,0,0);
    for(let c=0;c<2;c++){
      for(let j=0;j<3;j++){
        pay(0);
        const s=packet(c,perm[j],20+6*j);
        pay(0);r[17+j]=ablate==="noScore"?1:s;
        pay(0);
      }
      // 检测按脉冲顺序到达的首个合格动作，始终扫描全部18个位置
      d(6,0,0);
      for(let l=0;l<6;l++)for(let j=0;j<3;j++){
        d(13,1,r[20+6*j+l]);d(13,r[17+j],r[13]);
        d(14,r[13],r[6]);either(6,r[14]);either(3*c+j,r[14]);
        // 只重用已经读完的Q字。首拍是否没有任何合格路径。
        if(reserve && l===0 && j===2)d(c?20:7,1,r[6]);
      }
    }
    for(const c of seq){
      pay(0);r[8]=c;d(9,1,r[8]);
      for(let j=0;j<3;j++){
        d(13,r[j],r[8]);d(14,r[3+j],r[9]);d(13,1,r[13]);
        d(13,r[13],r[14]);d(10+j,1,r[13]);
      }
      check(sum(r.slice(10,13))===1);
      let out,limit=B;
      if(reserve){
        // D 选出当前标签的慢标志。原位分为长、短两组，一共六根线。
        check(B===128 && g===X);
        d(13,r[7],r[8]);d(14,r[20],r[9]);d(13,1,r[13]);
        d(13,r[13],r[14]);d(6,1,r[13]);
        for(let j=0;j<3;j++){
          d(21+j,r[10+j],r[6]);d(10+j,r[10+j],r[21+j]);
        }
        const lines=r.slice(21,24).concat(r.slice(10,13));check(sum(lines)===1);
        const line=lines.indexOf(1);out=perm[line%3];limit=line<3?120:33;
      }else out=perm[r[10]?0:r[11]?1:2];
      pay(0); // 路径已选定，接通
      picks[c]=out; // 只供审计，执行路径由实际接通的物理端口决定
      for(let k=0;k<limit;k++)packet(c,out);
      for(let k=limit;k<B;k++)pay(0); // 拒件也费1拍1份，不交付
      pay(0);
    }
  } catch(e){if(e!==ticket)throw e;cut=true;}
  // 独立保留终止包，整机归零，未完成件无收益。
  io++;control+=38;t+=39;w+=77;for(let j=0;j<38;j++)r[j]=0&~0;
  check(r.every(v=>v===0));
  check(t<=T && w<=W && t===io+control+work && w===io+2*(control+work));
  return {t,w,io,control,work,good,bad,cut,data,picks};
}


// 给同构单脑放松预知、无限工作位、零控制成本，标准/免费极性。
const permutations=[[0,1,2],[0,2,1],[1,0,2],[1,2,0],[2,0,1],[2,1,0]];
function audit(B,g=X){
  const U=24*B+658,V=32*B+1224,k=g===X?5:2;
  const opt=(free=0)=>upper(g,B+0.5,U,V,free);
  console.log("blind caps & homogeneous upper",B,g,U,V,opt(),opt(1));
  let cnt=0;
  for(let p=1;p<=6;p++){
    let lo=Infinity,hi=0,worstT=0,worstW=0;
    for(const seq of orders) for(let h of [0,1]) for(const perm of permutations){
      const model=blind(g,B,h,p,seq,perm);
      check(model.good===8*B+3 && model.bad===3 && !model.cut);
      check(model.picks[h]===0 && model.picks[1-h]!==0);
      if(p!==k)check(model.picks[1-h]===(p<k?2:1));
      const extra=4*B*(Math.min(k,p)-1);
      check(model.t===U+extra&&model.w===V+2*extra);
      const z=blind(g,B,h,p,seq,perm,U,V);
      check(z.bad===3 && z.cut===(p!==1));
      lo=Math.min(lo,z.good);hi=Math.max(hi,z.good);
      worstT=Math.max(worstT,z.t);worstW=Math.max(worstW,z.w);cnt++;
    }
    console.log("latency, min/max completed at same budget, max T/W",p,lo,hi,worstT,worstW);
  }
  console.log("worlds",cnt);
}
audit(128,X);
for(const ablation of ["none","noTime","noScore"]){
  const z=blind(X,128,0,1,orders[0],[0,1,2],3730,5320,ablation);
  console.log(ablation,z);
}



function upperBudget(g,B,free=0){
  return upper(g,B+0.5,24*B+658,32*B+1224,free);
}
for(const g of [I,X])for(const inv of [0,1]){
  const cert=[];
  for(let b=1;b<=256;b++){
    const v=upperBudget(g,b,inv).high;
    if(v<8*b+3)cert.push(b);
  }
  console.log("3 probes: first certified B",g,inv,cert[0]||null,"at 256 upper",upperBudget(g,256,inv));
}
for(const ablation of ["none","noTime","noScore"]){
  const range=[];
  for(const perm of permutations)for(const seq of orders)for(let h=0;h<=1;h++){
    const z=blind(X,128,h,1,seq,perm,3730,5320,ablation);
    range.push(z.good);
  }
  console.log("ablation: min, mean, max",ablation,Math.min(...range),sum(range)/range.length,Math.max(...range));
}
function fourLanes(){
  const v=[0,1,2,3],perms=[];
  function go(a,b){
    if(!a.length){perms.push(b); return;}
    for(const i of a)go(a.filter(j=>i!==j),b.concat(i));
  }
  go(v,[]);
  const code=(a,fn)=>sum(a.map((v,j)=>fn(v)<<j));
  for(const s of perms){
    const a=code(s,v=>v>>1),b=code(s,v=>v&1),d=(x,y)=>x&~y&15;
    const r0=d(a,b),r1=d(15,r0),r2=d(15,d(r1,d(b,a)));
    check(r0===code(s,i=>i===2?1:0) && r1===code(s,i=>i!==2?1:0));
    check(r2===(a^b)&&r2!==r0&&r1!==r0);
  }
  console.log("permutations",perms.length);
}
fourLanes();
const bigger=blind(I,256,0,1,orders[0],[1,0,2],6802,9416);
check(bigger.good===2051 && !bigger.cut && upperBudget(I,256).high===1911);
console.log("both universal",bigger);
check(upperBudget(X,128).high===786 && upperBudget(X,128,1).high===922);
console.log("PASS binary");

function guardAudit(){
  for(let p=1;p<=6;p++){
    let count=0,z;
    for(const order of orders) for(const perm of permutations) for(const h of [0,1]){
      z=blind(X,128,h,p,order,perm,3730,5320,"none",true);
      check(!z.cut && z.control===620 && z.bad===3);
      check(z.good===(p===1?963:615));
      count++;
    }
    console.log("reserve p,configurations,good,time,energy",p,count,z.good,z.t,z.w);
  }
}
guardAudit();
console.log("PASS guard");


// 配额枚举。限定每类工件只能按首拍是否存在合格路径决定每批接件数。
// 各档都完整经过八批，每拒一件付一拍一份。快批恰好有4批或8批。
function quotas(){
  let best=-1, choices=[];
  for(let L=0;L<=128;L++)for(let S=0;S<=128;S++){
    let least=Infinity;
    for(let p=1;p<=6;p++){
      const nr=p===1?8*L:4*L, ns=p===1?0:4*S, z=Math.min(p,5);
      const skip=1024-nr-ns;
      const t=748+3*nr+(2+z)*ns+skip;
      const w=1404+4*nr+(2+2*z)*ns+skip;
      if(t>3730||w>5320){least=-1;break;}
      least=Math.min(least,3+nr+ns);
    }
    if(least>best){best=least;choices=[];}
    if(least===best)choices.push([L,S]);
  }
  check(best===615&&JSON.stringify(choices)==="[[120,33]]");
  console.log("maximin in fixed quota family",best,choices);
}
quotas();
check(upper(6,128.5,3730,5320,0,true,true).high===944);
// 在 q 个整数档上检查算子的合成、完整九行三值样本和控制端点。
// 两个输入的工件顺序均为 (0,0),(0,1),...,(M,M)。不计入芯片内推理。
function manyLevels(){
  for(let q=2;q<=16;q++){
    const m=q-1,d=(x,y)=>Math.min(x,m-y),n=(x,y)=>m-Math.min(x,y);
    const Xq=(x,y)=>Math.max(d(x,y),d(y,x));
    const levels=Array.from({length:q},(_,i)=>i);
    const rowsD=[],rowsX=[];
    for(const x of levels)for(const y of levels){
      const a=d(x,y),b=d(y,x),form=d(m,d(d(m,a),b));
      check(form===Xq(x,y));rowsD.push(a);rowsX.push(form);
      for(const z of levels){
        const step=(r,v)=>{const t=n(v,v),w=n(r,t);return n(w,w);};
        const task=Math.min(x,m-y,m-z);
        check(step(step(x,y),z)===task&&d(d(x,y),z)===task);
      }
    }
    for(const x of [0,1])for(const y of [0,1]){
      check(d(m*x,m*y)===m*(x&~y));
      check(Xq(m*x,m*y)===m*(x^y));
      check(n(m*x,m*y)===m*(1-(x&y)));
    }
    check(new Set(rowsD).size===q && new Set(rowsX).size===q);
    check(rowsD.some((val,j)=>val!==rowsX[j]));
    if(q===3)console.log("ternary D, X",rowsD,rowsX);
  }
  console.log("integer networks q=2..16 PASS");
}
manyLevels();

// 三值门的独立穷举。输入 x、y 及三个常量都可用，允许任意中间复用。
// 每张表的整数编码为九个三进制数字，第 3x+y 位表示对应值。
function ternary(){
  const L=3**9, tables=Array.from({length:L},(_,v)=>
    Array.from({length:9},(_,i)=>Math.floor(v/3**i)%3));
  const tab=f=>sum(tables[0].map((_,i)=>3**i*f(Math.floor(i/3),i%3)));
  const base=[0,(L-1)/2,L-1,tab(x=>x),tab((x,y)=>y)];
  const d=(x,y)=>Math.min(x,2-y),a=tab(d),b=tab((x,y)=>Math.max(d(x,y),d(y,x)));
  const count={}; let best=0,example=-1;
  for(let g=0;g<L;g++){
    const t=tables[g];
    function apply(x,y){
      const r=tables[x],s=tables[y];let v=0;
      for(let i=8;i>=0;i--)v=3*v+t[3*r[i]+s[i]];
      return v;
    }
    const f=new Set();
    for(const x of base)for(const y of base)f.add(apply(x,y));
    for(const x of base)f.delete(x);
    let u=f.has(a)?1:4,v=f.has(b)?1:4;
    function consume(x,n){
      if(x===a)u=Math.min(u,n);
      if(x===b)v=Math.min(v,n);
    }
    for(const x of f){
      for(const y of base){consume(apply(x,y),2);consume(apply(y,x),2);}
      consume(apply(x,x),2);
    }
    // 低价侧精确为2时才需要区分另一侧为3或>=4。最后一步必用到第二个中间量。
    if(Math.min(u,v)===2 && Math.max(u,v)>2){
      outer:for(const w of f){
        const avail=base.concat(w),second=new Set(f);
        for(const y of avail){second.add(apply(w,y));second.add(apply(y,w));}
        for(const x of second){
          if(avail.includes(x))continue;
          for(const y of avail){
            consume(apply(x,y),3);consume(apply(y,x),3);
          }
          consume(apply(x,x),3);
          if(Math.max(u,v)<=3)break outer;
        }
      }
    }
    const key=Math.min(u,v)===1?(u===1?"D":"X"):Math.min(u,v)>2?"both>=3":[u,v].join(",");
    count[key]=(count[key]||0)+1;
    // D 或 X 原生时用端点约化。其余 (>=3,>=3) 保守地记成 (3,3)。
    let lo=Math.min(u,v),hi=Math.max(u,v);
    if(lo>=3)lo=hi=3;
    if(lo===1)hi=u===1?5:Infinity;
    const n=Math.min(515,Math.floor(5320/(2+2*lo)),Math.floor(3730/(2+lo)));
    const m=Math.min(515,Math.floor((5320-n*(2+2*lo))/(2+2*hi)),Math.floor((3730-n*(2+lo))/(2+hi)));
    if(n+m>best){best=n+m;example=g;}
  }
  console.log("q=3 groups (4 means >=4), upper, example gate",count,best,example);
  check(sum(Object.values(count))===L && best===786);
  check(count["2,4"]===59 && count["4,2"]===7 && count["both>=3"]===19614);
  check(count.D===2 && count.X===1);
}
ternary();
console.log("PASS R97");
```

## 快速校对

| 项目 | 预期输出 |
| --- | --- |
| 三输入、两工作位 | NAND 合计 1323 步，D 和 I 各 1207 步 |
| 同时压缩的三输入任务 | 从 NAND 到 D，共 17 个真值表 |
| 正式试验 | `worlds 5040`，快档交付 1027 件，单脑上界 786 件 |
| 允许免费取反 | 单脑上界 922 件 |
| 去掉成败反馈 | 全部排列均为 515 件 |
| 去掉时间反馈 | 359 至 1027 件，等权均值 777.8 |
| 通用双脑另例 | 批长 256，2051 件，放宽单脑上界 1911 件 |
| 保底配额 | 每快批接 120 件，每慢批接 33 件，最坏交付 615 件 |
| 多值恒等式 | 2 至 16 档逐行检查 N、D、X 及端点控制 |
| 三值穷举 | D 原生 2 种，X 原生 1 种，另有 59、7、19614 种，单脑上界 786 |

代码中的循环、分支和数组还承担实验台、物理布线与离线穷举器的仿真工作。芯片在线获得的信号只有批次端口、试件成败与到位线。左右脑调用、控制、装卸、采样、路由与归位按研究稿逐项计费。多值部分逐行校验算子与二值控制端点的对应，整机控制轨迹据此复用。`4` 在三值门成本分组中表示至少四步或无法完成。
