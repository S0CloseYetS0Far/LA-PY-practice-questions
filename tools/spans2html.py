"""Rebuild each assessment page as visual lines of light HTML (<b>, <i>, <sub>, <sup>) from the PDF's font spans.

The plain text layer loses bold vectors (u vs **u**), italics and sub/superscripts, and it emits
superscripts (the 3 in R^3) far away from the base character. Here every span is placed by its
position on the page, so  ℝ + small raised "3"  becomes  ℝ<sup>3</sup>.

Usage:  python -I tools/spans2html.py la1 la2 ...   ->  tools/out/<short>/pNN.html.txt (one visual line per line)
Matrices and fractions drawn over several lines still need to be typed by hand from the page renders.
"""
import sys, re, json, pathlib, warnings
import pymupdf

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "out"
SRC = HERE.parent.parent
FILES = {}
for f in list((SRC / "Python Assessments").glob("*.pdf")) + list((SRC / "Linear Algebra Assessments").glob("*.pdf")):
    m = re.match(r"(Lecture|Module) (\d+)", f.stem)
    FILES[("py" if m.group(1) == "Lecture" else "la") + m.group(2)] = f

# Module 3 uses Type3 fonts with no style flags; these ids were identified by looking at the page renders.
STYLE = {"la3": {"Type3 (226 0 R)": "i", "Type3 (261 0 R)": "b", "Type3 (7 0 R)": "b"}}

def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def mono_fonts(doc):
    """Fonts whose glyphs all have the same advance (about 0.6 em) are the code font."""
    import statistics
    r = {}
    for page in doc:
        for b in page.get_text("dict")["blocks"]:
            for l in b.get("lines", []):
                for s in l["spans"]:
                    if len(s["text"]) >= 6:
                        r.setdefault(s["font"], []).append((s["bbox"][2] - s["bbox"][0]) / len(s["text"]) / s["size"])
    return {f for f, v in r.items() if len(v) >= 3 and abs(statistics.mean(v) - 0.6) < 0.01 and statistics.pstdev(v) < 0.006}

def page_lines(page, mono=(), style=None):
    style = style or {}
    spans = []
    for b in page.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            for s in l["spans"]:
                if not s["text"]: continue
                spans.append(s)
    if not spans: return []
    body = max(set(round(s["size"], 1) for s in spans), key=lambda z: sum(len(s["text"]) for s in spans if round(s["size"], 1) == z))
    big = [s for s in spans if s["size"] >= body - 0.5 or s["font"] in mono]   # inline code is set a bit smaller but is not a script
    small = [s for s in spans if s["size"] < body - 0.5 and s["font"] not in mono]
    # visual lines from full-size spans, keyed by baseline
    rows = []
    for s in sorted(big, key=lambda s: (round(s["origin"][1], 0), s["origin"][0])):
        y = s["origin"][1]
        for r in rows:
            if abs(r["y"] - y) < 2.0: r["spans"].append(s); break
        else: rows.append({"y": y, "spans": [s]})
    # attach small spans (sub/superscripts) to the nearest row by vertical position
    for s in small:
        cy = (s["bbox"][1] + s["bbox"][3]) / 2
        best = min(rows, key=lambda r: abs(r["y"] - 3 - cy)) if rows else None
        if best is None or abs(best["y"] - 3 - cy) > 9:
            rows.append({"y": s["origin"][1], "spans": [s]}); continue
        s = dict(s); s["_kind"] = "sub" if s["origin"][1] > best["y"] + 0.8 else "sup"
        best["spans"].append(s)
    out = []
    rows = [r for r in rows if not re.search(r"Page \d+ of \d+", "".join(s["text"] for s in r["spans"]))]
    for r in sorted(rows, key=lambda r: r["y"]):
        h, prev_end = "", None
        for s in sorted(r["spans"], key=lambda s: s["bbox"][0]):
            raw = s["text"]
            fn = s["font"]
            if fn.startswith("MSBM"): raw = raw.replace("R", "ℝ").replace("N", "ℕ").replace("Z", "ℤ")
            if fn.startswith("CMEX"):
                raw = raw.replace('"', "").replace("#", "")          # bracket pieces of matrices (typed by hand)
                raw = raw.replace("P", "∑").replace("h", "⟨").replace("i", "⟩").replace("q", "√")
                if not raw.strip(): continue
            t = esc(raw)
            bold = bool(s["flags"] & 16) or "Bold" in fn or style.get(fn) == "b"
            ital = bool(s["flags"] & 2) or "Italic" in fn or "Oblique" in fn or style.get(fn) == "i"
            if fn.startswith("CM"): ital = fn.startswith("CMMI") and any(c.isalpha() for c in raw)   # TeX symbol fonts: only letters are italic
            if bold and t.strip(): t = "<b>" + t + "</b>"
            if ital and t.strip(): t = "<i>" + t + "</i>"
            if s["font"] in mono: t = "<code>" + esc(s["text"]) + "</code>"
            k = s.get("_kind")
            if k: t = "<%s>%s</%s>" % (k, t, k)
            # a gap between spans that the text does not cover means a missing space
            if prev_end is not None and s["bbox"][0] - prev_end > 1.8 and not h.endswith(" ") and not s["text"].startswith(" ") and not k:
                h += " "
            h += t; prev_end = s["bbox"][2]
        h = re.sub(r"</b><b>", "", h); h = re.sub(r"</i><i>", "", h); h = re.sub(r"</code><code>", "", h)
        out.append((round(r["y"], 1), h.rstrip()))
    # a blank line inside a code block has no text, so it only shows as a bigger gap between two code rows
    iscode = lambda h: h.startswith("<code>") and h.endswith("</code>") and h.count("<code>") == 1
    gaps = [b[0] - a[0] for a, b in zip(out, out[1:]) if iscode(a[1]) and iscode(b[1])]
    if gaps:
        step = min(gaps)
        res = [out[0]]
        for a, b in zip(out, out[1:]):
            if iscode(a[1]) and iscode(b[1]) and b[0] - a[0] > 1.6 * step:
                res.extend([(a[0] + step, "<code></code>")] * (round((b[0] - a[0]) / step) - 1))
            res.append(b)
        out = res
    return out

def main(shorts):
    for sh in shorts:
        d = pymupdf.open(FILES[sh])
        mono = mono_fonts(d)
        for i, page in enumerate(d, 1):
            lines = page_lines(page, mono, STYLE.get(sh))
            (OUT / sh / ("p%02d.html.txt" % i)).write_text("\n".join(h for _, h in lines), encoding="utf-8")
        print(sh, d.page_count, "pages")

if __name__ == "__main__":
    warnings.simplefilter("ignore")
    main(sys.argv[1:])
