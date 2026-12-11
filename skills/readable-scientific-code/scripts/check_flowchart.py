"""
Check that the box flowcharts drawn in docstrings/comments are aligned (readable-scientific-code skill, ../SKILL.md):

    python check_flowchart.py <file> ...    report only; changes nothing; exit code 1 if a problem is found

Columns are display columns: East Asian wide/full-width characters (CJK, full-width punctuation) count as 2,
everything else, including box-drawing characters and arrows, counts as 1.

Rules checked:
  - every box opened by `┌ ... ┐` has its left border (`│ ├ ┤`) and right border in the same columns on every line
    down to its closing `└ ... ┘`;
  - every free-standing `▼` (spaces on both sides) has a `│` or `┬` directly above it.
"""
import sys
import unicodedata
from pathlib import Path


def display_cells(line: str) -> dict:
    """Display column -> character (a wide character occupies its first column)."""
    cells, col = {}, 0
    for ch in line:
        cells[col] = ch
        col += 2 if unicodedata.east_asian_width(ch) in "WF" else 1
    return cells


def check(path: Path) -> bool:
    rows = [display_cells(line) for line in path.read_text(encoding="utf-8").splitlines()]
    problems = []
    for r, cells in enumerate(rows):
        for left in sorted(c for c, ch in cells.items() if ch == "┌"):
            right = min((c for c, ch in cells.items() if c > left and ch == "┐"), default=None)
            if right is None or right == left + 1 or any(cells.get(c) not in ("─", "┬", "┴") for c in range(left + 1, right)):
                continue  # not a box top edge (e.g. the corner of a loop-back line `┌──►│`, or `┌┐` quoted in prose)
            for k in range(r + 1, len(rows)):
                l_ch, r_ch = rows[k].get(left), rows[k].get(right)
                if l_ch == "└":
                    if r_ch != "┘":
                        problems.append(f"line {k + 1}: '┘' expected at column {right + 1}, found {r_ch!r}")
                    break
                if l_ch not in ("│", "├", "┤") or r_ch not in ("│", "├", "┤"):
                    problems.append(f"line {k + 1}: box border expected at columns {left + 1} and {right + 1}, "
                                    f"found {l_ch!r} and {r_ch!r}")
                    break
            else:
                problems.append(f"line {r + 1}: box at column {left + 1} is never closed with '└'")
        for c in (c for c, ch in cells.items() if ch == "▼"):
            if cells.get(c - 1, " ") != " " or cells.get(c + 1, " ") != " ":
                continue  # a flowchart arrow stands alone; `▼` quoted in prose does not
            above = rows[r - 1].get(c) if r > 0 else None
            if above not in ("│", "┬"):
                problems.append(f"line {r + 1}: '▼' at column {c + 1} has {above!r} above it, expected '│' or '┬'")
    for p in problems:
        print(f"{path}: {p}")
    return not problems


if __name__ == "__main__":
    ok = all([check(Path(a)) for a in sys.argv[1:]])
    sys.exit(0 if ok else 1)
