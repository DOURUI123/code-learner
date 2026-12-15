# readable-scientific-code

A plugin for Claude Code and Codex for writing scientific calculation code (physics, numerical methods, FEM/Newton, ML) that a researcher can read like a section of a textbook. It contains one skill, **`code-learner`**, and a hook that checks its output.

It is a small workflow, not only a style guide:

1. **Plan first.** For a request such as "write a Newton solver for …", the agent (Claude or Codex) does not write code. It presents a plan — problem and scope, function tree, box flowchart, numbered equations with their source labels, implementation choices, parameters, and numbered questions — and stops.
   Small changes that cannot change any computed number (renames, comments, typos, alignment, output text) are made directly, without a plan.
2. **Confirm.** You correct the plan or answer the questions. Unknown parameters stay `UNKNOWN` until you give them; the agent does not invent values.
3. **Write to the plan.** The confirmed function tree, flowchart and equations become the file-head docstring. Every code line gets an aligned end-of-line comment that says what it means and which equation it implements. Only the main flow is kept: no try/except, finite-value checks or input guards. If you ask for such a check, the agent first points out the conflict and adds it only after you confirm.
4. **Check automatically.** A hook checks each edited file and sends problems back to the agent until the file passes.

Plans double as a record of the design: you see how the program is meant to work before any code exists.

## Example

```python
"""
Newton-Raphson solution of a nonlinear magnetostatic problem.

Function tree:
    solve_newton                            Newton loop: residual → convergence test → tangent → linear solve → update
    ├─ assemble_residual (caller-supplied)  residual R(a), eq. (1)
    └─ assemble_jacobian (caller-supplied)  tangent J(a), eq. (2)

Implementation logic:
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

Equations:
    (1)  R(a) = f − K(a) a
    ...
"""

    residual = assemble_residual(a)                         # eq. (1): distance of aᵏ from equilibrium
    if np.linalg.norm(residual) / np.linalg.norm(f) < tol:  # eq. (4): relative residual below tolerance
        return a, k, True                                   # converged
```

The full rules are in [skills/code-learner/SKILL.md](skills/code-learner/SKILL.md).

## Install

### Claude Code

```
/plugin marketplace add DOURUI123/readable-scientific-code
/plugin install readable-scientific-code@readable-scientific-code
```

Then start a new session. The skill is available in every project; Claude uses it when you ask for calculation code, or you can ask for it by name ("use code-learner"; its full name is `readable-scientific-code:code-learner`).

### Codex

```
codex plugin marketplace add DOURUI123/readable-scientific-code
codex plugin add readable-scientific-code@readable-scientific-code
```

Restart Codex, open `/hooks` in the Codex CLI and trust the two hooks of this plugin (`PreToolUse` and `PostToolUse`); Codex runs a plugin's hooks only after you have reviewed them. Codex uses the skill when you ask for calculation code, or by name (`$code-learner`).

### Let your agent install it

Give your agent the repository URL and ask it to install the plugin, for example: "Install the plugin from https://github.com/DOURUI123/readable-scientific-code for me." [INSTALL_FOR_AGENTS.md](INSTALL_FOR_AGENTS.md) tells it the steps for Claude Code and Codex.

### Requirements and language

- Python 3 for the hooks, no third-party packages. Claude Code calls `python3` or `python` (on Windows through Git Bash); Codex calls `python`.
- The skill is written in English and asks for English code comments by default. To work in another language, say so, for example "write the plan and the comments in Japanese"; the plan and the comments then follow that language. You can also ask your agent to make a translated copy of the skill for yourself.
- If a project has its own `AGENTS.md` or `CLAUDE.md`, those instructions take precedence over the skill (for example the comment language or where settings files live).

## The hooks

`hooks/hooks.json` (Claude Code, on `Write|Edit|MultiEdit`) and `hooks/codex-hooks.json` (Codex, on `apply_patch`) register the same two scripts. Both only act on `.py` files whose module docstring has a line `Function tree:` (files in this format); every other file is ignored.

**Before the edit** (`PreToolUse`, `scripts/pre_edit_gate.py`): if the code-learner skill has not been loaded in the session yet, the edit is refused with the instruction to load the skill first. This matters for requests such as "add X to solver.py", which otherwise may not load the skill. Once the skill is loaded, edits go through.

**After the edit** (`PostToolUse`, `scripts/check_on_edit.py`):

- checks that every code line has an end-of-line comment and that comments are aligned per function (`align_comments.py`);
- checks that the box flowchart is aligned (`check_flowchart.py`);
- reports `try/except`, `raise`, `assert`, `isfinite`, `isnan` and `isinf` found in the syntax tree, except on lines whose comment contains `user-requested check` (a check you explicitly asked for);
- sends the problems back to the agent (Claude Code: exit code 2 and stderr; Codex: a JSON `block` decision), so it fixes them.

The hooks see edits made with the agent's file-edit tools. An edit made by running a shell command or script is not checked; the skill tells the agent to edit with the file-edit tool.

The checks can also be run by hand:

```
python skills/code-learner/scripts/align_comments.py <file.py>          # --write aligns in place
python skills/code-learner/scripts/check_flowchart.py <file>
```

## Repository layout

```
.claude-plugin/
  plugin.json             Claude Code plugin manifest
  marketplace.json        lets the repository be added as a Claude Code marketplace
.codex-plugin/plugin.json Codex plugin manifest (same skill, hooks from hooks/codex-hooks.json)
.agents/plugins/marketplace.json  lets the repository be added as a Codex marketplace
hooks/
  hooks.json              Claude Code PreToolUse and PostToolUse hooks
  codex-hooks.json        the same hooks for Codex
INSTALL_FOR_AGENTS.md     install steps for an agent that installs the plugin for you
skills/code-learner/
  SKILL.md                the workflow and format rules
  references/regression.md  regression rules for changes to existing code
  scripts/                hook scripts (pre_edit_gate.py, check_on_edit.py, hook_input.py) and the checks they use
tests/
  test_hook.py            automatic test of both hook scripts, for Claude Code and Codex input
  prompts.md              behaviour tests to run by hand in Claude Code
  fixtures/               example files for the tests
CHANGELOG.md
```

## Development

1. Edit `SKILL.md` or the scripts.
2. Run `python tests/test_hook.py`.
3. Try the change locally without publishing: `/plugin marketplace add <path-to-this-repository>` (or start Claude Code with `claude --plugin-dir <path>`), then run the behaviour tests in `tests/prompts.md`.
4. Bump `version` in `.claude-plugin/plugin.json` and `.codex-plugin/plugin.json`, add an entry to `CHANGELOG.md`, commit and push. Users update with `/plugin marketplace update` (Claude Code) or `codex plugin marketplace upgrade` (Codex).

## License and credits

MIT License, see [LICENSE](LICENSE). You are welcome to use, change and redistribute it; it was built around one person's coding habits, so adapting it into your own skill is encouraged.


Ideas adapted from labmlai/annotated_deep_learning_paper_implementations (side-by-side notes, MIT), e-eight/scicomp-skills (numbered equations cited from code, MIT) and jwmurray/human-readable-code (split at natural boundaries, MIT).
