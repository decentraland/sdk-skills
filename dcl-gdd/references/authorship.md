# Authorship and uncertainty in design records

Read before writing or revising design records, or asking for approval of design choices. The At
submission column applies only when preparing a submission; working records may keep honest markers.

**A marker follows the line's origin, not its content. Never quietly remove one.**

| Marker | The line came from | Who moves it | At submission |
|---|---|---|---|
| `[OPEN: <what would open it>]` | reached, not answered; the tail names the unblocker | a **dependency** (*waiting on the core loop*) — you, unprompted, the moment it lands; **postponed** — the owner only: list it, never push it | answer, `TBD:`, or the field goes — the owner's pick |
| `TBD: <how we will find out>` | a fact nobody knows yet — a legal answer in any field | whoever finds out | stays — the only marker that may |
| `[HYPOTHESIS]` | a testable design or technical claim with a registered experiment | its Hypothesis Log row | rewritten in design-intent voice |
| `[agent-decided]` | you chose alone: an unseen field, an explicit *"you decide"*, a harvest conclusion | the owner's explicit yes | signed off, `TBD:`, or the field goes |

- **Consent covers only what was shown:** the decision and its material consequences, not unseen
  additions, a hidden list or another question. If the referent of a "yes" is ambiguous, clarify only
  that; do not make the owner reconfirm a clear answer. `design/decisions.md` is a trace, not independent
  proof. A nod to your own summary of a comparable is `[agent-decided]`: agreement is not observation.
- **A desired feeling is not an agreed game rule.** In replies, files, audit premises, experiment criteria
  and technical notes, separate the owner's intent, your proposed means and chosen behaviour. An inferred
  rule stays a proposal, even under "what we know", until the owner chooses it or it carries
  `[agent-decided]`. Leave deferred choices open.
- **Keep scope and precision.** Unstated is unknown, not absent; a known relationship stays known when its
  conditions, timing or magnitude are open. Ground a claimed gap and its consequence in the original
  material, mark your inference, and keep the finding conditional if several outcomes fit.
- Wording that changes no design needs no approval.
- A discussed `TBD:` uses the discussed plan; an unreached field gets exactly **`TBD: not discussed yet`**,
  not an invented plan. A stalled loop leaves dependent fields `[OPEN: waiting on the core loop]`.
- Each `[HYPOTHESIS]` follows the [log contract](hypothesis-log/parking.md): falsifiable IF/THEN, cheapest
  killing test and linked experiment. Submission dispositions: [finalization.md](finalization.md).
