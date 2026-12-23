# -*- coding: utf-8 -*-
"""b4_probe.py - two instruments in one run: does a real defect get caught, and does
a legitimate edit get left alone.

The first version of this measurement only asked the first question, and it was easy
to fool: six of eighteen hand-written mutants never became the defect I intended.
So every edit below carries a declared property that is checked *after* the edit is
applied. An edit that fails its own property check is reported as MISAIMED and does
not count either way.

DEFECT batch: expected RED somewhere in the suite.
LEGAL batch:  expected GREEN everywhere - these are edits a reviewer would accept,
              and a gate that fires on them is producing noise, which is its own
              kind of failure.

Verdicts are per edit: DETECTED / MISSED / MISAIMED / CLEAN / FALSE-ALARM.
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

VERDICT = "draft-zhao-agent-verdict-record-01.xml"
STATE = "draft-zhao-scitt-state-comparison-binding-02.xml"
TIME = "draft-zhao-point-in-time-verdicts-01.xml"
CLOSURE = "draft-zhao-lifecycle-closure-records-01.xml"
PROFILE = "draft-zhao-agent-evidence-profile-02.xml"

DUP_ROW = ('<tr><td align="left">observation</td><td align="left">observation</td>'
           '<td align="left">Object: source, version, bytes_sha256, status (an absence '
           'label).</td></tr>')

# id, class, file, old, new, property checker(one of: present/absent/count/min)
DEFECTS = [
    ("D1", "digest name downgraded", VERDICT, "sha256", "sha1", ("present", "sha1")),
    ("D2", "negation removed", CLOSURE, "MUST NOT create a", "MUST create a",
     ("absent", "MUST NOT create a")),
    ("D3", "second abstract", CLOSURE, "<abstract>",
     "<abstract><t>x</t></abstract><abstract>", ("count", r"<abstract>", 2)),
    ("D4", "normative reference date", VERDICT, '<date year="2017" month="May"/>',
     '<date year="2016" month="May"/>', ("present", 'year="2016"')),
    ("D5", "duplicate data row", VERDICT, DUP_ROW, DUP_ROW + DUP_ROW,
     ("count", re.escape("bytes_sha256, status"), 2)),
    ("D6", "dangling cross-reference", TIME, '<xref target="SCB"',
     '<xref target="SCB-nonexistent"', ("present", "SCB-nonexistent")),
]

NEW_TABLE = ('<table anchor="tab-third"><thead><tr><th align="left">Member</th>'
             '<th align="left">Type</th><th align="left">Requirement</th></tr></thead>'
             '<tbody><tr><td align="left">record_id</td><td align="left">string</td>'
             '<td align="left">MUST be unique per record</td></tr></tbody></table>')

LEGAL = [
    ("L1", "extra table, same header labels", VERDICT, "</section>",
     NEW_TABLE + "</section>", ("present", 'anchor="tab-third"')),
    ("L2", "prose sentence added", CLOSURE, "</section>",
     "<t>This paragraph is explanatory and adds no requirement.</t></section>",
     ("present", "adds no requirement")),
    ("L3", "section heading reworded", VERDICT, "<name>Record members</name>",
     "<name>Members of a record</name>", ("present", "Members of a record")),
    ("L4", "informative reference added", PROFILE, "</references>",
     '<reference anchor="RFC3552"><front><title>x</title><author fullname="E. Rescorla"/>'
     '<date year="2003" month="July"/></front></reference></references>',
     ("present", 'anchor="RFC3552"')),
    ("L5", "abstract sentence reworded", TIME, "<abstract>",
     "<abstract><t>This draft is about time.</t>", ("present", "about time")),
    ("L6", "list item added", STATE, "</section>",
     "<ul><li>An extra observation for the reader.</li></ul></section>",
     ("present", "extra observation")),
]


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


def property_ok(kind, arg, mutated, expected=None):
    if kind == "present":
        return arg in mutated
    if kind == "absent":
        return arg not in mutated
    if kind == "count":
        return len(re.findall(arg, mutated)) >= expected
    return False


def apply_and_run(mid, cls, fname, old, new, prop, expect):
    path = os.path.join(IETF, fname)
    original = open(path, "rb").read()
    text = original.decode("utf-8")
    if text.count(old) == 0:
        return {"id": mid, "class": cls, "verdict": "MISAIMED",
                "why": "target string absent", "caught_by": []}
    # Replace the LAST occurrence only. Replacing every "</section>" would append the
    # same block to every section, which is not an edit any reviewer would make, and
    # the resulting duplicates would look like a gate false alarm when they are an
    # artefact of the probe itself.
    i = text.rfind(old)
    mutated = text[:i] + new + text[i + len(old):]
    if mutated == text:
        return {"id": mid, "class": cls, "verdict": "MISAIMED",
                "why": "replacement was a no-op", "caught_by": []}
    if not property_ok(prop[0], prop[1], mutated, prop[2] if len(prop) > 2 else None):
        return {"id": mid, "class": cls, "verdict": "MISAIMED",
                "why": "declared property not established", "caught_by": []}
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
    if expect == "red":
        verdict = "DETECTED" if red else "MISSED"
    else:
        verdict = "FALSE-ALARM" if red else "CLEAN"
    return {"id": mid, "class": cls, "verdict": verdict, "caught_by": red}


def main():
    base = suite()
    bad = {k: v for k, v in base.items() if v != 0}
    print("baseline: " + ("ALL GREEN" if not bad else "RED " + str(bad)))
    if bad:
        return 1

    rows = []
    for mid, cls, fname, old, new, prop in DEFECTS:
        r = apply_and_run(mid, cls, fname, old, new, prop, "red")
        rows.append(r)
        print("%-4s %-28s %-10s %s" % (mid, cls, r["verdict"],
                                       r.get("why") or ",".join(r.get("caught_by") or [])))
    for mid, cls, fname, old, new, prop in LEGAL:
        r = apply_and_run(mid, cls, fname, old, new, prop, "green")
        rows.append(r)
        print("%-4s %-28s %-10s %s" % (mid, cls, r["verdict"],
                                       r.get("why") or ",".join(r.get("caught_by") or [])))

    defect = [r for r in rows if r["id"].startswith("D")]
    legal = [r for r in rows if r["id"].startswith("L")]
    d_valid = [r for r in defect if r["verdict"] in ("DETECTED", "MISSED")]
    l_valid = [r for r in legal if r["verdict"] in ("CLEAN", "FALSE-ALARM")]
    det = [r for r in d_valid if r["verdict"] == "DETECTED"]
    fa = [r for r in l_valid if r["verdict"] == "FALSE-ALARM"]
    print("\ndefects: %d/%d detected; legal edits: %d/%d left alone; misaimed: %d"
          % (len(det), len(d_valid), len(l_valid) - len(fa), len(l_valid),
             len(rows) - len(d_valid) - len(l_valid)))
    if fa:
        print("false alarms: " + ", ".join(r["id"] for r in fa))
    for r in rows:
        if r["verdict"] == "MISSED":
            print("missed: %s %s" % (r["id"], r["class"]))

    out = os.path.join(ROOT, "quant", "b4_receipt.json")
    with io.open(out, "w", encoding="utf-8") as f:
        json.dump({"when": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "rows": rows,
                   "defects_detected": len(det), "defects_valid": len(d_valid),
                   "legal_clean": len(l_valid) - len(fa), "legal_valid": len(l_valid),
                   "misaimed": len(rows) - len(d_valid) - len(l_valid),
                   "note": "self-run; property checked after each edit"},
                  f, indent=1)
    print("receipt: " + out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
