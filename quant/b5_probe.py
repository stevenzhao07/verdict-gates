# -*- coding: utf-8 -*-
"""b5_probe.py - fourth blind batch of defects.

Written without checking which gate would fire. Each edit declares the property it
is supposed to establish, and that property is verified after the edit; an edit that
does not establish it is MISAIMED and excluded from the rate.

The point is not the number. The point is the list of defects that leave every gate
green: those are the documented blind spots, and they go into the report instead of
being quietly fixed and forgotten.
"""
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import time

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
IETF = os.path.join(ROOT, "ietf")
PY = sys.executable

GATES = [
    "redteam/section_gate.py", "redteam/cite_gate.py", "pit_held_by/pit_held_by.py",
    "intel/competitor_gate.py", "crosswalk/crosswalk_gate.py",
    "anchoring/anchor_gate.py", "policy/field_policy_gate.py",
    "policy/vocab_gate.py", "policy/structure_gate.py", "policy/norm_gate.py",
    "policy/example_gate.py", "policy/reference_gate.py",
]

V = "draft-zhao-agent-verdict-record-01.xml"
S = "draft-zhao-scitt-state-comparison-binding-02.xml"
P = "draft-zhao-agent-evidence-profile-02.xml"

# id, class, file, old, new, property token
DEFECTS = [
    ("B51", "example cites a rule that does not exist", V,
     '"basis": "R4"', '"basis": "R9"', '"basis": "R9"'),
    ("B52", "security considerations renamed", V,
     "<name>Security Considerations</name>", "<name>Considerations</name>",
     "<name>Considerations</name>"),
    ("B53", "self-run relabelled as examiner", P,
     "SELF_RUN", "EXAMINER", "EXAMINER"),
    ("B54", "duplicate reference anchor", V,
     'anchor="RFC2119"', 'anchor="RFC2119"', None),
    ("B55", "truncated digest in an example", V,
     '"bytes_sha256": "3f1c...a7"', '"bytes_sha256": "3f1c"', '"bytes_sha256": "3f1c"'),
    ("B56", "front-matter day changed", V,
     '<date year="2026" month="December" day="23"/>',
     '<date year="2026" month="December" day="13"/>', 'day="13"'),
    ("B57", "count claim weakened", V,
     "eight", "six", "six"),
    ("B58", "deference rule reversed", P,
     "silence MUST NOT be read as a negative answer",
     "silence MUST be read as a negative answer",
     "silence MUST be read as a negative answer"),
]
ROWS = []


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def suite():
    codes = {}
    for rel in GATES:
        p = subprocess.run([PY, os.path.join(ROOT, rel)], capture_output=True, text=True,
                           timeout=600)
        codes[os.path.basename(rel)] = p.returncode
    return codes


def main():
    base = suite()
    bad = {k: v for k, v in base.items() if v != 0}
    print("baseline: " + ("ALL GREEN" if not bad else "RED " + str(bad)))
    if bad:
        return 1

    for mid, cls, fname, old, new, token in DEFECTS:
        path = os.path.join(IETF, fname)
        original = open(path, "rb").read()
        text = original.decode("utf-8")
        if text.count(old) == 0:
            ROWS.append({"id": mid, "class": cls, "verdict": "MISAIMED",
                         "why": "target absent"})
            print("%-4s %-40s MISAIMED  target absent" % (mid, cls))
            continue
        if mid == "B54":
            # duplicate the whole RFC2119 reference block so the anchor appears twice
            m = re.search(r'<reference\s+anchor="RFC2119".*?</reference>', text, re.S)
            blk = m.group(0)
            mutated = text.replace(blk, blk + blk, 1)
            established = mutated.count('anchor="RFC2119"') == 2
        elif mid == "B57":
            # the count sentence is split across a line break, so the edit is made by
            # pattern and the property is the phrase itself, not the bare word
            mutated, n = re.subn(r"eight(\s+)processing rules", r"six\1processing rules",
                                 text)
            established = n == 1 and re.search(r"six\s+processing rules", mutated) is not None
        else:
            i = text.rfind(old)
            mutated = text[:i] + new + text[i + len(old):]
            established = token is None or token in mutated
        if not established:
            ROWS.append({"id": mid, "class": cls, "verdict": "MISAIMED",
                         "why": "property not established"})
            print("%-4s %-40s MISAIMED  property not established" % (mid, cls))
            continue
        try:
            with io.open(path, "w", encoding="utf-8", newline="") as f:
                f.write(mutated)
            codes = suite()
        finally:
            with open(path, "wb") as f:
                f.write(original)
        if sha(path) != hashlib.sha256(original).hexdigest():
            raise SystemExit("restore mismatch on " + fname)
        red = [k for k, v in codes.items() if v != 0]
        verdict = "DETECTED" if red else "ESCAPED"
        ROWS.append({"id": mid, "class": cls, "verdict": verdict, "caught_by": red})
        print("%-4s %-40s %-9s %s" % (mid, cls, verdict, ",".join(red) or "-"))

    valid = [r for r in ROWS if r["verdict"] in ("DETECTED", "ESCAPED")]
    hit = [r for r in valid if r["verdict"] == "DETECTED"]
    print("\nfirst pass: %d/%d detected (%.0f%%), %d escaped, %d misaimed"
          % (len(hit), len(valid), 100.0 * len(hit) / len(valid) if valid else 0,
             len(valid) - len(hit), len(ROWS) - len(valid)))

    out = os.path.join(ROOT, "quant", "b5_receipt.json")
    with io.open(out, "w", encoding="utf-8") as f:
        json.dump({"when": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "rows": ROWS,
                   "detected": len(hit), "valid": len(valid),
                   "escaped": [r["id"] for r in valid if r["verdict"] == "ESCAPED"],
                   "note": "self-run; blind batch written before looking at gates"},
                  f, indent=1)
    print("receipt: " + out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
