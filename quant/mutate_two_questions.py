# -*- coding: utf-8 -*-
"""Mutation test for gate_two_questions.py: each mutant must make the gate go red.

A mutant that survives is a coverage finding, so every mutant is executed, not asserted.
"""
import os
import re
import subprocess
import sys
import tempfile

PY = sys.executable
GATE = r"C:\Users\SZYL\Doubao\chats\2026-12-21\new-chat-2\quant\gate_two_questions.py"
src = open(GATE, encoding="utf-8").read()

MUTANTS = [
    ("M1_drop_family_check",
     '    if value not in family:\n        return "reject", [f"value_{value}_not_in_{answers}_family"]\n',
     '    if value not in (COVERAGE | SUFFICIENCY):\n        return "reject", ["value_unknown"]\n'),
    ("M2_drop_domain_closure",
     '    missing = [d for d in policy["depends_on"] if d not in domain]',
     '    missing = []'),
    ("M3_allow_multiple_answers",
     '    if isinstance(answers, list):\n        return "reject", ["answers_is_more_than_one_question"]\n',
     '    if isinstance(answers, list):\n        answers = answers[0]\n'),
    ("M4_allow_absent_answers",
     '    if answers is None:\n        return "reject", ["answers_absent"]\n',
     '    if answers is None:\n        answers = "coverage"\n'),
]

results = []
for name, old, new in MUTANTS:
    if old not in src:
        results.append((name, "MUTANT_NOT_APPLIED", None))
        continue
    mutated = src.replace(old, new)
    fd, path = tempfile.mkstemp(suffix=".py", prefix=name + "_")
    os.close(fd)
    open(path, "w", encoding="utf-8").write(mutated)
    r = subprocess.run([PY, path], capture_output=True, text=True, encoding="utf-8", errors="replace")
    tail = [l for l in (r.stdout or "").splitlines() if l.startswith(("OK ", "BAD "))]
    killed = "killed" if r.returncode != 0 else "SURVIVED"
    results.append((name, killed, len([l for l in tail if l.startswith("BAD")])))
    os.unlink(path)

for name, outcome, n in results:
    print(f"{outcome:<16} {name}" + (f"  (cases turned red: {n})" if n else ""))
print()
print("killed:", sum(1 for _, o, _ in results if o == "killed"), "/", len(results))
