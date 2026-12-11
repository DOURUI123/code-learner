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

## Automatic test of the hook script

```
python tests/test_hook.py
```
