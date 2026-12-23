# -*- coding: utf-8 -*-
"""field_policy_gate.py - our drafts may carry an absence label, and may reference
status and revocation, but must never invent a liveness or revocation field.

F1 NO SELF-DEFINED STATUS FIELD  no <dt> in our five drafts names a status,
                                 revocation, rotation or expiry field
F2 STATUS ONLY AS ABSENCE LABEL  where the word status appears as a field name
                                 ("status": in an example, or <dt>status:</dt>), the
                                 value beside it must be one of the four absence
                                 labels; every other spelling must be the token
                                 status_unavailable or an xref to an external owner
F3 NEGATIVE CONTROLS             an injected "status": "active" and an injected
                                 <dt>revocation_url:</dt> must both turn the gate red
"""
import io
import os
import re
import sys

DRAFTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ietf")
FILES = {
    "verdict": "draft-zhao-agent-verdict-record-01.xml",
    "state": "draft-zhao-scitt-state-comparison-binding-02.xml",
    "time": "draft-zhao-point-in-time-verdicts-01.xml",
    "closure": "draft-zhao-lifecycle-closure-records-01.xml",
    "profile": "draft-zhao-agent-evidence-profile-02.xml",
}
LABELS = ("measured_pass", "measured_fail", "not_measured", "verifier_absent")
DT_PATTERN = re.compile(r"^(status|revoc|rotat|expir|crl|ocsp)", re.I)
RESULTS = []


def q(ok, gate, msg):
    RESULTS.append((gate, ok, msg))
    print(("GREEN " if ok else "RED   ") + gate + "  " + msg)


def load(name):
    with io.open(os.path.join(DRAFTS, name), encoding="utf-8") as f:
        return f.read()


def self_defined(text):
    names = re.findall(r"<dt>([A-Za-z_]+):</dt>", text)
    return [n for n in names if DT_PATTERN.match(n)]


def status_uses(text):
    """Every place status is used as a field name, with the value beside it."""
    out = []
    for m in re.finditer(r'"status"\s*:\s*"([^"]*)"', text):
        out.append(("json", m.group(1)))
    for m in re.finditer(r"<dt>status:</dt>\s*<dd>(.{0,120})", text, re.S):
        out.append(("dl", m.group(1)))
    return out


def stray_status_words(text):
    """status outside the allowed token, outside a field-name use, and outside a
    mention that names it as the absence label."""
    stripped = re.sub(r'"status"\s*:\s*"[^"]*"', "", text)
    stripped = stripped.replace("status_unavailable", "")
    # a mention that is glossed as the absence label is the member name, not a
    # liveness claim
    stripped = re.sub(r"(?i)status\s*\(an absence label\)", "", stripped)
    return re.findall(r"(?i)\bstatus\b", stripped)


def f1():
    for alias, name in FILES.items():
        bad = self_defined(load(name))
        q(not bad, "F1/" + alias,
          "no self-defined status field" if not bad else "defines %s" % bad)


def f2():
    for alias, name in FILES.items():
        t = load(name)
        uses = status_uses(t)
        bad = [v for _, v in uses if v not in LABELS]
        q(not bad, "F2a/" + alias,
          "status used only as an absence label (%d use(s))" % len(uses)
          if not bad else "status used with foreign value %s" % bad[:3])
        stray = stray_status_words(t)
        q(len(stray) == 0, "F2b/" + alias,
          "no free-floating status wording" if not stray
          else "%d stray status mention(s), needs an outward xref" % len(stray))


def f3():
    q(bool([v for _, v in status_uses('"status": "active"') if v not in LABELS]),
      "F3a", "injected liveness value is caught")
    q(bool(self_defined("<dt>revocation_url:</dt>")), "F3b",
      "injected revocation field is caught")


def main():
    f1()
    f2()
    f3()
    bad = [r for r in RESULTS if not r[1]]
    print("\n%d checks, RED %d" % (len(RESULTS), len(bad)))
    print("VERDICT " + ("ALL GREEN" if not bad else "FAILED"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
