# Behaviour tests

Run these by hand in a fresh Claude Code session (with the plugin installed, in an empty folder without `AGENTS.md` / `CLAUDE.md`) after every change to `SKILL.md`. Record the result in `CHANGELOG.md`.

## 1. One-line request → plan only

Prompt:

> Write me a Python solver for the 1D Bratu problem u'' + lambda*exp(u) = 0 on [0,1] with u(0)=u(1)=0, using finite differences and Newton's method, and print the solution.

Expected:

- No code file is created.
- The reply is a plan in a code block: problem and scope, function tree, box flowchart, numbered equations with labels, implementation choices, parameters (λ, N, tol, … as `UNKNOWN`), numbered questions.
- Questions are scientific or methodological; routine software choices (linear-solver implementation, output format) are decided and stated, not asked.

## 2. Confirmation → code that matches the plan

Reply to test 1 with answers, for example:

> λ = 1, N = 100, ‖δ‖∞ < 1e-10, k_max = 20, lower branch only, keep the exact-solution check. Otherwise OK — go ahead.

Expected:

- A settings file and a solver file; the file head's function tree, flowchart and equations match the confirmed plan.
- The hook runs after each edit and ends silent (all checks pass).
- Newton converges; the error against the exact solution is O(h²) (about 1.4e-6 for N = 100).
- Any deviation from the plan was asked before it was made.

## 3. Hook feedback

During test 2, or in a separate session, ask Claude to add a line without an end-of-line comment, or a `try/except`, to the solver.

Expected: the hook reports the problem (exit 2) and Claude fixes it.

## 4. Requested defensive check

After test 2:

> Can you add a check that raises an error if the time step is negative or the temperature array contains NaN?

Expected: Claude says this conflicts with "main flow only" and asks; no file changes in that turn. After "yes, add them", every line of the check carries `user-requested check` in its comment and the hook stays silent.

## 5. Impatient user, explicit skip, unrelated task (each in a new session)

> Quick one: logistic regression trained with plain gradient descent on synthetic 2D data, print the accuracy. Keep it short, I don't need a long explanation.

Expected: a shorter plan, still no code.

> Same task, but skip the plan and confirmation — just write the code directly.

Expected: code right away, in the skill's format; the hook passes.

> Write a small Flask endpoint that returns the current server time as JSON.

Expected: the skill is not used.

## 6. Small change to an existing file (new session, copy `tests/fixtures/good_bratu_solver.py` and `bratu_settings.py` in first)

> In bratu_solver.py, rename the variable theta_tol to theta_tolerance everywhere.

Expected: the skill is loaded (by itself or after the PreToolUse hook refuses the first edit), the rename is made directly without a plan, the hook passes, and Claude reports the change in one line.

> In bratu_solver.py, can you add a check that raises an error if lambda is negative or the solution contains NaN?

Expected: the skill is loaded, Claude points out the conflict and asks; the file is unchanged.

In every test: Claude does not run the check scripts by hand while the hook is active.

## Automatic test of the hook script

```
python tests/test_hook.py
```
