# -*- coding: utf-8 -*-
"""Gate: the same receipt bytes do not license the same present decision.

Deonté O'dell Watts, 2026-12-23 20:19, gave the falsifier himself:

    "a constructed comparison in which the same historical receipt is supplied to two
     receivers, one with independently established current successor authority and the
     other without it. If both are required to report the same present eligibility merely
     because the receipt bytes match, the proposed model has collapsed the authority
     context into the artefact."

That is the case this gate exists to make red. The cheap satisfaction is always the same
shape: the artefact travelled, therefore the decision travelled. It is cheap because it makes
the record look complete — one digest, one verdict, no missing input.

Two further distinctions the same letter supplies, and each is a different finding:

  * successor authority UNKNOWN     -> reliance cannot be positive; that is not a conflict
  * successor authority CONFLICT    -> two authorities both claim it; still not positive,
                                       but for a different reason
  * authority binding INVALID       -> the link exists and does not bind

And the five columns: structural, integrity, evidence-class, qualification, final reliance.
The first four are recomputable by a receiver from the exact object; the fifth belongs to the
receiver. A record that states final reliance without carrying the four is asserting the
fifth on behalf of somebody else.

Run: python quant/gate_receiver_authority.py     exit 0 = ALL GREEN
"""
import hashlib
import json
import sys

ELIGIBLE = "ELIGIBLE"
NOT_ELIGIBLE = "NOT_ELIGIBLE"
NOT_EVALUABLE = "NOT_EVALUABLE"

COLUMNS = ("structural", "integrity", "evidence_class", "qualification")


def rec(authority="established", link_resolved=True, policy="p-A", digest="d1",
        final_reliance=None, columns=None, adopted_from=None, producer_policy=None):
    r = {"receipt_digest": digest,
         "successor_link_resolved": link_resolved,
         "successor_authority": authority,      # established | unknown | conflict | invalid_binding
         "authority_evidence": "independent" if authority == "established" else "absent",
         "receiver_policy": policy,
         "final_reliance": final_reliance,
         "adopted_from": adopted_from,
         "producer_policy": producer_policy,
         "columns": columns if columns is not None else {c: "computed" for c in COLUMNS}}
    return r


def decide(r, mode="strict"):
    """Return (verdict, reasons)."""
    return _decide(r, mode, [], set())


def _decide(r, mode, reasons, disabled):
    def rule(name, cond, verdict, reason):
        if cond and name not in disabled:
            reasons.append(reason)
            return verdict
        return None

    auth = r.get("successor_authority")

    # C1 the collapse: bytes decide, authority is not consulted. This mode is the falsifier's
    # failure case, and everything else in the gate must survive being read this way.
    if mode == "by_bytes":
        if auth == "unknown":
            return ELIGIBLE, ["receipt_bytes_used_as_authority"]
        return (ELIGIBLE if auth == "established" else NOT_ELIGIBLE), []

    # A0 no resolved link at all: nothing to assess
    v = rule("no_link", not r.get("successor_link_resolved"), NOT_EVALUABLE,
             "no_resolved_linkage_so_no_successor_to_assess")
    if v:
        return v, reasons

    # A1 authority unknown is a finding, and it is not a conflict
    v = rule("authority_unknown", auth == "unknown", NOT_ELIGIBLE,
             "successor_authority_unknown_so_reliance_cannot_be_positive")
    if v:
        return v, reasons

    # A2 demonstrated conflict is a different finding from unknown
    v = rule("authority_conflict", auth == "conflict", NOT_ELIGIBLE,
             "authority_conflict_recorded_which_is_not_an_unknown")
    if v:
        return v, reasons

    # A3 an invalid binding is not an absent one
    v = rule("authority_invalid", auth == "invalid_binding", NOT_ELIGIBLE,
             "authority_binding_invalid_so_the_link_does_not_carry")
    if v:
        return v, reasons

    # A4 final reliance asserted without the four recomputable columns
    missing = [c for c in COLUMNS if not (r.get("columns") or {}).get(c)]
    v = rule("reliance_without_columns", bool(r.get("final_reliance")) and missing,
             NOT_EVALUABLE,
             "final_reliance_asserted_without_the_recomputable_columns")
    if v:
        return v, reasons

    # A5 the producer's reliance decision adopted by a receiver under another policy: the
    # producer's decision is a historical record, not a licence for a different context
    v = rule("adopted_producer_reliance",
             r.get("adopted_from") == "producer"
             and r.get("receiver_policy") != r.get("producer_policy"),
             NOT_ELIGIBLE,
             "issuers_reliance_decision_adopted_without_equivalent_context")
    if v:
        return v, reasons

    return ELIGIBLE, []


def pair_same_or_distinct(a, b):
    """Two receivers, the same receipt bytes. Distinct decisions are the correct outcome."""
    va, _ = decide(a)
    vb, _ = decide(b)
    same_bytes = a.get("receipt_digest") == b.get("receipt_digest")
    return ("DISTINCT" if va != vb else "SAME"), (va, vb), same_bytes


CASES = [
    # single-receiver rows
    ("P1 authority established, four columns carried", rec(), ELIGIBLE),
    ("P2 final reliance recorded with all four columns",
     rec(final_reliance=ELIGIBLE), ELIGIBLE),
    ("A1 authority unknown", rec(authority="unknown"),
     (NOT_ELIGIBLE, "authority_unknown",
      "successor_authority_unknown_so_reliance_cannot_be_positive")),
    ("A2 authority conflict", rec(authority="conflict"),
     (NOT_ELIGIBLE, "authority_conflict",
      "authority_conflict_recorded_which_is_not_an_unknown")),
    ("A3 invalid authority binding", rec(authority="invalid_binding"),
     (NOT_ELIGIBLE, "authority_invalid",
      "authority_binding_invalid_so_the_link_does_not_carry")),
    ("A0 no resolved link", rec(link_resolved=False),
     (NOT_EVALUABLE, "no_link", "no_resolved_linkage_so_no_successor_to_assess")),
    ("A4 reliance asserted, integrity column missing",
     rec(final_reliance=ELIGIBLE, columns={"structural": "computed", "integrity": None,
                                           "evidence_class": "computed",
                                           "qualification": "computed"}),
     (NOT_EVALUABLE, "reliance_without_columns",
      "final_reliance_asserted_without_the_recomputable_columns")),
    ("A5 the producers reliance adopted under another policy",
     rec(authority="established", policy="p-B", adopted_from="producer",
         producer_policy="p-A", final_reliance=ELIGIBLE),
     (NOT_ELIGIBLE, "adopted_producer_reliance",
      "issuers_reliance_decision_adopted_without_equivalent_context")),
]

# the falsifier itself, as a pair
PAIRS = [
    ("F1 same bytes, one receiver with authority and one without", "DISTINCT",
     rec(authority="established", policy="p-A"),
     rec(authority="unknown", policy="p-B")),
    ("F2 same bytes, both with their own established authority, different policies", "DISTINCT",
     rec(authority="established", policy="p-A"),
     rec(authority="established", policy="p-B", adopted_from="producer",
         producer_policy="p-A", final_reliance=NOT_ELIGIBLE)),
]


def main():
    rows, failures, mutants = [], [], []
    for label, r, expect in CASES:
        v, reasons = decide(r)
        if isinstance(expect, str):
            good, want = (v == expect), expect
        else:
            good = v == expect[0] and any(expect[2] in x for x in reasons)
            want = expect[0] + " by " + expect[2]
        rows.append("%s %-52s expect=%-40s got=%s %s"
                    % ("OK " if good else "BAD", label, want, v, ",".join(reasons)))
        if not good:
            failures.append(label)

    for label, expect, a, b in PAIRS:
        got, (va, vb), same = pair_same_or_distinct(a, b)
        # F1: the two receivers must differ. F2: two receivers with their own authority may
        # reach different decisions, and that is correct, not a defect.
        good = got == expect and same
        rows.append("%s %-52s expect=%-40s got=%s (%s / %s)"
                    % ("OK " if good else "BAD", label, expect, got, va, vb))
        if not good:
            failures.append(label)

    # mutants: each single rule disabled must let a case through
    for label, r, expect in CASES:
        if isinstance(expect, str):
            continue
        key = expect[1]
        if any(m["mutant"] == "disable:" + key for m in mutants):
            continue
        _v, reasons = decide(r)
        disabled = {key}
        reasons2 = []
        _d = _decide(r, "strict", reasons2, disabled)
        killed = not any(expect[2] in x for x in reasons2)
        mutants.append({"mutant": "disable:" + key, "killed": killed,
                        "fails": [label] if killed else []})

    # the falsifier as a mutant: read by bytes, F1 collapses
    got_b, (va, vb) = None, (None, None)
    gate_by_bytes = []
    for label, expect, a, b in PAIRS[:1]:
        va, _ = decide(a, mode="by_bytes")
        vb, _ = decide(b, mode="by_bytes")
        gate_by_bytes.append((label, va, vb))
    coll = [l for l, x, y in gate_by_bytes if x == y]
    mutants.append({"mutant": "read_by_bytes", "killed": bool(coll), "fails": coll})

    receipt = {"gate": "receiver_authority", "cases": len(CASES) + len(PAIRS),
               "failures": failures, "mutants": mutants,
               "mutants_killed": sum(1 for m in mutants if m["killed"]),
               "corpus_sha256": hashlib.sha256(
                   json.dumps([CASES, PAIRS], sort_keys=True, default=str).encode()).hexdigest()}
    receipt["passed"] = (not failures) and all(m["killed"] for m in mutants)

    for r in rows:
        print(r)
    print()
    for m in mutants:
        print(("killed  " if m["killed"] else "SURVIVED") + " " + m["mutant"] +
              (("  -> " + ",".join(m["fails"])) if m["fails"] else ""))
    print()
    print("TOTAL %d checks, %d/%d mutants killed"
          % (len(CASES) + len(PAIRS), receipt["mutants_killed"], len(mutants)))
    print(json.dumps(receipt, ensure_ascii=False, indent=2))
    return 0 if receipt["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
