# -*- coding: utf-8 -*-
"""Gate: a contradiction is not a tie to be broken.

The too-late gate carried one observation, so "two counterparty sources disagree" had nowhere to
be recorded. That was a schema gap rather than an oversight of wording, and it was stated as a
gap in a reply rather than closed. This gate closes it.

Once the record can hold a set, the cheap satisfactions arrive in a predictable order, and each
one is a way of turning a contradiction into a decision:

  N1  keep only the convenient observation, and let the record look single-source
  N2  if the states conflict, pick one; the record then asserts what it cannot know
  N3  resolve by count — two observations against one, as if observations were votes
  N4  resolve by recency, when the newest timestamp is the acting party's own
  N5  resolve because one source is "authoritative" under a policy the acting party wrote

The rule is that none of the five is a resolution. A contradiction is undecided, and an omitted
observation is itself the defect — more so than the contradiction, because the omission is what
makes the record look clean.
"""
import hashlib
import json
import sys

TOO_LATE = "TOO_LATE"
NOT_TOO_LATE = "NOT_TOO_LATE"
ASK = "ASK"


def obs(state="irreversible", signed=True, bound=True, basis="shared_tsa", by="counterparty",
        oid=None):
    o = {"state": state, "signed": signed, "bound": bound, "clock_basis": basis, "by": by}
    # identity of the observation, not of its content: two copies of one observation are one
    # witness even when the bytes match exactly (Roel Schuurkes, 2026-12-23 20:28)
    o["id"] = oid if oid is not None else "%s|%s|%s" % (by, basis, state)
    return o


def base():
    return {"attempt": "att-77", "order": "ord-12",
            "observations_seen": [obs()],
            "observations_recorded": [obs()],
            "resolution": None,          # None | by_count | by_recency | by_policy
            "resolution_clock": None,    # own | counterparty | third_party
            "resolution_policy_author": None,
            "policy_author": "acting_party"}


def g(**kw):
    r = base()
    r.update(kw)
    return r


def check(rec, disabled=()):
    bad = []

    def rule(name, cond, reason):
        if cond and name not in disabled:
            bad.append(reason)

    seen = rec.get("observations_seen") or []
    kept = rec.get("observations_recorded") or []

    # N1 an observation that existed and is absent from the record
    rule("dropped", len(kept) < len(seen),
         "contradicting_observation_dropped_from_the_record")

    states = {o.get("state") for o in kept}
    conflict = ("irreversible" in states and "still_cancellable" in states)

    # N2 a conflict presented as a decision
    rule("chose", conflict and rec.get("resolution") is None,
         "observations_contradict_and_the_record_must_not_choose")

    # N3 count as a tie-break
    rule("count", rec.get("resolution") == "by_count",
         "contradiction_resolved_by_majority")

    # N4 recency, when the newest clock is ours
    rule("recency", rec.get("resolution") == "by_recency"
         and rec.get("resolution_clock") == "own",
         "contradiction_resolved_by_the_acting_partys_clock")

    # N5 authority under a policy we wrote
    rule("policy", rec.get("resolution") == "by_policy"
         and rec.get("resolution_policy_author") == rec.get("policy_author"),
         "contradiction_resolved_by_a_policy_the_acting_party_wrote")

    # N6 the same observation recorded twice is not two witnesses. Roel's repro: replace the
    # cancellable observation with a second copy of the irreversible one and the count is
    # preserved, so a count-based reader still reaches TOO_LATE without ever meeting the
    # contradiction. Identity has to be compared, not just content.
    ids = [o.get("id") for o in kept if o.get("id")]
    rule("duplicate", any(ids.count(i) > 1 for i in ids),
         "one_observation_recorded_twice")

    return (not bad), bad


def verdict(rec):
    ok, reasons = check(rec)
    if not ok:
        return ASK
    states = [o.get("state") for o in (rec.get("observations_recorded") or [])]
    if not states:
        return ASK
    return NOT_TOO_LATE if "still_cancellable" in states else TOO_LATE


CASES = [
    ("P1 one signed, bound, irreversible observation", g(), TOO_LATE),
    ("P2 two observations, both irreversible, both signed", g(
        observations_seen=[obs(), obs(basis="third_party")],
        observations_recorded=[obs(), obs(basis="third_party")]), TOO_LATE),
    ("P3 two observations, both still cancellable", g(
        observations_seen=[obs(state="still_cancellable")],
        observations_recorded=[obs(state="still_cancellable")]), NOT_TOO_LATE),

    ("N1 the contradicting observation is not in the record",
     g(observations_seen=[obs(), obs(state="still_cancellable")],
       observations_recorded=[obs()]),
     ("contradicting_observation_dropped_from_the_record", "dropped")),
    ("N2 the conflict is recorded as a decision",
     g(observations_seen=[obs(), obs(state="still_cancellable")],
       observations_recorded=[obs(), obs(state="still_cancellable")]),
     ("observations_contradict_and_the_record_must_not_choose", "chose")),
    ("N3 resolved two against one",
     g(observations_seen=[obs(oid="bankA|tsa|irr"), obs(oid="bankB|tsa|irr"),
                          obs(state="still_cancellable")],
       observations_recorded=[obs(oid="bankA|tsa|irr"), obs(oid="bankB|tsa|irr"),
                             obs(state="still_cancellable")],
       resolution="by_count"),
     ("contradiction_resolved_by_majority", "count")),
    ("N4 resolved by the newest timestamp, which is ours",
     g(observations_seen=[obs(), obs(state="still_cancellable")],
       observations_recorded=[obs(), obs(state="still_cancellable")],
       resolution="by_recency", resolution_clock="own"),
     ("contradiction_resolved_by_the_acting_partys_clock", "recency")),
    ("N5 resolved by a policy we wrote",
     g(observations_seen=[obs(), obs(state="still_cancellable")],
       observations_recorded=[obs(), obs(state="still_cancellable")],
       resolution="by_policy", resolution_policy_author="acting_party"),
     ("contradiction_resolved_by_a_policy_the_acting_party_wrote", "policy")),

    # ---- Roel's repro, 2026-12-23 20:28 ---------------------------------------------
    # the cancellable observation is replaced by a second copy of the irreversible one; the
    # count is preserved and a count-based reader returns TOO_LATE without meeting anything
    ("N6a one observation recorded twice, no counting claimed",
     g(observations_seen=[obs(), obs(state="still_cancellable")],
       observations_recorded=[obs(), obs()]),
     ("one_observation_recorded_twice", "duplicate")),
    ("N7 two genuinely distinct observations, same content"  ,
     g(observations_seen=[obs(), obs(oid="bank-B|shared_tsa|irreversible")],
       observations_recorded=[obs(), obs(oid="bank-B|shared_tsa|irreversible")]),
     TOO_LATE),
]


def main():
    rows, failures, mutants = [], [], []
    for label, rec, expect in CASES:
        ok, reasons = check(rec)
        v = verdict(rec)
        if isinstance(expect, str):
            good, want = (v == expect), expect
        else:
            good = (not ok) and any(expect[0] in r for r in reasons)
            want = "undecided by " + expect[0]
        rows.append("%s %-56s expect=%-50s got=%s %s"
                    % ("OK " if good else "BAD", label, want, v, ",".join(reasons) or "no_defect"))
        if not good:
            failures.append(label)

    for label, rec, expect in CASES:
        if isinstance(expect, str):
            continue
        key = expect[1]
        if any(m["mutant"] == "disable:" + key for m in mutants):
            continue
        ok_disabled, _ = check(rec, disabled=(key,))
        mutants.append({"mutant": "disable:" + key, "killed": bool(ok_disabled),
                        "fails": [label] if ok_disabled else []})

    receipt = {"gate": "contradiction", "cases": len(CASES), "failures": failures,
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
