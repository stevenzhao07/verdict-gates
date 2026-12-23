# -*- coding: utf-8 -*-
"""Crosswalk gate: the lab's four-value receiver adjudication against the drafts' results.

LGD Lab (SynomosAI/open-review-bench) answers one question for a receiver: may I act on
this record now — ALLOW, REFUSE, NOT EVALUABLE, STALE. The drafts answer narrower ones:
coverage (does the authorisation reach this order), sufficiency (is it enough), and the
five-value verdict about evidence. A record can satisfy one vocabulary and be misread by
the other, which is the vocabulary drift we object to in other people's documents.

This gate states the relation once, as executable mapping, and fails if the mapping is
degraded. Every case is executed; every mutant must come back red.
"""
import hashlib
import json
import sys

LAB = {"ALLOW", "REFUSE", "NOT_EVALUABLE", "STALE"}


def adjudicate(r, features):
    """Map one composite record to a receiver value."""
    if features.get("sufficiency_blind"):
        r = dict(r, sufficiency="sufficient")          # M1: ignore the second question
    if features.get("undecidable_is_permission"):
        r = {k: ("covers" if v == "cannot_decide" else v) for k, v in r.items()}
        r["verdict"] = "pass" if r.get("verdict") == "not_evaluable" else r.get("verdict")
    if r.get("verdict") == "not_evaluable":
        return "NOT_EVALUABLE"
    if r.get("coverage") == "cannot_decide" or r.get("sufficiency") == "cannot_decide":
        return "NOT_EVALUABLE"
    if r.get("freshness") == "stale" and not features.get("fold_stale"):
        return "STALE"
    if (r.get("coverage") == "does_not_cover" or r.get("sufficiency") == "insufficient"
            or r.get("verdict") in ("fail", "inconsistent")):
        return "REFUSE"
    if (r.get("coverage") == "covers" and r.get("sufficiency") == "sufficient"
            and r.get("verdict") == "pass" and r.get("freshness") == "fresh"):
        return "ALLOW"
    return "NOT_EVALUABLE"


CASES = [
    ("V1", {"coverage": "covers", "sufficiency": "sufficient", "verdict": "pass",
            "freshness": "fresh"}, "ALLOW",
     "all questions answered, evidence fresh"),
    ("V2", {"coverage": "covers", "sufficiency": "insufficient", "verdict": "pass",
            "freshness": "fresh"}, "REFUSE",
     "covers and still insufficient: the order is within scope and the amount is not"),
    ("V3", {"coverage": "does_not_cover", "sufficiency": "sufficient", "verdict": "pass",
            "freshness": "fresh"}, "REFUSE", "out of scope"),
    ("V4", {"coverage": "covers", "sufficiency": "sufficient", "verdict": "pass",
            "freshness": "stale"}, "STALE",
     "was valid, too old: the next step is refresh, not supply"),
    ("V5", {"coverage": "covers", "sufficiency": "sufficient", "verdict": "not_evaluable",
            "freshness": "fresh"}, "NOT_EVALUABLE", "no verifier ran"),
    ("V6", {"coverage": "cannot_decide", "sufficiency": "sufficient", "verdict": "pass",
            "freshness": "fresh"}, "NOT_EVALUABLE",
     "domain short of the policy's dependencies: undecided, not allowed"),
    ("V7", {"coverage": "covers", "sufficiency": "sufficient", "verdict": "inconsistent",
            "freshness": "fresh"}, "REFUSE", "two observations disagree"),
    ("V8", {"coverage": "covers", "sufficiency": "sufficient", "verdict": "pass",
            "freshness": "stale"}, "STALE",
     "a second stale case so folding STALE cannot hide behind one row"),
]

MUTANTS = [("sufficiency_blind", True), ("undecidable_is_permission", True), ("fold_stale", True)]


def main():
    rows, fails = [], []
    for cid, rec, expect, why in CASES:
        got = adjudicate(rec, {})
        ok = got == expect
        rows.append(f"{'OK ' if ok else 'BAD'} {cid} expect={expect:<13} got={got:<13} {why}")
        if not ok:
            fails.append(cid)

    muts = []
    for key, val in MUTANTS:
        broken = [cid for cid, rec, expect, _ in CASES
                  if adjudicate(rec, {key: val}) != expect]
        muts.append({"mutant": f"{key}=1", "killed": bool(broken), "fails": broken})

    unknown = LAB - {c[2] for c in CASES} | {c[2] for c in CASES} - LAB
    receipt = {
        "gate": "lab_four_value_crosswalk",
        "cases": len(CASES),
        "lab_values_covered": sorted({c[2] for c in CASES}),
        "lab_values_uncovered": sorted(LAB - {c[2] for c in CASES}),
        "unknown_values": sorted(unknown),
        "failures": fails,
        "mutants": muts,
        "mutants_killed": sum(1 for m in muts if m["killed"]),
        "corpus_sha256": hashlib.sha256(json.dumps(CASES, sort_keys=True).encode()).hexdigest(),
        "passed": not fails and not unknown and all(m["killed"] for m in muts),
    }
    for r in rows:
        print(r)
    print()
    for m in muts:
        print(("killed  " if m["killed"] else "SURVIVED") + " " + m["mutant"] +
              (f"  -> {','.join(m['fails'])}" if m["fails"] else ""))
    print()
    print(f"TOTAL {len(CASES)} checks, {receipt['mutants_killed']}/{len(muts)} mutants killed")
    print(json.dumps(receipt, ensure_ascii=False, indent=2))
    return 0 if receipt["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
