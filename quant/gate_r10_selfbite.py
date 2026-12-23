# -*- coding: utf-8 -*-
"""Gate: R10 applied to ourselves first.

R10 says a record the accused can delete is not a record. Written as a clause it is easy to
state and easy to aim at other people's systems. This gate turns it around and aims it at the
artifacts this work already publishes, because a rule that only binds the reader is not a
rule; it is a complaint.

The rules are deliberately about **where the bytes are**, not what the author promises:

  S1 retention  at least one copy must sit where the operator cannot delete it
  S2 anchor     an "external" anchor is not external if the operator controls it — a second
                repository under the same account is one copy, not two
  S3 claim      a record with no anchor the operator cannot withdraw MUST NOT be described
                as tamper-evident. Absence of an anchor is honest; the adjective is not
  S4 log        the deletion log must not be erasable by the authority that deleted
  S5 unlogged   a deletion recorded nowhere is an edit

The findings below are the state of this package on 2026-12-23, recorded rather than
softened: every artifact this work publishes today lives only in stores the operator can
delete, and none carries an external anchor. That is a real red against our own clause, and
the last two cases are the shape a fix must have, not a claim that the fix exists.
"""
import hashlib
import json
import sys


def art(name, stores, anchor="none", anchor_ours=False, deletion_logged=False,
        log_erasable=False, claims_tamper=False, deletion_happened=False):
    return {"artifact": name, "stores": stores, "external_anchor": anchor,
            "anchor_controlled_by_operator": anchor_ours,
            "deletion_logged": deletion_logged,
            "deletion_log_removable_by_same_authority": log_erasable,
            "claims_tamper_evident": claims_tamper,
            "deletion_happened": deletion_happened}


OURS = lambda n, extra=None: art(n, [{"who": "operator", "deletable_by_operator": True}] +
                                 (extra or []))


def check(rec, disabled=()):
    bad = []

    def rule(name, cond, reason):
        if cond and name not in disabled:
            bad.append(reason)

    rule("retention", not any(not s.get("deletable_by_operator", True)
                              for s in rec.get("stores", [])),
         "all_copies_inside_operator_delete_authority")

    rule("anchor", rec.get("external_anchor") not in (None, "none")
         and rec.get("anchor_controlled_by_operator"),
         "anchor_is_another_store_the_operator_controls")

    unanchored = (rec.get("external_anchor") in (None, "none")
                  or rec.get("anchor_controlled_by_operator"))
    rule("claim", rec.get("claims_tamper_evident") and unanchored,
         "tamper_evident_claim_without_an_anchor_the_operator_cannot_withdraw")

    rule("log", rec.get("deletion_logged")
         and rec.get("deletion_log_removable_by_same_authority"),
         "deletion_log_erasable_by_the_authority_that_deleted")

    rule("unlogged", rec.get("deletion_happened") and not rec.get("deletion_logged"),
         "deletion_not_recorded_as_an_accountable_event")

    return (not bad), bad


def fixed(name):
    """The shape a compliant artifact must have. Not a claim that ours has it."""
    return art(name,
               [{"who": "operator", "deletable_by_operator": True},
                {"who": "third_party_mirror", "deletable_by_operator": False}],
               anchor="chain_anchor", anchor_ours=False,
               deletion_logged=True, log_erasable=False, claims_tamper=True)


CASES = [
    # real state, recorded as found
    ("S1 public gates repo (GitHub only)", OURS("github:stevenzhao07/verdict-gates"),
     ("all_copies_inside_operator_delete_authority", "retention")),
    ("S1 the -01 draft, local copy plus the same repo",
     art("ietf/draft-zhao-dispatch-authority-01", [{"who": "operator", "deletable_by_operator": True},
                                                  {"who": "operator", "deletable_by_operator": True}]),
     ("all_copies_inside_operator_delete_authority", "retention")),
    ("S1 run receipt, one local file", OURS("quant/run_all_receipt.json"),
     ("all_copies_inside_operator_delete_authority", "retention")),
    ("S1 mail gate receipts, local plus our own mailbox",
     art("out/mail_receipts/*.sent.gate.json",
         [{"who": "operator", "deletable_by_operator": True},
          {"who": "operator", "deletable_by_operator": True}]),
     ("all_copies_inside_operator_delete_authority", "retention")),

    # attacks on the rules themselves
    ("S2 an anchor in our second repository",
     art("x", [{"who": "third_party_mirror", "deletable_by_operator": False}],
         anchor="github:stevenzhao07/verdict-gates-mirror", anchor_ours=True),
     ("anchor_is_another_store_the_operator_controls", "anchor")),
    ("S3 tamper-evident adjective, deletable substrate",
     art("x", [{"who": "third_party_mirror", "deletable_by_operator": False}],
         claims_tamper=True),
     ("tamper_evident_claim_without_an_anchor_the_operator_cannot_withdraw", "claim")),
    ("S4 deletion log erasable by the deleter",
     art("x", [{"who": "third_party_mirror", "deletable_by_operator": False}],
         anchor="chain_anchor", deletion_logged=True, log_erasable=True),
     ("deletion_log_erasable_by_the_authority_that_deleted", "log")),
    ("S5 a deletion recorded nowhere",
     art("x", [{"who": "third_party_mirror", "deletable_by_operator": False}],
         anchor="chain_anchor", deletion_happened=True),
     ("deletion_not_recorded_as_an_accountable_event", "unlogged")),

    # what a fix must look like
    ("P1 mirrored, chained, deletion logged elsewhere", fixed("x"), True),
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
        rows.append("%s %-56s expect=%-14s got=%s %s"
                    % ("OK " if good else "BAD", label, want,
                       "pass" if ok else "reject", ",".join(reasons)))
        if not good:
            failures.append(label)

    mutants, seen = [], set()
    for label, rec, expect in CASES:
        if isinstance(expect, bool):
            continue
        key = expect[1]
        if key in seen:
            continue
        seen.add(key)
        ok_disabled, _ = check(rec, disabled=(key,))
        mutants.append({"mutant": "disable:" + key, "killed": bool(ok_disabled),
                        "fails": [label] if ok_disabled else []})

    ours = [(l, check(r)[0]) for l, r, e in CASES if l.startswith("S1 ")]
    receipt = {"gate": "r10_selfbite", "cases": len(CASES), "failures": failures,
               "own_artifacts": [{"artifact": l, "conforms_to_R10": ok} for l, ok in ours],
               "mutants": mutants,
               "mutants_killed": sum(1 for m in mutants if m["killed"]),
               "corpus_sha256": hashlib.sha256(
                   json.dumps(CASES, sort_keys=True, default=str).encode()).hexdigest()}
    receipt["passed"] = (not failures) and all(m["killed"] for m in mutants)

    for r in rows:
        print(r)
    print()
    print("R10 self-audit: %d of %d own artifacts conform"
          % (sum(1 for _, ok in ours if ok), len(ours)))
    for l, ok in ours:
        print("  %-6s %s" % ("pass" if ok else "FAIL", l))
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
