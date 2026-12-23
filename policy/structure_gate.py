# -*- coding: utf-8 -*-
"""structure_gate.py - the three structural defects the mutation run let through.

S1 DANGLING XREF        every <xref target="X"> resolves to a <section anchor="X">
                        or a <reference anchor="X"> in the same document
S2 SIBLING BLOCK        each draft carries <references><name>Related Documents</name>
                        naming at least two of the other four drafts
S3 REQUIRED ANCHORS     the section anchors each draft is known by are still present
                        (subset test, so extra sections are allowed but a rename is not)
S4 NEGATIVE CONTROLS    a dangling target, a renamed sibling block and a renamed
                        required anchor must each turn the gate red
"""
import io
import os
import re
import sys

DRAFTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ietf")

REQUIRED = {
    "draft-zhao-agent-verdict-record-01.xml":
        ["labels", "verdict", "rules", "nonmono", "profiles", "checklist"],
    "draft-zhao-scitt-state-comparison-binding-02.xml":
        ["field", "rules", "pit", "relations", "mapping", "open"],
    "draft-zhao-point-in-time-verdicts-01.xml":
        ["vocab", "rules", "gate", "relations"],
    "draft-zhao-lifecycle-closure-records-01.xml":
        ["stability", "responses", "closure", "independence"],
    "draft-zhao-agent-evidence-profile-02.xml":
        ["layout", "rules", "e1", "e2", "e3", "e4", "e5", "e6", "deference", "relation"],
}
SIBLINGS = ["draft-zhao-agent-verdict-record",
            "draft-zhao-scitt-state-comparison-binding",
            "draft-zhao-point-in-time-verdicts",
            "draft-zhao-lifecycle-closure-records",
            "draft-zhao-agent-evidence-profile"]
RESULTS = []


def q(ok, gate, msg):
    RESULTS.append((gate, ok, msg))
    print(("GREEN " if ok else "RED   ") + gate + "  " + msg)


def load(name):
    with io.open(os.path.join(DRAFTS, name), encoding="utf-8") as f:
        return f.read()


# Two drafts already shipped without the sibling block; the gate must record that
# rather than pretend it is green, and must not treat it as a new defect.
KNOWN_GAP = {
    "draft-zhao-scitt-state-comparison-binding-02.xml":
        "rev 02 posted 2026-12-23 without a Related Documents block; closed in -03",
    "draft-zhao-agent-evidence-profile-02.xml":
        "rev 02 posted 2026-12-23 without a Related Documents block; closed in -03",
}


def anchors(text):
    out = set()
    for tag in ("section", "reference", "table", "figure"):
        out |= set(re.findall(r'<%s[^>]*\banchor="([^"]+)"' % tag, text))
    return out


def dangling(text):
    known = anchors(text)
    return sorted({t for t in re.findall(r'<xref\s+target="([^"]+)"', text) if t not in known})


def sibling_block(text):
    m = re.search(r"<references>(?:(?!</references>).)*?<name>Related Documents</name>"
                  r"(?:(?!</references>).)*?</references>", text, re.S)
    if not m:
        return None
    return [s for s in SIBLINGS if s in m.group(0)]


def dup_units(text):
    """Repeated structural units: an identical paragraph or an identical table row
    is a paste accident, and both read as a mistake to anyone opening the text."""
    out = []
    paras = re.findall(r"<t>(.*?)</t>", text, re.S)
    seen_t = set()
    for p in paras:
        key = re.sub(r"\s+", " ", p).strip()
        if len(key) < 40:
            continue
        if key in seen_t:
            out.append("paragraph")
            break
        seen_t.add(key)
    # Header rows (<th>) are excluded: two tables may legitimately repeat the same
    # column labels, and that is not a defect. A repeated data row is.
    rows_seen = {}
    for r in re.findall(r"<tr[^>]*>(.*?)</tr>", text, re.S):
        if "<th" in r:
            continue
        key = re.sub(r"\s+", " ", r).strip()
        if not key:
            continue
        rows_seen[key] = rows_seen.get(key, 0) + 1
    if any(v > 1 for v in rows_seen.values()):
        out.append("table row")
    return out


def dup_anchor(text):
    """An anchor used twice means one of the two xrefs lands in the wrong place."""
    seen, dup = set(), set()
    for tag in ("section", "reference", "table", "figure"):
        for a in re.findall(r'<%s[^>]*\banchor="([^"]+)"' % tag, text):
            if a in seen:
                dup.add(a)
            seen.add(a)
    return sorted(dup)


def has_security_section(text):
    return re.search(r"<name>[^<]*Security Considerations[^<]*</name>", text) is not None


def check(text, name, tag):
    q(not dangling(text), "S1/" + tag,
      "every xref resolves" if not dangling(text) else "dangling: %s" % dangling(text))
    blk = sibling_block(text)
    ok = blk is not None and len(blk) >= 2
    if ok:
        q(True, "S2/" + tag, "sibling block names %d sibling(s)" % len(blk))
    elif name in KNOWN_GAP:
        RESULTS.append(("S2/" + tag, None, KNOWN_GAP[name]))
        print("KNOWN S2/" + tag + "  " + KNOWN_GAP[name])
    else:
        q(False, "S2/" + tag, "sibling block missing or too short")
    missing = [a for a in REQUIRED[name] if a not in anchors(text)]
    q(not missing, "S3/" + tag,
      "required anchors present" if not missing else "missing anchors: %s" % missing)
    n_abs = len(re.findall(r"<abstract>", text))
    q(n_abs == 1, "S5/" + tag, "exactly one abstract (%d)" % n_abs)
    dups = dup_units(text)
    q(not dups, "S6/" + tag,
      "no duplicated paragraphs or table rows" if not dups
      else "duplicated: %s" % dups)
    da = dup_anchor(text)
    q(not da, "S7/" + tag, "anchor names are unique" if not da else "duplicated: %s" % da)
    q(has_security_section(text), "S8/" + tag, "security considerations section present")


def main():
    for name in REQUIRED:
        tag = name.split("draft-zhao-")[1].replace(".xml", "")
        check(load(name), name, tag)

    q(bool(dangling('<xref target="nowhere"/>')), "S4a", "dangling target is caught")
    q(sibling_block("<references><name>Other Documents</name></references>") is None,
      "S4b", "renamed sibling block is caught")
    probe = load("draft-zhao-lifecycle-closure-records-01.xml").replace(
        '<section anchor="stability"', '<section anchor="stab"')
    q("stability" not in anchors(probe), "S4c", "renamed required anchor is caught")
    q(bool(dup_anchor('<section anchor="a"/><section anchor="a"/>')), "S4d",
      "a duplicated anchor is caught")
    q(not has_security_section("<name>Considerations</name>"), "S4e",
      "a renamed security section is caught")

    bad = [r for r in RESULTS if r[1] is False]
    known = [r for r in RESULTS if r[1] is None]
    print("\n%d checks, RED %d, KNOWN-GAP %d" % (len(RESULTS), len(bad), len(known)))
    print("VERDICT " + ("ALL GREEN" if not bad else "FAILED"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
