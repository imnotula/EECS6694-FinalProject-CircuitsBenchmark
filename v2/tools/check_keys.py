"""Independent check of v2/team/keys.json against the netlists (needs numpy + scipy).

Re-parses each inputs/N0x/circuit.cir, rebuilds G, C and b without physics.py,
and compares keys.json: transfer-function polynomials at complex test points,
internal poles, 0+ and held-high node voltages, and sample values at 1, 2 and
5 ms computed with scipy's matrix exponential. Run: python v2/tools/check_keys.py
"""
from fractions import Fraction as F
import json
from pathlib import Path
import sys

import numpy as np
from scipy.linalg import expm

V2 = Path(__file__).resolve().parents[1]
NODES = ("X", "OUT")
SUFFIX = {"k": 1e3, "u": 1e-6, "m": 1e-3, "n": 1e-9}


def value(tok):
    return float(tok[:-1]) * SUFFIX[tok[-1]] if tok[-1] in SUFFIX else float(tok)


def inc(p, q):
    return np.array([float(p == n) - float(q == n) for n in NODES])


def load(case):
    G, Cm, b = np.zeros((2, 2)), np.zeros((2, 2)), np.zeros(2)
    D, Cd = [], []
    for line in (V2 / "inputs" / case / "circuit.cir").read_text().splitlines()[1:]:
        f = line.split()
        if not f or f[0].startswith((".", "V")):
            continue
        p, q, x = f[1], f[2], value(f[3])
        a = inc(p, q)
        if f[0][0] == "R":
            G += np.outer(a, a) / x
            if p == "IN":
                b += inc(q, "0") / x
            if q == "IN":
                b += inc(p, "0") / x
        else:
            Cm += x * np.outer(a, a)
            D.append(a)
            Cd.append(x)
    return G, Cm, b, np.array(D).T, np.array(Cd)


def solver(G, b, D, Cd):
    k = D.shape[1]
    M = np.block([[G, D], [D.T, np.zeros((k, k))]])

    def kkt(z, u):
        s = np.linalg.solve(M, np.r_[b * u, z])
        return s[:2], s[2:]

    A = np.column_stack([kkt(np.eye(k)[j], 0)[1] / Cd for j in range(k)])
    B = kkt(np.zeros(k), 1)[1] / Cd

    def z_at(z0, u, t):
        zf = -np.linalg.solve(A, B * u)
        return zf + expm(A * t) @ (np.asarray(z0, float) - zf)

    return kkt, A, z_at


def poly(coeffs, s):
    return sum(float(F(c)) * s**i for i, c in enumerate(coeffs))


def main():
    keys = json.loads((V2 / "team" / "keys.json").read_text())
    bad = []

    def same(case, what, mine, key, rel=1e-6):
        if abs(mine - key) > max(1e-9, rel * abs(key)):
            bad.append(f"{case} {what}: recomputed {mine}, key {key}")

    for case, k in keys.items():
        G, Cm, b, D, Cd = load(case)
        kkt, A, z_at = solver(G, b, D, Cd)
        out = np.array([0.0, 1.0]) if k["measured_output"] == "V_OUT" else np.array([1.0, -1.0])
        u = k["input_high_V"]
        tf = k["transfer_function"]
        for s in (100.0, 1000.0, 2500j, 300 + 700j):
            mine = out @ np.linalg.solve(G + s * Cm, b)
            theirs = poly(tf["numerator_low_to_high"], s) / poly(tf["denominator_low_to_high_monic"], s)
            same(case, f"H({s})", abs(mine - theirs), 0.0)
        for name, mat in (("G", G), ("C", Cm)):
            keyed = np.array([[float(F(x)) for x in row] for row in k["Q1"][f"{name}_{'siemens' if name == 'G' else 'farad'}"]])
            same(case, f"{name} matrix", float(np.max(np.abs(keyed - mat))), 0.0)
        for i, (m, t) in enumerate(zip(sorted(np.linalg.eigvals(A).real), sorted(k["internal_poles_per_s"]))):
            same(case, f"pole {i}", m, t)
        z0 = {"N03": [3.0]}.get(case, [0.0] * len(Cd))
        v0p = kkt(np.array(z0), u)[0]
        same(case, "V_X(0+)", v0p[0], k["Q2"]["V_X_0plus"])
        same(case, "V_OUT(0+)", v0p[1], k["Q2"]["V_OUT_0plus"])
        if case == "N04":
            z1 = z_at(z0, u, 1e-3)
            same(case, "V_OUT(1ms-)", kkt(z1, u)[0][1], k["Q2"]["V_OUT_1ms_minus"])
            same(case, "V_OUT(1ms+)", kkt(z1, 0)[0][1], k["Q2"]["V_OUT_1ms_plus"])
            same(case, "V_OUT(2ms)", kkt(z_at(z1, 0, 1e-3), 0)[0][1], k["Q3"]["value_2ms"])
            same(case, "V_OUT(5ms)", kkt(z_at(z1, 0, 4e-3), 0)[0][1], k["Q4"]["value_5ms"])
            continue
        vinf = np.linalg.solve(G, b * u)
        same(case, "V_X(inf)", vinf[0], k["Q2"]["V_X_infinity"])
        same(case, "V_OUT(inf)", vinf[1], k["Q2"]["V_OUT_infinity"])
        same(case, "y(1ms)", out @ kkt(z_at(z0, u, 1e-3), u)[0], k["Q3"]["value_1ms"])
        if "value_5ms" in k["Q4"]:
            same(case, "y(5ms)", out @ kkt(z_at(z0, u, 5e-3), u)[0], k["Q4"]["value_5ms"])
        if "required_precharge_V" in k["Q4"]:
            zc = [k["Q4"]["required_precharge_V"]]
            for t in (1e-4, 1e-3, 5e-3):
                same(case, f"flat OUT at {t}s", out @ kkt(z_at(zc, u, t), u)[0], k["Q4"]["constant_OUT_V"])
        if "initial_cap_voltages" in k["Q4"]:
            zq = list(k["Q4"]["initial_cap_voltages"].values())
            same(case, "Q4 D(1ms)", out @ kkt(z_at(zq, u, 1e-3), u)[0], k["Q4"]["value_1ms"])
    if bad:
        print("\n".join(bad))
        sys.exit(1)
    print(f"{len(keys)} cases: keys.json agrees with an independent matrix-exponential solution.")


if __name__ == "__main__":
    main()
