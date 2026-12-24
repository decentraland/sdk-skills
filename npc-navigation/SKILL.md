---
name: npc-navigation
description: "Build and debug ground pathfinding for Decentraland SDK7 NPCs. Use when NPCs need to walk around walls, get stuck, go to the wrong floor, or navigate changing levels, jumps, low passages, crowds, or server-owned routes. Covers navmesh baking, navcat, patched Detour, and route comparisons."
---

# NPC ground navigation

Start with the NPC's goal, body and level. Reuse an existing working navigator or a recipe from
the [Ground Navigation Lab](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/95,-11-ground-navigation).
The lab's [recipe finder](https://github.com/decentraland/sdk7-test-scenes/blob/main/scenes/95,-11-ground-navigation/README.md#find-your-recipe)
links to playable examples, code and blocked cases. Use the
[Creator Docs page](https://docs.decentraland.org/creator/tutorials-and-examples/gameplay-interaction/ground-navigation-lab)
to introduce the lab to a creator.

## Choose a recipe

| What the NPC needs to do | Start here |
| --- | --- |
| Follow a fixed route in a stable room | Use authored waypoints if they cover the required movement. Check that the body can follow each leg and what happens if a leg is blocked. |
| Find its own route around walls or to the right floor | [Install and bake](references/install-and-bake.md). Use navcat for a first JavaScript integration, or patched Detour for an existing Recast pipeline or a specific query. |
| Navigate relocated GLBs, a new level each round, a closing door, or holes that appear in a bridge | [Changing levels](references/changing-levels.md). Choose how updates reach navigation from the actual geometry and timing. |
| Jump, crouch, traverse a ladder or timed lift, or combine a route with HTN/HFSM | [Movement and traversal](references/movement-and-recovery.md#own-the-move). |
| Recover from a stuck NPC | [Movement and recovery](references/movement-and-recovery.md#recover-on-the-same-floor). Use a shared repair queue when several NPCs need route repair at once. |
| Keep opposing groups moving through a chokepoint | Start with local avoidance and the [Opposing groups comparison](https://github.com/decentraland/sdk7-test-scenes/blob/main/scenes/95,-11-ground-navigation/docs/performance.md#crowd-load-comparison). Test progress and body clearance with both groups. |
| Share NPC positions across players | [Choose who moves shared NPCs](references/movement-and-recovery.md#choose-who-moves-shared-npcs). Use server-owned movement when agreement matters to gameplay, or the game's existing peer ownership and handoff for a serverless scene. |
| Pick a backend, diagnose a wrong result, reproduce timings, or compare alternatives | [Verification and measurement](references/verification.md). |

Use `npcs` for the character body, dialogue and choice of behavior controller. Use `htn-npcs`
when the NPC needs task decomposition or cooperation. Ground navigation can be used with an
SDK system, FSM/HFSM, or an HTN executor. Free flight, gliding, swimming and vehicle steering
with turn-radius or final-pose constraints require their own movement model.

## Integrate and verify

1. **Inspect the receiving scene.** Find its SDK version, entry point, colliders, navigation
   dependencies, who writes NPC transforms and which client or server runs that code. Identify
   the intended floor or region, the body profile, what can change and how the NPC should
   respond if blocked. Reuse decisions already supplied by the creator.
2. **Choose the smallest usable recipe.** Name the parts to reuse, where the geometry comes
   from and which controller will move the NPC. If copying a kit, use one coherent source
   revision, keep its provenance and licenses, and wire it into the current entry point.
   Verify any required backend feature against the actual installed or copied API.
3. **Keep the destination and motion valid.** Preserve target identity and XYZ, including
   the floor, from selection through endpoint projection and arrival. Treat a partial corridor
   as incomplete. The copy-kit `route()` reports it as `unreachable`; inspect the
   lower-level query if you need to distinguish partial corridors. Give movement one writer
   and check accepted motion, support and
   clearance against current state. Only report arrival at the intended, supported destination.
4. **Prove the result.** Run the relevant positive route and a control that should refuse,
   reroute or wait. For dynamic geometry, invalidate the old path while the NPC is moving.
   For live integration, verify visible motion and collision behavior in the target Explorer
   or server/client setup. For an engine or optimization comparison, measure both on matching
   inputs. Report pass, failure and unverified environments with the source and reproduction steps.

When diagnosing a problem, locate the first stage that disagrees with the scene: bake input,
target selection, projection, corridor, or accepted movement. Keep the failing fixture and
check it again after the fix.
