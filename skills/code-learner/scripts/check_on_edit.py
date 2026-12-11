"""
PostToolUse hook of the code-learner skill (registered in hooks/hooks.json at the plugin root).

Claude Code passes the tool call as JSON on stdin. After a Write/Edit of a .py file whose module docstring has a line
that is exactly `Function tree:` (the marker of a file written in this skill's format), it runs the self-checks:

  - align_comments.py   every code line has an aligned trailing comment;
  - check_flowchart.py  the box flowchart in the docstring is aligned;
  - no defensive code   no try/except, raise, assert, isfinite, isnan or isinf (checked on the syntax tree, not by
                        substring); a line whose comment contains `user-requested check` is exempt, because the user
                        explicitly asked for that check (see SKILL.md, "Main flow only").

Any other file is ignored. Exit code 2 with the problems on stderr feeds them back to Claude; exit code 0 means pass.
Manual use:  echo '{"tool_input": {"file_path": "x.py"}}' | python check_on_edit.py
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


def main() -> int:
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    event = json.load(sys.stdin)
    path = Path(event.get("tool_input", {}).get("file_path", ""))
    if path.suffix != ".py" or not path.is_file():
        return 0
    text = path.read_text(encoding="utf-8")
    tree = ast.parse(text)
    if not re.search(r"^Function tree:\s*$", ast.get_docstring(tree) or "", re.MULTILINE):
        return 0  # not a file in this skill's format

    report = io.StringIO()
    with contextlib.redirect_stdout(report):
        align_comments.process(path, write=False)
        check_flowchart.check(path)
    problems = report.getvalue().splitlines()
    defensive = defensive_code(tree, text.split("\n"))
    problems += [f"{path}: line {line}: {kind} (main flow only, see SKILL.md)" for line, kind in defensive]
    if not problems:
        return 0
    print("code-learner self-check failed; fix these before continuing:", file=sys.stderr)
    print("\n".join(problems), file=sys.stderr)
    print("(`python align_comments.py --write <file>` aligns comment columns in place)", file=sys.stderr)
    if defensive:
        print("This file follows the code-learner skill (load it with the Skill tool if it is not loaded): main flow "
              "only, no defensive checks. Unless the user already confirmed this check after you told them it "
              "conflicts with that rule, undo it and ask the user first. Only a check the user confirmed stays, with "
              f"`{USER_REQUESTED}` in the comment of each of its lines.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
