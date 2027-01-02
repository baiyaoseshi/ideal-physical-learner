# Research notes and reproduction guide · Rounds 97–115

[Project home](../README.en.md) · [中文目录](README.md) · [Paper covering rounds 1–96](../paper/有限资源下理想物理学习机的可复现能力.pdf) · [MITNC-1.0](../LICENSE)

**When does experience save work, and when does it slow a learner down?** These 19 follow-up studies vary the operators a machine can use, the feedback it receives and the components it can reach. They account for the cost of trials, memory and updates. The reports and interactive demos are in Chinese. The paper covers rounds 1–96.

## Three places to start

- [Swap the operands and the search can get much harder](notes/105.md). On a 256-state parity task with sufficient depth, reversing the arguments of one variant multiplication rule changes the worst-case number of one-bit improvement tests from 2 to 254. The bound depends on the allowed queries and modifications.
- [Learning the direction can still leave too little time to move the load](notes/114.md). Eight paddles form pairs through local forces. Frequent changes of partner waste opportunities while contacts settle. Long runs with the same partner limit how far experience can travel.
- [A fixed rule can still offer no shortcut](notes/115.md). If two devices differ by a permutation and polarity changes, past successes narrow the search for new programs. With a uniformly sampled fixed bijection, all unused answers remain equally likely.

## Reports and code

| 97 | [Integer-state bits and routing work between two chips](notes/97.md) | [Notes](code/ideal_learner_97_109/round97.md) · [JS](code/ideal_learner_97_109/round97.js) |
| 98 | [Choosing an operator when the hardware has a cost](notes/98.md) | [Notes](code/ideal_learner_97_109/round98.md) · [JS](code/ideal_learner_97_109/round98.js) |
| 99 | [Can tuning an operator improve learning?](notes/99.md) | [Notes](code/ideal_learner_97_109/round99.md) · [JS](code/ideal_learner_97_109/round99.js) |
| 100 | [Rewiring a fixed stock of components](notes/100.md) | [Notes](code/ideal_learner_97_109/round100.md) · [JS](code/ideal_learner_97_109/round100.js) |
| 101 | [Inferring carry rules from successful circuits](notes/101.md) | [Notes](code/ideal_learner_97_109/round101.md) · [JS](code/ideal_learner_97_109/round101.js) |
| 102 | [Training networks with alternative multiplication rules](notes/102.md) | [Notes](code/ideal_learner_97_109/r102.md) · [JS](code/ideal_learner_97_109/r102.js) |
| 103 | [Exact backward messages without differentiation](notes/103.md) | [Notes](code/ideal_learner_97_109/r103.md) · [JS](code/ideal_learner_97_109/r103.js) |
| 104 | [Minimum feedback for multivalued and continuous states](notes/104.md) | [Notes](code/ideal_learner_97_109/r104.md) · [JS](code/ideal_learner_97_109/r104.js) |
| 105 | [When repeated one-bit comparisons suffice](notes/105.md) | [Notes](code/ideal_learner_97_109/r105.md) · [JS](code/ideal_learner_97_109/r105.js) |
| 106 | [Learning to change several components together](notes/106.md) | [Notes](code/ideal_learner_97_109/r106.md) · [JS](code/ideal_learner_97_109/r106.js) |
| 107 | [Choosing a new pair of components from prior trials](notes/107.md) | [Notes](code/ideal_learner_97_109/r107.md) · [JS](code/ideal_learner_97_109/r107.js) |
| 108 | [What a restricted chip can learn and what a second chip adds](notes/108.md) | [Notes](code/ideal_learner_97_109/r108.md) · [JS](code/ideal_learner_97_109/r108.js) |
| 109 | [Storing weights, rewiring connections or compiling a rule](notes/109.md) | [Notes](code/ideal_learner_97_109/r109.md) · [JS](code/ideal_learner_97_109/r109.js) |
| 110 | [Inference speed, stability and continual updates](notes/110.md) | [Python](code/ideal_learner_110/r110.py) · [JSON](code/ideal_learner_110/results.json) |
| 111 | [When to compile a rule and when to revert](notes/111.md) | [Python](code/ideal_learner_111/r111.py) · [JSON](code/ideal_learner_111/results.json) |
| 112 | [A single stroke stores a state, computes and moves a load](notes/112.md) | [Python](code/ideal_learner_112/r112.py) · [JSON](code/ideal_learner_112/results.json) · [Demo](demos/112.html) |
| 113 | [Learning to cooperate through local forces](notes/113.md) | [Python](code/ideal_learner_113/r113.py) · [JSON](code/ideal_learner_113/results.json) · [Demo](demos/113.html) |
| 114 | [When movable contacts outperform fixed connections](notes/114.md) | [Python](code/ideal_learner_114/r114.py) · [JSON](code/ideal_learner_114/results.json) · [Demo](demos/114.html) |
| 115 | [Can past experience speed up the search for a new operator?](notes/115.md) | [Python](code/ideal_learner_115/r115.py) · [JSON](code/ideal_learner_115/results.json) · [Demo](demos/115.html) |

## Reproduce the results

Run these commands at the repository root. Use Python 3.12 and Node.js 18 or later. The scripts use standard libraries and require no data downloads. Node.js is optional if you only run rounds 110–115.

```bash
python rounds/verify.py 115
python rounds/verify.py 104 105 --verbose
python rounds/verify.py
```

- Rounds 97–109 run the JavaScript programs. Round 102 includes gradient checks, a four-corner training experiment and the default suite. The runner checks the scripts’ pass markers through round 105. For rounds 106–109 it checks exit status and selected output fields. Use `--verbose` to compare the full output with the accompanying notes.
- Rounds 110–115 run each script with `--check .` and compare regenerated data with the reference files in place. Preserve the directory structure and LF line endings. Round 111 imports the round 110 implementation. Round 115 uses the [Jot interpreter](code/jot_operators.py).
- A successful full run ends with `PASS | 21 runs over 19 rounds`. This checks the implementations. Each report states the assumptions behind its proofs.
- Open the downloaded HTML files for [112](demos/112.html), [113](demos/113.html), [114](demos/114.html) or [115](demos/115.html) in a browser to try the interactive demos. GitHub displays the source. Individual replays illustrate behavior and have a different scope from exhaustive or distributional results.

## Contributions and scope

[baiyaoseshi](https://github.com/baiyaoseshi) led the research, proposed the bit model, variant carry rules and built-in operators, and asked how a single stroke could store, compute and act. ChatGPT and Codex assisted with modeling, derivations, code, verification and editing. The reports identify related work, including background on [interpolation](notes/102.md), [signed graphs and copying dynamics](notes/113.md) and [Jot encoding](notes/115.md).

These studies use idealized models. Resource prices and timing are assumptions of each experiment. No physical device was measured. Please cite the round, report title, version or commit and relevant assumptions when using a result.