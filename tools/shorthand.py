r"""Expand the shorthand used while drafting explanation files into HTML.

Usage:  python -I tools/shorthand.py <draft.txt> <out.txt>

  **A**   -> <b>A</b>          _k_   -> <i>k</i>
  x1, w0, y2, e3, a1, u1, v2 (letter + one digit, whole word), R1 R2 R3
          -> letter with a subscript (x, w, y, e, u, v, a italic unless bold-marked)
  ^T      -> <sup>T</sup>      ^-1 -> <sup>−1</sup>     ^2 -> <sup>2</sup>
Text inside \( \) is left alone.
"""
import re, sys

src, dst = sys.argv[1], sys.argv[2]
t = open(src, encoding="utf-8").read()


def conv(p):
    p = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", p)
    p = re.sub(r"(?<![A-Za-z*_])_([^_\s][^_]*?)_(?![a-z0-9_])", r"<i>\1</i>", p)
    p = re.sub(r"(?<![A-Za-z])R([1-4])(?![A-Za-z0-9])", r"R<sub>\1</sub>", p)
    p = re.sub(r"(?<![A-Za-z])x([0-9])(?=x[0-9])", r"<i>x</i><sub>\1</sub>", p)
    p = re.sub(r"(?<![A-Za-z])([xwyuvae])([0-9])(?![A-Za-z0-9])", r"<i>\1</i><sub>\2</sub>", p)
    p = re.sub(r"(</b>|[\w)\]])\^T\b", r"\1<sup>T</sup>", p)
    p = re.sub(r"\^-1\b", "<sup>−1</sup>", p)
    p = re.sub(r"\^([23])\b", r"<sup>\1</sup>", p)
    return p


out = []
for line in t.split("\n"):
    if line.startswith("=== "):
        out.append(line); continue
    parts = re.split(r"(\\\(.*?\\\)|<[^>]+>)", line)
    out.append("".join(p if i % 2 else conv(p) for i, p in enumerate(parts)))
open(dst, "w", encoding="utf-8").write("\n".join(out))
