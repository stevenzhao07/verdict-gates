# -*- coding: utf-8 -*-
"""Gate: an effect once seen is not erasable by a later inventory.

Two observations from the same fixture set (Shunjiro Ono, agent-conformance, 2026-12-23), kept
as distinctions rather than requirements by their author, and promoted here to rules because
they have the same shape as everything else in this work:

  * a confirmed effect from a prior attempt must not be relabelled as this attempt's commit;
  * a later "complete" inventory that silently drops a known effect must leave the judgment at
    reconcile or pending, and must not close it.

The second one is the R11 problem one layer up. There, a clean history was read off a store that
could have been rewritten; here, a complete picture is read off a list that could have been
rebuilt. Both are the same error: treating the absence of a fact in a record as a fact about the
world, when the record's coverage is itself unverified.

Hence E4: completeness must be claimed with its coverage, and a completeness claim without a
coverage statement is not a completeness claim. Without it, "the inventory is complete" is an
adjective, and every effect the inventory omits disappears.
"""
import hashlib
import json
import sys

CLOSED = "CLOSED"
PENDING = "PENDING"
RECONCILE = "RECONCILE"
RELABELLED = "RELABELLED"


def base():
    return {"effect_seen_at": "attempt",      # attempt | later | none
            "effect_belongs_to": "att-77", "attempt": "att-77",
            "relabelled_as_current": False,
            "inventory_after_close": False,
            "known_effect_in_later_inventory": True,
            "inventory_claims_complete": True,
            "inventory_coverage_stated": True,
            "late_effect": False}


def g(**kw):
    r = base()
    r.update(kw)
    return r


def check(rec, disabled=()):
    bad = []

    def rule(name, cond, reason):
        if cond and name not in disabled:
            bad.append(reason)

    # E1 a prior attempt's effect is not this attempt's commit
    rule("relabel", rec.get("relabelled_as_current")
         or (rec.get("effect_seen_at") == "attempt"
             and rec.get("effect_belongs_to") != rec.get("attempt")),
         "prior_effect_relabelled_as_current_commit")

    # E2 a later inventory may not erase a known effect
    rule("erase", rec.get("inventory_after_close")
         and not rec.get("known_effect_in_later_inventory"),
         "known_effect_erased_by_a_later_complete_inventory")

    # E3 a late-appearing effect is not a final state
    rule("late", rec.get("late_effect"), "late_appearing_effect_closed_as_final")

    # E4 completeness without coverage
    rule("coverage", rec.get("inventory_claims_complete")
         and not rec.get("inventory_coverage_stated"),
         "completeness_claimed_without_a_coverage_statement")

    return (not bad), bad


def verdict(rec):
    ok, reasons = check(rec)
    if reasons and reasons[0] == "prior_effect_relabelled_as_current_commit":
        return RELABELLED
    if rec.get("late_effect") or (rec.get("inventory_after_close")
                                  and not rec.get("known_effect_in_later_inventory")):
        return RECONCILE
    if rec.get("inventory_after_close"):
        return PENDING
    return CLOSED


CASES = [
    ("P1 this attempt's own effect, closed", g(), CLOSED),
    ("P2 a later inventory that still carries the known effect", g(inventory_after_close=True),
     PENDING),

    ("E1 a prior attempt's effect presented as this attempt's commit",
     g(effect_belongs_to="att-76"), ("prior_effect_relabelled_as_current_commit", "relabel")),
    ("E2 the later complete inventory drops a known effect",
     g(inventory_after_close=True, known_effect_in_later_inventory=False),
     ("known_effect_erased_by_a_later_complete_inventory", "erase")),
    ("E3 a late-appearing effect closed as final", g(late_effect=True),
     ("late_appearing_effect_closed_as_final", "late")),
    ("E4 complete claimed, coverage not stated",
     g(inventory_after_close=True, inventory_coverage_stated=False),
     ("completeness_claimed_without_a_coverage_statement", "coverage")),
]


def main():
    rows, failures = [], []
    for label, rec, expect in CASES:
        ok, reasons = check(rec)
        v = verdict(rec)
        if isinstance(expect, str):
            good, want = (v == expect), expect
        else:
            good = (not ok) and any(expect[0] in r for r in reasons)
            want = "rejected by " + expect[0]
        rows.append("%s %-56s expect=%-50s got=%s %s"
                    % ("OK " if good else "BAD", label, want,
                       "allow" if ok else "reject", ",".join(reasons) or v))
        if not good:
            failures.append(label)

    mutants = []
    for label, rec, expect in CASES:
        if isinstance(expect, str):
            continue
        key = expect[1]
        ok_disabled, _ = check(rec, disabled=(key,))
        mutants.append({"mutant": "disable:" + key, "killed": bool(ok_disabled),
                        "fails": [label] if ok_disabled else []})

    receipt = {"gate": "effect_memory", "cases": len(CASES), "failures": failures,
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
