# Try it, then argue with it

Three doors. Pick the one that matches how you like to read.

## 1. Read the argument (five minutes, no install)

https://synomosai.github.io/lgd-lab/ — "Verify a receipt" walks a receipt from issued to
verified; the Chinese page is the same content. If you only want to know what we claim, this is
the shortest honest version, including the parts we do not claim.

## 2. Run the thing a stranger runs (one command, no account)

```
python review/objections/run_objections.py
```

This is the pack built from what people actually said to us on 2026-12-23. Each block quotes an
objection, says what our code did before it arrived, names the gate that now carries it, and runs
that gate for real — printing the case count, the mutants killed, and the SHA-256 of the case
corpus so you can tell whether you are looking at our bytes. Standard library only, no network,
no keys.

Then the whole suite:

```
python quant/run_all.py        # 31 gates, one verdict
python quant/self_audit.py     # the suite audited against itself
```

## 3. Run the reference implementation of the verdicts (pip)

```
pip install uibc-core
uibc demo
```

Eight steps, each printing its own expectation: tamper with a record and it fails; re-seal it
with your own key and it passes for you and fails for anyone holding the pinned key; verify with
no key at all. Nothing leaves the machine.

**Known defect, stated before you hit it:** the `uibc-core` and `uibc-mcp` console entry points
both point at the same stdio server and print nothing, exiting 0, on `--help`. A stranger typing
`uibc-core` sees a blank screen. Use `uibc`. The fix needs a release, not a README.

## How to disagree with us

Send the case, not the conclusion.

- A case our gate gets wrong: expected answer, actual answer, and the input. We register a
  prediction, add the case, and if it turns the gate red we publish that report — the last three
  reports in `review/test-reports/` exist because someone did exactly this.
- A row we mislabelled in `review/uibc-core-scc/SCC-ROWS.csv`: argue `SHAPED` is `REAL`, or that
  `SHAPED` is `ABSENT`. Both are refutable against `conformance-manifest.json`.
- A draft sentence that reads as a rule but has no failing case behind it: name the sentence. A
  rule that cannot go red is not a rule, and we would rather find that out from you.

## What this is not

Not a conformance suite, not a certification, not an endorsement by anyone quoted in the drafts.
Everything above was run by the author. There is one scoped third-party replay, described exactly
in `README.md`, covering one gate at one commit. The playbook behind all of it is `PLAYBOOK.md`.
