# The Brief — Pre-Registering the Verdict

The brief exists so the experiment can fail. It is written **before** the build, because the criterion
shapes the build: what to fake, what to observe, what not to make.

## Exploratory try

For an early toy or a sound/movement/look trial, agree only the playable interaction or impression to explore and the
build boundary, reusing the owner's request. No metric, threshold, H-file, `## Sessions` or index is required.

- **Note:** save the intent and build location in an existing dated note under `design/`, creating one only if needed.
  Keep the question, build/change, conditions, observations and limits together there, and save before a break.
- **Build** from [the build phase](../SKILL.md#2--build) and [minimal-build guidance](greybox-build.md). Record a smoke
  check before offering a pass, separate from human observations; if the owner asks to try immediately, hand it over and
  record smoke as skipped.
- **Adjust what the owner chooses.** Changes to layout, light, sound, density or an asset are normal exploration and need
  no new H-file. Park the previous direction if they switch. Clarify a real ambiguity, not every requested edit.
- **A preference after several changes** guides the next version without proving which change caused it. Offer a narrower
  comparison for a causal question; do not impose it.
- **End** with what they noticed and what remains unknown, not validated/survived/failed, and the owner's chosen next step:
  another adjustment, a pause, or a return to design. Save taste decisions with attribution; a GDD summary remains an
  observation. Apply the shared
  [write-back and pilot review](../../dcl-gdd/references/hypothesis-log/verdicts.md#ownership) to changed document claims.
- A later experiment earns its H-file under the parking contract, with a criterion agreed before its test; the earlier
  exploration stays separate evidence.

## The pre-registered pair

The Brief pre-registers **two lines**, judged unchanged at the end:

- **`Criterion (external):`** the agreed observable criterion and its failure condition. This is
  the claim's full test. In an owner-only experiment it usually stays unmeasured — measuring it takes players the owner
  does not have — and stays open in the experiment and any linked source as `[HYPOTHESIS]`.
- **`Kill-check (owner-testable):`** the part of the claim the owner can kill alone, by feel. The
  owner's impression is evidence about this pass, not about every player's response or the cause.
  A kill-check that holds writes `survived`; one that fails can write a failure of that check only,
  under the shared verdict limits.

> **If you cannot describe what failure looks like, it is still an assumption, not a hypothesis.**

Take the criterion from the header block; confirm ambiguous provenance with the owner.
Keep one primary claim. Supporting observations need not become separate experiments.

When a threshold is needed, agree it before the test and anchor it to the question and conditions:
how many of which players, within what time, with what instructions. Do not invent precision.

Example for a completion claim: *"4 of 5 first-time players complete three drop cycles unprompted
inside 5 minutes."* These numbers are not defaults, and completion does not prove enjoyment.
*"Players find it engaging"* needs an observable interpretation, not an arbitrary number.

If the header cannot support a test, clarify with the owner or offer an exploratory try.
Do not rewrite their hypothesis or invent a proxy to make your experiment easier.

## Sanity checks before you build anything

1. **Can this pass's criterion be observed?** Name the instrument for a measured outcome,
   or the action and neutral prompt for an owner kill-check. Do not substitute one for the other.
2. **Would a different result change what we do?** If both outcomes lead to the same next step, this
   is not the experiment worth running today.
3. **Is this the cheapest rung that could answer it?** [the-ladder.md](the-ladder.md). Arithmetic
   beats a build; a build beats a build on mobile. A question about whether chosen people
   understand or act on the promise may need [no build](the-ladder.md#0--before-a-build-audience-check).
4. **Does the criterion actually follow from the IF/THEN?** A criterion that could pass while the
   hypothesis is false measures the wrong thing. Check units, population and time window too;
   several input variables may feed one metric. For calculation-only tests apply
   [arithmetic evidence](../../dcl-gdd/references/hypothesis-log/arithmetic.md).

## The block

```markdown
## Brief

- **Criterion (external):** <agreed observable outcome; units/threshold where applicable>. Failure: <one sentence>.
- **Kill-check (owner-testable):** <the claim the owner can kill alone, by feel — one sentence>.
- **Rung:** paper/arithmetic / audience check / desktop Explorer / mobile — because <what this method can settle>
- **Who tests:** skill via MCP (mechanical smoke only) / the creator by hand (any *feel* verdict) /
  both — *recommended: both, MCP smoke first* ([the-ladder.md](the-ladder.md))
- **Who launches:** the creator via Creator Hub / the skill via the preview server — asked, never
  assumed ([the-ladder.md](the-ladder.md))
- **Real:** <the verb under test, and the timings that matter to it>
- **Faked:** <progression, economy, art, other players, persistence — whatever is not under test>
- **Instrumented:** <how the selected check is observed; future external measures may remain unmeasured>
- **Not building:** <the tempting things explicitly out of scope>
- **Sessions:** <who tests — for an early experiment usually the owner alone — and how long each pass>
- **Task given to the tester:** "<the exact words, goal only — never the solution>"
- **Collected per session:** <the metric, plus what to watch for>
- **Briefed:** <date>
```

`Task given to the tester` is written here and read aloud unchanged later. Writing it in the moment is
how hints leak in.

## Real, faked, not built

**Real** is the verb under test and everything its feel depends on: input path, timing windows,
collision, camera, feedback on the action. If the hypothesis is about *how something feels*, the thing
it feels through cannot be a stand-in.

**Faked** is everything else, and faking is a skill worth using aggressively: progression as a printed
number, economy as arithmetic on paper, other players as a second window or a scripted entity, art as
primitives, persistence as nothing at all.

**Not building** saves the week. Write down what you are tempted by: the menu, the score screen, the
second mechanic, the nicer model.

## When the brief changes mid-experiment

The build is expected to change between passes: fix the instrument and log what changed. The criterion is
fixed. If a build change genuinely invalidates it (the fix altered the very thing the number measured),
**return to the Brief step**: append the new pre-registration to `## Sessions`, marking from which session
it applies, leave the original criterion in `## Brief` untouched, and count the earlier sessions
separately.
