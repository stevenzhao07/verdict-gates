# -*- coding: utf-8 -*-
"""norm_gate.py - the normative core is pinned as literal text.

A draft can be edited in ways no structural or vocabulary gate notices: one word,
"MUST" to "SHOULD", and the obligation becomes advice while every anchor, value and
cross-reference stays valid. So the core obligations are pinned verbatim; whitespace
is normalised, wording is not. Changing a pinned sentence is allowed - but it has to
be a deliberate edit to this file, which is a visible act, not a silent one.

P1..P6 pinned obligations, P7 negative control.
"""
import io
import os
import re
import sys

DRAFTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ietf")
V = "draft-zhao-agent-verdict-record-01.xml"
T = "draft-zhao-point-in-time-verdicts-01.xml"
C = "draft-zhao-lifecycle-closure-records-01.xml"

PINS = [
    ("P1", V, "members not defined here MUST NOT be interpreted as changing the meaning of the defined ones"),
    ("P2", V, "A record MUST carry the observation layer and the decision layer"),
    ("P3", V, "A control that is asserted in prose but not executed does not count as a control, and a record MUST NOT cite one as if it had run"),
    ("P4", V, "the earlier verdict MUST NOT be silently inherited"),
    ("P5", T, "Two roots of equal length with different values MUST NOT be reconciled by length, by truncation, or by preferring the later one"),
    ("P6", T, "an earlier record MUST NOT be edited in place to reflect later evidence"),
    ("P7", C, "An event that changes no finding and no applicable decision MUST NOT create a response record"),
    ("P8", C, "An action record MUST NOT be derived from the state observation"),
    ("P9", V, "A submission that defines a procedure MUST include at least one fixture that the procedure itself reports as failing"),
]
RESULTS = []


def q(ok, gate, msg):
    RESULTS.append((gate, ok, msg))
    print(("GREEN " if ok else "RED   ") + gate + "  " + msg)


def flat(text):
    return re.sub(r"\s+", " ", text)


def load(name):
    with io.open(os.path.join(DRAFTS, name), encoding="utf-8") as f:
        return flat(f.read())


def main():
    cache = {}
    for pid, doc, sentence in PINS:
        if doc not in cache:
            cache[doc] = load(doc)
        q(sentence in cache[doc], pid, "pinned obligation present verbatim")

    weakened = flat(PINS[1][2]).replace("MUST", "SHOULD")
    q(weakened not in cache[V], "P10", "a weakened obligation no longer matches its pin")

    bad = [r for r in RESULTS if not r[1]]
    print("\n%d checks, RED %d" % (len(RESULTS), len(bad)))
    print("VERDICT " + ("ALL GREEN" if not bad else "FAILED"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
