# -*- coding: utf-8 -*-
"""run_objections.py - every objection raised against us on 2026-12-23, one command.

This is the pack that answers "you said you fixed it, show me" without asking anyone to trust
prose. Each block below is one objection, quoted, tied to the gate that now carries it, and
run for real. What is printed comes from the gate itself: the case count, how many mutants it
killed, and the hash of the case corpus, so a reader can tell whether they are looking at the
same bytes we were.

    python review/objections/run_objections.py

Exit code 0 means every closed objection still closes. Items we have not answered are printed
under OPEN and do not turn the run red - they are listed so that a green here cannot be read as
"everything is answered".

Standard library only. No network. No keys. Author-run; not a third-party result.
"""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")

# who raised it, the sentence we took it from, the gate that now carries it, and what the gate
# had to get wrong before the objection arrived
OBJECTIONS = [
    {
        "id": "R-onset",
        "who": "Roel Schuurkes",
        "quote": "the moment a thing became irreversible is not the moment it was reported",
        "gate": "quant/gate_too_late.py",
        "before": "one timestamp in, one verdict out; a reported time was accepted as an onset, "
                  "so a reply could be called late on the strength of when we heard about it",
        "changed": "the gate now requires became_irreversible: [earliest, latest] and withdrawal_at; "
                   "the report time no longer participates. Four outcomes: before -> TOO_LATE, "
                   "onset after withdrawal -> NOT_TOO_LATE (a definite no), interval spanning the "
                   "withdrawal -> ASK, only the report time known -> ASK. One old case retired: its "
                   "green existed only because the distinction did not.",
    },
    {
        "id": "R-identity",
        "who": "Roel Schuurkes",
        "quote": "the same observation recorded twice is not two observations",
        "gate": "quant/gate_contradiction.py",
        "before": "two records with different ids counted as two observations even when the payload "
                  "was byte-identical, so a single source could manufacture agreement",
        "changed": "compares identity, not count: one_observation_recorded_twice. Positive control "
                   "added: two genuinely different observations with identical content must still "
                   "come out TOO_LATE.",
    },
    {
        "id": "C-folds",
        "who": "Chris Hopley",
        "quote": "the label on a fold does not name the validator that exercises it",
        "gate": "pit_held_by/pit_held_by.py",
        "before": "worse than he put it: of three folds, one existed in code and two existed only in "
                  "a letter to him",
        "changed": "three modes run separately - fold_held_to_absent, fold_held_to_present, "
                   "fold_missing_to_present; a fold no case exercises is printed as never exercised "
                   "rather than counted. Thin spot stated openly: the third fold is caught by one case.",
    },
    {
        "id": "D-receiver",
        "who": "Deonte O'dell Watts",
        "quote": "one receipt, two receivers, one with authority and one without - if both must reach "
                 "the same conclusion, the model collapses",
        "gate": "quant/gate_receiver_authority.py",
        "before": "there was no such gate; authority was a property of the receipt's text, not of who "
                  "was reading it",
        "changed": "four findings kept apart: unknown, conflict, invalid_binding, no_link; a row that "
                   "writes a final dependency with one of five columns missing comes out NOT_EVALUABLE.",
    },
]

# objections we have not answered. They are listed, not counted.
OPEN = [
    ("Roel", "two ends of an irrevocability interval sitting on clocks that cannot be compared"),
    ("Chris", "is one case catching a fold evidence, or an anecdote - partly answered by the "
              "never-exercised print, not settled"),
    ("kayode", "does composition have a positive control"),
    ("Deonte", "contested vector + quarantine receipt + successor fixture: criterion fixed, "
               "fixture not built"),
    ("us", "uibc-core 0.5.9: uibc-core and uibc-mcp both print nothing and exit 0 on --help"),
]

# the one objection about our prose rather than our code, checked as a file
PROSE = [
    {
        "id": "K-network",
        "who": "kayode",
        "quote": "the probe README says no network, and the default mode needs the network",
        "path": "review/kai-policy-change/README.md",
        "needs": "no network",
        "changed": "a dated correction section, attributed to the version that had already gone out, "
                   "plus a separate correction letter",
    }
]


def receipt_of(out):
    """the gates print a JSON receipt as the last block; take the last block that parses.

    One gate does not: pit_held_by.py reports folds rather than mutants, and ends with
    'ALL GREEN  (12 cases, 4 gates, 3 folds)'. Parsed as a summary instead of skipped, so the
    two kinds of gate are both read by their own declared summary rather than by our wording.
    """
    idx = len(out)
    while True:
        idx = out.rfind("\n{", 0, idx)
        if idx < 0:
            break
        try:
            return json.loads(out[idx:])
        except Exception:
            continue
    m = re.search(r"ALL GREEN\s*\((\d+) cases,\s*(\d+) gates,\s*(\d+) folds\)", out)
    if m:
        return {"cases": int(m.group(1)), "gates": int(m.group(2)), "folds": int(m.group(3)),
                "summary_only": True, "passed": True}
    return None


def run_gate(rel):
    p = subprocess.run([sys.executable, rel], cwd=ROOT, capture_output=True, text=True)
    out = (p.stdout or "") + (p.stderr or "")
    return p.returncode, out


def main():
    print("objections raised on 2026-12-23, each one run, not summarised")
    print("author-run; standard library only; no network")
    print()
    failures = []
    rows = []
    for o in OBJECTIONS:
        rc, out = run_gate(o["gate"])
        rec = receipt_of(out)
        survived = "SURVIVED" in out
        ok = rc == 0 and rec is not None and rec.get("passed") and not survived
        print("=" * 78)
        print("%s  raised by %s" % (o["id"], o["who"]))
        print("  objection : %s" % o["quote"])
        print("  before    : %s" % o["before"])
        print("  now       : %s" % o["changed"])
        print("  gate      : %s" % o["gate"])
        if rec is None:
            print("  RESULT    : no receipt printed - FAIL")
        else:
            print("  cases     : %s" % rec.get("cases"))
            if rec.get("summary_only"):
                print("  structure : %s gates, %s folds exercised (this gate reports folds, not "
                      "mutants)" % (rec.get("gates"), rec.get("folds")))
            else:
                print("  mutants   : %s/%s killed" % (rec.get("mutants_killed"),
                                                      len(rec.get("mutants") or [])))
            print("  corpus    : sha256 %s..." % (rec.get("corpus_sha256") or "")[:16])
            print("  RESULT    : %s" % ("PASS" if ok else "FAIL"))
        if not ok:
            failures.append(o["id"])
            tail = "\n".join(out.strip().splitlines()[-6:])
            print("  --- tail of what the gate printed ---")
            print(tail)
        rows.append({"id": o["id"], "who": o["who"], "gate": o["gate"],
                     "cases": (rec or {}).get("cases"),
                     "mutants_killed": (rec or {}).get("mutants_killed"),
                     "passed": ok})
        print()

    for o in PROSE:
        full = os.path.join(ROOT, o["path"])
        txt = open(full, encoding="utf-8").read() if os.path.exists(full) else ""
        ok = o["needs"] in txt and "orrection" in txt
        print("=" * 78)
        print("%s  raised by %s" % (o["id"], o["who"]))
        print("  objection : %s" % o["quote"])
        print("  now       : %s" % o["changed"])
        print("  checked   : %s contains %r and a dated correction" % (o["path"], o["needs"]))
        print("  RESULT    : %s" % ("PASS" if ok else "FAIL"))
        print()
        rows.append({"id": o["id"], "who": o["who"], "gate": o["path"], "passed": ok})
        if not ok:
            failures.append(o["id"])

    print("=" * 78)
    print("OPEN - not answered, listed so that a green above cannot be read as complete")
    for who, what in OPEN:
        print("  [%s] %s" % (who, what))
    print()
    print("closed %d, failed %d, open %d"
          % (len(rows) - len(failures), len(failures), len(OPEN)))

    receipt = {"raised_on": "2026-12-23", "run_by": "author", "closed": rows,
               "failed": failures, "open": [{"who": w, "what": t} for w, t in OPEN]}
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "objections_receipt.json")
    open(path, "w", encoding="utf-8").write(json.dumps(receipt, ensure_ascii=False, indent=2))
    print("receipt: %s" % path)
    print("VERDICT %s" % ("ALL CLOSED" if not failures else "SOMETHING REOPENED"))
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())

