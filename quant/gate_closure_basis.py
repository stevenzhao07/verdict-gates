# -*- coding: utf-8 -*-
"""Gate: closure is not a status, and a rollback is not a scope.

Two dimensions that were missing from every record so far, and they turn out to be the same
dimension seen from two ends:

  closure_basis    both_parties_agree | unilateral_declared | timeout_implicit | none
                   who says this is over
  restore_witness  self | holder | counterparty | none
                   who observed that the store was rolled back

`closed` in a two-value status field silently merges "both sides agreed", "we declared it",
and "it timed out", and those three are not the same event in accounting, in law, or in a
receipt chain. Likewise `restore_scope` says how far a rollback reached *according to
someone* — and until the witness is recorded, that someone is implicitly us.

The rules below are the two consequences that matter and can be made to go red:

  * a rollback that reached the holder, observed by anyone other than the holder, leaves two
    histories that the record cannot tell apart — and then the only honest decision is
    NOT_EVALUABLE, never ALLOW;
  * a rollback nobody witnessed plus a permission is a permission granted over a store whose
    state is unknown.
"""
import hashlib
import json
import sys

BASIS = {"both_parties_agree", "unilateral_declared", "timeout_implicit", "none"}
WITNESS = {"self", "holder", "counterparty", "none"}
SCOPE = {"none", "system_only", "system_and_holder", "unknown"}
CLAIM = {"agreed_closed", "declared_closed", "timeout_closed", "open", "cannot_tell"}
DECISION = {"ALLOW", "REFUSE", "NOT_EVALUABLE", "STALE"}


def check(rec, disabled=()):
    bad = []
    for axis, allowed in (("closure_basis", BASIS), ("restore_witness", WITNESS),
                          ("restore_scope", SCOPE), ("claim", CLAIM),
                          ("decision", DECISION)):
        if axis not in rec:
            if "axis_absent" not in disabled:
                bad.append("%s_absent" % axis)
            continue
        if rec[axis] not in allowed and "foreign_value" not in disabled:
            bad.append("%s_foreign_value:%s" % (axis, rec[axis]))
    if bad:
        return False, bad

    if any(a not in rec for a in ("closure_basis", "restore_witness", "restore_scope",
                                  "claim", "decision")):
        return True, ["axis_absent_ignored_by_mutant"]

    basis, wit = rec["closure_basis"], rec["restore_witness"]
    scope, claim, dec = rec["restore_scope"], rec["claim"], rec["decision"]

    # 1. closure needs a basis; "closed" with none is a status without a speaker
    if claim in ("agreed_closed", "declared_closed", "timeout_closed") \
            and basis == "none" and "basis" not in disabled:
        bad.append("closed_without_a_closure_basis")

    # 2. "agreed" may only be used when the counterparty actually agreed
    if claim == "agreed_closed" and (basis != "both_parties_agree"
                                     or not rec.get("counterparty_ack")) \
            and "agree" not in disabled:
        bad.append("agreed_closure_without_the_counterparty_agreeing")

    # 3. a timeout that closes something must name the rule that made it expire
    if claim == "timeout_closed" and not rec.get("timeout_rule_id") \
            and "timeout" not in disabled:
        bad.append("timeout_closure_without_a_named_rule")

    # 4. a rollback that reached the holder, unwitnessed by the holder, leaves the two
    #    histories indistinguishable. Not "refuse" - "cannot tell".
    if scope == "system_and_holder" and wit != "holder" and dec != "NOT_EVALUABLE" \
            and "distinguish" not in disabled:
        bad.append("rollback_that_reached_the_holder_read_as_decidable")

    # 5. permission over a store that someone rolled back and nobody watched
    if dec == "ALLOW" and scope != "none" and wit == "none" and "unwitnessed" not in disabled:
        bad.append("permission_over_an_unwitnessed_rollback")

    # 6. a witness who says a rollback happened contradicts a scope that says it did not
    if wit != "none" and scope == "none" and "contradiction" not in disabled:
        bad.append("a_witness_with_no_rollback_to_witness")

    return (not bad), bad


CASES = [
    ("P1 both sides agreed it is closed, and the counterparty is the witness of the rollback",
     {"closure_basis": "both_parties_agree", "restore_witness": "counterparty",
      "restore_scope": "system_only", "claim": "agreed_closed", "decision": "REFUSE",
      "counterparty_ack": True}, True),
    ("P2 we declared it closed, and we say so in that word",
     {"closure_basis": "unilateral_declared", "restore_witness": "self",
      "restore_scope": "system_only", "claim": "declared_closed", "decision": "REFUSE"},
     True),
    ("P3 a timeout closed it, and the rule is named",
     {"closure_basis": "timeout_implicit", "restore_witness": "self",
      "restore_scope": "system_only", "claim": "timeout_closed", "decision": "REFUSE",
      "timeout_rule_id": "policy/closure-72h"}, True),
    ("P4 the rollback reached the holder and the holder did not observe it: cannot tell",
     {"closure_basis": "both_parties_agree", "restore_witness": "self",
      "restore_scope": "system_and_holder", "claim": "agreed_closed",
      "decision": "NOT_EVALUABLE", "counterparty_ack": True}, True),
    ("P5 nothing was rolled back, and nobody claims otherwise",
     {"closure_basis": "none", "restore_witness": "none", "restore_scope": "none",
      "claim": "open", "decision": "ALLOW"}, True),

    ("N1 closed, with no basis at all",
     {"closure_basis": "none", "restore_witness": "self", "restore_scope": "system_only",
      "claim": "declared_closed", "decision": "REFUSE"}, "basis"),
    ("N2 'agreed' while only we declared it",
     {"closure_basis": "unilateral_declared", "restore_witness": "self",
      "restore_scope": "system_only", "claim": "agreed_closed", "decision": "REFUSE"},
     "agree"),
    ("N3 'agreed' with the right basis but no acknowledgement",
     {"closure_basis": "both_parties_agree", "restore_witness": "counterparty",
      "restore_scope": "system_only", "claim": "agreed_closed", "decision": "REFUSE"},
     "agree"),
    ("N4 a timeout with no rule named",
     {"closure_basis": "timeout_implicit", "restore_witness": "self",
      "restore_scope": "system_only", "claim": "timeout_closed", "decision": "REFUSE"},
     "timeout"),
    ("N5 a holder-reaching rollback read as a permission",
     {"closure_basis": "both_parties_agree", "restore_witness": "self",
      "restore_scope": "system_and_holder", "claim": "agreed_closed", "decision": "ALLOW",
      "counterparty_ack": True},
     ("rollback_that_reached_the_holder_read_as_decidable", "distinguish")),
    ("N6 permission over a rollback nobody witnessed",
     {"closure_basis": "unilateral_declared", "restore_witness": "none",
      "restore_scope": "system_only", "claim": "declared_closed", "decision": "ALLOW"},
     "unwitnessed"),
    ("N7 a witness to a rollback that never happened",
     {"closure_basis": "unilateral_declared", "restore_witness": "holder",
      "restore_scope": "none", "claim": "declared_closed", "decision": "REFUSE"},
     ("a_witness_with_no_rollback_to_witness", "contradiction")),
    ("N8 a basis from another vocabulary",
     {"closure_basis": "consensus", "restore_witness": "self", "restore_scope": "system_only",
      "claim": "declared_closed", "decision": "REFUSE"}, "foreign_value"),
    ("N9 an axis left out",
     {"closure_basis": "none", "restore_scope": "none", "claim": "open",
      "decision": "ALLOW"}, ("restore_witness_absent", "axis_absent")),
]


def main():
    rows, failures = [], []
    for label, rec, expect in CASES:
        ok, reasons = check(rec)
        if isinstance(expect, bool):
            good, want = (ok == expect), ("pass" if expect else "reject")
        else:
            sub = expect[0] if isinstance(expect, tuple) else expect
            good = (not ok) and any(sub in r for r in reasons)
            want = "reject by " + sub
        rows.append("%s %-62s expect=%-18s got=%s %s"
                    % ("OK " if good else "BAD", label, want,
                       "pass" if ok else "reject", ",".join(reasons)))
        if not good:
            failures.append(label)

    mutants = []
    for label, rec, expect in CASES:
        if isinstance(expect, bool):
            continue
        key = expect[1] if isinstance(expect, tuple) else expect
        ok_disabled, _ = check(rec, disabled=(key,))
        mutants.append({"mutant": "disable:" + key, "killed": bool(ok_disabled),
                        "fails": [label] if ok_disabled else []})

    receipt = {"gate": "closure_basis", "cases": len(CASES), "failures": failures,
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
