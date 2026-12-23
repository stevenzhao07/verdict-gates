# -*- coding: utf-8 -*-
"""reference_gate.py - a normative reference carries facts about a published RFC,
and those facts do not move.

R1 REFERENCE DATES      for every pinned RFC that a draft cites, the <date> inside its
                        <reference> block carries the year and month the RFC was
                        published
R2 BOILERPLATE PRESENT  the RFC 2119 / 8174 requirement sentence is there, verbatim
                        after whitespace folding, in every draft that cites RFC 2119
R3 NEGATIVE CONTROLS    a drifted year and a removed sentence must each turn this
                        gate red
"""
import io
import os
import re
import sys

DRAFTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ietf")
FILES = [
    "draft-zhao-agent-verdict-record-01.xml",
    "draft-zhao-scitt-state-comparison-binding-02.xml",
    "draft-zhao-point-in-time-verdicts-01.xml",
    "draft-zhao-lifecycle-closure-records-01.xml",
    "draft-zhao-agent-evidence-profile-02.xml",
]
RFC_DATES = {
    "RFC2119": ("1997", "March"),
    "RFC8174": ("2017", "May"),
    "RFC8259": ("2017", "December"),
    "RFC8785": ("2020", "June"),
}
BOILERPLATE = ('The key words "MUST", "MUST NOT", "REQUIRED", "SHALL", "SHALL NOT", '
               '"SHOULD", "SHOULD NOT", "RECOMMENDED", "NOT RECOMMENDED", "MAY", '
               'and "OPTIONAL"')
RESULTS = []


def q(ok, gate, msg):
    RESULTS.append((gate, ok, msg))
    print(("GREEN " if ok else "RED   ") + gate + "  " + msg)


def load(name):
    with io.open(os.path.join(DRAFTS, name), encoding="utf-8") as f:
        return f.read()


def flat(text):
    return re.sub(r"\s+", " ", text)


def ref_block(text, anchor):
    m = re.search(r'<reference\s+anchor="%s".*?</reference>' % anchor, text, re.S)
    return m.group(0) if m else None


def date_bad(text):
    bad = []
    for anchor, (year, month) in RFC_DATES.items():
        blk = ref_block(text, anchor)
        if blk is None:
            continue
        m = re.search(r'<date\s+year="(\d{4})"\s+month="([A-Za-z]+)"', blk)
        if not m:
            bad.append(anchor + ": no date")
        elif (m.group(1), m.group(2)) != (year, month):
            bad.append("%s: %s %s (published %s %s)" % (anchor, m.group(2), m.group(1),
                                                        month, year))
    return bad


def boilerplate_missing(text):
    if ref_block(text, "RFC2119") is None:
        return False
    return BOILERPLATE not in flat(text)


def main():
    for name in FILES:
        t = load(name)
        tag = name.split("draft-zhao-")[1].replace(".xml", "")
        bad = date_bad(t)
        q(not bad, "R1/" + tag,
          "pinned reference dates intact" if not bad else "drifted: %s" % bad)
        q(not boilerplate_missing(t), "R2/" + tag,
          "requirement sentence present" if not boilerplate_missing(t)
          else "requirement sentence missing")

    probe = load(FILES[0]).replace('<date year="1997" month="March"/>',
                                   '<date year="1996" month="March"/>')
    q(bool(date_bad(probe)), "R3a", "a drifted year is caught")
    probe2 = flat(load(FILES[0])).replace(BOILERPLATE, 'The key words are defined elsewhere')
    q(bool(boilerplate_missing(probe2)), "R3b", "a removed sentence is caught")

    bad = [r for r in RESULTS if not r[1]]
    print("\n%d checks, RED %d" % (len(RESULTS), len(bad)))
    print("VERDICT " + ("ALL GREEN" if not bad else "FAILED"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
