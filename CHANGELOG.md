# Changelog

## 0.3.0 — 2026-12-15

- Renamed the repository, the plugin and the marketplace from `readable-scientific-code` to **`code-learner`** (GitHub: `DOURUI123/code-learner`; the old URL redirects). Install with `code-learner@code-learner`; the skill's full name is now `code-learner:code-learner`. Existing installs: remove the old plugin and marketplace and install again under the new name.

## 0.2.1 — 2026-12-15

- Released under the MIT License (`LICENSE`); the repository is public. Install notes no longer mention access to a private repository.

## 0.2.0 — 2026-12-14

- Codex support: `.codex-plugin/plugin.json` and `.agents/plugins/marketplace.json` install the same skill in Codex; `hooks/codex-hooks.json` registers both hooks on `apply_patch`.
- Hook scripts read Codex `apply_patch` input (several files per patch, paths relative to the session's folder) through the new `hook_input.py`. The gate also counts a read of the skill's SKILL.md or `$code-learner` as "skill loaded". `check_on_edit.py --json` returns problems as a JSON `block` decision, the form Codex feeds back to the model.
- Skill: edit files only with the file-edit tool, not through shell commands or scripts, so the hook sees every edit; host-neutral wording of the self-check section.
- `INSTALL_FOR_AGENTS.md`: install steps for an agent; README covers Codex, installing through an agent, and the language of plans and comments.
- Tested in Codex (`codex exec`, isolated `CODEX_HOME`): one-line request → plan only; after confirmation the code was written with `apply_patch` and passed; the gate refused an edit before the skill was loaded; a missing comment was reported and fixed.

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
