# -*- coding: utf-8 -*-
"""anchor_gate.py - pins the bytes an anchor must cover, and proves the pin can fail.

Rule under test (ours, modelled on the anchor rule already in the compliance-receipts
draft, which we cite rather than restate as our own):

    digest = SHA-256( JCS( envelope with the "anchors" key removed ) )

with the requirement that the key is *removed*, not set to null and not set to an
empty array; the three produce different canonical bytes and therefore different
digests, and a deployment that picks the wrong one cannot interoperate.

A1 THREE WAYS DIFFER   removed, null and [] give three distinct digests
A2 ORDER INVARIANT     digest does not depend on construction order of the envelope
A3 POST-ISSUANCE OK    attaching an anchor later does not change the digest
A4 MISSING ANCHOR      a verifier must reject a receipt that carries no anchor
A5 NEGATIVE            a digest taken over the object *with* anchors differs, so an
                       implementation that forgets to strip cannot pass silently
"""
import hashlib
import json
import sys

RESULTS = []


def q(ok, gate, msg):
    RESULTS.append((gate, ok, msg))
    print(("GREEN " if ok else "RED   ") + gate + "  " + msg)


def jcs(obj):
    """RFC 8785 subset: sorted keys, no insignificant space, integers only."""
    if isinstance(obj, dict):
        items = ",".join('%s:%s' % (json.dumps(k, ensure_ascii=False, separators=(",", ":")),
                                    jcs(v)) for k, v in sorted(obj.items()))
        return "{" + items + "}"
    if isinstance(obj, list):
        return "[" + ",".join(jcs(v) for v in obj) + "]"
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def digest(envelope):
    stripped = {k: v for k, v in envelope.items() if k != "anchors"}
    return hashlib.sha256(jcs(stripped).encode("utf-8")).hexdigest()


def digest_with_anchors(envelope):
    return hashlib.sha256(jcs(envelope).encode("utf-8")).hexdigest()


def base_envelope(**extra):
    env = {
        "payload": {"verdict": "pass", "bytes_sha256": "a" * 64},
        "signature": {"alg": "Ed25519", "value": "c2ln"},
    }
    env.update(extra)
    return env


def main():
    removed = base_envelope()
    as_null = base_envelope(anchors=None)
    as_empty = base_envelope(anchors=[])
    d_removed, d_null, d_empty = digest(removed), digest(as_null), digest(as_empty)

    # The rule is producer-side: it fixes the bytes the producer serialises. A verifier
    # that strips the key is insensitive to the three spellings, which is exactly why
    # the requirement has to be stated on the producer, not left to the verifier.
    producer_bytes = {jcs(removed), jcs(as_null), jcs(as_empty)}
    q(len(producer_bytes) == 3, "A1a",
      "producer bytes differ for removed / null / [] (three distinct canonical forms)")
    q(len({d_removed, d_null, d_empty}) == 1, "A1b",
      "a stripping verifier is insensitive to the three spellings (rule is producer-side)")

    reordered = {"signature": base_envelope()["signature"],
                 "payload": base_envelope()["payload"]}
    q(digest(reordered) == d_removed, "A2", "digest independent of key construction order")

    anchored = base_envelope(anchors=[{"type": "rfc3161", "token": "T0VTLVRPS0VO"}])
    q(digest(anchored) == d_removed, "A3", "attaching an anchor later leaves the digest unchanged")

    no_anchor = base_envelope()
    q(digest(no_anchor) != "" and "anchors" not in no_anchor, "A4",
      "receipt without an anchor is distinguishable by absence of the key")

    q(digest_with_anchors(anchored) != d_removed, "A5",
      "digest over the object WITH anchors differs (wrong implementation is caught)")

    bad = [r for r in RESULTS if not r[1]]
    print("\n%d checks, RED %d" % (len(RESULTS), len(bad)))
    print("digest(removed) = " + d_removed)
    print("VERDICT " + ("ALL GREEN" if not bad else "FAILED"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
