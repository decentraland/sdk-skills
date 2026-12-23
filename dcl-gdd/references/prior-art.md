# Prior art — learn from existing games and implementations

Build a **usable library of mechanics and implementations for current and future transfers**: how they work,
why others chose them, where to inspect them, and what fits this game now or later. **The first playable is a
selection from the library, not its coverage limit**; judge coverage against the research request, within the
agreed focus and budget. Start from the owner's intended experience and player action, and reuse supplied
references. Before searching, read [research delivery](research-delivery.md).

## Offer and focus

**When:** as soon as there is a useful question, even before a core loop, and again at a meaningful milestone: a
new direction, a substantially changed loop, an important gap. Small clarifications are not a new offer. For a
named predecessor, use what the owner wants to keep and change; for a mix, what each influence contributes; for
an existing game, its current gaps. Hear more of a vague seed before proposing a large search.

**How:** one concise offer in terms of this game. Say what the pass would resolve, and what each depth adds:

- **Quick scan:** a bounded look at the most relevant leads for the current choice, with sources and clear
  gaps. Not a complete library.
- **Deep research:** a broader library of evidence, alternatives and promising future uses, with closer checks
  of strong findings. It takes more time and tokens, and multiple research agents add to that.

The owner can choose either or continue without a search. Give time or token estimates only when the setup and
comparable runs support them. Ask about a specific resource limit only when it would change the next action.
Do not repeat an unanswered offer, and keep a decline in effect without a changed question or owner request;
resume and small edits do not reset it.

**A direct request already chooses its scope:** proceed. Without a stated depth, use a proportionate, bounded
approach and state it; do not silently start a large multi-agent study. Record the depth with the question and
pass both to any researcher. A fresh search can beat extending an early pass whose assumptions no longer fit:
keep earlier findings with their context and mark which no longer apply.

Analogues also lead to communities. Before interpreting community material or recommending an audience, read
[acquisition](acquisition.md); offer an audience pass after relevant findings, not after every search.

## Map and revisit the search

**Map directions from the game's intent before following the first search results.** Choose those that fit, and
for each name the question it could answer:

- **Direct predecessors:** how the familiar actions and systems work together, including rules a short
  description hides, and variants that reveal a different solution.
- **Neighbouring games and genres:** how others solve a similar player problem. Search by the problem as well as
  the genre: coordinating under pressure, reading an agent's intention, speed against safety.
- **Developer accounts:** why a solution was chosen, what was tried or dropped, under which conditions.
- **Player practices and communities:** unusual strategies, mods, house rules, recurring wishes, workarounds. A
  wish alone is not demand.
- **Implementations:** repositories, examples and simulations where the behaviour can be inspected. A less
  similar game may still supply the useful logic.

Keep a small working map in the research notes, including unexplored leads; use it to give workers complementary
questions. When the question is how this concept could stand out, use
[concept exploration](interview-moves.md#explore-different-directions): look for contrasting solutions, and for an
unusual combination inspect accounts, practices and counterexamples for why it could fit or conflict. Missing
matches are not evidence of novelty or unmet demand.

**Distinguish going deeper from going wider.** Deeper when a promising finding lacks rules, implementation detail,
provenance or a transfer path. Wider when results repeat one design: change the player problem, genre, community
practice or source type. Several articles about the same design do not add another option.

**Check uneven coverage before stopping.** Compare the library with the request: which parts of the experience have
only one example? Which directions were never investigated? What was left out only because it belongs to a later
version? Distinguish not searched, inaccessible, a weak lead, and inspected but unfit. If closing a material gap
could improve a choice, name it and the benefit of one focused continuation. Respect the budget and the owner's
stopping point, and preserve remaining leads.

## Investigate what can transfer

Follow relevant leads beyond the first matches; depth need not be equal and there is no link quota.

- **Games and mechanics:** the action, response, cooperation or progression that matters. Separate observed play,
  the owner's experience and a source's description.
- **Design decisions:** first-hand talks, postmortems, articles and devlogs. Capture the goal, alternatives tried or
  dropped, observed results and the developer's explanation, with a locator. Compare audience, controls, player
  count, pace and production constraints: a matching failure mechanism can justify a cut before building, different
  conditions suggest an adaptation or a check. A dropped feature is not necessarily failed design; keep an unstated
  reason unknown.
- **Implementations:** follow the strongest candidate into the source that implements the behavior, its LICENSE and
  dependency/runtime manifest. Record the inspected revision, or say it was a moving branch. Read the actual terms
  and notices to retain, not a badge; check code and assets separately. Distinguish direct reuse, porting logic and
  design inspiration. Inspecting some files does not clear the whole repository for reuse; report uninspected parts
  and unknown terms.
- **DCL fit:** apply [platform-fit](platform-fit.md) to load-bearing adaptations and carry settled facts into worker
  briefs. Distinguish published releases, main and experimental examples from the installed version. Engine-specific
  code is not automatically an SDK7 component.

Open the sources behind important claims: a search snippet or remembered title is a lead. With unavailable tools or
sources, say what remains unchecked. For each consequential finding connect evidence to a proposed adaptation and its
limits, and keep those limits beside the claim in the GDD and final summary too. Before finishing, compare those
summaries with the inspected source, not your earlier paraphrase. When combining influences, check that their pacing,
controls, roles and rules fit together.

## Use and preserve the findings

- **Established patterns** can go to ordinary implementation once chosen. Use a focused hypothesis only when
  resolving an uncertainty would change a decision, or the owner wants it. Another game's success does not validate
  this game's feel or DCL transfer.
- **Record homes** ([contract](hypothesis-log/files.md#record-homes)): useful implications in `design/gdd.md`,
  separating source findings, your proposals and owner choices. Sources, locators, intended uses and reuse limits in
  the reference library, including material beyond the current playable. Give a substantial independent question its
  own linked research document, grouped by question, not by agent or source. Review-only leaves files unchanged.
- **Finish gameplay research with a concrete proposal** for the connected playable or the change to the current game,
  saved in the GDD when writes are allowed. Walk through one possible play: what the player does, the visible
  response, what carries between its parts, what ends or restarts it. Check that each step is possible from the
  previous state under your proposed rules (roles, positions, resources, outcomes) and repair contradictions first;
  this is a consistency check, not a playtest. Propose missing links as your choices, and preserve deferred
  decisions.
- Identify known solutions, adaptations and uncertainties that merit a focused test. A technical spike can precede
  the playable without replacing its scope. Carry sources and unresolved constraints into a
  [handoff](hypothesis-log/handoff.md). Research permission alone does not authorise a build.
