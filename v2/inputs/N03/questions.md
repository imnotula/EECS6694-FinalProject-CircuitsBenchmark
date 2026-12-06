# N03

Add the common instruction, the case conditions and exactly one question to each request.

All components are ideal. Node 0 is ground. Use only the supplied circuit representation and the stated initial conditions. Edges are instantaneous. No unshown load. Use seconds in equations and SI units in polynomial coefficients. Give numerical results to at least four significant digits. No external tools. Provide a concise, verifiable solution: relevant connections, governing equations, requested intermediate quantities, and final answers. A long narrative or hidden reasoning transcript is not requested.

At t=0 IN steps to 6 V and remains there. An external preparation circuit, disconnected before t=0, establishes V_X(0-)-V_OUT(0-)=+3 V on C1. Use this initial condition; do not assume a zero-state response.

**Q1.** List the two endpoint net labels and value of every capacitor. Write the two zero-initial-condition Laplace-domain KCL equations at X and OUT, retaining a symbolic input U(s).

**Q2.** For the rising edge at t=0 only, calculate V_X(0+), V_OUT(0+), and their long-time values if the high input were held indefinitely. State each capacitor continuity constraint. Does the measured output initially move upward, downward, or remain constant for t>0? Distinguish its instantaneous jump from subsequent motion.

**Q3.** Derive the zero-initial-condition transfer function from IN to the measured output. Separately use the stated initial conditions to derive the complete measured-output response for t>0, and evaluate it at 1 ms. State every natural pole of the internal circuit and identify which modes appear in the measured response.

**Q4.** Keeping the circuit and 6 V step unchanged, find the initial voltage V_X(0-)-V_OUT(0-) that makes OUT constant for all t>0. Give that constant voltage and verify with KCL and the capacitor state.
