"""
Run the PostToolUse hook script on the fixtures the way Claude Code does (JSON on stdin) and check its exit codes.

    python tests/test_hook.py        exit code 0 when every case behaves as expected
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOOK = ROOT / "skills" / "code-learner" / "scripts" / "check_on_edit.py"
FIXTURES = ROOT / "tests" / "fixtures"

# (file, expected exit code, what it tests, text the report must contain, text it must not contain)
CASES = [
    (FIXTURES / "good_bratu_solver.py", 0, "file in the skill's format that passes", [], []),
    (FIXTURES / "bad_bratu_solver.py", 2, "missing comment, misaligned group, try/assert/isfinite/raise",
     ["try/except", "assert", "isfinite", "raise", "without trailing comment"], []),
    (FIXTURES / "user_requested_check.py", 2, "marked user-requested guard exempt, unmarked isinf reported",
     ["line 16: isinf"], ["line 13", "line 14"]),
    (FIXTURES / "bratu_settings.py", 0, "settings file without 'Function tree:' is skipped", [], []),
    (HOOK, 0, "ordinary Python file is skipped", [], []),
    (ROOT / "README.md", 0, "non-Python file is skipped", [], []),
]


def run(path: Path) -> subprocess.CompletedProcess:
    event = {"hook_event_name": "PostToolUse", "tool_name": "Edit", "tool_input": {"file_path": str(path)}}
    return subprocess.run([sys.executable, str(HOOK)], input=json.dumps(event), capture_output=True,
                          text=True, encoding="utf-8")


def main() -> int:
    failed = 0
    for path, expected, what, must, must_not in CASES:
        result = run(path)
        ok = (result.returncode == expected
              and all(text in result.stderr for text in must)
              and not any(text in result.stderr for text in must_not))
        failed += not ok
        print(f"{'PASS' if ok else 'FAIL'}  exit {result.returncode} (expected {expected})  {path.name}: {what}")
        if not ok:
            print(result.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
