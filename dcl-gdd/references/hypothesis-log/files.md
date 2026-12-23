# Layout, IDs and statuses

Part of the [Hypothesis Log contract](../hypothesis-log.md).

## Layout on disk

```
<project folder>/design/            ← the scene repo when there is one; any folder will do
  gdd.md                                  ← working design maintained by dcl-gdd; proposal format only on that route
  gdd.html                                ← optional creative render; early concept + meaningful updates
  hypothesis-log.md                       ← generated log index — agent interface, never hand-edited, never submitted
  ideas.md                                ← append-only idea parking lot — dated, attributed, never judged on entry
  decisions.md                            ← append-only decision history: date · decision · why · owner call / agent call (incl. standing non-goals)
  references.md                           ← useful inspirations and their sources; create only when needed
  acquisition.md                          ← audience, arrival and growth groundwork; only when relevant work exists
  01-find-the-fun/
    H1-01-core-drop-fun_validated.md
    H1-02-pop-feel_active.md
    playtest-2026-08-12-notes.md          ← intermediate files park here too
  02-core-loop/
    H2-01-session-length_parked.md
  03-vertical-slice/
```

- Folders organise records; they do not require design stages. Create only the files the current work
  needs. The path is the session folder's `design/`; never hardcode it.
- **Reuse existing stage folders and IDs.** For standalone tests reuse an existing experiment folder; on
  empty disk use `01-experiments/` and `H1-*` IDs. A new folder beside existing stages takes the next
  unused numeric prefix and matching H-prefix. Never duplicate a prefix or renumber existing records.
- Keep this one-folder depth for the shared glob. Folders carry no status suffix and may also hold
  playtest notes, screenshots and raw data.

## Working direction

Both skills read this when orienting or resuming. General game design is the default; Creator Success
applies only when the owner's current request or saved intent selects it. A template, filename or old
proposal alone does not. Reuse project instructions and dated decisions before asking; ask one short
question only if ambiguity changes the next work.

- **Save** the direction (`general` / `Creator Success`), aim, `doc-only` if chosen, and a link to the
  active document in a dated `design/decisions.md` entry. Mark the general default as an agent call and the
  owner's selection as theirs. Reuse the entry until something changes, then append.
- **`doc-only`** means writing without builds, in either direction. An explicit owner request to build
  authorises that request; record its scope without silently changing the wider direction.
- **When the direction, genre or loop changes,** keep existing proposals, source material, test history,
  the target platform and still-applicable owner constraints. Update only what the change replaces, and
  surface a real conflict when it affects the next choice. Keep owner constraints distinct from technical
  findings and open dependencies ([platform fit](../platform-fit.md#check-the-action)).
- Carry the direction and its record into handoffs, independently of the next step.

## Shared working memory

### Working design

`dcl-gdd` keeps the current design in `design/gdd.md`, starting with the first supplied idea; a few lines
can be enough, and no separate request to create it is needed. Completing it is never a prerequisite for
play. Review-only leaves files unchanged.

- **Transfer the usable design** from supplied notes and plans, preserving meaning, authorship and open
  questions. Keep the originals; a link does not replace the imported design.
- **Include only what this game needs:** intended experience, what the player does and what happens, the
  current playable scope, and open questions that affect it. These are topics, not required headings.
  Preserve existing structure.
- **Separate, in the saved passage itself,** what the owner supplied from what you inferred or proposed.
  Keep proposed rules visibly proposed until chosen. Link later ideas and decision history.
- **An unresolved test question** stays beside the affected design, with a link to its trial or H-ID when
  one exists. Use [parking](parking.md) when it becomes a concrete test.
- **After a trial or on return from prototyping,** read its actual record and update the design with the
  observation, its conditions and what remains open. The trial keeps the detailed evidence; the design
  keeps its implication. Preserve an experiment's criterion and verdict ownership under
  [write-back](verdicts.md#ownership); a casual impression is not a verdict. If a result conflicts with an
  owner decision, surface that choice.

### Record homes

Keep each fact in its own home and link instead of duplicating history. Use `notes.md` only for context
with no suitable home.

- **GDD:** compact for concept review, from brief towards a ten-pager, not a fixed page quota. Detailed
  audience work belongs in `design/acquisition.md`
  ([acquisition](../acquisition.md#keep-a-separate-working-document)), full sources in the research
  library; the GDD keeps selected implications, consequential open questions and a link.
- **`decisions.md`:** for meaningful changes of direction, append what changed, whose choice it was, why
  (if known) and which earlier decision it replaces. Preserve the old entry. Do not invent a rationale or
  ask for one after every small tweak.
- **Tests:** keep a test's question, build/change, conditions, observations and limits together in its
  experiment record or exploratory note.
- **Pause or handoff:** save the current focus and next step in the active note, distinguishing an
  owner-chosen step, an agent suggestion and an outstanding check. On resume, a suggested or unchecked step
  is not an obligation. Maintain this yourself; it is not an owner questionnaire.

## Reference notes

When the owner supplies an inspiration, or research finds one useful to the design, save it in
`design/references.md` (reuse an existing list). It can be an image, video, sound, 3D model, animation,
code repository, developer account or a described mood.

- Keep the title, source URL or local path, a page/timestamp when useful, and what matters about it.
  Separate the owner's interest from your suggestion, and note rejected aspects so they are not offered
  again. Unknown provenance stays unknown.
- A reference does not approve a mechanic or grant rights to reuse its assets.
- Preserve supplied local attachments in the project's reference folder when permitted, not on temporary
  paths alone. For online material save links rather than downloading media.
- This is a growing library, not a pitch quota: keep useful sources beyond the two proposal comparables and
  group by purpose. Research and reuse follow [prior art](../prior-art.md).

## IDs and filenames

`H<stage>-<nn>-<slug>_<status>.md`

- Numbering is **per stage**, not global — a late find-the-fun experiment inserts as `H1-07` without
  renumbering anything.
- References anywhere (the log table, `design/gdd.md` prose, a handoff message) use the **stable ID**
  `H1-03`, resolved by glob. Renames never break a link.
- When a section holds more than one hypothesis, the marker itself carries the ID —
  `[HYPOTHESIS H1-03]` — so every marker resolves to exactly one row.
- **Slugs use hyphens only, never underscores** — the underscore is reserved as the status separator.
- **Statuses are resting states only:**

| Status | Meaning |
|---|---|
| `parked` | written down, not started. The state `dcl-gdd` creates. |
| `active` | an experiment is in flight |
| `validated` | the registered THEN held through measurement or a sufficient calculation under [arithmetic evidence](arithmetic.md), at the rung named in `tested on`. Name the method; conditional model output is not observed behaviour. Never awarded on an owner-feel self-test. |
| `survived` | terminal for the owner self-test: the **kill-check held under an owner self-test**; the criterion was not measured. This is the owner-*feel* outcome — not a funding milestone verdict. `survived` and `failed` are claims of different sizes, not two thresholds of one scale. |
| `failed` | the registered criterion or owner kill-check did not hold under the recorded conditions. Name which; a failed owner check does not settle the wider player claim. It stays in the log. |
| `deferred` | consciously skipped. Skipped experiments do **not** vanish. |

Transient states — briefed, built, tested-but-unjudged — live *inside* the file, not in its name.

- Re-testing on a higher rung **appends to the same file**; the ID and folder never move, and
  `tested on` records the new rung.
