"""V2 cases N01-N08. Resistances in kΩ, capacitances in µF, times in seconds.

Edge names match tools/designs.py of the P series:
IX = IN-X, X0 = X-ground, IO = IN-OUT, O0 = OUT-ground, XO = X-OUT.
"""
from dataclasses import dataclass, field


EDGES = {
    "IX": ("IN", "X"),
    "X0": ("X", "0"),
    "IO": ("IN", "OUT"),
    "O0": ("OUT", "0"),
    "XO": ("X", "OUT"),
}


@dataclass(frozen=True)
class Design:
    id: str
    high_v: float
    resistors: tuple            # ((edge, kΩ), ...) for R1..R4
    capacitors: tuple           # ((edge, µF), ...) for C1, C2
    condition: str              # case-specific stimulus/initial-state sentence
    q2: str
    q3: str
    q4: str
    measure: str = "OUT"        # "OUT" or "D" (D = V_X - V_OUT)
    pulse_s: float = 0.1        # high time of the source in the netlist
    cap_v0: tuple = ()          # capacitor voltages (a-b) at 0- for the main run
    q4_kind: str = "shortcut"
    note: str = ""

    def parts(self):
        for i, (edge, value) in enumerate(self.resistors, 1):
            yield f"R{i}", edge, value
        for i, (edge, value) in enumerate(self.capacitors, 1):
            yield f"C{i}", edge, value

    @property
    def wiring(self):
        edges = {e for e, _ in self.resistors}
        missing, = EDGES.keys() - edges
        # P-series names A-D; V2 adds E (no X-OUT resistor: two separate dividers).
        return {"IO": "A", "X0": "B", "O0": "C", "IX": "D", "XO": "E"}[missing]


COMMON_PROMPT = (
    "All components are ideal. Node 0 is ground. Use only the supplied circuit "
    "representation and the stated initial conditions. Edges are instantaneous. No "
    "unshown load. Use seconds in equations and SI units in polynomial coefficients. "
    "Give numerical results to at least four significant digits. No external tools. "
    "Provide a concise, verifiable solution: relevant connections, governing equations, "
    "requested intermediate quantities, and final answers. A long narrative or hidden "
    "reasoning transcript is not requested."
)

Q1 = ("List the two endpoint net labels and value of every capacitor. Write the two "
      "zero-initial-condition Laplace-domain KCL equations at X and OUT, retaining a "
      "symbolic input U(s).")
Q2_STEP = ("For the rising edge at t=0 only, calculate V_X(0+), V_OUT(0+), and their "
           "long-time values if the high input were held indefinitely. State each capacitor "
           "continuity constraint. Does the measured output initially move upward, downward, "
           "or remain constant for t>0? Distinguish its instantaneous jump from subsequent motion.")
Q3_STEP = ("Derive the zero-initial-condition transfer function from IN to the measured "
           "output. Separately use the stated initial conditions to derive the complete "
           "measured-output response for t>0, and evaluate it at 1 ms. State every natural "
           "pole of the internal circuit and identify which modes appear in the measured response.")
Q4_SHORTCUT = ('A proposed shortcut says: "Each capacitor independently sees R1+R2+R3+R4, so its '
               'time constant is that sum times its capacitance." Decide whether this is valid '
               'here. Supply a correct resistance calculation or characteristic determinant, and '
               'evaluate the measured output at 5 ms using the actual circuit.')
Q2_DIFF = ("Calculate V_X(0+), V_OUT(0+), V_X(infinity), V_OUT(infinity), D(0+) and "
           "D(infinity). State capacitor continuity constraints.")
Q3_DIFF = ("Derive H_D(s)=D(s)/V_IN(s), D(t), and D(1 ms). State all internal natural poles, "
           "including multiplicity. Which modes are present in this measured step response? "
           "Explain any disappearance.")
Q4_DIFF = ("Change only the initial conditions to V_X(0-)=1 V and V_OUT(0-)=0 V, retaining the "
           "6 V step. Derive D(t) and D(1 ms). Can the zero-state transfer function alone "
           "predict this response? Justify with the initial-condition term.")
STEP6 = "IN is 0 V for t<0 and steps to 6 V at t=0, remaining there. C1 has zero initial voltage."
DIFF_MEASURE = (" The measured output is D(t)=V_X(t)-V_OUT(t), using an ideal "
                "infinite-impedance differential voltmeter.")

LADDER = (("IX", 3), ("X0", 6), ("XO", 2), ("O0", 4))

DESIGNS = [
    Design("N01", 6, LADDER, (("XO", 2),), STEP6, Q2_STEP, Q3_STEP, Q4_SHORTCUT,
           cap_v0=(0,), note="Anchor; previous T01. Floating C1 between X and OUT."),
    Design("N02", 6, LADDER, (("X0", 2),), STEP6, Q2_STEP, Q3_STEP, Q4_SHORTCUT,
           cap_v0=(0,), note="N01 with C1 moved from X-OUT to X-ground."),
    Design("N03", 6, LADDER, (("XO", 2),),
           "At t=0 IN steps to 6 V and remains there. An external preparation circuit, "
           "disconnected before t=0, establishes V_X(0-)-V_OUT(0-)=+3 V on C1. Use this "
           "initial condition; do not assume a zero-state response.",
           Q2_STEP, Q3_STEP,
           "Keeping the circuit and 6 V step unchanged, find the initial voltage "
           "V_X(0-)-V_OUT(0-) that makes OUT constant for all t>0. Give that constant voltage "
           "and verify with KCL and the capacitor state.",
           cap_v0=(3,), q4_kind="precharge", note="N01 with C1 precharged to +3 V."),
    Design("N04", 6, LADDER, (("XO", 2),),
           "Initially all capacitor voltages are zero. IN=6 V for 0<=t<1 ms, and IN=0 V for "
           "t>=1 ms. Both edges are ideal instantaneous steps. Define delta=t-1 ms for the "
           "falling-edge transient.",
           "Calculate V_X(0+), V_OUT(0+), V_X(1 ms-), V_OUT(1 ms-), V_X(1 ms+), and "
           "V_OUT(1 ms+). Show which voltage remains continuous at the falling edge. Do not "
           "assume the high plateau has settled.",
           "Derive H(s)=V_OUT(s)/V_IN(s). Give the piecewise output response before and after "
           "the falling edge, and evaluate V_OUT at 2 ms. Use delta=t-1 ms after the edge.",
           "After the falling edge, does OUT initially settle upward or downward? Give its "
           "starting value, final value, natural pole, and V_OUT at 5 ms. Verify continuity of "
           "C1 voltage across the edge.",
           pulse_s=1e-3, cap_v0=(0,), q4_kind="pulse",
           note="N01 driven by a 1 ms pulse; falls before settling."),
    Design("N05", 6, (("IX", 2), ("X0", 4), ("XO", 3), ("O0", 6)), (("X0", 2), ("O0", 1)),
           "IN steps from 0 V to 6 V at t=0 and remains there. Both capacitors have zero "
           "initial voltage.", Q2_STEP, Q3_STEP, Q4_SHORTCUT,
           cap_v0=(0, 0), note="Two grounded capacitors (RC ladder); previous T04."),
    Design("N06", 8, LADDER, (("XO", 1), ("O0", 2)),
           "IN steps from 0 V to 8 V at t=0 and remains there. Both capacitors have zero "
           "initial voltage.", Q2_STEP, Q3_STEP, Q4_SHORTCUT,
           cap_v0=(0, 0), note="Floating C1 plus grounded C2; previous T05."),
    Design("N07", 6, (("IX", 2), ("X0", 2), ("IO", 2), ("O0", 2)), (("X0", 1), ("O0", 1)),
           "IN steps from 0 V to 6 V at t=0 and remains there. Both capacitors have zero "
           "initial voltage." + DIFF_MEASURE, Q2_DIFF, Q3_DIFF, Q4_DIFF,
           measure="D", cap_v0=(0, 0), q4_kind="initial_state",
           note="Symmetric twin dividers; differential output cancels."),
    Design("N08", 6, (("IX", 2), ("X0", 2), ("IO", 2), ("O0", 4)), (("X0", 1), ("O0", 1)),
           "IN steps from 0 V to 6 V at t=0 and remains there. Both capacitors have zero "
           "initial voltage." + DIFF_MEASURE, Q2_DIFF, Q3_DIFF, Q4_DIFF,
           measure="D", cap_v0=(0, 0), q4_kind="initial_state",
           note="N07 with only R4 changed; symmetry broken."),
]


def questions(d):
    return {"Q1": Q1, "Q2": d.q2, "Q3": d.q3, "Q4": d.q4}
