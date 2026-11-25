"""Turn the visual HTML lines from spans2html.py into editable per-chapter source files.

Usage:  python -I tools/build_drafts.py py1 la1 ...  ->  tools/src/drafts/<short>.txt

File format (also used by the hand-corrected files in tools/src/assess/):
    === <sub> #<n> pg=<page> key=<letter>
    <question HTML>
    --- a
    <option HTML>
    --- b
    ...
Code lines become <pre> blocks; prose lines that wrap are joined with a space.
"""
import re, sys, json, pathlib, html

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "out"
DRAFTS = HERE / "src" / "drafts"

TAG = re.compile(r"<[^>]+>")
def plain(h): return html.unescape(TAG.sub("", h))
QRE = re.compile(r"^\s*(\d+)[\.\)](?!\d)\s*(.*)$")
ORE = re.compile(r"^\s*([a-g])[\.\)]\s?(.*)$")
SECRE = re.compile(r"^(\d\.\d(?:\s*&\s*\d\.\d)?)\s+[A-Z]")

def strip_lead(h, n):
    """Remove the leading 'n.' / 'a)' label (and its <b>) from an HTML line."""
    h = re.sub(r"^\s*(<b>)?\s*" + re.escape(n) + r"\s*[\.\)]\s*(</b>)?\s?", "", h, count=1)
    if re.match(r"^[^<]*</b>", h): h = "<b>" + h     # the label and a bold first word shared one <b>
    return h

def is_code(h):
    s = h.strip()
    return s.startswith("<code>") and s.endswith("</code>") and s.count("<code>") == 1

def assemble(lines, option=False):
    if option and len([x for x in lines if x.strip()]) == 1 and is_code(lines[0]):
        return lines[0].strip()          # a one-line code option stays inline
    out, pre, para = [], [], []
    def flush_para():
        if para: out.append(" ".join(x.strip() for x in para)); para.clear()
    def flush_pre():
        if pre:
            body = "\n".join(TAG.sub("", x) for x in pre)   # keep entity escapes, drop <code>
            out.append("<pre>" + body + "</pre>"); pre.clear()
    for h in lines:
        if not h.strip(): continue
        if is_code(h): flush_para(); pre.append(h.strip()[6:-7] if False else h)
        else: flush_pre(); para.append(h)
    flush_para(); flush_pre()
    return "\n".join(out)

def parse(short):
    keys = {}
    raw = json.loads((OUT / (short + ".raw.json")).read_text(encoding="utf-8"))
    for q in raw: keys[(q["sec"], q["n"])] = q["key"]
    qs, cur, sec, opt, inkey = [], None, None, None, False
    for f in sorted((OUT / short).glob("p*.html.txt")):
        pg = int(f.name[1:3])
        for h in f.read_text(encoding="utf-8").splitlines():
            p = plain(h).strip()
            if re.match(r"^(Lecture|Module) \d", p) or p in ("Assessments",) or "@sirr" in p or "لالستفسار" in p: continue
            if p.lower().startswith("answer key"): inkey = True; cur = None; continue
            ms = SECRE.match(p)
            if ms and not QRE.match(p) and (cur is None or len(cur["opts"]) >= 2 or inkey):
                sec = re.sub(r"\s+", " ", ms.group(1)); cur = None; inkey = False; continue
            m = QRE.match(p)
            expected = (qs[-1]["n"] + 1) if (qs and qs[-1]["sec"] == sec) else 1
            if m and int(m.group(1)) == expected and (cur is None or len(cur["opts"]) >= 2 or not cur["opts"]) and (cur is None or cur["opts"] or True):
                if inkey: inkey = False
                cur = {"n": expected, "sec": sec, "pg": pg, "q": [strip_lead(h, m.group(1))], "opts": {}}
                qs.append(cur); opt = None; continue
            if inkey or cur is None: continue
            mo = ORE.match(p)
            nxt = chr(ord("a") + len(cur["opts"]))
            if mo and mo.group(1) == nxt:
                opt = nxt; rest = strip_lead(h, nxt)
                cur["opts"][opt] = [rest] if rest.strip() else []; continue
            (cur["opts"][opt] if opt else cur["q"]).append(h)
    for q in qs: q["key"] = keys.get((q["sec"], q["n"]))
    return qs

def tidy(h):
    """Safe, mechanical clean-ups only. Anything structural (fractions, matrices) is fixed by hand."""
    h = h.replace(" ", " ").replace("· · ·", "⋯").replace("ǁ", "‖").replace("∥", "‖")
    h = re.sub("\u0338\\s*=|=\\s*\u0338", "≠", h); h = re.sub("\u0338\\s*∈|∈\\s*\u0338", "∉", h)
    h = re.sub("<b>([^<]*[A-Za-z])</b><i>ˆ</i>", "<b>\\1\u0302</b>", h)            # bold x-hat: the accent is a separate span
    h = re.sub("ˆ([A-Za-z])", "\\1\u0302", h)                                 # TeX \hat{x} comes out as "ˆx"
    for _ in range(2): h = re.sub(r"<(b|i)>([ \t]+)", r"\2<\1>", h)          # "for<i> every</i>" -> "for <i>every</i>"
    h = h.replace("</sub><sub>", "").replace("</sup><sup>", "")
    h = re.sub(r"\)\s*=<sup>T</sup>\s*", ")<sup>T</sup> = ", h)   # (AB)ᵀ = … : the T was sorted after the '='

    h = re.sub(r"<(sub|sup)>\s*</\1>", "", h)
    h = re.sub(r"[ \t]+<(sub|sup)>", r"<\1>", h)
    h = re.sub(r"[ \t]+</(sub|sup)>", r"</\1>", h)
    h = re.sub(r"√ (\d+)", lambda m: "\\(\\sqrt{%s}\\)" % m.group(1), h)
    return h

def write(short, qs):
    DRAFTS.mkdir(parents=True, exist_ok=True)
    out = []
    for q in qs:
        out.append("=== %s #%d pg=%d key=%s" % (q["sec"] or "-", q["n"], q["pg"], q["key"]))
        out.append(assemble(q["q"]))
        for k, v in q["opts"].items():
            out.append("--- " + k); out.append(assemble(v, option=True))
    (DRAFTS / (short + ".txt")).write_text(tidy("\n".join(out)) + "\n", encoding="utf-8")

if __name__ == "__main__":
    for sh in sys.argv[1:]:
        qs = parse(sh); write(sh, qs)
        secs = {}
        for q in qs: secs.setdefault(q["sec"], []).append(q)
        print(sh, {s: len(l) for s, l in secs.items()}, "no key:", [q["n"] for q in qs if not q["key"]], "odd opts:", [q["n"] for q in qs if len(q["opts"]) != 4])
