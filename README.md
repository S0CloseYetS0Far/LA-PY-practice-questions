# LA-PY Practice Questions

**Open the site: https://s0closeyets0far.github.io/LA-PY-practice-questions/**

An interactive question bank for the KAUST Python and Linear Algebra courses. There are 784 questions, each with its answer and an explanation:

| | Python (8 lectures) | Linear Algebra (5 modules) |
|---|---|---|
| Lecture assessments | 237 | 350 |
| Selected 2025 past-paper questions | 5 | 2 |
| AI-made practice questions | 80 | 110 |

- Switch between the two courses at the top of the home page.
- Practise a whole lecture or module, all of them mixed, a single Linear Algebra section, or the selected past questions in paper order.
- Filter by question type (multiple choice, true/false, written) and by source (assessments, past paper, AI-made).
- Each question shows its source and the lecture or section it comes from. AI-made questions also show a difficulty.
- **Print** on a card makes a paper exam with an answer key at the end.
- Your answers are saved in your own browser only.

Keys: <kbd>←</kbd> <kbd>→</kbd> move between questions, <kbd>1</kbd>–<kbd>6</kbd> pick an option, <kbd>Enter</kbd> shows the solution.

Math is rendered with [KaTeX](https://katex.org), included in `vendor/katex` (MIT licence), so no CDN is needed.

## Rebuilding

`questions.js` is generated from the text files in `tools/src`. Do not edit it by hand.

```sh
sh tools/check_all.sh
```

This rebuilds `questions.js` and `page.html`, then runs the checks:
- `tools/validate.js` checks the structure and renders every formula with KaTeX.
- `tools/check_la.py` and `tools/check_ai_la.py` check the Linear Algebra answers with NumPy.
- `tools/run_ai.py` runs the AI-made Python snippets.

It needs Python 3 with NumPy, and Node.js.
