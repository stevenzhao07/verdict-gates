# -*- coding: utf-8 -*-
"""Negative control for gate_evidence_separation: prove the gate can go red.

A gate that has only ever been seen green is an assertion about our habits, not about its teeth.
This runs the gate's own judge against inputs that are meant to be rejected, and against inputs
that must not be rejected, and prints one line. Stdlib only.

    python quant/negctl_evidence_separation.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gate_evidence_separation as G  # noqa: E402


def main():
    good = {"revision": "fd6758f6",
            "rows": [{"obligation": "SCC-03", "control": "S6",
                      "artifact": "conformance/manifest.json", "expected": "INCONCLUSIVE",
                      "observed": "5", "source_revision": "fd6758f6", "execution": G.RAN,
                      "prereq_established": True, "classification": G.REAL,
                      "artifact_hash_ok": True, "independence": "self",
                      "reproduction": "E0"}],
            "claims_endorsement": False, "links": [], "known_gaps": []}

    bad = {
        "absence written as a result": {"rows": [dict(good["rows"][0], execution=None)]},
        "self-run offered as independent": {"rows": [dict(good["rows"][0], reproduction="E3")]},
        "wrong bytes named": {"rows": [dict(good["rows"][0], artifact_hash_ok=False)]},
        "pack claims endorsement": {"claims_endorsement": True},
        "dead link cited": {"links": [{"url": "https://example.invalid/x", "status": 404}]},
    }

    ok_good, why_good = G.check(good)
    if not ok_good:
        print("NEGCTL FAIL: the clean pack was rejected: %s" % ", ".join(why_good))
        return 1

    survived = []
    for name, patch in bad.items():
        p = dict(good)
        p.update(patch)
        ok, why = G.check(p)
        if ok:
            survived.append(name)
        else:
            print("  red as intended: %-32s %s" % (name, why[0]))

    if survived:
        print("NEGCTL FAIL: survived -> " + ", ".join(survived))
        return 1

    print("NEGCTL OK %d/%d" % (len(bad), len(bad)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
