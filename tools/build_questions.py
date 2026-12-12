"""Build questions.js from the source files in tools/src.

Usage:  python -I tools/build_questions.py

Order in the output: assessments, then selected past questions, then AI-made questions;
within each, Python lectures 1-8 and then Linear Algebra modules 1-5, in question order.

Sources
  tools/src/assess/<ch>.txt   assessment questions, wording as in the PDFs   (=== <sub> #n pg=P key=x)
  tools/src/expl/<ch>.txt     one explanation per assessment question        (=== <sub> #n)
  tools/src/past.txt          selected past questions                        (=== <ch> <sub> #n pg=P key=x)
  tools/src/expl/past.txt     their explanations                             (=== #n)
  tools/src/ai/<ch>.txt       AI-made questions, explanation included        (=== <sub> #n t=.. d=.. [key=x])
  tools/src/sqb/questions.json  questions taken from github.com/Os17re/Study-Question-Bank that were not here yet
  tools/src/exam/dec12.txt    the 12 December exam                           (=== <ch> #n pg=P src=.. key=x)

Schema of one question (the OS site's fields, extended):
  id, ch, tp, t, q, o, a, e, from   as in the OS site; from is a list of {s, qn, pg}
  course  "py" | "la" | "ex" (the 12 December exam)
  src     "assess" | "past" | "ai" | "shot" | "recall" | "sqb" (exam: from a screenshot / recalled afterwards)
  sub     LA section such as "4.2" (null for Python)
  ref     lecture / section reference, shown in place of the OS site's slide reference (sl)
  d       difficulty of an AI-made question: "easy" | "medium" | "hard"
  note    optional remark shown with the solution (past questions)
"""
import json, pathlib, re, sys

sys.stdout.reconfigure(encoding="utf-8")
ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "tools" / "src"

PY = {
    "py1": "Introduction to Python & Programming",
    "py2": "Print, Variables and Errors",
    "py3": "Containers: Lists, Dictionaries, Sets & Tuples",
    "py4": "Conditions: Making Decisions in Code",
    "py5": "Loops: Repeating Work",
    "py6": "Functions",
    "py7": "Object-Oriented Programming",
    "py8": "NumPy and Vectorized Computing",
}
LA = {
    "la1": ("Vectors and Geometry", {"1.1": "Vectors", "1.2": "Dot products and distance"}),
    "la2": ("Matrices", {"2.1": "Matrices and Matrix Operations", "2.2": "Product of Matrices"}),
    "la3": ("Systems of Linear Equations", {"3.1": "Systems of Linear Equations",
                                            "3.2 & 3.3": "The Idea of Elimination and Back Substitution"}),
    "la4": ("Column Space and Projection", {"4.1": "Column Space and Matrix Rank",
                                            "4.2": "Projection of a Vector onto Another Vector",
                                            "4.3": "Projection of a Vector onto a Plane"}),
    "la5": ("Least Squares and Linear Regression", {"5.1": "Linear Regression with Three Data Points",
                                                    "5.2": "Global Carbon Emissions Example"}),
}
PDF_PY = {
    "py1": "Lecture 1 - Introduction to Python & Programming Assessments.pdf",
    "py2": "Lecture 2 - Print, Variables and Errors Assessments.pdf",
    "py3": "Lecture 3 - Containers Lists, Dictionaries, Sets & Tuples Assessments.pdf",
    "py4": "Lecture 4 - Conditions Making Decisions in Code Assessments.pdf",
    "py5": "Lecture 5 - Loops Repeating Work Assessments.pdf",
    "py6": "Lecture 6 - Functions Assessments.pdf",
    "py7": "Lecture 7 - Object-Oriented Programming Assessments.pdf",
    "py8": "Lecture 8 - NumPy and Vectorized Computing Assessments.pdf",
}
PDF_LA = {
    "la1": "Module 1 (1.1, 1.2) Assessments.pdf",
    "la2": "Module 2 (2.1, 2.2) Assessments.pdf",
    "la3": "Module 3 (3.1, 3.2, 3.3) Assessments.pdf",
    "la4": "Module 4 (4.1, 4.2, 4.3) Assessments.pdf",
    "la5": "Module 5 (5.1, 5.2) Assessments.pdf",
}
# Topic tags for the selected past questions (shown on the card and in "Selected past questions").
PAST_TP = {4: "Linear independence", 9: "Quotes inside strings", 13: "Linear vs non-linear systems",
           14: "Operator precedence", 20: "Dictionary keys()", 25: "Deleting from a list",
           31: "Nested list indexing"}
# 12 December exam: one chapter per topic, in the order of the solved PDF
EXAM = {"ex1": "Python", "ex2": "Linear Algebra", "ex3": "Calculus", "ex4": "Statistics & Probability"}
EXAM_FILE = "Today's Exam Questions - Solved.pdf"
EXAM_NOTE = {"recall": "Recalled by a student after the exam: the idea is from the real exam, but the exact numbers and options were written for practice.",
             "shot": "Copied exactly from a screenshot of the exam."}
PAST_NOTE = "The past paper has no answer key. This answer was worked out and checked here; it is not an official key."

HEAD = re.compile(r"^=== ", re.M)


def blocks(path):
    """Split a source file into (header, {'q': text, '<part>': text, ...}) blocks; '#' lines before the first block are comments."""
    text = path.read_text(encoding="utf-8")
    out = []
    for part in HEAD.split(text)[1:]:
        head, body = part.split("\n", 1)
        f = re.split(r"^--- (\w+)\n", body, flags=re.M)
        d = {"q": f[0].strip("\n")}
        for k, v in zip(f[1::2], f[2::2]):
            d[k] = v.strip("\n")
        out.append((head.strip(), d))
    return out


def expl_map(path):
    m = {}
    for head, d in blocks(path):
        m[head] = d["q"]
    return m


def opts(d, letters="abcdefg"):
    keys = [k for k in letters if k in d]
    return keys, [d[k] for k in keys]


def kind(options):
    return "tf" if [o.strip() for o in options] == ["True", "False"] else "mcq"


def chapter_list():
    ch = {}
    for k, title in PY.items():
        n = int(k[2:])
        ch[k] = {"course": "py", "n": n, "title": title, "label": f"Lecture {n}", "subs": []}
    for k, (title, subs) in LA.items():
        n = int(k[2:])
        ch[k] = {"course": "la", "n": n, "title": title, "label": f"Module {n}",
                 "subs": [{"id": s, "title": t} for s, t in subs.items()]}
    for k, title in EXAM.items():
        ch[k] = {"course": "ex", "n": int(k[2:]), "title": title, "label": f"Part {k[2:]}", "short": title, "subs": []}
    return ch


def ref_of(ch, sub):
    if ch.startswith("py"):
        return f"Lecture {ch[2:]} — {PY[ch]}"
    return f"Module {ch[2:]}, section {sub} — {LA[ch][1][sub]}"


def sid(sub):
    return sub.replace(" & ", "-")


def build():
    sources, questions = {}, []
    for ch, f in PDF_PY.items():
        sources[f"A-{ch}"] = {"id": f"A-{ch}", "label": f"Python Lecture {ch[2:]} Assessments",
                              "file": f"Python Assessments/{f}"}
    for ch, f in PDF_LA.items():
        sources[f"A-{ch}"] = {"id": f"A-{ch}", "label": f"Linear Algebra Module {ch[2:]} Assessments",
                              "file": f"Linear Algebra Assessments/{f}"}
    sources["P25"] = {"id": "P25", "label": "KAUST 2025 past paper", "file": "Kaust 2025_pastpapers.pdf"}
    sources["AI"] = {"id": "AI", "label": "AI-made practice question", "file": None}

    # 1. assessments
    for ch in list(PY) + list(LA):
        ex = expl_map(SRC / "expl" / f"{ch}.txt")
        for head, d in blocks(SRC / "assess" / f"{ch}.txt"):
            m = re.match(r"(\S+(?: & \S+)?) #(\d+) pg=(\d+) key=(\w)$", head)
            sub, n, pg, key = m.group(1), int(m.group(2)), int(m.group(3)), m.group(4)
            keys, o = opts(d)
            t = kind(o)
            e = ex.pop(f"{sub} #{n}")
            q = {"id": f"{ch}-a-{sid(sub)}-{n}" if ch.startswith("la") else f"{ch}-a-{n}",
                 "course": ch[:2], "ch": ch, "sub": None if sub == "-" else sub, "src": "assess",
                 "tp": PY[ch] if ch.startswith("py") else f"{sub} {LA[ch][1][sub]}",
                 "ref": ref_of(ch, sub), "t": t, "q": d["q"], "e": e,
                 "from": [{"s": f"A-{ch}", "qn": f"Q{n}" if sub == "-" else f"{sub} Q{n}", "pg": pg}],
                 "a": keys.index(key)}
            if t == "mcq":
                q["o"] = o
            questions.append(q)
        if ex:
            raise SystemExit(f"{ch}: explanations without a question: {sorted(ex)}")

    # 2. selected past questions, in exam order
    ex = expl_map(SRC / "expl" / "past.txt")
    for head, d in blocks(SRC / "past.txt"):
        m = re.match(r"(\w+) (\S+) #(\d+) pg=(\d+) key=(\w)$", head)
        ch, sub, n, pg, key = m.group(1), m.group(2), int(m.group(3)), int(m.group(4)), m.group(5)
        sub = None if sub == "-" else sub
        keys, o = opts(d)
        questions.append({"id": f"{ch}-p-{n}", "course": ch[:2], "ch": ch, "sub": sub, "src": "past",
                          "tp": PAST_TP[n], "ref": ref_of(ch, sub), "t": kind(o), "q": d["q"],
                          "o": o, "a": keys.index(key), "e": ex.pop(f"#{n}"), "note": PAST_NOTE,
                          "from": [{"s": "P25", "qn": f"Q{n}", "pg": pg}]})
    if ex:
        raise SystemExit(f"past: explanations without a question: {sorted(ex)}")

    # 3. AI-made questions
    for ch in list(PY) + list(LA):
        for head, d in blocks(SRC / "ai" / f"{ch}.txt"):
            m = re.match(r"(\S+(?: & \S+)?) #(\d+) t=(\w+) d=(\w+)(?: key=(\w))?$", head)
            sub, n, t, diff, key = m.group(1), int(m.group(2)), m.group(3), m.group(4), m.group(5)
            q = {"id": f"{ch}-ai-{sid(sub)}-{n}" if ch.startswith("la") else f"{ch}-ai-{n}",
                 "course": ch[:2], "ch": ch, "sub": None if sub == "-" else sub, "src": "ai", "d": diff,
                 "tp": PY[ch] if ch.startswith("py") else f"{sub} {LA[ch][1][sub]}",
                 "ref": ref_of(ch, sub), "t": t, "q": d["q"], "e": d["e"],
                 "from": [{"s": "AI", "qn": f"#{n}" if sub == "-" else f"{sub} #{n}", "pg": None}]}
            if t == "mcq":
                keys, o = opts(d, "abcd")   # in AI files "--- e" is the explanation, not an option
                q["o"], q["a"] = o, keys.index(key)
            elif t == "tf":
                q["a"] = "ab".index(key)
            else:
                q["a"] = d["ans"]
            questions.append(q)

    # 4. questions from the Study Question Bank (github.com/Os17re/Study-Question-Bank) that this bank did not have
    sources["SQB"] = {"id": "SQB", "label": "Study Question Bank", "file": "github.com/Os17re/Study-Question-Bank"}
    for r in json.loads((SRC / "sqb" / "questions.json").read_text(encoding="utf-8")):
        ch, sub = r["ch"], r["sub"]
        q = {"id": r["id"], "course": ch[:2], "ch": ch, "sub": sub, "src": "sqb",
             "tp": PY[ch] if ch.startswith("py") else f"{sub} {LA[ch][1][sub]}",
             "ref": ref_of(ch, sub), "t": kind(r["o"]), "q": r["q"], "e": r["e"], "a": r["a"],
             "from": [{"s": "SQB", "qn": r["from"], "pg": None}]}
        if q["t"] == "mcq": q["o"] = r["o"]
        if r["note"]: q["note"] = r["note"]
        questions.append(q)

    # 5. the 12 December exam
    sources["X12"] = {"id": "X12", "label": "12 December exam (solved)", "file": EXAM_FILE}
    for head, d in blocks(SRC / "exam" / "dec12.txt"):
        m = re.match(r"(ex\d) #(\d+) pg=(\d+) src=(shot|recall) key=(\w)$", head)
        ch, n, pg, src, key = m.group(1), int(m.group(2)), int(m.group(3)), m.group(4), m.group(5)
        keys, o = opts(d, "abcd")
        questions.append({"id": f"ex-{n}", "course": "ex", "ch": ch, "sub": None, "src": src,
                          "tp": EXAM[ch], "ref": f"12 December exam — {EXAM[ch]}", "t": kind(o), "q": d["q"],
                          "o": o, "a": keys.index(key), "e": d["e"], "note": EXAM_NOTE[src],
                          "from": [{"s": "X12", "qn": f"Q{n}", "pg": pg}]})

    return {"chapters": chapter_list(), "sources": sources, "questions": questions}


if __name__ == "__main__":
    data = build()
    js = ("// Generated by tools/build_questions.py from tools/src. Do not edit by hand.\n"
          "window.QDATA = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n")
    (ROOT / "questions.js").write_text(js, encoding="utf-8")
    qs = data["questions"]
    from collections import Counter
    print(len(qs), "questions:", dict(Counter(q["src"] for q in qs)), dict(Counter(q["course"] for q in qs)),
          dict(Counter(q["t"] for q in qs)))
