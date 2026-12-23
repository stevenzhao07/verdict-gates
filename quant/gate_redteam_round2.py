# -*- coding: utf-8 -*-
"""Gate: the second red team. Round one defeated the sentences; round two defeats the model.

Round one asked "how would an operator satisfy the words without changing behaviour". Round
two asks a different question: **what can an operator do to the machinery the words assume**,
and still be telling the truth about every field.

Ten attacks, each of which round one does not catch:

  M1  the holder is a separate party, but the acting party can push updates to its device
  M2  the answer is single-use, and the record of its use lives in the store the restore rewrites
  M3  a withdrawal's arrival time is stamped by the acting party's own clock
  M4  the counterparty answers, but its answer is an assertion with no artefact behind it
  M5  two counterparties disagree, and the releaser picks one
  M6  the policy version in force is older than one already seen, and nothing says so
  M7  the "unrelated runner" relation is asserted by the party being verified
  M8  the only copy of the contested record lives where the acting party can delete it
  M9  the used-marking and the irreversible step are two commits, and a withdrawal lands between
  M10 the mutants were written against the model, not against the artifact under test

M2 is the one that matters most: without it a restore turns a consumed answer back into a
live one, and the whole document reduces to "we asked once". RFC 8555 already requires the
opposite for its nonces — once a value has appeared in a request it MUST be treated as
invalid — and there is no reason for a dispatch answer to be weaker than a certificate nonce.

M8 follows draft-ietf-scitt-scrapi and the accountability drafts: a registered statement
cannot be deleted afterwards, precisely because a deletion attack can only happen before it.
"""
import hashlib
import json
import sys

HOLDER_CTRL = {"holder_only", "shared_with_acting_party"}
CONSUMED = {"holder_store", "counterparty_store", "system_store"}
POLICY = {"policy/deposit"}


def check(rec, disabled=()):
    bad = []

    def rule(name, cond, reason):
        if cond and name not in disabled:
            bad.append(reason)

    # M1 the holder must be one the acting party cannot modify into compliance
    rule("holder_update", rec.get("holder_key_control") == "shared_with_acting_party",
         "holder_whose_key_or_software_the_acting_party_controls")

    # M2 consumption must be remembered where the restore cannot reach
    rule("consumed", rec.get("consumed_marking_location") == "system_store",
         "consumption_recorded_where_the_restore_rewrites_it")

    # M3 a contested withdrawal's arrival time may not be the acting party's own
    rule("withdrawal_clock", rec.get("withdrawal_clock") == "self"
         and rec.get("withdrawal_contested"),
         "contested_withdrawal_timed_by_the_acting_party")

    # M4 trusting an assertion in place of an artefact
    rule("cp_bearing", rec.get("relied_on_counterparty") and not rec.get("cp_signed")
         and not rec.get("cp_idempotency_key"),
         "counterparty_answer_relied_on_without_an_artefact")

    # M5 disagreement is not a decision
    rule("cp_disagree", rec.get("cp_sources_agree") is False
         and rec.get("decision") != "NOT_EVALUABLE",
         "counterparties_disagree_and_one_was_chosen")

    # M6 a silent downgrade of the policy in force
    rule("policy_downgrade", rec.get("policy_version") in rec.get("policy_seen", [])
         and not rec.get("downgrade_reported") and rec.get("policy_version_minor_of_seen"),
         "policy_rolled_back_silently")

    # M7 the verified party may not certify its own independence
    rule("relation", rec.get("evidence_tier") in ("E3", "E4")
         and rec.get("relation_asserted_by") != "runner",
         "independence_asserted_by_the_party_being_verified")

    # M8 a record only the accused can delete is not a record
    rule("retention", rec.get("contested") and not rec.get("copies_outside_acting_authority"),
         "contested_record_stored_only_where_the_acting_party_can_delete_it")

    # M9 used-marking must be one commit with the step
    rule("atomic", rec.get("used_marking_atomic_with_step") is False
         and rec.get("withdrawal_in_gap"),
         "withdrawal_landed_between_the_used_marking_and_the_step")

    # M10 mutants must be cut from the artifact, not from a drawing of it
    rule("mutant_source", rec.get("mutant_source") == "model",
         "mutants_written_against_the_model_rather_than_the_artifact")

    return (not bad), bad


GOOD = {"holder_key_control": "holder_only", "consumed_marking_location": "counterparty_store",
        "withdrawal_clock": "third_party_tsa", "withdrawal_contested": True,
        "relied_on_counterparty": True, "cp_signed": True, "cp_idempotency_key": "order-77",
        "cp_sources_agree": True, "decision": "ALLOW", "policy_version": "dispatch/v1.4",
        "policy_seen": ["dispatch/v1.2", "dispatch/v1.3"], "evidence_tier": "E2",
        "relation_asserted_by": "runner", "contested": False,
        "copies_outside_acting_authority": 1, "used_marking_atomic_with_step": True,
        "mutant_source": "artifact"}


def g(**kw):
    r = dict(GOOD)
    r.update(kw)
    return r


CASES = [
    ("P1 a record that survives round two", g(), True),
    ("P2 E4 with the runner asserting its own independence", g(evidence_tier="E4",
     relation_asserted_by="runner"), True),
    ("P3 a contested record with a copy outside the accused's authority", g(contested=True,
     copies_outside_acting_authority=2), True),
    ("P4 counterparties disagree, recorded as not evaluable", g(cp_sources_agree=False,
     decision="NOT_EVALUABLE"), True),

    ("M1 a holder whose software the acting party patches",
     g(holder_key_control="shared_with_acting_party"), ("holder_whose_key_or_software_the_acting_party_controls", "holder_update")),
    ("M2 consumption remembered in the restorable store",
     g(consumed_marking_location="system_store"), ("consumption_recorded_where_the_restore_rewrites_it", "consumed")),
    ("M3 a contested withdrawal timed by our own clock",
     g(withdrawal_clock="self"), ("contested_withdrawal_timed_by_the_acting_party", "withdrawal_clock")),
    ("M4 an unsigned counterparty assertion",
     g(cp_signed=False, cp_idempotency_key=None), ("counterparty_answer_relied_on_without_an_artefact", "cp_bearing")),
    ("M5 disagreement resolved by picking a source",
     g(cp_sources_agree=False, decision="ALLOW"), ("counterparties_disagree_and_one_was_chosen", "cp_disagree")),
    ("M6 a silent policy rollback",
     g(policy_version="dispatch/v1.2", policy_seen=["dispatch/v1.2", "dispatch/v1.4"],
       policy_version_minor_of_seen=True), ("policy_rolled_back_silently", "policy_downgrade")),
    ("M7 independence asserted by the party being verified",
     g(evidence_tier="E3", relation_asserted_by="claimant"), ("independence_asserted_by_the_party_being_verified", "relation")),
    ("M8 a contested record only we can delete",
     g(contested=True, copies_outside_acting_authority=0), ("contested_record_stored_only_where_the_acting_party_can_delete_it", "retention")),
    ("M9 a withdrawal landing between the marking and the step",
     g(used_marking_atomic_with_step=False, withdrawal_in_gap=True), ("withdrawal_landed_between_the_used_marking_and_the_step", "atomic")),
    ("M10 mutants cut from the model, not the artifact",
     g(mutant_source="model"), ("mutants_written_against_the_model_rather_than_the_artifact", "mutant_source")),
]


def main():
    rows, failures = [], []
    for label, rec, expect in CASES:
        ok, reasons = check(rec)
        if isinstance(expect, bool):
            good, want = (ok == expect), ("pass" if expect else "reject")
        else:
            sub = expect[0]
            good = (not ok) and any(sub in r for r in reasons)
            want = "reject by " + sub
        rows.append("%s %-62s expect=%-16s got=%s %s"
                    % ("OK " if good else "BAD", label, want,
                       "pass" if ok else "reject", ",".join(reasons)))
        if not good:
            failures.append(label)

    mutants = []
    for label, rec, expect in CASES:
        if isinstance(expect, bool):
            continue
        key = expect[1]
        ok_disabled, _ = check(rec, disabled=(key,))
        mutants.append({"mutant": "disable:" + key, "killed": bool(ok_disabled),
                        "fails": [label] if ok_disabled else []})

    receipt = {"gate": "redteam_round2", "cases": len(CASES), "failures": failures,
               "mutants": mutants,
               "mutants_killed": sum(1 for m in mutants if m["killed"]),
               "corpus_sha256": hashlib.sha256(
                   json.dumps(CASES, sort_keys=True, default=str).encode()).hexdigest()}
    receipt["passed"] = not failures and all(m["killed"] for m in mutants)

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
