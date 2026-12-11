"""
Finite-difference + Newton solution of the 1D Bratu problem u'' + λ e^u = 0, u(0) = u(1) = 0 (lower branch).

Function tree:
    main                         read settings → solve → exact reference → print
    ├─ build_grid                nodes x_i = i·h, h = 1/N, eq. (2)
    ├─ solve_newton              Newton loop, eqs. (4)–(5)
    │  ├─ residual               F(u), eq. (2)
    │  ├─ jacobian_bands         the three diagonals of J(u), eq. (3)
    │  └─ solve_tridiagonal      Thomas algorithm for J δ = −F, eqs. (4a)–(4b)
    ├─ exact_theta               lower root θ of eq. (6b), fixed-point iteration
    ├─ exact_solution            u(x_i), eq. (6a)
    └─ print_results             table x_i, u_h, u, |error|; max error eq. (7); Newton iterations

Implementation logic:
            ┌──────────────────────────────────┐
            │ settings: λ, N, tol, k_max       │
            └────────────────┬─────────────────┘
                             ▼
            ┌──────────────────────────────────┐
            │ grid x_i = i·h, h = 1/N  eq. (2) │
            │ initial guess u⁰ = 0             │
            └────────────────┬─────────────────┘
                             ▼
            ┌──────────────────────────────────┐
    ┌──────►│ residual F(uᵏ)           eq. (2) │
    │       │ Jacobian J(uᵏ)           eq. (3) │
    │       └────────────────┬─────────────────┘
    │                        ▼
    │       ┌──────────────────────────────────┐
    │       │ solve J δ = −F           eq. (4) │
    │       │ uᵏ⁺¹ = uᵏ + δ            eq. (4) │
    │       └────────────────┬─────────────────┘
    │                        ▼
    │       ┌──────────────────────────────────┐
    └──no───┤ ‖δ‖∞ < tol?              eq. (5) │  k = k_max → stop, report not converged
            └────────────────┬─────────────────┘
                             │ yes
                             ▼
            ┌──────────────────────────────────┐
            │ exact θ, u(x_i)          eq. (6) │
            │ error ‖u_h − u‖∞         eq. (7) │
            └────────────────┬─────────────────┘
                             ▼
            print x_i, u_h, u, error; iterations

Equations:
    (1)  u''(x) + λ e^{u(x)} = 0,   0 < x < 1,   u(0) = u(1) = 0
         λ > 0 dimensionless. Two solutions for 0 < λ < λ_c ≈ 3.513830719, one at λ_c, none above.
    (2)  F_i(u) = (u_{i−1} − 2 u_i + u_{i+1}) / h² + λ e^{u_i} = 0,   i = 1..N−1
         u_0 = u_N = 0,   x_i = i·h,   h = 1/N.   Central difference, truncation error O(h²).
    (3)  J = ∂F/∂u is tridiagonal:
         J_{i,i} = −2/h² + λ e^{u_i},   J_{i,i−1} = J_{i,i+1} = 1/h²
    (4)  J(uᵏ) δ = −F(uᵏ),   uᵏ⁺¹ = uᵏ + δ
         Thomas algorithm for a tridiagonal system with sub-diagonal a_i, diagonal b_i,
         super-diagonal c_i, right-hand side d_i (i = 0..n−1, a_0 and c_{n−1} unused):
    (4a)   forward sweep:  m_i = b_i − a_i c'_{i−1}   (m_0 = b_0, c'_{−1} = d'_{−1} = 0)
                           c'_i = c_i / m_i,   d'_i = (d_i − a_i d'_{i−1}) / m_i
    (4b)   back substitution:  δ_{n−1} = d'_{n−1},   δ_i = d'_i − c'_i δ_{i+1}
         No pivoting; Gaussian elimination of a tridiagonal matrix written out.
    (5)  converged when ‖δ‖∞ < tol;  after k_max iterations without this: "not converged"
    (6a) u(x) = −2 ln[ cosh((x − ½) θ/2) / cosh(θ/4) ]
    (6b) θ = √(2λ) cosh(θ/4);   the smaller root gives the lower branch
         Fixed point θ ← √(2λ) cosh(θ/4) from θ = 0; contracts at the lower root because
         its slope √(2λ)/4 · sinh(θ/4) < 1 there. Stop when |θ_next − θ| < θ_tol.
    (7)  e_∞ = max_i |u_h(x_i) − u(x_i)|,   expected O(h²)

Sources and labels:
    (1)      VERIFIED REFERENCE: problem as stated by the researcher; λ_c ≈ 3.513830719 is the standard
             literature value (e.g. Ascher, Mattheij & Russell, "Numerical Solution of Boundary Value
             Problems for ODEs"; Boyd's Bratu papers).
    (2)      VERIFIED REFERENCE: standard second-order central difference (e.g. LeVeque 2007, ch. 2).
    (3)      DERIVED EQUIVALENCE: exact partial derivatives of (2), no approximation.
    (4)      VERIFIED REFERENCE: Newton's method; (4a)–(4b) the standard Thomas algorithm.
    (5)      EXPERIMENTAL SPECIAL CASE: criterion and tol = 1e-10, k_max = 20 chosen by the researcher.
    (6a,6b)  VERIFIED REFERENCE (same sources as (1)) and DERIVED EQUIVALENCE by substitution:
             with s = (x − ½)θ/2,  u'' = −(θ²/2) sech² s  and  λ e^u = λ cosh²(θ/4) sech² s,
             so (1) holds iff θ²/2 = λ cosh²(θ/4), i.e. (6b); u(0) = u(1) = 0 since cosh is even.
    u⁰ = 0   EXPERIMENTAL SPECIAL CASE: initial guess that selects the lower branch; not the only choice.
    All parameter values: bratu_settings.py.
"""

import numpy as np
import bratu_settings as settings  # λ, N, tol, k_max, θ_tol, print stride


def build_grid(n_intervals):
    """Uniform grid of eq. (2): returns nodes x_i = i·h (shape (N+1,)) and spacing h = 1/N."""
    h = 1.0 / n_intervals               # grid spacing h = 1/N, eq. (2)
    x = np.arange(n_intervals + 1) * h  # nodes x_0 = 0, ..., x_N = 1, shape (N+1,)
    return x, h                         # grid and spacing


def residual(u_interior, h, lam):
    """Discrete residual F(u) of eq. (2) at the N−1 interior nodes; u_interior has shape (N−1,)."""
    u = np.concatenate(([0.0], u_interior, [0.0]))               # add Dirichlet values u_0 = u_N = 0, shape (N+1,)
    second_difference = (u[:-2] - 2.0 * u[1:-1] + u[2:]) / h**2  # (u_{i−1} − 2u_i + u_{i+1}) / h² ≈ u''(x_i), eq. (2)
    return second_difference + lam * np.exp(u_interior)          # F_i = discrete u'' + λ e^{u_i}, eq. (2)


def jacobian_bands(u_interior, h, lam):
    """The three diagonals of the tridiagonal Jacobian J = ∂F/∂u, eq. (3); each has shape (N−1,)."""
    n_unknowns = u_interior.size                       # N−1 interior unknowns
    diagonal = -2.0 / h**2 + lam * np.exp(u_interior)  # J_{i,i} = −2/h² + λ e^{u_i}, eq. (3)
    sub_diagonal = np.full(n_unknowns, 1.0 / h**2)     # J_{i,i−1} = 1/h², eq. (3); entry 0 unused
    super_diagonal = np.full(n_unknowns, 1.0 / h**2)   # J_{i,i+1} = 1/h², eq. (3); last entry unused
    return sub_diagonal, diagonal, super_diagonal      # bands a, b, c of eq. (4a)


def solve_tridiagonal(sub_diagonal, diagonal, super_diagonal, rhs):
    """Thomas algorithm, eqs. (4a)–(4b): solve the tridiagonal system (a, b, c) δ = d; all shapes (n,)."""
    n = rhs.size                                                           # number of unknowns n
    super_reduced = np.empty(n)                                            # c'_i of eq. (4a)
    rhs_reduced = np.empty(n)                                              # d'_i of eq. (4a)
    super_reduced[0] = super_diagonal[0] / diagonal[0]                     # c'_0 = c_0 / b_0, eq. (4a)
    rhs_reduced[0] = rhs[0] / diagonal[0]                                  # d'_0 = d_0 / b_0, eq. (4a)
    for i in range(1, n):                                                  # forward sweep over rows 1..n−1
        pivot = diagonal[i] - sub_diagonal[i] * super_reduced[i - 1]       # m_i = b_i − a_i c'_{i−1}, eq. (4a)
        super_reduced[i] = super_diagonal[i] / pivot                       # c'_i = c_i / m_i, eq. (4a)
        eliminated_rhs = rhs[i] - sub_diagonal[i] * rhs_reduced[i - 1]     # d_i − a_i d'_{i−1}, eq. (4a)
        rhs_reduced[i] = eliminated_rhs / pivot                            # d'_i = (d_i − a_i d'_{i−1}) / m_i, eq. (4a)

    solution = np.empty(n)                                                 # δ, shape (n,)
    solution[-1] = rhs_reduced[-1]                                         # δ_{n−1} = d'_{n−1}, eq. (4b)
    for i in range(n - 2, -1, -1):                                         # back substitution, rows n−2..0
        solution[i] = rhs_reduced[i] - super_reduced[i] * solution[i + 1]  # δ_i = d'_i − c'_i δ_{i+1}, eq. (4b)
    return solution                                                        # δ solving J δ = −F, eq. (4)


def solve_newton(u_initial, h, lam, tol, max_iterations):
    """Newton iteration of eqs. (4)–(5) on the interior unknowns; returns (u_interior, iterations, converged)."""
    u = u_initial.copy()                            # initial guess u⁰ (interior nodes)
    for k in range(1, max_iterations + 1):          # k-th Newton iteration
        F = residual(u, h, lam)                     # F(uᵏ), eq. (2)
        bands = jacobian_bands(u, h, lam)           # J(uᵏ) as (sub, main, super) diagonals, eq. (3)
        correction = solve_tridiagonal(*bands, -F)  # δ from J δ = −F, eqs. (4)–(4b)
        u = u + correction                          # uᵏ⁺¹ = uᵏ + δ, eq. (4)
        if np.max(np.abs(correction)) < tol:        # ‖δ‖∞ < tol, eq. (5)
            return u, k, True                       # converged after k iterations
    return u, max_iterations, False                 # k_max used up: not converged, eq. (5)


def exact_theta(lam, theta_tol):
    """Lower root of θ = √(2λ) cosh(θ/4), eq. (6b), by fixed-point iteration from θ = 0."""
    theta = 0.0                                                 # start θ = 0, below the lower root
    theta_next = np.sqrt(2.0 * lam) * np.cosh(theta / 4.0)      # first fixed-point step, eq. (6b)
    while abs(theta_next - theta) >= theta_tol:                 # stop when |θ_next − θ| < θ_tol, eq. (6b)
        theta = theta_next                                      # accept the step
        theta_next = np.sqrt(2.0 * lam) * np.cosh(theta / 4.0)  # θ ← √(2λ) cosh(θ/4), eq. (6b)
    return theta_next                                           # lower-branch θ


def exact_solution(x, theta):
    """Exact lower-branch solution u(x) of eq. (6a) at the nodes x."""
    return -2.0 * np.log(np.cosh((x - 0.5) * theta / 2.0) / np.cosh(theta / 4.0))  # eq. (6a)


def print_results(x, u_h, u_exact, lam, theta, iterations, converged, print_every):
    """Print every print_every-th node (x_i, u_h, u, |error|), the max error e_∞ of eq. (7) and Newton status."""
    error = np.abs(u_h - u_exact)                                       # |u_h(x_i) − u(x_i)| at all nodes
    print(f"lambda = {lam},  N = {x.size - 1},  theta = {theta:.16f}")  # λ, N intervals, θ of eq. (6b)
    print(f"Newton: {iterations} iterations, converged = {converged}")  # eq. (5) outcome
    print("%6s %20s %20s %12s" % ("x", "u_h", "u_exact", "|error|"))    # table header
    for i in range(0, x.size, print_every):                             # every print_every-th node, incl. x = 0 and 1
        row = (x[i], u_h[i], u_exact[i], error[i])                      # x_i, discrete u_h, exact u (6a), |error|
        print("%6.2f %20.14f %20.14f %12.4e" % row)                     # one table row
    print(f"max error e_inf = {np.max(error):.6e}")                     # e_∞ = max_i |u_h − u|, eq. (7)


def main():
    """Solve the Bratu problem with the settings of bratu_settings.py and compare with the exact solution."""
    x, h = build_grid(settings.N_INTERVALS)                     # grid of eq. (2)
    u_initial = np.zeros(settings.N_INTERVALS - 1)              # u⁰ = 0 at the interior nodes (selects the lower branch)
    u_interior, iterations, converged = solve_newton(           # Newton solve of eqs. (2)–(5)
        u_initial, h, settings.LAMBDA,                          # initial guess, spacing, λ
        settings.NEWTON_TOL, settings.NEWTON_MAX_ITER)          # tol and k_max of eq. (5)
    u_h = np.concatenate(([0.0], u_interior, [0.0]))            # full discrete solution with u_0 = u_N = 0, shape (N+1,)

    theta = exact_theta(settings.LAMBDA, settings.THETA_TOL)    # θ of eq. (6b)
    u_exact = exact_solution(x, theta)                          # exact u(x_i), eq. (6a)
    print_results(x, u_h, u_exact, settings.LAMBDA, theta,      # table and e_∞, eq. (7)
                  iterations, converged, settings.PRINT_EVERY)  # Newton status, print stride from settings


if __name__ == "__main__":  # run as a script
    main()                  # solve and print


def guard(x):
    """bad."""
    try:                         # x
        assert np.isfinite(x)    # x
    except AssertionError:       # x
        raise ValueError(x)      # x
