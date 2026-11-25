#!/bin/sh
# Rebuild questions.js and run every automated check.
#   sh tools/check_all.sh
# Python assessment snippets are listed with their real output by tools/run_python.py
# (python -I tools/run_python.py tools/src/assess/py3.txt), to compare with the keys by eye.
set -e
cd "$(dirname "$0")/.."
python -I tools/build_questions.py
python -I tools/make_page.py
node tools/validate.js
python -I tools/check_la.py
python -I tools/check_ai_la.py
# AI-made Python questions: run every snippet; compare each output with its key in tools/out/run_ai.txt
python -I tools/run_ai.py tools/src/ai/py*.txt > tools/out/run_ai.txt
echo "AI Python snippets run: $(grep -c '^## ' tools/out/run_ai.txt) (output in tools/out/run_ai.txt)"
