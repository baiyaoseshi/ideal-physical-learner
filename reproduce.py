# SPDX-FileCopyrightText: 2026 理想物理学习机研究项目
# SPDX-License-Identifier: LicenseRef-MITNC-1.0

"""Rebuild the selected experiments in isolation, then verify the new JSON."""
import argparse
import json
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
from checks import verify

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "src"
REF = ROOT / "results"
CORE = ("policy96", "pair96", "verify96", "probe96", "game96", "heat96")
EXTRA = ("frontier71", "adaptive94", "bound94", "learning95",
         "policy95", "check95", "flow95", "set95")
INPUTS = ("spin_fixed58.json", "spin_theory70.json")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def compare(actual, expected, loc):
    """Exact structural comparison except for floating point roundoff."""
    if isinstance(expected, dict) and isinstance(actual, dict):
        if actual.keys() != expected.keys():
            raise ValueError(f"{loc}: key mismatch {actual.keys() ^ expected.keys()}")
        for k, value in expected.items():
            compare(actual[k], value, f"{loc}.{k}")
    elif isinstance(expected, list) and isinstance(actual, list):
        if len(actual) != len(expected):
            raise ValueError(f"{loc}: lengths differ")
        for i, (a, b) in enumerate(zip(actual, expected)):
            compare(a, b, f"{loc}[{i}]")
    elif isinstance(expected, float) and isinstance(actual, (int, float)):
        if not math.isclose(actual, expected, rel_tol=1e-8, abs_tol=1e-8):
            raise ValueError(f"{loc}: {actual!r} vs {expected!r}")
    elif type(actual) is not type(expected) or actual != expected:
        raise ValueError(f"{loc}: {str(actual)[:100]} vs {str(expected)[:100]}")


def check_report(path):
    a, b = read(path), read(REF / path.name)
    # A different NumPy build may give a different Monte Carlo realization.
    if path.stem in ("spin_verify96", "spin_check95"):
        main = path.stem == "spin_verify96"
        key = "numerical" if main else "numerical_experiment"
        sample, ref = a.pop(key), b.pop(key)
        for field in ("seed", "campaigns"):
            compare(sample[field], ref[field], key + "." + field)
        mean = sample["mean" if main else "observed_mean"]
        target = 742647 / 4096 if main else 1353 / 8
        se = ref["standard_error" if main else "se"]
        if not math.isfinite(mean) or abs(mean - target) > 6 * se:
            raise ValueError(f"{key}: simulated mean outside six reference SEs")
        print(f"  Simulation mean {mean:.6f}, exact value {target:.6f}")
    compare(a, b, path.name)


def supplements(tmp):
    def data(key):
        return read(tmp / f"spin_{key}.json")

    thermal = data("frontier71")
    work = [thermal["time_only_work"], thermal["activity_only_work"],
            thermal["cases"][1]["work"]]
    if not work[2] > max(work[:2]):
        raise ValueError("Table 1: missing strict gap")
    print("Table 1 (kBT):", "  ".join(f"{v:.9f}" for v in work))
    fixed = data("bound94")["arbitrary_decoder"]["best_means"]["D"]
    adaptive = data("adaptive94")["scores"]["adaptive12"]["D"]["mean"]
    compare([fixed, adaptive], ["99/16", "403/64"], "section 5.2")
    jump = data("flow95")["binary_jump"]
    compare([jump["thresholds"]["9/10"]["readings"], jump["memory_states_for_89_intervals"]],
            [90, 57], "section 6.2")
    scores = data("check95")["K24_totals"]
    compare([scores[law]["FG"] for law in "DPU"], ["198", "1353/8", "140"], "calibration")
    print("Sections 5.2, 6.2 and calibration cross-check passed.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core", action="store_true", help="run only the six Appendix A scripts")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Assertions must be enabled. Unset PYTHONOPTIMIZE and remove -O.")
    tasks = CORE if args.core else CORE + EXTRA
    with tempfile.TemporaryDirectory(prefix="iplm-") as td:
        tmp = Path(td)
        if not args.core:
            for item in INPUTS:
                shutil.copyfile(SOURCE / item, tmp / item)
        for name in tasks:
            script = "spin_" + name + ".py"
            shutil.copyfile(SOURCE / script, tmp / script)
        for i, name in enumerate(tasks, 1):
            script = tmp / f"spin_{name}.py"
            print(f"[{i:02}/{len(tasks)}] {script.name}", flush=True)
            result = subprocess.run(
                [sys.executable, "-B", "-X", "utf8", script.name], cwd=tmp,
                stdout=subprocess.PIPE, text=True, encoding="utf-8")
            if result.returncode:
                print(result.stdout[-1800:], file=sys.stderr)
                raise SystemExit(f"{script.name} failed, exit code {result.returncode}.")
            check_report(script.with_suffix(".json"))
        verify(tmp)
        if not args.core:
            supplements(tmp)
        dest = ROOT / "generated"
        dest.mkdir(exist_ok=True)
        for name in tasks:
            filename = f"spin_{name}.json"
            shutil.copyfile(tmp / filename, dest / filename)
        print(f"PASS: {len(tasks)} regenerated reports checked. Outputs in generated/.")


if __name__ == "__main__":
    main()
