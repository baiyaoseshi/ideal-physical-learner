# Learning under finite physical resources

[中文](README.md) · [Paper in Chinese (PDF)](paper/有限资源下理想物理学习机的可复现能力.pdf) · [Derivations](docs/REFERENCES.md) · [Reference outputs](results/) · [MITNC-1.0](LICENSE)

**When should a machine stop gathering evidence and devote the remaining time to production?**

This repository accompanies a research manuscript dated 31 December 2026. The paper studies an idealized machine that can transfer what it learned to new workpieces. Calibration, production and feedback all compete for the same station. Even a failed lift consumes the allotted time and energy.

## A worked example

Two unknown signs govern a rotor. In the stochastic model each dynamic workpiece independently reverses direction with probability 1/8. The controller can inspect selected outcomes at the end of a batch. Each of the following policies maximizes expected output under its own update restriction, using production feedback alone.

| Policy | Mean bits read | Both signs correct at the end | Expected good units |
| --- | ---: | ---: | ---: |
| One batch of feedback | 6 | 98.3948% | 176.2331 |
| A second batch only after conflicting evidence | 3.65625 | 97.4976% | **181.3103** |

Both policies spend 291 ticks and 507 energy units on every path. The adaptive policy reads one static and two dynamic outcomes first. It requests three additional observations only if the two dynamic outcomes disagree, which happens with probability 7/32. Usually the saved time permits another production batch. The final estimate is slightly less accurate, yet expected output increases by 5.08 units. The accuracy comparison is a supplemental calculation from the archived policy trees.

## Reproduce the results

Use Python 3.12 from the repository root. The first command replays the archived policies using the standard library alone. The next two commands install the numerical dependencies and regenerate all 14 reports. Use a fresh virtual environment.

```bash
python checks.py
python -m pip install -r requirements.txt
python reproduce.py
```

Run `python reproduce.py --core` to regenerate just the six Appendix A reports. Keep assertions enabled. The script uses a temporary directory for computation, compares new results with `results/` and writes verified outputs to `generated/`. It needs no external data or GPU. A successful full run ends with `PASS: 14 regenerated reports checked.` followed by the output location.

## Scope

The deterministic and stochastic scores are expectations. The uncertainty model takes the worst admissible path for each setting and then averages over four equally likely settings. Its reported 152 units correspond to guarantees of 154, 150, 154 and 150. The lowest of these is 150.

The rotor uses a known family of candidate laws and fixed operation prices. At baseline, the time and energy constraints reduce to the same inequality. A separate bistable-memory model studies independent time and jump-count constraints. These are model-specific results without hardware measurements. Policy replay verifies attainability. Optimality also relies on the analytic bounds and the exhaustive recurrence in the paper.

## License

The project's original code, manuscript, notes, figures and computational results are available under [MIT + No Claude (MITNC-1.0)](LICENSE). Copyright © 2026 理想物理学习机研究项目. Third-party materials and dependencies retain their own terms.

- Section 2 excludes Anthropic and the related entities, representatives and systems defined there. The license grants those parties no rights.
- Other recipients may use, modify, redistribute and commercialize the work subject to the license. Retain the copyright notice, permission notice and Section 2 in copies or substantial portions. Section 2 continues to apply to redistributions, sublicenses and derivative works.
- Independent users may choose tools for their own non-Anthropic purposes. Doing so gives Anthropic and its affiliates no right to retain the work or use it for training or evaluation.

This is a source-available project. See the full [LICENSE](LICENSE) for the exact scope and conditions.
