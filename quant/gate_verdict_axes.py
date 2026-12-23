# -*- coding: utf-8 -*-
"""Gate: a verdict is a tuple, and the tuple's axes may not be folded into one value.

The rule under test is the one change that pays for itself everywhere else: a decision, the
strength of the evidence behind it, the provenance of the authority, and whether the store
could have been rolled back are four different questions. Every mature vocabulary in this
space converged on at least four values for the decision alone — RATS/AR4SI's four
trustworthiness tiers (none, affirming, warning, contraindicated), C2PA's well-formed /
valid / trusted / invalid — because three values either force "we could not tell" and "it
failed" into one slot or drop one of them.

Our own records had the opposite shape: one word carried the decision, the reason, the
evidence grade, and the freshness at once. That works until someone asks "allowed on whose
evidence, produced by whom, before or after the withdrawal" — and the word cannot answer,
because the answer was never stored.

  decision       ALLOW | REFUSE | NOT_EVALUABLE | STALE
  evidence_tier  E0 | E1 | E2 | E3 | E4        who produced the evidence
  authority      holder_this_attempt | holder_earlier_attempt | system_record_only | none
  restore_scope  none | system_only | system_and_holder | unknown

Each negative case below is a defect that was found in prose before it became a case here:
an ALLOW on a system's own record, an E3 claim with no outside runner, a STALE folded into
NOT_EVALUABLE, one field holding two axes, a finding on one's own evidence not marked as
such.
"""
import hashlib
import json
import sys

DECISIONS = {"ALLOW", "REFUSE", "NOT_EVALUABLE", "STALE"}
TIERS = {"E0", "E1", "E2", "E3", "E4"}
AUTHORITY = {"holder_this_attempt", "holder_earlier_attempt", "system_record_only", "none"}
RESTORE = {"none", "system_only", "system_and_holder", "unknown"}

FOREIGN_DECISION_WORDS = {"insufficient", "sufficient", "covers", "cannot_decide",
                          "stale_but_valid", "probably", "unknown"}


def check(record, disabled=()):
    """Return (ok, reasons). `disabled` removes one rule, so a case can show it is load-bearing."""
    bad = []
    for axis, allowed in (("decision", DECISIONS), ("evidence_tier", TIERS),
                          ("authority", AUTHORITY), ("restore_scope", RESTORE)):
        if axis not in record:
            if "axis_absent" not in disabled:
                bad.append("%s_absent" % axis)
            continue
        val = record[axis]
        if isinstance(val, (list, tuple, set)):
            if "multi_valued" not in disabled:
                bad.append("%s_multi_valued" % axis)
        elif val not in allowed:
            if "foreign_word" not in disabled:
                bad.append("%s_foreign_value:%s" % (axis, val))

    if any(r.startswith(("axis", "decision_", "evidence_tier_", "authority_", "restore_scope_"))
           for r in bad):
        return False, bad

    missing = [a for a in ("decision", "evidence_tier", "authority", "restore_scope")
               if a not in record]
    if missing:
        # only reachable when the absence rule itself is disabled for a mutant run
        return True, ["%s_absent_ignored_by_mutant" % a for a in missing]

    d, tier = record["decision"], record["evidence_tier"]
    auth, scope = record["authority"], record["restore_scope"]

    if str(d).lower() in FOREIGN_DECISION_WORDS and "foreign_word" not in disabled:
        bad.append("decision_carries_another_axis")

    if tier in ("E3", "E4") and not record.get("outside_receipt") \
            and "tier_receipt" not in disabled:
        bad.append("tier_claims_an_outside_runner_without_a_receipt")

    if d == "ALLOW" and auth == "system_record_only" and "allow_system" not in disabled:
        bad.append("allow_on_the_systems_own_record")

    if d == "ALLOW" and auth == "holder_earlier_attempt" and not record.get("rebound") \
            and "allow_earlier" not in disabled:
        bad.append("allow_on_an_earlier_attempts_answer")

    if d == "ALLOW" and scope == "unknown" and "allow_unknown_scope" not in disabled:
        bad.append("allow_without_knowing_the_restore_scope")

    if d == "STALE" and record.get("time_state") not in ("stale", None) \
            and "stale_without_state" not in disabled:
        bad.append("stale_decision_without_a_stale_time_state")

    if d == "NOT_EVALUABLE" and record.get("time_state") == "stale" \
            and "stale_folded" not in disabled:
        bad.append("unreadable_folded_into_stale")

    if tier in ("E0", "E1") and d in ("ALLOW", "REFUSE") and not record.get("self_use") \
            and "self_use" not in disabled:
        bad.append("finding_on_own_evidence_without_marking_self_use")

    return (not bad), bad


CASES = [
    ("P1 allow on a holder's answer in this attempt",
     {"decision": "ALLOW", "evidence_tier": "E2", "authority": "holder_this_attempt",
      "restore_scope": "system_only", "time_state": "fresh"}, True),
    ("P2 refuse, because the holder said no",
     {"decision": "REFUSE", "evidence_tier": "E2", "authority": "holder_this_attempt",
      "restore_scope": "system_only", "time_state": "fresh"}, True),
    ("P3 not evaluable after a rollback that took the holder too",
     {"decision": "NOT_EVALUABLE", "evidence_tier": "E2", "authority": "none",
      "restore_scope": "system_and_holder", "time_state": "unknown"}, True),
    ("P4 stale, carried as a time state rather than as a verdict on the evidence",
     {"decision": "STALE", "evidence_tier": "E2", "authority": "holder_this_attempt",
      "restore_scope": "system_only", "time_state": "stale"}, True),
    ("P5 E3 with an outside receipt",
     {"decision": "ALLOW", "evidence_tier": "E3", "authority": "holder_this_attempt",
      "restore_scope": "system_only", "time_state": "fresh", "outside_receipt": "sha256:aa"},
     True),
    ("P6 self-use marked, E1, and saying so",
     {"decision": "ALLOW", "evidence_tier": "E1", "authority": "holder_this_attempt",
      "restore_scope": "system_only", "time_state": "fresh", "self_use": True}, True),

    ("N1 allow on the system's own record (the fresh-yes defect)",
     {"decision": "ALLOW", "evidence_tier": "E2", "authority": "system_record_only",
      "restore_scope": "system_only", "time_state": "fresh"},
     ("allow_on_the_systems_own_record", "allow_system")),
    ("N2 E3 with no outside runner behind it",
     {"decision": "ALLOW", "evidence_tier": "E3", "authority": "holder_this_attempt",
      "restore_scope": "system_only", "time_state": "fresh"},
     ("tier_claims_an_outside_runner_without_a_receipt", "tier_receipt")),
    ("N3 one field holding two decisions",
     {"decision": ["ALLOW", "REFUSE"], "evidence_tier": "E2",
      "authority": "holder_this_attempt", "restore_scope": "system_only"},
     ("decision_multi_valued", "multi_valued")),
    ("N4 a sufficiency word standing in the decision field",
     {"decision": "insufficient", "evidence_tier": "E2", "authority": "holder_this_attempt",
      "restore_scope": "system_only", "time_state": "fresh"},
     ("decision_foreign_value:insufficient", "foreign_word")),
    ("N5 stale folded into not-evaluable",
     {"decision": "NOT_EVALUABLE", "evidence_tier": "E2", "authority": "none",
      "restore_scope": "system_only", "time_state": "stale"},
     ("unreadable_folded_into_stale", "stale_folded")),
    ("N6 allow with the restore scope unknown",
     {"decision": "ALLOW", "evidence_tier": "E2", "authority": "holder_this_attempt",
      "restore_scope": "unknown", "time_state": "fresh"},
     ("allow_without_knowing_the_restore_scope", "allow_unknown_scope")),
    ("N7 an E1 finding not marked as self-use",
     {"decision": "ALLOW", "evidence_tier": "E1", "authority": "holder_this_attempt",
      "restore_scope": "system_only", "time_state": "fresh"},
     ("finding_on_own_evidence_without_marking_self_use", "self_use")),
    ("N8 a rebooted answer from an earlier attempt, presented as this attempt's",
     {"decision": "ALLOW", "evidence_tier": "E2", "authority": "holder_earlier_attempt",
      "restore_scope": "system_only", "time_state": "fresh"},
     ("allow_on_an_earlier_attempts_answer", "allow_earlier")),
    ("N9 an axis left out entirely",
     {"decision": "ALLOW", "evidence_tier": "E2", "authority": "holder_this_attempt"},
     ("restore_scope_absent", "axis_absent")),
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
        rows.append("%s %-58s expect=%-22s got=%s %s"
                    % ("OK " if good else "BAD", label, want,
                       "pass" if ok else "reject", ",".join(reasons)))
        if not good:
            failures.append(label)

    # Each mutant removes exactly one rule; the case that rule protects must then pass when
    # it should not, which is what makes the rule load-bearing rather than decorative.
    mutants = []
    for label, rec, expect in CASES:
        if isinstance(expect, bool):
            continue
        ok_when_disabled, _ = check(rec, disabled=(expect[1],))
        mutants.append({"mutant": "disable:" + expect[1],
                        "killed": bool(ok_when_disabled),
                        "fails": [label] if ok_when_disabled else []})

    receipt = {
        "gate": "verdict_axes_separate",
        "cases": len(CASES),
        "failures": failures,
        "mutants": mutants,
        "mutants_killed": sum(1 for m in mutants if m["killed"]),
        "corpus_sha256": hashlib.sha256(
            json.dumps(CASES, sort_keys=True, default=str).encode()).hexdigest(),
        "passed": not failures and all(m["killed"] for m in mutants),
    }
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
