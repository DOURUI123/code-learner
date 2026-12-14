"""
Shared by the two hook scripts: which files a tool call edits, in Claude Code and in Codex.

  Claude Code  Write / Edit / MultiEdit: the path is tool_input.file_path; Write also carries the new content.
  Codex        apply_patch: the patch text is tool_input.command (or tool_input.patch); its `*** Add File:`,
               `*** Update File:` and `*** Move to:` lines name the files, relative to the event's cwd.
               An added file's content is its `+` lines.
"""
import re
from pathlib import Path

PATCH_FILE = re.compile(r"^\*\*\* (Add File|Update File|Move to): (.+?)\s*$")


def edited_files(event: dict) -> list:
    """List of (path, new content): the full new text for a new file (Write, Add File), otherwise None."""
    tool_input = event.get("tool_input") or {}
    if "file_path" in tool_input:
        content = tool_input.get("content") if event.get("tool_name") == "Write" else None
        return [(Path(tool_input["file_path"]), content)]
    patch = tool_input.get("command") or tool_input.get("patch") or ""
    cwd = Path(event.get("cwd") or ".")
    files, added = [], None
    for line in patch.splitlines():
        match = PATCH_FILE.match(line)
        if match:
            added = [] if match.group(1) == "Add File" else None
            files.append((cwd / match.group(2).strip(), added))
        elif line.startswith("***"):
            added = None
        elif added is not None and line.startswith("+"):
            added.append(line[1:])
    return [(path, None if lines is None else "\n".join(lines) + "\n") for path, lines in files]
