# Run this in sixty seconds

No account, no network, no clone. Python 3 on any OS; standard library only.

    # 1. the whole suite, one verdict
    python quant/run_all.py

    # 2. one gate on its own, with its mutant kills
    python quant/gate_evidence_separation.py

    # 3. proof that gate can go red, not just green
    python quant/negctl_evidence_separation.py

`run_all.py` prints one line per gate and exits non-zero if any gate is red. The third command is the
one worth running first if you do not trust the first two: it feeds the gate inputs that are meant
to be rejected -- absence written as a result, our own run offered as independent reproduction,
wrong bytes named, a pack claiming endorsement, a dead link -- and fails if the gate lets any of them
through.

## What each command establishes, and what it does not

| command | establishes | does not establish |
|---|---|---|
| `run_all.py` | the rules in this package reject the cases they are meant to reject, and the mutants show which rule carried each case | that the rules match any external standard |
| `gate_evidence_separation.py` | availability, execution and classification stay three columns; a hole is recorded as a hole | that the underlying measurements are right |
| `negctl_evidence_separation.py` | the gate is not a tautology | that the gate covers every cheat |

## The fastest way to disagree with us

`review/uibc-core-scc/SCC-ROWS.csv` has fifteen rows over an external obligation list. Take a row
where we wrote `SHAPED` and argue it is `REAL`; or one where we wrote `SHAPED` and argue it is
`ABSENT`. Both are refutable by pointing at a field in `conformance-manifest.json`. A row we got
wrong is worth more to us than a suite that stays green.

## Honest limits

This is a self-run suite. It is not a conformance suite, not a certification, and not an endorsement
by anyone quoted in the drafts. One scoped third-party replay exists and is described exactly in
`README.md`. Where a case is expected to fail, the rule is meant to reject it.
