"""
PreToolUse hook of the code-learner skill (registered in hooks/hooks.json at the plugin root).

Before a Write/Edit/MultiEdit, Claude Code passes the tool call as JSON on stdin. If the target is a .py file in this
skill's format (its module docstring has a line that is exactly `Function tree:`, in the file on disk or, for Write,
in the new content) and the session transcript shows that the code-learner skill has not been loaded yet, the edit is
denied with the reason "load the skill first". Once the skill is loaded (Skill tool call or /code-learner command),
every edit is allowed. Any other file is allowed without a check.

Output: nothing (exit 0) to allow; a PreToolUse JSON decision "deny" with a reason to block.
Manual use:  echo '{"tool_name": "Edit", "tool_input": {"file_path": "x.py"}, "transcript_path": "t.jsonl"}' \
                 | python pre_edit_gate.py
"""
import ast
import json
import re
import sys
from pathlib import Path

MARKER = re.compile(r"^Function tree:\s*$", re.MULTILINE)
SKILL_LOADED = re.compile(r'"skill"\s*:\s*"[^"]*code-learner"|<command-name>[^<]*code-learner')

REASON = ("This file is written in the code-learner format (readable-scientific-code plugin). Load the code-learner "
          "skill with the Skill tool before editing it, then follow it: small changes that cannot change results "
          "(renames, comments, typos, alignment, output text) go straight ahead; anything that touches the method or "
          "adds a function, parameter or check needs a plan the user confirms first (no defensive checks unless the "
          "user confirms them). Retry the edit after loading the skill.")


def in_format(source: str) -> bool:
    """True if the module docstring of the source has a line `Function tree:`."""
    return bool(MARKER.search(ast.get_docstring(ast.parse(source)) or ""))


def skill_loaded(transcript_path: str) -> bool:
    """True if the session transcript contains a call of the code-learner skill."""
    path = Path(transcript_path)
    return path.is_file() and bool(SKILL_LOADED.search(path.read_text(encoding="utf-8", errors="replace")))


def main() -> int:
    sys.stdin.reconfigure(encoding="utf-8")
    event = json.load(sys.stdin)
    tool_input = event.get("tool_input", {})
    path = Path(tool_input.get("file_path", ""))
    if path.suffix != ".py":
        return 0
    if path.is_file():
        source = path.read_text(encoding="utf-8")
    elif event.get("tool_name") == "Write":
        source = tool_input.get("content", "")
    else:
        return 0
    if not in_format(source) or skill_loaded(event.get("transcript_path", "")):
        return 0
    decision = {"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                       "permissionDecision": "deny",
                                       "permissionDecisionReason": REASON}}
    print(json.dumps(decision))
    return 0


if __name__ == "__main__":
    sys.exit(main())
