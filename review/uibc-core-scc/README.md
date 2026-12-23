# SCC-01..15 measured against uibc-core -- one mapping table

This is the table Deonte Watts asked for, and the pinned bytes it was counted from. Nothing here is
an endorsement by him or by anyone else, and no independent reproduction is claimed: every run
recorded here is ours, marked `E0`.

## What the columns mean

| column | meaning |
|---|---|
| `classification` | `REAL` (a check already governs this), `SHAPED` (a check governs the same class of error on a different object), `ABSENT` (the format has no field for it) |
| `execution` | `RAN`, `NOT_RUN`, `UNASSESSED` -- kept apart from the classification on purpose |
| `prerequisite_established` | whether the object the obligation talks about exists in our format at all |
| `expected` / `observed` | the expected result, and the number counted from `conformance/manifest.json` at this revision |
| `source_revision` | one revision for every row; a table pinned to two revisions is not one object |
| `gap_id` | when the observation was not written down, or could not be, the gap it points to in `KNOWN-GAPS.md` |

An obligation whose prerequisite does not exist in our format is `ABSENT` **and** `UNASSESSED`. It is
not a failed implementation and it is not a successful negative test. Seven rows are that.

## The seven holes, named

`SCC-01, 04, 06, 07, 09, 10, 11` need five fields our manifest does not have: `sink_id`, `audience`,
`epoch`, `nonce`, `cut_ack`. The hole is in our schema, not in our checker.

## What can be said out loud

- 2 obligations have a real counterpart (`SCC-03`, `SCC-14`);
- 6 are shaped, with the object differing;
- 7 have no footing, and that is a schema gap.

Do not compress this into "we implement SCC-1". SCC-1's domain is admission and closure; ours is
evidence integrity.

## What this table does not establish

Deonte Watts, 2026-12-23 20:18, said it in one line and it belongs at the top of the file rather
than in a reply: the classification is a **coverage map**. It does not establish that the eight
applicable controls passed.

Two things follow, and both are recorded rather than argued:

* `RAN` next to a row means our checker executed on our object; it does not mean our object
  satisfies the obligation. Where the object differs (`SHAPED`) or does not exist (`ABSENT`), no
  execution result of ours is evidence about that obligation.
* The pinned `conformance/README.md` and the pinned `conformance/manifest.json` describe two
  different corpora at the same revision (GAP-3). Both are kept as historical artefacts. Naming
  the manifest as the basis for this table is a choice, and the choice is recorded here; it does
  not retroactively reconcile the README, and the README is not corrected.

An independent reader who wants to falsify this table should start with the eight applicable rows
and an empty hand: if the table cannot tell them what would have had to be true for a row to be
`REAL` rather than `SHAPED`, the table is not yet a measurement.

## Verify it without trusting us

    sha256sum -c MANIFEST.sha256

`run_output.txt` is the raw stdout of `tools/run_conformance.py` at the pinned revision, on this
machine, with this Python. Re-running it elsewhere on the same revision should reproduce the last
line; if it does not, the difference is the finding.

## Known gaps

See `KNOWN-GAPS.md`. GAP-3 is worth reading first: the pinned README and the pinned manifest in the
same revision disagree about how many cases exist.
