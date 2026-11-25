"""List question blocks whose text still looks like broken math (stray scripts, bracket pieces, lone numbers)."""
import re, sys, pathlib
sys.stdout.reconfigure(encoding="utf-8")
HERE = pathlib.Path(__file__).resolve().parent
HDR = re.compile(r"^=== ", re.M)
BAD = [r"<sup>[^<]*[^\sTn0-9−+*]</sup>", r"<sub>[^<]{3,}</sub>", r"[⎡⎤⎣⎦⎢⎥⎛⎞⎝⎠⎜⎟]", r"\n[−\-]?\d+(\s+[−\-]?\d+)+\s*$", r"^\s*$", r"√", r"<sup>[^<]*</sup><sup>", r"(?<![=,(:]) [−\-]?\d+ [−\-]?\d+ [−\-]?\d+"]
def main(path, show):
    t = pathlib.Path(path).read_text(encoding="utf-8")
    parts = HDR.split(t)[1:]
    hits = []
    for p in parts:
        body = p.split("\n", 1)[1] if "\n" in p else ""
        fields = re.split(r"^--- [a-g]\n", body, flags=re.M)
        why = [b for b in BAD if any(re.search(b, f.strip("\n"), re.M) for f in fields)]
        if why: hits.append((p.split("\n")[0], p))
    print(path, len(parts), "blocks,", len(hits), "suspect")
    for h, p in hits:
        print("=== " + (p if show else h))
main(sys.argv[1], len(sys.argv) > 2)
