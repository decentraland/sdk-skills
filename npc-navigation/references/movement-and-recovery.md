# Movement, traversal and recovery

## Own the move

Decisions select a goal, navigation returns a route, and the movement action owns execution.
Give one system permission to write NPC position and rotation at a time. Coordinate
path-following, tweens, the NPC Smart Item's `turnToPlayer`, physics and any custom follower. Check the position and rotation
the controller actually accepted after collision and support checks. A planned waypoint,
animation frame or issued Transform change is insufficient
evidence of arrival. For a chase, keep the target identity stable and refresh its position at a
cadence suited to the game.

Pass destination identity and scene-local XYZ through nearest-poly projection, corridor and
waypoint extraction. For pointer selection, pass the hit entity or zone through to the intended
floor. Bound projection tolerances by the level. Require a completed corridor, the requested
destination in the extracted route, and arrival within tolerance on the intended supported floor.
Treat a partial corridor, truncation, invalid start and invalid end as distinct outcomes. A
clear horizontal ray below an upstairs target gives no support for a shortcut to that target.
[Floor and shortcut controls](https://github.com/decentraland/sdk7-test-scenes/blob/main/scenes/95,-11-ground-navigation/docs/practices.md#keep-the-floor-and-destination-through-the-whole-query)

For an existing HTN NPC, inspect `src/htn-planner/npc/actions.ts` at its installed revision.
Keep or replace the move executor behind the primitive so only one follower applies movement.
[Move executor at the `htn-npcs` reference revision](https://github.com/decentraland/sdk7-test-scenes/blob/122a3ff2e87b7e89a6c6ea415eb140dd51716125/scenes/96,-11-htn-planner/src/htn-planner/npc/actions.ts)

For HTN/HFSM, hand an action an explicit goal and allowed transitions. Keep an observable
`running`, deliberate wait, success, failure and cancellation path. Match results to the
active action, request and mesh revision. A corridor-only edit can keep the selected HTN
method; losing a required helper can invalidate it. Cancel work owned by the active action.
Before committing to a crossing, cancellation can release the reservation immediately.
After commitment, keep movement and the necessary reservation until safe egress, release
it once, and leave the canceled goal incomplete. Use HTN to select tasks or alternatives
and an HFSM or executor for local phases as the game needs.
[Helper door delivery with HTN/HFSM](https://github.com/decentraland/sdk7-test-scenes/blob/main/scenes/95,-11-ground-navigation/docs/htn-delivery.md)

## Execute special traversal

Off-mesh links identify authored actions with direction, entry and exit conditions, and permitted
NPC profiles. Keep the chosen link's action ID with the route and dispatch by that ID at
entry. A jump and a lift can share the same endpoints. Route to the takeoff, grip, door
or boarding point. The executor checks clearance
for the entire body, owns action phases and returns control to the ground follower after stable
support. Cancel safely if the link changes mid-action. Recheck a delayed SDK ray against the
active action, request, collision mask and geometry revision. Keep a safe recovery state when
the NPC is already airborne.

| Action | What to reproduce |
| --- | --- |
| Jump between platforms | Check run-up and launch speed, capsule clearance on the planned arc, landing support and braking space before chaining the next jump. Try **Run-up obstructed**, **Landing too short** and a landing that disappears in flight. |
| Crouch or mantle | Use an NPC controller capable of changing stance or performing the move. Switch body profile before a low beam, stay crouched until the whole body clears, and check headroom before standing. Use a bypass when the active profile cannot pass. |
| Lift, ladder or door | Recheck boarding/dismount support and occupancy. Reserve the exclusive slot and release it after safe exit or before a crossing starts. For a swinging door, check the full arc and a reachable waiting pocket outside it. A clear open pose can still have an unsafe sweep. |
| Contention or a moving platform | Test under order changes and delayed observations. An occupied exit, missed lift departure or rotating grip should enter its deliberate wait or recovery state rather than premature arrival. |

[Traversal fixtures](https://github.com/decentraland/sdk7-test-scenes/blob/main/scenes/95,-11-ground-navigation/docs/recipes.md#traversal-and-recovery)
· [Stand, crouch, stand](https://github.com/decentraland/sdk7-test-scenes/blob/main/scenes/95,-11-ground-navigation/docs/recipes.md#recipe-crouch)
· [Coincident link control](https://github.com/decentraland/sdk7-test-scenes/blob/main/scenes/95,-11-ground-navigation/docs/recipes.md#recipe-link-dispatch)

## Recover on the same floor

Run the watchdog on every movement tick and feed it **accepted displacement**. Pause its
stall timer during an authored door/lift wait or while a queued repair is pending. On a
blocked sweep, projection failure or real stall, keep the last safe pose and try a bounded
repair to the same goal or a rejoin point on the current leg. Check distance along the
remaining route before assuming a goal straight across a wall is a local repair target.
If you rejoin the corridor, keep its unused suffix. Preserve the floor and access rules.
Missing support or a wrong-floor goal needs a recovery outcome rather than a local search
on another floor.

| Repair | Use when | Gate before accepting |
| --- | --- | --- |
| Checked direct segment | The target or rejoin point has a clear supported line on the current floor. | Sweep the entire body to a valid endpoint against current obstacles. An unchecked straight-line fallback can walk through a wall or off a ledge. |
| Grid A* with checked smoothing | A short bounded grid can represent irregular local obstacles. | Validate each shortcut sweep; narrow openings can disappear at the chosen grid spacing. |
| Visibility graph around blockers | There are few blockers with useful outlines and thin walls are important. | Bound vertices and edge checks. Check each segment and endpoint against current collision and support. Corner samples can miss a detour. |

Use one shared repair queue per simulation. Advance all NPCs against the latest collider
snapshot, then drain the queue once per outer server update, even after several catch-up
movement steps. Bound the count and time budget. Keep one outstanding repair per move.
Cancel on goal replacement, teleport or despawn, cap waiting and revalidate results against
current collision. A running synchronous search can overrun a soft time budget. Keep the
same HTN move primitive active during a local, same-goal repair. If repair fails or the
goal becomes invalid, report why and let the task layer stop or choose an alternative.
Retry a failed goal only after a relevant change or a bounded retry chosen by the game.
Compare a productive route, a thin-wall detour and **Both targets blocked**. Test a burst
of concurrent repairs and inspect queue age and arrivals.

[Same-goal repair](https://github.com/decentraland/sdk7-test-scenes/blob/main/scenes/95,-11-ground-navigation/docs/authoritative-navigation.md#choose-how-to-repair-a-route)
· [Queue defaults and server update order](https://github.com/decentraland/sdk7-test-scenes/blob/main/scenes/95,-11-ground-navigation/docs/authoritative-navigation.md#schedule-repairs-across-server-ticks)

## Choose who moves shared NPCs

With peer sync, reuse the game's existing round host or other agreed owner. Only that
peer advances the NPC; the others render the synchronized pose. On handoff, the new owner
resumes from the last accepted pose once ownership is established. `multiplayer-sync`
handles replication; the game defines ownership and its handoff. Use the Multiplayer
Server when NPC agreement or validation is part of gameplay. Load `authoritative-server`
and confirm with the creator before converting an existing scene to the server SDK.

On the server, bake from geometry the server actually uses for collision or keep a matching
proxy. The lab's server fixture is a flat box blockout and sweeps a cylinder
at each step. For multi-floor games, compose a separate traversal executor and preserve
the requested floor throughout routing and movement. For richer levels, use an appropriate
body sweep and support test. Treat the baked mesh as route input and server collision as
the authority for movement.

Check the server role in `main()` before starting movement. Only the server calls
`syncEntity` for the NPC and publishes accepted positions and state. Register
`validateBeforeChange` rules on the server, including for the NPC's Transform and custom
synced state. Follow the scene-wide deny-by-default pattern in `authoritative-server`
under *Validator slots and defaults* so other components also refuse unexpected client
writes. See *Server/Client Branching* and *Synced Components with Validation* in
`{baseDir}/../authoritative-server/SKILL.md`. Keep client interpolation visual and
validate with a server and a separate client.

### Server-moved `AvatarShape` NPCs: sync routes, not positions

A 5v5 shooter (2026-12) ran its bots on the server and synced each bot's **route** instead
of a per-frame position. One synced component per bot, written only by the server:

- `path: Schemas.Array(Schemas.Vector3)` (waypoints; `path[0]` is where the bot stood when
  the route was planned), `pathId: Schemas.Int` (bumped on every new route), `speed`
  (m/s along it), and `teleportId: Schemas.Int`, bumped only when the server really
  teleports the bot (round start, respawn, lineup).
- The server re-plans about every 0.5 s and walks the same route at `speed` itself, so it
  always knows where the bot is (its positions also feed hit checks:
  **authoritative-server** → `references/runs-and-hit-claims.md` → *Lag rewind for moving targets*).

Each client, on a new `pathId`:

- Walks the `AvatarShape` along the route with one linear `Tween.Mode.Move` per segment
  (`EF_LINEAR`, duration = segment length / speed), turning it to face each segment as it
  starts. A position `Tween` replaces the avatar's own walk-to-target, which moves at its
  own speed and drifts from the server (**npcs** → `references/avatar-shape-npcs.md` →
  *Locomotion is engine-driven*).
- **Catches up instead of jumping.** The route arrives a network delay late, so the avatar
  is usually behind `path[0]`. Prepend its current position (and the old route's
  waypoints it has not passed, so it follows where the bot really went, not through
  walls) and walk the result faster: `speed × min(2.5, 1 + gap / routeLength)`.
- **Snaps only when `teleportId` changes**, plus a gap over about 30 m treated as a lost
  update. A distance threshold alone misfires under latency: a 2 m threshold made bots
  "keep teleporting". Snap by creating a new `AvatarShape` at `path[0]` with a fresh `id`
  and re-parenting its children before removing the old one: moving the old one makes it
  walk there.
- Hang everything that follows the bot (hit volumes, ring, label) as **children** of the
  avatar entity, so the tween carries them.
- Log snaps and gaps over a few metres on both sides while tuning.

With catch-up and the 2 m threshold, the owner still saw "large teleportation distances"
in-world. The `teleportId` counter that replaced the threshold was type-checked but its
in-world effect is unconfirmed: treat it as unverified and count snap log lines in a real
match before relying on it.

If the Lab demo prepared with `pnpm preview:prepare-authoritative` fails before the NPC
moves, use a short absolute output path for `room name length exceeds limits`. For
`message.recipients is not iterable`, retain the
[Lab preview's `mini-comms` override](https://github.com/decentraland/sdk7-test-scenes/blob/82a5b505160cb0504d57e486a62ed6a5494a6440/scenes/95,-11-ground-navigation/docs/authoritative-navigation.md#run-it)
in that generated project. The recorded
local Bevy server checks used a separate headless client. Verify graphical Explorer and
the target realm separately when the game needs them.
