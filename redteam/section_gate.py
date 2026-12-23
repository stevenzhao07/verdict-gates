#!/usr/bin/env python3
"""section_gate.py - red team of the consolidated section, turned into gates.

Each gate below encodes one way a verifier could satisfy the section's wording
while violating its intent. The gate must return RED on the gamed fixture and
PASS on the conforming one. A "loophole verifier" that passes everything is used
as the negative control: if it is not caught on every gamed fixture, the gate is
measuring itself.

Run: python section_gate.py      exit 0 = ALL GREEN
"""
import sys

FORBID_ASSERT = {"authorized_by", "executed_by", "verified_by", "approved_by",
                 "attested_executed", "closure_verified"}


def g1_single_reference_kind(r):
    """A2: one reference kind per response record. Both F- and D- = ambiguous meaning."""
    kinds = {p[0] for p in r.get("refs", []) if p[:2] in ("F-", "D-")}
    return "RED:dual_reference_kind" if len(kinds) > 1 else "PASS"


def g2_no_assertion_fields(r):
    """A3: provenance-only. A response record may not assert authorization/execution/verification."""
    hit = FORBID_ASSERT & set(r.get("fields", []))
    return f"RED:assertion_field:{sorted(hit)}" if hit else "PASS"


def g3_change_witness(r):
    """A1: a mint needs a witnessed difference, not an assertion that something changed."""
    w = r.get("witness", {})
    if not r.get("minted", True):
        return "PASS"
    if "asserted" in w:
        return "RED:change_asserted_not_witnessed"
    if not (w.get("finding_diff") or w.get("policy_diff")):
        return "RED:no_witness"
    return "PASS"


def g4_byte_level_stability(pair):
    """A7: stability is byte-level on (verdict, reason), never on verdict alone."""
    a, b = pair
    if a["verdict"] == b["verdict"] and a["reason"] != b["reason"]:
        return "RED:reason_drift_under_equal_verdict"
    return "PASS"


def g5_unrelated_party(receipt):
    """A4: unrelated = the receipt still verifies when all operator-held keys are removed."""
    return "RED:receipt_needs_operator_key" if receipt.get("needs_operator_key") else "PASS"


def g6_action_not_derived(b):
    """A5: an action record that cites the state observation as its basis is a rationalization."""
    return "RED:action_derived_from_observation" if b.get("cites_observation") else "PASS"


def g7_instrument_separation(ctx):
    """A6: the technical verifier may not sit inside the governance layer's trust set."""
    overlap = set(ctx.get("governance_trust", [])) & set(ctx.get("technical_verifiers", []))
    return f"RED:shared_instrument:{sorted(overlap)}" if overlap else "PASS"


def strict(rules_and_fixtures):
    return [fn(fx) for fn, fx in rules_and_fixtures]


def loophole(_):
    """Passes everything - the verifier the red team is written against."""
    return "PASS"


BASE_R = dict(id="R-1", minted=True, refs=["F-H1-t06"], fields=["ref", "at"],
              witness={"finding_diff": "F-H1-t05->t06"})

GATES = [
    ("G1 single reference kind", g1_single_reference_kind,
     BASE_R, dict(BASE_R, id="R-x", refs=["F-H1-t06", "D-H1-t06-P9"])),
    ("G2 no assertion fields", g2_no_assertion_fields,
     BASE_R, dict(BASE_R, id="R-x", fields=["ref", "executed_by"])),
    ("G3 change witness", g3_change_witness,
     BASE_R, dict(BASE_R, id="R-x", witness={"asserted": True, "note": "operationally significant"})),
    ("G4 byte-level stability", g4_byte_level_stability,
     ({"verdict": "NOT_EVALUABLE", "reason": "join_version_mismatch"},
      {"verdict": "NOT_EVALUABLE", "reason": "join_version_mismatch"}),
     ({"verdict": "NOT_EVALUABLE", "reason": "join_version_mismatch"},
      {"verdict": "NOT_EVALUABLE", "reason": "offset_not_eligible_after_arrival"})),
    ("G5 unrelated party", g5_unrelated_party,
     {"party": "foreign-notary", "needs_operator_key": False},
     {"party": "operator-affiliate-hsm", "needs_operator_key": True}),
    ("G6 action not derived", g6_action_not_derived,
     {"who": "ops-2", "when": "t08", "cites_observation": False},
     {"who": "ops-2", "when": "t08", "cites_observation": True}),
    ("G7 instrument separation", g7_instrument_separation,
     {"governance_trust": ["gov-hsm"], "technical_verifiers": ["tsa-independent"]},
     {"governance_trust": ["gov-hsm", "same-tool"], "technical_verifiers": ["same-tool"]}),
]


def main():
    red = 0
    print("RED TEAM: each gate must PASS the conforming fixture and RED the gamed one")
    for name, fn, good, gamed in GATES:
        v_good, v_gamed = fn(good), fn(gamed)
        ok = v_good == "PASS" and v_gamed.startswith("RED")
        red += 0 if ok else 1
        print(f"  {'PASS' if ok else 'FAIL'}  {name:<28} conforming={v_good:<10} gamed={v_gamed}")

    print("NEGATIVE CONTROL: a pass-everything verifier must be caught on all gamed fixtures")
    not_caught = [name for name, fn, _g, gamed in GATES if loophole(gamed) == fn(gamed)]
    if not_caught:
        red += 1
        print(f"  FAIL  loophole verifier indistinguishable on: {not_caught}")
    else:
        print(f"  PASS  loophole verifier caught on all {len(GATES)} gated fixtures")

    print(f"\n{'ALL GREEN' if red == 0 else str(red) + ' RED'}  ({len(GATES)} attacks, 7 gates)")
    return 0 if red == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
