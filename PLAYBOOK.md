# Playbook: from someone else's objection to a gate that can go red

This file is the working method behind `verdict-gates`. It is written so a reader — human or
machine — can redo it on their own material, and so that whoever picks this up next (a
different machine, a different account, a different month) does not have to rediscover it.

Short version: **an objection is only answered when a script fails on the old behaviour and
passes on the new one, and the whole suite is re-run before anyone is told it is fixed.**

## The loop

1. **Read the objection as a claim about a case, not about our intentions.**
   Quote the sentence back verbatim in the work note. If it can be read two ways, pick the
   weaker reading and say which one you took.

2. **Turn it into a case that the current code gets wrong.**
   Write the input, the correct answer, and the answer the current code gives. If there is no
   such case, the objection is not yet technical — say so instead of adding a gate.

3. **Register the prediction before touching the gate.**
   "This case will come out X; after the change it must come out Y." A change made without a
   registered prediction cannot later be described as a fix.

4. **Change the gate, and let the old case die.**
   Where the old gate was winnable for the wrong reason, the old case may have to be retired.
   Say so plainly: a green that was green for the wrong reason is not evidence.

5. **Kill the new gate with mutants.**
   At least one mutant per rule; each mutant must be caught by at least one case. A fold or a
   branch that no case ever exercises is printed as never exercised, not counted as covered.

6. **Re-run the whole suite, not the gate you touched.**
   `python quant/run_all.py` and `python quant/self_audit.py`. The second one audits the suite
   against itself. Record the counts and the receipt hash; do not quote a count you did not
   just produce.

7. **Write the test report before the reply.**
   The report carries: the objection, the case, the prediction, what changed, the full-suite
   numbers, the receipt hash, how to reproduce in one command, and what the report does **not**
   establish. Test report template: `templates/TEST-REPORT.md`.

8. **Reply, with the report attached rather than summarised.**
   Four parts, in this order: the objection restated in one line; the case and its prediction;
   the full-suite result with the command to reproduce; the part we still cannot answer.
   Then, explicitly: *run it yourself and tell us where it fails*. Reply template:
   `templates/REPLY.md`.

9. **Log the row.**
   Objection → case → gate → report → who raised it → what is still open. A loop with no log
   repeats itself.

## Rules that keep the loop honest

- **Self-run is not third-party.** Anything we run ourselves is recorded as author-run. A
  receipt from a stranger is the only thing that counts as external.
- **Counts are quoted from the artefact, not from memory.** The working copy and a fresh
  anonymous clone do not print the same assertion count; quote the one you actually ran and
  say which one it was.
- **A gate that cannot say yes is not a gate.** Anything that can only refuse needs a
  counterweight that can approve (`quant/gate_release_liveness.py`), or it is a filter.
- **Predictions before changes.** Also for our own fixes. The pattern is not ours:
  see arXiv 2610.02928 (2026-10-02) for fixture coverage under registered predictions, and
  Just et al., FSE 2014, for why mutants and not coverage.
- **Every claim gets its scope.** Our suite covers decision and evidence semantics; it does
  not monitor invariants of a running system, and it is not a conformance claim.

## Inviting comparison

Comparative testing is wanted, and the invitation has to be checkable, so it names the exact
command rather than the project:

```
python quant/run_all.py          # 31 gates, expected ALL GREEN
python quant/self_audit.py       # audits the suite against itself
python scripts/smoke_pypi.py     # is the published package usable by a stranger
```

If your suite and ours disagree on the same case, the disagreement is the useful part: send
the case, not the conclusion. We will add it as a case with a registered prediction, and if it
makes our gate red, that is the report we publish.

## Where this runs

- Working copy: the gates and the drafts they check.
- Public mirror: `stevenzhao07/verdict-gates` — the same gates, with the review slices.
- Reference implementation of the verdicts these gates check: `pip install uibc-core`,
  then `uibc demo` (eight steps, each printing its own expectation).
- Human-readable entry: https://synomosai.github.io/lgd-lab/ — "Verify a receipt" and the
  Chinese page are the two doors most readers use.
