---
name: player-physics
description: "Push, launch or lift the player with the Physics API: impulses, knockback, continuous and timed forces, repulsion fields (launch pads, wind zones, hover, hit knockback). Also load it when tempted to write Transform on engine.PlayerEntity to move the player. For run speed or jump height see player-avatar; for moving platforms see animations-tweens."
---

# Player Physics in Decentraland

Apply forces to the player's avatar using the `Physics` API from `@dcl/sdk/ecs`. All physics operations affect the **local player** only.

## The Transform mistake

Writes to `Transform` on `engine.PlayerEntity` compile, run and do nothing: the player Transform is engine-controlled and read-only. Push, lift or knock back with `Physics`; teleport or slide to a point with `movePlayerTo`. Full intent table: **player-avatar** → *CRITICAL: The player Transform is READ-ONLY*.

```typescript
Transform.getMutable(engine.PlayerEntity).position.y += 0.1   // WRONG: ignored
Physics.applyImpulseToPlayer(Vector3.create(0, 50, 0))        // CORRECT: one-shot launch
Physics.applyForceToPlayer(lifter, Vector3.create(0, 1, 0), 45) // CORRECT: lifts, faster and faster (10 to 40 only hovers); stop with removeForceFromPlayer(lifter)
```

## API

| Method | Type | Notes |
|--------|------|-------|
| `Physics.applyImpulseToPlayer(dir, mag?, options?)` | One-shot | Launch pads, jumps, explosions. `dir` is normalized when `mag` is passed. Several calls in one frame accumulate. Use it rather than writing `PhysicsCombinedImpulse` yourself: it bumps the component's monotonic `eventId`, which is how impulses are told apart. |
| `Physics.applyKnockbackToPlayer(sourcePos, mag, radius?, falloff?)` | One-shot | Pushes away from `sourcePos`; at the exact source, straight up. A **negative** `mag` pulls toward the point. Always Physics 1. |
| `Physics.applyForceToPlayer(entity, dir, mag?, options?)` | Continuous | The entity is the force's owner. Forces from different entities stack. Wind tunnels, conveyors, gravity fields (pair with trigger zones). |
| `Physics.removeForceFromPlayer(entity)` | Control | Stops that entity's continuous or repulsion force. |
| `Physics.applyForceToPlayerForDuration(entity, secs, dir, mag?, options?)` | Timed | Expires automatically. |
| `Physics.applyRepulsionForceToPlayer(entity, pos, mag, radius?, falloff?)` | Continuous | Push away from `pos`, recalculated each frame as the player moves; a **negative** `mag` attracts. Pass `pos` explicitly: it is not read from the entity's Transform. Always Physics 1. |
| `Transform.localToWorldDirection(entity, dir)` | Utility | Local direction to world space, e.g. "forward from this cannon". |

Magnitudes in these examples are illustrative, not defaults: 50 on a vertical impulse is a strong launch pad. Tune in-world, and if the scene already has a tuned impulse or force, start from that value.

Knockback and repulsion falloff (`KnockbackFalloff`):

| Falloff | Behavior |
|---------|----------|
| `KnockbackFalloff.CONSTANT` | Same magnitude at any distance within radius (default) |
| `KnockbackFalloff.LINEAR` | Smooth linear decrease to 0 at the radius edge; prefer it for most area effects |
| `KnockbackFalloff.INVERSE_SQUARE` | Sharp, physically-realistic drop-off |

Full code (launch pad, wind tunnel, repulsion field, coordinate conversion): `{baseDir}/references/physics-patterns.md`.

## Physics 1 and Physics 2 pushes

`options` is `PushOptions` (`{ physics?: 1 | 2 }`, exported from `@dcl/sdk/ecs`, `@dcl/sdk` 7.36.0+). Leave it out for every push players must feel on every client. It is always the last argument, with or without `mag`: `Physics.applyImpulseToPlayer(velocity, { physics: 2 })`.

- **Physics 1** (omitted or `{ physics: 1 }`): the push builds a separate push velocity under the rules in *How far an impulse throws the player*. Written to the component's `vector`.
- **Physics 2** (`{ physics: 2 }`): an impulse changes the player's velocity at once, then gravity and forces act on it; a force accelerates the player alongside gravity. Written to `vector2` (protocol `physics_combined_impulse.proto`, `physics_combined_force.proto`).
- **Only the Bevy web client applies Physics 2.** The desktop client and the mobile app read only `vector`, so a `{ physics: 2 }` push does nothing on them (unity-explorer `SDKExternalPhysicsSystems.cs`, godot-explorer `physics_combined.rs`).
- Same-tick impulses and same-time forces add up per style, so one scene can send both kinds at once. `applyKnockbackToPlayer` and `applyRepulsionForceToPlayer` take no option.

## Trigger-zone collider layers — which player fires the trigger

`Physics.*` always affects the **local** player. When you drive forces from a `TriggerArea`, the collider mask decides which avatars fire the callback. The local player carries both `CL_PLAYER` and `CL_MAIN_PLAYER`; a remote avatar carries only `CL_PLAYER` (unity-explorer `TriggerAreaHandlerSystem`, since #8865 in June 2026; godot-explorer `trigger_area.rs` matches):

| Mask | Fires for |
|------|-----------|
| `ColliderLayer.CL_MAIN_PLAYER` | the **local** player only |
| `ColliderLayer.CL_PLAYER` | every avatar: the local player **and** remote avatars |
| `CL_PLAYER \| CL_MAIN_PLAYER` | every avatar (same as `CL_PLAYER`) |
| `ColliderLayer.CL_PHYSICS` | never fires for any avatar (targets scene mesh/walls, not characters) |

**Prefer `CL_MAIN_PLAYER` for player-physics trigger zones.** Because the callback then only fires for the local player, you do not need a remote-vs-local guard, and the force is applied to the one avatar it can affect. With `CL_PLAYER`, the callback also fires when a remote avatar walks onto the pad, and an unguarded handler launches the local player wherever they stand.

If you do use `CL_PLAYER`, guard with `result.trigger?.entity === engine.PlayerEntity` — `result.trigger?.entity` is the entity that entered. Note: `result.triggeredEntity` is the trigger area's OWN entity, not the entrant, so comparing it to `PlayerEntity` never distinguishes who entered.

## Forces while gliding

While the player is gliding (glider open), forces behave differently:
- **Continuous forces** (`applyForceToPlayer`, `applyForceToPlayerForDuration`, `applyRepulsionForceToPlayer`) are **1.5× stronger** — the open glider catches the airflow, so wind zones/currents feel more responsive.
- The **upward component** of a continuous force can **lift** a gliding player. `glidingFallingSpeed` (in `AvatarLocomotionSettings`) only caps *descent* speed; it does not cancel upward motion, so an angled or vertical current pushes the player along the full force direction. Enables thermal updrafts / wind corridors.
- **One-shot impulses** (`applyImpulseToPlayer`, `applyKnockbackToPlayer`) are **NOT** affected by gliding — identical whether the glider is open or closed.
- An `InputModifier` freeze taken mid-glide keeps the glider open, and these stronger forces with it, until the player lands: **advanced-input** → *Behavior when frozen*.

## How far an impulse throws the player

These are the Physics 1 rules. Launches in the Bevy preview (the Creator Hub's default) land within about 10% of the desktop client's, so do the final tuning in the desktop Explorer.

Desktop client values (unity-explorer `CharacterControllerSettings.asset` and `CharacterMotion/Velocity/*`, read 2026-12), matching in-preview measurements from a shipped scene (2026-10):

- **One impulse unit is 1 m/s.** Δv = impulse / `CharacterMass`, and the mass is 1. A force of 1 adds 1 m/s².
- **An upward impulse cancels the fall first.** Any impulse with a positive `y` zeroes a falling player's downward speed, then adds its own. So `+20` on a player falling at 20 m/s throws them up at about 20 m/s; it does not merely stop them. A small upward impulse therefore levels any exit, whatever the speed of the fall before it.
- **Impulse speed decays in proportion to itself.** Each frame `v *= 1 − damping·dt` (`ApplyExternalVelocityDragAndClamp`), with damping 1.5 /s in the air (measured ≈ 1.6) and 1.5 + 4 = 5.5 /s on the ground, where the vertical part is also dropped. A push left to decay covers about `v ÷ damping` before it stops: v / 1.5 m while airborne, v / 5.5 m on the ground (a 5 m/s ground push slides under a metre). Launch from the air, or with an upward component, for long throws. Impulse speed is capped at 50 m/s.
- **Gravity is 10 m/s²** (measured ≈ 10.4). Holding a movement key adds air control on top, so the same push flies further with forward held.
- **A vertical force fights a gravity four times as strong while the player is moving up**, slowing down included (unity-explorer `ApplyGravity.cs`; the mobile app and the Bevy client do the same). A force between 10 and 40 therefore holds the player with a slow drift instead of lifting them steadily; tune hover and jetpack forces in-world.
- **An impulse sent in the same frame as `movePlayerTo` survives the move.** Send the push with the teleport, not after the move's promise: waiting shows the player standing still at the exit for a moment.

To launch at a set speed, pass the velocity in m/s: `Physics.applyImpulseToPlayer(velocity)`. To make up the speed a teleport freeze loses, add a short force along the exit direction on an owner entity, `Physics.applyForceToPlayer(owner, exitDirection, magnitude)`, and end it with `Physics.removeForceFromPlayer(owner)` (or use `Physics.applyForceToPlayerForDuration`).

## Moving the player: impulse, force, timed move or a floor

Pick by what the motion must look like and what it may pass through (desktop client: unity-explorer `CharacterAnimationSystem`, `MovePlayerWithDurationSystem`):

| Tool | Avatar animation | Colliders | Use for |
|------|------------------|-----------|---------|
| `Physics.applyImpulseToPlayer` / `applyKnockbackToPlayer` | None of its own: the legs blend only from the player's own movement input, so a pushed player slides or flies in the idle or fall pose | Collides | Launches, knockback, explosions |
| `Physics.applyForceToPlayer` (continuous) | Same as an impulse | Collides | Wind, currents, lifts; a held climb or carry with a closed loop (below) |
| `movePlayerTo({ ..., duration })` | Walk, jog or run chosen from the move's own speed, always grounded, even in mid-air. Mobile ignores `duration` and teleports | **Passes through** them (the move bypasses the character controller) | A dash, lunge or step that should look like running; a scripted entry onto a ladder or seat |
| A moving collider the player stands on | The player's own | Collides | Platforms, lifts, a ladder ride (below) |

- **A dash or lunge with `duration` ignores walls on the way, so clamp the destination** inside the arena or room (and short of known obstacles) before calling it. Keep the duration short (0.15–0.3 s) and freeze input for it through the lock owner (**player-avatar** → *Prevent the player from interrupting a transition*).
- **Closed-loop force for a held climb, hang or carry.** A fixed force drifts with gravity, drag and frame time. Each tick, measure the player's vertical speed from their position (smoothed: the player `Transform` does not advance every tick, **player-avatar** → *Player speed*), and apply `gravity + trim + gain × (target − measured)`. `gravity` is 40 for a climb and 10 to hang or descend (*How far an impulse throws the player*); starting a climb from 10 never leaves the hover. `trim` is learned (an integral term) only while the speed is close to the target, and clamped (anti-windup). Skip frames where the position jumped (a teleport), and don't learn while the glider may be open (the force is 1.5× stronger then). Code: `{baseDir}/references/physics-patterns.md` → *Closed-loop vertical force*.
- **Ladder or climb with an animation:** a full-body emote stops the moment the player is teleported or presses a movement key, so a climb made of small `movePlayerTo` steps can never show one. A pattern that shipped: freeze movement keys, slide onto the ladder with one short `duration` move (plus a fallback timer that starts the ride if the promise never resolves), play a looping climb emote, and raise an invisible box collider under the feet each tick at the climb speed. Remove the collider and release the lock at the top or bottom. [UNVERIFIED in source: that the looping emote keeps playing while the collider lifts the player was observed in one shipped scene, desktop.]

## Mobile does not move exactly like desktop

The mobile app's capsule size, step height, jump arc, gravity, run speed and air control were aligned with desktop in a first pass. Physics-relevant rules on mobile: give every collider at least 1 cm of thickness (thinner ones collide only from above); never fence a play area or kill boundary with an invisible collider alone (invisible blockers may not block), back it with a `TriggerArea` + `movePlayerTo` or visible geometry; leave a margin on step and ledge heights and on landing zones after an impulse or knockback, and verify precision platforming on a device. Full list of movement and collision differences: `{baseDir}/../sdk-scenes/references/mobile-parity.md`.
