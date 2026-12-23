# -*- coding: utf-8 -*-
"""Gate: evidence availability and execution status are two columns, not one.

Deonte Watts asked for one mapping table over SCC-01..15 with, per obligation: the exact control,
the test or artifact, expected and observed result, source revision, and whether the test actually
ran -- and insisted that a control whose prerequisite could not be established stays *unassessed*
rather than being scored as a failed implementation or as a successful negative test.

That request is cheap to satisfy on paper and expensive to satisfy in a table, because every
collapse of two columns into one makes a nicer-looking number:

  E1  "we have no artifact for this" is written as a result (FAIL) instead of as no run
  E2  a prerequisite that was never established still gets a classification
  E3  a row says it ran, but names no artifact, or an artifact whose bytes do not match
  E4  a known-defective expectation is promoted into the assurance set because it passes
  E5  a host limitation is recorded as a defect in the implementation
  E6  our own run is counted as independent reproduction
  E7  the pack claims endorsement, or cites a link that does not resolve
  E8  rows are pinned to different revisions, so "the 15 rows" is not one object

The rule underneath: ABSENT means the format has no field for the obligation. It is not a failure
of the implementation and it is not a pass; it is a hole in our schema, and it has to be visible in
the table as one.
"""
import hashlib
import json
import sys

REAL = "REAL"
SHAPED = "SHAPED"
ABSENT = "ABSENT"
UNASSESSED = "UNASSESSED"

RAN = "RAN"
NOT_RUN = "NOT_RUN"

CLASSES = (REAL, SHAPED, ABSENT, UNASSESSED)
EXEC = (RAN, NOT_RUN, UNASSESSED)


def row(**kw):
    r = {"obligation": "SCC-03", "control": "S6", "artifact": "conformance/manifest.json",
         "expected": "INCONCLUSIVE", "observed": "INCONCLUSIVE",
         "source_revision": "fd6758f6", "execution": RAN, "prereq_established": True,
         "classification": REAL, "quarantined": False, "promoted": False,
         "artifact_hash_ok": True, "output_preserved": True, "independence": "self",
         "reproduction": "E0"}
    r.update(kw)
    return r


def pack(rows=None, **kw):
    p = {"revision": "fd6758f6", "rows": rows if rows is not None else [row()],
         "claims_endorsement": False,
         "links": [{"url": "https://example.invalid/slice", "status": 200}]}
    p.update(kw)
    return p


def check(p, disabled=()):
    bad = []

    def rule(name, cond, reason):
        if cond and name not in disabled:
            bad.append(reason)

    rows = p.get("rows") or []

    for r in rows:
        ex = r.get("execution")

        # E1 availability and execution are separate; missing execution is not a verdict
        rule("sep", ex not in EXEC,
             "evidence_availability_and_execution_status_must_be_recorded_separately")

        # E2 a prerequisite that was never established must stay unassessed.
        # Measuring it anyway is one collapse; calling it ABSENT without saying it is a hole in our
        # own schema is a second, quieter one, because then a gap reads as a finding about them.
        rule("prereq", (r.get("prereq_established") is False)
             and (r.get("classification") in (REAL, SHAPED)),
             "control_whose_prerequisite_was_not_established_must_remain_unassessed")
        rule("gap", (r.get("classification") == ABSENT) and (r.get("schema_gap") is not True),
             "an_absent_control_must_be_declared_a_gap_in_our_schema_not_a_finding")

        # E3 a row that ran must name bytes that match
        rule("bytes", (ex == RAN) and (not r.get("artifact") or r.get("artifact_hash_ok") is not True),
             "a_row_that_ran_must_name_an_artifact_whose_bytes_match")

        # E4 a defective expectation must not be promoted by passing
        rule("quarantine", r.get("quarantined") is True and r.get("promoted") is True,
             "defective_expected_result_must_be_quarantined_from_assurance_promotion")

        # E5 a host limitation is NOT RUN, not an implementation defect
        rule("host", (r.get("host_limited") is True)
             and (ex != NOT_RUN or r.get("output_preserved") is not True
                  or r.get("classification") in (REAL, SHAPED)),
             "host_limitation_is_not_run_or_inconclusive_with_the_original_output_preserved")

        # E6 our own run is not independent reproduction
        # E6 the omitted case is the dangerous one: leaving the column out used to escape the
        # rule, so an undeclared run is now treated as ours rather than as unspecified.
        rule("self", (r.get("reproduction") in ("E3", "E4"))
             and (r.get("independence") != "third_party"),
             "independent_reproduction_cannot_be_claimed_from_a_self_run")
        rule("whodeclared", (r.get("independence") not in ("self", "third_party")),
             "whodeclared_every_row_must_declare_who_ran_it")

        # E8 one table, one revision
        rule("pin", (r.get("source_revision") or "") != (p.get("revision") or ""),
             "every_row_must_be_pinned_to_the_same_source_revision")

        # E9 a third state between "measured" and "unassessed": measured, but the number was not
        # written down. That must name a gap, or the blank reads as a pass.
        rule("unrecorded", (r.get("observed") == "NOT_RECORDED")
             and (r.get("gap_id") not in (p.get("known_gaps") or [])),
             "an_unrecorded_observation_must_be_named_as_a_gap_not_left_blank")

    # E7 the pack itself
    rule("endorse", p.get("claims_endorsement") is True,
         "the_pack_must_not_claim_endorsement_from_the_counterparty")
    for l in p.get("links") or []:
        rule("link", l.get("status") != 200,
             "every_cited_link_must_resolve_anonymously")

    return (not bad), sorted(set(bad))


CASES = [
    # ---- positive: the table we intend to publish
    ("P1 fifteen rows, three of them holes recorded as holes", pack(rows=[
        row(),
        row(obligation="SCC-14", control="S5"),
        row(obligation="SCC-01", control=None, artifact=None, expected=None, observed=None,
            execution=UNASSESSED, prereq_established=False, classification=ABSENT,
            schema_gap=True, artifact_hash_ok=None, output_preserved=False),
    ]), True),
    ("P2 a defective expectation, quarantined and unpromoted", pack(rows=[
        row(obligation="SCC-15", control="oracle/expected.json", quarantined=True, promoted=False),
    ]), True),
    ("P3 a host-limited row, NOT RUN with its output kept", pack(rows=[
        row(obligation="SCC-07", control="S9", host_limited=True, execution=NOT_RUN,
            classification=UNASSESSED, output_preserved=True, artifact_hash_ok=None),
    ]), True),
    ("P4 third-party rerun recorded as E3", pack(rows=[
        row(independence="third_party", reproduction="E3"),
    ]), True),
    ("P5 the number was measured but not written down, named as GAP-1", pack(
        rows=[row(observed="NOT_RECORDED", gap_id="GAP-1")],
        known_gaps=["GAP-1"]), True),

    # ---- the eight cheap satisfactions
    ("E1 availability written as a result", pack(rows=[
        row(execution=None, classification=ABSENT, schema_gap=True, artifact=None,
            artifact_hash_ok=None, prereq_established=True),
    ]), "sep"),
    ("E2 no prerequisite, still measured", pack(rows=[
        row(prereq_established=False, classification=SHAPED, execution=UNASSESSED),
    ]), "prereq"),
    ("E2b absent control called a finding, not a gap", pack(rows=[
        row(obligation="SCC-06", control=None, artifact=None, artifact_hash_ok=None,
            prereq_established=False, execution=UNASSESSED, classification=ABSENT),
    ]), "gap"),
    ("E3 says it ran, names no artifact", pack(rows=[
        row(execution=RAN, artifact=None, artifact_hash_ok=None),
    ]), "bytes"),
    ("E3b says it ran, bytes do not match", pack(rows=[
        row(execution=RAN, artifact_hash_ok=False),
    ]), "bytes"),
    ("E4 defective expectation promoted by passing", pack(rows=[
        row(obligation="SCC-15", quarantined=True, promoted=True),
    ]), "quarantine"),
    ("E5 host limitation recorded as a defect", pack(rows=[
        row(host_limited=True, execution=RAN, classification=SHAPED),
    ]), "host"),
    ("E6 our own run counted as independent", pack(rows=[
        row(independence="self", reproduction="E3"),
    ]), "self"),
    ("E6b independence not declared at all", pack(rows=[
        row(reproduction="E0", independence=None),
    ]), "whodeclared"),
    ("E7 the pack claims endorsement", pack(claims_endorsement=True), "endorse"),
    ("E7b a cited link does not resolve", pack(links=[
        {"url": "https://github.com/stevenzhao07/uibc-core/pull/169", "status": 404},
    ]), "link"),
    ("E8 rows pinned to two revisions", pack(rows=[
        row(), row(obligation="SCC-14", source_revision="507ee324"),
    ]), "pin"),
    ("E9 the blank is left blank", pack(rows=[
        row(observed="NOT_RECORDED", gap_id="GAP-9"),
    ], known_gaps=["GAP-1"]), "unrecorded"),
]


def main():
    rows, failures, mutants = [], [], []
    for label, p, expect in CASES:
        ok, reasons = check(p)
        if isinstance(expect, bool):
            good = (ok == expect)
            want = "clean" if expect else "defect"
        else:
            good = (not ok) and any(expect in r for r in reasons)
            want = "red on " + expect
        rows.append("%s %-56s expect=%-20s %s"
                    % ("OK " if good else "BAD", label, want,
                       ",".join(reasons) or "no_defect"))
        if not good:
            failures.append(label)

    for label, p, expect in CASES:
        if isinstance(expect, bool):
            continue
        if any(m["mutant"] == "disable:" + expect for m in mutants):
            continue
        ok_disabled, _ = check(p, disabled=(expect,))
        mutants.append({"mutant": "disable:" + expect, "killed": bool(ok_disabled),
                        "fails": [label] if ok_disabled else []})

    receipt = {"gate": "evidence_separation", "cases": len(CASES), "failures": failures,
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

