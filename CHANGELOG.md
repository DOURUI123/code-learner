# Changelog

## 0.1.4 — 2026-12-11

- Small changes that cannot change computed results (renames, comments, typos, alignment, output text) are made directly, without a plan or confirmation. Converting an existing file into the format still needs confirmation.
- PreToolUse hook message and README updated to match; behaviour test 6 added to `tests/prompts.md`.

## 0.1.3 — 2026-12-11

- New PreToolUse hook `pre_edit_gate.py`: before a Write/Edit of a file in the code-learner format, it refuses the edit if the skill has not been loaded in the session (checked in the transcript), with the instruction to load it first. Covers requests like "add X to solver.py" that did not load the skill.
- `tests/test_hook.py` tests both hooks; new transcript fixtures.

## 0.1.2 — 2026-12-11

- Hook: when it finds a defensive check, it now tells Claude to undo it and ask the user first unless the user already confirmed it. Needed because a plain edit request to an existing file does not always load the skill, so the rule must also reach Claude through the hook.

## 0.1.1 — 2026-12-11

- Skill renamed from `readable-scientific-code` to **`code-learner`** (folder `skills/code-learner/`; full name `readable-scientific-code:code-learner`). The plugin and marketplace keep the name `readable-scientific-code`.
- When the user asks for a defensive check, Claude first points out the conflict with "main flow only" and asks; a confirmed check is marked `user-requested check` in its end-of-line comments.
- Hook: also reports `isnan` and `isinf`; skips lines marked `user-requested check`.
- Skill: while the hook is active, Claude does not rerun the check scripts by hand.
- `tests/test_hook.py` now also checks the content of the report; new fixture `user_requested_check.py`.
- Automated behaviour tests of 0.1.0 (`claude -p`, installed plugin, tests 1–5 of `tests/prompts.md`): all passed except test 3 (defensive check added without asking first) — fixed here.

## 0.1.0 — 2026-12-11

- First release as a Claude Code plugin (previously a project skill in a research repository).
- Plan-first workflow: the plan (function tree, flowchart, numbered equations, implementation choices, parameters, questions) is confirmed by the user before any code is written.
- File format: file-head docstring with function tree, box flowchart, numbered equations and sources; aligned end-of-line comment on every code line; main flow only.
- PostToolUse hook runs the comment, flowchart and no-defensive-code checks after every edit of a file in this format.
- Regression rules for changes to existing code moved to `references/regression.md`.
- Behaviour tests 1 and 2 of `tests/prompts.md` passed with a delegated agent before packaging; not yet re-run with the installed plugin.
