"""
Fixture: a guard the user explicitly asked for is exempt from the no-defensive-code check; an unmarked isnan is not.

Function tree:
    relax    one damped update of x
"""

import numpy as np  # array arithmetic


def relax(x, omega):
    """Damped update x ← (1 − ω) x + ω x² (toy)."""
    if np.isnan(x).any():                     # user-requested check: stop on NaN input
        raise FloatingPointError("NaN in x")  # user-requested check: report it
    x_new = (1.0 - omega) * x + omega * x**2  # damped update
    bad = np.isinf(x_new)                     # unmarked finite-value check: must be reported
    return x_new, bad                         # updated value and flag
