"""
Settings for bratu_solver.py: every scientific and output parameter of the 1D Bratu solve.

All values were chosen by the researcher (plan confirmation, 2026-12-11).
"""

LAMBDA = 1.0          # λ in u'' + λ e^u = 0, dimensionless; must be < λ_c ≈ 3.5138 for a solution to exist
N_INTERVALS = 100     # N grid intervals on [0, 1], h = 1/N, eq. (2); N−1 interior unknowns
NEWTON_TOL = 1e-10    # Newton stops when ‖δ‖∞ < NEWTON_TOL, eq. (5)
NEWTON_MAX_ITER = 20  # k_max: Newton iterations before recording "not converged", eq. (5)
THETA_TOL = 1e-14     # fixed-point iteration for θ stops when |θ_next − θ| < THETA_TOL, eq. (6b)
PRINT_EVERY = 10      # print every 10th grid node in the result table
