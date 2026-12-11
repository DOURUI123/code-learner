"""
Check (default) or fix (--write) the end-of-line comment format of scientific code written with the
readable-scientific-code skill (see ../SKILL.md):

    python align_comments.py <file.py> ...            report only; changes nothing
    python align_comments.py --write <file.py> ...    align comments in place, then report

Rules checked:
  - every code line outside docstrings has a trailing comment, except `def` / `class` header lines and lines that end
    inside a multi-line string literal (e.g. embedded C++ source text)
    (decorators, closing brackets, `else:` and continuation lines are code lines and need one too);
  - inside one function (innermost def, nested defs are their own group) all trailing comments start at one column;
    at module level each run of consecutive commented lines is one group;
  - the column is two spaces after the longest code part of the group (no cap: a line that pushes the column too far
    right should be broken, not exempted).
"""
import ast
import io
import sys
import tokenize
from pathlib import Path


def scan(text: str):
    """Return (lines, {line index: comment column}, set of code line indices needing a comment)."""
    lines = text.split("\n")
    comment_col, code_lines, string_lines = {}, set(), set()
    prev_sig = None
    for tok in tokenize.generate_tokens(io.StringIO(text).readline):
        ttype, s, (sr, sc), (er, _), _ = tok
        if ttype == tokenize.COMMENT:
            if lines[sr - 1][:sc].strip():
                comment_col[sr - 1] = sc
        elif ttype in (tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT, tokenize.ENCODING, tokenize.ENDMARKER):
            pass
        elif (ttype == tokenize.STRING and s.startswith(('"""', "'''"))
              and (prev_sig is None or prev_sig.type in (tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT))):
            string_lines.update(range(sr - 1, er))  # docstring: no comment needed
        elif ttype == tokenize.STRING and er > sr:
            string_lines.update(range(sr - 1, er - 1))  # lines that end inside a multi-line literal cannot carry a comment
            code_lines.add(er - 1)                      # the line with the closing quote can
        else:
            code_lines.update(range(sr - 1, er))
        if ttype not in (tokenize.NL, tokenize.COMMENT):
            prev_sig = tok
    need = {i for i in code_lines - string_lines if not lines[i].lstrip().startswith(("def ", "class ", "async def "))}
    return lines, comment_col, need


def scopes(text: str, n_lines: int) -> list:
    """Line index -> id of the innermost enclosing function (None at module level)."""
    owner = [None] * n_lines
    for node in sorted((n for n in ast.walk(ast.parse(text)) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))),
                       key=lambda n: n.lineno):  # outer defs first, inner defs overwrite their own lines
        for i in range(node.lineno - 1, node.end_lineno):
            owner[i] = id(node)
    return owner


def groups_of(lines, comment_col, owner):
    """Group commented lines: by function inside defs; by runs of consecutive commented lines at module level."""
    by_function, runs, current = {}, [], []
    for i in range(len(lines)):
        if i in comment_col and owner[i] is not None:
            by_function.setdefault(owner[i], []).append(i)
            continue
        if i in comment_col:
            current.append(i)
        elif lines[i].strip() or owner[i] is not None:  # a non-commented line or any line of a def ends the run
            if current:
                runs.append(current)
            current = []
    if current:
        runs.append(current)
    return list(by_function.values()) + runs


def process(path: Path, write: bool) -> bool:
    text = path.read_text(encoding="utf-8")
    lines, comment_col, need = scan(text)
    problems = []
    for group in groups_of(lines, comment_col, scopes(text, len(lines))):
        code = {i: lines[i][:comment_col[i]].rstrip() for i in group}
        col = max(len(c) for c in code.values()) + 2
        if write:
            for i in group:
                lines[i] = code[i] + " " * (col - len(code[i])) + lines[i][comment_col[i]:]
        elif len({comment_col[i] for i in group}) > 1 or any(comment_col[i] != col for i in group):
            problems.append(f"misaligned group at lines {group[0] + 1}-{group[-1] + 1} (should be column {col + 1})")
    if write:
        path.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    missing = [i + 1 for i in sorted(need) if i not in comment_col]
    if missing:
        problems.append(f"lines without trailing comment: {missing}")
    for p in problems:
        print(f"{path}: {p}")
    return not problems


if __name__ == "__main__":
    write = "--write" in sys.argv[1:]
    files = [Path(a) for a in sys.argv[1:] if a != "--write"]
    ok = all([process(f, write) for f in files])
    sys.exit(0 if ok else 1)
