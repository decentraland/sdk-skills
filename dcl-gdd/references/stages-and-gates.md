# Stages, Gates and the Spiral

The stages, gates and scheduled render offers belong to the Creator Success proposal route. Shared with general
design: the **Focused pilot review**, on its triggers, and **The `.html` render**, on request.

## Two axes, one spiral

One turn of the proposal's spiral: the document poses falsifiable IF/THEN hypotheses → the cheapest experiment that
could kill them runs → verdicts flow back into the log and rewrite the sections that made the claims → the document
leaps a gate and the prototype graduates a rung.

**Escalation discipline.** Each rung costs more than the last, so it must answer costlier questions. Never spend a
vertical slice answering a one-pager question. A hypothesis testable on paper must not survive untested to the slice.

## The three document stages

One `design/gdd.md` grows through all three; what changes is how much of the template is real. A readable concept can be
rendered before its experimental gate.

| Stage | Aligned prototype rung | Sections that must be real | The gate question |
|---|---|---|---|
| **1 · Concept one-pager** | find the fun | §1 promise · §3 with the verb and **a coherent intended loop, with unresolved beats named** (arrival and outcome included) — loop *measurements* wait for stage 2 · §2 first minutes (rough) · §7 world in 2 sentences + the visual signature · §8 comparables | Is there a game here at all — is the verb fun? |
| **2 · Pitch** | core loop playable | the loop *measurements* completed · + §4 in full · §5 social · §8 audience rows · §9 as a skeleton · §0 TL;DR (§0 minus the stage-3 fields below) | Would this hold a player past Day 1? |
| **3 · Short GDD** | vertical slice* | everything, including §6 mobile · §9 in full with the live-ops block (the template's "What keeps the experience changing after launch") · the header table and §0 (IP self-check, deployment target, requested round) | Is this fundable, and can this team build it? |

\* A vertical slice is not required before applying. Funded V0 has its own agreed slice scope; see
[funding and scope](funding-and-scope.md). `03-vertical-slice/` is created only when needed.

- Sections not yet in scope are **absent from the grown document**, never filled with guesses
  ([growing-document model](creator-success.md)). Say which stage the document is at when you announce the
  classification in phase 0; read a resumed document's stage off what is actually written.
- **The stage bounds the agent, not the owner** (hard rule 8): steps past the stage's set are announced as out of scope
  rather than asked. In document-only, once the stage's set is written and the one sanctioned offer is declined, the
  interview continues into the next set ([doc-only.md](doc-only.md)).
- **At stage 1 the only retention theory required is fun itself.** The next-day (D1) sentence and return hooks (§4)
  belong to stage 2, and stay hypotheses without a playtest. The reviewer's weighting of return theory applies to the
  *submitted* GDD.
- **Stage 1 cannot close on words:** *is the verb fun?* is answered by a playable
  ([scope-and-evidence.md](scope-and-evidence.md)). To the owner it is *"let's make it provable — a small greybox would
  give us something to link"*. In doc-only, do not wait for proof to continue.
- **Owner self-tests are an early experiment, not a funding gate.** A kill-check that holds writes `survived`; it
  establishes neither player validation nor completion of funded V0, whose agreed slice is built and playtested with
  Creator Success. Do not postpone player testing to V1 by rule.

## Gates are soft

- A stage closes when **nothing worth testing remains at that level**: a judgment call, not a counter. Say why you think
  so, and let the owner overrule.
- The owner may skip forward at any time. Skipped experiments become `deferred` in the log; they do not vanish.
- Never block on completeness ([scope-and-evidence.md](scope-and-evidence.md)).

## What happens at a gate

1. [Regenerate the Hypothesis Log index](hypothesis-log/index.md).
2. Check that every `validated` / `survived` / `failed` verdict has already rewritten its source section.
3. Apply the HTML offer/update rules below; crossing a gate does not itself authorize a render.
4. Apply the focused pilot review below. Say what just became solid and what is worth designing next, and offer the
   natural pause: everything is saved, and resuming lands exactly here.
5. **If this game's repo exists**, report harvest coverage against the stage table in one line and offer it: *"concept
   stage closed — Player Promise and Core Loop are real; Why Players Come Back, Social by Design and the audience fields
   aren't written yet; about five minutes of pulling from your repo would fill some. Want it?"* Declining blocks nothing.
6. Closing the **core-loop stage** adds one check: offer the **mobile QR pass** (~5 min — Creator Hub → **Play** → **Play
   Options** → **Show QR Code for Mobile**). Record the answer, never force it; document-only suppresses this offer.

### Focused pilot review

After your own source checks, ask the owner to read the saved, completed or changed portion:

- **Triggers:** before a substantial planned break after meaningful work, and after a major concept/scope rewrite. In the
  proposal also at each stage gate and at submission (including the final summary and cleanup changes). Merge coinciding
  triggers. Not after every question, brief pause or unchanged resume; if the owner left before the check, offer it on
  return.
- **Ask** up to three focused questions linked to specific passages, never a generic "looks good?". Explain once that this
  beta can misstate facts and conclusions.

1. **Your decisions and facts:** did anything you said disappear, or did I add a decision or unsupported fact? Include
   negative claims ("nothing exists/built"), build/test status and assertions that materials are original or cleared for
   use.
2. **Evidence and explanations:** did an "if", imagined episode or hypothesis become an observed result? Did a possible
   explanation become a proven cause, or acquire invented test conditions?
3. **Numbers and technical promises:** do conclusions follow from the inputs and their limits? Are platform capabilities,
   implementation effort or causes of technical errors unsupported? A correct caveat must also hold for the recipe or
   conclusion it qualifies.

- Check all three lenses yourself; omit a question only if that kind of claim is absent from this portion. Narrow the
  scope to keep it short, not the lenses.
- Do not ask the owner to certify unfamiliar technical or IP facts: flag uncertainty, research what you can, leave the
  rest open. Their agreement is not evidence of factual truth.
- Give the owner room to answer before your next question. They may correct, confirm or postpone; a skip never blocks
  progress or submission. Record the reviewed scope and response in `decisions.md`. A postponement is recorded with its
  scope as pending, not reviewed; on return, offer only that portion. Silence or an unrelated answer is not confirmation.
- Do not re-present reviewed, unchanged parts. Honest TBDs stay.

### The `.html` render

`.md` is the source of truth. `design/gdd.html` is a **disposable, free-form creative render** of it that you simply
rewrite. It cannot prove how playing feels: never delay a small playable test to polish the page.

**When**

- **General design:** on explicit request, using the source document's own structure.
- **Both routes, for an existing HTML:** refresh on request, at an agreed milestone, or once after all source edits at the
  requested concluding finalization, unless the owner opts out. An ordinary pause or edit triggers nothing.
- **Proposal, first offer:** when the concept is showable (promise, typical solo episode, loop, world/visual direction,
  useful comparables), before initiating detailed Retention/Social, including in doc-only. Missing details stay open. An
  earlier partial sketch is fine on request. Create after consent; declining delays nothing.
- **Proposal, updates:** offer at section close after a meaningful expansion (such as Retention or Social) or a major
  concept change. Record the offer/answer in `design/decisions.md`; after a decline, offer again only when the concept
  materially changes or another stage's set is ready. A request not to offer again persists.

**How**

- Self-contained: inline CSS, no JS frameworks, no build step, nothing loaded from the network (no remote scripts, fonts,
  images or embeds). HTML-escape any text quoted from sources or the owner.
- Start from [deck-shell.html](../assets/deck-shell.html) for navigation only; replace its sample content and style. Keep
  only pages supported by the source, and never fabricate a missing section:
  1. **Core:** player fantasy, core mechanic (input, response and choice), the shape of play and intended feel, through a
     typical moment for the intended solo or group experience. Show why the first action should feel good and, when
     repetition matters, what keeps it interesting. The proposal also shows its worthwhile solo moment. Use a lively visual
     sequence or diagram, not a checklist of labels, and keep the key untested question visible.
  2. **Retention,** when developed: why another visit is worthwhile and what remains to test.
  3. **Social,** when developed: how other people affect play; for the proposal, how friends improve the solo experience.
- Keep the core page independently readable, with later systems on their own pages. Give each text block or diagram a
  distinct job. Leave out later production detail and do not copy every GDD table.
- **Navigation:** one page at a time with ← / → native buttons, accessible Previous/Next page labels, page names and a
  current-page indicator; responsive layout. Scrolling within a page is fine; never shrink text or clip overflow to force
  a fit. Print all pages with page breaks and without controls. With JavaScript disabled, all content must remain
  readable. Verify navigation, narrow layout and print when a browser is available; otherwise disclose what was not
  checked.
- **Look:** game-specific colour, typography, spacing and inline SVG/CSS diagrams, following the author's mood rather than
  a universal template. Composition is yours; new mechanics, setting details and test results are not. Motion is optional
  and must respect reduced motion. No external service, image generation or bespoke asset is required.

**Truth**

- Stamp each render: *"Snapshot from <source path> · v<n> · <date>; Markdown may contain newer changes."* Do not edit it
  merely to mark it stale, use it as a factual source or call an older one current.
- When an update is agreed, sync all affected content, the core page included. Keep whether a claim is intended, untested,
  reported or measured: a shorter render may omit detail, never the uncertainty that changes its meaning.
- **For the proposal, it is never the submission.** Say so the first time: *"this one is for looking at and sharing;
  `design/gdd.md` is what goes in"*. At final sign-off, if no HTML exists, offer it once. A refusal never blocks submission.

## Where the program's rounds sit

Use [funding and scope](funding-and-scope.md) for the application, funded milestones, amounts and payment conditions.
Document stages and prototype rungs are not funding milestones, and this skill's heuristics are not eligibility rules.
