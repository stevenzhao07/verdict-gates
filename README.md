# Verdict gates

Fifteen checks over a small set of agent-evidence drafts. No login, no network, no
third-party packages.

    python quant/run_all.py          # one line per gate, one verdict, one receipt
    python quant/run_all.py --full   # also print each gate's own output

Expected result on a clean clone: `15 gates, 248 assertions, 6 documented known gaps,
VERDICT ALL GREEN`, in about two seconds. The checkout has to be fresh: the suite reads
files by path, and a stale copy will disagree with the drafts it is supposed to measure.

## What the suite covers

Section structure, citation discipline, point-in-time questions, competitor matrix,
crosswalk, anchoring, field policy, closed vocabulary, examples, references, two questions
(coverage versus sufficiency), authority before the act, and the mapping between these
results and a four-value receiver adjudication.

Three of the gates were written after correspondents found defects in the rules they check:

* `quant/gate_two_questions.py` — a result answers one question, and its comparison domain
  is closed over the policy's dependencies. Eight cases, four of them negative controls (a
  domain that omits a dependency; a value from the other question family; one field holding
  two answers; an absent `answers` field). `quant/mutate_two_questions.py` deletes each
  mechanism in turn and requires the gate to go red; four mutants, four killed.
* `quant/gate_fresh_yes.py` — authority before the act: the answer is obtained during the
  attempt and bound to it, the holder is outside the acting system's restore, a withdrawal
  wins until the irreversible step, the counterparty is asked before a non-idempotent act,
  and indistinguishability means hold and record *undecided* rather than act. Six cases,
  four mutants, all killed. The first version had five cases, and with those five one
  mutant survived — deleting the nonce binding. That survival is why the sixth case exists.
* `quant/gate_vocab_crosswalk.py` — the four-value receiver adjudication used in one of our
  own projects mapped onto these results: `covers + insufficient` is a refusal,
  `cannot_decide` is not permission, and `stale` is not folded into *not evaluable*. It
  exists because the same work had grown two vocabularies, which is the thing these gates
  criticise elsewhere.

## Known gaps, stated rather than hidden

Two are shortfalls of already-posted revisions, printed every run. Four more appear when
the external drafts cited by our references are not bundled: the archive-backed author-line
checks report themselves as `KNOWN-GAP` and the run stays green, so a green run does not
claim a check it did not make. Bundle `ietf/_ext/` and the four become real checks.

## Scope of the claim

This is a self-run suite. It is not a conformance suite, not a certification, and no third
party has executed it against this repository. Where a case is expected to fail, it is
because the rule is meant to reject it, not because the implementation disagrees with us.

## Where this sits

The gates are the executable half of a larger set of drafts and tools. Everything linked
below was requested anonymously and returned 200 before it was written here.

* The laboratory this work is done in — [SynomosAI/lgd-lab](https://github.com/SynomosAI/lgd-lab)
  and its [browser demo](https://synomosai.github.io/lgd-lab/): a receipt shape, a public
  report wall, and runners for a claim probe and an instrument test bench. Alpha, preview
  only — not a service, not an accredited laboratory.
* A vector set with a four-value outcome —
  [SynomosAI/lgd-conformance-vectors](https://github.com/SynomosAI/lgd-conformance-vectors).
* A re-run bench — [SynomosAI/open-review-bench](https://github.com/SynomosAI/open-review-bench):
  a bench, not a body.
* The four runnable pieces these gates sit beside — [claimgate](https://github.com/stevenzhao07/claimgate),
  [freshness-receipt](https://github.com/stevenzhao07/freshness-receipt),
  [verdict-record-checker](https://github.com/stevenzhao07/verdict-record-checker),
  [delivery-guard](https://github.com/stevenzhao07/delivery-guard) — with the
  [agent-evidence-kit](https://github.com/stevenzhao07/agent-evidence-kit) that indexes them.
* Drafts on the Datatracker:
  [agent verdict record](https://datatracker.ietf.org/doc/draft-zhao-agent-verdict-record/),
  [state comparison binding](https://datatracker.ietf.org/doc/draft-zhao-scitt-state-comparison-binding/),
  [point-in-time verdicts](https://datatracker.ietf.org/doc/draft-zhao-point-in-time-verdicts/),
  [lifecycle closure records](https://datatracker.ietf.org/doc/draft-zhao-lifecycle-closure-records/),
  [agent evidence profile](https://datatracker.ietf.org/doc/draft-zhao-agent-evidence-profile/).

* [authority to dispatch](https://datatracker.ietf.org/doc/draft-zhao-dispatch-authority/00/)
  — established before the act, not recovered after it. Posted 2026-12-23; the repository
  above is listed on that draft's page as its submission resource.

## If a gate is wrong

Open an issue with the case that should pass and does not, or the case that should be
caught and is not. A case that catches the gate is worth more than one it already catches.
