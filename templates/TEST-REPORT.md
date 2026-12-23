# Test report — <date> — <short name of the objection>

Author-run. Not a third-party result and not a conformance claim.

## 1. The objection

> <verbatim sentence, and who wrote it>

Reading taken: <the weaker of the two possible readings, named>.

## 2. The case

| | |
|---|---|
| input | <file path or inline JSON> |
| answer the old code gave | <value> |
| answer that is correct | <value> |
| why the difference matters | <one sentence> |

## 3. Prediction, registered before the change

<"case C will come out X; after the change it must come out Y">

## 4. What changed

- `<file>`: <one line>
- retired case: <old case, and the reason its green was not evidence>

## 5. Full-suite result

```
python quant/run_all.py        -> <N> gates, <M> assertions, <K> documented known gaps, <VERDICT>
python quant/self_audit.py     -> <N> gates, <R> rules, <X> mutant attempts, <Y> cases, <VERDICT>
```

- run on: <OS, python version, working copy or anonymous clone>
- receipt: `<path>` sha256 `<hash>`
- if this is a clone and the numbers differ from the working copy, say why here.

## 6. How to reproduce

```
<the smallest sequence of commands>
```

## 7. What this report does not establish

- <the questions this evidence cannot answer>
- <coverage limits: which parts of the suite were not exercised>
- <"author-run" applies to every line above>

## 8. Still open

| question | state |
|---|---|
| <question> | <answered / awaiting the other side / our gap> |
