# Verify, debug and compare

## Reproduce the smallest relevant failure

Pick a route from the [recipe bank](https://github.com/decentraland/sdk7-test-scenes/blob/main/scenes/95,-11-ground-navigation/docs/recipes.md)
and write the success and refusal criteria before running it. Use a known seed and named
event times. Compare requested goal and floor, projected endpoints and polygon refs,
corridor/path status, mesh revision, action phase, request/result ticks and the actual
accepted NPC pose. Record the first bad tick with the geometry, body profile, mask and
actor that owns the movement.

| Symptom or edge case | Check first |
| --- | --- |
| NPC arrives directly under its goal | Confirm zone or hit entity, raw XYZ, projection tolerance, destination polygon and final height all identify the same floor. Try targets sharing XZ and a miss that must preserve the previous target. |
| NPC gets stuck in a doorway it appears to fit | Compare bake radius, cell size, body shape and the actual collider sweep. Test both sides of the intended clearance threshold, against the same physical geometry. |
| Door shuts or bridge breaks between plan and movement | Hold before the invalid next step, invalidate the corridor and verify safe rerouting or refusal. For random damage, use separate seeds for a supported detour and for missing support at a start or goal. |
| Link succeeds on paper but the body clips, falls or overshoots | Observe entry/exit pose, landing support, motion and reservations. Compare one long tick to equivalent short updates. Spend its time budget and sweep each waypoint segment in order. Use the direct chord across two turns as the failing control. |
| NPC moves on stale time after a fullscreen UI closes | In the Lab's **Resume after fullscreen UI** recipe, use **Open Explorer map**. In your scene, reproduce this through its own map action. Require `OPENED` and matching open/close events for the UI and request. `WAS_ALREADY_OPEN` starts no owned session. Change a door while held, then replan on the current revision and cap the first resumed step so it avoids the gate. A missing event leaves the check unverified. |
| Two remote players occupy two landing pads | Use one observer and two distinct guests in the same realm. Compare physics-only and avatar-inclusive rays. Track pads by hit position and mask when remote IDs are shared or unavailable. Move one guest and verify the other pad stays blocked. Report one-guest smoke, deterministic duplicate-ID tests and live two-guest checks separately. |
| Several NPCs face each other or repair at once | Check progress, stalls, wait time, starvation, clearance and arrivals. Compare the same starts and update workload with and without the mitigation. |

[Floor selection](https://github.com/decentraland/sdk7-test-scenes/blob/main/scenes/95,-11-ground-navigation/docs/recipes.md#recipe-click-floor)
· [Scene UI resume](https://github.com/decentraland/sdk7-test-scenes/blob/main/scenes/95,-11-ground-navigation/docs/recipes.md#recipe-scene-resume)
· [Two turns in a long frame](https://github.com/decentraland/sdk7-test-scenes/blob/main/scenes/95,-11-ground-navigation/docs/recipes.md#recipe-long-frame)
· [Remote landing pads setup](https://github.com/decentraland/sdk7-test-scenes/blob/main/scenes/95,-11-ground-navigation/docs/lab.md#remote-landing-pads)

For the UI case, see `openExplorerUi` and `OpenExplorerUiResult` in
`{baseDir}/../scene-runtime/SKILL.md` under *openExplorerUi -- Open Explorer Panels*
and *openExplorerUiAndWait -- Wait Until the Panel Closes*.

For a live regression, preserve a failing and passing trace with stable actor/world keys,
request/result ticks and the geometry fingerprint. Remap runtime entity IDs to those keys
on replay and reject mismatched revisions. [Replay an Explorer trace](https://github.com/decentraland/sdk7-test-scenes/blob/main/scenes/95,-11-ground-navigation/docs/recipes.md#recipe-explorer-replay)

## Compare on matched inputs

Use the same geometry or fixture, requested agent profile, route set and seeds, and equivalent
effective bake settings, access filters and link policies. Check full, partial and unreachable
outcomes before comparing timings. Record route cost in gameplay terms such as distance,
weighted area cost or waits, and CPU time in milliseconds. Preserve the corridor and extracted
path when investigating differences; two routes can differ and both reach the goal safely.
Record engine/revision, target runtime and hardware, and the knobs that affect results.
Measure first open or bake, query and accepted movement separately. For dynamic edits, also
measure time from edit to usable replacement, peak work per tick, queue age and stale results.
For bursts and crowds preserve p95 and worst spikes alongside completion, clearance and stalls.

1. For the Lab comparison, open Ground Navigation Lab in the target Explorer. In that scene's
   own menu, select **Traversal tests → Two floors · navcat live**,
   then **Two floors · Detour live**. Require upper-floor arrival and isolated-platform rejection
   for each backend. Save the raw `[navmesh-two-floors]` events and compare elapsed open time
   and the same 64-query batch. Use separate fresh scene sessions for cold-open comparisons
   and label warmed runs. Record the client and build.
2. To compare your own geometry in Node, bake the same `surfaces.json` in each kit's separate
   `tools/` folder. Write one `routes.json` for that geometry, with scene-local XYZ
   starts and goals on the intended floors and expected `complete` or `unreachable` results.
   Include a route that should be refused. Run that same list against both meshes:

   ```sh
   node bake.mjs surfaces.json mesh.ts
   node measure.mjs ../src/navmesh/runtime.mjs mesh.ts routes.json
   ```

   The copy-kit report distinguishes `complete` and `unreachable`. For partial-corridor
   diagnostics, log the lower-level query status and refs. Use the
   [isolated live probe](https://github.com/decentraland/sdk7-test-scenes/blob/main/scenes/95,-11-ground-navigation/docs/performance.md#live-detour-probe)
   for repeated client query batches. Run a separate follower check for motion and support.

Keep the evidence scoped. In the lab's Node server replay, the movement watchdog alone took
about **0.04 ms p95 per simulated tick** for 1,000 moving NPCs. Sixteen simultaneous grid
repairs took about **76 ms p95** as one batch, or **11 ms p95** peak dispatch through the
shared queue with eight ticks until the final result. Those are fixture measurements with
different timing scopes; include sweep, search, replication and the actual crowd workload
when budgeting a game's server. [Measurements and reproduction](https://github.com/decentraland/sdk7-test-scenes/blob/main/scenes/95,-11-ground-navigation/docs/authoritative-navigation.md#watchdog-checks-and-simultaneous-repairs)

Label Node, reference/replay, live SDK7 and end-to-end multiplayer evidence. Replaying a
path recorded from a native engine can show fixture behavior in Explorer without running
that engine there. For shipped runtime support, initialize the bundled
backend and get a route in the packaged or deployed target. Unity Desktop, Bevy Desktop and
Bevy Web are separate checks. For a hosted realm, record the client, realm, parcel and
active scene entity or content digest to confirm which deploy actually ran. Record any
cases a backend cannot represent. For example, a
valid polygon-ref-zero case is inapplicable to Detour because zero is its invalid sentinel;
use the backend-specific invalid-reference control.
[Choose live evidence](https://github.com/decentraland/sdk7-test-scenes/blob/main/scenes/95,-11-ground-navigation/docs/lab.md#choose-live-evidence)

Run the standalone Lab catalogue with its bundled Moving AI inputs and patched factory.
The [verification-only command and timing rerun](https://github.com/decentraland/sdk7-test-scenes/blob/main/scenes/95,-11-ground-navigation/docs/reproduce-catalogue.md#run-the-full-catalogue-from-the-scene-folder)
use the scene's locked dependencies. Fetch external benchmark inputs only to restore missing
or modified files.
[Performance guide](https://github.com/decentraland/sdk7-test-scenes/blob/main/scenes/95,-11-ground-navigation/docs/performance.md)
· [Reproduce the recorded catalogue](https://github.com/decentraland/sdk7-test-scenes/blob/main/scenes/95,-11-ground-navigation/docs/reproduce-catalogue.md)

## Extend one layer at a time

Name which fixture and outcome your current approach misses. Start with a small extension of
the corresponding layer: validate endpoints, add a movement action, repair one leg, or
publish affected tiles. Compare the blocked control and timings before replacing more of the
stack. Use live cell or portal graphs when your game already authors the layout in those
terms. Investigate Polyanya for shortest routes on prepared planar polygons, DotsNav/LCT
for changing triangulated surfaces and clearance, Godot for region stitching or mesh snapshots,
and rbfx, recast4j or DotRecast for tile and layer handling. Check current SDK7 support
before borrowing or porting any of them.

[Extend or replace one navigation layer](https://github.com/decentraland/sdk7-test-scenes/blob/main/scenes/95,-11-ground-navigation/docs/recipes.md#extend-or-replace-one-navigation-layer)
· [Port and runtime status](https://github.com/decentraland/sdk7-test-scenes/blob/main/scenes/95,-11-ground-navigation/docs/future-work.md#what-runs-today-and-what-to-port)
