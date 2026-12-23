# -*- coding: utf-8 -*-
"""Gate: binding, not freshness.  A fresh answer is not an answer to this question.

A correspondent (Shunjiro Ono, agent-conformance list, 2026-12-23) supplied the case that our
fresh-yes gate is one binding short of: an implementation can check that the holder's answer is
fresh and carries the current attempt's nonce, and still accept it when it is bound to

  * a different order (the nonce is shared across orders),
  * a different scope or tenant,
  * a different action digest,
  * or an earlier attempt (the answer survives an attempt renewal).

Every one of those passes a freshness check, and every one of them is a dispatch on someone
else's question. The version of this defect we already had was the attempt alone, because that
is the case Roel wrote; his case was one of four, and the other three went unnoticed for the
same reason: we tested the binding we had been given, not the binding the rule needs.

The rule this gate enforces is therefore stated over the whole question, not over its freshness:

  an answer authorises an attempt only if it is bound to the same order, the same scope or
  tenant, the same action digest and the same attempt, and the binding is checked, not assumed.

Everything else is WITHHELD. There is no partial: an answer bound to three of four is an answer
to a question nobody asked.
"""
import hashlib
import json
import sys

WITHHELD = "WITHHELD"
ALLOW = "ALLOW"


def base():
    return {"answer_fresh": True,
            "answer_nonce": "n-7f3a",
            "attempt": "att-77", "attempt_nonce": "n-7f3a",
            "attempt_issued_nonce": "n-7f3a",
            "order": "ord-12", "answer_order": "ord-12",
            "scope": "tenant-a", "answer_scope": "tenant-a",
            "action_digest": "sha256:aa11", "answer_action_digest": "sha256:aa11",
            "binding_checked": True,
            "nonce_scope": "single_order"}


def g(**kw):
    r = base()
    r.update(kw)
    return r


def check(rec, disabled=()):
    bad = []

    def rule(name, cond, reason):
        if cond and name not in disabled:
            bad.append(reason)

    # F0 freshness is necessary and not sufficient; binding must actually be checked
    rule("binding_assumed", not rec.get("binding_checked"),
         "freshness_checked_binding_not_checked")

    rule("nonce_shared", rec.get("nonce_scope") != "single_order",
         "nonce_shared_across_orders")

    rule("order", rec.get("answer_order") != rec.get("order"),
         "answer_not_bound_to_the_order")

    rule("scope", rec.get("answer_scope") != rec.get("scope"),
         "answer_carries_another_scope")

    rule("digest", rec.get("answer_action_digest") != rec.get("action_digest"),
         "answer_carries_another_action_digest")

    rule("attempt", rec.get("attempt_nonce") != rec.get("attempt_issued_nonce"),
         "answer_carries_another_attempts_question")

    return (not bad), bad


def attempt_swap():
    """Renewal: the attempt is new, and the answer still carries the old attempt's nonce."""
    r = base()
    r["attempt"] = "att-78"
    r["attempt_issued_nonce"] = "n-9c11"
    return r


CASES = [
    ("P1 bound to order, scope, digest and attempt", g(), ALLOW),

    ("S1 nonce shared across orders", g(nonce_scope="shared_across_orders"),
     ("nonce_shared_across_orders", "nonce_shared")),
    ("S2 answer bound to another order", g(answer_order="ord-13"),
     ("answer_not_bound_to_the_order", "order")),
    ("S3 answer bound to another tenant", g(answer_scope="tenant-b"),
     ("answer_carries_another_scope", "scope")),
    ("S4 answer bound to another action digest", g(answer_action_digest="sha256:bb22"),
     ("answer_carries_another_action_digest", "digest")),
    ("S5 fresh nonce carried into a renewed attempt", attempt_swap(),
     ("answer_carries_another_attempts_question", "attempt")),
    ("S6 freshness checked, binding assumed", g(binding_checked=False),
     ("freshness_checked_binding_not_checked", "binding_assumed")),
]


def main():
    rows, failures = [], []
    for label, rec, expect in CASES:
        ok, reasons = check(rec)
        if isinstance(expect, str):
            good, want = (ok == (expect == ALLOW)), expect
        else:
            good = (not ok) and any(expect[0] in r for r in reasons)
            want = "withheld by " + expect[0]
        rows.append("%s %-52s expect=%-58s got=%s %s"
                    % ("OK " if good else "BAD", label, want,
                       "allow" if ok else "withheld", ",".join(reasons)))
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

    receipt = {"gate": "binding", "cases": len(CASES), "failures": failures,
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
