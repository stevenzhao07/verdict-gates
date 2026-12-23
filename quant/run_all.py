# -*- coding: utf-8 -*-
"""run_all.py - one command, the whole gate suite, one verdict.

This is the entry point an outsider would run: no arguments, no login, no network.
It executes every gate, prints one line per gate, and exits non-zero if anything is
red. Known gaps are printed but do not make the run red - they are documented
shortfalls of already-posted revisions, not new defects.

    python quant/run_all.py            # summary
    python quant/run_all.py --full     # also print each gate's own output
"""
import io
import json
import os
import re
import subprocess
import sys
import time

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
PY = sys.executable
GATES = [
    ("redteam/section_gate.py", "section"),
    ("redteam/cite_gate.py", "citation"),
    ("pit_held_by/pit_held_by.py", "point-in-time"),
    ("intel/competitor_gate.py", "competitor matrix"),
    ("crosswalk/crosswalk_gate.py", "EAR crosswalk"),
    ("anchoring/anchor_gate.py", "anchor rule"),
    ("policy/field_policy_gate.py", "field policy"),
    ("policy/vocab_gate.py", "closed vocabulary"),
    ("policy/structure_gate.py", "structure"),
    ("policy/norm_gate.py", "normative pins"),
    ("policy/example_gate.py", "examples and titles"),
    ("policy/reference_gate.py", "references"),
    ("quant/gate_two_questions.py", "two questions (R9)"),
    ("quant/gate_fresh_yes.py", "authority before the act"),
    ("quant/gate_vocab_crosswalk.py", "lab four-value crosswalk"),
    ("quant/gate_verdict_axes.py", "verdict axes separate"),
    ("quant/gate_time_order.py", "too-late predicate"),
    ("quant/gate_closure_basis.py", "closure basis and restore witness"),
    ("quant/gate_literal_compliance.py", "literal-compliance red team"),
    ("quant/gate_redteam_round2.py", "machinery red team"),
    ("quant/gate_half_clean.py", "half-clean family"),
    ("quant/gate_r10_selfbite.py", "R10 self-audit"),
    ("quant/gate_too_late.py", "too-late, counterparty state"),
    ("quant/gate_undetectable_restore.py", "undetectable restore"),
    ("quant/gate_redteam_round3.py", "clause red team, round three"),
    ("quant/gate_binding.py", "binding beyond freshness"),
    ("quant/gate_effect_memory.py", "effect memory"),
    ("quant/gate_contradiction.py", "disagreeing observations"),
    ("quant/gate_evidence_separation.py", "availability vs execution"),
    # the only gate here whose correct answers are releases: a safety suite that can only
    # say no has no way to notice that it says no about everything
    ("quant/gate_release_liveness.py", "release liveness, the other direction"),
    # the same bytes do not license the same present decision (Deonte's falsifier)
    ("quant/gate_receiver_authority.py", "receiver authority is not in the artefact"),
]


def counts(out):
    m = re.search(r"^TOTAL (\d+) checks", out, re.M) or re.search(r"^(\d+) checks", out, re.M)
    if m:
        return int(m.group(1))
    m = re.search(r"\((\d+) cases?, (\d+) gates?\)", out)
    if m:
        return int(m.group(1))
    m = re.search(r"\((\d+) attacks?, (\d+) gates?\)", out)
    if m:
        return int(m.group(1))
    return 0


def main():
    full = "--full" in sys.argv
    rows, total, known_total = [], 0, 0
    t0 = time.perf_counter()
    for rel, label in GATES:
        t1 = time.perf_counter()
        p = subprocess.run([PY, os.path.join(ROOT, rel)], capture_output=True, text=True,
                           timeout=600)
        ms = (time.perf_counter() - t1) * 1000.0
        out = p.stdout + p.stderr
        n = counts(out)
        total += n
        known = re.search(r"KNOWN-GAP (\d+)", out)
        k = int(known.group(1)) if known else 0
        known_total += k
        rows.append({"gate": rel, "label": label, "exit": p.returncode,
                     "checks": n, "known_gaps": k, "ms": round(ms, 1)})
        print("%-8s %-34s %3d checks %4d known  %6.1f ms"
              % ("PASS" if p.returncode == 0 else "FAIL", rel, n, k, ms))
        if full or p.returncode != 0:
            print(out.rstrip())
            print("-" * 60)

    wall = (time.perf_counter() - t0) * 1000.0
    red = [r for r in rows if r["exit"] != 0]
    print("\n%d gates, %d assertions, %d documented known gaps, %.0f ms"
          % (len(rows), total, known_total, wall))
    print("VERDICT " + ("ALL GREEN" if not red else "RED: " + ", ".join(
        r["gate"] for r in red)))

    out_path = os.path.join(ROOT, "quant", "run_all_receipt.json")
    with io.open(out_path, "w", encoding="utf-8") as f:
        json.dump({"when": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "gates": rows,
                   "assertions": total, "known_gaps": known_total,
                   "wall_ms": round(wall, 1),
                   "verdict": "ALL GREEN" if not red else "RED",
                   "note": "self-run; no third party involved"}, f, indent=1)
    print("receipt: " + out_path)
    return 1 if red else 0


if __name__ == "__main__":
    sys.exit(main())

