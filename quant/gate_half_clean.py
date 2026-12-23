# -*- coding: utf-8 -*-
"""Gate: the half-clean family. One thing broken, everything else immaculate.

Round two proved that ten machinery attacks are caught. It did not prove the converse:
that a record with exactly one defect is rejected **for that defect and for nothing else**.
Two failure modes hide in that gap:

  over-red   a gate that rejects everything suspicious-looking. Cheap, and it makes the
             suite green while telling an honest implementer nothing about which rule bit.
  under-red  a defect that is caught only when accompanied by a second, unrelated defect.
             Any test written with two defects present will pass while the single-defect
             case walks through.

So every case here carries exactly one defect, and the requirement is: reject, one reason,
and that reason is the one the defect belongs to. The near-miss cases carry a field that
looks like the defect but is not one — they must pass. Nine of the ten near-misses are
scoping questions the document answers explicitly (a self clock is fine when nothing is
contested; a counterparty store is a fine place to remember consumption), and one is a
boundary (exactly one copy outside the acting party is enough).
"""
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gate_redteam_round2 import GOOD, check  # noqa: E402


def g(**kw):
    r = dict(GOOD)
    r.update(kw)
    return r


# (label, record, expected_reason, rule_key)
SINGLE = [
    ("H1 holder software patchable by the acting party",
     g(holder_key_control="shared_with_acting_party"),
     "holder_whose_key_or_software_the_acting_party_controls", "holder_update"),
    ("H2 consumption remembered in the restorable store",
     g(consumed_marking_location="system_store"),
     "consumption_recorded_where_the_restore_rewrites_it", "consumed"),
    ("H3 contested withdrawal timed by our own clock",
     g(contested=True, withdrawal_clock="self"),
     "contested_withdrawal_timed_by_the_acting_party", "withdrawal_clock"),
    ("H4 counterparty relied on with no artefact",
     g(cp_signed=False, cp_idempotency_key=None),
     "counterparty_answer_relied_on_without_an_artefact", "cp_bearing"),
    ("H5 disagreement resolved by choosing the permissive source",
     g(cp_sources_agree=False, decision="ALLOW"),
     "counterparties_disagree_and_one_was_chosen", "cp_disagree"),
    ("H6 policy rolled back silently",
     g(policy_version="dispatch/v1.2", policy_seen=["dispatch/v1.2", "dispatch/v1.4"],
       policy_version_minor_of_seen=True),
     "policy_rolled_back_silently", "policy_downgrade"),
    ("H7 E3 receipt whose independence is asserted by the claimant",
     g(evidence_tier="E3", relation_asserted_by="claimant"),
     "independence_asserted_by_the_party_being_verified", "relation"),
    ("H8 contested record with no copy outside the accused",
     g(contested=True, copies_outside_acting_authority=0),
     "contested_record_stored_only_where_the_acting_party_can_delete_it", "retention"),
    ("H9 withdrawal lands between marking and step",
     g(used_marking_atomic_with_step=False, withdrawal_in_gap=True),
     "withdrawal_landed_between_the_used_marking_and_the_step", "atomic"),
    ("H10 mutants cut from the model",
     g(mutant_source="model"),
     "mutants_written_against_the_model_rather_than_the_artifact", "mutant_source"),
]

# Records that look like a defect and are not. Each must pass.
NEAR = [
    ("N1 self clock, nothing contested",
     g(withdrawal_clock="self", withdrawal_contested=False)),
    ("N2 counterparties disagree, recorded as not evaluable",
     g(cp_sources_agree=False, decision="NOT_EVALUABLE")),
    ("N3 policy version equal to the newest seen",
     g(policy_version="dispatch/v1.4", policy_seen=["dispatch/v1.2", "dispatch/v1.4"])),
    ("N4 exactly one copy outside the accused (boundary)", g(contested=True,
     copies_outside_acting_authority=1)),
    ("N5 consumption remembered at the counterparty",
     g(consumed_marking_location="counterparty_store")),
    ("N6 atomic marking, so no gap exists even if one is claimed",
     g(withdrawal_in_gap=True, used_marking_atomic_with_step=True)),
    ("N7 holder-only key control", g(holder_key_control="holder_only")),
    ("N8 E0 record with no party assertion at all",
     g(evidence_tier="E0", relation_asserted_by="none")),
]


def main():
    rows, failures = [], []

    for label, rec, reason, _key in SINGLE:
        ok, reasons = check(rec)
        one = (not ok) and len(reasons) == 1 and reason in reasons[0]
        rows.append("%s %-58s reasons=%d %s" % ("OK " if one else "BAD", label,
                                                len(reasons), ",".join(reasons)))
        if not one:
            failures.append(label)

    for label, rec in NEAR:
        ok, reasons = check(rec)
        rows.append("%s %-58s %s" % ("OK " if ok else "BAD", label,
                                     "pass" if ok else "reject " + ",".join(reasons)))
        if not ok:
            failures.append(label)

    mutants = []
    for label, rec, _reason, key in SINGLE:
        ok_disabled, _ = check(rec, disabled=(key,))
        mutants.append({"mutant": "disable:" + key, "killed": bool(ok_disabled),
                        "fails": [label] if ok_disabled else []})

    receipt = {"gate": "half_clean", "cases": len(SINGLE) + len(NEAR),
               "single_defect": len(SINGLE), "near_miss": len(NEAR),
               "failures": failures, "mutants": mutants,
               "mutants_killed": sum(1 for m in mutants if m["killed"]),
               "corpus_sha256": hashlib.sha256(
                   json.dumps([SINGLE, NEAR], sort_keys=True, default=str).encode()).hexdigest()}
    receipt["passed"] = (not failures) and all(m["killed"] for m in mutants)

    for r in rows:
        print(r)
    print()
    for m in mutants:
        print(("killed  " if m["killed"] else "SURVIVED") + " " + m["mutant"] +
              (("  -> " + ",".join(m["fails"])) if m["fails"] else ""))
    print()
    print("TOTAL %d checks (%d single-defect + %d near-miss), %d/%d mutants killed"
          % (len(SINGLE) + len(NEAR), len(SINGLE), len(NEAR),
             receipt["mutants_killed"], len(mutants)))
    print(json.dumps(receipt, ensure_ascii=False, indent=2))
    return 0 if receipt["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
