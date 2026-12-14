"""
Run both hook scripts on the fixtures the way Claude Code and Codex do (JSON on stdin) and check their decisions.

    python tests/test_hook.py        exit code 0 when every case behaves as expected
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "skills" / "code-learner" / "scripts"
CHECK = SCRIPTS / "check_on_edit.py"
GATE = SCRIPTS / "pre_edit_gate.py"
FIXTURES = ROOT / "tests" / "fixtures"
NO_SKILL = FIXTURES / "transcript_without_skill.jsonl"
WITH_SKILL = FIXTURES / "transcript_with_skill.jsonl"
CODEX_NO_SKILL = FIXTURES / "codex_transcript_without_skill.jsonl"
CODEX_WITH_SKILL = FIXTURES / "codex_transcript_with_skill.jsonl"
FORMATTED = '"""\nNew file.\n\nFunction tree:\n    f    doubles x\n"""\n'

# PostToolUse check: (file, expected exit code, what it tests, text the report must contain, text it must not contain)
CHECK_CASES = [
    (FIXTURES / "good_bratu_solver.py", 0, "file in the skill's format that passes", [], []),
    (FIXTURES / "bad_bratu_solver.py", 2, "missing comment, misaligned group, try/assert/isfinite/raise",
     ["try/except", "assert", "isfinite", "raise", "without trailing comment"], []),
    (FIXTURES / "user_requested_check.py", 2, "marked user-requested guard exempt, unmarked isinf reported",
     ["line 16: isinf"], ["line 13", "line 14"]),
    (FIXTURES / "bratu_settings.py", 0, "settings file without 'Function tree:' is skipped", [], []),
    (CHECK, 0, "ordinary Python file is skipped", [], []),
    (ROOT / "README.md", 0, "non-Python file is skipped", [], []),
]

# PreToolUse gate: (tool, file, new content for Write, transcript, expect deny, what it tests)
GATE_CASES = [
    ("Edit", FIXTURES / "good_bratu_solver.py", None, NO_SKILL, True, "formatted file, skill not loaded"),
    ("Edit", FIXTURES / "good_bratu_solver.py", None, WITH_SKILL, False, "formatted file, skill loaded"),
    ("Edit", FIXTURES / "bratu_settings.py", None, NO_SKILL, False, "file without 'Function tree:'"),
    ("Write", FIXTURES / "new_file.py", FORMATTED, NO_SKILL, True, "new file in the format, skill not loaded"),
    ("Write", FIXTURES / "new_file.py", "x = 1\n", NO_SKILL, False, "new ordinary file"),
    ("Edit", ROOT / "README.md", None, NO_SKILL, False, "non-Python file"),
]


# Codex apply_patch: (patch, transcript, expect deny or expected exit code, what it tests); paths relative to FIXTURES
UPDATE = "*** Begin Patch\n*** Update File: {}\n@@\n-x\n+x\n*** End Patch"
ADD = "*** Begin Patch\n*** Add File: new_file.py\n" + "".join("+" + line + "\n" for line in FORMATTED.splitlines()) \
      + "*** End Patch"
CODEX_GATE_CASES = [
    (UPDATE.format("good_bratu_solver.py"), CODEX_NO_SKILL, True, "formatted file, only the skill listing"),
    (UPDATE.format("good_bratu_solver.py"), CODEX_WITH_SKILL, False, "formatted file, SKILL.md was read"),
    (UPDATE.format("bratu_settings.py"), CODEX_NO_SKILL, False, "file without 'Function tree:'"),
    (ADD, CODEX_NO_SKILL, True, "new file in the format, skill not loaded"),
]
CODEX_CHECK_CASES = [
    (UPDATE.format("good_bratu_solver.py"), 0, "file in the skill's format that passes"),
    (UPDATE.format("bad_bratu_solver.py"), 2, "file with defensive code and a missing comment"),
    (UPDATE.format("bratu_settings.py") + "\n" + UPDATE.format("bad_bratu_solver.py"), 2,
     "two files in one patch, the second one bad"),
]


def run(script: Path, event: dict, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(script), *args], input=json.dumps(event), capture_output=True,
                          text=True, encoding="utf-8")


def main() -> int:
    failed = 0
    for path, expected, what, must, must_not in CHECK_CASES:
        result = run(CHECK, {"hook_event_name": "PostToolUse", "tool_name": "Edit",
                             "tool_input": {"file_path": str(path)}})
        ok = (result.returncode == expected
              and all(text in result.stderr for text in must)
              and not any(text in result.stderr for text in must_not))
        failed += not ok
        print(f"{'PASS' if ok else 'FAIL'}  check  exit {result.returncode} (expected {expected})  {path.name}: {what}")
        if not ok:
            print(result.stderr)
    for tool, path, content, transcript, expect_deny, what in GATE_CASES:
        tool_input = {"file_path": str(path)} | ({"content": content} if content is not None else {})
        result = run(GATE, {"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": tool_input,
                            "transcript_path": str(transcript)})
        denied = '"permissionDecision": "deny"' in result.stdout
        ok = result.returncode == 0 and denied == expect_deny
        failed += not ok
        print(f"{'PASS' if ok else 'FAIL'}  gate   {'deny ' if denied else 'allow'} "
              f"(expected {'deny' if expect_deny else 'allow'})  {path.name}: {what}")
        if not ok:
            print(result.stdout, result.stderr)
    for patch, transcript, expect_deny, what in CODEX_GATE_CASES:
        result = run(GATE, {"hook_event_name": "PreToolUse", "tool_name": "apply_patch", "cwd": str(FIXTURES),
                            "tool_input": {"command": patch}, "transcript_path": str(transcript)})
        denied = '"permissionDecision": "deny"' in result.stdout
        ok = result.returncode == 0 and denied == expect_deny
        failed += not ok
        print(f"{'PASS' if ok else 'FAIL'}  codex gate   {'deny ' if denied else 'allow'} "
              f"(expected {'deny' if expect_deny else 'allow'})  {what}")
        if not ok:
            print(result.stdout, result.stderr)
    for patch, expected, what in CODEX_CHECK_CASES:
        result = run(CHECK, {"hook_event_name": "PostToolUse", "tool_name": "apply_patch", "cwd": str(FIXTURES),
                             "tool_input": {"command": patch}}, "--json")
        blocked = '"decision": "block"' in result.stdout
        ok = result.returncode == 0 and blocked == (expected == 2)
        failed += not ok
        print(f"{'PASS' if ok else 'FAIL'}  codex check  {'block' if blocked else 'pass '} "
              f"(expected {'block' if expected == 2 else 'pass'})  {what}")
        if not ok:
            print(result.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
