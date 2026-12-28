# Animation & Tween Patterns

Rules and signatures are in SKILL.md; this file holds the longer code. Imports come from `@dcl/sdk/ecs` and `@dcl/sdk/math`.

## Clock for looping clips and hit-stop

For clips that must chain seamlessly (an idle that turns into a wave, a bird's glide into a flap), author them to share their first and last pose, read each clip's length from its last keyframe, and keep a scene clock per model:

- Start the clock when `GltfContainerLoadingState` reaches `FINISHED`, since the renderer starts the clip only once the model is in. Add a timeout fallback: the mobile client may never report `FINISHED` (`{baseDir}/../sdk-scenes/references/mobile-parity.md`).
- Measure it from `Date.now()` anchored at the clip start, not from summed `dt`: system `dt` is capped at 0.1 s, so a summed clock falls behind after a hitch while the renderer keeps playing.
- Write the `Animator` only at a switch, and keep `speed` constant mid-clip, or the clock drifts from what plays (hit-stop below is the exception).
- Switch when the clock crosses the clip's end. If the crossing is noticed more than about two frames late, the clip is already into its next loop: wait for the following end.

**Hit-stop:** on an impact, set the playing state's `speed` to 0 for 0.06–0.26 s and back to its old value, writing the `Animator` only at those two moments.

- Pause the clip clock for the same span (shift its `Date.now()` anchor by the pause). Each speed write reaches the renderer a frame or so late, so re-anchor the clock at the next switch.
- Stop the scene's own game clock for the same span (`{baseDir}/../scene-runtime/references/mode-scope.md` → *Game-time job queue*), so attacks and timers freeze with the pose.

## Clip-switch helper for SDK6 ports

For your own helper that mutates `Animator.states` and is called every frame, usually ported from SDK6 code with lazy clip registration or `noLoop + revertToIdle` semantics (**migrate-sdk6-to-sdk7**). Per-frame identical writes do not freeze the animation (the SDK drops the unchanged bytes), but they serialize the component every tick, so track the last-applied clip and short-circuit. For one-shot triggers, prefer `Animator.playSingleAnimation`.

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

A helper that takes `(clipName, noLoop, durationSec)` and schedules a `timers.setTimeout` (from `@dcl/sdk/ecs`) to revert to idle must:

- On a same-clip re-call (the player holds the beam and "Hit" is requested every frame), **only refresh the timer** (clear + reschedule). Leave `Animator.states` as it is.
- When the timer fires, **clear `lastClip` before calling the helper with the idle clip**, or the short-circuit can skip the idle.

## Tween Sequences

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

Loop a single tween with an empty sequence:

```typescript
Tween.setMove(platform, Vector3.create(2, 1.5, 8), Vector3.create(2, 1.5, 10), 2000)
TweenSequence.create(platform, { sequence: [], loop: TweenLoop.TL_YOYO }) // bob back and forth
```

## Multiple Transformations

```typescript
Tween.setMoveRotateScale(mrsEntity, {
  position: { start: Vector3.create(14, 1, 2), end: Vector3.create(14, 3, 2) },
  rotation: { start: Quaternion.fromEulerDegrees(0, 0, 0), end: Quaternion.fromEulerDegrees(0, 180, 90) },
  scale: { start: Vector3.One(), end: Vector3.create(2, 0.5, 2) },
  duration: 2000
})
```

## Follow a constantly changing target (chase / homing)

Why not a re-created `setMove`: SKILL.md → *PITFALL — a CONSTANTLY changing target*.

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

The stop check has to round-trip to the renderer, so the entity can drift slightly inside `STOP_DISTANCE` before halting.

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

## Retrigger / replace a running tween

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

## Move from the current position (retarget mid-travel)

Calling the helper again while a tween runs redirects the entity smoothly; the `set*` helpers re-trigger even with identical values.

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

## Pause / toggle / remove a continuous tween

```typescript
const comp = Tween.getMutableOrNull(entity)
if (comp) { comp.playing = !comp.playing }   // toggle pause/resume
else { Tween.setMoveContinuous(entity, Vector3.create(0, 1, 0), 1, 5000) } // first click: create

if (Tween.has(entity)) Tween.deleteFrom(entity) // remove tween entirely (stops it)
```
