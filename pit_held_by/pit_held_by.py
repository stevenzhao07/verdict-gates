#!/usr/bin/env python3
"""pit_held_by.py - gate for point-in-time verdicts, pinning Chris Hopley's invariant.

Invariant under test:
  For a query time T earlier than the checkpoint anchor A, the anchor yields an
  UPPER BOUND only. The verdict must be HELD_BY. It establishes neither presence
  at T nor absence at T. Any gate that folds HELD_BY into PRESENT_AT_T or
  ABSENT_AT_T has re-introduced the inversion under another name.

Verdict vocabulary (four values, each answering a different question):
  PRESENT_AT_T     entry is in an authenticated checkpoint anchored at or before T
  ABSENT_AT_T      entry is provably not in the authenticated log at T (complete set)
  HELD_BY          T precedes the anchor: the anchor bounds the answer, does not give it
  NOT_EVALUABLE    no answer is established from the evidence supplied

THREE FOLDS, ALL INSIDE THE GATE (2026-12-23 21:2x)
  Chris Hopley pointed out that an earlier letter of ours listed three wrong verifiers and
  said all three were run inside the gate, when only one of them existed in the code. He was
  checking the fold list against the clause; the label and the clause did not point at the
  same verifier. The three are now real, each a separate mode, each caught on its own:

    fold_held_to_absent    HELD_BY -> ABSENT_AT_T   (the control we originally had)
    fold_held_to_present   HELD_BY -> PRESENT_AT_T  (the one he named)
    fold_missing_to_present  a missing input -> PRESENT_AT_T (absence taken as presence)

  The point of three rather than one: a gate holding only the absence fold can be read as
  having proved the presence side too. Each fold must be caught by at least one case; a fold
  with no catching case is reported as a fold that was never exercised.

Run: python pit_held_by.py        exit 0 = ALL GREEN, exit 1 = at least one gate red
"""
import sys

V_PRESENT, V_ABSENT, V_HELD, V_NE = "PRESENT_AT_T", "ABSENT_AT_T", "HELD_BY", "NOT_EVALUABLE"
FOLDED = (V_PRESENT, V_ABSENT)

FOLDS = ("fold_held_to_absent", "fold_held_to_present", "fold_missing_to_present")


def verdict(case, mode="strict"):
    """Each non-strict mode is a deliberately wrong verifier run against the same cases."""
    if not case.get("entry") or not case.get("proof") or not case.get("key"):
        v = V_NE                      # missing input: no answer exists
    elif not case.get("head_authenticated"):
        v = V_NE                      # consistency proof does not authenticate the served head
    elif case["T"] < case["A"]:
        v = V_HELD                    # upper bound only
    elif case.get("entry_in_anchored_head"):
        v = V_PRESENT
    elif case.get("entry_set_complete"):
        v = V_ABSENT
    else:
        v = V_NE                      # cannot exclude the entry from an incomplete set

    if mode == "fold_held_to_absent" and v == V_HELD:
        v = V_ABSENT                  # the inversion, under another name
    if mode == "fold_held_to_present" and v == V_HELD:
        v = V_PRESENT                 # the same inversion with the sign flipped
    if mode == "fold_missing_to_present" and v == V_NE and not case.get("proof"):
        v = V_PRESENT                 # absence of evidence read as evidence of presence
    return v


BASE = dict(entry=True, proof=True, key=True, head_authenticated=True,
            entry_in_anchored_head=False, entry_set_complete=False)

CASES = [
    # (id, overrides, expected)
    ("T before anchor, all inputs present",      dict(T=100, A=200), V_HELD),
    ("T before anchor, entry in later head",     dict(T=100, A=200, entry_in_anchored_head=True), V_HELD),
    ("T before anchor, incomplete entry set",    dict(T=100, A=200, entry_set_complete=False), V_HELD),
    ("T equals anchor",                          dict(T=200, A=200, entry_in_anchored_head=True), V_PRESENT),
    ("T after anchor, entry in head",            dict(T=300, A=200, entry_in_anchored_head=True), V_PRESENT),
    ("T after anchor, complete set, not in head",dict(T=300, A=200, entry_set_complete=True), V_ABSENT),
    ("T after anchor, incomplete set, not in head", dict(T=300, A=200, entry_set_complete=False), V_NE),
    ("missing key",                              dict(T=300, A=200, key=False), V_NE),
    ("missing proof",                            dict(T=300, A=200, proof=False), V_NE),
    ("missing entry",                            dict(T=300, A=200, entry=False), V_NE),
    ("head not authenticated",                   dict(T=300, A=200, head_authenticated=False), V_NE),
    ("head not authenticated, before anchor",    dict(T=100, A=200, head_authenticated=False), V_NE),
]


def run(mode):
    out = []
    for cid, ov, exp in CASES:
        case = dict(BASE); case.update(ov)
        out.append((cid, exp, verdict(case, mode)))
    return out


def main():
    red = 0

    # G1 - conformance: strict gate returns each expected verdict
    print("G1 conformance (strict gate vs expected)")
    for cid, exp, got in run("strict"):
        ok = exp == got
        red += 0 if ok else 1
        print(f"   {'PASS' if ok else 'FAIL'}  {cid:<44} expect={exp:<13} got={got}")

    # G2 - each fold must be caught, on its own
    print("G2 negative control (each of the three folds must be caught)")
    for mode in FOLDS:
        caught = [cid for cid, exp, got in run(mode) if got in FOLDED and exp != got]
        if caught:
            print(f"   PASS  {mode:<24} caught {len(caught)} case(s): " + "; ".join(caught))
        else:
            red += 1
            print(f"   FAIL  {mode:<24} not caught - G1 is not measuring this fold")

    # G3 - held_by is its own value, not an alias of not_evaluable
    print("G3 vocabulary separation")
    same = verdict(dict(BASE, T=100, A=200)) == verdict(dict(BASE, T=100, A=200, key=False))
    if same:
        red += 1; print("   FAIL  HELD_BY collapsed into NOT_EVALUABLE")
    else:
        print("   PASS  HELD_BY (bound) kept distinct from NOT_EVALUABLE (no answer)")

    # G4 - no case with T < A may ever yield presence/absence under the strict gate
    print("G4 no pre-anchor case yields presence/absence (strict gate)")
    bad = [cid for cid, exp, got in run("strict") if got in FOLDED and cid.startswith("T before") or got in FOLDED and cid == "head not authenticated, before anchor"]
    if bad:
        red += 1; print("   FAIL  " + "; ".join(bad))
    else:
        print("   PASS  every pre-anchor case resolves to HELD_BY or NOT_EVALUABLE")

    print(f"\n{'ALL GREEN' if red == 0 else str(red) + ' RED'}  ({len(CASES)} cases, 4 gates, {len(FOLDS)} folds)")
    return 0 if red == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
