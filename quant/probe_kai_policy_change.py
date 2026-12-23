"""Probe of Kai Karlstrom's published gist 301a6d80, 23 Dec 2026.

Two things are claimed, and both are measured rather than argued:
  Q1  a reader that never implements the amount threshold passes all seven of his records;
      one added record separates it from the reference.
  Q2  the same set of policies in a different array order gets a different verdict, so the
      record does not name the domain its comparison ranges over.

His file ends in sys.exit(bad_ref), so it is executed in a namespace, not imported.
The pinned digests are of the published text as served by the gist API; if his bytes change,
this probe says so instead of quietly measuring a different document.

    python probe_kai_policy_change.py            # fetch, verify pins, probe
    python probe_kai_policy_change.py --offline   # use ./policy_change.py, print its digest
"""
import contextlib, hashlib, io, json, sys, urllib.request
from pathlib import Path

GIST = "301a6d80d981339e96f635bb07e9dba6"
PIN = {
    "policy_change.py": "BFFBFADA0132E50523C765957F38D842131EAE7F478C8308B10854F22B025C83",
    "output.txt": "5E7433BAAA520270D49D9C31CE853C469468FD01A71D72B89ED6097814470F08",
}

def text_of(name, offline):
    local = Path(__file__).with_name(name)
    if offline:
        if not local.exists():
            print("[offline] %s is not beside this probe. His file is not redistributed here; "
                  "download it from the gist into this folder, or run without --offline." % name)
            raise SystemExit(2)
        return local.read_bytes().decode("utf-8")
    return urllib.request.urlopen(
        "https://gist.githubusercontent.com/kkrlstrm/%s/raw/%s" % (GIST, name),
        timeout=60).read().decode("utf-8")

def main():
    offline = "--offline" in sys.argv
    src = text_of("policy_change.py", offline)
    got = hashlib.sha256(src.encode("utf-8")).hexdigest().upper()
    pinned = PIN["policy_change.py"]
    print("[pin] policy_change.py %s  %s" % (got, "matches pin" if got == pinned
                                             else "DIFFERS from pin %s" % pinned))

    ns = {"__name__": "pc"}
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        try:
            exec(compile(src, "policy_change.py", "exec"), ns)
        except SystemExit as e:          # his exit code, not ours
            print("[note] his file exited %s" % e.code, file=sys.stderr)
    print("[base] his own harness, as published:")
    print("       " + buf.getvalue().strip().replace("\n", "\n       "))

    CASES, read = ns["CASES"], ns["read"]

    def pending_means_two(r):
        """Never looks at approvals_above: a pending-order policy means two approvers."""
        cov = "covered" if r["approved_digest"] == r["dispatched_digest"] else "not_covered"
        if r["policies"] is None:
            return cov, "indeterminate"
        need = 2 if any(p.get("pending_orders") for p in r["policies"]) else 1
        return cov, "sufficient" if len(set(r["approvers"])) >= need else "insufficient"

    miss = [c.split()[0] for c, (r, cov, suf) in CASES.items() if pending_means_two(r) != (cov, suf)]
    survives = not miss
    print("\n[Q1] pending_means_two on his 7 records: %s -> %s" % (
        "passes all 7" if survives else "caught by " + ", ".join(miss),
        "SURVIVES the published corpus" if survives else "killed"))

    rec = dict(CASES["B new policy, applies to pending orders"][0], amount=2000)
    ref, probe = read(rec), pending_means_two(rec)
    print("     F = record B with amount 2000, below the 3000 threshold in his own policy table")
    print("     reference          -> %-28s expected ('covered', 'sufficient')  %s"
          % (str(ref), "ok" if ref == ("covered", "sufficient") else "WRONG"))
    print("     pending means two  -> %-28s expected ('covered', 'sufficient')  %s"
          % (str(probe), "ok" if probe == ("covered", "sufficient") else "WRONG"))
    q1 = ref == ("covered", "sufficient") and probe != ref
    print("     one added record turns the passing reader red, reference stays green: %s" % q1)

    b = CASES["B new policy, applies to pending orders"][0]
    swapped = dict(b, policies=list(reversed(b["policies"])))
    print("\n[Q2] record B, policies array reversed (same set, same meaning, different bytes):")
    rows = []
    for pick in ("governing", "latest"):
        a, z = read(b, pick=pick), read(swapped, pick=pick)
        rows.append((pick, a, z))
        print("     pick=%-10s original -> %-28s reversed -> %s" % (pick, str(a), str(z)))
    q2 = any(a != z for _, a, z in rows)
    print("     same meaning, different verdict, i.e. array order is being read as time order: %s" % q2)

    ok = survives and q1 and q2
    print("\nVERDICT: %s" % ("both claims hold on the pinned bytes" if ok
                             else "a claim did not hold on these bytes; do not cite it"))
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
