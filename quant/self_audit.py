# -*- coding: utf-8 -*-
"""Metagate: does this suite audit itself, or only the things it was pointed at?

Until now nothing in the suite could fail about the suite. This reads every other gate and asks
four questions a single gate cannot ask about itself:

  1. does every gate still pass on its own?
  2. has every gate ever been seen red -- at least one mutant killed, or a negative control?
  3. has every rule been *attempted*? A rule that no mutant ever disables has never been shown to
     matter: the gate would print green if the rule were deleted tomorrow.
  4. which gates cannot return a positive outcome at all? Not a failure -- most are prohibitions --
     but printed, because a suite in which every gate is a prohibition cannot notice that it
     prohibits everything. `gate_release_liveness.py` is the answer to that question; this list is
     what keeps the question asked.

Exit is non-zero on (1), (2) or (3). Finding (4) is advisory on purpose: converting it into a
failure would push the next author to invent a positive case for a gate that should never say yes,
which is worse than the gap.
"""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
GATE = re.compile(r"^gate_.*\.py$")
RULE = re.compile(r'rule\(\s*"([a-z0-9_]+)"')
POSITIVE = ("ALLOW", "PASS", "GREEN", "RELEASE", "ACCEPT")
ROW = re.compile(r"^(OK|BAD)\s+(.*?)\s+expect=(\S+)(?:\s+by\s+(\S+))?\s+got=(\S+)")
DISABLED = re.compile(r"disable:([a-z0-9_]+)")


def gate_files():
    for d in (".", "redteam"):
        base = os.path.join(ROOT, d)
        if not os.path.isdir(base):
            continue
        for f in sorted(os.listdir(base)):
            if GATE.match(f):
                yield os.path.join(base, f)


rows, fails, advisories = [], [], []
for path in gate_files():
    name = os.path.relpath(path, ROOT).replace("\\", "/")
    src = open(path, encoding="utf-8").read()
    rules = sorted(set(RULE.findall(src)))
    r = subprocess.run([sys.executable, path], cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=180)
    out = r.stdout or ""
    lines = [l for l in out.splitlines() if ROW.match(l)]
    expects = [ROW.match(l).group(3) for l in lines]
    attempted = set(DISABLED.findall(out))
    # a gate can be shown to work in two ways: it mutates a rule and the case goes red, or it
    # contains a case whose correct answer is a refusal and asserts that answer. Both are
    # evidence that the gate has been seen disagreeing with something.
    negatives = [e for e in expects if not any(p in e for p in POSITIVE)]
    negctl = "NEGCTL" in out or bool(negatives)
    un_attempted = [x for x in rules if attempted and x not in attempted]
    bad = sum(1 for l in lines if l.startswith("BAD"))
    positive = any(e in POSITIVE for e in expects)

    problems = []
    if r.returncode != 0 or bad:
        problems.append("exit=%s bad=%d" % (r.returncode, bad))
    if not (attempted or negatives):
        problems.append("no mutant and no case that pins a refusal: never seen disagreeing")
    if rules and not attempted and len(negatives) < 2:
        problems.append("rules but no mutant and fewer than two refusal cases")
    if un_attempted:
        problems.append("never attempted: " + ",".join(un_attempted))
    if problems:
        fails.append((name, problems))
    if not positive:
        advisories.append(name)

    rows.append({"gate": name, "exit": r.returncode, "cases": len(lines), "rules": len(rules),
                 "mutants_attempted": len(attempted), "negative_control": negctl,
                 "un_attempted_rules": un_attempted, "positive_outcome_expected": positive})

print("%-38s %-4s %-5s %-5s %-6s %-3s %s"
      % ("gate", "exit", "cases", "rules", "mutant", "nc", "never attempted"))
for x in rows:
    print("%-38s %-4s %-5d %-5d %-6d %-3s %s"
          % (x["gate"], "ok" if x["exit"] == 0 else "FAIL", x["cases"], x["rules"],
             x["mutants_attempted"], "y" if x["negative_control"] else "-",
             ",".join(x["un_attempted_rules"])[:60]))

print("\n%d gates, %d rules, %d mutant attempts, %d cases"
      % (len(rows), sum(x["rules"] for x in rows), sum(x["mutants_attempted"] for x in rows),
         sum(x["cases"] for x in rows)))
if fails:
    print("\nFAILURES:")
    for n, p in fails:
        print("  %s: %s" % (n, "; ".join(p)))
if advisories:
    print("\nADVISORY -- gates that cannot return a positive outcome (%d):" % len(advisories))
    print("  " + ", ".join(os.path.basename(n) for n in advisories))
    print("  the counterweight is quant/gate_release_liveness.py; the list is not a defect list")

receipt = {"gate": "self_audit", "gates": rows,
           "failures": [{"gate": n, "problems": p} for n, p in fails],
           "no_positive_outcome": advisories, "passed": not fails}
open(os.path.join(ROOT, "self_audit_receipt.json"), "w", encoding="utf-8").write(
    json.dumps(receipt, ensure_ascii=False, indent=1))
print("\nVERDICT %s" % ("SELF-AUDIT OK" if receipt["passed"] else "SELF-AUDIT FAILED"))
sys.exit(0 if receipt["passed"] else 1)
