# -*- coding: utf-8 -*-
"""latency.py - how long one full pass of the gate suite takes.

n is small (15 passes per gate) so p99 is reported together with the maximum rather
than dressed up as a tail estimate. What the numbers are good for: knowing whether a
pre-submission run is a coffee break or a keystroke, and having a baseline to catch a
gate that suddenly gets an order of magnitude slower.
"""
import io
import json
import os
import statistics
import subprocess
import sys
import time

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
PY = sys.executable
GATES = [
    "redteam/section_gate.py", "redteam/cite_gate.py", "pit_held_by/pit_held_by.py",
    "intel/competitor_gate.py", "crosswalk/crosswalk_gate.py",
    "anchoring/anchor_gate.py", "policy/field_policy_gate.py",
    "policy/vocab_gate.py", "policy/structure_gate.py", "policy/norm_gate.py",
    "policy/example_gate.py", "policy/reference_gate.py",
]
N = 15
rows = []


def one(rel):
    t0 = time.perf_counter()
    p = subprocess.run([PY, os.path.join(ROOT, rel)], capture_output=True, timeout=300)
    return (time.perf_counter() - t0) * 1000.0, p.returncode


def main():
    for rel in GATES:
        times, codes = [], set()
        for _ in range(N):
            ms, code = one(rel)
            times.append(ms)
            codes.add(code)
        rows.append({
            "gate": rel,
            "exit": sorted(codes),
            "p50_ms": round(statistics.median(times), 1),
            "p90_ms": round(sorted(times)[int(0.9 * N) - 1], 1),
            "max_ms": round(max(times), 1),
        })
        print("%-34s exit=%-6s p50=%6.1f  p90=%6.1f  max=%6.1f ms"
              % (rel, sorted(codes), rows[-1]["p50_ms"], rows[-1]["p90_ms"],
                 rows[-1]["max_ms"]))

    total = round(sum(r["p50_ms"] for r in rows), 1)
    print("\nsuite p50 total: %.1f ms over %d gates, n=%d per gate" % (total, len(rows), N))
    out = os.path.join(ROOT, "quant", "latency_receipt.json")
    with io.open(out, "w", encoding="utf-8") as f:
        json.dump({"when": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "n_per_gate": N,
                   "gates": rows, "suite_p50_total_ms": total,
                   "note": "self-run, single machine, warm cache"}, f, indent=1)
    print("receipt: " + out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
