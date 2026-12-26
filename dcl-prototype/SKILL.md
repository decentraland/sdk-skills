---
name: dcl-prototype
description: "Explore a Decentraland toy or test a design question: make a small playable SDK7 prototype, run an owner self-test or a registered experiment, and record what it does and does not establish. Use for an early sound, movement or look trial without a finished GDD; for a parked hypothesis, greybox, playtest, arithmetic check, pre-build audience check, mobile check or verdict. Pairs with dcl-gdd through its shared Hypothesis Log. Exploration needs no invented metric; registered experiments preserve their agreed criterion. Takes a hypothesis ID or resume. For playtest surveys and organizing test rounds, use scene-feedback."
---

# Game Prototyping in Decentraland

Explore **"what happens when we play it?"** through a playable idea or a focused experiment, and record what
was learned, including inconclusive results. Address **the design owner** in one voice, the same as `dcl-gdd`.

**Two modes:**

- **Exploration:** a toy or a sound/movement/look trial. No metric, H-ID, verdict or index; it keeps a dated
  note under `design/`. Route: [exploratory try](references/experiment-brief.md#exploratory-try).
- **Registered experiment:** a falsifiable claim with a criterion agreed before the build. Follows the
  numbered phases and every hard rule; rules 2, 7 and 8 apply only to it.

Records live under `design/`, shared with `dcl-gdd`. A standalone prototype needs no GDD; continuing a
`dcl-gdd` project preserves and updates its `design/gdd.md`. File conventions, statuses, ownership and verdict
format are fixed by the shared contract,
[../dcl-gdd/references/hypothesis-log.md](../dcl-gdd/references/hypothesis-log.md): install this skill alongside
`dcl-gdd` so it resolves, read it in phase 0, and never keep a second copy or diverge from it.

| Load | When |
|---|---|
| [bootstrap](references/bootstrap.md) | scene work: first setup, resume, or a refresh |
| [experiment-brief](references/experiment-brief.md) | an exploratory try, or phase 1 |
| [the-ladder](references/the-ladder.md) | choosing a rung, who tests and launches, the mobile QR pass, an audience check |
| [greybox-build](references/greybox-build.md) | building, preview lifecycle, instrumentation, what to fake |
| [level-design-playbook](references/level-design-playbook.md) | layout, camera clearance, navigation or spatial feel |
| [atmosphere-trials](references/atmosphere-trials.md) | mood, light or sound |
| [scene-resources](references/scene-resources.md) | missing models, materials, textures or sound |

## Hard rules

1. **One current focus.** Exploration can include successive build–play–adjust passes and owner-led changes of
   direction. For registered tests, run one experiment at a time; say which alternatives you left.
2. **For a registered experiment, the verdict criterion is pre-registered:** written in the Brief *before* the
   build starts and judged unchanged at the end. If a mid-experiment change genuinely invalidates it, return to
   the Brief with a new pre-registration recorded in `## Sessions` — never a silent edit.
3. **Build the smallest thing that keeps the experience meaningful.**
   - **Exploration, toy first:** the smallest connected interaction the owner can play with. One focus can need
     several mechanics, feedback and a space together: cut content and polish, not those connections. No full
     story or win state is required. A narrow trial fits when it better answers the question or the owner wants
     it; check its findings in the intended experience before generalising.
   - **Registered:** the least that can answer the claim. Placeholders for unrelated parts; the tested actions
     and the feedback needed to perceive them stay real.
   - **Creator Success milestone:** size it with
     [funding and scope](../dcl-gdd/references/funding-and-scope.md), within the studio's chosen time
     commitment. Simplify or reuse; do not prescribe unpaid work or recommend more funding merely to fit an
     oversized idea.
4. **Cheapest rung that can answer the question.** A hypothesis testable by
   [arithmetic](../dcl-gdd/references/hypothesis-log/arithmetic.md) must never reach a build untested; builds
   normally start on **desktop Explorer via Creator Hub**, then mobile where needed. Estimate from the existing
   setup; do not promise a fixed duration. An optional
   [audience check](references/the-ladder.md#0--before-a-build-audience-check) can ask chosen people before any
   build, never as a gate.
5. **Do not narrate the expected feel before a pass.** Say what to do, never what it should feel like — a
   narrated feeling gets found. The full no-hinting session discipline belongs to external testers, not to the
   owner self-test.
6. **Save meaningful evidence when it appears.** In a registered experiment: the Brief before building, smoke
   before the human pass, each pass with its conditions, amendments before the next pass, and the current state
   before any pause or stop. Keep debug chatter out. Rebuild the index at open, close or status change. New
   hypotheses, ideas and owner decisions go to their [homes](../dcl-gdd/references/hypothesis-log/parking.md)
   immediately, dated and attributed; inspirations to the
   [reference notes](../dcl-gdd/references/hypothesis-log/files.md#reference-notes).
7. **A failure is a result.** Never rescue a hypothesis by widening its criterion, adding testers until it passes,
   or explaining away a session. `failed` stays in the log and is worth as much as `validated`.
8. **In registered tests, you own `## Brief`, `## Sessions`, `## Verdict`** — plus `Tested on`, the file rename,
   the source-section rewrite and the index regeneration after a verdict. You do not touch the rest of the header
   block; if the IF/THEN is not falsifiable, raise it with the owner instead of rewriting it.

For every preview pass, including resume, reuse the open Explorer and hot reload; check the existing instance
before launching or restarting ([preview lifecycle](references/greybox-build.md#preview-lifecycle)).

For Creator Success testing, use the program's external-player protocol when supplied; it is not bundled here or
required for a standalone experiment. An owner self-test never completes funded V0.

## Phases

### 0 — Orient and pick

Read the saved [working direction](../dcl-gdd/references/hypothesis-log/files.md#working-direction), including any
doc-only boundary, in the scene repo's `design/`. Resume the current note or experiment before choosing new work,
preserving [next-step ownership](../dcl-gdd/references/hypothesis-log/files.md#shared-working-memory). For scene
work, follow the [bootstrap and resume checks](references/bootstrap.md); skip setup for paper/math.

If the owner wants to try an unfinished idea without an agreed criterion, take the exploratory route instead of
the steps below. An existing experiment keeps its record and criterion; explicitly defer it if the owner switches.

**Registered tests: resume before you pick.** Glob `design/*/H*_*.md` and read the header blocks. An `_active` file
names its phase:

| The file has | Resume at |
|---|---|
| `## Brief` empty | 1 — Brief |
| Brief written, `## Sessions` empty | 2 — Build (skip to 3 if the scene already runs) |
| Sessions contain smoke, amendments or passes, no verdict | Resume the recorded next step; smoke alone is not a human pass |
| Sessions closed, no verdict line | 4 — Verdict |

Otherwise **pick one**: order by cheapest killing test, then, within a cost band, take the one that kills the most
design if it turns out false.

If nothing is parked, you may create **one** experiment file per invocation under the contract's four requirements,
and you must say aloud that you did. `Source section` names an existing design document or note, or reads
`— (standalone)`.

Close the phase by naming the pick, its rung and its cost in one sentence, and getting a yes. If the owner picks
something a cheaper test could kill first, say so once — then do what they chose.

### 1 — Brief

Rename `_parked` → `_active`, then write `## Brief` per
[references/experiment-brief.md](references/experiment-brief.md). It carries the pre-registered pair —
`Criterion (external):` and `Kill-check (owner-testable):` — plus who tests and who launches, the rung and why, what
gets faked, what gets instrumented, and what is deliberately **not** built. It is finished when another person could
run the procedure and interpret the same recorded evidence consistently.

### 2 — Build

Greybox on the rung the brief chose: [references/greybox-build.md](references/greybox-build.md).

- Greybox geometry goes through the Creator Hub MCP or the scene file; code-spawned geometry only as the owner's
  explicit choice, per the build guidance.
- **Never write SDK7 API from memory:** use `sdk-skills` for APIs and `sdk7-test-scenes` for mechanics. If neither is
  available and installation is declined or fails (ask the owner before installing), say so, use official SDK7 docs via
  the [capability index](../dcl-gdd/references/platform/dcl-capability-links.md) and mark the code as built from docs
  with no verified reference.
- **Make the selected check observable.** A measured criterion needs its instrument; an owner-only pass needs the
  action and feedback for its kill-check, not instrumentation for a future external test.
- If a registered build outgrows the brief, resolve the scope before continuing.

### 3 — Playtest

**The phase does not open until a smoke line exists in `## Sessions`.** Three sources count: an agent MCP run, an agent
manual dry-run (any transport), or an owner dry-run explicitly recorded as smoke. This gate binds your initiative, never
the owner's request — "give it to me now" is honoured immediately: hand the build over and write `smoke: skipped at owner
request`. Without a smoke line, later debug passes read as playtest sessions.

**The owner self-tests** for a feel verdict. Fix the instrument between passes and log what changed between which passes,
or they stop being comparable; the criterion does not move. Stop early when the answer is already unambiguous: a clean
kill after two passes is a result.

**Solo-enjoyment claims:** run the intended lone-arrival condition, not a group test or a winability check, and note
whether earlier players' traces were present. Observe the action and its response; let the tester describe what drew them
to continue or stop. Do not add bots or another game to make the test pass. Group success does not validate the solo
claim.

### 4 — Verdict

Judge against the brief, unchanged. A preferred version does not isolate which change caused it
([claim-to-evidence limits](../dcl-gdd/references/scope-and-evidence.md#why-playable-evidence-outranks-everything-written)).

- **`validated`** — the registered criterion held through measurement or a sufficient calculation; name which. Never
  awarded on an owner-feel self-test.
- **`survived`** — the kill-check held under an owner self-test; the criterion was not measured.
- **`failed`** — the criterion or the kill-check did not hold. Name which.

If evidence cannot settle the registered criterion, record the attempt and gap in Sessions, keep the source claim open and
the experiment nonterminal (active, or deferred if postponed). The owner kill-check can still support its narrower
survived/failed result.

Then write back, under the [verdict limits and ownership](../dcl-gdd/references/hypothesis-log/verdicts.md), in this order:

1. `## Verdict` — first line machine-readable, exactly as the contract specifies. A `survived` verdict names *which claim*
   survived: `**Verdict:** survived — kill-check held: <what> (owner self-test) · criterion not measured · <date> ·
   tested on: <rung>`.
2. `Tested on` — the rung that was actually used.
3. Rename the file `_validated` / `_survived` / `_failed`. A **mobile-sensitive** hypothesis closed on desktop keeps its
   terminal suffix; the index renders *… — mobile pending*.
4. Update the **existing linked source**, if any, to state what is now known, and report what you changed and where. For
   `survived`, only the kill-check moves to the indicative; the unmeasured criterion stays `[HYPOTHESIS]` with its H-link.
   If the rewrite would *contradict* the design, raise the conflict instead.
5. Regenerate the Hypothesis Log index (`design/hypothesis-log.md`). A verdict does not require an HTML render.

### 5 — Hand off

Close with the result, remaining uncertainty and the owner's chosen next step, distinguishing your suggestion from their
choice: another experiment, an adjustment, a pause or design work with `dcl-gdd`. No next H-ID or document is compulsory.
For a transition in either direction, follow the shared
[handoff](../dcl-gdd/references/hypothesis-log/handoff.md).

## Escape hatches

Honour all of these immediately, without arguing. In exploration, skip/stop saves the current build, observations and
remaining question in its note, without a deferred hypothesis or a verdict. For registered tests:

| Owner says | You |
|---|---|
| **"just build it"** | exploratory route if no criterion is agreed; an existing experiment keeps its criterion and history |
| **"skip the playtest"** | say what the verdict is then worth, and either mark `_deferred` or record the owner self-test (`survived` if the kill-check held, `failed` if not, never `validated`) with `tested on` set honestly |
| **"we already know this"** | mark `_deferred` with the reason — skipped experiments never vanish |
| **"stop"** | write the current phase to the file, leave it `_active`, and say in one line where to resume |
