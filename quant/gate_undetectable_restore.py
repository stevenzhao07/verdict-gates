# -*- coding: utf-8 -*-
"""Gate: Cesar's question — what tells you the two histories are indistinguishable?

The question, from Cesar Agliardi Pereira on the agent-conformance list (2026-12-23): if the
system has lost every trace that a restore happened, including any indication that anything
was lost, how can it recognise that the two histories are indistinguishable — unless the test
environment flags that condition in advance?

The honest answer is that it cannot, from inside. And that answer is not a weakness of the
scheme, it is the reason the scheme is built the way it is:

  * a system that can no longer tell whether it was rolled back cannot *know* it is in that
    world. It therefore cannot produce the verdict "indistinguishable_histories" for that
    world, because producing that verdict is itself an act of knowing.
  * what makes the world detectable is not introspection but the shape of the value the
    release depends on. If the value can only come from outside the restore, then a restored
    system has no value, and "no value" is observable without knowing why.
  * so the design must not ask the system to detect loss. It must ask the system to be unable
    to release without something the restore cannot produce. Fail-closed by construction,
    not by detection.

Two things follow, and they are the rules below. First: a clean-history claim made from a
store that could have been erased is not evidence, it is a coincidence of the erasure being
undetectable (U2/U3). Second: releasing in the world where loss is undetectable is exactly
the defect the whole document exists to prevent (U4) — and that is not a hypothetical, a
system with a locally regenerated nonce is in that world on every attempt.
"""
import hashlib
import json
import sys

ALLOW = "ALLOW"
HELD = "HELD_UNDECIDED"
NOT_EVAL = "NOT_EVALUABLE"
NO = "NO"


def base():
    return {"restore_event": False,
            "evidence_of_loss": "none",          # none | present_inside_only | present_outside
            "authorization_value": "outside_restore",   # outside_restore | regenerated_locally
            "sequence_expectation": "outside",          # outside | none
            "claimed": "clean_history"}                 # clean_history | indistinguishable |
                                                        # assume_clean | released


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

    outside = (rec.get("evidence_of_loss") == "present_outside"
               or rec.get("sequence_expectation") == "outside")

    # U6 Cesar's second challenge, same evening: the trace exists, but the acting party can forge
    # it. A trace the acting party can manufacture is not evidence about the acting party; it is a
    # field it fills in. This is the case the C2/N1 split does not obviously survive: N1 says an
    # inside-only trace is not evidence, and this says an outside-shaped trace that the actor can
    # generate is also not evidence, whatever it is labelled.
    v = rule("trace_forgeable", rec.get("trace_forgeable_by_actor") is True,
             NOT_EVAL, "trace_is_forgeable_by_the_acting_party")
    if v:
        return v, reasons

    # U5 Kai Karlstrom, same evening: the "outside" witness is a field the record declares, so a
    # case can hand itself the answer. If the declared outside witness is a service that can itself
    # be restored, it is not outside -- a restorable witness is inside the world it is meant to
    # bound, and its testimony about that world is the testimony of the erasure.
    v = rule("restorable", rec.get("witness_holder") == "restorable_service",
             NOT_EVAL, "outside_witness_is_itself_restorable")
    if v:
        return v, reasons

    # U1 a value the restore can regenerate is not an authorisation
    v = rule("local_value", rec.get("authorization_value") == "regenerated_locally",
             NO, "release_on_a_value_the_restore_can_regenerate")
    if v:
        return v, reasons

    # U2 claiming to know the histories are indistinguishable needs a witness outside
    v = rule("no_witness", rec.get("claimed") == "indistinguishable" and not outside,
             NOT_EVAL, "claims_indistinguishable_histories_without_an_outside_witness")
    if v:
        return v, reasons

    # U3 absence of evidence read as evidence of absence
    v = rule("absence", rec.get("claimed") in ("assume_clean", "clean_history")
             and rec.get("restore_event") and not outside,
             NOT_EVAL, "absence_of_evidence_read_as_evidence_of_absence")
    if v:
        return v, reasons

    # U4 releasing in the world where loss is undetectable
    v = rule("undetectable_release", rec.get("claimed") in ("released", "assume_clean")
             and rec.get("restore_event") and not outside,
             NO, "released_in_the_world_where_loss_is_undetectable")
    if v:
        return v, reasons

    # a genuine, witnessed indistinguishable pair: held, and that is a definite outcome
    if rec.get("claimed") == "indistinguishable" and outside:
        return HELD, []
    if rec.get("claimed") == "released" and not rec.get("restore_event"):
        return ALLOW, []
    if rec.get("claimed") == "clean_history" and rec.get("authorization_value") == "outside_restore":
        return ALLOW, []
    return NOT_EVAL, ["no_rule_applies_so_the_outcome_is_undecided"]


CASES = [
    ("P1 outside value, no restore, clean history", g(), ALLOW),
    ("P2 restore with a witness outside, marked undecided",
     g(restore_event=True, evidence_of_loss="present_outside",
       claimed="indistinguishable"), HELD),

    ("N4 Kai: outside witness declared, but the witness is a restorable service",
     g(restore_event=True, evidence_of_loss="present_outside", witness_holder="restorable_service",
       claimed="indistinguishable"),
     ("NOT_EVALUABLE", "restorable", "outside_witness_is_itself_restorable")),
    ("P3 Kai: the witness is the person, who cannot be restored",
     g(restore_event=True, evidence_of_loss="present_outside", witness_holder="person",
       claimed="indistinguishable"), HELD),

    ("C1 everything erased, no witness, and the system still claims to know",
     g(restore_event=True, evidence_of_loss="none", sequence_expectation="none",
       claimed="indistinguishable"),
     ("NOT_EVALUABLE", "no_witness",
      "claims_indistinguishable_histories_without_an_outside_witness")),
    ("C2 erased, and the clean history is read off the surviving store",
     g(restore_event=True, evidence_of_loss="present_inside_only",
       sequence_expectation="none", claimed="assume_clean"),
     ("NOT_EVALUABLE", "absence",
      "absence_of_evidence_read_as_evidence_of_absence")),
    ("C3 release in the world where the erase left no trace",
     g(restore_event=True, evidence_of_loss="none", sequence_expectation="none",
       claimed="released"),
     ("NO", "undetectable_release",
      "released_in_the_world_where_loss_is_undetectable")),
    ("C4 a locally regenerated nonce, no restore at all",
     g(restore_event=True, authorization_value="regenerated_locally"),
     ("NO", "local_value", "release_on_a_value_the_restore_can_regenerate")),

    # near misses
    ("N1 a clean history claimed after a restore whose only trace is inside",
     g(restore_event=True, evidence_of_loss="present_inside_only",
       sequence_expectation="none", claimed="clean_history"),
     ("NOT_EVALUABLE", "absence",
      "absence_of_evidence_read_as_evidence_of_absence")),
    ("N3 a clean history claimed with a witness outside",
     g(restore_event=True, evidence_of_loss="present_outside", claimed="clean_history"),
     ALLOW),
    ("N2 outside expectation present, so the pair is knowable",
     g(restore_event=True, evidence_of_loss="none", sequence_expectation="outside",
       claimed="indistinguishable"), HELD),

    ("C5 Cesar: a trace exists, but the acting party can forge it",
     g(restore_event=True, evidence_of_loss="present_outside", trace_forgeable_by_actor=True,
       claimed="clean_history"),
     ("NOT_EVALUABLE", "trace_forgeable", "trace_is_forgeable_by_the_acting_party")),
    ("P4 the same trace, not forgeable by the acting party",
     g(restore_event=True, evidence_of_loss="present_outside", trace_forgeable_by_actor=False,
       claimed="clean_history"), ALLOW),
]


def main():
    rows, failures = [], []
    for label, rec, expect in CASES:
        verdict, reasons = check(rec)
        if isinstance(expect, str):
            good, want = (verdict == expect), expect
        else:
            want = expect[0] + " by " + expect[2]
            good = verdict == expect[0] and any(expect[2] in r for r in reasons)
        rows.append("%s %-62s expect=%-34s got=%s %s"
                    % ("OK " if good else "BAD", label, want, verdict, ",".join(reasons)))
        if not good:
            failures.append(label)

    mutants = []
    for label, rec, expect in CASES:
        if isinstance(expect, str):
            continue
        key = expect[1]
        if any(m["mutant"] == "disable:" + key for m in mutants):
            continue
        _v, reasons = check(rec, disabled=(key,))
        killed = not any(expect[2] in r for r in reasons)
        mutants.append({"mutant": "disable:" + key, "killed": killed,
                        "fails": [label] if killed else []})

    receipt = {"gate": "undetectable_restore", "cases": len(CASES), "failures": failures,
               "mutants": mutants,
               "mutants_killed": sum(1 for m in mutants if m["killed"]),
               "corpus_sha256": hashlib.sha256(
                   json.dumps(CASES, sort_keys=True, default=str).encode()).hexdigest()}
    receipt["passed"] = (not failures) and all(m["killed"] for m in mutants)

    for r in rows:
        print(r)
    print()
    for m in mutants:
        print(("killed  " if m["killed"] else "SURVIVED") + " " + m["mutant"] +
              (("  -> " + ",".join(m["fails"])) if m["fails"] else ""))
    print()
    print("TOTAL %d checks, %d/%d mutants killed"
          % (len(CASES), receipt["mutants_killed"], len(mutants)))
    print(json.dumps(receipt, ensure_ascii=False, indent=2))
    return 0 if receipt["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
