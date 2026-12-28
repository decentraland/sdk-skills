---
name: player-physics
description: "Push, launch or lift the player with the Physics API: impulses, knockback, continuous and timed forces, repulsion fields (launch pads, wind zones, hover, hit knockback). Also load it when tempted to write Transform on engine.PlayerEntity to move the player. For run speed or jump height see player-avatar; for moving platforms see animations-tweens."
---

# Player Physics in Decentraland

`Physics` from `@dcl/sdk/ecs` pushes the **local player** only.

## The Transform mistake

Writes to `Transform` on `engine.PlayerEntity` compile, run and do nothing: it is read-only. Push, lift or knock back with `Physics`; teleport or slide to a point with `movePlayerTo`. Full intent table: **player-avatar** → *CRITICAL: The player Transform is READ-ONLY*.

```typescript
Transform.getMutable(engine.PlayerEntity).position.y += 0.1   // WRONG: ignored
Physics.applyImpulseToPlayer(Vector3.create(0, 50, 0))        // CORRECT: one-shot launch
Physics.applyForceToPlayer(lifter, Vector3.create(0, 1, 0), 45) // CORRECT: lifts, faster and faster (10 to 40 only hovers); stop with removeForceFromPlayer(lifter)
```

## API

| Method | Type | Notes |
|--------|------|-------|
| `Physics.applyImpulseToPlayer(dir, mag?)` | One-shot | Launch pads, jumps, explosions. `dir` is normalized when `mag` is passed. Several calls in one frame accumulate. Use it rather than writing `PhysicsCombinedImpulse` yourself: it bumps the component's `eventId`, which is how impulses are told apart. |
| `Physics.applyKnockbackToPlayer(sourcePos, mag, radius?, falloff?)` | One-shot | Pushes away from `sourcePos`; at the exact source, straight up. A **negative** `mag` pulls toward the point. |
| `Physics.applyForceToPlayer(entity, dir, mag?)` | Continuous | The entity is the force's owner. Forces from different entities stack. Wind tunnels, conveyors, gravity fields (pair with trigger zones). |
| `Physics.removeForceFromPlayer(entity)` | Control | Stops that entity's continuous or repulsion force. |
| `Physics.applyForceToPlayerForDuration(entity, secs, dir, mag?)` | Timed | Expires automatically. |
| `Physics.applyRepulsionForceToPlayer(entity, pos, mag, radius?, falloff?)` | Continuous | Push away from `pos`, recalculated each frame as the player moves; a **negative** `mag` attracts. Pass `pos` explicitly: it is not read from the entity's Transform. |
| `Transform.localToWorldDirection(entity, dir)` | Utility | Local direction to world space, e.g. "forward from this cannon". |

`falloff` is `KnockbackFalloff.CONSTANT` (default: same magnitude anywhere within the radius), `KnockbackFalloff.LINEAR` (fades to 0 at the radius edge; prefer it for most area effects) or `KnockbackFalloff.INVERSE_SQUARE` (sharp drop-off).

Magnitudes in these examples are illustrative: 50 on a vertical impulse is a strong launch pad. Tune in-world, and if the scene already has a tuned impulse or force, start from that value.

Read `{baseDir}/references/physics-patterns.md` for a complete launch pad, wind tunnel, repulsion field, or closed-loop climb / hang force.

## Trigger-zone collider layers — which player fires the trigger

When a `TriggerArea` drives the force, its mask decides which avatars fire the callback:

| Mask | Fires for |
|------|-----------|
| `ColliderLayer.CL_MAIN_PLAYER` | the **local** player only |
| `ColliderLayer.CL_PLAYER` (alone or with `CL_MAIN_PLAYER`) | every avatar: the local player **and** remote avatars |
| `ColliderLayer.CL_PHYSICS` | no avatar (targets scene mesh/walls) |

**Use `CL_MAIN_PLAYER` for player-physics trigger zones.** With `CL_PLAYER`, a remote avatar walking onto the pad launches the local player wherever they stand, unless you guard with `result.trigger?.entity === engine.PlayerEntity`. `result.triggeredEntity` is the trigger area's OWN entity, not the entrant.

## Forces while gliding

- **Continuous forces** (repulsion and timed ones included) are **1.5× stronger** while the glider is open.
- Their **upward component** can **lift** a gliding player (thermal updrafts, wind corridors). `glidingFallingSpeed` (in `AvatarLocomotionSettings`) only caps *descent* speed.
- **One-shot impulses** (`applyImpulseToPlayer`, `applyKnockbackToPlayer`) are **NOT** affected by gliding.
- An `InputModifier` freeze taken mid-glide keeps the glider open, and these stronger forces with it, until the player lands: **advanced-input** → *Behavior when frozen*.

## How far an impulse throws the player

Desktop client values. Launches in the Bevy preview (the Creator Hub's default) land within about 10% of them, so do the final tuning in the desktop Explorer.

- **One impulse unit is 1 m/s** (the player's mass is 1). A force of 1 adds 1 m/s². To launch at a set speed, pass the velocity: `Physics.applyImpulseToPlayer(velocity)`.
- **An upward impulse cancels the fall first.** Any impulse with a positive `y` zeroes a falling player's downward speed, then adds its own: `+20` on a player falling at 20 m/s throws them up at about 20 m/s. So a small upward impulse levels any exit, whatever the fall before it.
- **Impulse speed decays in proportion to itself**: damping 1.5 /s in the air and 5.5 /s on the ground, where the vertical part is also dropped. A push covers about v / 1.5 m airborne, v / 5.5 m on the ground (a 5 m/s ground push slides under a metre). Launch from the air, or with an upward component, for long throws. Impulse speed is capped at 50 m/s.
- **Gravity is 10 m/s².** Holding a movement key adds air control on top, so the same push flies further with forward held.
- **A vertical force fights a gravity four times as strong while the player is moving up**, slowing down included (mobile and Bevy too). A force between 10 and 40 therefore holds the player with a slow drift instead of lifting them steadily; tune hover and jetpack forces in-world.
- **An impulse sent in the same frame as `movePlayerTo` survives the move.** Send the push with the teleport, not after the move's promise: waiting shows the player standing still at the exit for a moment. To make up the speed a teleport freeze loses, add a short force along the exit direction (`Physics.applyForceToPlayerForDuration`).

## Moving the player: impulse, force, timed move or a floor

| Tool | Avatar animation | Colliders | Use for |
|------|------------------|-----------|---------|
| `Physics.applyImpulseToPlayer` / `applyKnockbackToPlayer` | None of its own: the legs follow only the player's movement input, so a pushed player slides or flies in the idle or fall pose | Collides | Launches, knockback, explosions |
| `Physics.applyForceToPlayer` (continuous) | Same as an impulse | Collides | Wind, currents, lifts; a held climb or carry with a closed loop (below) |
| `movePlayerTo({ ..., duration })` | Walk, jog or run chosen from the move's own speed, always grounded, even in mid-air. Mobile ignores `duration` and teleports | **Passes through** them | A dash, lunge or step that should look like running; a scripted entry onto a ladder or seat |
| A moving collider the player stands on | The player's own | Collides | Platforms, lifts, a ladder ride (below) |

- **A dash or lunge with `duration` ignores walls on the way, so clamp the destination** inside the arena or room (and short of known obstacles) before calling it. Keep the duration short (0.15–0.3 s) and freeze input for it through the lock owner (**player-avatar** → *Prevent the player from interrupting a transition*).
- **Held climb, hang or carry:** a fixed force drifts, so correct it each tick from the player's measured vertical speed. Copy the loop in `{baseDir}/references/physics-patterns.md` → *Closed-loop vertical force*.
- **Ladder or climb with an animation:** a full-body emote stops the moment the player is teleported or presses a movement key, so a climb made of small `movePlayerTo` steps can never show one. A pattern that shipped:
  1. Freeze movement keys and slide onto the ladder with one short `duration` move, plus a fallback timer that starts the ride if the promise never resolves.
  2. Play a looping climb emote and raise an invisible box collider under the feet each tick at the climb speed.
  3. At the top or bottom, remove the collider and release the lock.

  [UNVERIFIED in source: that the emote keeps playing while the collider lifts the player was seen in one scene, desktop.]

## Mobile does not move exactly like desktop

Capsule size, step height, jump arc, gravity, run speed and air control were aligned with desktop in a first pass only.

- Give every collider at least 1 cm of thickness (thinner ones collide only from above).
- **Never fence a play area or kill boundary with an invisible collider alone** (it may not block): back it with a `TriggerArea` + `movePlayerTo` or visible geometry.
- Leave a margin on step and ledge heights and on landing zones after an impulse or knockback, and verify precision platforming on a device.

All movement and collision differences: `{baseDir}/../sdk-scenes/references/mobile-parity.md`.
