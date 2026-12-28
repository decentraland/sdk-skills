# Regenerating the index

Part of the [Hypothesis Log contract](../hypothesis-log.md).

Regeneration is a full pass (glob, read every header, rewrite), so it runs at the events that batch
naturally, **never per park**:

- at **section close**, folded into the same write that saves the source document or note;
- at applicable stage pauses, and when preparing a registered-test handoff;
- on entry to registered testing, before choosing what to test;
- after each `dcl-prototype` verdict write-back.

Between rebuilds the experiment files may lead the table: the files are the truth, and a status quoted to
the owner derives from them. HTML follows the chosen document workflow.

**The pass:** glob `design/*/H*_*.md`, read each header block plus the verdict, sort by **cheapest killing
test** (the ladder arithmetic → desktop → mobile; tie-break by stage then number), and rewrite the table in
`design/hypothesis-log.md`:

| Columns |
|---|
| `ID` · `IF/THEN (falsifiable)` · `source section` · `cheapest killing test` · `status` · `verdict / date` · `tested on` |

Then check the invariants at every rebuild and report any break:

- every `[HYPOTHESIS]` marker in an existing linked design document or note resolves to a row;
- every row's linked source records the claim or, after a terminal verdict, **what is now known** within the
  [verdict limits](verdicts.md). For `— (standalone)`, the experiment file itself holds that record. A legacy
  pending-backfill entry may keep its recorded gap; it does not require creating a document.
