"""Run the code of every Python question in a real interpreter, so answers and explanations rest on real output.

Usage:  python -I tools/run_python.py tools/src/assess/py3.txt [...]   ->  prints each question with its output

For each question block, the code in the question's <pre> is run on its own (fresh process, empty stdin,
5-second limit). Options that are whole code blocks are run too, each one appended to the question's code.
Shown per run: what was printed, and the last line of the traceback if it raised.
"""
import html, re, subprocess, sys, pathlib

sys.stdout.reconfigure(encoding="utf-8")
PRE = re.compile(r"<pre>(.*?)</pre>", re.S)
TAG = re.compile(r"<[^>]+>")


def typed(question):
    """What the user types, when the question says so ('types 20 and presses Enter')."""
    m = re.search(r"types (\S+?) and presses Enter", question)
    if m: return m.group(1) + "\n"
    if "presses Enter without typing" in question: return "\n"
    return ""


def run(code, stdin=""):
    try:
        r = subprocess.run([sys.executable, "-I", "-X", "utf8", "-c", code], input=stdin, capture_output=True,
                           text=True, timeout=5, encoding="utf-8")
    except subprocess.TimeoutExpired:
        return "[timeout]"
    out = r.stdout.rstrip("\n")
    err = r.stderr.strip().splitlines()
    if err:
        out += ("\n" if out else "") + "!! " + err[-1]
    return out or "[no output]"


def blocks(text):
    for p in re.split(r"^=== ", text, flags=re.M)[1:]:
        head, body = p.split("\n", 1)
        parts = re.split(r"^--- ([a-g])\n", body, flags=re.M)
        q, opts = parts[0], dict(zip(parts[1::2], parts[2::2]))
        yield head.strip(), q, opts


def main(paths):
    for path in paths:
        for head, q, opts in blocks(pathlib.Path(path).read_text(encoding="utf-8")):
            code = "\n".join(html.unescape(c) for c in PRE.findall(q))
            print("=== " + head)
            print(html.unescape(TAG.sub("", PRE.sub(lambda m: "\n" + m.group(1) + "\n", q))).strip())
            for k, v in opts.items():
                print("  %s) %s" % (k, html.unescape(TAG.sub("", v)).strip().replace("\n", "\n     ")))
            if code:
                print("  >> " + run(code, typed(q)).replace("\n", "\n     "))
            for k, v in opts.items():
                oc = PRE.findall(v)
                if oc:
                    print("  >> %s: %s" % (k, run(code + "\n" + html.unescape(oc[0])).replace("\n", "\n     ")))


if __name__ == "__main__":
    main(sys.argv[1:])
