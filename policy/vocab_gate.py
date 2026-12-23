# -*- coding: utf-8 -*-
"""vocab_gate.py - the five drafts have closed vocabularies; a value outside the
set, a renamed label, or a missing outcome must turn this gate red.

V1 verdict values      every "value": "x" is one of the five decision values
V2 absence labels      every measured_*/not_measured/verifier_absent token is one
                       of the four labels, and the <dt> definitions match the tokens
V3 time vocabulary     the only capitalised point-in-time tokens are the four, and
                       the word HELD never appears without _BY
V4 outcome coverage    the state-comparison draft still carries all seven outcomes
V5 negative controls   an injected value, an injected label, a bare HELD and a
                       removed outcome must each turn the gate red
"""
import io
import os
import re
import sys

DRAFTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ietf")
VERDICT = "draft-zhao-agent-verdict-record-01.xml"
STATE = "draft-zhao-scitt-state-comparison-binding-02.xml"
TIME = "draft-zhao-point-in-time-verdicts-01.xml"

VERDICTS = {"pass", "fail", "indeterminate", "inconsistent", "not_evaluable"}
LABELS = {"measured_pass", "measured_fail", "not_measured", "verifier_absent"}
TIMES = {"PRESENT_AT_T", "ABSENT_AT_T", "HELD_BY", "NOT_EVALUABLE"}
OUTCOMES = ["compared_state", "not_evaluated", "stale_comparison",
            "status_unavailable", "fail", "state_change_unrecorded",
            "no_compared_state"]
RESULTS = []


def q(ok, gate, msg):
    RESULTS.append((gate, ok, msg))
    print(("GREEN " if ok else "RED   ") + gate + "  " + msg)


def load(name):
    with io.open(os.path.join(DRAFTS, name), encoding="utf-8") as f:
        return f.read()


def bad_values(text):
    return sorted({v for v in re.findall(r'"value"\s*:\s*"([^"]*)"', text)
                   if v not in VERDICTS})


def bad_labels(text):
    tokens = set(re.findall(r"\b(measured_[a-z]+|not_measured|verifier_[a-z]+)\b", text))
    return sorted(tokens - LABELS)


def bad_times(text):
    out = set()
    for tok in re.findall(r"\b([A-Z][A-Z_]*_AT_[A-Z])\b", text):
        if tok not in TIMES:
            out.add(tok)
    if re.search(r"\bHELD\b(?!_BY)", text):
        out.add("HELD")
    return sorted(out)


def missing_outcomes(text):
    return [o for o in OUTCOMES if o not in text]


def missing_label_defs(text):
    return [l for l in LABELS if "<dt>%s:</dt>" % l not in text]


NUMBERS = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7}


WEAK_HASH = re.compile(r"(?i)(?<![a-z])(sha1|sha-1|md5)\b")


def bad_count_words(text):
    """Only whole-set claims are checked. A subset claim such as "including two
    absence labels" is true of a four-label set and must not be flagged, so the
    patterns below are the forms the draft uses when it means the whole set."""
    bad = []
    rules = len(re.findall(r"<name>R\d+\s*[—-]", text))
    for pat, size, what in (
            (r"exactly one of (%s) absence labels", len(LABELS), "absence labels"),
            (r"(%s) verdict values", len(VERDICTS), "verdict values"),
            (r"(%s)\s+processing rules", rules, "processing rules")):
        for m in re.finditer(r"(?i)" + pat % "|".join(NUMBERS), text, re.S):
            if NUMBERS[m.group(1).lower()] != size:
                bad.append("%s %s (found %d)" % (m.group(1), what, size))
    return bad


def dangling_rule_ids(text):
    """An example that cites R9 as its basis must cite a rule the document defines."""
    defined = {int(n) for n in re.findall(r"<name>R(\d+)\s*[—-]", text)}
    cited = set()
    for basis in re.findall(r'"basis"\s*:\s*"([^"]*)"', text):
        for tok in re.findall(r"R(\d+)", basis):
            cited.add(int(tok))
    return sorted(cited - defined)


def main():
    v = load(VERDICT)
    q(not bad_values(v), "V1/verdict",
      "all decision values in the five-value set" if not bad_values(v)
      else "outside set: %s" % bad_values(v))

    q(not bad_labels(v), "V2/verdict",
      "all absence labels in the four-label set" if not bad_labels(v)
      else "outside set: %s" % bad_labels(v))

    t = load(TIME)
    q(not bad_times(t), "V3/time",
      "only the four point-in-time tokens, HELD always HELD_BY" if not bad_times(t)
      else "outside set: %s" % bad_times(t))

    s = load(STATE)
    q(not missing_outcomes(s), "V4/state",
      "all seven outcomes present" if not missing_outcomes(s)
      else "missing: %s" % missing_outcomes(s))

    q(bool(bad_values('"value": "ok"')), "V5a", "injected decision value is caught")
    q(bool(bad_labels("measured_ok")), "V5b", "injected label is caught")
    q(bool(bad_times("the record says HELD and stops")), "V5c",
      "bare HELD is caught")
    q(bool(missing_outcomes("compared_state not_evaluated")), "V5d",
      "a removed outcome is caught")

    q(not missing_label_defs(v), "V6/verdict",
      "all four absence labels are still defined" if not missing_label_defs(v)
      else "definitions missing: %s" % missing_label_defs(v))
    q(not bad_count_words(v), "V7/verdict",
      "spelled counts match the sets they name" if not bad_count_words(v)
      else "count drift: %s" % bad_count_words(v))

    q(bool(missing_label_defs(v.replace("<dt>not_measured:</dt>", "<dt>unmeasured:</dt>"))),
      "V5e", "a renamed label definition is caught")
    q(bool(bad_count_words(v.replace("four absence labels", "six absence labels"))),
      "V5f", "a drifted count word is caught")

    weak = sorted({m.group(0) for f in (VERDICT, STATE, TIME) if WEAK_HASH.search(load(f))
                   for m in WEAK_HASH.finditer(load(f))})
    q(not weak, "V8",
      "no weak digest name in the drafts" if not weak else "weak names: %s" % weak)
    q(bool(WEAK_HASH.search("bytes_sha1")), "V5g", "a downgraded digest name is caught")

    dr = dangling_rule_ids(v)
    q(not dr, "V9/verdict",
      "every cited rule exists" if not dr else "cites undefined rules: %s" % dr)
    q(bool(dangling_rule_ids(v.replace('"basis": "R4"', '"basis": "R9"'))), "V5h",
      "a citation of an undefined rule is caught")

    bad = [r for r in RESULTS if not r[1]]
    print("\n%d checks, RED %d" % (len(RESULTS), len(bad)))
    print("VERDICT " + ("ALL GREEN" if not bad else "FAILED"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
