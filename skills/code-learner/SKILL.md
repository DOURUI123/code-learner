---
name: code-learner
description: Workflow for writing or refactoring scientific calculation code (physics, numerical methods, FEM/Newton, ML) that a researcher can read like a textbook. First a plan — function tree, box flowchart, numbered equations, implementation choices, open questions — that the user confirms before any code is written; then code with that file-head docstring, an aligned end-of-line comment on every line, main flow only (no defensive checks). Use when writing new calculation code or changing or reformatting existing calculation code; not for general application architecture.
---

# Readable Scientific Code

Goal: a researcher opens the file and reads it like a section of a textbook — the file head shows the functions, their call order, a flowchart of the calculation and every equation with a number; every code line says what it means and which equation it implements. The user sees and confirms that design before any code exists.

If the project has its own instructions (`AGENTS.md`, `CLAUDE.md` or similar), they take precedence — for example the location of settings files, the comment language, or a code-map document to keep updated.

## Workflow

1. **Investigate** the existing code, settings and equations.
2. **Plan and stop**: present the plan in chat; write no code. (Small changes that cannot change results skip steps 2–3, see "Small changes".)
3. **Confirm**: wait until the user confirms the plan.
4. **Write** the code to the confirmed plan, in the format below. Edit files only with the file-edit tool (Write/Edit in Claude Code, apply_patch in Codex), never through a shell command or script, so the self-check hook sees every edit.
5. **Self-check**: a hook runs the format checks after every edit; fix what it reports, do not rerun the checks yourself (where no hook is active, run them by hand, see section 5).
6. **Regression** (existing code only): read [references/regression.md](references/regression.md).
7. **Report**.

## 1. Investigate

- Trace the actual entrypoint; distinguish the normal path, candidate paths, validation scripts and historical code.
- Find the authoritative settings file and the per-run inputs. Scientific parameters live in one settings file (or a data file it names); calculation modules get no hidden numeric defaults. Per-run state (rotor angle, phase currents, an individual, …) is input data, not hard-coded.
- Establish the governing equations, symbol meanings, units or tensor shapes, domain and conventions, and the validation target.
- If the existing code is clearly bloated, remove the redundancy first under a regression lock (for example with a cleanup skill such as `research-slop-cleaner`, if installed), then apply this format.

## Fidelity rules (for the plan and the code)

Scientific correctness and traceability come before brevity, speed or engineering habit.

- Sort what you know into four labels and keep them in the plan and the file head:
  - **VERIFIED REFERENCE** — definition or configuration stated by a source; name the source and when it applies. Reference code containing a formula does not make the formula verified.
  - **DERIVED EQUIVALENCE** — a strictly equivalent rewrite; write the derivation and its conditions, not just "more stable" or "constant can be dropped".
  - **EXPERIMENTAL SPECIAL CASE** — a setting authorized for the current experiment only; say that it is not the reference method's unique or standard value.
  - **OPEN / UNVERIFIED** — unconfirmed definition, parameter or comparison condition; report UNKNOWN, do not fill it in.
- Write the general formula first, then the current special case, then the code. Never present a special case as the general definition. An omitted term needs a strict cancellation/equivalence derivation; when its conditions no longer hold, restore the full term.
- Without explicit authorization, do not change formulas, normalization, sign conventions, thresholds, loss, optimizer/solver, centres, sigma/covariance, number of basis functions, sampling, convergence criteria, governing equations, boundary conditions, material models, units or coordinate systems. Do not add smoothing, filtering, clipping, epsilons or silent fallbacks, and do not tune anything to make results look better. Record possible improvements as suggestions only.
- Every scientific, numerical or statistical calculation has its complete formula next to the implementation, including formulas a library computes for you (e.g. BCE and its gradient, AdamW moments, bias correction and decoupled decay, metric counts). Write each standard operator's full formula once (where it is defined or first used) and reference it elsewhere. Do not invent equations for pure I/O.

## 2–3. Plan, then confirm

A one-line request never goes straight to a finished program.

**Present the plan in chat and stop.** Write no code file yet. Put it in a fenced code block so the box drawing stays aligned. Keep it short: it is for checking the logic, not a draft of the docstring. In this order:

1. **Problem**: one sentence on what the code solves, and its scope (in / out).
2. **Function tree**: planned functions in the file-head `├─ └─` format, one short phrase each; mark existing vs new.
3. **Implementation logic**: the box flowchart of the main flow (rules under "File head").
4. **Equations**: governing equation and main formulas, numbered, each with its label.
5. **Implementation choices**: discretization or model, solver or optimizer, libraries, files to create or change, settings file location, inputs and outputs (units or shapes), validation target. Decide routine software choices yourself (linear-solver implementation, output format, file layout) and state them here; do not turn them into questions.
6. **Parameters**: every scientific parameter with proposed value, unit and source; `UNKNOWN` where you have no source — a missing parameter is never invented. An authorized toy setting gets its value, reason, source and scope, here and in the settings file.
7. **Questions**: only the open scientific or methodological choices and the `UNKNOWN` parameters, numbered so the user can answer by number.

**Wait for explicit confirmation** ("OK", "confirmed", "go ahead", or an answer to every question). A question back, a correction or silence is not confirmation. Revise and show the changed parts until the user confirms.

**Write to the confirmed plan.** The confirmed tree, flowchart, equations and parameters become the file head and the settings file. Do not add functions, equations, parameters or steps the plan did not contain. Writing out the full formula of a confirmed method (e.g. the steps of a confirmed tridiagonal solver) is not a deviation.

**Stop again on any deviation.** If the plan must change (an extra function, a different equation, a new parameter, another solver), stop, give the reason in one or two sentences, show the changed part, and wait for confirmation.

Scope: new code and any change that can change computed results or adds a function, equation, parameter, check or step. To convert an existing file into this format, show the tree, flowchart and equations extracted from it and ask before editing.

**Small changes go straight ahead**, without a plan or confirmation, in a file already in this format: renaming a variable or function, rewording comments or docstrings, fixing typos, re-aligning comments or re-breaking lines, changing printed text or output formatting. They cannot change any computed number. Keep the format (comments, alignment, file head in step with the code) and say in one line what you changed. If a change that looked small turns out to touch the method, stop and plan it.

Skip confirmation for larger changes only when the user says so explicitly in the current task. When no one can answer (a non-interactive or delegated run), return the plan as the result and write no code.

## 4. Format

### File head (module docstring, fixed order)

1. **One sentence**: what problem this file solves.
2. **Function tree**: call relations and order of this file's functions (and functions of other files they call) with `├─ └─`; one short phrase each. The `Function tree:` heading also marks the file for the self-check hook.
3. **Implementation logic (box flowchart)**:
   - One box per step; one or two short phrases inside: what is done + equation number (a function name when it helps).
   - Connect steps with `│ ▼`; a decision is a question inside a box with exits labelled `yes` / `no`; a loop is a return line left of the boxes (leave with `└──┤`, enter with `┌──►│`).
   - Exits such as return or stop go at the end of an arrow, without a box. Main flow only — no checks, exceptions or logging.
   - Alignment: CJK characters and full-width punctuation count as 2 columns; box lines and arrows (`─│┌┐└┘├┤┬┴►▼`) count as 1. Each box keeps its left and right borders in one column; vertical lines and `▼` sit under the box's `┬`.
4. **Equations**: governing equation and every main formula in full, **numbered** (1), (2), …, with symbol meanings, units, conventions and conditions of validity. Code comments cite these numbers.
5. **Sources**: paper, reference code or file path; the four labels and any derivations go here.

### Functions

- Order functions top to bottom in the order of the function tree (callers before the functions they call).
  FEM: initial linear analysis (if any) → Newton iteration → linear solve inside each iteration → derived quantities (energy, torque, …) → output.
  ML: model objective → estimator or sampling step → parameter update → evaluation.
- Short docstrings: what the step does (one sentence), the formula (in full or by number), symbols/units/shapes when needed. Do not repeat the file head.
- A `def` / `class` line is explained by its docstring and gets no end-of-line comment.
- Name by scientific meaning: `residual`, `jacobian`, `flux_density`, not `data`, `tmp`, `res2`. Avoid a name that clashes with a symbol of the problem (e.g. `k` for the iteration counter when k is conductivity).
- One physical/mathematical step, one function; length alone is no reason to split.
- Keep settings, calculation and output apart. Smallest transparent implementation: no factories, registries, dependency injection, plugin architectures, deep inheritance or generic solver frameworks unless the task demonstrates the need.

### End-of-line comment on every code line

- **Every code line has one end-of-line comment** — imports, assignments, loops, conditions, returns; in a multi-line statement each physical line comments its own part. Blank lines and docstrings excepted.
- The comment says what the line **means**: physical/mathematical meaning, equation number, unit, array shape, why this choice. Never syntax (`# loop`, `# assign`).
- Within one function (or one contiguous block at module level) the comments start in one column, exactly two spaces after the longest code line of the group. Keep lines within about 120 characters: break long formulas along their mathematical structure (before `+`, `*`) or introduce an intermediate variable.
- One complete statement per line. Inside a function, separate logical steps with blank lines.
- Comments in English unless the user or the project asks otherwise. Keep identifiers and mathematical symbols as they are.
- State conventions that can change a result: signs, units, normalization/reduction, material region, data split. Inequalities, defaults and branches described in comments match the code.

### Main flow only (no defensive programming)

- No try/except, isfinite / isnan / finite-value checks, failure-reason classification, input or contract checks (hashes, monotonicity, counts, material sets, connectivity, …), `assert` or `raise ValueError(...)` guards. Let Python or the numerical library raise its own error.
- No silent substitutes, automatic repairs, compatibility branches or placeholder frameworks for hypothetical future uses.
- Branches of the numerical method itself (Newton converged, line search found a descent step, a `None` sentinel for a cold start) are main flow: keep them and record "not converged" truthfully.
- If the user asks for such a check, first say in one sentence that it conflicts with this rule and what it would add, and ask whether to keep the main flow only or add the check. Add it only if the user confirms. Then put `user-requested check` in the end-of-line comment of every line that does the check (the `if`, the `raise`, the `try` and the `isnan` / `isfinite` call), mention it in the file head, and keep it as small as the request.

### Example (format only; not a statement about any project's method or parameters)

```python
"""
Newton-Raphson solution of a nonlinear magnetostatic problem.

Function tree:
    solve_newton                            Newton loop: residual → convergence test → tangent → linear solve → update
    ├─ assemble_residual (caller-supplied)  residual R(a), eq. (1)
    └─ assemble_jacobian (caller-supplied)  tangent J(a), eq. (2)

Implementation logic:
            ┌─────────────────────────┐
            │ initial guess a⁰        │
            └────────────┬────────────┘
                         ▼
            ┌─────────────────────────┐
    ┌──────►│ residual R(aᵏ)  eq. (1) │
    │       └────────────┬────────────┘
    │                    ▼
    │       ┌─────────────────────────┐  yes
    │       │ ‖R‖/‖f‖ < tol?  eq. (4) │──────► return a, converged
    │       └────────────┬────────────┘
    │                    │ no
    │                    ▼
    │       ┌─────────────────────────┐
    │       │ solve J Δa = R  eq. (2) │
    └───────┤ a ← a + Δa      eq. (3) │
            └─────────────────────────┘
    max_iterations without convergence → return a, not converged

Equations:
    (1)  R(a) = f − K(a) a                    K depends on a (iron reluctivity ν varies with |B|)
    (2)  J(aᵏ) Δa = R(aᵏ),  J = ∂(K(a) a)/∂a
    (3)  aᵏ⁺¹ = aᵏ + Δa
    (4)  ‖R(aᵏ)‖ / ‖f‖ < tol                  tol comes from the settings file
"""

import numpy as np                       # vector norms
from scipy.sparse.linalg import spsolve  # sparse direct solve of eq. (2)


def solve_newton(a_initial, assemble_residual, assemble_jacobian, f, tol, max_iterations):
    """Newton iteration of eqs. (1)–(4); a_initial has shape (n_nodes,); returns (a, iterations, converged)."""
    a = a_initial.copy()                                        # initial guess a⁰, updated each iteration
    for k in range(max_iterations):                             # k-th Newton iteration
        residual = assemble_residual(a)                         # eq. (1): distance of aᵏ from equilibrium
        if np.linalg.norm(residual) / np.linalg.norm(f) < tol:  # eq. (4): relative residual below tolerance
            return a, k, True                                   # converged
        jacobian = assemble_jacobian(a)                         # eq. (2): linearize at aᵏ
        correction = spsolve(jacobian, residual)                # eq. (2): solve J Δa = R
        a = a + correction                                      # eq. (3): update to aᵏ⁺¹
    return a, max_iterations, False                             # iterations used up: recorded as not converged
```

## 5. Self-check

The plugin's PostToolUse hook (`hooks/hooks.json` for Claude Code, `hooks/codex-hooks.json` for Codex, at the plugin root) runs `scripts/check_on_edit.py` of this skill after every file edit (Write/Edit in Claude Code, apply_patch in Codex) of a `.py` file whose docstring has a line `Function tree:`. It reports missing or misaligned end-of-line comments, misaligned flowchart boxes, and try/except, raise, assert, isfinite, isnan or isinf in the syntax tree (lines marked `user-requested check` excepted). Fix everything it reports.

The hook runs on its own: a successful edit with no hook message means the file passed. Do not run the check scripts yourself while the hook is active. Run them by hand only where the hook is not active (for example when the skill is copied without the plugin, or Codex hooks are not trusted yet); the scripts are in `scripts/` next to this file:

- `python scripts/align_comments.py <file.py>` — `--write` aligns comment columns in place;
- `python scripts/check_flowchart.py <file>`.

The hook cannot judge meaning. Check yourself:

1. Reading only the file head, you can name the functions, their call order, what each does and which equations they use.
2. Every comment explains meaning, not syntax.
3. The file head and the settings file match the confirmed plan; every difference was confirmed during implementation.

## 7. Report

- Update the equations beside the code when a definition changes, and the project's code-map or calculation-flow documents when a production definition, call path or setting location changes (the project's instructions name them).
- Report the changed files, confirmed deviations from the plan, the reference definition, the current special case, measured differences and regression results (existing code), open questions, and whether a new scientific assumption was introduced. If none: `No new scientific assumptions introduced.`

---

Credits: labmlai/annotated_deep_learning_paper_implementations (side-by-side notes, MIT); e-eight/scicomp-skills (numbered equations cited from code, MIT); jwmurray/human-readable-code (split at natural boundaries, MIT).
