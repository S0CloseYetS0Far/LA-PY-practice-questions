"""Write page.html: index.html without the document wrapper (doctype, html, head, body), as in the OS repo.

Usage:  python -I tools/make_page.py      (run after every change to index.html)
"""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
lines = (ROOT / "index.html").read_text(encoding="utf-8").split("\n")
assert lines[0] == "<!doctype html>" and lines[5].startswith("<style>:root{"), "unexpected start of index.html"
inner = [l for l in lines[6:] if l not in ("</head>", "<body>", "</body>", "</html>")]
while inner and inner[-1] == "":
    inner.pop()
(ROOT / "page.html").write_text("\n".join(inner) + "\n", encoding="utf-8", newline="\n")
print("page.html:", len(inner), "lines")
