# Verdicts and ownership — `dcl-prototype`'s zone

Part of the [Hypothesis Log contract](../hypothesis-log.md). `dcl-gdd` reads this only to know what
it must not write.

When `dcl-prototype` closes an experiment, the **first line of `## Verdict` must be
machine-readable**:

```markdown
**Verdict:** validated — 5/6 testers completed 3 cycles unprompted · 2026-08-14 · tested on: desktop
```

(`validated`, `survived` or `failed`, one sentence of why, the date, the rung.) A `survived` verdict
must name **which claim survived** — the kill-check, never the criterion:

```markdown
**Verdict:** survived — kill-check held: <what> (owner self-test) · criterion not measured · <date> · tested on: <rung>
```

The index pulls `verdict / date` from this line; free-form detail goes below it.

**Limits:**

- A failed owner kill-check describes that check, person and build conditions, not all players or a proven
  cause. For `survived` and for a failed kill-check, keep the broader unmeasured claim open in the linked
  source, or in the standalone experiment itself.
- If a broken instrument prevents interpreting the pass, record an inconclusive attempt and keep it
  active/deferred; do not invent a terminal verdict. Fixing the instrument or testing a new version neither
  erases earlier observations nor permits moving their criterion after the fact.

## Ownership

- **`Tested on`** is created by `dcl-gdd` as `—` and **updated by `dcl-prototype`** once testing happens.
- **The linked source rewrite** after a `validated`/`survived`/`failed` verdict, when a source document or
  note exists, is **performed by `dcl-prototype`** (it holds the evidence), reporting what changed and
  where. State what is now known; for `survived`, scope the indicative mood exactly to the kill-check and
  leave the unmeasured criterion as `[HYPOTHESIS]` with its H-link. If the rewrite would *contradict* the
  design rather than refine it, raise the conflict — never rewrite silently. Trace the changed claim
  through dependent design sections, hypothesis files and implementation notes; update or reopen affected
  conclusions while keeping their evidence limits and history. After a substantial write-back offer the
  [focused pilot review](../stages-and-gates.md#focused-pilot-review) of the changed portion, merged with a
  coinciding gate or pause review; postponement never blocks progress or submission.
- **Index regeneration after a verdict write-back is `dcl-prototype`'s duty** ([index.md](index.md)).
- **Bare-idea entry:** when nothing is parked, `dcl-prototype` may create **one** experiment file per
  invocation, held to the four requirements in [parking.md](parking.md), and must say aloud that it did.
  `Source section` names the existing design document or note holding the claim, or reads
  `— (standalone)`. A standalone experiment needs no document or backfill; preserve legacy
  pending-backfill records as history.
