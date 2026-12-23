# Rules: reasons, limits and examples

The numbered rules live in [SKILL.md](../SKILL.md); this file adds what the wording there leaves out. They are design
defaults for this planner/host, not universal HTN laws. Example paths are relative to the source scene's `src/examples/`
(`test/` paths to the scene itself) at the revision resolved through [module-reference.md](module-reference.md);
a consumer may have only an optional `reference/htn` snapshot.

## Rules that need one line

| Rule | Adds | Example |
|---|---|---|
| 1 Readable root | Lint's `max-branches` and `flat-root` are review prompts, not proof that a root is wrong | `stalker/stalker.domain` against `test/fixtures/reference/stalker_flat.domain` |
| 2 Fallback | Without one, a tick-driven root can spend its update budget replanning an empty or instant plan | `canon/bridge_troll/v1_priority.domain` |
| 5 Upkeep | In reactive priority branches it repeatedly cancels useful work. A claim/release the behaviour needs stays an action | `canon/door_helper/door_helper.domain` |
| 6 Reasons as facts | A replan during recovery must still see that recovery is needed. An `order-dependent` lint finding is informational until checked against intended priorities | `canon/bridge_troll/v5_combo_bug.domain` against `v5_tired.domain` |
| 7 Horizon | Mutating callterms write during search, and their writes survive failed branches | bridge troll's `v6_partial_plans`, Fetcher's `!perceive` then `&fetch`, commuter's deferred second trip |
| 8 Re-entry | Otherwise a toll is paid twice or a reservation taken again | `canon/classics/commuter.domain`, `canon/door_helper/door_helper.domain` |
| 10 Reuse | For a variant, shared task or role, exercise the changed reuse point ([composition.md](composition.md)) | `guard/guard_kit.domain`, `canon/service_bots/bot_base.domain` |
| 11 Recursion | A direct self-call against unchanged facts can reach `depth_exceeded`. A deferred loop still needs a host budget and actual progress, or it busy-loops | `canon/classics/hunter.domain` |
| 12 Vocabulary | A plausible primitive name does not mean the host implements it: read the executors and sensors. `unknown-primitive` needs a host profile; `fact-arity-mix` needs semantic review, not blind renaming | |
| 14 Two levels | Equal decisions on fixed worlds do not prove equal execution: compare outcomes under the same interruptions, contention, seeds and host schedule. Scripted visitors can miss states that randomized ones find | [restructure.md](restructure.md) |
| 15 Stable names | Users include tests, board labels, host code and trace consumers. The source demo reads behaviour names below the root, so an extra tier can change that lookup depth | |

## 3. Guard and bind entry facts

Bind a selected target/state once and pass it down: `canon/creatures/mouse.domain`, Stalker's `hear` tier.
Stalker's `hunt` tier deliberately declines when it cannot notice a visible target, so branch backtracking reaches the
next tier; its header and `test/npc/tiered-equivalence.test.ts` record that policy. A changed result under another
mode reveals a hidden dependency or confirms a documented one; it is not automatically a defect.

**Two separate search boundaries** (unlike arbitrary Prolog/SHOP backtracking):

- `mode.factsAndAxioms` tries bindings across later terms of the same condition. Once that condition selects a branch, it commits.
- `mode.branches` may try the next branch if the selected branch's task subtree fails.
- **Neither reopens the selected guard to choose a different target.** Put eligibility tests in the guard/axiom, or have
  the host publish eligible ranked candidates. Test an ineligible first candidate followed by an eligible one.
- A branch whose guard fails falls through in every mode. Confirm flags against the installed language guide.

## 9. Execution and replanning

**Update versus decision.** The host updates executors and facts; a new root decision is a separate operation. A
long-running action can span many updates, and a known sequence can contain several actions. Choose the horizon from
what is known, not the frame rate. A one-action plan or a decision each logical tick is valid when the host contract
calls for it; state what that tick means. In a review, report an unknown host schedule as a limit.

**When to replan:** relevant changed preconditions, higher-priority goals, failure or plan completion. Refresh facts
before root planning and deferred expansion.

**Deferred tasks.** `&task` resolves when execution reaches it, so the host/executor must publish actual results first,
including in the same update as primitive completion. Successful completion can advance the existing plan without a new
root; a failed deferred expansion needs recovery.

**`GuardAgent` triggers**

- Fact writes alone do not request a replan. Change the key returned by `syncFacts` or call `requestReplan`; keep
  unrelated clock/position changes out of the key.
- An equivalent candidate keeps the running step and its progress. A custom host must define its own adoption policy;
  for idle/wake handling see [host-scheduling.md](host-scheduling.md).
- **Arguments compare exactly:** passing a changing target position can turn every candidate into a replacement. Pass a
  stable target ID and let the executor read its live position, with invalidation checks so an unusable target is dropped.

**Throttle and budget**

- `requestReplan` is non-urgent by default. `replanThrottle` spaces pending non-urgent triggers; it does not schedule
  periodic checks. Where events are insufficient, the host schedules bounded periodic requests, which respect the throttle.
- Failure/completion bypass the throttle, but a shared `PlanBudget` can still defer their replans. It gates whole runs,
  not work already inside a run.
- Valid work continues while waiting. Executors or explicit validity checks must stop invalid work during a wait.

**Commitment policies** (compare costs/outcomes when claiming a benefit; examples `basics/storekeeper.domain`,
`canon/sentry_turret/sentry_turret.domain`)

- `!continue` with `continueTask` gives domain-controlled commitment. It still decomposes a candidate.
- An `activePlan` validator checks the running step every update in a separate runner, outside the planning budget.
  A rejection cancels invalid work and requests a budgeted root replan. If the root selects the rejected tail again,
  `active_plan_conflict` reports the disagreement and that step runs unchecked; accept only intended cases.

## 13. Independent expectations

An output copied into its own expected plan can pass while proving nothing, and a compiling, solvable model can still
express the wrong task. Derive after-execution conditions and forbidden outcomes from the request, not from method
comments or the emitted plan. A disabled/absent executor cannot establish an outcome. Invariants check consistent
worlds, not the correctness of test oracles. Do not break an ongoing fallback to manufacture `no_plan`.

Alongside positive cases, choose a counterexample that would expose a plausible wrong model, such as moving without
collecting the requested item or completing with an unpaid obligation. Match extra cases to the claim; a small domain
need not fill every row:

- **Target choice:** competing eligible targets and an ineligible first candidate; test stated ranking/ties.
- **Order independence:** permute fact rows when their order is not intended priority. For ranked sensor rows,
  assert the host ranking instead; an arbitrary alternate winner need not be a defect.
- **Reusable/variable-size tasks:** rename IDs, change bindings or try another object count where that is promised.
  Preserve world invariants and check semantic outcomes; require an exact plan only when its order matters.
- **Lifecycle:** reachable partial/completed states and meaningful impossible/irrelevant/cancelled exits, including
  obligations and affected teammates.

A one-fact or one-event change from a known case isolates a boundary. For a complex new behaviour, validate one
meaningful path before adding alternatives, keep its regression cases, and recheck shared assumptions after extending.
When claiming authoring reliability, compare matched fresh attempts and retain failures as evidence.

## 16. Cost and outcomes

- **Define outcomes, author/adaptation effort and runtime CPU/work measures before the first matched run**, and collect
  them together. Report outcomes with cost. Authoring time and a smaller decision tree do not establish lower runtime CPU.
- **Measure the whole host:** world updates, sensing/fact writes, upkeep, scheduling, root planning, deferred expansion
  and execution, with diagnostics where relevant. Record upkeep calls/time separately when decision counters omit them.
- Separate CPU from elapsed time; nested inclusive timers overlap and must not be added.
- Compare equal simulation horizons. For runs that stop at delivery, record frames, completed work and time-to-delivery
  before normalizing cost; raw CPU totals cover different workloads.
- Guard/condition reordering can change winning branches or bindings: treat it as a behaviour change unless independent
  comparisons establish equivalence.
- Query caching or spreading sensor work needs an explicit freshness/invalidation contract and a measured benefit.
- Use consumer `htn:measure` only when installed, or source measurements through the module guide. Keep warm-up, seeds,
  world size, Node/client versions and configuration. Repeat noisy wall-clock samples and state uncertainty.
- Node planning excludes real movement, rendering, raycasts and networking; check bursts and the target client before
  claiming frame budget or NPC capacity.
