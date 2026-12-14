"""
PostToolUse hook of the code-learner skill (registered in hooks/hooks.json for Claude Code and in
hooks/codex-hooks.json for Codex, both at the plugin root).

The host passes the tool call as JSON on stdin. After a file edit (Write/Edit in Claude Code, apply_patch in Codex) of
a .py file whose module docstring has a line that is exactly `Function tree:` (the marker of a file written in this
skill's format), it runs the self-checks:

  - align_comments.py   every code line has an aligned trailing comment;
  - check_flowchart.py  the box flowchart in the docstring is aligned;
  - no defensive code   no try/except, raise, assert, isfinite, isnan or isinf (checked on the syntax tree, not by
                        substring); a line whose comment contains `user-requested check` is exempt, because the user
                        explicitly asked for that check (see SKILL.md, "Main flow only").

Any other file is ignored. Exit code 0 without output means pass. Problems are fed back to the agent: in Claude Code
with exit code 2 and the problems on stderr; with --json (used by hooks/codex-hooks.json, because Codex reads hook
feedback as JSON) as a PostToolUse JSON decision "block" on stdout with exit code 0.
Manual use:  echo '{"tool_input": {"file_path": "x.py"}}' | python check_on_edit.py [--json]
"""
import ast
import contextlib
import io
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import align_comments   # noqa: E402
import check_flowchart  # noqa: E402
from hook_input import edited_files  # noqa: E402


USER_REQUESTED = "user-requested check"
VALUE_CHECKS = {"isfinite", "isnan", "isinf"}


def defensive_code(tree: ast.AST, lines: list) -> list:
    """Line numbers and kinds of try/except, raise, assert and finite-value checks, except user-requested lines."""
    found = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.Try, ast.TryStar)):
            found.append((node.lineno, "try/except"))
        elif isinstance(node, ast.Raise):
            found.append((node.lineno, "raise"))
        elif isinstance(node, ast.Assert):
            found.append((node.lineno, "assert"))
        elif isinstance(node, ast.Attribute) and node.attr in VALUE_CHECKS:
            found.append((node.lineno, node.attr))
        elif isinstance(node, ast.Name) and node.id in VALUE_CHECKS:
            found.append((node.lineno, node.id))
    return sorted((line, kind) for line, kind in found if USER_REQUESTED not in lines[line - 1])


def problems_in(path: Path) -> tuple:
    """Problems of one file in the skill's format, and whether any is defensive code; ([], False) for other files."""
    if path.suffix != ".py" or not path.is_file():
        return [], False
    text = path.read_text(encoding="utf-8")
    tree = ast.parse(text)
    if not re.search(r"^Function tree:\s*$", ast.get_docstring(tree) or "", re.MULTILINE):
        return [], False  # not a file in this skill's format
    report = io.StringIO()
    with contextlib.redirect_stdout(report):
        align_comments.process(path, write=False)
        check_flowchart.check(path)
    problems = report.getvalue().splitlines()
    defensive = defensive_code(tree, text.split("\n"))
    problems += [f"{path}: line {line}: {kind} (main flow only, see SKILL.md)" for line, kind in defensive]
    return problems, bool(defensive)


def main() -> int:
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    event = json.load(sys.stdin)
    problems, defensive = [], False
    for path, _ in edited_files(event):
        found, has_defensive = problems_in(path)
        problems += found
        defensive = defensive or has_defensive
    if not problems:
        return 0
    message = ["code-learner self-check failed; fix these before continuing:", *problems,
               "(`python align_comments.py --write <file>` aligns comment columns in place)"]
    if defensive:
        message.append("This file follows the code-learner skill (load it if it is not loaded: Skill tool in Claude "
                       "Code, its SKILL.md in Codex): main flow only, no defensive checks. Unless the user already "
                       "confirmed this check after you told them it conflicts with that rule, undo it and ask the user "
                       "first. Only a check the user confirmed stays, with "
                       f"`{USER_REQUESTED}` in the comment of each of its lines.")
    text = "\n".join(message)
    if "--json" in sys.argv:
        print(json.dumps({"decision": "block", "reason": text,
                          "hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": text}}))
        return 0
    print(text, file=sys.stderr)
    return 2

if __name__ == "__main__":
    sys.exit(main())
