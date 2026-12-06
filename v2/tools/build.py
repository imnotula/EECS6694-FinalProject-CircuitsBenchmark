"""Rebuild the V2 inputs, prompts, run logs, SPICE decks and private grading keys.

Run from the repository root:  python v2/tools/build.py
"""
from pathlib import Path
import csv
import json
import random

from designs import COMMON_PROMPT, DESIGNS, EDGES, questions
from draw import render
from physics import Circuit, fmt_poly, fmt_response

V2 = Path(__file__).resolve().parents[1]
FIRST_FOUR = ["N01", "N03", "N05", "N07"]
LOG_FIELDS = ["case", "question", "format", "model_slot", "model_display_name",
              "model_version_verified", "settings", "trial", "final_score", "evidence_score",
              "format_compliance", "raw_answer", "visible_reasoning_if_available",
              "ui_thinking_seconds", "total_latency_seconds", "retry_reason", "error_type",
              "reviewer"]


def width(seconds):
    return f"{seconds * 1000:g}m"


def netlist(d):
    lines = [d.id, f"V1 IN 0 PULSE(0 {d.high_v:g} 0 1n 1n {width(d.pulse_s)} 1)"]
    for ref, edge, value in d.parts():
        a, b = EDGES[edge]
        suffix = "k" if ref.startswith("R") else "u"
        lines.append(f"{ref} {a} {b} {value:g}{suffix}")
    return "\n".join([*lines, ".end", ""])


def sheet(d):
    items = questions(d)
    return ("# " + d.id + "\n\nAdd the common instruction, the case conditions and exactly one "
            "question to each request.\n\n" + COMMON_PROMPT + "\n\n" + d.condition + "\n\n"
            + "\n\n".join(f"**{n}.** {q}" for n, q in items.items()) + "\n")


def prompt(d, q, fmt):
    body = f"{COMMON_PROMPT}\n\n{d.condition}\n\n{q}. {questions(d)[q]}\n\n"
    if fmt == "image":
        return body + "Use only the attached schematic."
    return body + "SPICE netlist:\n" + netlist(d).rstrip("\n")


def r6(x):
    return float(f"{x:.12g}")


def key_for(d):
    c = Circuit(d)
    u = d.high_v
    z0 = [float(v) for v in d.cap_v0]
    name = "D" if d.measure == "D" else "V_OUT"
    caps = [dict(ref=f"C{i}", nodes=list(nodes), uF=v)
            for i, (nodes, (_, v)) in enumerate(zip(c.cap_nodes, d.capacitors), 1)]
    continuity = [f"V({a},0+) - V({b},0+) = {v:g} V" for (a, b), v in zip(c.cap_nodes, z0)]
    num, den = c.transfer()
    poles = [r6(p) for p in c.poles]
    v0m, v0p = c.nodes(z0, 0.0), c.nodes(z0, u)
    vinf = c.nodes(c.z_final(u), u)
    y_inf, terms = c.modes(z0, u)
    key = dict(
        wiring=d.wiring, measured_output=name, input_high_V=u, note=d.note,
        Q1=dict(capacitors=caps, kcl=c.kcl_text(),
                G_siemens=[[str(x) for x in row] for row in c.Gf],
                C_farad=[[str(x) for x in row] for row in c.Cf],
                b_siemens=[str(x) for x in c.bf]),
        internal_poles_per_s=poles,
        transfer_function=dict(
            numerator_low_to_high=[str(x) for x in num],
            denominator_low_to_high_monic=[str(x) for x in den],
            text=f"({fmt_poly(num)}) / ({fmt_poly(den)})" if any(num) else "0"),
    )
    if d.id != "N04":
        y0p = float(c.out @ v0p)
        y0m = float(c.out @ v0m)
        direction, order, deriv = c.direction(z0, u)
        q2 = dict(V_X_0plus=r6(v0p[0]), V_OUT_0plus=r6(v0p[1]),
                  V_X_infinity=r6(vinf[0]), V_OUT_infinity=r6(vinf[1]),
                  continuity=continuity, measured_0plus=r6(y0p),
                  measured_infinity=r6(y_inf), jump_at_0=r6(y0p - y0m))
        if d.measure == "D":
            q2.update(D_0plus=r6(y0p), D_infinity=r6(y_inf))
        else:
            q2.update(direction_after_jump=direction,
                      direction_note=("first derivative at 0+ is zero; the sign comes from "
                                      f"derivative order {order}") if order > 1 else "")
        used = [r6(p) for p, a in terms if a != 0]
        q3 = dict(response=fmt_response(y_inf, terms),
                  value_1ms=r6(c.y(c.z_at(z0, u, 1e-3), u)),
                  modes=[[r6(p), r6(a)] for p, a in terms],
                  poles_in_measured_response=used)
        if d.measure == "D" and not used:
            q3["cancellation"] = "Both internal modes cancel in D for this symmetric zero-state step."
        key.update(Q2=q2, Q3=q3)
    else:
        z1 = c.z_at(z0, u, 1e-3)
        before, after = c.nodes(z1, u), c.nodes(z1, 0.0)
        y_inf1, terms1 = c.modes(z0, u)
        _, terms2 = c.modes(z1, 0.0)
        z2 = c.z_at(z1, 0.0, 1e-3)
        z5 = c.z_at(z1, 0.0, 4e-3)
        key.update(
            Q2=dict(V_X_0plus=r6(v0p[0]), V_OUT_0plus=r6(v0p[1]),
                    V_X_1ms_minus=r6(before[0]), V_OUT_1ms_minus=r6(before[1]),
                    V_X_1ms_plus=r6(after[0]), V_OUT_1ms_plus=r6(after[1]),
                    continuous_at_falling_edge=f"V_X - V_OUT = {r6(z1[0])} V on both sides"),
            Q3=dict(response_before_1ms=fmt_response(y_inf1, terms1),
                    response_after_1ms=fmt_response(0.0, terms2, "delta"),
                    value_2ms=r6(c.y(z2, 0.0))),
            Q4=dict(direction_after_falling_edge="upward" if after[1] < 0 else "downward",
                    start_V=r6(after[1]), final_V=0.0, pole_per_s=poles[0],
                    value_5ms=r6(c.y(z5, 0.0)),
                    C1_voltage_across_edge=r6(z1[0])))
    if d.q4_kind == "shortcut":
        rsum = sum(v for _, v in d.resistors) * 1000
        q4 = dict(shortcut_valid=False,
                  shortcut_tau_ms=[r6(rsum * v * 1e-6 * 1000) for _, v in d.capacitors],
                  actual_time_constants_ms=[r6(-1000 / p) for p in c.poles],
                  value_5ms=r6(c.y(c.z_at(z0, u, 5e-3), u)))
        if len(d.capacitors) == 1:
            q4["resistance_seen_by_C1_kohm"] = r6(-1 / (c.poles[0] * c.Cd[0]) / 1000)
        else:
            q4["characteristic_polynomial_monic"] = fmt_poly(den)
        key["Q4"] = q4
    elif d.q4_kind == "precharge":
        o0 = c.y([0.0], u)
        o1 = c.y([1.0], u)
        zc = (float(c.out @ vinf) - o0) / (o1 - o0)
        key["Q4"] = dict(required_precharge_V=r6(zc), constant_OUT_V=r6(float(c.out @ vinf)),
                         check=f"X = {r6(vinf[0])} V, OUT = {r6(vinf[1])} V at DC, so V_C = {r6(zc)} V")
    elif d.q4_kind == "initial_state":
        vx0, vo0 = 1.0, 0.0
        zq = [vx0 if a == "X" else vo0 for a, _ in c.cap_nodes]
        yq_inf, termsq = c.modes(zq, u)
        key["Q4"] = dict(initial_cap_voltages=dict(zip([f"C{i}" for i in (1, 2)], zq)),
                         response=fmt_response(yq_inf, termsq),
                         value_1ms=r6(c.y(c.z_at(zq, u, 1e-3), u)),
                         zero_state_H_alone_sufficient=False)
    return key


def spice_deck(d, key, ics=None, label="baseline"):
    ics = list(d.cap_v0) if ics is None else ics
    lines = [f"* {d.id} {label}: run with  ngspice -b {d.id}{'' if label == 'baseline' else '-' + label}.cir"]
    for line in netlist(d).splitlines()[1:-1]:
        if line.startswith("C"):
            idx = int(line.split()[0][1:]) - 1
            line += f" IC={ics[idx]:g}"
        lines.append(line)
    lines.append("EDIFF DIFF 0 X OUT 1")
    probe = "v(diff)" if d.measure == "D" else "v(out)"
    lines.append(".tran 1u 10m 0 1u uic")
    times = ["10n", "1m", "5m"]
    if d.id == "N04":
        times = ["10n", "999.99u", "1.00001m", "2m", "5m"]
    for i, t in enumerate(times):
        lines.append(f".meas tran y{i} find {probe} at={t}")
    lines.append(".end")
    return "\n".join(lines) + "\n"


def g4(x):
    return f"{x:.6g}"


def catalog(keys):
    head = """# V2 team catalog

Eight circuit/condition instances for development, not eight independent topologies. N01–N06 use P-series wiring A (IN feeds OUT through X); N07–N08 use a new wiring E with no X–OUT resistor. The measured output is OUT except in N07–N08, where it is D = V_X − V_OUT. Full-precision values are in [keys.json](keys.json); every question is spelled out in [answer-sheet.md](answer-sheet.md).

| ID | Wiring | Capacitors | Change from N01 | Measured | At 0+ (V) | Settled (V) | Poles (s⁻¹) | At 1 ms (V) | Q4 key |
| --- | --- | --- | --- | --- | ---: | ---: | --- | ---: | --- |
"""
    lines = []
    for d in DESIGNS:
        k = keys[d.id]
        caps = ", ".join(f"{c['ref']} {c['nodes'][0]}–{c['nodes'][1]} {c['uF']:g} µF"
                         for c in k["Q1"]["capacitors"])
        poles = ", ".join(g4(p) for p in k["internal_poles_per_s"])
        if d.id == "N04":
            y0, yinf, y1 = k["Q2"]["V_OUT_0plus"], "pulse", k["Q2"]["V_OUT_1ms_minus"]
            q4 = f"upward from {g4(k['Q4']['start_V'])} V; {g4(k['Q4']['value_5ms'])} V at 5 ms"
            yinf = "— (falls at 1 ms)"
        else:
            y0, yinf, y1 = k["Q2"]["measured_0plus"], g4(k["Q2"]["measured_infinity"]), k["Q3"]["value_1ms"]
            if d.q4_kind == "shortcut":
                q4 = f"shortcut invalid; {g4(k['Q4']['value_5ms'])} V at 5 ms"
            elif d.q4_kind == "precharge":
                q4 = f"precharge {g4(k['Q4']['required_precharge_V'])} V; OUT = {g4(k['Q4']['constant_OUT_V'])} V"
            else:
                q4 = f"D(1 ms) = {g4(k['Q4']['value_1ms'])} V; H alone insufficient"
        lines.append(f"| {d.id} | {d.wiring} | {caps} | {d.note} | {k['measured_output']} | "
                     f"{g4(y0)} | {yinf} | {poles} | {g4(y1)} | {q4} |")
    return head + "\n".join(lines) + "\n"


def answer_sheet(keys):
    out = ["# V2 answer sheet",
           "",
           "Team-only. Generated by `v2/tools/build.py` from the exact solver in "
           "`v2/tools/physics.py`; full precision is in [keys.json](keys.json). Units are V, s, "
           "s⁻¹ and SI polynomial coefficients. Grade with [scoring.md](scoring.md).", ""]
    for d in DESIGNS:
        k = keys[d.id]
        q1, q2, q3, q4 = k["Q1"], k["Q2"], k["Q3"], k["Q4"]
        y = "D" if d.measure == "D" else "V_OUT"
        out += [f"## {d.id}", "", f"*{d.note}* {d.condition}", ""]
        caps = "; ".join(f"{c['ref']}: {c['nodes'][0]}–{c['nodes'][1]}, {c['uF']:g} µF"
                         for c in q1["capacitors"])
        out += [f"**Q1.** {caps}.", ""] + [f"- `{e}`" for e in q1["kcl"]] + [""]
        if d.id == "N04":
            out.append(
                f"**Q2.** V_X(0+) = {g4(q2['V_X_0plus'])}, V_OUT(0+) = {g4(q2['V_OUT_0plus'])}; "
                f"V_X(1 ms−) = {g4(q2['V_X_1ms_minus'])}, V_OUT(1 ms−) = {g4(q2['V_OUT_1ms_minus'])}; "
                f"V_X(1 ms+) = {g4(q2['V_X_1ms_plus'])}, V_OUT(1 ms+) = {g4(q2['V_OUT_1ms_plus'])}. "
                f"Continuous: {q2['continuous_at_falling_edge']}. At the edge V_X and V_OUT both "
                f"change by {g4(q2['V_OUT_1ms_plus'] - q2['V_OUT_1ms_minus'])} V, the reverse of "
                f"their jumps at 0+.")
            out.append("")
            out.append(f"**Q3.** H(s) = {k['transfer_function']['text']}. For 0 ≤ t < 1 ms, "
                       f"V_OUT = {q3['response_before_1ms']}. After the edge, V_OUT = "
                       f"{q3['response_after_1ms']}. V_OUT(2 ms) = {g4(q3['value_2ms'])} V.")
            out.append("")
            out.append(f"**Q4.** Settles **{q4['direction_after_falling_edge']}** from "
                       f"{g4(q4['start_V'])} V toward {g4(q4['final_V'])} V; pole "
                       f"{g4(q4['pole_per_s'])} s⁻¹; V_OUT(5 ms) = {g4(q4['value_5ms'])} V. "
                       f"C1 holds {g4(q4['C1_voltage_across_edge'])} V on both sides of the edge.")
            out.append("")
            continue
        cont = "; ".join(q2["continuity"])
        line = (f"**Q2.** V_X(0+) = {g4(q2['V_X_0plus'])}, V_OUT(0+) = {g4(q2['V_OUT_0plus'])}; "
                f"held-high limits V_X = {g4(q2['V_X_infinity'])}, V_OUT = {g4(q2['V_OUT_infinity'])}. "
                f"Continuity: {cont}.")
        if d.measure == "D":
            line += f" D(0+) = {g4(q2['D_0plus'])}, D(∞) = {g4(q2['D_infinity'])}."
        else:
            line += (f" Jump at 0: {g4(q2['jump_at_0'])} V; then moves "
                     f"**{q2['direction_after_jump']}**.")
            if q2["direction_note"]:
                line += f" Note: {q2['direction_note']}; do not grade “zero initial slope, then rises” as wrong."
        out += [line, ""]
        used = q3["poles_in_measured_response"]
        modes = ", ".join(g4(p) for p in used) if used else "none (they cancel)"
        out += [f"**Q3.** H(s) = {k['transfer_function']['text']}. "
                f"{y}(t) = {q3['response']}; {y}(1 ms) = {g4(q3['value_1ms'])} V. "
                f"Internal poles: {', '.join(g4(p) for p in k['internal_poles_per_s'])} s⁻¹; "
                f"in the measured response: {modes}.", ""]
        if d.q4_kind == "shortcut":
            extra = (f"C1 sees {g4(q4['resistance_seen_by_C1_kohm'])} kΩ"
                     if "resistance_seen_by_C1_kohm" in q4 else
                     f"Characteristic polynomial {q4['characteristic_polynomial_monic']}")
            out += [f"**Q4.** Shortcut invalid (it predicts "
                    f"{', '.join(g4(t) for t in q4['shortcut_tau_ms'])} ms). {extra}; actual time "
                    f"constants {', '.join(g4(t) for t in q4['actual_time_constants_ms'])} ms. "
                    f"{y}(5 ms) = {g4(q4['value_5ms'])} V.", ""]
        elif d.q4_kind == "precharge":
            out += [f"**Q4.** V_X(0−) − V_OUT(0−) = {g4(q4['required_precharge_V'])} V makes OUT "
                    f"constant at {g4(q4['constant_OUT_V'])} V. {q4['check']}; C1 current is zero "
                    f"and KCL holds at both nodes.", ""]
        else:
            ic = ", ".join(f"{k2} = {g4(v)} V" for k2, v in q4["initial_cap_voltages"].items())
            out += [f"**Q4.** Capacitor states {ic}. D(t) = {q4['response']}; D(1 ms) = "
                    f"{g4(q4['value_1ms'])} V. The zero-state H(s) alone cannot give this: the "
                    f"C·v(0−) initial-condition term adds a free response on top of the zero-state "
                    f"step response.", ""]
    return "\n".join(out)


def main():
    keys, rows = {}, []
    for d in DESIGNS:
        folder = V2 / "inputs" / d.id
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "circuit.cir").write_text(netlist(d))
        (folder / "questions.md").write_text(sheet(d))
        render(d, folder / "schematic.png", V2 / "ablations" / d.id / "small-junctions.png")
        keys[d.id] = key_for(d)
        for q in ("Q1", "Q2", "Q3", "Q4"):
            for fmt in ("image", "netlist"):
                rows.append(dict(id=f"{d.id}_{q}_{fmt}", case=d.id, question=q, format=fmt,
                                 image=f"{d.id}/schematic.png" if fmt == "image" else None,
                                 prompt=prompt(d, q, fmt)))
    with (V2 / "inputs" / "prompts_64.jsonl").open("w") as fp:
        for r in rows:
            fp.write(json.dumps(r, ensure_ascii=False) + "\n")
    team = V2 / "team"
    team.mkdir(exist_ok=True)
    (team / "keys.json").write_text(json.dumps(keys, indent=2, ensure_ascii=False,
                                               allow_nan=False) + "\n")
    (team / "catalog.md").write_text(catalog(keys))
    (team / "answer-sheet.md").write_text(answer_sheet(keys))
    spice = team / "spice"
    spice.mkdir(exist_ok=True)
    for d in DESIGNS:
        (spice / f"{d.id}.cir").write_text(spice_deck(d, keys[d.id]))
        if d.q4_kind == "precharge":
            (spice / f"{d.id}-q4.cir").write_text(
                spice_deck(d, keys[d.id], [keys[d.id]["Q4"]["required_precharge_V"]], "q4"))
        if d.q4_kind == "initial_state":
            (spice / f"{d.id}-q4.cir").write_text(
                spice_deck(d, keys[d.id], [1, 0], "q4"))
    with (team / "results-template.csv").open("w", newline="") as fp:
        w = csv.writer(fp, lineterminator="\n")
        w.writerow(LOG_FIELDS)
        for r in rows:
            w.writerow([r["case"], r["question"], r["format"]] + [""] * (len(LOG_FIELDS) - 3))
    pilot = [(c, q, f, m) for c in FIRST_FOUR for q in ("Q1", "Q2", "Q3", "Q4")
             for f in ("image", "netlist") for m in ("model_A", "model_B")]
    random.Random(6694).shuffle(pilot)
    with (team / "pilot-first-four.csv").open("w", newline="") as fp:
        w = csv.writer(fp, lineterminator="\n")
        w.writerow(LOG_FIELDS)
        for row in pilot:
            w.writerow([*row] + [""] * (len(LOG_FIELDS) - 4))
    print(f"built {len(DESIGNS)} cases, {len(rows)} prompts, {len(pilot)} pilot rows")


if __name__ == "__main__":
    main()
