#!/usr/bin/env python3
"""Transient simulation of the servo power wiring, as built and with proposed fixes.

    python3 electronics/wiring_sim.py          # prints the tables used in WIRING.md

The circuit is linear, so it is solved with a small fixed-step nodal solver
(trapezoidal rule, numpy only):

    buck regulator -- output cap --[supply pair]-- board rail (optional bulk cap)
        --[flying lead + connector + servo lead]-- servo (input cap, current step)   x2

Each wire pair is one series R and L for the whole loop (out and back). The ground
shift a servo sees on its signal input is the return half of the drop along its
own lead, since the XIAO's ground is tied to the board rail.

Every number below marked ASSUMED is not measured. Lengths are read off the photos
in photos/. Change them here when you have real values.
"""
import math

import numpy as np

MU0_PI = 0.4e-6                        # H/m
AWG = {20: (33.3e-3, 0.406e-3), 22: (52.9e-3, 0.322e-3), 26: (134e-3, 0.202e-3), 28: (213e-3, 0.160e-3)}


def pair(length_m, awg, spacing_m, contacts=0, contact_ohm=0.025):
    """Loop resistance and inductance of an out-and-back pair, plus contact resistance."""
    r_per_m, radius = AWG[awg]
    R = 2 * length_m * r_per_m + contacts * contact_ohm
    L = length_m * MU0_PI * (math.log(spacing_m / radius) + 0.25)
    return R, L


# ---- supply ----
V_SET = 6.0                            # buck output setpoint
BUCK = dict(R=0.05, L=10e-6)           # ASSUMED: how stiffly the regulator holds its output
C_BUCK = (470e-6, 0.05)                # ASSUMED: buck output capacitor (F, ESR ohm)

# ---- servos: stall current drawn as a step when a move starts ----
SERVOS = {                             # ASSUMED stall currents (typical for the class; not published)
    "yaw RDM090": dict(i_stall=2.5, lead=pair(0.30, 26, 1.3e-3)),   # servo's own lead: ASSUMED 30 cm, 26 AWG
    "pitch DM08YY": dict(i_stall=1.2, lead=pair(0.20, 28, 1.3e-3)),  # ASSUMED 20 cm, 28 AWG
}
C_SERVO = (10e-6, 0.2)                 # ASSUMED: capacitance inside each servo (F, ESR ohm)
RISE = 1e-6                            # ASSUMED: how fast the servo's driver switches the current on

# ---- the two wirings ----
AS_BUILT = dict(
    name="As built",
    supply=pair(0.15, 22, 8e-3, contacts=2, contact_ohm=0.005),   # 15 cm, 22 AWG, loose pair, screw terminals
    board=0.015,                                                  # rail, jumper and solder joints
    flying=pair(0.10, 28, 5e-3, contacts=2),                      # 10 cm jumper wires ending in Dupont pins
    bulk=None,
)
IMPROVED = dict(
    name="Improved",
    supply=pair(0.10, 20, 1.5e-3, contacts=2, contact_ohm=0.005),  # 10 cm, 20 AWG, twisted
    board=0.010,
    flying=pair(0.0, 28, 5e-3, contacts=2),                        # servo plugs into a header on the board
    bulk=[(1000e-6, 0.04), (10e-6, 0.005)],                        # electrolytic + ceramic at the header
)


class Circuit:
    """Nodal transient solver: resistors, inductors, capacitors with ESR, one voltage source, current sinks."""

    def __init__(self, dt):
        self.dt, self.n = dt, 0
        self.R, self.L, self.C, self.I = [], [], [], []
        self.vsrc = None

    def node(self):
        self.n += 1
        return self.n                   # node 0 is ground

    def solve(self, t_end, loads):
        """loads: {sink index: function(t) -> amps}. Returns times and node voltages."""
        dt, n = self.dt, self.n
        nl, nc = len(self.L), len(self.C)
        size = n + 1 + nl + nc + 1      # node voltages, inductor currents, cap branch currents, source current
        A = np.zeros((size, size))
        iL0, iC0, iV = n + 1, n + 1 + nl, n + 1 + nl + nc

        def stamp_g(a, b, g):
            A[a, a] += g; A[b, b] += g; A[a, b] -= g; A[b, a] -= g

        for a, b, r in self.R:
            stamp_g(a, b, 1 / r)
        for k, (a, b, r, l) in enumerate(self.L):       # series R-L branch, current a -> b
            j = iL0 + k
            A[a, j] += 1; A[b, j] -= 1
            A[j, a] += 1; A[j, b] -= 1; A[j, j] -= (r + 2 * l / dt)
        for k, (a, c, esr) in enumerate(self.C):        # cap + ESR from node a to ground
            j = iC0 + k
            A[a, j] += 1
            A[j, a] += 1; A[j, j] -= (esr + dt / (2 * c))
        a, v = self.vsrc
        A[a, iV] += 1; A[iV, a] += 1
        A[0, :] = 0; A[:, 0] = 0; A[0, 0] = 1           # ground
        Ainv = np.linalg.inv(A)

        steps = int(t_end / dt)
        x = np.zeros(size)
        vc = np.full(nc, v)                             # caps start charged, no current flowing
        x[1:n + 1] = v
        out = np.zeros((steps, n + 1))
        ts = np.arange(steps) * dt
        for s in range(steps):
            t = ts[s] + dt
            b = np.zeros(size)
            for k, (a_, b_, r, l) in enumerate(self.L):
                j = iL0 + k
                i_old = x[j]
                v_old = x[a_] - x[b_] - r * i_old
                b[j] = -(2 * l / dt) * i_old - v_old
            for k, (a_, c, esr) in enumerate(self.C):
                j = iC0 + k
                b[j] = vc[k] + dt / (2 * c) * x[j]
            b[iV] = v
            for idx, fn in loads.items():
                b[self.I[idx]] -= fn(t)
            b[0] = 0
            xn = Ainv @ b
            for k, (a_, c, esr) in enumerate(self.C):
                j = iC0 + k
                vc[k] += dt / (2 * c) * (x[j] + xn[j])
            x = xn
            out[s] = x[:n + 1]
        return ts, out


def build(w, dt=50e-9):
    c = Circuit(dt)
    src, a, bus = c.node(), c.node(), c.node()
    c.vsrc = (src, V_SET)
    c.L.append((src, a, BUCK["R"], BUCK["L"]))
    c.C.append((a, *C_BUCK))
    R, L = w["supply"]
    c.L.append((a, bus, R + w["board"], L))
    if w["bulk"]:
        for cap in w["bulk"]:
            c.C.append((bus, *cap))
    else:
        c.C.append((bus, 1e-9, 0.1))                    # stray capacitance only
    nodes = {}
    for name, s in SERVOS.items():
        n = c.node()
        R = w["flying"][0] + s["lead"][0]
        L = w["flying"][1] + s["lead"][1]
        c.L.append((bus, n, R, L))
        c.C.append((n, *C_SERVO))
        c.I.append(n)
        nodes[name] = (n, R, L)
    return c, bus, nodes


def step(i_stall, t0=20e-6):
    return lambda t: 0.0 if t < t0 else min(1.0, (t - t0) / RISE) * i_stall


def run(w, moving):
    """One or both servos start a move. Returns the metrics for each servo."""
    c, bus, nodes = build(w)
    names = list(SERVOS)
    loads = {names.index(n): step(SERVOS[n]["i_stall"]) for n in moving}
    ts, v = c.solve(3e-3, loads)
    res = {"bus_min": v[:, bus].min(), "bus_end": v[-1, bus]}
    for name, (n, R, L) in nodes.items():
        drop = v[:, bus] - v[:, n]                      # across this servo's whole lead loop
        res[name] = dict(v_min=v[:, n].min(), v_end=v[-1, n],
                         gnd_peak=np.abs(drop).max() / 2, gnd_end=drop[-1] / 2,
                         lead_R=R, lead_L=L)
    return res


def main():
    for w in (AS_BUILT, IMPROVED):
        print(f"\n== {w['name']} ==")
        print(f"supply pair: {w['supply'][0] * 1000:.0f} mohm, {w['supply'][1] * 1e6:.2f} uH loop")
        for name, s in SERVOS.items():
            R = w["flying"][0] + s["lead"][0]
            L = w["flying"][1] + s["lead"][1]
            print(f"{name} lead loop: {R * 1000:.0f} mohm, {L * 1e6:.2f} uH")
        for moving in (["yaw RDM090"], ["pitch DM08YY"], list(SERVOS)):
            r = run(w, moving)
            print(f"-- moving: {', '.join(moving)}")
            print(f"   board rail: dips to {r['bus_min']:.2f} V, settles at {r['bus_end']:.2f} V")
            for name in SERVOS:
                m = r[name]
                tag = "moving" if name in moving else "idle  "
                print(f"   {name:13s} {tag}: supply dips to {m['v_min']:.2f} V, settles {m['v_end']:.2f} V; "
                      f"signal-ground shift peak {m['gnd_peak'] * 1000:.0f} mV, settled {m['gnd_end'] * 1000:.0f} mV")


def breakdown(w, name="yaw RDM090"):
    """Where the steady drop comes from when one servo draws its stall current."""
    s = SERVOS[name]
    i = s["i_stall"]
    parts = [("regulator droop", BUCK["R"]), ("supply pair + terminals", w["supply"][0]), ("board rail and jumpers", w["board"]),
             ("flying leads + Dupont pins", w["flying"][0]), ("servo's own lead", s["lead"][0])]
    print(f"\n{w['name']}: steady drop with {name} at {i} A")
    for label, r in parts:
        print(f"   {label:28s} {r * 1000:4.0f} mohm  {i * r * 1000:4.0f} mV")
    print(f"   {'total':28s} {sum(r for _, r in parts) * 1000:4.0f} mohm  {i * sum(r for _, r in parts) * 1000:4.0f} mV")


if __name__ == "__main__":
    breakdown(AS_BUILT)
    breakdown(IMPROVED)
    # same wiring with only the capacitors added, to separate their effect from the shorter leads
    only_caps = dict(AS_BUILT, name="As built + capacitors", bulk=IMPROVED["bulk"])
    r0, r1 = run(AS_BUILT, list(SERVOS)), run(only_caps, list(SERVOS))
    print(f"\nBoth moving, lowest rail voltage: as built {r0['bus_min']:.2f} V, with capacitors only {r1['bus_min']:.2f} V")
    main()
