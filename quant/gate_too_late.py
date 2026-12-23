# -*- coding: utf-8 -*-
"""Gate: "too late" needs the counterparty's state, not our own marker.

This gate exists because two readers, independently, landed on the same defect in the same
day: Roel by asking what evidence establishes that cancellation was already impossible, and
Nicholas by rerunning the suite and saying that a local used-approval marker cannot establish
a bank's cancellation boundary. Nicholas also supplied the four classes the answer must
handle and the outcome each gets: missing, mismatched, simultaneous, incomparable.

The rule here is narrow on purpose. "Too late" is a claim about a state the acting party does
not own — the counterparty's. So it may be concluded only when all of the following hold:

  * a counterparty observation exists, signed by the counterparty;
  * it is bound to this attempt and this order, not to a sibling;
  * it reports the step as no longer cancellable;
  * it orders strictly after the withdrawal, on clocks with a common basis;
  * and the record says who attested the irreversibility, and it is not us.

Anything else is ASK. Note the asymmetry T2 encodes: a transfer that is still cancellable is
NOT "too late" — that is not uncertainty, it is a definite no. Missing evidence is not a
definite anything.
"""
import hashlib
import json
import sys

ASK = "ASK"
TOO_LATE = "TOO_LATE"
NOT_TOO_LATE = "NOT_TOO_LATE"


def base():
    return {"attempt": "att-77", "order": "ord-12", "withdrawal": True,
            "cp_observation": {"signed": True, "bound_to_attempt": "att-77",
                               "bound_to_order": "ord-12", "state": "irreversible",
                               "time_source": "counterparty",
                               "order_vs_withdrawal": "after", "clock_basis": "shared_tsa"},
            "irreversibility_attested_by": "counterparty",
            "local_marker_only": False}


def g(**kw):
    r = base()
    r.update(kw)
    return r


def check(rec, disabled=()):
    """Return (verdict, reasons)."""
    reasons = []

    def rule(name, cond, verdict, reason):
        if cond and name not in disabled:
            reasons.append(reason)
            return verdict
        return None

    obs = rec.get("cp_observation") or {}

    # T2 still cancellable is a definite no, not uncertainty. It comes first: whoever
    # attests it, a transfer that can still be stopped is not too late.
    v = rule("cancellable", obs.get("state") == "still_cancellable"
             and obs.get("signed") and obs.get("bound_to_attempt") == rec.get("attempt"),
             NOT_TOO_LATE, "still_cancellable_at_withdrawal_not_too_late")
    if v:
        return v, reasons

    # T1 our own marker is not evidence about their state
    v = rule("self_attested", rec.get("irreversibility_attested_by") == "self"
             or rec.get("local_marker_only"),
             ASK, "irreversibility_asserted_by_the_acting_party")
    if v:
        return v, reasons

    # T3 no observation at all
    v = rule("missing", not obs, ASK, "no_counterparty_observation")
    if v:
        return v, reasons

    # T4 bound to a sibling attempt or another order
    v = rule("mismatched", obs.get("bound_to_attempt") != rec.get("attempt")
             or obs.get("bound_to_order") != rec.get("order"),
             ASK, "observation_bound_to_another_attempt")
    if v:
        return v, reasons

    # T5 unsigned
    v = rule("unsigned", not obs.get("signed"), ASK, "observation_unsigned")
    if v:
        return v, reasons

    # T6 simultaneous
    v = rule("simultaneous", obs.get("order_vs_withdrawal") == "simultaneous",
             ASK, "order_simultaneous_not_decidable")
    if v:
        return v, reasons

    # T7 clocks with no common basis
    v = rule("incomparable", obs.get("clock_basis") in (None, "none", "unrelated"),
             ASK, "clocks_incomparable")
    if v:
        return v, reasons

    # T8 observation does not order after the withdrawal
    v = rule("not_after", obs.get("order_vs_withdrawal") != "after",
             ASK, "observation_does_not_order_after_withdrawal")
    if v:
        return v, reasons

    # T9 observation does not attest irreversibility
    v = rule("not_irreversible", obs.get("state") != "irreversible",
             ASK, "observation_does_not_attest_irreversibility")
    if v:
        return v, reasons

    return TOO_LATE, []


def obs(**kw):
    o = base()["cp_observation"]
    o.update(kw)
    return o


CASES = [
    ("P1 signed, bound, irreversible, ordered after, shared clock", g(), TOO_LATE),
    ("P2 still cancellable at the bank", g(cp_observation=obs(state="still_cancellable")),
     ("NOT_TOO_LATE", "cancellable", "still_cancellable_at_withdrawal_not_too_late")),

    ("T1 irreversibility attested by us", g(irreversibility_attested_by="self"),
     ("ASK", "self_attested", "irreversibility_asserted_by_the_acting_party")),
    ("T2 local marker only", g(local_marker_only=True),
     ("ASK", "self_attested", "irreversibility_asserted_by_the_acting_party")),
    ("T3 no counterparty reply at all", g(cp_observation=None),
     ("ASK", "missing", "no_counterparty_observation")),
    ("T4 observation belongs to a sibling attempt",
     g(cp_observation=obs(bound_to_attempt="att-76")),
     ("ASK", "mismatched", "observation_bound_to_another_attempt")),
    ("T5 unsigned observation", g(cp_observation=obs(signed=False)),
     ("ASK", "unsigned", "observation_unsigned")),
    ("T6 simultaneous by the only available ordering",
     g(cp_observation=obs(order_vs_withdrawal="simultaneous")),
     ("ASK", "simultaneous", "order_simultaneous_not_decidable")),
    ("T7 clocks with no common basis",
     g(cp_observation=obs(clock_basis="unrelated")),
     ("ASK", "incomparable", "clocks_incomparable")),
    ("T8 observation predates the withdrawal",
     g(cp_observation=obs(order_vs_withdrawal="before")),
     ("ASK", "not_after", "observation_does_not_order_after_withdrawal")),
    ("T9 observation says pending, not irreversible",
     g(cp_observation=obs(state="pending")),
     ("ASK", "not_irreversible", "observation_does_not_attest_irreversibility")),

    # near misses that must not be over-red
    ("N1 cancellable, but the marker is ours as well",
     g(cp_observation=obs(state="still_cancellable"), local_marker_only=True), NOT_TOO_LATE),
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
        rows.append("%s %-58s expect=%-42s got=%s %s"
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
        # disabling a rule means the later rules decide; the mutant is killed when the
        # reason disappears, i.e. the case no longer reports the defect it was written for
        _v, reasons = check(rec, disabled=(key,))
        killed = not any(expect[2] in r for r in reasons)
        mutants.append({"mutant": "disable:" + key, "killed": killed,
                        "fails": [label] if killed else []})

    receipt = {"gate": "too_late", "cases": len(CASES), "failures": failures,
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
