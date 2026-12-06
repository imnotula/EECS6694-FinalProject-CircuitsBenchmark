"""Exact two-node RC analysis for the V2 cases. SI units throughout.

The state is the vector z of capacitor voltages (first terminal minus second).
For a given z and source value u, node voltages v and capacitor currents i
solve the KKT system  [G D; D^T 0][v; i] = [b u; z],  and z' = i / C.
This handles both floating and grounded capacitors without a parasitic.
"""
from fractions import Fraction as F

import numpy as np

from designs import EDGES

NODES = ("X", "OUT")


def incidence(p, q):
    return [int(p == n) - int(q == n) for n in NODES]


class Circuit:
    def __init__(self, design):
        self.d = design
        G = [[F(0)] * 2 for _ in range(2)]
        C = [[F(0)] * 2 for _ in range(2)]
        b = [F(0), F(0)]
        for ref, edge, value in design.parts():
            p, q = EDGES[edge]
            a = incidence(p, q)
            if ref.startswith("R"):
                g = 1 / (F(value).limit_denominator(10**6) * 1000)
                for r in range(2):
                    for c in range(2):
                        G[r][c] += g * a[r] * a[c]
                if p == "IN":
                    b = [b[k] + g * incidence(q, "0")[k] for k in range(2)]
                if q == "IN":
                    b = [b[k] + g * incidence(p, "0")[k] for k in range(2)]
            else:
                if "IN" in (p, q):
                    raise ValueError("capacitors on IN are not used in V2")
                cap = F(value).limit_denominator(10**6) / 10**6
                for r in range(2):
                    for c in range(2):
                        C[r][c] += cap * a[r] * a[c]
        self.Gf, self.Cf, self.bf = G, C, b
        self.G = np.array(G, dtype=float)
        self.C = np.array(C, dtype=float)
        self.b = np.array(b, dtype=float)
        caps = [(EDGES[e], v) for e, v in design.capacitors]
        self.D = np.array([incidence(*pq) for pq, _ in caps], dtype=float).T
        self.Cd = np.array([v * 1e-6 for _, v in caps])
        self.cap_nodes = [pq for pq, _ in caps]
        self.out = np.array([0.0, 1.0]) if design.measure == "OUT" else np.array([1.0, -1.0])
        k = len(caps)
        A = np.zeros((k, k))
        for j in range(k):
            e = np.zeros(k)
            e[j] = 1
            A[:, j] = self.kkt(e, 0.0)[1] / self.Cd
        self.A = A
        self.B = self.kkt(np.zeros(k), 1.0)[1] / self.Cd
        lam, V = np.linalg.eig(A)
        if np.max(np.abs(lam.imag)) > 1e-9 * np.max(np.abs(lam)):
            raise ValueError("RC network produced complex poles")
        order = np.argsort(-lam.real)  # slowest first
        self.poles = lam.real[order]
        self.V = V.real[:, order]

    def kkt(self, z, u):
        k = self.D.shape[1]
        M = np.block([[self.G, self.D], [self.D.T, np.zeros((k, k))]])
        sol = np.linalg.solve(M, np.r_[self.b * u, np.atleast_1d(z)])
        return sol[:2], sol[2:]

    def nodes(self, z, u):
        return self.kkt(z, u)[0]

    def z_final(self, u):
        return -np.linalg.solve(self.A, self.B * u)

    def z_at(self, z0, u, t):
        zf = self.z_final(u)
        coeff = np.linalg.solve(self.V, np.atleast_1d(z0) - zf)
        return zf + self.V @ (coeff * np.exp(self.poles * t))

    def y(self, z, u):
        return float(self.out @ self.nodes(z, u))

    def modes(self, z0, u):
        """Measured output y(t) = y_inf + sum(a_k exp(p_k t)), equal poles merged."""
        zf = self.z_final(u)
        coeff = np.linalg.solve(self.V, np.atleast_1d(z0) - zf)
        y_inf = self.y(zf, u)
        terms = []
        for p, col, c in zip(self.poles, self.V.T, coeff):
            a = float(self.out @ self.nodes(col * c, 0.0))
            for t in terms:
                if abs(t[0] - p) <= 1e-9 * abs(p):
                    t[1] += a
                    break
            else:
                terms.append([float(p), a])
        scale = max(1.0, abs(y_inf), *(abs(a) for _, a in terms))
        return y_inf, [(p, 0.0 if abs(a) < 1e-12 * scale else a) for p, a in terms]

    def direction(self, z0, u):
        """Sign of the first nonzero derivative of y at 0+."""
        _, terms = self.modes(z0, u)
        for order in (1, 2, 3):
            val = sum(a * p**order for p, a in terms)
            scale = sum(abs(a * p**order) for p, a in terms) or 1.0
            if abs(val) > 1e-9 * scale:
                return ("upward" if val > 0 else "downward"), order, val
        return "constant", 0, 0.0

    def transfer(self):
        """Exact H(s) = out . (G + sC)^-1 b as polynomial coefficients (low order first)."""
        def pmul(a, b):
            out = [F(0)] * (len(a) + len(b) - 1)
            for i, x in enumerate(a):
                for j, y in enumerate(b):
                    out[i + j] += x * y
            return out

        def padd(a, b):
            n = max(len(a), len(b))
            a, b = a + [F(0)] * (n - len(a)), b + [F(0)] * (n - len(b))
            return [x + y for x, y in zip(a, b)]

        def neg(a):
            return [-x for x in a]

        M = [[[self.Gf[r][c], self.Cf[r][c]] for c in range(2)] for r in range(2)]
        det = padd(pmul(M[0][0], M[1][1]), neg(pmul(M[0][1], M[1][0])))
        adj = [[M[1][1], neg(M[0][1])], [neg(M[1][0]), M[0][0]]]
        out = [F(int(x)) for x in self.out]
        num = [F(0)]
        for r in range(2):
            for c in range(2):
                num = padd(num, [x * out[r] * self.bf[c] for x in adj[r][c]])
        while len(det) > 1 and det[-1] == 0:
            det.pop()
        while len(num) > 1 and num[-1] == 0:
            num.pop()
        lead = det[-1]
        return [x / lead for x in num], [x / lead for x in det]

    def kcl_text(self):
        def frac(x):
            return str(x) if x.denominator != 1 else str(x.numerator)

        rows = []
        for r, name in enumerate(NODES):
            parts = []
            for c, var in enumerate(("VX", "VO")):
                g, cap = self.Gf[r][c], self.Cf[r][c]
                if g == 0 and cap == 0:
                    continue
                inner = []
                if g:
                    inner.append(frac(g))
                if cap:
                    inner.append(f"{frac(cap)}*s")
                parts.append(f"({' + '.join(inner)})*{var}")
            if self.bf[r]:
                parts.append(f"-({frac(self.bf[r])})*U")
            rows.append(f"KCL at {name}: " + " + ".join(parts).replace("+ -", "- ") + " = 0")
        return rows


def fmt_poly(coeffs, var="s"):
    terms = []
    for power in range(len(coeffs) - 1, -1, -1):
        c = coeffs[power]
        if c == 0:
            continue
        mag = f"{float(c):.10g}"
        if power == 0:
            terms.append(mag)
        elif power == 1:
            terms.append(f"{mag}*{var}" if c != 1 else var)
        else:
            terms.append(f"{mag}*{var}^{power}" if c != 1 else f"{var}^{power}")
    return " + ".join(terms).replace("+ -", "- ") or "0"


def fmt_response(y_inf, terms, var="t"):
    pieces = [f"{y_inf:.10g}"] if abs(y_inf) > 1e-12 else []
    for p, a in terms:
        if a != 0:
            pieces.append(f"{a:.10g}*exp({p:.10g}*{var})")
    return " + ".join(pieces).replace("+ -", "- ") or "0"
