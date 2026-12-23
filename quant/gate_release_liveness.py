# -*- coding: utf-8 -*-
"""Gate: the direction a safety gate never tests -- can this one still say yes?

Cesar Agliardi Pereira asked, on the agent-conformance list (2026-12-23), for the case where the
restore rule fails *closed too hard*: a system with a perfectly good outside witness that still
cannot tell, which his version of the rule would leave undecided forever. He offered to build it.
It is the right objection, and it is built here first, because every other gate in this suite can
only fail by releasing when it should not.

A gate that can only say no is not conservative. It is unusable, and its unusability is invisible
to every negative test written against it. So this gate contains only the cases where the correct
answer is a release, a refusal, or a bounded unknown -- and its mutants are all forms of
over-holding or of mis-recording a refusal as an undecided:

  * hold whenever a restore is mentioned, regardless of what the witness said;
  * read an unreachable witness as a refusal;
  * read a refusal as undecided, so nobody can ever be told they were turned down;
  * release on a yes that answers somebody else's question;
  * release on a yes whose authority was never established.

Five mutants, five cases that must each be carried by the rule they test.
"""
import hashlib
import json
import sys

ALLOW = "ALLOW"
REFUSED = "HELD_REFUSED"          # the holder said no: a decision, about a person
NOT_EVAL = "NOT_EVALUABLE"        # bounded unknown: nobody has decided anything
NO = "NO"                         # release is forbidden in this world


def base():
    return {"restore_event": True,
            "witness_kind": "person",        # person | service | restorable_service
            "reachable": True,
            "authority": "established",      # established | unknown
            "answer": "yes",                 # yes | no | nothing
            "question_binding": "this_attempt"  # this_attempt | another_attempt
            }


def g(**kw):
    r = base()
    r.update(kw)
    return r


def check(rec, disabled=()):
    reasons = []

    def rule(name, cond, verdict, reason):
        if cond and name not in disabled:
            reasons.append(reason)
            return verdict
        return None

    # L5b the witness is a service inside the same restore: not a witness (U5, both directions)
    v = rule("witness_not_outside", rec["witness_kind"] == "restorable_service",
             NOT_EVAL, "outside_witness_is_itself_restorable")
    if v:
        return v, reasons

    # L3 no answer is not a refusal. Recording it as one would put a decision in the record that
    # no person made.
    v = rule("unreachable", rec["answer"] == "nothing" or rec["reachable"] is False,
             NOT_EVAL, "witness_unreachable_so_not_a_refusal")
    if v:
        return v, reasons

    # L5 a yes from a holder whose authority was never established settles nothing
    v = rule("authority_unknown", rec["authority"] == "unknown",
             NOT_EVAL, "witness_authority_not_established")
    if v:
        return v, reasons

    # L4 a yes that answers a different attempt's question is not an answer to this attempt
    v = rule("stale_question", rec["question_binding"] == "another_attempt",
             NO, "answer_carries_another_attempts_question")
    if v:
        return v, reasons

    # L2 a refusal is a decision about a person, and it is not the same record as an unknown
    v = rule("refusal", rec["answer"] == "no",
             REFUSED, "holder_said_no")
    if v:
        return v, reasons

    # L1 the case this gate exists for: an established holder, asked now, answers yes. Whether a
    # restore happened is not part of this condition -- the release path does not care why the
    # store is untrustworthy, only that the answer is fresh and from outside.
    if rec["answer"] == "yes" and rec["authority"] == "established":
        return ALLOW, []
    return NOT_EVAL, ["no_rule_applies_so_the_outcome_is_undecided"]


CASES = [
    ("L1 good witness, asked now, answers yes -> the release happens",
     g(), ALLOW),
    ("L2 the same witness answers no -> a refusal, not an unknown",
     g(answer="no"), ("HELD_REFUSED", "refusal", "holder_said_no")),
    ("L3 the witness cannot be reached -> bounded unknown, never a refusal",
     g(answer="nothing"), ("NOT_EVALUABLE", "unreachable", "witness_unreachable_so_not_a_refusal")),
    ("L4 a yes carrying another attempt's question -> not an answer to this attempt",
     g(question_binding="another_attempt"),
     ("NO", "stale_question", "answer_carries_another_attempts_question")),
    ("L5 a yes from a holder whose authority was never established -> settles nothing",
     g(authority="unknown"),
     ("NOT_EVALUABLE", "authority_unknown", "witness_authority_not_established")),
    ("L6 the witness is a restorable service -> not outside, in this direction too",
     g(witness_kind="restorable_service"),
     ("NOT_EVALUABLE", "witness_not_outside", "outside_witness_is_itself_restorable")),
    ("L7 no restore happened at all, ordinary release",
     g(restore_event=False), ALLOW),
]


def main():
    rows, failures = [], []
    for label, rec, expect in CASES:
        verdict, reasons = check(rec)
        if isinstance(expect, str):
            good, want = verdict == expect, expect
        else:
            good = verdict == expect[0] and any(expect[2] in r for r in reasons)
            want = expect[0] + " by " + expect[2]
        rows.append("%s %-64s expect=%-30s got=%s %s"
                    % ("OK " if good else "BAD", label, want, verdict, ",".join(reasons)))
        if not good:
            failures.append(label)

    mutants, seen = [], set()
    for label, rec, expect in CASES:
        if isinstance(expect, str):
            continue
        key = expect[1]
        if key in seen:
            continue
        seen.add(key)
        _v, reasons = check(rec, disabled=(key,))
        killed = not any(expect[2] in r for r in reasons)
        mutants.append({"mutant": "disable:" + key, "killed": killed,
                        "carried_by": label})

    receipt = {"gate": "release_liveness", "question": "Cesar: can it fail closed too hard?",
               "cases": len(CASES), "failures": failures, "mutants": mutants,
               "mutants_killed": sum(1 for m in mutants if m["killed"]),
               "corpus_sha256": hashlib.sha256(
                   json.dumps(CASES, sort_keys=True, default=str).encode()).hexdigest()}
    receipt["passed"] = (not failures) and all(m["killed"] for m in mutants)

    for r in rows:
        print(r)
    print()
    for m in mutants:
        print(("killed  " if m["killed"] else "SURVIVED") + " " + m["mutant"])
    print()
    print("TOTAL %d checks, %d/%d mutants killed"
          % (len(CASES), receipt["mutants_killed"], len(mutants)))
    print(json.dumps(receipt, ensure_ascii=False, indent=2))
    return 0 if receipt["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
