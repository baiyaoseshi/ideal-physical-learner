# SPDX-FileCopyrightText: 2026 理想物理学习机研究项目
# SPDX-License-Identifier: LicenseRef-MITNC-1.0

"""Read-only checks for the six rotor experiment JSON files (standard library)."""

import json
from fractions import Fraction as Q
from itertools import product
from math import comb
from pathlib import Path


PRICES = {"1": (12, 21), "2": (6, 10), "3": (4, 7), "4": (3, 5), "6": (2, 3)}
WORLDS = [(s, g, s * g) for s, g in product((1, -1), repeat=2)]
ROUTES = ("blind", "cal", "live", "both")


def _equal(label, actual, expected):
    if actual != expected:
        raise ValueError(f"{label}: expected {expected}, got {actual}")


def _replay(tree, recorded, law, price, label):
    """Rebuild probabilities from the physical signs, without solver weights."""
    t, w = PRICES[price]
    stats = dict.fromkeys(("mean", "cal", "read", "batches", "ticks", "energy"), Q())
    identified = Q()
    reached = set()
    paths = 0

    def walk(key, world, mass, copies, n, p, q):
        nonlocal identified, paths
        node = tree["states"][key]
        reached.add(key)
        mask = node["mask"]
        trial = node["phase"] == "trial"
        flips = (0, 0, 0) if law == "D" else (0, Q(1, 8), Q(1, 8))
        if trial:
            _equal(label + " calibration", (sum(mask), node["batches"]), (1, 0))
            n += 1
        else:
            d = tuple(node["action"])
            _equal(label + " command", d in WORLDS, True)
            # Credit each batch before conditioning on its observations.
            success = sum(1 - f if a == b else f for a, b, f in zip(d, world, flips))
            stats["mean"] += mass * 3 * node["batches"] * success
            p += node["batches"]
            q += sum(mask)
        if not mask:
            ticks, energy = 3 + 12 * (n + p) + t * q, 3 + 21 * (n + p) + w * q
            _equal(label + " budget", ticks <= 291 and energy <= 507 and n + q <= 8, True)
            for k, value in zip(("cal", "read", "batches", "ticks", "energy"),
                                (n, q, p, ticks, energy)):
                stats[k] += mass * value
            identified += mass * (d == world)
            paths += copies
            return
        # Child keys give positive target counts in groups A, B and C.
        total = Q()
        for counts, child in node["children"].items():
            likelihood, multiplicity = Q(1), 1
            for size, pos, sign, f in zip(mask, map(int, counts), world, flips):
                errors = size - pos if sign == 1 else pos
                multiplicity *= comb(size, pos)
                likelihood *= f**errors * (1 - f)**(size - errors)
            prob = likelihood * multiplicity
            if prob:
                walk(child, world, mass * prob, copies * multiplicity, n, p, q)
                total += prob
        _equal(label + " probability", total, 1)

    for world in WORLDS:
        walk(tree["root"], world, Q(1, 4), 1, 0, 0, 0)
    _equal(label + " optimum", stats["mean"], Q(tree["total"]))
    stats.update(paths=paths, states=len(reached), failures=9 * stats["batches"] - stats["mean"])
    _equal(label + " states", len(reached), len(tree["states"]))
    for k, value in stats.items():
        _equal(f"{label} {k}", value, Q(recorded[k]))
    return identified, stats["mean"]


def verify(folder):
    """Check published values and replay certificates. Raise on any mismatch."""
    def load(name):
        path = Path(folder) / f"spin_{name}96.json"
        return json.loads(path.read_text(encoding="utf-8"))

    policy, pair, replay = map(load, ("policy", "pair", "verify"))
    _equal("prices", {c: tuple(v) for c, v in policy["costs"].items()}, PRICES)
    _equal("horizon", (policy["base_K"], pair["K"]), (24, 24))
    _equal("worlds", list(map(tuple, policy["worlds"])), WORLDS)
    _equal("U local checks", (pair["pair_local_tests"], pair["calibration_prefixes"]), (512, 156))

    # Section 11.1. The final column uses a mean of four worst-path guarantees.
    for c, expected in {
        "1": (198, "1353/8", 140),
        "2": ("405/2", "91449699/524288", "301/2"),
        "3": ("405/2", "742647/4096", 152),
        "4": ("405/2", "95651625/524288", "315/2"),
        "6": ("405/2", "3021387/16384", "315/2"),
    }.items():
        u = pair["costs"][c]
        scores = [policy["laws"][law][c]["totals"]["both"] for law in "DP"] + [u["both"]]
        _equal("price " + c, tuple(map(Q, scores)), tuple(map(Q, expected)))
        for mode in ("blind", "cal", "live", "mix"):
            row = u[mode]
            _equal(f"U {c} {mode}", Q(sum(row["by_world"]), 4), Q(row["total"]))

    # Table 3. The known-setting column follows from 24 fully informed batches.
    u = pair["costs"]["3"]
    _equal("U live", u["live"]["by_world"], [154, 150, 149, 149])
    _equal("U mix", u["mix"]["by_world"], [154, 150, 154, 150])
    for law, known, target in (
        ("D", 24 * 9, (108, 198, "405/2", "405/2", 216)),
        ("P", 24 * (3 + 6 * Q(7, 8)), (108, "1353/8", "742647/4096", "742647/4096", 198)),
        ("U", 24 * (3 + 2 * 2), (84, 140, "301/2", 152, 168)),
    ):
        if law == "U":
            values = [u[tag]["total"] for tag in ROUTES[:3]] + [u["both"]]
        else:
            values = [policy["laws"][law]["3"]["totals"][tag] for tag in ROUTES]
        _equal("Table 3 " + law, tuple(map(Q, values + [known])), tuple(map(Q, target)))
    print("Table 3, five prices and U guarantees passed.")

    metrics = {}
    for law in "DP":
        for c in PRICES:
            row = policy["laws"][law][c]
            for tag in (*ROUTES, "once"):
                tree = row["once"] if tag == "once" else row["policies"][tag]
                if tag != "once":
                    _equal(tag + " total", Q(tree["total"]), Q(row["totals"][tag]))
                key = (law, c, tag)
                metrics[key] = _replay(tree, replay["exact"][law][c][tag], law, c, str(key))
        for port in ("A", "B", "BC", "AB"):
            key = (law, "ports", port)
            metrics[key] = _replay(policy["ports"][port][law], replay["ports"][port][law],
                                   law, "3", str(key))
    _equal("replays", len(metrics), 58)
    print("58 policy replays passed.")
    for tag, name, acc, score in (
        ("once", "one update", Q(16121, 16384), Q(5774805, 32768)),
        ("live", "adaptive", Q(7987, 8192), Q(742647, 4096)),
    ):
        a, h = metrics["P", "3", tag]
        _equal(name, (a, h), (acc, score))
        print(f"P {name}: joint accuracy {float(a):.4%}, output {float(h):.6f}")

    probe, game, heat = map(load, ("probe", "game", "heat"))
    _equal("probe threshold", probe["U"]["first_strict"]["A"], 6)
    _equal("probe output", Q(probe["U"]["horizons"]["6"]["A"]), Q(75, 2))
    # The game reserves two ticks for initialisation and reset.
    for tag, mean, floor in (("no_read", "9/4", 1), ("read", "9/2", 1), ("all", "19/4", 2)):
        row = game["cases"]["31"][tag]
        _equal("game " + tag, (Q(row["average"]["mean"]), row["strict"]["floor"]), (Q(mean), floor))
    row = heat["P1"]["7"]
    gain = Q(row["NFT"]["score"]) - max(Q(row[k]["score"]) for k in ("NF", "NT"))
    _equal("heat mixed gain", gain, Q(397659959957842686657, 37778931862957161709568))
    _equal("heat crossover", (Q(row["strict_mix_gain"]), row["first_mix"]), (gain, 76))
    print("Probe, game and thermal-memory checks passed.")


if __name__ == "__main__":
    verify(Path(__file__).resolve().parent / "results")
