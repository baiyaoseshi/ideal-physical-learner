# What can an ideal physical learner achieve with finite resources?

**Research through round 115** · [Paper covering rounds 1–96](paper/有限资源下理想物理学习机的可复现能力.pdf) · [Studies, code and demos for rounds 97–115](rounds/README.en.md)

Research lead **[baiyaoseshi](https://github.com/baiyaoseshi)** · **Open to work** · [937692907@qq.com](mailto:937692907@qq.com)

[中文](README.md) · [Paper text](paper/有限资源下理想物理学习机的可复现能力.md) · [Overview of rounds 1–96](docs/notes/理想物理学习机_第01至96轮研究总览.md) · [Reproduction guide](docs/REPRODUCING.md) · [Contributions and AI use](#research-contributions-and-ai-disclosure) · [MITNC-1.0](LICENSE)

**A machine can learn a rule more accurately and still produce fewer good parts.**

[Repeated observations](docs/notes/理想学习机82_连续学习的稳定分布与供能极限.md) can help a machine make better predictions from noisy signals. When calibration and production share a station, extra calibration can prevent mistakes yet [cost more output than it saves](docs/notes/理想物理学习机_第01至96轮研究总览.md).

A machine can also [act optimally without identifying the rule](paper/有限资源下理想物理学习机的可复现能力.md). If every plausible rule calls for the same action, finding out which one is true cannot improve that decision.

We count the time and energy spent observing, remembering, acting and resetting to measure how much a machine can repeatedly accomplish on new tasks using past experience.

**A rule can stay fixed forever and still give the learner no shortcut.** In [round 115](rounds/notes/115.md), experience with one device helps predict another when their wiring differs in a systematic way. Under a uniformly sampled fixed one-to-one mapping, every unused answer remains equally likely. [Explore the follow-up studies](rounds/README.en.md).

## Research contributions and AI disclosure

**Research lead · [baiyaoseshi](https://github.com/baiyaoseshi)** initiated the project, proposed its Five Rings framework for analyzing resources and information, and formulated the central question about ideal physical learners. Throughout the project, baiyaoseshi defined distinct roles for prediction, physical execution and learning, set the assumptions about local observations and limited resources, chose the direction of each stage and revised assumptions in light of the results.

In the follow-up studies, baiyaoseshi proposed the bit model, alternative carry rules and the idea of combining storage, computation and physical action in a single stroke.

**AI assistance · OpenAI ChatGPT and Codex** helped formulate models, derive results, explore proof strategies, look for counterexamples, design numerical experiments, implement and check calculations, organize the research notes, draft the paper and build the reproduction workflow. Both are disclosed as research tools and receive no authorship credit.

[Six external works and how they relate to the paper](#related-work-and-sources) · [Full references](docs/REFERENCES.md#external-works)

## How the research developed

| Rounds | Question | Selected finding |
| --- | --- | --- |
| 1–23 | When can a learner reproduce the behavior of a black box? | [Theory 0.1](docs/notes/理想学习机23_理想物理学习机理论0.1.md) gives a learnability criterion for finite families. A learner can sometimes succeed even when training cannot tell two environments apart. |
| 24–56 | Can a fixed circuit learn a rule, retain it and then learn its reverse? | [Theory 0.2](docs/notes/理想学习机理论0.2_资源信息与学习迭代.md) starts each cycle in the actual state left by the previous one. From any initial state, [a device with 11 bistable bits and 44 contacts](docs/notes/理想学习机27_反馈记忆与自主改学.md) succeeds at all three stages together with probability at least **92.6322%**, without a signal marking the switch. |
| 57–70 | Why can a stable memory still draw power? | [Theory 0.3](docs/notes/理想物理学习机理论0.3.md) distinguishes stored information, incoming evidence and dissipation. In the isothermal model, tracking a changing signal can require continuous work even when the distribution of records is stationary. |
| 71–89 | How can a machine use or correct an earlier decision in time? | The outcome of a previous update can guide [how fast to write the next one](docs/notes/理想学习机85_从改写后果中学习更新速度.md). A [task with four delayed responses](docs/notes/理想学习机89_延迟追责需要保留多少证据.md) yields an exact lower bound on how much history the controller needs. |
| 90–91 | When does a change of mathematical representation repay its cost? | With a [fixed set of operations](docs/notes/理想学习机91_从物理后果到数学表达的改变.md), choosing an existing representation first beats the best fixed one on iteration **2**. Building one from parts first does so on iteration **3**, including verification, rollback and reset costs. |
| 92–94 | Does observation order matter when [the same components](docs/notes/理想学习机93_共用物理元件的整机极限.md) must also reset? | A reversible device with seven bits must clear its scratch space without exporting extra records. At the best mean output, [adaptive observation](docs/notes/第94轮_十二次接触的下界和可逆装置.md) lowers the minimum worst-case number of contacts from **13 to 12**. |
| 95–96 | Can a machine learn both a static response and its dynamics while acting? | Starting with [what a sampling interval hides](docs/notes/第95轮_采样间隔与动力生成元的辨识.md), we derive optimal output under three kinds of dynamics for [a rotor](docs/notes/第96轮_转台生产中的试验反馈与复位.md) that can use calibration, production feedback or both. |
| 97–101 | Can a machine change its own operators? | [Rewiring a fixed stock of components](rounds/notes/100.md) pays off when reuse covers exploration and reconfiguration. |
| 102–107 | How much information must flow back? | [One-bit tests](rounds/notes/105.md) can find a good edit without describing the effect of every possible change. |
| 108–111 | When is a rule worth compiling? | [Reordering the same updates](rounds/notes/111.md) can turn a time saving into a loss. |
| 112–115 | How can physical contact and experience shape the next action? | [Movable contacts](rounds/notes/114.md) allow experience to travel between partners. [Program search](rounds/notes/115.md) shows when past successes narrow the next search. |

The paper and supporting notes are in Chinese. The [review of rounds 1–89](docs/notes/理想物理学习机_第01至89轮阶段总结.md) collects earlier devices and counterexamples. The [reference index](docs/REFERENCES.md) connects the paper to derivations and computational evidence. This repository includes selected records and programs. For some earlier experiments only the notes are included.

## Three decisions the results can inform

### How much of the underlying rule must a learner identify?

Consider finite sets of environments and policies, known observation laws and acceptance criteria, and independent, identically distributed observations conditional on the environment. Learning with arbitrarily high confidence is possible exactly when **each group of environments with identical observation laws shares at least one acceptable policy**. A physical device must still be able to execute that policy.

In the [two-rate example in Section 6.2](docs/notes/第95轮_采样间隔与动力生成元的辨识.md), two equally likely rates give flip probabilities of 1/4 and 3/8 between consecutive samples. At that sampling interval, distinguishing the rates with 90% accuracy requires at least **90 endpoint readings**. Yet under both rates the best prediction for the next tick is to keep the current direction. Knowing the exact rate would not improve that decision.

### Can extra energy make up for lost time?

[Two records in round 71](docs/notes/理想学习机71_扩展状态与物理资源的替代关系.md) have equal bit counts, mutual information and free energy. With fixed readout polarity, one is correct 80% of the time, the other 20%. The target is 90%. When the controller cannot freely reverse that polarity, the first record can reach the target by the deadline. The second misses it even with the work limit removed. Where a record resides and how it drives an action matter when comparing machines.

The [minimum net work for a bistable bit](docs/notes/第71轮_时间与跳变的联合最低功.md) illustrates why constraints must be applied together. Raising accuracy from 50% to 95% costs about **0.9252** units of $k_{\mathrm B}T$ with a four-unit time limit alone, **0.9309** with a cap of one expected jump alone and **0.9334** with both limits. Taking the larger of the two separate bounds still underestimates the joint cost.

### What must the machine remember while it waits for feedback?

Imagine a machine that must choose left or right. It learns several ticks later whether it chose correctly. If it has forgotten which way it moved, a failure alone cannot tell it which direction was right. Even if the record survives, the next workpiece may arrive before the machine can read the record and revise its command.

In [round 89](docs/notes/理想学习机89_延迟追责需要保留多少证据.md), the machine commits to four directions before noisy feedback arrives. Under the specified delays and misalignment, it must correctly retract and correctly retain commands with at least 95% conditional success in each case. This decision requires exactly **16 distinguishable histories**. Four binary digits can encode them. The construction that meets the timing and load requirements uses 12 thermal bits and an external clock. The four-bit logical lower bound alone cannot tell us whether four physical components suffice.

## A worked example · How much lost output can learning recover?

Two unknown signs govern a rotor's static response and usual rotation after release. Calibration, feedback, production and reset share **291 ticks and 507 energy units**. Failed attempts also consume resources. The table gives the maximum number of good units under each policy restriction. Advance knowledge reveals both signs but leaves future disturbances unknown.

| Dynamics | No learning | Calibration only | Feedback only | Both available | Signs known |
| --- | ---: | ---: | ---: | ---: | ---: |
| Deterministic (D) | 108 | 198 | 202.5 | **202.5** | 216 |
| Stochastic (P) | 108 | 169.125 | 181.3103 | **181.3103** | 198 |
| Bounded uncertainty (U) | 84 | 140 | 150.5 | **152** | 168 |

In P, advance knowledge adds 90 good units over the no-learning baseline. Learning adds about 73.31, recovering **81.46%** of the gap. Production feedback alone achieves this optimum. The policy requests more evidence only when two readings in the first batch disagree. Compared with the best policy restricted to a single feedback update, it identifies both signs slightly less accurately but [delivers about 5.08 more good units on average](docs/REPRODUCING.md#accuracy).

D has fixed directions and P allows independent random reversals. Both report expectations. U limits the number of reversals and takes the worst admissible path for each setting, then averages over four equally likely settings. The four guarantees are 154, 150, 154 and 150 units. The lowest is 150.

## Evidence and limits

- The paper gives statistical criteria, physical bounds, constructions that attain specific bounds and optima for finite models. For the rotor, D and U have analytic upper bounds. P uses exhaustive integer dynamic programming. Replaying a policy verifies that it achieves the reported value. Optimality also requires the bound or the recurrence.
- Each model specifies its own physical assumptions. The rotor has a known family of candidate rules, fixed operating costs and specified feedback channels. Its baseline time and energy budgets reduce to the same constraint. Results for different devices cannot be combined into the performance of a single machine. Hardware tests, a universal minimum energy cost across architectures and discovery of arbitrary unknown laws remain open.

## Related work and sources

The paper covering rounds 1–96 uses the six references below to compare methods and assumptions. The proofs, constructions and numerical results in the paper are documented in [25 project records](docs/REFERENCES.md). These comparisons do not establish priority or independently validate the results.

| Topic | External work | Question in this paper |
| --- | --- | --- |
| Statistical decisions | [E1 · Blackwell (1951)](https://digicoll.lib.berkeley.edu/record/112749/files/math_s2_article-08.pdf#page=1) compares experiments by attainable risk. | When can indistinguishable environments share one acceptable policy? (§2) |
| Information and work | [E2 · Horowitz & Esposito (2014)](https://doi.org/10.1103/PhysRevX.4.031015) study continuous information flow. [E3 · Goldt & Seifert (2017)](https://doi.org/10.1103/PhysRevLett.118.010601) bound information gain by the thermodynamic cost of learning. | How do the free energy of a record and the power needed to keep tracking a signal differ? (§3) |
| Bit reset | [E4 · Mulder et al. (2025)](https://doi.org/10.1103/PhysRevE.111.044141) distinguish limits on total activity from limits on duration. | How much work is required under both limits? (§4.1) |
| Sequential experiments | [E5 · Chernoff (1959)](https://doi.org/10.1214/aoms/1177706205) studies how evidence guides the next experiment and when to stop. | Can adaptive observation reduce the number of contacts when the machine must clear temporary memory? (§5.2) |
| Costly feedback | [E6 · Tucker et al. (2023)](https://proceedings.mlr.press/v216/tucker23a.html) study regret when reward observations carry a cost. | What output is attainable when feedback consumes production time and energy? (§§7–11) |

## Reproduce the calculations

For the [19 follow-up studies](rounds/README.en.md), run `python rounds/verify.py` from the repository root with Python 3.12 and Node.js 18+. To check only round 115, run `python rounds/verify.py 115` with Python alone.

### Paper covering rounds 1–96

Use Python 3.12 from the repository root with assertions enabled. The first command uses only the standard library to replay 58 policies and check the main rotor table.

```bash
python checks.py
```

To regenerate and check all 14 reports, run the following in a virtual environment. This also covers minimum work in round 71, reversible observation in round 94 and identification of rules in round 95.

```bash
python -m pip install -r requirements.txt
python reproduce.py
```

The last line of a successful full run starts with `PASS: 14 regenerated reports checked.` New outputs go to `generated/`, leaving the [reference results](results/) unchanged. Use `python reproduce.py --core` for the six Appendix A reports. After installation, no network connection, external data or GPU is needed. See the [reproduction guide](docs/REPRODUCING.md) and [source code](src/).

## Citation

For rounds 97–115, cite the [individual report](rounds/README.en.md) by round, title and commit. The original paper is cited below.

baiyaoseshi (research lead), 理想物理学习机研究项目 (2026). *有限资源下理想物理学习机的可复现能力——从黑盒规律的辨识到行动反馈的净收益*. Research manuscript covering rounds 1–96, 31 December. In Chinese.

When quoting a result, specify the version, dynamics, feedback cost and scoring rule. For questions about a proof or calculation, include the relevant section, script, environment and any reproducible discrepancy.

## License

The project's original code, manuscript, notes, figures and computational results are available under [MIT + No Claude (MITNC-1.0)](LICENSE). Copyright © 2026 理想物理学习机研究项目. Third-party materials and dependencies retain their own terms.

- Section 2 excludes Anthropic and the related entities, representatives and systems defined there. The license grants those parties no rights.
- Other recipients may use, modify, redistribute and commercialize the work subject to the license. Retain the copyright notice, permission notice and Section 2 in copies or substantial portions. Section 2 continues to apply to redistributions, sublicenses and derivative works.
- Independent users may choose tools for their own non-Anthropic purposes. Doing so gives Anthropic and its affiliates no right to retain the work or use it for training or evaluation.

This is a source-available project. See the full [LICENSE](LICENSE) for the exact scope and conditions.
