# Verdict gates

New here: `TRY-IT.md` (three doors, five minutes). How the gates get built from other
people's objections: `PLAYBOOK.md`. The objections themselves, each one run: 
`python review/objections/run_objections.py`.

Thirty-one gates over a small set of agent-evidence drafts. No login, no network, no
third-party packages.

    python quant/run_all.py          # one line per gate, one verdict, one receipt
    python quant/run_all.py --full   # also print each gate's own output

The gate count is the only count this README states. The assertion count differs between
this package and the maintainer's working copy, because four checks in `redteam/cite_gate.py`
need archives that are not distributed here and are declared as known gaps instead of being
quietly skipped. Quote the number your own clone prints, not ours.

## Changes on the night of 2026-12-23, and who found them

Each of these four was a defect named by a correspondent, not by us. The name is here because
the defect is theirs.

* **Roel Schuurkes — onset vs report.** `gate_too_late.py` asked whether somebody told us the
  step was irreversible, never *when* it became irreversible. A report at 10:04 is compatible
  with onset at 10:01 and with onset at 10:03; the withdrawal arrived at 10:02 and those are
  different verdicts. `TOO_LATE` now needs an onset interval (`became_irreversible`), not a
  report time. A record carrying only the report time is `ASK`, and that retired one of our
  own previously passing cases, which is now case R1.
* **Roel Schuurkes — observation identity.** Replacing the cancellable observation with a
  second copy of the irreversible one preserved the count and still returned `TOO_LATE`.
  `gate_contradiction.py` now compares observation identities, so one observation recorded
  twice is a defect (`one_observation_recorded_twice`) rather than two witnesses.
* **Chris Hopley — three folds, actually three.** `pit_held_by/pit_held_by.py` listed three
  deliberately wrong verifiers in a letter and ran one of them. All three now exist as separate
  modes (`fold_held_to_absent`, `fold_held_to_present`, `fold_missing_to_present`) and each must
  be caught by at least one case; a fold with no catching case is reported as unexercised.
* **Deonté O'dell Watts — the receiver is not in the artefact.**
  `quant/gate_receiver_authority.py` implements the falsifier he supplied: the same receipt
  bytes given to two receivers, one with independently established successor authority and one
  without, must not yield the same present decision. It also keeps unknown authority, a
  demonstrated conflict, an invalid binding and an adopted producer decision as four different
  findings, and refuses a stated final reliance that does not carry the four recomputable
  columns.

The suite covers: section structure, citation discipline, point-in-time questions,
competitor matrix, crosswalk, anchoring, field policy, closed vocabulary, examples,
references, two questions (coverage vs sufficiency), authority before the act, and the
crosswalk between this work and a four-value receiver adjudication, the separation of a
verdict into four axes, the three-place predicate behind "too late", and closure basis with
restore witness.

Fifteen of the gates are new and were written after correspondents found defects in the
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
* `quant/gate_too_late.py` — "too late" is a claim about the counterparty's state, so it may be
  concluded only from a signed counterparty observation, bound to this attempt and this order,
  reporting the step irreversible, ordering strictly after the withdrawal on clocks with a
  common basis. Missing, mismatched, unsigned, simultaneous, incomparable or pending all come
  out ASK; a transfer still cancellable at the counterparty comes out NOT_TOO_LATE, which is a
  definite no rather than uncertainty. Twelve checks, eight mutants, eight killed. It exists
  because two readers named the same defect on the same day, from opposite directions: one's
  own used-marker cannot establish another party's cancellation boundary.
* `quant/gate_undetectable_restore.py` — the question of what tells a system that two histories
  are indistinguishable when the trace of the loss was lost too. It cannot, from inside; so the
  scheme must not ask it to detect loss. Release must depend on a value the restore cannot
  produce, and a clean-history claim made from a store that could have been erased is
  NOT_EVALUABLE rather than evidence. Nine checks, four mutants, four killed.
* `quant/gate_redteam_round3.py` — the attacks that follow from accepting today's two new
  clauses and satisfying them cheaply: we sign the counterparty's observation with a key we
  hold; we choose after the fact which attempt it belongs to; the "common clock basis" is ours;
  we ask only after the withdrawal arrived; two observations contradict and the convenient one
  is recorded; the value outside the restore is one we can mint, or one we reuse; the clean
  history is read after a restore we performed; the sequence expectation is nominal and never
  updated, so it can never fail. The tenth is aimed at our own position: NOT_EVALUABLE forever,
  presented as caution rather than as paralysis. Thirteen checks, ten mutants, ten killed.
* `quant/gate_binding.py` — freshness is necessary and not sufficient. A fresh answer with a
  live nonce can still be bound to another order, another scope or tenant, another action
  digest, or an earlier attempt, and all four pass a freshness check. Seven checks, six
  mutants, six killed. The case is a correspondent's; the defect class is the one we had
  tested only at the level of the attempt, because that was the case we were given.
* `quant/gate_effect_memory.py` — after dispatch, a prior attempt's effect is not this
  attempt's commit, a late-appearing effect is not a final state, and a later "complete"
  inventory may not erase an effect already seen. Completeness must be claimed with its
  coverage; without that, "the inventory is complete" is an adjective and every omitted effect
  disappears. Six checks, four mutants, four killed.
* `quant/gate_contradiction.py` — once the record can hold a set of counterparty observations,
  every cheap way to turn a disagreement into a decision gets tried in order: keep only the
  convenient observation; record the conflict as a decision; resolve by count, as if observations
  were votes; resolve by recency when the newest clock is ours; resolve because one source is
  authoritative under a policy we wrote. None of the five is a resolution. Eight checks, five
  mutants, five killed.

`review/uibc-core-scc/` — the SCC-01..15 table a reviewer asked for, shipped with the manifest it
was counted from, the raw suite output of the run, per-file SHA-256, and four named gaps. The table
is pinned to one revision and validated by `quant/gate_evidence_separation.py` before it is written,
so a row that collapses "we have no artifact" into a result fails the build. Two obligations have a
real counterpart, six are shaped with a different object, seven are holes in our schema and are
recorded as such rather than as failures. It is not an endorsement by that reviewer and no
independent reproduction is claimed.

Known gaps: in this package, six — the two documented shortfalls of already-posted revisions, plus
four checks in `redteam/cite_gate.py` whose external archive directory is not bundled. Those four are
declared gaps rather than silent passes, which is why the packaged run reports 29 gates and 424
assertions and a maintainer working copy with the archive present reports 427 and two. If you are
quoting a number, quote the one your own clone prints; that is the only one this repository stands
behind for a reader who has not seen anything else.

This is a self-run suite. It is not a conformance suite and not a certification. One scoped
third-party replay exists and is described exactly: on 2026-12-23 an outside reader reran
`gate_fresh_yes.py` at commit d541de8 on Linux / Python 3.13.5, all eight cases passed and all
five mutations were detected, and reported that disabling nonce matching alone changed zero
simulated payments to one. That covers one gate at one commit. It is not a replay of this
suite and not a conformance finding for the drafts. Where a case is expected to fail, it is
because the rule is meant to reject it, not because the implementation disagrees.
