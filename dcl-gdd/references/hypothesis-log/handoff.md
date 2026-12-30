# Handoff: scope and vehicle

Part of the [Hypothesis Log contract](../hypothesis-log.md), shared with `dcl-prototype`: both skills use
this when moving into prototyping.

## Scope

- **Offer the right size.** For an unfinished idea the owner wants to play with, a small connected toy that
  keeps the playable action and the feedback needed to understand its outcome together. A focused test when
  it better answers a specific question. Respect the owner's chosen scope. Exploration needs neither a
  finished GDD nor an invented metric; use an H-ID and agreed criterion only for a registered experiment.
- **Carry** the saved [working direction](files.md#working-direction), intent, requested action, build
  boundary and existing record, plus the question that motivated the try and what the owner has left open.
  Pass applicable platform findings with their sources as inputs, separate from the question being tested
  ([platform reuse](../platform-fit.md#reuse-the-platform-answer-before-researching-it-again)).
- **Preparing a test or its handoff does not authorise building or running it.** Keep the current action
  and any hold in the saved next step and in the receiving prompt; moving sessions does not lift a hold.
  When the owner does request execution, carry that scope without asking again.
- For a registered test, [rebuild the index and check source links](index.md) before sending it.
- **On return,** use the actual trial record to update the [working design](files.md#working-design). An
  exploratory note complements that design; it does not replace it or a registered experiment.

## Vehicle

Reuse the established session and folder. Ask about the vehicle only if unclear or changing, with a
recommendation:

1. **A separate session** (*recommended for a real build*) — the owner opens a new window in the
   same folder and pastes a bootstrap prompt that you produce. Keep it short; the files are the
   shared state, three lines suffice:

   > Working folder: `<folder>`. Use `<available prototype skill or chosen build/test workflow>` for `<interaction or H-ID>`: `<requested action and any hold>`.
   > Current record: `<existing design file>`. Keep: `<working direction, intent and agreed build boundary>`.

   Save current intent and decisions before the move; link existing records rather than duplicating them.
2. **This session** — fine for paper/arithmetic experiments, or while the session is still light.
3. **A sub-agent** — *not recommended*: playtesting is interactive, and the owner cannot feel a
   build through a sub-agent. Acceptable only for non-interactive experiments (pure arithmetic or
   paper). This is about the owner feeling a build; agents checking built flows, fixes and
   regressions in-world is a different job (**scene-testing**).
