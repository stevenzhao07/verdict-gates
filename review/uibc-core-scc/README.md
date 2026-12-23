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

## Verify it without trusting us

    sha256sum -c MANIFEST.sha256

`run_output.txt` is the raw stdout of `tools/run_conformance.py` at the pinned revision, on this
machine, with this Python. Re-running it elsewhere on the same revision should reproduce the last
line; if it does not, the difference is the finding.

## Known gaps

See `KNOWN-GAPS.md`. GAP-3 is worth reading first: the pinned README and the pinned manifest in the
same revision disagree about how many cases exist.
