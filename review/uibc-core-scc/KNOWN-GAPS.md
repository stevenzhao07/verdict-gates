# Known gaps in this slice

Each row that points here points at a real hole, not at an unfinished sentence.

## GAP-1 (rows: SCC-15)

the format has no quarantine state for a defective expected result; it can only be edited, so 'this vector was isolated' is a statement about our process, not a value a verifier reads

## GAP-2 (rows: SCC-01,04,06,07,09,10,11)

no artifact exists for these seven: the format has no sink_id, audience, epoch, nonce or cut_ack, so there is nothing to run. Recorded ABSENT and unassessed, not as failures

## GAP-3 (rows: conformance/README.md)

the pinned README says 36 packages (30 refused, 6 accepted); conformance/manifest.json in the same revision holds 58 cases and 52 FAIL / 5 INCONCLUSIVE / 1 PASS expectations. Same directory, two numbers. The table counts from the manifest

## GAP-4 (rows: the revision itself)

commit fd6758f6 was a local build and was never pushed; UIBC/uibc-core main is e529f7d4, the two earlier repositories are archived, and PR #169 returns 404. The identifier for this slice is therefore the per-file SHA-256 in MANIFEST.sha256, not a GitHub URL
