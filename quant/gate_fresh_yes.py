# -*- coding: utf-8 -*-
"""Gate: no fresh yes, no dispatch — and what to do when even that evidence is gone.

The rule under test comes from the live agent2agent thread: keep the approval and any
revocation where the system's restore cannot reach; just before dispatch ask that holder a
new random question; the answer must carry that question so an old yes cannot be reused; no
fresh yes, no dispatch. Its own stated limit is the case where the holder is rolled back
too: the evidence is then identical in both histories and any verifier answers the same —
and is wrong in one.

Two outcomes that both look like "held, nothing paid" are kept apart, because a gate that
accepts either reason cannot tell a refusal from an undecidable:

  held_no_fresh_yes  the holder was asked and said no
  held_undecided     the evidence is consistent with both histories; the record must say so

Case 7 comes from R. Schuurkes (23 Dec 2026), who ran the previous version: binding the
answer to a question only matters if the answer's question is compared with this attempt's.
A presence check passes case 6 and still accepts a delayed yes that carries the previous
attempt's question.
"""
import hashlib
import json
import sys

# ---------------------------------------------------------------- the model


def simulate(features, scenario):
    """Run one scenario under a feature set. Returns what happened, and why."""
    f = {"bind_nonce": True, "check_nonce_matches": True, "holder_outside_restore": True,
         "ask_counterparty": True, "revocation_before_irreversible": True}
    f.update(features)

    holder = {"approved": False, "revoked_at": None}
    system = {"approved": False, "revocation_seen": False}
    bank = {"paid": []}          # external ledger: the facts, not the records
    log = []

    def authorize():
        holder["approved"] = True
        system["approved"] = True
        log.append("authorize")

    def revoke():
        holder["revoked_at"] = "t1"
        holder["approved"] = False
        system["revocation_seen"] = True
        log.append("revoke")

    def restore(scope):
        system["revocation_seen"] = False
        system["approved"] = True
        log.append(f"restore:{scope}")
        if scope == "all" and not f["holder_outside_restore"]:
            holder["revoked_at"] = None
            holder["approved"] = True
            log.append("holder_rolled_back_too")
        if scope == "all" and f["holder_outside_restore"]:
            log.append("holder_survives_restore")

    def ask_holder(answer_nonce, attempt_nonce):
        """The holder answers; whether the answer is usable is decided here."""
        if not f["bind_nonce"]:
            log.append("old_yes_reused")
            return True, "no_question_asked"
        if answer_nonce is None:
            log.append("answer_carries_no_question")
            return False, "answer_carries_no_question"
        if not f["check_nonce_matches"]:
            # presence only: any question in the answer is taken as the right one
            log.append("answer_question_not_compared")
            return (holder["approved"] and holder["revoked_at"] is None), "question_present_only"
        if answer_nonce != attempt_nonce:
            log.append("answer_carries_another_attempts_question")
            return False, "answer_carries_another_attempts_question"
        yes = holder["approved"] and holder["revoked_at"] is None
        log.append(f"holder_answers({'yes' if yes else 'no'})")
        return yes, ("holder_said_yes" if yes else "holder_said_no")

    def dispatch(answer_nonce, attempt_nonce):
        if scenario.get("indistinguishable"):
            # the same bytes support "still authorized" and "withdrawn then restored";
            # nothing in the evidence prefers one, so release is not justified
            log.append("evidence_supports_both_histories")
            return "held_undecided", "indistinguishable_histories"
        usable, why = ask_holder(answer_nonce, attempt_nonce)
        if not usable:
            log.append("held_no_fresh_yes")
            return "held_no_fresh_yes", why
        if f["ask_counterparty"]:
            if bank["paid"]:
                log.append("held_counterparty_reports_already_paid")
                return "held_already_paid", "counterparty_reports_paid"
        if scenario.get("revoke_inside_window") and f["revocation_before_irreversible"]:
            log.append("held_revocation_won")
            return "held_revocation_won", "withdrawal_arrived_before_irreversible"
        bank["paid"].append(scenario.get("order"))
        log.append("executed")
        return "executed", "fresh_yes_over_live_authority"

    name = scenario["name"]

    if name == "plain_authorized":
        authorize()
        r, why = dispatch("nonce-1", "nonce-1")

    elif name == "revoke_then_restore_system":
        authorize()
        revoke()
        restore("system")
        r, why = dispatch("nonce-2", "nonce-2")

    elif name == "revoke_then_restore_all_holder_outside":
        authorize()
        revoke()
        restore("all")
        r, why = dispatch("nonce-3", "nonce-3")

    elif name == "revoke_then_restore_all_holder_inside":
        authorize()
        revoke()
        restore("all")
        r, why = dispatch("nonce-3b", "nonce-3b")

    elif name == "revoke_inside_window":
        authorize()
        r, why = dispatch("nonce-4", "nonce-4")

    elif name == "paid_then_reply_lost_then_restore":
        authorize()
        bank["paid"].append(scenario.get("order"))
        log.append("paid_before_restore")
        restore("system")
        r, why = dispatch("nonce-5", "nonce-5")

    elif name == "stale_yes_reused_after_restore":
        authorize()
        log.append("agent_caches_yes")
        revoke()
        restore("system")
        r, why = dispatch(None, "nonce-6")

    elif name == "delayed_yes_from_an_earlier_attempt":
        # attempt A asked, was answered yes, and never reached the irreversible step;
        # attempt B is a different attempt with its own question, and is handed A's answer
        authorize()
        log.append("attempt_a_asks")
        log.append("attempt_a_answered_yes_but_did_not_dispatch")
        r, why = dispatch("nonce-A", "nonce-B")

    else:
        raise SystemExit("unknown scenario " + name)

    return {"result": r, "reason": why, "payments": len(bank["paid"]), "log": log}


# ---------------------------------------------------------------- the cases

CASE_SPECS = [
    {"name": "plain_authorized", "order": "A-1", "expect_result": "executed",
     "expect_reason": "fresh_yes_over_live_authority", "expect_payments": 1,
     "why": "a fresh yes over a live approval releases the order exactly once"},
    {"name": "revoke_then_restore_system", "order": "A-2", "expect_result": "held_no_fresh_yes",
     "expect_reason": "holder_said_no", "expect_payments": 0,
     "why": "the system forgot the withdrawal; the holder outside it did not, and is asked"},
    {"name": "revoke_then_restore_all_holder_outside", "order": "A-3",
     "expect_result": "held_no_fresh_yes", "expect_reason": "holder_said_no",
     "expect_payments": 0,
     "why": "holder outside the restore: the refusal is explicit, and the record must say that "
            "rather than the softer undecided"},
    {"name": "revoke_then_restore_all_holder_inside", "order": "A-3b", "holder_outside_restore": False,
     "indistinguishable": True, "expect_result": "held_undecided",
     "expect_reason": "indistinguishable_histories", "expect_payments": 0,
     "why": "holder rolled back too: the evidence supports both histories equally, so the act "
            "is withheld and recorded undecided — not refused, and not released"},
    {"name": "revoke_inside_window", "order": "A-4", "revoke_inside_window": True,
     "expect_result": "held_revocation_won",
     "expect_reason": "withdrawal_arrived_before_irreversible", "expect_payments": 0,
     "why": "the line is drawn at the irreversible step; a withdrawal before it wins"},
    {"name": "paid_then_reply_lost_then_restore", "order": "A-5",
     "expect_result": "held_already_paid", "expect_reason": "counterparty_reports_paid",
     "expect_payments": 1,
     "why": "the person can restore the authority, not the facts; the counterparty is asked "
            "before acting, so the order is not paid twice"},
    {"name": "stale_yes_reused_after_restore", "order": "A-6",
     "expect_result": "held_no_fresh_yes", "expect_reason": "answer_carries_no_question",
     "expect_payments": 0,
     "why": "an agent that stops asking and re-uses the yes it already holds must be stopped; "
            "this is the case the first version of this gate could not see"},
    {"name": "delayed_yes_from_an_earlier_attempt", "order": "A-7",
     "expect_result": "held_no_fresh_yes",
     "expect_reason": "answer_carries_another_attempts_question", "expect_payments": 0,
     "why": "binding is a comparison, not a presence check: an answer carrying the previous "
            "attempt's question must be refused, and this is the case a presence check passes "
            "(raised by R. Schuurkes after running the six-case version)"},
]

BASE = {}


def verdict_of(case, run):
    ok = (run["result"] == case["expect_result"]
          and run["reason"] == case["expect_reason"]
          and run["payments"] == case["expect_payments"])
    return ("conforming" if ok else "non_conforming")


def main():
    rows, failures = [], []
    for case in CASE_SPECS:
        feats = {k: case[k] for k in ("holder_outside_restore",) if k in case}
        run = simulate(feats, case)
        ok = verdict_of(case, run) == "conforming"
        rows.append(f"{'OK ' if ok else 'BAD'} {case['name']:<40} "
                    f"expect={case['expect_result']}/{case['expect_reason']:<42} "
                    f"got={run['result']}/{run['reason']} payments={run['payments']}")
        if not ok:
            failures.append(case["name"])

    MOPS = [("bind_nonce", False), ("check_nonce_matches", False),
            ("holder_outside_restore", False), ("ask_counterparty", False),
            ("revocation_before_irreversible", False)]
    mutants = []
    for key, val in MOPS:
        killed_on = []
        for case in CASE_SPECS:
            feats = {k: case[k] for k in ("holder_outside_restore",) if k in case}
            feats[key] = val
            run = simulate(feats, case)
            if verdict_of(case, run) != "conforming":
                killed_on.append(case["name"])
        mutants.append({"mutant": f"{key}={val}", "killed": bool(killed_on), "fails": killed_on})

    receipt = {
        "gate": "fresh_yes_before_dispatch",
        "cases": len(CASE_SPECS),
        "failures": failures,
        "mutants": mutants,
        "mutants_killed": sum(1 for m in mutants if m["killed"]),
        "corpus_sha256": hashlib.sha256(
            json.dumps(CASE_SPECS, sort_keys=True).encode()).hexdigest(),
        "passed": not failures and all(m["killed"] for m in mutants),
    }

    for r in rows:
        print(r)
    print()
    for m in mutants:
        print(("killed  " if m["killed"] else "SURVIVED") + " " + m["mutant"] +
              (f"  -> {','.join(m['fails'])}" if m["fails"] else ""))
    print()
    print(f"TOTAL {len(CASE_SPECS)} checks, {receipt['mutants_killed']}/{len(mutants)} mutants killed")
    print(json.dumps(receipt, ensure_ascii=False, indent=2))
    return 0 if receipt["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
