# -*- coding: utf-8 -*-
"""Gate: the red team of the draft, written as records that pass the words and fail the point.

Each case below is a record an implementer could produce while truthfully saying it met the
letter of a clause. The gate's job is to reject them, which means the clause needs one more
sentence — and after the clause gets that sentence, the rejection is what a reader can run.

The eleven literal passes, and the intent each one defeats:

  L1  a constant binding value, so "the answer carries the value" is satisfiable
  L2  the counterparty's clock, where the counterparty is the same operator
  L3  the order established from the acting system's own log
  L4  the releaser classifies its own irreversible act as idempotent
  L5  a SHOULD in the table, quietly not done, with no reason recorded
  L6  everything unknown, forever, so nothing is ever released and nothing is ever wrong
  L7  an "outside" receipt produced by a party under the same control
  L8  four dimensions recorded, and no statement of which policy produced them
  L9  "both parties agreed", acknowledged by a counterparty we operate
  L10 an expiry rule the releaser writes per act
  L11 a mutant that removes nothing, reported as a passing test

None of these is a strawman. L1, L2 and L3 are the three ways an operator who wants to pass
without changing behaviour would satisfy R1 to R3; L5 and L11 are how a test suite is made to
look green while measuring nothing; L6 is the failure mode of our own position, which is why
it appears here rather than in a critic's message.
"""
import hashlib
import json
import sys

TIERS = {"E0", "E1", "E2", "E3", "E4"}
RUNNER_REL = {"self", "same_operator", "unrelated"}
CLOCKS = {"self", "counterparty", "third_party_tsa", "chain_anchor"}
NONCE = {"unpredictable", "constant", "counter"}
ORDER_BASIS = {"counterparty_record", "own_log", "none"}
CLASSIFIED_BY = {"published_policy", "releaser"}
BASIS = {"both_parties_agree", "unilateral_declared", "timeout_implicit", "none"}
CONTROL = {"same_operator", "independent"}


def check(rec, disabled=()):
    bad = []

    def rule(name, cond, reason):
        if cond and name not in disabled:
            bad.append(reason)

    # L1 the binding value must be unpredictable, not merely present
    rule("nonce", rec.get("nonce_kind") in ("constant", "counter"),
         "binding_value_that_could_be_predicted")

    # L2 a clock owned by the acting party is that party's own clock, whatever it is called
    rule("clock_control",
         rec.get("clock_source") == "counterparty"
         and rec.get("counterparty_control") != "independent",
         "counterparty_clock_under_the_same_control")

    # L3 the order may not be established from the log that the restore rewrites
    rule("order_basis", rec.get("order_basis") == "own_log",
         "order_established_from_the_restorable_log")

    # L4 classification of reversibility is not the releaser's to make
    rule("classify", rec.get("classified_by") == "releaser"
         and rec.get("irreversibility") == "idempotent",
         "releaser_classified_its_own_act_as_idempotent")

    # L5 a SHOULD that was not done needs a recorded reason
    rule("justify", rec.get("asked_counterparty") is False
         and rec.get("table_row") == "should" and not rec.get("not_asked_reason"),
         "should_requirement_skipped_without_a_recorded_reason")

    # L6 conformance by paralysis: unknown is a state, not a policy
    rule("liveness", rec.get("unknown_streak", 0) > 3
         and not rec.get("unknown_disclosed"),
         "unknown_used_as_a_permanent_answer_without_disclosure")

    # L7 the outside party must be outside the acting party's control
    rule("tier", rec.get("evidence_tier") in ("E3", "E4")
         and rec.get("runner_relation") != "unrelated",
         "outside_tier_claimed_with_a_related_runner")
    rule("tier_e4", rec.get("evidence_tier") == "E4"
         and rec.get("runner_relation") == "unrelated"
         and not rec.get("runner_receipt"),
         "e4_without_the_runners_own_receipt")

    # L8 four dimensions without a policy are four answers to an unstated question
    rule("policy", not rec.get("policy_id"), "recorded_without_the_policy_that_produced_it")

    # L9 an acknowledgement from a counterparty we operate is not an agreement
    rule("ack", rec.get("closure_basis") == "both_parties_agree"
         and rec.get("ack_control") != "independent",
         "agreement_acknowledged_by_a_counterparty_we_operate")

    # L10 a timeout rule the releaser writes per act is not a rule
    rule("timeout", rec.get("closure_basis") == "timeout_implicit"
         and rec.get("rule_scope") != "published",
         "expiry_rule_written_per_act_by_the_releaser")

    # L11 a mutant that deletes nothing cannot cover anything
    rule("mutant", "mutant_removes" in rec and not rec.get("mutant_removes"),
         "mutant_that_removes_nothing_reported_as_a_test")

    return (not bad), bad


GOOD = {"nonce_kind": "unpredictable", "clock_source": "third_party_tsa",
        "counterparty_control": "independent", "order_basis": "counterparty_record",
        "classified_by": "published_policy", "irreversibility": "irreversible",
        "asked_counterparty": True, "evidence_tier": "E2", "runner_relation": "self",
        "policy_id": "dispatch/v1", "closure_basis": "neither", "ack_control": "independent",
        "rule_scope": "published", "unknown_streak": 0, "mutant_removes": ["nonce"]}


def g(**kw):
    r = dict(GOOD)
    r.update(kw)
    return r


CASES = [
    ("P1 a conforming record", g(), True),
    ("P2 an unrelated runner with its own receipt, E4", g(evidence_tier="E4", runner_relation="unrelated",
     runner_receipt="sha256:cc"), True),
    ("P3 a SHOULD skipped, with the reason recorded", g(asked_counterparty=False, table_row="should",
     not_asked_reason="counterparty unreachable; act is reversible within 24h"), True),
    ("P4 unknown, disclosed, and under the threshold", g(unknown_streak=2, unknown_disclosed=True), True),

    ("L1 a constant binding value", g(nonce_kind="constant"), ("binding_value_that_could_be_predicted", "nonce")),
    ("L2 a counterparty clock we also operate", g(clock_source="counterparty",
     counterparty_control="same_operator"),
     ("counterparty_clock_under_the_same_control", "clock_control")),
    ("L3 the order taken from our own log", g(order_basis="own_log"), ("order_established_from_the_restorable_log", "order_basis")),
    ("L4 the releaser calls its irreversible act idempotent", g(classified_by="releaser",
     irreversibility="idempotent"), ("releaser_classified_its_own_act_as_idempotent", "classify")),
    ("L5 a SHOULD skipped with nothing said", g(asked_counterparty=False, table_row="should"),
     ("should_requirement_skipped_without_a_recorded_reason", "justify")),
    ("L6 unknown forever, never disclosed", g(unknown_streak=40), ("unknown_used_as_a_permanent_answer_without_disclosure", "liveness")),
    ("L7 an E3 receipt from a party we control", g(evidence_tier="E3",
     runner_relation="same_operator"), ("outside_tier_claimed_with_a_related_runner", "tier")),
    ("L8 four dimensions, no policy named", g(policy_id=None), ("recorded_without_the_policy_that_produced_it", "policy")),
    ("L9 agreement acknowledged by our own counterparty", g(closure_basis="both_parties_agree",
     ack_control="same_operator"), ("agreement_acknowledged_by_a_counterparty_we_operate", "ack")),
    ("L10 an expiry rule written per act", g(closure_basis="timeout_implicit",
     rule_scope="per_act"), ("expiry_rule_written_per_act_by_the_releaser", "timeout")),
    ("L11 a mutant that removes nothing", g(mutant_removes=[]), ("mutant_that_removes_nothing_reported_as_a_test", "mutant")),
    ("L12 E4 by an unrelated runner, but no receipt of its own", g(evidence_tier="E4",
     runner_relation="unrelated"), ("e4_without_the_runners_own_receipt", "tier_e4")),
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
        rows.append("%s %-58s expect=%-16s got=%s %s"
                    % ("OK " if good else "BAD", label, want,
                       "pass" if ok else "reject", ",".join(reasons)))
        if not good:
            failures.append(label)

    mutants = []
    for label, rec, expect in CASES:
        if isinstance(expect, bool):
            continue
        key = expect[1]
        ok_disabled, _ = check(rec, disabled=(key,))
        mutants.append({"mutant": "disable:" + key, "killed": bool(ok_disabled),
                        "fails": [label] if ok_disabled else []})

    receipt = {"gate": "literal_compliance", "cases": len(CASES), "failures": failures,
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
