# Install readable-scientific-code (code-learner) as an agent

This file is for an agent that installs the plugin for a user. The plugin contains one skill, `code-learner`, and two hooks. Install only this plugin; do not change other settings of the user's tools, and do not bypass any review step the tool asks the user to do.

Requirements: Python 3 on the user's `PATH` (no extra packages). While the repository is private, the user needs read access to it and git credentials for GitHub (for example `gh auth login`).

## Claude Code

The plugin commands are typed in Claude Code itself. Ask the user to enter these two lines in a Claude Code session, or run the equivalent `claude plugin` commands in a terminal if they are available:

```
/plugin marketplace add DOURUI123/readable-scientific-code
/plugin install readable-scientific-code@readable-scientific-code
```

```
claude plugin marketplace add DOURUI123/readable-scientific-code
claude plugin install readable-scientific-code@readable-scientific-code
```

Then ask the user to start a new session. Check: the skill `readable-scientific-code:code-learner` is listed.

## Codex

Run these commands one at a time:

```
codex plugin marketplace add DOURUI123/readable-scientific-code
codex plugin add readable-scientific-code@readable-scientific-code
```

Then ask the user to restart Codex, open `/hooks` in a new Codex CLI session, inspect the two hooks of this plugin (`PreToolUse` and `PostToolUse`, both on `apply_patch`) and trust them. Stop there and let the user do it; do not trust hooks for them or work around the review.

## After installing

Tell the user:

- Ask for calculation code as usual; the agent first presents a plan and writes code only after the user confirms it.
- The skill is in English and asks for English code comments by default. To use another language, say so ("write the plan and the comments in Japanese").
