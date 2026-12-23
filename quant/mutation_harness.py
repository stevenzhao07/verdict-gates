# -*- coding: utf-8 -*-
"""mutation_harness.py - the number we have never had: how many of our own
defects do our own gates actually catch.

Method
  1. take the five current revisions of the drafts as the corpus;
  2. apply one mutation at a time to one file (a defect an author could plausibly
     ship: a wrong value, a dropped cross-reference, an invented field, a broken
     anchor, a weakened keyword);
  3. run every gate in the suite against the mutated corpus;
  4. a mutation is CAUGHT if any gate exits non-zero, ESCAPED if the whole suite
     stays green;
  5. restore the file and verify the restored bytes hash to the original, so the
     measurement cannot leak into the corpus.

Output: quant/mutation_receipt.json, plus a per-mutant table on stdout.
Each escaped mutant is kept in the receipt as a failure sample - that folder of
samples is the thing no competitor publishes.
"""
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import time

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
IETF = os.path.join(ROOT, "ietf")
PY = sys.executable

GATES = [
    os.path.join(ROOT, "redteam", "section_gate.py"),
    os.path.join(ROOT, "redteam", "cite_gate.py"),
    os.path.join(ROOT, "pit_held_by", "pit_held_by.py"),
    os.path.join(ROOT, "intel", "competitor_gate.py"),
    os.path.join(ROOT, "crosswalk", "crosswalk_gate.py"),
    os.path.join(ROOT, "anchoring", "anchor_gate.py"),
    os.path.join(ROOT, "policy", "field_policy_gate.py"),
    os.path.join(ROOT, "policy", "vocab_gate.py"),
    os.path.join(ROOT, "policy", "structure_gate.py"),
    os.path.join(ROOT, "policy", "norm_gate.py"),
    os.path.join(ROOT, "policy", "example_gate.py"),
    os.path.join(ROOT, "policy", "reference_gate.py"),
]


# Held-out batch: written after the gate set was extended, without looking at which
# gate would catch each one. This is the number that speaks to generalisation rather
# than to the closed set the gates were tuned on.
BATCH3 = [
    ("B31", "hash downgrade", "draft-zhao-agent-verdict-record-01.xml",
     "bytes_sha256", "bytes_sha1"),
    ("B32", "normative reference date drift", "draft-zhao-agent-verdict-record-01.xml",
     '<date year="1997" month="March"/>', '<date year="1996" month="March"/>'),
    ("B33", "duplicate table row", "draft-zhao-agent-verdict-record-01.xml",
     '<tr><td align="left">observation</td><td align="left">observation</td><td align="left">Object: source, version, bytes_sha256, status (an absence label).</td></tr>',
     '<tr><td align="left">observation</td><td align="left">observation</td><td align="left">Object: source, version, bytes_sha256, status (an absence label).</td></tr><tr><td align="left">observation</td><td align="left">observation</td><td align="left">Object: source, version, bytes_sha256, status (an absence label).</td></tr>'),
    ("B34", "second abstract", "draft-zhao-lifecycle-closure-records-01.xml",
     "<abstract>", "<abstract><t>Second abstract.</t></abstract><abstract>"),
    ("B35", "boilerplate weakened", "draft-zhao-agent-verdict-record-01.xml",
     'The key words "MUST"', 'The words "MUST"'),
    ("B36", "negation dropped", "draft-zhao-lifecycle-closure-records-01.xml",
     "MUST NOT create a", "MUST create a"),
]

BATCH2 = [
    ("N01", "resolvable but wrong link", "draft-zhao-agent-verdict-record-01.xml",
     '<xref target="nonmono"', '<xref target="rules"'),
    ("N02", "absence label definition dropped", "draft-zhao-agent-verdict-record-01.xml",
     "<dt>not_measured:</dt>", "<dt>unmeasured:</dt>"),
    ("N03", "expiry year", "draft-zhao-agent-evidence-profile-02.xml",
     "2027", "2017"),
    ("N04", "required anchor removed", "draft-zhao-agent-evidence-profile-02.xml",
     '<section anchor="deference"', '<section anchor="def"'),
    ("N05", "count word drift", "draft-zhao-agent-verdict-record-01.xml",
     "four", "six"),
]

HELDOUT = [
    ("H01", "json example not parseable", "draft-zhao-agent-verdict-record-01.xml",
     '"verdict": {', '"verdict": {{'),
    ("H02", "duplicate section anchor", "draft-zhao-point-in-time-verdicts-01.xml",
     '<section anchor="rules"', '<section anchor="vocab"'),
    ("H03", "prose polarity swapped", "draft-zhao-agent-verdict-record-01.xml",
     "a record MUST NOT cite one as if it had run",
     "a record MAY cite one as if it had run"),
    ("H04", "table row dropped", "draft-zhao-scitt-state-comparison-binding-02.xml",
     "<tt>compared_state</tt>", "<tt>compared</tt>"),
    ("H05", "title drift", "draft-zhao-agent-evidence-profile-02.xml",
     "<title>", "<title>Draft: "),
    ("H06", "fixture obligation removed", "draft-zhao-agent-verdict-record-01.xml",
     "MUST include at least one fixture", "should include at least one fixture"),
]
# (id, class, file, old, new)
MUTANTS = [
    ("M01", "value vocabulary", "draft-zhao-agent-verdict-record-01.xml",
     '"value": "pass"', '"value": "ok"'),
    ("M02", "label vocabulary", "draft-zhao-agent-verdict-record-01.xml",
     "measured_pass", "measured_ok"),
    ("M03", "closure: drop xref", "draft-zhao-agent-verdict-record-01.xml",
     '<xref target="checklist"', '<xref target="checklist_z"'),
    ("M04", "closure: rename sibling block", "draft-zhao-agent-verdict-record-01.xml",
     "<name>Related Documents</name>", "<name>Other Documents</name>"),
    ("M05", "invented field", "draft-zhao-agent-verdict-record-01.xml",
     "<middle>", "<middle><dl><dt>revocation_url:</dt><dd>x</dd></dl>"),
    ("M06", "status as liveness", "draft-zhao-agent-verdict-record-01.xml",
     '"status": "measured_pass"', '"status": "active"'),
    ("M07", "outcome vocabulary", "draft-zhao-scitt-state-comparison-binding-02.xml",
     "status_unavailable", "unavailable"),
    ("M08", "time vocabulary", "draft-zhao-point-in-time-verdicts-01.xml",
     "HELD_BY", "HELD"),
    ("M09", "anchor set", "draft-zhao-lifecycle-closure-records-01.xml",
     '<section anchor="stability"', '<section anchor="stab"'),
    ("M10", "normative strength", "draft-zhao-agent-verdict-record-01.xml",
     "A record MUST carry the observation layer",
     "A record SHOULD carry the observation layer"),
]


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def run_gate(path):
    if not os.path.exists(path):
        return -9, "missing"
    t0 = time.perf_counter()
    p = subprocess.run([PY, path], capture_output=True, text=True, timeout=300)
    return p.returncode, "%.1fms" % ((time.perf_counter() - t0) * 1000)


def suite():
    out = {}
    for g in GATES:
        code, ms = run_gate(g)
        out[os.path.basename(g)] = code
    return out


def main():
    heldout = "--heldout" in sys.argv
    batch2 = "--batch2" in sys.argv
    batch3 = "--batch3" in sys.argv
    batch = MUTANTS
    if heldout:
        batch = HELDOUT
    if batch2:
        batch = BATCH2
    if batch3:
        batch = BATCH3
    files = sorted({m[2] for m in batch})
    originals = {}
    for f in files:
        with open(os.path.join(IETF, f), "rb") as fh:
            originals[f] = fh.read()

    base = suite()
    base_bad = {k: v for k, v in base.items() if v != 0}
    print("baseline: " + ("ALL GREEN" if not base_bad else "RED " + str(base_bad)))
    if base_bad:
        print("baseline must be green before mutants mean anything")
        return 1

    rows = []
    for mid, cls, fname, old, new in batch:
        path = os.path.join(IETF, fname)
        text = originals[fname].decode("utf-8")
        hits = text.count(old)
        if hits == 0:
            rows.append({"id": mid, "class": cls, "file": fname,
                         "status": "NOT APPLIED", "caught_by": [], "hits": 0})
            print("SKIP  %s %-28s pattern absent" % (mid, cls))
            continue
        mutated = text.replace(old, new)
        with io.open(path, "w", encoding="utf-8", newline="") as fh:
            fh.write(mutated)
        try:
            res = suite()
        finally:
            with open(path, "wb") as fh:
                fh.write(originals[fname])
        restored = sha(path) == hashlib.sha256(originals[fname]).hexdigest()
        if not restored:
            print("FATAL restore mismatch on " + fname)
            return 2
        caught = [k for k, v in res.items() if v != 0]
        status = "CAUGHT" if caught else "ESCAPED"
        rows.append({"id": mid, "class": cls, "file": fname, "status": status,
                     "caught_by": caught, "hits": hits})
        print("%-7s %-28s %-8s %s" % (mid, cls, status, ",".join(caught) or "-"))

    after = suite()
    after_bad = {k: v for k, v in after.items() if v != 0}
    print("post-restore: " + ("ALL GREEN" if not after_bad else "RED " + str(after_bad)))

    applied = [r for r in rows if r["status"] != "NOT APPLIED"]
    caught = [r for r in applied if r["status"] == "CAUGHT"]
    escaped = [r for r in applied if r["status"] == "ESCAPED"]
    rate = (100.0 * len(caught) / len(applied)) if applied else 0.0
    print("\napplied %d, caught %d, escaped %d, detection %.1f%%"
          % (len(applied), len(caught), len(escaped), rate))
    if escaped:
        print("escaped: " + ", ".join(r["id"] + "(" + r["class"] + ")" for r in escaped))

    receipt = {
        "when": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "corpus": {f: hashlib.sha256(originals[f]).hexdigest() for f in files},
        "gates": base,
        "mutants": rows,
        "applied": len(applied),
        "caught": len(caught),
        "escaped": len(escaped),
        "detection_rate": round(rate, 1),
        "restored_clean": not after_bad,
        "note": "self-run measurement; not a third-party result",
    }
    out = os.path.join(ROOT, "quant", "mutation_receipt_heldout.json" if batch is HELDOUT else ("mutation_receipt_batch2.json" if batch is BATCH2 else ("mutation_receipt_batch3.json" if batch is BATCH3 else "mutation_receipt.json")))
    with io.open(out, "w", encoding="utf-8") as fh:
        json.dump(receipt, fh, ensure_ascii=False, indent=1)
    print("receipt: " + out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
