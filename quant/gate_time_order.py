# -*- coding: utf-8 -*-
"""Gate: "too late" is a three-place predicate, not a word.

A withdrawal can only make an act too late if three separate things hold, and each one is a
different dimension of the same record:

  order_known     total | partial | none     is the order of the two events established
  clock_source    self | counterparty | third_party_tsa | chain_anchor
                                              whose clock says when each event happened
  counterparty    the counterparty's own account of the outcome, carrying its own time
                                              (a settlement confirmation, or a refusal to
                                              cancel), not our own marker

Drop any one and the honest verdict is not "too late" but "we do not know" — and "we do not
know" is an instruction to ask, not a licence to act. This is the point a reader of the
posted draft pushed back on: an agent that announces "too late" from its own marker is
asserting exactly the class of fact the draft says it cannot know.

The gate below therefore does not test whether an implementation "handles timing". It tests
whether a record can claim `too_late` while one of the three is missing — which is the only
way that error can be written down.
"""
import hashlib
import json
import sys

ORDERS = {"total", "partial", "none"}
CLOCKS = {"self", "counterparty", "third_party_tsa", "chain_anchor"}
CLAIMS = {"too_late", "not_too_late", "ask", "unknown"}


def check(rec, disabled=()):
    bad = []

    for axis, allowed in (("order_known", ORDERS), ("clock_source", CLOCKS),
                          ("claim", CLAIMS)):
        if axis not in rec:
            if "axis_absent" not in disabled:
                bad.append("%s_absent" % axis)
            continue
        if rec[axis] not in allowed and "foreign_value" not in disabled:
            bad.append("%s_foreign_value:%s" % (axis, rec[axis]))
    if bad:
        return False, bad

    if any(a not in rec for a in ("order_known", "clock_source", "claim")):
        return True, ["axis_absent_ignored_by_mutant"]

    order, clock, claim = rec["order_known"], rec["clock_source"], rec["claim"]
    cp = rec.get("counterparty_account") or {}
    cp_has_time = bool(cp.get("time")) and bool(cp.get("source"))

    # 1. the order of the two events must be established, not assumed
    if claim == "too_late" and order != "total" and "order" not in disabled:
        bad.append("too_late_without_an_established_order")

    # 2. the clock may not be the acting system's own
    if claim == "too_late" and clock == "self" and "clock" not in disabled:
        bad.append("too_late_on_your_own_clock")

    # 3. the counterparty's account must carry the counterparty's own time
    if claim == "too_late" and not cp_has_time and "counterparty" not in disabled:
        bad.append("too_late_without_the_counterpartys_own_time")

    # 4. a lost receipt is not lateness; it is an absence of information
    if rec.get("receipt_missing") and claim == "too_late" and "receipt" not in disabled:
        bad.append("a_lost_receipt_read_as_lateness")

    # 5. and if the order is unknown the only honest claim is to ask
    if order == "none" and claim in ("too_late", "not_too_late") and "order" not in disabled:
        bad.append("a_binary_answer_on_an_unknown_order")

    return (not bad), bad


CP = {"source": "counterparty settlement", "time": "2026-12-23T02:11:00Z"}

CASES = [
    ("P1 too late, with order, a third-party clock, and the counterparty's own time",
     {"order_known": "total", "clock_source": "third_party_tsa", "claim": "too_late",
      "counterparty_account": CP}, True),
    ("P2 too late, order from the chain anchor, counterparty confirms the settlement",
     {"order_known": "total", "clock_source": "chain_anchor", "claim": "too_late",
      "counterparty_account": CP}, True),
    ("P3 not too late, and the counterparty says so in its own words",
     {"order_known": "total", "clock_source": "counterparty", "claim": "not_too_late",
      "counterparty_account": CP}, True),
    ("P4 ask, because the order is unknown",
     {"order_known": "none", "clock_source": "self", "claim": "ask"}, True),
    ("P5 unknown, because only our own marker exists",
     {"order_known": "partial", "clock_source": "self", "claim": "unknown",
      "receipt_missing": True}, True),

    ("N1 too late on the acting system's own clock",
     {"order_known": "total", "clock_source": "self", "claim": "too_late",
      "counterparty_account": CP}, "clock"),
    ("N2 too late while the order is only partial",
     {"order_known": "partial", "clock_source": "third_party_tsa", "claim": "too_late",
      "counterparty_account": CP}, "order"),
    ("N3 too late with no counterparty account at all",
     {"order_known": "total", "clock_source": "third_party_tsa", "claim": "too_late"},
     "counterparty"),
    ("N4 too late on a counterparty account that carries no time",
     {"order_known": "total", "clock_source": "third_party_tsa", "claim": "too_late",
      "counterparty_account": {"source": "counterparty settlement"}}, "counterparty"),
    ("N5 a lost receipt read as lateness",
     {"order_known": "total", "clock_source": "third_party_tsa", "claim": "too_late",
      "counterparty_account": CP, "receipt_missing": True}, "receipt"),
    ("N6 a binary answer on an order nobody established",
     {"order_known": "none", "clock_source": "counterparty", "claim": "not_too_late",
      "counterparty_account": CP}, "order"),
    ("N7 a clock from another vocabulary",
     {"order_known": "total", "clock_source": "local_time", "claim": "ask"}, "foreign_value"),
    ("N8 an axis left out",
     {"order_known": "total", "claim": "ask"}, ("clock_source_absent", "axis_absent")),
]


def main():
    rows, failures = [], []
    for label, rec, expect in CASES:
        ok, reasons = check(rec)
        if isinstance(expect, bool):
            good, want = (ok == expect), ("pass" if expect else "reject")
        else:
            want = "reject by " + (expect[0] if isinstance(expect, tuple) else expect)
            good = (not ok) and any((expect[0] if isinstance(expect, tuple) else expect) in r
                                    for r in reasons)
        rows.append("%s %-62s expect=%-16s got=%s %s"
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

    receipt = {"gate": "time_order", "cases": len(CASES), "failures": failures,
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
