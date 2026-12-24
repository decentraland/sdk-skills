# Player Physics Patterns & Code Examples

```typescript
import { Physics } from '@dcl/sdk/ecs'
import { Vector3 } from '@dcl/sdk/math'
```

## Impulse (One-Shot Push)

```typescript
// Launch straight up
Physics.applyImpulseToPlayer(Vector3.create(0, 50, 0))

// Direction + magnitude separately (direction auto-normalized)
Physics.applyImpulseToPlayer(Vector3.create(0, 1, 0), 50)
```

### Launch Pad Example
```typescript
import { engine, Physics, TriggerArea, triggerAreaEventsSystem, ColliderLayer, MeshRenderer, MeshCollider, Transform } from '@dcl/sdk/ecs'
import { Vector3 } from '@dcl/sdk/math'

// A solid 2 × 0.5 × 2 m pad the player stands on (top face at y = 0.5)
const launchPad = engine.addEntity()
Transform.create(launchPad, { position: Vector3.create(8, 0.25, 8), scale: Vector3.create(2, 0.5, 2) })
MeshRenderer.setBox(launchPad)
MeshCollider.setBox(launchPad)

// The trigger sits on top of the pad and is narrower than it, so only a player standing or
// landing on the pad enters it; walking into the side never reaches it.
const launchZone = engine.addEntity()
Transform.create(launchZone, { position: Vector3.create(8, 0.75, 8), scale: Vector3.create(1.2, 0.5, 1.2) })
// CL_MAIN_PLAYER => fires only for the LOCAL player (the one Physics can affect).
// CL_PLAYER would also fire for remote avatars and launch you when someone else steps on it.
TriggerArea.setBox(launchZone, ColliderLayer.CL_MAIN_PLAYER)

triggerAreaEventsSystem.onTriggerEnter(launchZone, () => {
  Physics.applyImpulseToPlayer(Vector3.create(0, 50, 0))
})
```

## Knockback (Push Away from Point)

```typescript
import { Physics, KnockbackFalloff } from '@dcl/sdk/ecs'
import { Vector3 } from '@dcl/sdk/math'

// Basic knockback
Physics.applyKnockbackToPlayer(Vector3.create(8, 1, 8), 40)

// With radius and falloff
Physics.applyKnockbackToPlayer(
  Vector3.create(8, 1, 8),
  40,                          // magnitude
  10,                          // radius
  KnockbackFalloff.LINEAR      // magnitude fades linearly to 0 at edge
)
```

## Continuous Force

```typescript
// Apply
Physics.applyForceToPlayer(windZoneEntity, Vector3.create(10, 0, 0))

// With direction + magnitude
Physics.applyForceToPlayer(windZoneEntity, Vector3.create(0, 1, 0), 50)

// Remove
Physics.removeForceFromPlayer(windZoneEntity)
```

### Wind Tunnel Example
```typescript
import { Physics, TriggerArea, triggerAreaEventsSystem, ColliderLayer, MeshRenderer, MeshCollider, Transform } from '@dcl/sdk/ecs'
import { Vector3 } from '@dcl/sdk/math'

const windTunnel = engine.addEntity()
Transform.create(windTunnel, {
  position: Vector3.create(8, 1, 8),
  scale: Vector3.create(4, 3, 4),
})
MeshRenderer.setBox(windTunnel)
// CL_MAIN_PLAYER => fires only for the local player, so no remote-vs-local guard needed.
TriggerArea.setBox(windTunnel, ColliderLayer.CL_MAIN_PLAYER)

triggerAreaEventsSystem.onTriggerEnter(windTunnel, (result) => {
  Physics.applyForceToPlayer(windTunnel, Vector3.create(15, 0, 0))
})

triggerAreaEventsSystem.onTriggerExit(windTunnel, (result) => {
  Physics.removeForceFromPlayer(windTunnel)
})
```

## Timed Force

```typescript
import { Physics, timers } from '@dcl/sdk/ecs'
import { Vector3 } from '@dcl/sdk/math'

const gustEntity = engine.addEntity()

Physics.applyForceToPlayerForDuration(gustEntity, 1.5, Vector3.create(0, 50, 0))

// With direction + magnitude
Physics.applyForceToPlayerForDuration(gustEntity, 1.5, Vector3.create(0, 1, 0), 50)
```

## Repulsion Force

```typescript
import { Physics, timers } from '@dcl/sdk/ecs'
import { Vector3 } from '@dcl/sdk/math'

const repulsionSource = engine.addEntity()
Transform.create(repulsionSource, { position: Vector3.create(8, 1, 8) })

Physics.applyRepulsionForceToPlayer(
  repulsionSource,
  Transform.get(repulsionSource).position,  // origin — passed explicitly
  50,                                         // magnitude
  10,                                         // radius
)

// Remove after 500ms
timers.setTimeout(() => {
  Physics.removeForceFromPlayer(repulsionSource)
}, 500)
```

## Closed-loop vertical force

Holds the player at a target vertical speed (climb up, climb down, hang at 0) with one continuous force. Call `climbStep` once per tick while the player holds on, and `release()` when they let go. Gravity is four times as strong while the player moves up (SKILL.md → *How far an impulse throws the player*), so a climb starts from a force of 40 and a hang or descent from 10. Gains are starting points, checked against the desktop client's gravity rule in a simulation, not in-world: tune them on the desktop Explorer.

```typescript
import { engine, Physics, Transform } from '@dcl/sdk/ecs'
import { Vector3 } from '@dcl/sdk/math'

const owner = engine.addEntity() // the force's owner, one per mechanic
const GAIN = 6 // force per m/s of error
const LEARN = 2 // how fast `trim` adapts
const FALL_GRAVITY = 10, RISE_GRAVITY = 40 // m/s²; the player's mass is 1, so also the force that cancels it
const TRIM_MAX = 10, CAP = 60 // force limits
const LEARN_BAND = 1 // learn only within 1 m/s of the target (anti-windup)
const TELEPORT = 1.5 // m in one tick: a teleport, not motion

const WINDOW = 0.15 // s of samples the vertical speed is measured over

let trim = 0 // learned correction on top of the force that cancels gravity
let clock = 0
let samples: { t: number; y: number }[] = []
const clamp = (v: number, lo: number, hi: number) => Math.max(lo, Math.min(hi, v))

/** targetVy in m/s: +1.5 climbs, 0 hangs, -1.5 descends. `mayGlide`: true while jump is held (the force is 1.5x then). */
export function climbStep(dt: number, targetVy: number, mayGlide: boolean) {
  clock += dt
  const y = Transform.get(engine.PlayerEntity).position.y
  const prev = samples[samples.length - 1]
  const jumped = !prev || Math.abs(y - prev.y) > TELEPORT
  if (jumped) samples = [] // a teleport: start a fresh window
  samples.push({ t: clock, y })
  while (samples.length > 2 && clock - samples[1].t >= WINDOW) samples.shift()
  const first = samples[0]
  const span = clock - first.t
  const vy = span > 0 ? (y - first.y) / span : 0 // speed over the window, never per tick
  const err = targetVy - vy
  if (!jumped && !mayGlide && Math.abs(err) < LEARN_BAND) trim = clamp(trim + LEARN * err * dt, -TRIM_MAX, TRIM_MAX)
  const gravity = targetVy > 0 ? RISE_GRAVITY : FALL_GRAVITY
  const lift = clamp(gravity + trim + GAIN * err, 0, CAP)
  Physics.applyForceToPlayer(owner, Vector3.Up(), lift) // replaces this owner's previous force
}

export function release() {
  Physics.removeForceFromPlayer(owner)
  samples = []
  trim = 0
}
```

The speed is measured over a short window for the reason in **player-avatar** → *Player speed*: the player's `Transform` does not advance every tick, so a per-tick speed swings between 0 and about double. The window here is 0.15 s rather than that section's 0.5 s because a control loop needs a fresh reading: 0.15 s spans several ticks, enough to even out the skipped ones, and the learned `trim` changes slowly, so what noise is left barely moves it.

The same loop steers horizontally (carry the player along a rail, pull them toward a point) with a horizontal target velocity and no learned term. Pair it with a walk-only `InputModifier` so the movement keys don't fight the force (**advanced-input** → *Behavior when frozen*), and read the keys with `inputSystem.isPressed`, which keeps reporting while movement is locked.

## Coordinate Conversion (Local to World Direction)

```typescript
import { Physics, Transform } from '@dcl/sdk/ecs'
import { Vector3 } from '@dcl/sdk/math'

const worldDir = Transform.localToWorldDirection(myEntity, Vector3.create(0, 0, 1))
Physics.applyImpulseToPlayer(worldDir, 20)
```

## Example scenes

No engine-team test scene exercises the `Physics.*` API directly. For the `TriggerArea` + `ColliderLayer` behavior these patterns depend on (which avatar fires a trigger, per-layer semantics), see:

- [5,5-collider-layers](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/5,5-collider-layers) — `TriggerArea`, `Raycast`, `MeshCollider`, and `GltfContainer` across every `ColliderLayer`. `CL_MAIN_PLAYER` = local player only, `CL_PLAYER` = every avatar (local and remote), `CL_PHYSICS` = scene mesh (never fires for avatars), `CL_POINTER` = cursor clicks; masks combine with `|`.
