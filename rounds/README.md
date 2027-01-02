# 第 97 至 115 轮研究记录与复算

[项目首页](../README.md) · [English guide](README.en.md) · [第 1 至 96 轮综合论文](../paper/有限资源下理想物理学习机的可复现能力.pdf) · [MITNC-1.0](../LICENSE)

**同一台机器，为什么有时越做越快，有时经验越多反而越慢？** 这 19 份研究记录依次改变机器能执行的运算、能接收的反馈和能接触的对象。比较时把试错、保持和改写所占的资源也计入。各轮有各自的任务、计价和证明范围，综合论文仍对应第 1 至 96 轮。

## 从三个现象读起

- [交换输入和权重，学习难度会改变](notes/105.md)。在指定的深层奇偶任务中，使用同一个进 0.5 变体乘法，仅交换两个操作数的位置，只问“改动是否更好”的最坏试验数就从 2 次变成 254 次。这里的 256 个状态、允许的改法与反馈接口都很重要。
- [方向已经学会，工件却来不及推](notes/114.md)。八枚拨片靠局部受力配对。换搭档太频繁，许多工件耗在空推和重新落位上。搭档保持太久，经验又缺少传给别人的机会。
- [一条始终不变的规律，也可能帮不上忙](notes/115.md)。两台设备只差换线与反向时，过去的成功程序能缩小新候选的范围。换成均匀随机选定的固定双射，已知对应关系只能排除已用结果，剩余答案依然等可能。

## 逐轮查阅

| 97 | [整数模拟比特、存算压缩与双脑自主分配](notes/97.md) | [说明](code/ideal_learner_97_109/round97.md) · [JS](code/ideal_learner_97_109/round97.js) |
| 98 | [先验算子的物理代价与自主选择](notes/98.md) | [说明](code/ideal_learner_97_109/round98.md) · [JS](code/ideal_learner_97_109/round98.js) |
| 99 | [调算子能提高学习能力吗？](notes/99.md) | [说明](code/ideal_learner_97_109/round99.md) · [JS](code/ideal_learner_97_109/round99.js) |
| 100 | [固定元件总量下的自主接线与存算转换](notes/100.md) | [说明](code/ideal_learner_97_109/round100.md) · [JS](code/ideal_learner_97_109/round100.js) |
| 101 | [从成功接线归纳进位规则](notes/101.md) | [说明](code/ideal_learner_97_109/round101.md) · [JS](code/ideal_learner_97_109/round101.js) |
| 102 | [变体乘法神经网络能否学会非线性规律？](notes/102.md) | [说明](code/ideal_learner_97_109/r102.md) · [JS](code/ideal_learner_97_109/r102.js) |
| 103 | [先验算子的学习条件与不求导的精确反传](notes/103.md) | [说明](code/ideal_learner_97_109/r103.md) · [JS](code/ideal_learner_97_109/r103.js) |
| 104 | [多值与连续状态的精确反传最少需要多少信息？](notes/104.md) | [说明](code/ideal_learner_97_109/r104.md) · [JS](code/ideal_learner_97_109/r104.js) |
| 105 | [一比特改进反馈能否用时间追平完整反传？](notes/105.md) | [说明](code/ideal_learner_97_109/r105.md) · [JS](code/ideal_learner_97_109/r105.js) |
| 106 | [只收到一位反馈，能否学会同时修改多个元件？](notes/106.md) | [说明](code/ideal_learner_97_109/r106.md) · [JS](code/ideal_learner_97_109/r106.js) |
| 107 | [仅凭一位反馈，能否选中从未一起改过的元件？](notes/107.md) | [说明](code/ideal_learner_97_109/r107.md) · [JS](code/ideal_learner_97_109/r107.js) |
| 108 | [不完备算子芯片能学到什么程度，第二片该补什么？](notes/108.md) | [说明](code/ideal_learner_97_109/r108.md) · [JS](code/ideal_learner_97_109/r108.js) |
| 109 | [保存参数、改变耦合与固化算子](notes/109.md) | [说明](code/ideal_learner_97_109/r109.md) · [JS](code/ideal_learner_97_109/r109.js) |
| 110 | [推理效率、知识稳定性与持续更新](notes/110.md) | [Python](code/ideal_learner_110/r110.py) · [JSON](code/ideal_learner_110/results.json) |
| 111 | [知识何时应当固化与解冻？](notes/111.md) | [Python](code/ideal_learner_111/r111.py) · [JSON](code/ideal_learner_111/results.json) |
| 112 | [模拟比特的存算做一体与负载反作用](notes/112.md) | [Python](code/ideal_learner_112/r112.py) · [JSON](code/ideal_learner_112/results.json) · [演示](demos/112.html) |
| 113 | [八枚模拟比特能否靠局部作用自发学会配合？](notes/113.md) | [Python](code/ideal_learner_113/r113.py) · [JSON](code/ideal_learner_113/results.json) · [演示](demos/113.html) |
| 114 | [接触关系能否自己长成有用的结构？](notes/114.md) | [Python](code/ideal_learner_114/r114.py) · [JSON](code/ideal_learner_114/results.json) · [演示](demos/114.html) |
| 115 | [旧经验能否加快新算子的生成与搜索？](notes/115.md) | [Python](code/ideal_learner_115/r115.py) · [JSON](code/ideal_learner_115/results.json) · [演示](demos/115.html) |

## 复算

在仓库根目录执行。建议 Python 3.12，前 13 轮另需 Node.js 18 或更新版本。全部使用标准库，无需下载数据。若只复算第 110 至 115 轮中的研究，无需安装 Node.js。

```bash
python rounds/verify.py 115
python rounds/verify.py 104 105 --verbose
python rounds/verify.py
```

- 第 97 至 109 轮运行配套脚本。第 102 轮依次执行梯度检查、四角点训练和完整默认实验。第 97 至 105 轮检查脚本的通过标记。第 106 至 109 轮检查运行状态和输出中的代表性字段，完整数值可用 `--verbose` 查看并对照各轮说明。
- 第 110 至 115 轮以 `--check .` 复算并核对随附结果，不覆盖原文件。保留目录结构和 LF 换行。第 111 轮复用第 110 轮程序，第 115 轮还依赖 [Jot 解释器](code/jot_operators.py)。
- 全部通过时末行是 `PASS | 21 runs over 19 rounds`。这是程序复核的范围，数学证明还需结合正文的假设逐项阅读。
- 本地打开 [112](demos/112.html)、[113](demos/113.html)、[114](demos/114.html) 或 [115](demos/115.html) 的 HTML 文件即可互动。GitHub 文件页显示源码。页面中的单次回放与对全部状态、任务或分布的结论分开标注。

## 分工、来源与引用

[baiyaoseshi](https://github.com/baiyaoseshi) 主导研究，提出模拟比特、变体进位、先验算子及把存储、计算和动作放在同一行程中的设想，确定比较条件并修正假设。ChatGPT 与 Codex 协助建模、推导、程序实现、复核与整理。第三方工作在各轮正文中注明，例如[第 102 轮](notes/102.md)的插值背景、[第 113 轮](notes/113.md)的符号图与邻居复制，以及[第 115 轮](notes/115.md)的 Jot 编码。

这些结果来自理想模型。尺寸、能耗和时间采用各报告列明的假设，没有进行器件实测。引用时请注明轮次、报告标题、版本或提交号及对应的实验条件。