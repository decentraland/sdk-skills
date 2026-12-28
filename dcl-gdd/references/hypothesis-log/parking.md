# Parking — what earns a file, and where the rest goes

Part of the [Hypothesis Log contract](../hypothesis-log.md); hard-rule numbers refer to
`dcl-gdd`'s SKILL.md.

| What surfaced | Home |
|---|---|
| A falsifiable claim with a test and an agreed criterion | an experiment file (below) |
| The owner decided it, or a standing non-goal | `design/decisions.md` |
| A maybe, or unsure | `design/ideas.md`; `dcl-gdd` re-sorts on its next pass |
| A settled technical recipe, or a requested implementation plan | `design/implementation-notes.md` |
| A question whose criterion is still open | `TBD:` beside the affected design |

## Writing a hypothesis worth parking

Both directions use these records. Distinguish a test from an open-ended try: reuse the owner's stated
claim and criterion, and clarify an open criterion only when the requested test needs it. Exploration may
reveal a question worth testing; register the later test before running it, without relabelling the
earlier exploration.

`dcl-gdd` creates the file at park time. A row is only worth a file if all four exist:

1. **A falsifiable IF/THEN.** *"IF the drop cycle is 45 s, THEN 4 of 5 first-time players complete
   three cycles without being told what to do."* If you cannot describe what failure looks like, it is
   still an assumption: keep working on it or write it as `TBD:`.
2. **The source**, so a verdict knows where to return: the file and passage that holds the claim, including
   a design note when there is no GDD. Use `— (standalone)` only when the experiment is the claim's home.
3. **The cheapest test that could kill it.** This orders the whole log: arithmetic in the doc (only when
   [its inputs can settle the claim](arithmetic.md)) → desktop Explorer (via Creator Hub; estimate from the
   actual setup and dependencies) → mobile. A hypothesis testable by arithmetic must never survive untested
   to a vertical slice. Every rung is something the studio can run **before or during the build**: a claim
   whose only killing test is a live dashboard after launch needs a pre-launch line first, with the live
   metric as a second line at most.
4. **One observable criterion matching the IF/THEN** (the header's `Key metric`). A checkable yes/no can be
   enough; use a number only when the claim needs it. Preserve the owner's criterion, units and conditions.
   Do not add a frequency, threshold or proxy to make a file possible: an undecided criterion stays `TBD:`
   in the source section. A proposed criterion needs the owner's choice before parking; never label yours
   as theirs.

A cheap test may examine a necessary condition of a broader claim. Name that narrower claim and keep the
broader one unproven: understanding a cue does not establish the later behaviour, and a stated intention
does not settle future behavior. Use only known build/device conditions; proposing an Explorer test does
not mean the existing mock-up runs there.

**Mobile-sensitive:** mark the hypothesis when mobile is in the chosen scope and the claim depends on input,
performance or another device condition. The suffix still goes **terminal at the verdict** (`_validated` /
`_survived` / `_failed`); there is no special filename state. The generated index renders *… — mobile
pending* for any file with `Mobile-sensitive: yes` whose `Tested on` says only `desktop`, for as long as
that is true. Offer the mobile check (the QR pass, see the ladder) when relevant to the chosen target,
including at core-loop stage close when using stages; never force it.

## The header block you write

`dcl-gdd` writes only the header block and leaves the rest to `dcl-prototype`:

```markdown
# H1-02 · Pop feel

- **IF/THEN:** IF <the change> THEN <the observable, falsifiable outcome>
- **Source section:** <source file and passage, or — (standalone) if none>
- **Cheapest killing test:** <test that can settle this claim; known build/device conditions>
- **Key metric:** <chosen observable criterion, units and failure condition>
- **Mobile-sensitive:** yes / no
- **Tested on:** —
- **Parked:** 2026-08-07

## Brief
<!-- owned by dcl-prototype -->

## Sessions
<!-- owned by dcl-prototype -->

## Verdict
<!-- owned by dcl-prototype -->
```

Do not pre-fill the `dcl-prototype` sections, not even with placeholders beyond these comments.
The file's name, folder and status suffix follow [files.md](files.md).

## Not everything parks as a hypothesis

**`design/ideas.md`** takes raw ideas: a mechanic to try someday, a visual style, a mode that might be fun.
One line per idea, never judged on entry, writable by either skill at any moment. Date and author are
required, a tag only when it is obvious:

```markdown
- 2026-08-26 · <the idea, one line> · (owner|agent) [· tag: §4 / economy / look]
```

- Ideas cut for scope park here too, marked `· cut from §9 scope`: losing one costs more than one line.
- An idea graduates into a **taste decision** written into a section; into a **look-see** build ("make it
  visible, the owner judges by eye" — no metric, no criterion, not an experiment); or into an **experiment
  file**, once it makes a falsifiable claim.
- **Append-only.** Never edit or delete the original: add a dated line beneath it for graduation (`→ H1-04` /
  `→ §7 decision`) or correction (`superseded — see decisions.md <date>` or the H-file).

**`design/implementation-notes.md`** takes technical material the GDD never absorbs, written by either skill
the moment it exists: a **settled technical decision or recipe** (sound sync through the SDK, trigger
wiring, a data format, an anti-cheat scheme) or a **requested implementation plan** (the GDD translated into
buildable systems). The GDD keeps at most the design-facing sentence. An *unsettled* technical claim is not
a note yet: offer to park the plan there or take it to `dcl-prototype` now. Like this log, the file ships
with the repo but is no application requirement and no bar to quote at a creator.

**`design/decisions.md`** takes the one-line history while the section holds the *current truth*:
`date · decision · why · owner call / agent call`, append-only, newest first — `owner call` when they
chose, specialised, or answered your recommendation (a bare "yes" counts), `agent call` when the line would
carry `[agent-decided]`. Standing **non-goals** ("never X, because Y") live here as well. Verdict-driven
rewrites do *not* duplicate here: their trail is the Hypothesis Log.
