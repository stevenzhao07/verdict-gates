# -*- coding: utf-8 -*-
"""validate.py - the four instruments, one verdict.

1. run_all.py             do the gates pass on the drafts as they stand
2. b4_probe.py            do real defects get caught, do legal edits stay green
3. false_alarm_suite.py   twenty legal edits, none of them may fire a gate\n4. b5_probe.py            eight blind defects; documented escapes are listed, not failed

    python quant/validate.py

Exit code is 0 only if the first is green and the other two produce no misses and no
false alarms. Everything is offline: no login, no network, no browser.
"""
import json
import os
import re
import subprocess
import sys
import time

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
PY = sys.executable


def run(script):
    p = subprocess.run([PY, os.path.join(ROOT, "quant", script)],
                       capture_output=True, text=True, timeout=1800)
    return p.returncode, p.stdout + p.stderr


def main():
    t0 = time.perf_counter()
    problems = []

    code, out = run("run_all.py")
    m = re.search(r"VERDICT (.+)", out)
    base = m.group(1).strip() if m else "unknown"
    print("[1/4] gates on the drafts ..... %s" % base)
    if code != 0:
        problems.append("suite red")

    code, out = run("b4_probe.py")
    m = re.search(r"defects: (\d+)/(\d+) detected; legal edits: (\d+)/(\d+) left alone; "
                  r"misaimed: (\d+)", out)
    if m:
        d, dv, l, lv, mis = (int(x) for x in m.groups())
        print("[2/4] defect and legal probe .. %d/%d detected, %d/%d left alone, "
              "%d misaimed" % (d, dv, l, lv, mis))
        if d != dv:
            problems.append("missed defects")
        if l != lv:
            problems.append("false alarm in probe")
    else:
        problems.append("probe output unreadable")

    code, out = run("false_alarm_suite.py")
    m = re.search(r"legal edits: (\d+) valid, (\d+) clean, (\d+) false alarms, "
                  r"(\d+) misaimed", out)
    if m:
        v, clean, fa, mis = (int(x) for x in m.groups())
        print("[3/4] twenty legal edits ...... %d/%d clean, %d false alarms, %d misaimed"
              % (clean, v, fa, mis))
        if fa:
            problems.append("%d false alarms" % fa)
    else:
        problems.append("false-alarm output unreadable")

    code, out = run("b5_probe.py")
    m = re.search(r"first pass: (\d+)/(\d+) detected \((\d+)%\), (\d+) escaped, "
                  r"(\d+) misaimed", out)
    if m:
        d, dv, pct, esc, mis = (int(x) for x in m.groups())
        print("[4/4] blind batch four ........ %d/%d detected, %d escaped (listed in "
              "quant/BLIND_SPOTS.md), %d misaimed" % (d, dv, esc, mis))
        # Escapes are documented, not failures. A misaimed edit is a broken test and
        # a higher escape count than documented means the boundary moved unexplained.
        if mis:
            problems.append("%d misaimed edits in blind batch" % mis)
        known = {"B53", "B56", "B58"}
        escaped = set(re.findall(r"^(B\d+)\s+.*?ESCAPED", out, re.M))
        if escaped - known:
            problems.append("unexplained escapes: %s" % sorted(escaped - known))
    else:
        problems.append("blind batch output unreadable")

    wall = time.perf_counter() - t0
    print("\n%.1f s total" % wall)
    print("VALIDATION " + ("PASS" if not problems else "FAIL: " + ", ".join(problems)))
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
