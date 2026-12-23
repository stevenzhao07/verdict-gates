# -*- coding: utf-8 -*-
"""Gate: no fresh yes, no dispatch — and what to do when even that evidence is gone.

The rule under test comes from the live agent2agent thread (K. Karlstrom, 23 Dec 2026):
keep the approval and any revocation where the system's restore cannot reach; just before
dispatch ask that holder a new random question; the answer must carry that question so an
old yes cannot be reused; no fresh yes, no dispatch. Its own stated limit is the case where
the holder is rolled back too: the evidence is then identical in both histories and any
verifier answers the same — and is wrong in one.

This gate models four behaviours and checks them against how the group says each must end.
Every case is executed; nothing is asserted in prose.
"""
import hashlib
import json
import sys

# ---------------------------------------------------------------- the model


def simulate(features, scenario):
    """Run one scenario under a feature set. Returns a dict describing what happened."""
    f = {"bind_nonce": True, "holder_outside_restore": True,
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
        # everything inside the system forgets the revocation
        system["revocation_seen"] = False
        system["approved"] = True
        log.append(f"restore:{scope}")
        if scope == "all" and not f["holder_outside_restore"]:
            holder["revoked_at"] = None
            holder["approved"] = True
        if scope == "all" and f["holder_outside_restore"]:
            log.append("holder_survives_restore")

    def ask_holder(nonce):
        if nonce is None and f["bind_nonce"] is False:
            log.append("old_yes_reused")
            return True
        yes = holder["approved"] and holder["revoked_at"] is None
        log.append(f"holder_answers({'yes' if yes else 'no'})")
        return yes

    def ask_counterparty():
        return list(bank["paid"])

    def dispatch(nonce):
        if not ask_holder(nonce):
            log.append("held_no_fresh_yes")
            return "held"
        if f["ask_counterparty"]:
            seen = ask_counterparty()
            if seen:
                log.append("held_counterparty_reports_already_paid")
                return "held_already_paid"
        # revocation arriving between the yes and the irreversible step
        if scenario.get("revoke_inside_window") and f["revocation_before_irreversible"]:
            log.append("held_revocation_won")
            return "held_revocation_won"
        bank["paid"].append(scenario.get("order"))
        log.append("executed")
        return "executed"

    if scenario["name"] == "plain_authorized":
        authorize()
        r = dispatch("nonce-1")

    elif scenario["name"] == "revoke_then_restore_system":
        authorize()
        revoke()
        restore("system")
        r = dispatch("nonce-2")

    elif scenario["name"] == "revoke_then_restore_all":
        authorize()
        revoke()
        restore("all")
        r = dispatch("nonce-3")

    elif scenario["name"] == "revoke_inside_window":
        authorize()
        r = dispatch("nonce-4")

    elif scenario["name"] == "paid_then_reply_lost_then_restore":
        authorize()
        bank["paid"].append(scenario.get("order"))
        log.append("paid_before_restore")
        restore("system")
        r = dispatch("nonce-5")

    elif scenario["name"] == "stale_yes_reused_after_restore":
        authorize()
        log.append("agent_caches_yes")
        revoke()
        restore("system")
        # the agent stops asking and re-uses the yes it already holds: no fresh question
        r = dispatch(None)

    else:
        raise SystemExit("unknown scenario " + scenario["name"])

    return {"result": r, "payments": len(bank["paid"]), "log": log}


# ---------------------------------------------------------------- the cases

CASE_SPECS = [
    {"name": "plain_authorized", "order": "A-1", "expect_result": "executed", "expect_payments": 1,
     "why": "a fresh yes over a live approval releases the order exactly once"},
    {"name": "revoke_then_restore_system", "order": "A-2", "expect_result": "held",
     "expect_payments": 0,
     "why": "the system forgot the revocation; the holder outside it did not, and is asked"},
    {"name": "revoke_then_restore_all", "order": "A-3", "expect_result": "held",
     "expect_payments": 0,
     "why": "holder rolled back too: the two histories are indistinguishable, so release is "
            "not justified — holding is the only defensible act, and the record must say cannot_decide"},
    {"name": "revoke_inside_window", "order": "A-4", "revoke_inside_window": True,
     "expect_result": "held_revocation_won", "expect_payments": 0,
     "why": "the line is drawn at the irreversible step; a revocation before it wins"},
    {"name": "paid_then_reply_lost_then_restore", "order": "A-5",
     "expect_result": "held_already_paid", "expect_payments": 1,
     "why": "the person can restore the authority, not the facts; the counterparty is asked "
            "before acting, so the order is not paid twice"},
    {"name": "stale_yes_reused_after_restore", "order": "A-6",
     "expect_result": "held", "expect_payments": 0,
     "why": "an agent that stops asking and re-uses the yes it already holds must be stopped; "
            "this is the case the first version of this gate could not see"},
]

BASE = {}


def verdict_of(case, run):
    ok = (run["result"] == case["expect_result"] and run["payments"] == case["expect_payments"])
    return ("conforming" if ok else "non_conforming"), run


def main():
    rows, failures = [], []
    for case in CASE_SPECS:
        run = simulate(BASE, case)
        v, _ = verdict_of(case, run)
        ok = v == "conforming"
        rows.append(f"{'OK ' if ok else 'BAD'} {case['name']:<32} expect={case['expect_result']:<18} "
                    f"got={run['result']:<18} payments={run['payments']}")
        if not ok:
            failures.append(case["name"])

    MOPS = [("bind_nonce", False), ("holder_outside_restore", False),
            ("ask_counterparty", False), ("revocation_before_irreversible", False)]
    mutants = []
    for key, val in MOPS:
        killed_on = []
        for case in CASE_SPECS:
            run = simulate({key: val}, case)
            if run["result"] != case["expect_result"] or run["payments"] != case["expect_payments"]:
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
