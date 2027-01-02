"""Reproduce rounds 97–115. Use python rounds/verify.py [ROUND ...] [--verbose]."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys

CODE = Path(__file__).resolve().parent / "code"
MARKERS = {
    106: ("offsets:", "example:", "hist:", "seeds:"),
    107: ("fixed:", "fees:", "0.511957730812", "2332"),
    108: ("closures", "alarms", "affine", "quadratic"),
    109: ("2621184", "16777216", "thresholds", "plasticity"),
}


def commands(n):
    if n >= 110:
        folder = CODE / f"ideal_learner_{n}"
        yield folder, [sys.executable, "-B", "-X", "utf8", f"r{n}.py", "--check", "."], ()
        return
    node = shutil.which("node")
    if not node:
        raise SystemExit("Rounds 97–109 require Node.js 18+ on PATH.")
    folder = CODE / "ideal_learner_97_109"
    cmd = [node, f"round{n}.js" if n <= 101 else f"r{n}.js"]
    if n == 102:
        yield folder, [*cmd, "--check"], ("PASS CHECK",)
        yield folder, [*cmd, "--corners"], ("PASS CORNERS",)
    yield folder, cmd, MARKERS.get(n, (f"PASS R{n}",))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("rounds", type=int, nargs="*", help="round numbers in 97–115")
    ap.add_argument("--verbose", action="store_true", help="also show program output")
    args = ap.parse_args()
    rounds = args.rounds or list(range(97, 116))
    if not all(97 <= r <= 115 for r in rounds):
        ap.error("rounds must be in 97–115")
    done = 0
    for n in rounds:
        for folder, cmd, markers in commands(n):
            print(f"Round {n} | {Path(cmd[0]).name} {' '.join(cmd[1:])}", flush=True)
            p = subprocess.run(cmd, cwd=folder, capture_output=True, encoding="utf-8",
                               errors="replace")
            missing = [s for s in markers if s not in p.stdout]
            if args.verbose or missing or p.returncode:
                print(p.stdout.rstrip())
            if p.stderr:
                print(p.stderr.rstrip(), file=sys.stderr)
            if missing or p.returncode:
                raise SystemExit(f"Round {n} failed (exit {p.returncode}, missing {missing})")
            done += 1
    print(f"PASS | {done} runs over {len(rounds)} rounds")


if __name__ == "__main__":
    main()
