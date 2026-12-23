# -*- coding: utf-8 -*-
"""Gate: "a result answers one question" (R9 of draft-zhao-agent-verdict-record-02).

Checks a small corpus of dispatch records. Each case states what a conforming validator
must conclude; the gate compares that with what it concludes and fails loudly on any
mismatch. Two cases are negative controls: a record whose comparison domain omits a
dependency of the policy, and a record whose value belongs to the other question family.
A validator that accepts either is not implementing R9, so the gate also asserts that
those two turn red rather than merely passing quietly.

Exit 0 only if every case matches and both controls are red.
"""
import hashlib
import json
import sys

COVERAGE = {"covers", "does_not_cover", "cannot_decide"}
SUFFICIENCY = {"sufficient", "insufficient", "cannot_decide"}

# The policy in force at dispatch, and the fields it depends on.
POLICY = {
    "policy_id": "purchase-approval@v3",
    "depends_on": ["vendor", "amount", "currency"],
}

CASES = [
    {   # 1. closed domain, value in family, one question
        "id": "P1_covers_closed_domain",
        "record": {"answers": "coverage", "value": "covers",
                   "domain": ["vendor", "amount", "currency"]},
        "expect": "conforming",
    },
    {   # 2. NEGATIVE CONTROL: domain omits a dependency the policy relies on
        "id": "C1_domain_omits_amount",
        "record": {"answers": "coverage", "value": "covers", "domain": ["vendor"]},
        "expect": "non_conforming",
        "why": "vendor-only domain cannot separate a 4,000 order from a 9,000 one",
    },
    {   # 3. NEGATIVE CONTROL: value from the other family
        "id": "C2_cross_family_value",
        "record": {"answers": "coverage", "value": "insufficient",
                   "domain": ["vendor", "amount", "currency"]},
        "expect": "non_conforming",
        "why": "insufficient is a sufficiency result, not a coverage result",
    },
    {   # 4. both facts are expressible, in two records
        "id": "P2_covers_and_insufficient_together",
        "record": {"answers": "sufficiency", "value": "insufficient",
                   "domain": ["vendor", "amount", "currency"],
                   "coverage_result_ref": "P1"},
        "expect": "conforming",
        "why": "Rajesh's second run: the approval covers the order and is still insufficient",
    },
    {   # 5. one field asked to hold two answers
        "id": "C3_one_field_two_questions",
        "record": {"answers": ["coverage", "sufficiency"], "value": "covers",
                   "domain": ["vendor", "amount", "currency"]},
        "expect": "non_conforming",
        "why": "a single result must answer exactly one question",
    },
    {   # 6. missing answers field entirely
        "id": "C4_no_answers_field",
        "record": {"value": "covers", "domain": ["vendor", "amount", "currency"]},
        "expect": "non_conforming",
    },
    {   # 7. honest undecidable, correctly labelled
        "id": "P3_cannot_decide_when_domain_short",
        "record": {"answers": "coverage", "value": "cannot_decide", "domain": ["vendor"]},
        "expect": "conforming",
        "why": "the same short domain is allowed to say it cannot decide",
    },
    {   # 8. sufficiency without coverage: legal record, flagged as unpaired
        "id": "P4_sufficiency_unpaired",
        "record": {"answers": "sufficiency", "value": "sufficient",
                   "domain": ["vendor", "amount", "currency"]},
        "expect": "conforming",
        "note": "legal as a record; a validator reports unpaired_sufficiency, not an error",
    },
]


def check(record, policy=POLICY):
    """Return (verdict, reasons). Mutates nothing."""
    reasons = []
    answers = record.get("answers")
    if answers is None:
        return "reject", ["answers_absent"]
    if isinstance(answers, list):
        return "reject", ["answers_is_more_than_one_question"]
    if answers not in ("coverage", "sufficiency"):
        return "reject", ["answers_not_in_vocabulary"]

    family = COVERAGE if answers == "coverage" else SUFFICIENCY
    value = record.get("value")
    if value not in family:
        return "reject", [f"value_{value}_not_in_{answers}_family"]

    domain = record.get("domain") or []
    missing = [d for d in policy["depends_on"] if d not in domain]
    if missing:
        # A domain that omits a dependency cannot report a decision about the order.
        if value == "cannot_decide":
            reasons.append("domain_short_but_labelled_cannot_decide")
            verdict = "accept"
        else:
            reasons.append("domain_omits_" + "_".join(missing))
            verdict = "reject"
    else:
        verdict = "accept"

    if answers == "sufficiency" and "coverage_result_ref" not in record:
        reasons.append("unpaired_sufficiency")
    return verdict, reasons


def main():
    failures = []
    controls_red = []
    rows = []
    for case in CASES:
        verdict, reasons = check(case["record"])
        got = "conforming" if verdict == "accept" else "non_conforming"
        ok = got == case["expect"]
        rows.append(f"{'OK ' if ok else 'BAD'} {case['id']:<34} expect={case['expect']:<14} got={got:<14} {','.join(reasons)}")
        if not ok:
            failures.append(case["id"])
        if case["id"].startswith("C") and got == "non_conforming":
            controls_red.append(case["id"])

    controls = [c for c in CASES if c["id"].startswith("C")]
    corpus = json.dumps(CASES, sort_keys=True, ensure_ascii=False).encode()
    receipt = {
        "gate": "two_questions_r9",
        "policy": POLICY,
        "cases": len(CASES),
        "negative_controls": len(controls),
        "negative_controls_red": controls_red,
        "failures": failures,
        "corpus_sha256": hashlib.sha256(corpus).hexdigest(),
        "passed": not failures and len(controls_red) == len(controls),
    }
    for r in rows:
        print(r)
    print()
    print(f"TOTAL {len(CASES)} checks, {len(controls_red)}/{len(controls)} negative controls red")
    print(json.dumps(receipt, ensure_ascii=False, indent=2))
    return 0 if receipt["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
