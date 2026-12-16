# N07

Add the common instruction, the case conditions and exactly one question to each request.

All components are ideal. Node 0 is ground. Use only the supplied circuit representation and the stated initial conditions. Edges are instantaneous. No unshown load. Use seconds in equations and SI units in polynomial coefficients. Give numerical results to at least four significant digits. No external tools. Provide a concise, verifiable solution: relevant connections, governing equations, requested intermediate quantities, and final answers. A long narrative or hidden reasoning transcript is not requested.

IN steps from 0 V to 6 V at t=0 and remains there. Both capacitors have zero initial voltage. The measured output is D(t)=V_X(t)-V_OUT(t), using an ideal infinite-impedance differential voltmeter.

**Q1.** List the two endpoint net labels and value of every capacitor. Write the two zero-initial-condition Laplace-domain KCL equations at X and OUT, retaining a symbolic input U(s).

**Q2.** Calculate V_X(0+), V_OUT(0+), V_X(infinity), V_OUT(infinity), D(0+) and D(infinity). State capacitor continuity constraints.

**Q3.** Derive H_D(s)=D(s)/V_IN(s), D(t), and D(1 ms). State all internal natural poles, including multiplicity. Which modes are present in this measured step response? Explain any disappearance.

**Q4.** Change only the initial conditions to V_X(0-)=1 V and V_OUT(0-)=0 V, retaining the 6 V step. Derive D(t) and D(1 ms). Can the zero-state transfer function alone predict this response? Justify with the initial-condition term.
