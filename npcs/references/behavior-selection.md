# Choose NPC behavior logic

Read this when selecting a controller, adding behavior variants, or separating NPC decisions from scene integration.
Use the game's actual tasks and a likely next change to explain the choice.

## Choose by the work

| Shape of the behavior | Useful starting point | What would justify another choice |
|---|---|---|
| Fixed path, click response or short scripted sequence | SDK system, or the NPC Smart Item for dialogue | Growing transition or recovery logic needs an explicit controller. |
| Named modes with clear transitions; quest or dialogue progress | FSM; HFSM when modes share transitions or actions | Repeated multi-step methods and related choices become easier to maintain as reusable tasks. |
| Shared multi-step goals with alternative methods, bound targets/items or resource coordination | HTN for reusable task decomposition | A reusable HFSM can also fit when its transitions stay clear; check tooling and host integration costs. |
| Durable game lifecycle plus flexible task execution | Hybrid: often HTN for goals, FSMs/executors for local actions | Keep one decision owner for each scope and define the events between them. |

- **Interruptions, many states or several NPCs alone do not select HTN.** A well-factored HFSM can share actions
  and recover from interruptions. Compare the expected extension in each design, including setup, debugging
  tools, recovery and maintenance. An installed HTN module only reduces setup cost.
- For an actual controller comparison, evaluate gameplay results, total runtime work/CPU and effort to add the
  same extension together from the first run. A small scoped edit needs no benchmark campaign.
- Recommend a controller with its concrete benefit, integration boundary, a test and a condition for revisiting it.
- **Keep quest states** such as `available → accepted → completed → rewarded` in explicit game-owned state
  or a transition graph, which owns reward and persistence rules. Dialogue reads that progress; HTN may choose
  how an NPC helps with the quest.
- **Utility scoring** is an optional ranking layer when several eligible tasks, targets or roles need a graded
  choice. Name who computes scores, what they mean and how valid work is retained. An FSM or HTN can consume
  the choice; the HTN module supplies no utility allocator.

## Check whether task composition helps

For a settlement, restocking a shop and repairing a station might both need `transport(item, destination)`.
A carrier walks with the item; a drone tows it; a mechanic can also repair. Model capabilities and temporary
readiness separately: being a mechanic does not mean having a tool or being available now. Keep the selected
item and recipient associated through the shared task. (A possible game-owned design, not a built-in schema.)

If the behavior is mainly a few mode transitions, an FSM/HFSM remains a useful solution. If shared methods,
capability alternatives and bound context drive the choice, load `htn-npcs` and read its `references/composition.md`.
If that skill is unavailable, say so and offer to install it before HTN implementation.

## Give each layer an owner

| Responsibility | Owner |
|---|---|
| Quest/order progress, inventory, authority, committed role assignments and exclusive claims | Game state and host/task lifecycle |
| Observations, capability/readiness changes and decision-relevant facts | Named sensors or game systems |
| Which task/method or role to propose; priorities and continuation rules | Chosen FSM/HFSM, HTN domain or scoped selector |
| Moving, interacting and reporting actual success/failure; cancellation | Game-owned action executors |
| Mesh/wearables, clip playback, sound and visible motion | Body/visual adapters driven by executors |

- Map semantic requests such as walk, carry or greet to the asset's clips and SDK operations. Keep playback
  progress when the same loop is requested again. Animation, sound and movement adapters can serve any controller.
- Respect [AvatarShape limits](avatar-shape-npcs.md) when choosing the body. AvatarShape needs game-owned
  adapters for HTN; integration is not automatic.
- Transform movement and rotation have one owner at a time (`SKILL.md`).
- To follow a target, bind its stable identity and read its current position in the movement executor; a moving
  target need not become a new task each frame.
- Define arrival, loss of target and blocked movement from actual observations. Choose retry or another task
  according to the cause and when that knowledge becomes stale.

## Cooperating NPCs

- Describe a role with its context, for example `hold gate(gateId, transportTaskId)` and
  `transport(caseId, destinationId, helperId)`. Name the assignment owner and how members report progress.
- Filter candidates for capability, availability, relevant knowledge and current validity before any ranking.
  Keep a useful assignment stable, and define when it becomes invalid or another assignment wins.
- The host arbitrates exclusive helpers/resources and claims them before competing work can take them.
- For success, interruption, failure, lost relevance or participant removal, identify who preserves, transfers
  or releases the obligation. Cleanup belongs to the owning lifecycle even if remaining plan steps are discarded;
  repeated or late cleanup must not release a newer owner's claim.
- A shared snapshot or several HTN agents is not a concurrent joint planner. Verify feature support before
  proposing utility allocation, effect simulation or automatic plan repair.
- Reuse the game's existing movement executor; for obstacle-aware ground routes, load `npc-navigation`.

For HTN implementation and shared-host stories, load `htn-npcs`, then read its
`references/module-reference.md` (Host contracts) and `references/composition.md`.

## Check the choice in the game

Set expected outcomes before running a scenario:

- Normal completion, partial work after interruption, an invalid target or failed action, and cleanup/re-entry
  where the task needs them.
- For variants, a new capability or task using the shared method.
- For groups, an ineligible candidate, contention and participant loss; verify useful progress and released
  obligations, not just absence of exceptions.

Check the real body/executor when claiming scene integration; headless controller tests do not prove visible motion.
Revisit the architecture when the next extension exposes duplicated policy, fragile recovery or measured cost.
