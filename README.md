# Verdict gates

Twenty-two checks over a small set of agent-evidence drafts. No login, no network, no
third-party packages.

    python quant/run_all.py          # one line per gate, one verdict, one receipt
    python quant/run_all.py --full   # also print each gate's own output

The suite covers: section structure, citation discipline, point-in-time questions,
competitor matrix, crosswalk, anchoring, field policy, closed vocabulary, examples,
references, two questions (coverage vs sufficiency), authority before the act, and the
crosswalk between this work and a four-value receiver adjudication, the separation of a
verdict into four axes, the three-place predicate behind "too late", and closure basis with
restore witness.

Nine of the gates are new and were written after correspondents found defects in the
rules they check:

* `quant/gate_two_questions.py` — a result answers one question, and its comparison
  domain is closed over the policy's dependencies. Eight cases, four of them negative
  controls (a domain that omits a dependency; a value from the other question family; one
  field holding two answers; an absent `answers` field). A companion script,
  `quant/mutate_two_questions.py`, deletes each mechanism in turn and requires the gate to
  go red; four mutants, four killed.
* `quant/gate_fresh_yes.py` — authority before the act: the answer is obtained during the
  attempt and bound to it, the holder is outside the acting system's restore, a withdrawal
  wins until the irreversible step, the counterparty is asked before a non-idempotent act,
  and indistinguishability means hold and record undecided rather than act. Eight cases,
  five mutants, all killed, after a reader of the six-case version found that binding only
  checked presence and that a hold was accepted without its reason.
* `quant/gate_vocab_crosswalk.py` — the four-value receiver adjudication used in one of
  our own projects mapped onto these results: `covers + insufficient` is a refusal,
  `cannot_decide` is not permission, and `stale` is not folded into `not evaluable`.
* `quant/gate_verdict_axes.py` — a decision is not a place to keep the strength of the
  evidence, the provenance of the authority, or whether the store could have been rolled
  back. Four axes, each single-valued: `decision`, `evidence_tier` (E0-E4, who produced
  it), `authority` (whose answer, and from which attempt), `restore_scope`. Fifteen checks,
  nine mutants, nine killed; every negative case is a defect earlier correspondents argued
  in prose, now impossible to state as a passing record. That the decision itself has four
  values follows the field: RATS/AR4SI partitions its claim space into five tiers and one
  of them is `incomplete` — value 1, evidence the verifier could not evaluate — which is
  precisely the value a three-value set has no room for; C2PA keeps `invalid`, `valid` and
  `trusted` apart for the same reason.
* `quant/gate_time_order.py` — "too late" is a three-place predicate: the order of the two
  events is established (`order_known`), the clock is not the acting system's own
  (`clock_source`), and the counterparty's account carries the counterparty's own time.
  Drop one and the honest answer is "ask", not "too late". Thirteen checks, eight mutants,
  eight killed, including the case where a lost receipt is read as lateness.
* `quant/gate_closure_basis.py` — closure has a speaker (`closure_basis`: both parties,
  unilateral declaration, a named timeout rule) and a rollback has a witness
  (`restore_witness`). A rollback that reached the holder, observed by anyone but the
  holder, leaves two histories the record cannot separate, and then the only honest decision
  is not-evaluable rather than a permission. Fourteen checks, nine mutants, nine killed.
* quant/gate_literal_compliance.py — the red team of the draft, written as records that
  satisfy the words and defeat the point: a constant binding value, a counterparty clock the
  acting party also operates, an order taken from the restorable log, a releaser calling its
  own irreversible act idempotent, a skipped SHOULD with no reason recorded, an outside
  receipt from a related runner, four dimensions with no policy named, an agreement
  acknowledged by a counterparty the acting party operates, an expiry rule written per act,
  and a mutant that removes nothing. Sixteen checks, twelve mutants, twelve killed.
* quant/gate_redteam_round2.py — the second red team: not words but machinery. A holder
  whose software the acting party patches; a consumed answer remembered in the restorable
  store (so a restore makes it live again); a contested withdrawal timed by the acting
  party; a counterparty assertion with no artefact; two counterparties disagreeing and one
  chosen; a silent policy rollback; independence asserted by the party being verified; the
  only copy of a contested record inside the accused's delete authority; a withdrawal landing
  between the used-marking and the step; mutants cut from a model rather than the artifact.
  Fourteen checks, ten mutants, ten killed.
* `quant/gate_half_clean.py` — one defect per record, everything else immaculate, and the
  rejection must name that defect and only that defect. Eighteen checks: ten single-defect,
  eight near-miss (a self clock with nothing contested; a counterparty store remembering
  consumption; exactly one copy outside the accused). Ten mutants, ten killed. This is the
  gate that stops "reject everything" from being mistaken for rigour.
* `quant/gate_r10_selfbite.py` — R10 aimed at this package first. Four of our own artifacts
  are audited as they stand on 2026-12-23, and all four fail: every copy lives in a store the
  operator can delete, and none carries an anchor the operator cannot withdraw. The self-audit
  is printed in the output, not softened: 0 of 4 conform. The passing case is the shape a fix
  must have, not a claim that the fix exists. Nine checks, five mutants, five killed.

Known gaps: two, both documented shortfalls of already-posted revisions rather than new
defects. They are printed and do not make the run red.

This is a self-run suite. It is not a conformance suite, not a certification, and no third
party has executed it against this repository. Where a case is expected to fail, it is
because the rule is meant to reject it, not because the implementation disagrees.
