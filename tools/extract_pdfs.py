"""Dump the text layer and a PNG render of every page of every source PDF.

Usage:  python -I tools/extract_pdfs.py [SOURCE_DIR]   (default: the folder above kaust-practice)
Output: tools/out/<short>/p<NN>.txt and p<NN>.png, plus tools/out/report.txt
The source PDFs are opened read-only and never modified.
"""
import sys, re, json, pathlib, warnings
import pymupdf

HERE = pathlib.Path(__file__).resolve().parent
SRC = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent.parent
OUT = HERE / "out"

def short(p):
    n = p.stem
    m = re.match(r"Lecture (\d+)", n)
    if m: return "py%s" % m.group(1)
    m = re.match(r"Module (\d+)", n)
    if m: return "la%s" % m.group(1)
    return "past"

def main():
    files = sorted(SRC.glob("Python Assessments/*.pdf")) + sorted(SRC.glob("Linear Algebra Assessments/*.pdf")) + [SRC / "Kaust 2025_pastpapers.pdf"]
    rep = []
    for f in files:
        d = pymupdf.open(f)
        od = OUT / short(f); od.mkdir(parents=True, exist_ok=True)
        for i, page in enumerate(d, 1):
            msgs = []
            try:
                txt = page.get_text()
            except Exception as e:
                txt = ""; msgs.append("text error: %s" % e)
            (od / ("p%02d.txt" % i)).write_text(txt, encoding="utf-8")
            try:   # word boxes, used to read answer-key tables row by row
                words = [[round(w[0], 1), round(w[1], 1), round(w[2], 1), round(w[3], 1), w[4]] for w in page.get_text("words")]
                (od / ("p%02d.words.json" % i)).write_text(json.dumps(words, ensure_ascii=False), encoding="utf-8")
            except Exception as e:
                msgs.append("words error: %s" % e)
            try:
                pix = page.get_pixmap(dpi=110 if short(f) != "past" else 150)
                pix.save(od / ("p%02d.png" % i))
            except Exception as e:
                msgs.append("render error: %s" % e)
            w = pymupdf.TOOLS.mupdf_warnings()
            if w: msgs.append("mupdf: " + w.replace("\n", " | "))
            rep.append("%s p%02d  chars=%d  %s" % (short(f), i, len(txt), "; ".join(msgs)))
        rep.append("%s = %s (%d pages)" % (short(f), f.name, d.page_count))
    (OUT / "report.txt").write_text("\n".join(rep), encoding="utf-8")
    print("\n".join(rep))

if __name__ == "__main__":
    warnings.simplefilter("ignore")
    main()
