"""Run every code snippet in an AI-made Python question file and show its output next to the key.

Usage:  python -I tools/run_ai.py tools/src/ai/py3.txt [more files]

The code run is the question's <pre> block, or the hidden '--- run' block when there is one
(used for true/false questions and for snippets whose run order differs from the listing).
A snippet that is still running after 5 s is reported as TIMEOUT (expected for infinite loops).
"""
import html, re, subprocess, sys

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, __file__.rsplit("tools", 1)[0] + "tools")
from run_python import typed  # noqa: E402

HDR = re.compile(r"^=== (.+)$", re.M)
TAG = re.compile(r"<[^>]+>")


def parse(text):
    blocks = []
    for part in re.split(r"^=== ", text, flags=re.M)[1:]:
        head, body = part.split("\n", 1)
        fields = re.split(r"^--- (\w+)\n", body, flags=re.M)
        b = {"head": head, "q": fields[0]}
        for k, v in zip(fields[1::2], fields[2::2]):
            b[k] = v
        blocks.append(b)
    return blocks


def run(code, stdin=""):
    try:
        r = subprocess.run([sys.executable, "-I", "-X", "utf8", "-c", code], input=stdin,
                           capture_output=True, text=True, timeout=5, encoding="utf-8")
    except subprocess.TimeoutExpired:
        return "TIMEOUT"
    out = r.stdout.rstrip("\n")
    if r.returncode:
        out += ("\n" if out else "") + "!! " + r.stderr.strip().splitlines()[-1]
    return out


def plain(s):
    return html.unescape(TAG.sub("", s)).strip()


for path in sys.argv[1:]:
    for b in parse(open(path, encoding="utf-8").read()):
        if "run" in b:
            code = b["run"]
        else:
            m = re.search(r"<pre><code>(.*?)</code></pre>", b["q"], re.S)
            if not m:
                continue
            code = html.unescape(m.group(1))
        key = re.search(r"key=(\w)", b["head"])
        want = plain(b["ans"]) if "ans" in b else (plain(b[key.group(1)]) if key and key.group(1) in b
                                                  else ("True" if key and key.group(1) == "a" else "False"))
        print(f"## {path.rsplit('/', 1)[-1]} {b['head']}\n   key: {want}\n   out: "
              + run(code, typed(b["q"])).replace("\n", "\n        "))
