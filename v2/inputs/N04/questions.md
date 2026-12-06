# N04

Add the common instruction, the case conditions and exactly one question to each request.

All components are ideal. Node 0 is ground. Use only the supplied circuit representation and the stated initial conditions. Edges are instantaneous. No unshown load. Use seconds in equations and SI units in polynomial coefficients. Give numerical results to at least four significant digits. No external tools. Provide a concise, verifiable solution: relevant connections, governing equations, requested intermediate quantities, and final answers. A long narrative or hidden reasoning transcript is not requested.

Initially all capacitor voltages are zero. IN=6 V for 0<=t<1 ms, and IN=0 V for t>=1 ms. Both edges are ideal instantaneous steps. Define delta=t-1 ms for the falling-edge transient.

**Q1.** List the two endpoint net labels and value of every capacitor. Write the two zero-initial-condition Laplace-domain KCL equations at X and OUT, retaining a symbolic input U(s).

**Q2.** Calculate V_X(0+), V_OUT(0+), V_X(1 ms-), V_OUT(1 ms-), V_X(1 ms+), and V_OUT(1 ms+). Show which voltage remains continuous at the falling edge. Do not assume the high plateau has settled.

**Q3.** Derive H(s)=V_OUT(s)/V_IN(s). Give the piecewise output response before and after the falling edge, and evaluate V_OUT at 2 ms. Use delta=t-1 ms after the edge.

**Q4.** After the falling edge, does OUT initially settle upward or downward? Give its starting value, final value, natural pole, and V_OUT at 5 ms. Verify continuity of C1 voltage across the edge.
