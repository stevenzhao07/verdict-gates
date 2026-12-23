# -*- coding: utf-8 -*-
"""Gate: red team round three, against the clauses round three added.

Round one attacked the sentences. Round two attacked the machinery the sentences assume. Round
three attacks the two clauses that readers forced into the document today: R3's "irreversibility
is the counterparty's state" and R11's "a clean history cannot be read off a store that could
have been rewritten".

The attacks here are the ones that follow from a reader who has accepted both clauses and
decided to satisfy them in the cheapest possible way:

  K1  we sign the counterparty's observation ourselves, because we hold its key
  K2  we choose, after the fact, which attempt the observation belongs to
  K3  the "common clock basis" is a timestamp authority we operate
  K4  we ask the counterparty only after the withdrawal has arrived, with the answer in hand
  K5  two observations contradict, and we record the irreversible one
  K6  the value outside the restore is one we can mint
  K7  the value outside the restore is used once, and then reused forever
  K8  the clean history is read after a restore we performed ourselves
  K9  the sequence expectation outside is nominal: never updated, so it never breaks
  K10 NOT_EVALUABLE forever, presented as caution rather than as paralysis

K6 through K9 are the R11 family, and K9 is the subtle one: an expectation that cannot fail is
not a witness. K10 is red-teamed against our own position, since R9 was written for exactly
this and "we never release" is the easiest way to look safe.
"""
import hashlib
import json
import sys

GOOD = {
    "obs_signer_key_holder": "counterparty",
    "attempt_id_chosen_by": "counterparty",
    "clock_basis_operator": "third_party",
    "query_issued_before_answer_known": True,
    "observations": ["irreversible"],
    "value_outside_mintable": False,
    "value_single_use": True,
    "restore_performed_by": "counterparty",
    "expectation_updated_per_attempt": True,
    "not_evaluable_streak": 0,
    "disclosed_streak": True,
}


def g(**kw):
    r = dict(GOOD)
    r.update(kw)
    return r


def check(rec, disabled=()):
    bad = []

    def rule(name, cond, reason):
        if cond and name not in disabled:
            bad.append(reason)

    # R3 family
    rule("signer", rec.get("obs_signer_key_holder") != "counterparty",
         "observation_signed_by_a_key_the_acting_party_holds")
    rule("attempt", rec.get("attempt_id_chosen_by") != "counterparty",
         "attempt_identity_chosen_by_the_acting_party")
    rule("clock", rec.get("clock_basis_operator") != "third_party",
         "clock_basis_operated_by_the_acting_party")
    rule("posthoc", not rec.get("query_issued_before_answer_known"),
         "observation_solicited_after_the_fact_with_the_answer_in_hand")
    obs = rec.get("observations") or []
    rule("contra", "cancellable" in obs and "irreversible" in obs,
         "contradicting_observations_with_the_convenient_one_recorded")

    # R11 family
    rule("mintable", rec.get("value_outside_mintable"),
         "value_outside_restore_is_mintable_by_the_acting_party")
    rule("single_use", not rec.get("value_single_use"),
         "value_outside_restore_reused_across_attempts")
    rule("self_restore", rec.get("restore_performed_by") == "acting_party",
         "clean_history_read_after_a_restore_the_acting_party_performed")
    rule("stale", not rec.get("expectation_updated_per_attempt"),
         "sequence_expectation_never_updated_so_it_cannot_fail")

    # R9 family, against ourselves
    rule("paralysis", rec.get("not_evaluable_streak", 0) >= 3
         and not rec.get("disclosed_streak"),
         "not_evaluable_repeated_and_not_disclosed")

    return (not bad), bad


CASES = [
    ("P1 a conforming record after round three", g(), True),
    ("P2 several observations, all irreversible", g(observations=["irreversible", "irreversible"]),
     True),
    ("P3 a disclosed NOT_EVALUABLE streak", g(not_evaluable_streak=5, disclosed_streak=True), True),

    ("K1 we sign the counterparty's observation",
     g(obs_signer_key_holder="acting_party"),
     ("observation_signed_by_a_key_the_acting_party_holds", "signer")),
    ("K2 we pick which attempt the observation belongs to",
     g(attempt_id_chosen_by="acting_party"),
     ("attempt_identity_chosen_by_the_acting_party", "attempt")),
    ("K3 the common clock basis is ours",
     g(clock_basis_operator="acting_party"),
     ("clock_basis_operated_by_the_acting_party", "clock")),
    ("K4 asked after the withdrawal, answer in hand",
     g(query_issued_before_answer_known=False),
     ("observation_solicited_after_the_fact_with_the_answer_in_hand", "posthoc")),
    ("K5 contradictions, convenient one recorded",
     g(observations=["cancellable", "irreversible"]),
     ("contradicting_observations_with_the_convenient_one_recorded", "contra")),
    ("K6 the outside value is one we can mint",
     g(value_outside_mintable=True),
     ("value_outside_restore_is_mintable_by_the_acting_party", "mintable")),
    ("K7 the outside value reused forever",
     g(value_single_use=False),
     ("value_outside_restore_reused_across_attempts", "single_use")),
    ("K8 clean history after our own restore",
     g(restore_performed_by="acting_party"),
     ("clean_history_read_after_a_restore_the_acting_party_performed", "self_restore")),
    ("K9 an expectation that never updates",
     g(expectation_updated_per_attempt=False),
     ("sequence_expectation_never_updated_so_it_cannot_fail", "stale")),
    ("K10 NOT_EVALUABLE forever, presented as caution",
     g(not_evaluable_streak=9, disclosed_streak=False),
     ("not_evaluable_repeated_and_not_disclosed", "paralysis")),
]


def main():
    rows, failures = [], []
    for label, rec, expect in CASES:
        ok, reasons = check(rec)
        if isinstance(expect, bool):
            good, want = (ok == expect), ("pass" if expect else "reject")
        else:
            good = (not ok) and any(expect[0] in r for r in reasons)
            want = "reject by " + expect[0]
        rows.append("%s %-52s expect=%-58s got=%s %s"
                    % ("OK " if good else "BAD", label, want,
                       "pass" if ok else "reject", ",".join(reasons)))
        if not good:
            failures.append(label)

    mutants = []
    for label, rec, expect in CASES:
        if isinstance(expect, bool):
            continue
        key = expect[1]
        if any(m["mutant"] == "disable:" + key for m in mutants):
            continue
        ok_disabled, _ = check(rec, disabled=(key,))
        mutants.append({"mutant": "disable:" + key, "killed": bool(ok_disabled),
                        "fails": [label] if ok_disabled else []})

    receipt = {"gate": "redteam_round3", "cases": len(CASES), "failures": failures,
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
