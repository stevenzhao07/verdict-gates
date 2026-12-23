# -*- coding: utf-8 -*-
"""false_alarm_suite.py - twenty edits a reviewer would accept, run against the whole
gate suite. Every edit must leave the suite green.

A gate that fires on legitimate work is not a guard, it is noise, and noise is how a
gate ends up switched off. The detection number in QUANT_REPORT says what we catch;
this says what we do not break.

Each edit carries a declared property, checked after the edit is applied, so an edit
that silently fails to land is reported as MISAIMED rather than counted as clean.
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
T = "draft-zhao-point-in-time-verdicts-01.xml"
C = "draft-zhao-lifecycle-closure-records-01.xml"
P = "draft-zhao-agent-evidence-profile-02.xml"

REF3552 = ('<reference anchor="RFC3552"><front><title>Guidelines for Writing RFC Text '
           'on Security Considerations</title><author fullname="E. Rescorla"/>'
           '<author fullname="B. Korver"/><date year="2003" month="July"/></front>'
           '</reference>')

# id, class, file, old, new, property token
EDITS = [
    ("F01", "explanatory paragraph, verdict", V, "</section>",
     "<t>This paragraph explains the preceding rule and adds no requirement.</t></section>",
     "adds no requirement"),
    ("F02", "explanatory paragraph, state", S, "</section>",
     "<t>Readers may skip this note; it introduces no new obligation.</t></section>",
     "introduces no new obligation"),
    ("F03", "explanatory paragraph, time", T, "</section>",
     "<t>This closing note restates the motivation in plain words.</t></section>",
     "restates the motivation"),
    ("F04", "explanatory paragraph, closure", C, "</section>",
     "<t>A closing note: the record stays as written once published.</t></section>",
     "the record stays as written"),
    ("F05", "explanatory paragraph, profile", P, "</section>",
     "<t>This note tells the reader where to look next, nothing more.</t></section>",
     "where to look next"),
    ("F06", "retitle, verdict", V, "<name>Introduction</name>",
     "<name>Introduction and Scope</name>", "Introduction and Scope"),
    ("F07", "retitle, state", S, "<name>Introduction</name>",
     "<name>Introduction and Motivation</name>", "Introduction and Motivation"),
    ("F08", "reword, verdict", V, "This document", "This memo", "This memo"),
    ("F09", "bulleted list, time", T, "</section>",
     "<ul><li>Anchor, head and cosignatures are three inputs.</li></ul></section>",
     "three inputs"),
    ("F10", "ordered list, closure", C, "</section>",
     "<ol><li>Name the witness.</li><li>Name the finding.</li></ol></section>",
     "Name the witness"),
    ("F11", "informative reference, verdict", V, "</references>",
     REF3552 + "</references>", 'anchor="RFC3552"'),
    ("F12", "informative reference, state", S, "</references>",
     REF3552 + "</references>", 'anchor="RFC3552"'),
    ("F13", "informative reference, time", T, "</references>",
     REF3552 + "</references>", 'anchor="RFC3552"'),
    ("F14", "informative reference, profile", P, "</references>",
     REF3552 + "</references>", 'anchor="RFC3552"'),
    ("F15", "abstract sentence, verdict", V, "<abstract>",
     "<abstract><t>One sentence of context is added here.</t>",
     "One sentence of context"),
    ("F16", "abstract sentence, state", S, "<abstract>",
     "<abstract><t>Scope sentence added for the reader.</t>",
     "Scope sentence added"),
    ("F17", "definition list entry, closure", C, "</section>",
     "<dl><dt>Witness:</dt><dd>The record whose change is being answered.</dd></dl></section>",
     "The record whose change"),
    ("F18", "definition list entry, profile", P, "</section>",
     "<dl><dt>Manifest:</dt><dd>The list of files the package carries.</dd></dl></section>",
     "the package carries"),
    ("F19", "explicit digest name, verdict", V, "</section>",
     "<t>Digests in this format are SHA-256 values over consumed bytes.</t></section>",
     "SHA-256 values over consumed bytes"),
    ("F20", "reword, time", T, "This document", "This memo", "This memo"),
]
RESULTS = []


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


def run_edit(mid, cls, fname, old, new, token):
    path = os.path.join(IETF, fname)
    original = open(path, "rb").read()
    text = original.decode("utf-8")
    if text.count(old) == 0:
        return {"id": mid, "class": cls, "verdict": "MISAIMED", "why": "anchor absent"}
    i = text.rfind(old)
    mutated = text[:i] + new + text[i + len(old):]
    if token not in mutated:
        return {"id": mid, "class": cls, "verdict": "MISAIMED",
                "why": "declared property not established"}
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
    return {"id": mid, "class": cls,
            "verdict": "FALSE-ALARM" if red else "CLEAN", "caught_by": red}


def main():
    base = suite()
    bad = {k: v for k, v in base.items() if v != 0}
    print("baseline: " + ("ALL GREEN" if not bad else "RED " + str(bad)))
    if bad:
        return 1

    rows = []
    for mid, cls, fname, old, new, token in EDITS:
        r = run_edit(mid, cls, fname, old, new, token)
        rows.append(r)
        print("%-4s %-32s %-11s %s" % (mid, cls, r["verdict"],
                                       r.get("why") or ",".join(r.get("caught_by") or [])))

    valid = [r for r in rows if r["verdict"] in ("CLEAN", "FALSE-ALARM")]
    fa = [r for r in valid if r["verdict"] == "FALSE-ALARM"]
    print("\nlegal edits: %d valid, %d clean, %d false alarms, %d misaimed"
          % (len(valid), len(valid) - len(fa), len(fa), len(rows) - len(valid)))
    if valid:
        print("false-alarm rate: %.1f%%" % (100.0 * len(fa) / len(valid)))

    out = os.path.join(ROOT, "quant", "false_alarm_receipt.json")
    with io.open(out, "w", encoding="utf-8") as f:
        json.dump({"when": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "rows": rows,
                   "valid": len(valid), "false_alarms": len(fa),
                   "misaimed": len(rows) - len(valid),
                   "false_alarm_rate": round(100.0 * len(fa) / len(valid), 1) if valid else None,
                   "note": "self-run; a false alarm here means a gate fired on a legal edit"},
                  f, indent=1)
    print("receipt: " + out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
