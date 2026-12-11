# Changelog

## 0.1.0 — 2026-12-11

- First release as a Claude Code plugin (previously a project skill in a research repository).
- Plan-first workflow: the plan (function tree, flowchart, numbered equations, implementation choices, parameters, questions) is confirmed by the user before any code is written.
- File format: file-head docstring with function tree, box flowchart, numbered equations and sources; aligned end-of-line comment on every code line; main flow only.
- PostToolUse hook runs the comment, flowchart and no-defensive-code checks after every edit of a file in this format.
- Regression rules for changes to existing code moved to `references/regression.md`.
- Behaviour tests 1 and 2 of `tests/prompts.md` passed with a delegated agent before packaging; not yet re-run with the installed plugin.
