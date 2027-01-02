# 复算指南

[第 97 至 115 轮复算与演示](../rounds/README.md)使用独立命令。运行 `python rounds/verify.py` 可检查全部 19 轮，`python rounds/verify.py 115` 只检查第 115 轮。下文说明第 1 至 96 轮综合论文的复算。

[返回首页](../README.md) · [论文 PDF](../paper/有限资源下理想物理学习机的可复现能力.pdf) · [资料索引](REFERENCES.md)

## 选择复核范围

在包含 `reproduce.py` 的目录运行。用 `python --version` 检查解释器版本。下列命令默认使用 Python 3.12。若系统将 Python 3 命名为 `python3`，相应替换命令中的 `python`。

| 命令 | 输入 | 检查内容 |
| --- | --- | --- |
| `python checks.py` | 随包的六份主例 JSON | 标准库重放 58 组 D、P 策略，核对表 3、五档价格、U 的逐设置结果和三个扩展案例 |
| `python reproduce.py --core` | 六个附录 A 脚本，需 NumPy | 重新求解转台及扩展模型，执行断言和独立重放，核对六份输出 |
| `python reproduce.py` | 14 个实验脚本及两个历史校验文件，需 NumPy 和 SciPy | 包括上一行，另核对表 1、可逆接触、校准基线与两类规律的辨识实例 |

### 配置独立环境

在 Windows PowerShell 中，以下命令直接使用虚拟环境里的 Python。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe reproduce.py
```

在 macOS 或 Linux 中可运行以下命令。

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python reproduce.py
```

本次复核环境为 Windows、Python 3.12.10、NumPy 2.4.6、SciPy 1.18.0。`requirements.txt` 给出依赖范围。不同环境的数值库和随机数实现可能影响浮点末位及模拟样本。请保留 Python 断言，关闭 `-O`、`-OO` 和 `PYTHONOPTIMIZE`。

## 如何判断是否成功

完整复算的关键输出如下。

```text
Table 3, five prices and U guarantees passed.
58 policy replays passed.
P one update: joint accuracy 98.3948%, output 176.233063
P adaptive: joint accuracy 97.4976%, output 181.310303
Probe, game and thermal-memory checks passed.
Table 1 (kBT): 0.925158052  0.930862188  0.933375169
Sections 5.2, 6.2 and calibration cross-check passed.
PASS: 14 regenerated reports checked. Outputs in generated/.
```

[复算入口](../reproduce.py)在新的临时目录按依赖顺序运行脚本。求解时不会把 `results/` 中的答案复制到临时目录。第 71 轮使用 [第 58 轮](../src/spin_fixed58.json)和[第 70 轮](../src/spin_theory70.json)的历史数值做两个特例的回归检查。它们不参与主例求解。

复算成功后，同名新结果写入 `generated/`。再次成功运行会替换本次所选范围的同名文件，其他文件保留。失败会返回非零退出码，请以本次终端输出为准。原始脚本单独运行时会将 JSON 写在脚本旁，推荐使用统一入口。

## 从论文定位到证据

下表中的程序在 [src](../src/) 目录，参考结果在 [results](../results/) 目录，两者仅扩展名不同。PDF 附录 A.2 所用的原始路径 `代码/resource_system` 在本仓库按这两类文件拆分。

| 位置 | 程序 | 核验内容 |
| --- | --- | --- |
| 第 4.1 节，表 1 | [frontier71](../src/spin_frontier71.py) | 双稳态位的时间限制、跳变限制、双约束最低净功与取等条件 |
| 第 5.2 节 | [adaptive94](../src/spin_adaptive94.py) · [bound94](../src/spin_bound94.py) | 可逆路径构造与固定次序上界。确定情形下，12 次接触的最优差额为 7/64 件 |
| 第 6.2 节 | [flow95](../src/spin_flow95.py) · [set95](../src/spin_set95.py) | 概率辨识的 90 次端点读数与 57 个有效状态、集合值规则的保证 |
| 第 9 节，校准对照 | [learning95](../src/spin_learning95.py) · [policy95](../src/spin_policy95.py) · [check95](../src/spin_check95.py) | 仅校准的 D、P、U 结果为 198、169.125、140，与第 96 轮重新计价的对照一致 |
| 第 8 至 11 节 | [policy96](../src/spin_policy96.py) | D、P 整数递推、各档价格、可选校准与按批停止 |
| 第 10 节 | [pair96](../src/spin_pair96.py) | 512 项局部配对、156 项校准前缀及 U 逐设置取等值 |
| 附录 A.1 | [verify96](../src/spin_verify96.py) | 从真实方向和成败验收位独立重放，检查预算、末端消码与模拟均值 |
| 第 11.2 节 | [probe96](../src/spin_probe96.py) | 保守旁轨与主动试做，剩余 5 槽和 6 槽的选择变化 |
| 第 12.2 节 | [game96](../src/spin_game96.py) · [heat96](../src/spin_heat96.py) | 跨件共用许可、有限温度热记忆的独立扩展 |

**复核范围。** 第 2、3 节的推导和第 10 节的全策略上界仍需阅读证明。第 4.2、5.1、6.1 节等早期装置的研究记录可从[资料索引](REFERENCES.md)追溯。这些早期装置的全部程序未随包发布。图表沿用研究记录的静态图片，复算入口不重新绘图。

<a name="accuracy"></a>

## 两种生产策略的辨识率

[策略树](../results/spin_policy96.json)中查找 `laws → P → 3`。`once` 是单批更新，`policies → live` 是允许按证据继续的纯生产反馈策略。两者均未使用开工校准。`mask` 按 A、B、C 的顺序记录回读个数。`children` 的三位键依次记录各组真实目标为正的个数。

单批更新读取 A 一件、B 三件、C 两件。A 直接给出静态方向。用它校正 C 的符号后，共有五个独立的动态样本，按多数判断。两项方向均正确的概率为

$$
1-\frac{\binom{5}{3}7^2+\binom{5}{4}7+1}{8^5}
=\frac{16121}{16384}.
$$

自适应更新首批读取 A 一件、B 两件。两次 B 一致的概率为 25/32，此时多数方向的后验正确率为 49/50。两次 B 冲突的概率为 7/32，此时第二批的三个新样本给出正确多数的概率为 245/256。综合得

$$
\frac{25}{32}\frac{49}{50}+\frac{7}{32}\frac{245}{256}
=\frac{7987}{8192}.
$$

第一种策略生产 22 批。第二种在首批结果一致时生产 23 批，冲突时生产 22 批。加上各批实际选择的方向，按论文式（12）与式（13）计算，期望交付之差为

$$
\frac{742647}{4096}-\frac{5774805}{32768}
=\frac{166371}{32768}\approx 5.07724.
$$

[独立核验程序](../checks.py)用每个真实设置下的读数概率逐层重建分支权重，并检查每条末端路径的时间、用能与留痕占用。它对两棵树的最终命令和真实方向逐项比较。这里的辨识率只对应这两个取等构造。

## 精确结果和模拟结果

整数、分数字符串、策略树结构和分支记录都按 JSON 内容比较。数值积分等浮点结果的相对、绝对容差均为 `1e-8`。模拟部分另核对种子、样本数和均值，允许均值偏离精确值至多六个参考标准误。它只用于检查实现。

| 模拟 | 种子 | 开工次数 | 参考样本均值 | 精确期望 |
| --- | ---: | ---: | ---: | ---: |
| 仅校准 | 952412 | 100,000 | 169.122930 | 169.125000 |
| 生产反馈 | 962412 | 200,000 | 181.358255 | 181.310303 |

重放的 58 组包括 D 和 P 各五种价格、每档五类策略，共 50 组，另有两种动力各四组受限读口。U 的分支没有指定概率，故单独检查允许的逆转与最坏路径。[完整配对证明](notes/第96轮_转台生产中的试验反馈与复位.md)说明了如何从局部检查得到整体上界。

## 哪些限制会改变答案

基准转台用 `n` 表示校准次数、`p` 表示生产批数、`q` 表示回读位数。时间和供能分别要求

$$
3+12(n+p)+4q\leq291,\qquad 3+21(n+p)+7q\leq507.
$$

扣除固定开销后，两式都化为 $3(n+p)+q\leq72$。另须满足 $n+q\leq8$。因此主例不能区分额外一拍时间和额外一份能量的独立价值。改变回读时机、允许回收留痕位或修改操作价格，都需要重新求解。独立限制时间与期望跳变次数的推导见[双稳态位模型](notes/第71轮_时间与跳变的联合最低功.md)。
