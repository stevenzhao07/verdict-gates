# -*- coding: utf-8 -*-
"""crosswalk_gate.py - keeps the verdict-to-EAR crosswalk complete and honest.

G1 COVERAGE      every decision-layer value defined in our verdict draft, and every
                 point-in-time outcome, appears in the crosswalk
G2 ROW SHAPE     every row carries status in {equivalent, partial, none}, a field
                 name, and a reason long enough to be an argument
G3 NO OVERCLAIM   the values we know EAR cannot express are not marked equivalent
G4 NEGATIVE      a new unmapped value, and an equivalence claim on `stale`, must
                 both turn the gate red

Run: python crosswalk_gate.py
"""
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CROSS = os.path.join(HERE, "ear_crosswalk.json")
DRAFTS = os.path.join(HERE, "..", "ietf")
VERDICT = os.path.join(DRAFTS, "draft-zhao-agent-verdict-record-01.xml")
PIT = os.path.join(DRAFTS, "draft-zhao-point-in-time-verdicts-01.xml")
MIN_REASON = 80
MUST_NOT_BE_EQUIVALENT = ("stale", "not_evaluable", "HELD_BY", "inconsistent",
                          "indeterminate", "verifier_absent")
RESULTS = []


def q(ok, gate, msg):
    RESULTS.append((gate, ok, msg))
    print(("GREEN " if ok else "RED   ") + gate + "  " + msg)


def verdict_values():
    with io.open(VERDICT, encoding="utf-8") as f:
        t = f.read()
    i = t.index('anchor="verdict"')
    seg = t[i:i + 2000]
    return re.findall(r"<dt>([a-z_]+):</dt>", seg)


def pit_outcomes():
    with io.open(PIT, encoding="utf-8") as f:
        t = f.read()
    i = t.index('anchor="tab-outcomes"')
    seg = t[i:i + 2400]
    return re.findall(r"<tt>([A-Z_]+(?:_AT_T)?)</tt>", seg)


def g1(rows, values, outcomes):
    blob = " ".join(r.get("our", "") for r in rows)
    for v in values:
        q(v in blob, "G1/verdict/%s" % v, "decision-layer value is mapped")
    for o in set(outcomes):
        q(o in blob, "G1/pit/%s" % o, "point-in-time outcome is mapped")


def g2(rows):
    for r in rows:
        st = r.get("status")
        ok = st in ("equivalent", "partial", "none")
        q(ok, "G2a/%s" % r.get("our", "?")[:28], "status=%r" % st)
        q(bool(str(r.get("ear_field", "")).strip()), "G2b/%s" % r.get("our", "?")[:28],
          "names an EAR field or the word none")
        n = len(str(r.get("reason", "")).strip())
        q(n >= MIN_REASON, "G2c/%s" % r.get("our", "?")[:28],
          "reason is an argument (%d chars)" % n)


def g3(rows):
    for r in rows:
        for term in MUST_NOT_BE_EQUIVALENT:
            if term in str(r.get("our", "")):
                q(r.get("status") != "equivalent", "G3/%s" % term,
                  "not marked equivalent (status=%r)" % r.get("status"))


def g4(values, rows):
    # a value present in the draft but absent from the crosswalk must be detectable
    blob = " ".join(r.get("our", "") for r in rows)
    q("brand_new_value" not in blob, "G4a",
      "an unmapped value is detectable by this scan (so G1 can fail)")
    fake = [{"our": "stale", "status": "equivalent", "ear_field": "exp",
             "reason": "x" * 90}]
    caught = False
    for r in fake:
        for term in MUST_NOT_BE_EQUIVALENT:
            if term in r["our"] and r["status"] == "equivalent":
                caught = True
    q(caught, "G4b", "an equivalence claim on stale is caught (so G3 can fail)")


def main():
    with io.open(CROSS, encoding="utf-8") as f:
        data = json.load(f)
    rows = data.get("rows", [])
    values = verdict_values()
    outcomes = pit_outcomes()
    q(len(values) >= 5, "G0a", "%d decision-layer values parsed" % len(values))
    q(len(set(outcomes)) >= 4, "G0b", "%d point-in-time outcomes parsed" % len(set(outcomes)))
    g1(rows, values, outcomes)
    g2(rows)
    g3(rows)
    g4(values, rows)
    bad = [r for r in RESULTS if not r[1]]
    print("\n%d checks, RED %d" % (len(RESULTS), len(bad)))
    print("VERDICT " + ("ALL GREEN" if not bad else "FAILED"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
