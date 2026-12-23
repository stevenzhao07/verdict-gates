# Reply template — four parts, in this order

Do not open with thanks. Open with what changed.

---

**1. The objection, in your words** — one line, so it is clear we read the same sentence.

**2. The case and its prediction** — the input, what the old code said, what is correct, and
the prediction we registered before changing anything. If the objection turned out to be
stronger than you put it, say that here, and say how.

**3. The result, with the command** — full suite, not one gate:

```
python quant/run_all.py
-> <N> gates, <M> assertions, <K> documented known gaps, ALL GREEN
```

Say plainly that this is author-run. Attach or link the test report rather than summarising
it; a reader who wants to check should not have to reconstruct numbers from prose.

**4. What we still cannot answer** — the part that is our gap, named before you are asked.
A reply with no fourth part reads as a claim of completeness.

Then the invitation, in one line and specific:

> Run it and tell us where it fails. If your case disagrees with our gate, send the case —
> we will register a prediction and add it, and if it turns the gate red we will publish that.

---

## Small rules

- Every link must be clickable in the recipient's client, and must resolve when opened
  without credentials. Test it before sending.
- One short form link per item, keep one full address that can be checked by hand.
- No sign-off typed by hand; it comes from the signature source, one block, identical across
  channels.
- Do not claim compatibility, conformance, or "the same as" on the strength of having read
  their document. Either we ran their material or we did not, and which one it was goes in the
  sentence.
