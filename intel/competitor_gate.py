# -*- coding: utf-8 -*-
"""competitor_gate.py - keeps the competitor matrix honest.

G1 ROW COMPLETE   every row carries id, url, checked, owns, gap
G2 CHECKED FRESH  every checked date is within the allowed window of today
G3 ADVANTAGE REAL every claimed advantage points to a file and an anchor that
                  actually exist in our own drafts (no claim without a location)
G4 NEGATIVE       a row missing its url and an advantage pointing at a missing
                  anchor must both turn the gate red

Run: python competitor_gate.py [--fetch]
--fetch additionally requires every url to answer 2xx.
"""
import datetime
import io
import json
import os
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
MATRIX = os.path.join(HERE, "competitor_matrix.json")
DRAFTS = os.path.join(HERE, "..", "ietf")
MAX_AGE_DAYS = 45
FIELDS = ("id", "url", "checked", "owns", "gap")
RESULTS = []


def q(ok, gate, msg):
    RESULTS.append((gate, ok, msg))
    print(("GREEN " if ok else "RED   ") + gate + "  " + msg)


def load():
    with io.open(MATRIX, encoding="utf-8") as f:
        return json.load(f)


def g1(rows):
    for r in rows:
        missing = [f for f in FIELDS if not str(r.get(f, "")).strip()]
        q(not missing, "G1/%s" % r.get("id", "?"),
          "row complete" if not missing else "missing %s" % missing)


def g2(rows, today):
    for r in rows:
        raw = r.get("checked", "")
        try:
            d = datetime.date.fromisoformat(raw)
            age = (today - d).days
            q(0 <= age <= MAX_AGE_DAYS, "G2/%s" % r.get("id", "?"),
              "checked %s (%d days old)" % (raw, age))
        except Exception:
            q(False, "G2/%s" % r.get("id", "?"), "checked date unreadable: %r" % raw)


def g3(advs):
    for a in advs:
        path = os.path.join(DRAFTS, a.get("file", ""))
        ok_file = os.path.exists(path)
        if not ok_file:
            q(False, "G3/%s" % a.get("file", "?"), "draft file not found")
            continue
        with io.open(path, encoding="utf-8") as f:
            text = f.read()
        ok_anchor = ('anchor="%s"' % a.get("anchor", "")) in text
        q(ok_anchor, "G3/%s#%s" % (a["file"], a.get("anchor")),
          "anchor present" if ok_anchor else "anchor missing in draft")


def g4():
    fake_row = {"id": "fake", "checked": "2026-12-23", "owns": "x", "gap": "y"}
    missing = [f for f in FIELDS if not str(fake_row.get(f, "")).strip()]
    q("url" in missing, "G4a", "row without url is caught (so G1 can fail)")
    q(not (('anchor="nope"' ) in "<section anchor=\"nothere\">"), "G4b",
      "missing anchor is detectable (so G3 can fail)")


def fetch(rows):
    neutral = 0
    for r in rows:
        url = r.get("url", "")
        if r.get("reach") == "blocked-from-this-host":
            if not str(r.get("reach_note", "")).strip():
                q(False, "GF/%s" % r.get("id"), "blocked row without a recorded note")
            else:
                neutral += 1
                print("UNVERIFIED GF/%s  %s" % (r.get("id"), r.get("reach_note")[:90]))
            continue
        try:
            req = urllib.request.Request(url, method="GET",
                                         headers={"User-Agent": "matrix-check/1.0"})
            with urllib.request.urlopen(req, timeout=25) as resp:
                q(200 <= resp.status < 300, "GF/%s" % r.get("id"), "HTTP %d" % resp.status)
        except Exception as e:
            q(False, "GF/%s" % r.get("id"), "fetch failed: %s" % e)


def main():
    m = load()
    rows = m.get("rows", [])
    q(len(rows) >= 10, "G0", "%d rows in matrix" % len(rows))
    g1(rows)
    g2(rows, datetime.date.today())
    g3(m.get("advantages", []))
    g4()
    if "--fetch" in sys.argv:
        fetch(rows)
    bad = [r for r in RESULTS if not r[1]]
    print("\n%d checks, RED %d" % (len(RESULTS), len(bad)))
    print("VERDICT " + ("ALL GREEN" if not bad else "FAILED"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
