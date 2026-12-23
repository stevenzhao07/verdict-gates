# -*- coding: utf-8 -*-
"""example_gate.py - the examples in a draft are machine-checkable artefacts, and
the title is not a placeholder.

E1 JSON EXAMPLES PARSE   every <sourcecode type="json"> block loads as JSON
E2 EXAMPLES EXIST        the draft that defines the record shape carries at least
                         one JSON example, so E1 is measuring something
E3 TITLE IS A TITLE      no leading Draft/draft-, 10 to 90 characters, no TODO/TBD
E4 NEGATIVE CONTROLS     an unbalanced brace and a "Draft: " prefix must each turn
                         the gate red
"""
import io
import json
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
RECORD_DRAFT = "draft-zhao-agent-verdict-record-01.xml"
RESULTS = []


def q(ok, gate, msg):
    RESULTS.append((gate, ok, msg))
    print(("GREEN " if ok else "RED   ") + gate + "  " + msg)


def load(name):
    with io.open(os.path.join(DRAFTS, name), encoding="utf-8") as f:
        return f.read()


def json_blocks(text):
    return re.findall(r'<sourcecode type="json">(.*?)</sourcecode>', text, re.S)


def json_bad(text):
    bad = []
    for i, blk in enumerate(json_blocks(text), 1):
        body = blk.strip()
        if body.startswith("<![CDATA["):
            body = body[len("<![CDATA["):]
        if body.rstrip().endswith("]]>"):
            body = body.rstrip()[:-len("]]>")]
        body = body.replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")
        try:
            json.loads(body)
        except Exception as e:
            bad.append("block %d: %s" % (i, str(e).split(":")[0]))
    return bad


def title_bad(text):
    """Every title element is checked for placeholder wording; the document title,
    the first one, is also checked for length. Section titles matter too: a stray
    "Draft:" in a heading is exactly the kind of thing a reader notices first."""
    titles = re.findall(r"<title[^>]*>([^<]*)", text)
    if not titles:
        return "no title"
    problems = []
    for i, raw in enumerate(titles):
        t = raw.strip()
        if re.match(r"(?i)^(draft|rfc)\b", t):
            problems.append("title %d: placeholder prefix" % i)
        if re.search(r"(?i)\b(todo|tbd|untitled)\b", t):
            problems.append("title %d: placeholder word" % i)
        if i == 0 and not (10 <= len(t) <= 90):
            problems.append("document title length %d" % len(t))
    return "; ".join(problems) or None


DIGEST = re.compile(r'"bytes_sha256"\s*:\s*"([^"]*)"')
DIGEST_FULL = re.compile(r"^[0-9a-f]{64}$")
DIGEST_ELIDED = re.compile(r"^[0-9a-f]{4}\.\.\.[0-9a-f]{2}$")


def digest_bad(text):
    """A digest in an example is either a full value or an explicitly elided one. A
    short string that is neither is a truncated paste, and a reader cannot tell it
    from a real short value."""
    bad = []
    for blk in json_blocks(text):
        for v in DIGEST.findall(blk):
            if not (DIGEST_FULL.match(v) or DIGEST_ELIDED.match(v)):
                bad.append(v)
    return bad


def main():
    for name in FILES:
        t = load(name)
        bad = json_bad(t)
        q(not bad, "E1/" + name.split("draft-zhao-")[1].replace(".xml", ""),
          "json examples parse" if not bad else "broken: %s" % bad)
        tb = title_bad(t)
        q(tb is None, "E3/" + name.split("draft-zhao-")[1].replace(".xml", ""),
          "title is a title" if tb is None else tb)
        db = digest_bad(t)
        q(not db, "E5/" + name.split("draft-zhao-")[1].replace(".xml", ""),
          "example digests are whole or elided" if not db else "truncated: %s" % db)

    n = len(json_blocks(load(RECORD_DRAFT)))
    q(n >= 1, "E2", "record draft carries %d json example(s)" % n)

    q(bool(json_bad('<sourcecode type="json">{"a": {</sourcecode>')), "E4a",
      "unbalanced braces are caught")
    q(title_bad("<title>Draft: Conformance Verdict Records</title>") is not None, "E4b",
      "placeholder title prefix is caught")

    bad = [r for r in RESULTS if not r[1]]
    print("\n%d checks, RED %d" % (len(RESULTS), len(bad)))
    print("VERDICT " + ("ALL GREEN" if not bad else "FAILED"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
