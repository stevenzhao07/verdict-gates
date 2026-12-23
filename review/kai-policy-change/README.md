# A probe of a published corpus, not a rebuttal of it

On 23 December 2026 Kai Karlstrom published a small, honest instrument on `public-agent-conformance@w3.org`
and pinned it as a gist: seven records for one order whose approval policy changes, and six named readers
that the seven records are supposed to catch.

    https://gist.github.com/kkrlstrm/301a6d80d981339e96f635bb07e9dba6

We re-ran it here. Its output is character-identical to the `output.txt` in the gist, and the digest of the
file we ran matches the digest of the file as served. His verdicts on his six readers hold.

The probe then asks the question the corpus cannot answer about itself: **does it separate the readers it did
not name?** Two records were added and one further reader was written. Nothing in his file was edited; the
probe executes his published source in a namespace and calls his own `read()`.

## Pinned bytes

| file | sha256 (as served by the gist, 2026-12-23) |
|---|---|
| `policy_change.py` | `BFFBFADA0132E50523C765957F38D842131EAE7F478C8308B10854F22B025C83` |
| `output.txt` | `5E7433BAAA520270D49D9C31CE853C469468FD01A71D72B89ED6097814470F08` |

If his bytes move, the probe prints `DIFFERS from pin` and refuses to make the claim. A measurement of an
artifact is only about the bytes it was taken on.

## Result 1 — a reader that never implements the rule passes all seven records

`pending_means_two` answers from the shape of the corpus instead of from the policy table: if any policy in
the record carries `pending_orders`, require two approvers; otherwise require one. It never reads
`approvals_above`, so it does not know that this particular policy raises the requirement only above 3000.

It passes A, B, B2, B3, C, D, E. All seven.

One added record separates it from the reference:

    F = record B with amount 2000, below the 3000 threshold in his own policy table
        reference          -> ('covered', 'sufficient')      correct
        pending means two  -> ('covered', 'insufficient')     wrong

The threshold in his table is exercised on one side of the boundary only. A corpus is a claim about the
space of readers it separates; seven records separated six named readers, and the seventh reader was
reading the corpus.

## Result 2 — the same meaning in a different array order gets a different verdict

Record B with its `policies` array reversed is the same set of policies at the same times. The published
reader picks the last live entry rather than the latest by `from`, so:

    pick=governing   original -> ('covered', 'insufficient')   reversed -> ('covered', 'sufficient')
    pick=latest      original -> ('covered', 'insufficient')   reversed -> ('covered', 'sufficient')

JSON array order is being read as time order, and the record does not say that it carries time order. This
is the failure his own principle names — a comparison has to name its domain — occurring inside the
instrument rather than in a reader. The repair is one line in the reader (sort by `from`) or one field in
the record (state the ordering); which one is a design decision, and it is his.

## Run it

    python probe_kai_policy_change.py             # fetch the gist, verify the pins, probe
    python probe_kai_policy_change.py --offline   # use ./policy_change.py beside the probe

Standard library only, no account. Exit status is 0 only when every claim in this file holds on the bytes
that were measured; otherwise it exits 1 and says which claim failed.

**One correction, made after the first version of this file was sent out.** An earlier letter said
this probe runs "no network". That is false, and the false version was ours:

* the default mode fetches his file from the gist, so it needs network;
* `--offline` needs `policy_change.py` beside the probe, and **we do not redistribute his file** —
  it is his artefact, not ours to ship. Without it, `--offline` exits 2 and prints the pinned digest
  it was expecting, which is the useful outcome: stop, and fetch the exact bytes.

So: one script, one file of his that you fetch yourself, no third-party packages. If the digest of
the file you fetched does not match the pin, the probe says `DIFFERS from pin` and refuses to
conclude — that refusal is the point, not an inconvenience.

`PROBE-OUTPUT.txt` is the transcript of the run recorded here, so the finding is inspectable without
running anything at all.


## What this file does not claim

It does not claim his corpus is wrong, that the six readers it catches are caught for the wrong reasons, or
that our own gate would have caught the seventh. It claims two measured facts about one published artifact
and names the two records that make them visible. A case that catches the instrument is worth more than
agreement, which is his sentence, not ours.
