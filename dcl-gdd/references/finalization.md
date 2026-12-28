# Finalization — finishing writing or preparing a submission

For general design, finish the requested writing, check changed claims against their sources, preserve open choices and
uncertainty, and link the saved document. Apply the [Focused pilot review](stages-and-gates.md#focused-pilot-review) when
due; the owner may postpone it. Stop there: finishing does not select the proposal route, require template cleanup or IP
declarations, or start a submission sign-off.

## Creator Success submission

Loaded from the proposal route's phase 3 when the owner is actually submitting, and on a finalized proposal for its closing
move. A request for a draft, or to stop asking questions, does not start this walk.

**An incomplete document with honest `TBD:`s can be submitted.** Do not require every section filled, hypothesis tested or
audit concern resolved. Name material open questions, distinguish document completeness from an actual programme condition,
and invent no eligibility requirements. "Leave the remaining choices open" can apply to the whole group: use `TBD:` with any
existing test plan, keep proposal history, and do not solicit approval for each gap.

1. **Header:** apply and save the [IP self-check](scope-and-evidence.md#ip-and-content-declaration--now-a-header-self-check)
   for the final names/materials; a rename or content change reopens only the affected part. For round and project status use
   known history under [funding and scope](funding-and-scope.md#application-and-delivery); unknown history stays `TBD:`.
2. **Edit the existing document;** do not regenerate it from the template. Build a missing summary from the recorded
   sections, separating existence, access and test results. A missing link does not negate a reported build, and a change is
   described only for the state it affects: leave other state undecided rather than defaulting it to absent. Cleanup is not
   another design pass.
3. **Remove the status banner and the working markers** with the table below. **None is ever silently unbracketed.** `TBD:`
   may stay; the checklist counts it as a green flag.
4. **Check hand-written passages** for leftover template material (the intro, italics, the Glossary, unused placeholders)
   against the template's deletion rule. The Hypothesis Log ships with the repo, never inside `design/gdd.md`
   ([hypothesis-log.md](hypothesis-log.md)).

| Marker | Disposition |
|---|---|
| `[HYPOTHESIS]` | Rewrite the claim in **design-intent voice**: *"the Sunday reset is the intended return hook"*. That describes a chosen but untested idea: if the owner left the choice undecided, keep the `TBD:` and its test plan. A claimed measurement without evidence becomes `TBD:`; an actual sourced result keeps its conditions and limits. Do not turn a target into an observation or erase a real observation during cleanup. The falsifiable prediction stays in the Hypothesis Log. |
| `[agent-decided]` | Needs an explicit owner yes: **grouped by section**, each shown in chat with the consequence it carries (not just a count or file link); one by one only for the ones that draw a hesitation. A plain "yes" to the visible group clears it; new additions are not covered. Unconfirmed: `TBD:` or the field goes. A blanket yes given ahead of the walk does not skip it: show the list first. |
| `[OPEN]` | The owner chooses per item: answer, `TBD:`, or the field goes. A dependency tail becomes the `TBD:` plan; postponed becomes `TBD: not discussed yet`. Delegation never unbrackets: on a *"you decide"*, pick `TBD:` or the deletion — an answer you invent yourself lands as `[agent-decided]` and joins that walk, never bare in the document. |

Open the agent-decided pass by saying what it is: **a sign-off that turns my choices into yours — not a test**, and no mark
against the document. Signing off does not turn research into an owner observation: a comparable they have played is not
evidence that they reported every row you researched. If you report counts, derive them from the file before/after and name
the unit (marker occurrences, lines or decisions); otherwise list the items without a total.

**Before reporting completion:**

- Check changed claims against their source: no lost or contradicted facts, and new negatives need an actual decision or
  evidence. Include affected hypothesis files and implementation notes, so the old assumption does not survive elsewhere.
- Verify the agreed round, IP status and requested constraints; keep prose English (except names/quotes).
- Check status lines against the action: editing prepares; sending needs a successful submission result.
- Apply the [Focused pilot review](stages-and-gates.md#focused-pilot-review) to specific passages in the GDD, audit and
  relevant technical notes, including the final summary and cleanup changes; reuse prior reviews of unchanged parts.
- At final sign-off, rebuild an existing HTML once after all Markdown edits, including titles and uncertainty, unless the
  owner opts out. If none exists, offer it once; do not override an earlier refusal.

**Then give a short meaning-level recap:** what changed for submission, the consequences of cuts or changed claims, and which
material questions remain open or untested. Link the document; do not paste it or start another approval round. If only
formatting changed, say that. Never announce completion before the writes succeed. A clean document is neither a validated
design nor a resolved application risk.

**The closing move.** Name unresolved application risks consistently with the audit, then say where the Markdown goes if they
choose to apply. Do not predict approval, never invent an application URL, and never say it was submitted, in chat or in the
files' status text, unless an actual submission succeeded. The render is never the submission.

*"The document is prepared in `design/gdd.md`; nothing has been sent. You can include it in
your scene repo and apply through the programme's form when you choose."*

Then the door: outside a document-only session, `dcl-prototype` on the parked hypotheses (phase 5) — *"From here: test the
parked claims one by one, or stop here — a finished document is a perfectly good end."* In a document-only session, the log
state and no invitation. Either way, **a finished document is a legitimate end.**

Hard rule 2 still binds whatever comes after (an implementation plan, extra artifacts, edits): one decision per message.
