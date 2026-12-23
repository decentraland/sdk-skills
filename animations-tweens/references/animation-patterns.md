# Animation & Tween Patterns

## GLTF Animations (Animator)

### Basic Setup
```typescript
import { engine, Transform, GltfContainer, Animator } from '@dcl/sdk/ecs'
import { Vector3 } from '@dcl/sdk/math'

const character = engine.addEntity()
Transform.create(character, { position: Vector3.create(8, 0, 8) })
GltfContainer.create(character, { src: 'assets/Models/character.glb' })

Animator.create(character, {
  states: [
    { clip: 'idle', playing: true, loop: true, speed: 1 },
    { clip: 'walk', playing: false, loop: true, speed: 1 },
    { clip: 'attack', playing: false, loop: false, speed: 1.5 }
  ]
})

Animator.playSingleAnimation(character, 'walk')
Animator.stopAllAnimations(character)
```

### Switching Animations
```typescript
function playAnimation(entity: Entity, clipName: string) {
  const animator = Animator.getMutable(entity)
  for (const state of animator.states) {
    state.playing = false
  }
  const state = animator.states.find(s => s.clip === clipName)
  if (state) {
    state.playing = true
  }
}
```

### Animator Extras
```typescript
const clip = Animator.getClip(entity, 'Walk')

// shouldReset: restart from beginning when re-triggered
Animator.playSingleAnimation(entity, 'Attack', true)

// weight: blend between animations (0.0 to 1.0)
const anim = Animator.getMutable(entity)
anim.states[0].weight = 0.5
anim.states[1].weight = 0.5
```

Two clips blended is the mobile limit; when a cross-fade ends, set the outgoing clip `playing: false` as well as `weight: 0` (SKILL.md → *Blending, and the mobile client*).

### Clip-switch helper for SDK6 ports

**Scope:** this applies when you write your own clip-switch helper that mutates `Animator.states` directly (`s.playing`, `s.loop`, `s.shouldReset`) and that helper is invoked from a per-frame caller (an `engine.addSystem` update, an `inputSystem`/raycast callback that fires every tick, or any code path that runs each frame). The most common reason to write such a helper is porting an SDK6 scene that used lazy clip registration or `noLoop + revertToIdle` semantics (**migrate-sdk6-to-sdk7**).

**Why it matters.** A naive helper looks like this:

```ts
function playClip(entity: Entity, name: string, loop: boolean) {
  const a = Animator.getMutableOrNull(entity);
  if (!a) return;
  for (const s of a.states) {
    if (s.clip === name) {
      s.playing = true;
      s.loop = loop;
      s.shouldReset = true; // <-- rewritten every tick if helper is called per-frame
    } else {
      s.playing = false;
    }
  }
}
```

Called every frame, this calls `Animator.getMutableOrNull()` each tick, which marks the entity dirty in the CRDT layer. The ECS then serializes the component to bytes and compares against the last-sent snapshot. Since the values are identical frame-to-frame, the CRDT suppression layer silently drops the update — the animation will NOT freeze. However, the per-frame serialization and byte comparison is unnecessary overhead that should be avoided.

**Note on `Animator.playSingleAnimation`.** `playSingleAnimation` is NOT idempotent — it writes `playing=false, shouldReset=true` on every state in a loop, then `playing=true, shouldReset=<arg>` on the target. Calling it per-frame triggers the same unnecessary serialization overhead. Prefer to call `playSingleAnimation` from one-shot transitions (`onPointerDown`, state-machine edges) rather than from a system tick.

**Fix — track the last-applied clip and short-circuit:**

```ts
type Anim = { entity: Entity; lastClip?: string };

function playClip(a: Anim, name: string, loop: boolean) {
  if (a.lastClip === name) return; // already applied — skip redundant serialization
  const an = Animator.getMutableOrNull(a.entity);
  if (!an) return;
  for (const s of an.states) {
    if (s.clip === name) {
      s.playing = true;
      s.loop = loop;
      s.shouldReset = true;
    } else {
      s.playing = false;
    }
  }
  a.lastClip = name;
}
```

The short-circuit avoids calling `getMutableOrNull()` on unchanged frames, eliminating the per-frame serialization overhead. The CRDT delta is only sent on actual clip transitions.

**SDK6-port subtlety — `noLoop + revertToIdle`.** An SDK6-style helper that takes `(clipName, noLoop, durationSec)` and schedules a `timers.setTimeout` (from `@dcl/sdk/ecs`) to revert to an idle clip must:

- On a same-clip re-call (e.g. the player holds the beam and "Hit" keeps being requested every frame), **only refresh the timer** (clear + reschedule) so the clip keeps replaying for as long as input is held. Leave `Animator.states` as it is.
- When the revert-to-idle timer fires, **clear `lastClip` before re-calling the helper with the idle clip** — otherwise the short-circuit prevents the idle from being applied if `lastClip` already equals the idle name from a prior tick.

**When to prefer `Animator.playSingleAnimation`.** It's the canonical write: pauses all other states in one pass and accepts a `resetCursor` argument (defaults to `true`). It's not idempotent — but it's the right call site when the trigger is a one-shot event. The custom-helper pattern only exists when porting SDK6 code that needs lazy clip registration (see the `playAnim` wrapper in SKILL.md) or `noLoop + revertToIdle` semantics.


---

## Tweens

### Move
```typescript
import { engine, Transform, Tween, EasingFunction } from '@dcl/sdk/ecs'
import { Vector3 } from '@dcl/sdk/math'

const box = engine.addEntity()
Transform.create(box, { position: Vector3.create(2, 1, 8) })

Tween.create(box, {
  mode: Tween.Mode.Move({
    start: Vector3.create(2, 1, 8),
    end: Vector3.create(14, 1, 8)
  }),
  duration: 2000,
  easingFunction: EasingFunction.EF_EASESINE
})
```

### Rotate
```typescript
Tween.create(box, {
  mode: Tween.Mode.Rotate({
    start: Quaternion.fromEulerDegrees(0, 0, 0),
    end: Quaternion.fromEulerDegrees(0, 90, 0) // 0 to 360 is the same orientation and would not move
  }),
  duration: 3000,
  easingFunction: EasingFunction.EF_LINEAR
})

// Continuous rotation: spin slowly around Y forever.
// 3rd arg is SPEED in DEGREES PER SECOND (here: 1 deg/sec, so a full turn takes 360s), not a duration.
// The quaternion supplies only the rotation AXIS (its angle magnitude is ignored); negative speed reverses.
Tween.setRotateContinuous(myEntity, Quaternion.fromEulerDegrees(0, 45, 0), 1)
```

### Scale
```typescript
Tween.create(box, {
  mode: Tween.Mode.Scale({
    start: Vector3.create(1, 1, 1),
    end: Vector3.create(2, 2, 2)
  }),
  duration: 1000,
  easingFunction: EasingFunction.EF_EASEOUTBOUNCE
})
```

### Multiple Transformations
```typescript
Tween.setMoveRotateScale(mrsEntity, {
  position: { start: Vector3.create(14, 1, 2), end: Vector3.create(14, 3, 2) },
  rotation: { start: Quaternion.fromEulerDegrees(0, 0, 0), end: Quaternion.fromEulerDegrees(0, 180, 90) },
  scale: { start: Vector3.One(), end: Vector3.create(2, 0.5, 2) },
  duration: 2000
})
```

---

## Tween Sequences

On the mobile client the SDK drives these legs from inside the scene, so each leg starts a tick or more after the previous one ends and a looping leg replays its own `currentTime`: SKILL.md → *Tween Sequences* → *Who runs the sequence*.

```typescript
import { TweenSequence, TweenLoop } from '@dcl/sdk/ecs'

Tween.create(box, {
  mode: Tween.Mode.Move({
    start: Vector3.create(2, 1, 8),
    end: Vector3.create(14, 1, 8)
  }),
  duration: 2000,
  easingFunction: EasingFunction.EF_EASESINE
})

TweenSequence.create(box, {
  sequence: [
    {
      mode: Tween.Mode.Move({
        start: Vector3.create(14, 1, 8),
        end: Vector3.create(2, 1, 8)
      }),
      duration: 2000,
      easingFunction: EasingFunction.EF_EASESINE
    }
  ],
  loop: TweenLoop.TL_RESTART
})
```

---

## Tween Helper Methods

```typescript
import { Tween, EasingFunction } from '@dcl/sdk/ecs'

Tween.setMove(entity,
  Vector3.create(0, 1, 0), Vector3.create(0, 3, 0),
  1500, EasingFunction.EF_EASEINBOUNCE
)

Tween.setRotate(entity,
  Quaternion.fromEulerDegrees(0, 0, 0), Quaternion.fromEulerDegrees(0, 180, 0),
  2000, EasingFunction.EF_EASEOUTQUAD
)

Tween.setScale(entity,
  Vector3.One(), Vector3.create(2, 2, 2),
  1000, EasingFunction.EF_LINEAR
)
```

---

## Continuous Tweens

3rd arg is **speed**, NOT a duration. For move it is units/sec along the direction vector; for rotate it is **degrees/sec** and the quaternion supplies only the rotation axis (angle magnitude ignored — see SKILL.md).
Optional final `duration` is a stop-after time in **milliseconds** (`0` / omitted = forever).

```typescript
// Move forward at 0.5 m/s, forever
Tween.setMoveContinuous(entity, Vector3.Forward(), 0.5)

// Move forward at 0.5 m/s, stop after 3 seconds
Tween.setMoveContinuous(entity, Vector3.Forward(), 0.5, 3000)

// Rotate around Y at 1 deg/sec (full turn = 360s), forever
Tween.setRotateContinuous(entity, Quaternion.fromEulerDegrees(0, 45, 0), 1)
```

---

## Follow a constantly changing target (chase / homing)

Use `setMoveContinuous`, **not** a `setMove` tween re-created every frame. The re-created-Move approach stutters: `Transform.get(entity).position` is what the renderer last wrote back over CRDT (~1-3 frames stale), and the renderer applies that `start` immediately, so the entity snaps backwards on every re-aim. A direction + speed has no scene-supplied start to disagree with the renderer, so replacing it mid-motion never snaps.

```typescript
const CHASE_SPEED = 3 // meters/second
const STOP_DISTANCE = 1 // stop this far short of the target
let lastDir: Vector3 | null = null // direction of the running tween

engine.addSystem(() => {
  if (!Transform.has(engine.PlayerEntity)) return
  const playerPos = Transform.get(engine.PlayerEntity).position
  const myPos = Transform.get(chaser).position

  if (Vector3.distance(myPos, playerPos) <= STOP_DISTANCE) {
    // A continuous tween has no destination — the stop check is what ends the chase
    if (Tween.has(chaser)) Tween.deleteFrom(chaser)
    lastDir = null
    return
  }

  const direction = Vector3.subtract(playerPos, myPos)
  direction.y = 0 // stay grounded even if the player jumps
  const dir = Vector3.normalize(direction)
  if (lastDir && Vector3.dot(dir, lastDir) > 0.99) return // re-aim only on a real change (about 8 degrees)
  lastDir = dir
  Tween.setMoveContinuous(chaser, dir, CHASE_SPEED)
})
```

Notes: because the stop check has to round-trip to the renderer, the entity can drift slightly inside `STOP_DISTANCE` before halting. Discrete retargeting (clicks, waypoints) is still fine with `setMove` — see "Move from the current position". (verified in [`79,-4-tween-following-cube`](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/79,-4-tween-following-cube), which switches between both modes live)

---

## Texture Scrolling

```typescript
import { Vector2 } from '@dcl/sdk/math'
import { TextureMovementType, TextureWrapMode } from '@dcl/sdk/ecs'

// The material texture must use TWM_REPEAT for seamless tiling:
// Material.Texture.Common({ src, wrapMode: TextureWrapMode.TWM_REPEAT, tiling, offset })

// From UV (0,0) to (1,0) over 2 seconds. movementType defaults to TMT_OFFSET.
Tween.setTextureMove(entity, Vector2.create(0, 0), Vector2.create(1, 0), 2000)

// Animate the TILING instead of the offset (TMT_TILING).
Tween.setTextureMove(
  entity, Vector2.create(1, 1), Vector2.create(2, 2), 4000,
  TextureMovementType.TMT_TILING
)

// Continuous scroll: 3rd arg is SPEED in UV units/sec (not a duration).
// Scroll up the V axis at 0.5 UV/sec, forever.
Tween.setTextureMoveContinuous(entity, Vector2.create(0, 1), 0.5)
```

`TextureMovementType.TMT_OFFSET = 0` (default) | `TMT_TILING = 1`. Signatures (verified against SDK source):
`setTextureMove(entity, start, end, duration, movementType?, easingFunction?)` — movementType 5th, easing 6th.
`setTextureMoveContinuous(entity, direction, speed, movementType?, duration?)` — movementType 4th, stop-after duration 5th.

---

## Loop a base Tween with an empty sequence

An empty `TweenSequence` loops the entity's plain `Tween` — no steps needed. Idiomatic for a single move/rotate/scale/texture tween that should repeat forever.

```typescript
Tween.setMove(platform, Vector3.create(2, 1.5, 8), Vector3.create(2, 1.5, 10), 2000)
TweenSequence.create(platform, { sequence: [], loop: TweenLoop.TL_YOYO }) // bob back and forth

// One-directional repeat (e.g. scrolling texture): TL_RESTART
Tween.setTextureMove(plane, Vector2.create(1, 1), Vector2.create(2, 2), 4000, TextureMovementType.TMT_TILING)
TweenSequence.create(plane, { sequence: [], loop: TweenLoop.TL_RESTART })
```

---

## Precomputed path as chained tweens

A long route (a plane's flight, a ship's circuit, a creature's dash pattern) simulated once at startup and played as renderer tweens: no per-frame `Transform` writes, and the scene does work only at keyframe boundaries.

- Simulate the whole route once and sample it at a fixed interval into keyframes (position, rotation, scale).
- One `Tween.Mode.MoveRotateScale` tween per segment carries position, rotation and scale together.
- A system reads the time elapsed since the route started from `Date.now()` (summed `dt` is capped at 0.1 s per tick and falls behind after a hitch) and, when it crosses into a new segment, writes the next pair of keyframes as one linear tween. If the boundary is noticed late, start the new tween partway in with `currentTime`, so the object never lags behind its timeline.
- Compute any position you need (for a hit test, a splash) from the same timeline, not from `Transform`, which trails the renderer.

```typescript
import { engine, Entity, Tween, EasingFunction } from '@dcl/sdk/ecs'
import { Quaternion, Vector3 } from '@dcl/sdk/math'

type Key = { position: Vector3; rotation: Quaternion; scale: Vector3 }

const KEY_SECONDS = 0.5
let keys: Key[] = [] // sampled once from your simulation
let startMs = 0
let currentKey = -1

function playRoute(mover: Entity) {
  if (keys.length < 2) return // a route needs two keyframes
  startMs = Date.now()
  currentKey = -1
  engine.addSystem(() => {
    const t = (Date.now() - startMs) / 1000 // wall time: summed dt lags after a hitch
    const key = Math.min(Math.floor(t / KEY_SECONDS), keys.length - 2)
    if (key === currentKey) return
    currentKey = key
    const progress = Math.min(Math.max(t / KEY_SECONDS - key, 0), 1) // noticed late: start that far in
    Tween.createOrReplace(mover, {
      mode: Tween.Mode.MoveRotateScale({
        position: { start: keys[key].position, end: keys[key + 1].position },
        rotation: { start: keys[key].rotation, end: keys[key + 1].rotation },
        scale: { start: keys[key].scale, end: keys[key + 1].scale }
      }),
      duration: KEY_SECONDS * 1000,
      easingFunction: EasingFunction.EF_LINEAR,
      currentTime: progress
    })
  }, undefined, 'route')
}
```

Remove the system (`engine.removeSystem('route')`, deferred with `timers.setTimeout(..., 0)` when called from inside a system or callback: **scene-runtime** → *Adding and removing systems mid-tick*) and `Tween.deleteFrom` the entities when the route ends. On mobile a looping tween replays its own `currentTime` (SKILL.md → *Who runs the sequence*); these one-shot segments are each written fresh, so that does not apply.

## Same motion for every player (derive it from something already shared)

Motion that every player should see in step (a rotating platform, a floating prop, a cycling door, a light show) needs no `syncEntity` or messages when its phase can be computed from a value every client already agrees on. Each client derives the motion from that value, so late joiners land on the right phase for free. Possible references:

- **The device clock (`Date.now()`)**: every scene has it, so it suits ambient loops that run forever. The example below uses it.
- **A start time that is already synced**: a `startedAt` timestamp in a synced component or sent once by the server (store it as `Schemas.Int64`, **multiplayer-sync**). Phase from `Date.now() - startedAt` to start the motion at an event and keep everyone aligned.
- **Media or game state every client sees**: a video's `currentOffset` for a show cued to a video (**audio-video**), or the state of a synced entity (a round's phase drives which animation plays).

Only the reference is shared; the motion itself is never sent.

```typescript
import { engine, Transform, Tween, EasingFunction } from '@dcl/sdk/ecs'
import { Quaternion, Vector3 } from '@dcl/sdk/math'

const PERIOD_MS = 120_000 // one revolution

// The phase lives on a parent; the child's tween always starts at 0.
// (A looping tween replays its own currentTime every cycle, so currentTime is no phase offset.)
const phase = engine.addEntity()
Transform.create(phase, {
  position: Vector3.create(32, 40, 32),
  rotation: Quaternion.fromEulerDegrees(0, ((Date.now() % PERIOD_MS) / PERIOD_MS) * 360, 0),
})
const orbiter = engine.addEntity()
Transform.create(orbiter, { parent: phase })
// a steady spin at 360° per period keeps the child in step
Tween.setRotateContinuous(orbiter, Quaternion.fromEulerDegrees(0, 90, 0), 360 / (PERIOD_MS / 1000))
// parent the model to `orbiter` at a radius (e.g. position x = 20) to make it circle
```

- For motion that cannot be phased with a parent rotation (a back-and-forth move), start the looping tween at the next cycle boundary instead: `timers.setTimeout(start, PERIOD_MS - (Date.now() % PERIOD_MS))`, with `timers` imported from `@dcl/sdk/ecs`.
- Discrete timed events work the same way: pick the variant from the reference (`new Date().getUTCHours() % variants.length` with the clock).
- Device clocks differ by seconds and clients drift over a long session (frame hitches), so keep clock-derived motion to cosmetic state. Re-phase periodically if the alignment matters, for example on each cycle boundary.

---

## Retrigger / replace a running tween

Use `createOrReplace` when the entity may already have a tween (e.g. re-triggered mid-motion). `currentTime: 0` restarts from the beginning — i.e. from `start`, not from where the entity is now. To CONTINUE from the entity's live position instead, read the Transform for `start` — see the next section.

```typescript
Tween.createOrReplace(platform, {
  mode: Tween.Mode.Move({ start: posA, end: posB }),
  duration: 2000,
  easingFunction: EasingFunction.EF_LINEAR,
  currentTime: 0 // in case it was already moving
})
TweenSequence.createOrReplace(platform, {
  sequence: [
    { mode: Tween.Mode.Move({ start: posB, end: posA }), duration: 2000, easingFunction: EasingFunction.EF_LINEAR }
  ]
}) // omit `loop` for a one-shot there-and-back
```

---

## Move from the current position (retarget mid-travel)

The engine writes the tweened entity's interpolated Transform back to the scene every frame a tween is active, so `Transform.get(entity).position` is the live mid-flight position. Passing it as `start` moves the entity from wherever it currently is — and calling the helper again while a previous tween is still running smoothly redirects it mid-travel (the `set*` helpers use `createOrReplace`, which re-triggers even with identical values). No snap, no teleport. (verified in `79,-4-tween-following-cube`)

```typescript
import { engine, Transform, Tween, EasingFunction, pointerEventsSystem, InputAction } from '@dcl/sdk/ecs'
import { Vector3 } from '@dcl/sdk/math'

function moveTo(target: Vector3) {
  // start = the LIVE position — correct even while a previous tween is still mid-flight
  Tween.setMove(mover, Transform.get(mover).position, target, 2500, EasingFunction.EF_EASEOUTQUAD)
}

// Wire several clickable pads; clicking another pad mid-travel
// redirects the mover smoothly from wherever it currently is.
for (const { pad, target } of pads) {
  pointerEventsSystem.onPointerDown(
    { entity: pad, opts: { button: InputAction.IA_POINTER, hoverText: 'Move here' } },
    () => moveTo(target)
  )
}
```

**WARNING — omitting `start` is NOT "current position".** An unset `start` is treated as `(0,0,0)`: the entity teleports to the scene origin before moving. A hardcoded stale `start` likewise causes a visible teleport to that point before the motion begins. Always read `Transform.get(entity).position` when you mean "from here".

---

## Pause / toggle / remove a continuous tween

```typescript
const comp = Tween.getMutableOrNull(entity)
if (comp) { comp.playing = !comp.playing }   // toggle pause/resume
else { Tween.setMoveContinuous(entity, Vector3.create(0, 1, 0), 1, 5000) } // first click: create

if (Tween.has(entity)) Tween.deleteFrom(entity) // remove tween entirely (stops it)
```

---

## Pause / Reset a Tween

```typescript
const tween = Tween.getMutable(entity)
tween.playing = false   // pause
tween.currentTime = 0   // reset to beginning
tween.playing = true    // resume
```

---

## Yoyo Loop Mode

```typescript
TweenSequence.create(entity, {
  sequence: [{ duration: 1000, ... }],
  loop: TweenLoop.TL_YOYO
})
```

---

## Detecting Tween Completion

```typescript
engine.addSystem(() => {
  if (tweenSystem.tweenCompleted(entity)) {
    console.log('Tween finished on', entity)
  }
})
```

---

## Custom Animation System

```typescript
function spinSystem(dt: number) {
  for (const [entity] of engine.getEntitiesWith(Transform, Spinner)) {
    const transform = Transform.getMutable(entity)
    const spinner = Spinner.get(entity)
    const currentRotation = Quaternion.toEulerAngles(transform.rotation)
    transform.rotation = Quaternion.fromEulerDegrees(
      currentRotation.x,
      currentRotation.y + spinner.speed * dt,
      currentRotation.z
    )
  }
}

engine.addSystem(spinSystem)
```
