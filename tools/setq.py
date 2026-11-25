"""Replace whole question blocks in a hand-corrected source file (tools/src/assess/<short>.txt).

Usage:  python -I tools/setq.py <short> <fixfile>
<fixfile> holds one or more blocks in the normal format, each starting with its '=== <sub> #<n> ...' header.
A block replaces the block with the same '<sub> #<n>' in the source file; the header line is taken from the fix,
so it can also correct pg= or key=. Used to type fractions and matrices by hand from the page renders.
"""
import re, sys, pathlib

HERE = pathlib.Path(__file__).resolve().parent
HDR = re.compile(r"^=== (\S+(?: & \S+)?) #(\d+) ", re.M)

def blocks(text):
    pos = [m.start() for m in HDR.finditer(text)] + [len(text)]
    out = {}
    order = []
    for a, b in zip(pos, pos[1:]):
        m = HDR.match(text, a)
        k = (m.group(1), int(m.group(2)))
        out[k] = text[a:b].rstrip("\n") + "\n"; order.append(k)
    return out, order

def main(short, fixfile):
    src = HERE / "src" / "assess" / (short + ".txt")
    cur, order = blocks(src.read_text(encoding="utf-8"))
    fixes, forder = blocks(pathlib.Path(fixfile).read_text(encoding="utf-8"))
    for k in forder:
        if k not in cur: sys.exit("no such question in %s: %s #%d" % (short, k[0], k[1]))
        cur[k] = fixes[k]
    src.write_text("".join(cur[k] for k in order), encoding="utf-8")
    print("%s: replaced %d blocks: %s" % (short, len(forder), ", ".join("%s #%d" % k for k in forder)))

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
