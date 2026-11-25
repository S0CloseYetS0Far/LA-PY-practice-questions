"""Parse the text layer dumped by extract_pdfs.py into a raw question list per file.

Raw output only: tools/out/<short>.raw.json  ->  [{n, sec, pg, stem:[lines], opts:{a:[lines],...}, key}]
Math in the LA modules is NOT trusted from this text; it is re-typed from the page renders.
"""
import re, json, sys, pathlib
OUT = pathlib.Path(__file__).resolve().parent / "out"
FOOT = re.compile(r"^(Lecture \d.*Assessments|Module \d.*Assessments?|Page \d+ of \d+)\s*$")
QRE = re.compile(r"^(\d+)[\.\)]\s+(.*)$")
ORE = re.compile(r"^([a-f])[\.\)]\s?(.*)$")
SECRE = re.compile(r"^(\d\.\d(?:\s*(?:&|and)\s*\d\.\d)?)\s+(.+)$")

def table_keys(short, pg):
    """Read an answer-key table from word boxes: pair each question number with the letter just right of it on the same row."""
    words = json.loads((OUT / short / ("p%02d.words.json" % pg)).read_text(encoding="utf-8"))
    top = min((w[1] for w in words if w[4] == "Answer"), default=0)
    words = [w for w in words if w[1] >= top]
    nums, lets = [], []
    for w in words:
        t = w[4].strip()
        m = re.match(r"^Q?(\d+)[:.]?$", t)
        if m: nums.append((int(m.group(1)), w)); continue
        if re.match(r"^[a-fA-F]$", t): lets.append(w)
    out = {}
    for n, w in nums:
        cy = (w[1] + w[3]) / 2
        cand = [l for l in lets if abs((l[1] + l[3]) / 2 - cy) < 4 and l[0] > w[0]]
        if cand:
            l = min(cand, key=lambda l: l[0])
            # the letter must sit before the next number on that row
            nxt = [x for _, x in nums if abs((x[1] + x[3]) / 2 - cy) < 4 and x[0] > w[0]]
            if not nxt or l[0] < min(x[0] for x in nxt): out[n] = l[4].lower()
    return out

def parse(short):
    pages = sorted((OUT / short).glob("p*.txt"))
    lines = []
    for pg, f in enumerate(pages, 1):
        for ln in f.read_text(encoding="utf-8").splitlines():
            if FOOT.match(ln.strip()): continue
            lines.append((pg, ln.rstrip()))
    qs, cur, sec, keymode, keytok, opt = [], None, None, False, [], None
    keys = {}
    keypages = {}
    def flushkey():
        toks = [t for t in keytok if t not in ("Q#", "Ans", "Q", "#", "Answer", "Question")]
        k = {}
        for i in range(0, len(toks) - 1, 2):
            if toks[i].isdigit(): k[int(toks[i])] = toks[i + 1]
        return k
    for pg, ln in lines:
        s = ln.strip()
        if s.lower().startswith("answer key"):
            if not keymode: keypages.setdefault(sec, set()).add(pg)
            keymode = True; keytok = []; cur = None; continue
        if keymode:
            m = QRE.match(s)
            if (m and not s[:1].isdigit()) : pass
            if re.match(r"^(\d+|[a-fA-F]|True|False|T|F|Q#|Ans|Q|#|Answer|Question)$", s) or not s:
                keytok.append(s) if s else None; continue
            keys.setdefault(sec, {}).update(flushkey()); keymode = False
        m = QRE.match(s)
        expected = (qs[-1]["n"] + 1) if (qs and qs[-1]["sec"] == sec) else 1
        if m and int(m.group(1)) == expected:
            cur = {"n": expected, "sec": sec, "pg": pg, "stem": [m.group(2)], "opts": {}}
            qs.append(cur); opt = None; continue
        ms = SECRE.match(s)
        if ms and (cur is None or len(cur["opts"]) >= 2) and not ORE.match(s):
            sec = ms.group(1); cur = None; continue
        if cur is None: continue
        mo = ORE.match(s)
        nxt = chr(ord("a") + len(cur["opts"]))
        if mo and mo.group(1) == nxt:
            opt = nxt; cur["opts"][opt] = [mo.group(2)] if mo.group(2) else []; continue
        (cur["opts"][opt] if opt else cur["stem"]).append(ln)
    keys = {sec: {} for sec in keypages}
    for sec, pgs in keypages.items():
        for pg in sorted(pgs): keys[sec].update(table_keys(short, pg))
    for q in qs: q["key"] = keys.get(q["sec"], {}).get(q["n"])
    return qs

if __name__ == "__main__":
    for short in sys.argv[1:]:
        qs = parse(short)
        (OUT / (short + ".raw.json")).write_text(json.dumps(qs, indent=1, ensure_ascii=False), encoding="utf-8")
        secs = {}
        for q in qs: secs.setdefault(q["sec"], []).append(q)
        for s, l in secs.items():
            bad = [q["n"] for q in l if not q["key"] or len(q["opts"]) not in (2, 3, 4, 5)]
            print("%s sec=%s  %d questions  opts=%s  missing-key/odd=%s" % (short, s, len(l), sorted({len(q['opts']) for q in l}), bad))
