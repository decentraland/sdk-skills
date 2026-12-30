---
name: animations-tweens
description: "Animate entities in Decentraland: play GLB clips with Animator, tween position/rotation/scale, chain TweenSequences, scroll textures. Use for moving platforms, doors, spinning or bobbing props, animated models, texture scrolling. Not for player emotes (player-avatar / avatar-animations), audio/video (audio-video) or physics (player-physics)."
---

# Animations and Tweens in Decentraland

| Need | Approach |
| --- | --- |
| Play a clip baked into a `.glb` (walk, door opens, flag waves) | `Animator` |
| Move, rotate or scale between two values, or at a constant speed (doors, platforms, spins) | `Tween` |
| Chain or loop tweens (patrols, multi-step doors) | `TweenSequence` |
| Per-frame control: input-driven motion, custom maths | System with `dt` (*Custom Animation Systems*) |

`{baseDir}/references/animation-patterns.md` has the code. Read its section when the task is:

| Task | Section |
| --- | --- |
| Chain looping clips at the seam, or freeze a pose on impact (hit-stop) | *Clock for looping clips and hit-stop* |
| Port SDK6 clip helpers, or call a clip switch every frame | *Clip-switch helper for SDK6 ports* |
| Chase the player or another moving target | *Follow a constantly changing target* |
| Scroll a texture | *Texture Scrolling* |
| Play a long scripted flight or route | *Precomputed path as chained tweens* |
| Show every player the same motion in step, with no networking | *Same motion for every player* |
| Retrigger, redirect, pause or sequence a tween | the section of that name |

## GLTF Animations (Animator)

Plays skeletal, object and shape key (morph target) animations of the entity's `GltfContainer`; without one it has no effect. Clip names are case-sensitive.

```typescript
Animator.create(entity, { states: [
  { clip: 'idle', playing: true, loop: true, speed: 1 },
  { clip: 'attack', playing: false, loop: false, speed: 1.5 }
] })
Animator.playSingleAnimation(entity, 'attack') // stops the others; 3rd arg shouldReset defaults to true
Animator.stopAllAnimations(entity)
const clip = Animator.getClip(entity, 'idle')  // mutable; blend with `weight` (0.0-1.0) on several states
```

### Which clip plays: Animator vs autoplay

- **No `Animator` on a model with clips:** the renderer autoplays a clip of its own choosing, typically the file's first (so it depends on export order), and not stable across models. Fine for a model that only spawns animating. To choose the clip, start still or switch at runtime, add an `Animator` with the intended clip `playing: true`.
- **`playSingleAnimation(entity, clip)` returns `false` and does nothing, with no warning, when `clip` is not in `Animator.states`.** Register every clip you will play in `states[]` when you build the Animator in code. Animators written by the Creator Hub Inspector and by asset packs / smart items already list every clip.
- **Switch clips on transitions, not every frame.** Each `playSingleAnimation` rewrites every state and re-serializes the Animator, and restarts a clip that is already playing from frame 0. Remember the current clip and skip the call when it is unchanged. Read state per frame with `Animator.get()` only.
- **Create the `Animator` in the same tick as the `GltfContainer`.** A model that loads before its `Animator` arrives starts autoplaying, and the mobile client may not stop that clip later. For a model that must start still, list every clip `playing: false` (or the rest clip playing) at spawn.
- **Re-send the `Animator` once a pooled or cached model finishes loading.** On phones, cached models replayed an old clip; the suspected cause is that the states sent with the model never reached the cached copy.
  - Once per load, when `GltfContainerLoadingState` reaches `FINISHED`: `Animator.createOrReplace(entity, { states: Animator.get(entity).states.map((s) => ({ ...s })) })`.
  - `Animator.getMutable(entity)` with nothing changed sends nothing: the SDK skips a component whose bytes match the last ones sent. `createOrReplace` makes it forget them.
  - A re-sent state that is `playing` with `shouldReset: true` restarts its clip. [UNVERIFIED on phones: the fix itself is untested.]
- **Return a pooled model with every state `playing: false`.** If the state was already `true` from the last use, the next grab's `playing: true` changes nothing, is not sent, and the clip does not restart.
- **Name the clip in an `Animator` even when autoplay picks the right one.** Blender's glTF export mode decides clip names (one clip per action, a single `Animation`, or `Scene`), so a re-export can rename the clip and silently stop the model. After each re-export, check the GLB's clip names against `states[]`.
- **A GLB with one clip per armature or per animated object** (Blender's default for several animated objects) needs every one of those states `playing: true`: autoplay picks only one, and `playSingleAnimation` stops the others, so the other parts freeze. Or merge them into one clip at export (**add-3d-models** → *RULE: Always check for animations*, which also covers material animations that never play).

Lazy-registering wrapper, for code that plays clips by name without setting `states[]` up front:

```ts
function playAnim(entity: Entity, clip: string, loop = false) {
  const a = Animator.getMutableOrNull(entity);
  if (!a) return;
  if (!a.states.find((s) => s.clip === clip)) {
    a.states.push({ clip, playing: false, loop, shouldReset: true, speed: 1, weight: 1 });
  }
  Animator.playSingleAnimation(entity, clip, true); // pauses all other states
}
```

To make something follow a bone or node of an animated GLB (a hand's hitbox, a muzzle, a weak spot), bake a socket table offline: **add-3d-models** → *RULE: Following a bone or node of an animated model*.

### Blending, and the mobile client

- **Mobile app: keep at most two clips `playing` on an entity.** When the number of playing clips grows past the largest count so far (minimum two), the mobile client mis-wires its blend tree and the model drops to its bind pose (T-pose).
  - A two-clip weight cross-fade fits. So do more clips set `playing` in the entity's first `Animator` write, so start a multi-armature GLB with all its clips playing.
  - Anything else: hard-cut with `playSingleAnimation` on mobile.
- **Stop a faded-out clip with `playing: false`, not only `weight: 0`.** A clip at weight 0 is still playing and counts toward the two.
- **Desktop: clips blend by layer, in GLB order.** A clip later in the file at weight 1 covers an earlier one whatever that one's weight (layer order not checked for asset-bundle loads). Cross-fade a pair with weights that sum to 1.
- **`shouldReset: true` left on a playing state restarts it on later writes, in some loads.** On desktop, a GLB loaded without asset-bundle animators re-applies every state on each `Animator` change, so a write that only changes another clip's weight (a mouth or blink layer) restarts the body clip. The asset-bundle path ignores `shouldReset`, so the bug can show in one load and not the other. After starting a clip with a reset, set `shouldReset` back to `false` once the restart has landed (about 0.2 s later), before any other write.
- **Keep one clip playing on a skinned model.** On mobile a model with no clip `playing` shows its rest pose, and a one-shot holds its last frame until the states change. For a state that can last indefinitely (an NPC waiting for a click), play a looping clip; in a clip-switch helper, set the target clip `playing: true` before any early return.

### Resting an animated model at its FIRST frame (start-closed doors / graves / lids)

A door, grave or lid GLB whose "closed" pose is **frame 0** of its open clip can spawn **open**: the renderer autoplays the clip and holds its final frame. Keep a state `playing: true` but frozen with `speed: 0` and `loop: false`:

```typescript
// Hold `clip` at its first frame (closed pose), under your control.
export function holdFirstFrame(entity: Entity, clip: string) {
  if (!Animator.has(entity)) Animator.create(entity, { states: [] })
  const a = Animator.getMutable(entity)
  if (!a.states.some((s) => s.clip === clip)) a.states = [...a.states, { clip }]
  Animator.stopAllAnimations(entity)
  const state = Animator.getClipOrNull(entity, clip)
  if (state) { state.playing = true; state.loop = false; state.speed = 0 }
}
```

To open, set the same clip to `speed: 1, playing: true`; to close, play the reverse/close clip. Which clip the renderer autoplays varies: verify per model.

## Detecting Animation Completion

When a non-looping clip finishes, the engine flips that state's `playing` back to `false`. Edge-detect it with the read-only `Animator.get()`; `getClip()` and `getMutable()` mark the component dirty every frame.

```typescript
let wasPlaying = false
engine.addSystem(() => {
	const state = Animator.get(entity).states.find((s) => s.clip === 'Bite')
	const isPlaying = state?.playing ?? false
	if (wasPlaying && !isPlaying) {
		console.log('Bite finished')
		Animator.playSingleAnimation(entity, 'Walk') // chain the next clip
	}
	wasPlaying = isPlaying
})
```

- The flag flips only when the clip ends by itself. `speed: 0` states never finish, and a scene-side `stopAllAnimations()` is your own write (track it yourself).
- **Never hard-block gameplay on the flag.** Where a missed signal would wedge the scene, keep a `timers.setTimeout` fallback sized from the clip length.
- **Looping clips report nothing, so keep your own clock to switch at the seam**, measured from `Date.now()` and started when the model reports `FINISHED`. Rules for the clock, and for hit-stop (`speed` 0 for 0.06–0.26 s on impact): `{baseDir}/references/animation-patterns.md` → *Clock for looping clips and hit-stop*.

## Tweens (Code-Based Animation)

`Tween.create(entity, { mode: Tween.Mode.Move({ start, end }), duration, easingFunction })`, also `Rotate`, `Scale`, `MoveRotateScale` and `TextureMove`. Durations are in **milliseconds**. The `set*` helpers create or replace the Tween:

| Helper | Notes |
| --- | --- |
| `Tween.setMove(entity, start, end, duration, easing?)`, `setRotate`, `setScale` | same arguments |
| `Tween.setMoveRotateScale(entity, { position?, rotation?, scale?, duration })` | simultaneous; give at least one of the three as `{ start, end }`, the omitted ones stay unchanged |
| `Tween.setMoveContinuous(entity, direction: Vector3, speed, duration?)` | speed in m/s |
| `Tween.setRotateContinuous(entity, direction: Quaternion, speed, duration?)` | speed in **degrees per second**, negative reverses. The quaternion gives only the **axis**; its angle is ignored |
| `Tween.setTextureMove(entity, start: Vector2, end: Vector2, duration, movementType?, easing?)` | see below |
| `Tween.setTextureMoveContinuous(entity, direction: Vector2, speed, movementType?, duration?)` | speed in UV units/s |

- **In the continuous helpers the third argument is speed, not a duration.** The optional `duration` is a stop-after time in ms; `0` or omitted runs forever.
- **One Tween per entity.** For motions one tween cannot express, stack parents with one tween each (move pivot, rotation pivot, visual). Leave alone any `Transform` field a running tween drives: a system writing it makes the entity flicker.
- **Control:** `Tween.getMutable(entity).playing = false` pauses. `currentTime` is a **fraction of `duration` (0 to 1)**, not milliseconds. `Tween.deleteFrom(entity)` removes, `Tween.has(entity)` checks.
- **Retrigger:** use `Tween.createOrReplace` (and `TweenSequence.createOrReplace`) when the entity may already have a tween, with `currentTime: 0` to restart from `start`.
- **A `Rotate` tween takes the shorter way round.** `start` and `end` are quaternions, so 0° to 360° is the same orientation and does not move, and a 180° leg has no preferred direction. For a steady spin use `setRotateContinuous`; for a stepped one, chain legs under 180° (three of 120°).
- **Completion:** `tweenSystem.tweenCompleted(entity)` in a system is true on the frame the tween finishes.
- **Texture scrolling:** `movementType` is `TextureMovementType.TMT_OFFSET` (default, scrolls the UV offset) or `TMT_TILING` (animates the tiling). The texture needs `wrapMode: TextureWrapMode.TWM_REPEAT` to tile seamlessly. On mobile a playing texture tween resets the material's `tiling` to 1 (**sdk-scenes** → `references/mobile-parity.md`).
- **Easing:** `EasingFunction.EF_LINEAR`, or `EF_EASEIN…`, `EF_EASEOUT…`, `EF_EASE…` followed by `QUAD`, `SINE`, `EXPO`, `ELASTIC`, `BOUNCE`, `BACK`, `CUBIC`, `QUART`, `QUINT` or `CIRC` (`EF_EASEOUTQUAD`, `EF_EASESINE`).
- **An intro animation or tween started at scene startup plays out behind the loading screen.** Start it when `EngineInfo.sceneHidden` flips to `false` (**scene-runtime**).

**PITFALL: omitting `start` on Move does NOT mean "current position".** An unset `start` is `(0,0,0)`, so the entity teleports to the scene origin first; a stale hardcoded `start` teleports it there. To move from wherever it is now, or redirect it mid-travel, pass `Transform.get(entity).position`: the engine writes the tweened Transform back every frame, so that read is the live position.

**PITFALL — a CONSTANTLY changing target needs `setMoveContinuous`, not repeated `setMove`.** That live read trails the renderer by 1-3 frames, so re-creating a Move tween every frame snaps the entity backwards each time: visible **stutter**. A higher re-aim threshold only makes it coarser. Continuous modes start from the renderer's own live transform, so replacing them never snaps. Discrete retargeting (clicks, waypoints) is fine with `setMove`.

**Cost at scale:** the write-back is a message to the scene every frame for every active tween. A few are free; about 200 looping tweens produced about 100 messages per tick and took about 10% of an idle tick in one scene. For many ambient movers, prefer a looping clip baked into the model, or run the tweens only near the player (**optimize-scene** → *Activity gates*).

**Delete a one-shot `Tween` once it completes.** The SDK serializes every `Tween` component every tick, finished or not. On `tweenSystem.tweenCompleted(entity)`, call `Tween.deleteFrom(entity)` and write the end value into `Transform` yourself so the pose is exact.

## Tween Sequences (Chained Animations)

`TweenSequence.create(entity, { sequence: [...tweenConfigs], loop })` on an entity with a `Tween`: that base tween is the first leg, `sequence[]` holds the rest, and each leg's `start` must match the previous leg's end. `loop` is `TweenLoop.TL_RESTART` or `TweenLoop.TL_YOYO` (reverse at each end); omit it to play once.

**Empty sequence loops the base Tween.** `TweenSequence.create(entity, { sequence: [], loop: TweenLoop.TL_YOYO })` makes a single move, rotate, scale or texture tween repeat forever: `TL_YOYO` for bobbing, `TL_RESTART` for a hard reset each cycle.

**Delay a tween without a timer.** Make the first leg a zero-motion `Move` (`start` and `end` both the start position, `duration` = the delay) and the real tween the next leg, so staggered starts need no timer per item. Or create the tween with `playing: false`, which holds its start value, and flip `playing` later. On mobile keep holds longer than a few frames.

**Who runs the sequence.** The desktop client runs sequences itself. On mobile (app 1.16.6 and earlier, checked 2026-12) the SDK runs them from inside the scene, writing each leg as a new `Tween` when the previous one completes. There:

- **Each leg starts a scene tick or more after the previous one ends**, so a sequence runs longer than the sum of its durations and a loop hitches at the seam. Never time follow-up logic on summed durations.
- **`TL_YOYO` reverses only the last leg of a multi-leg sequence**, not the whole path, and throws `Invalid tween` when that leg is a `MoveRotateScale`. For a there-and-back path, list the return legs in `sequence` and use `TL_RESTART`.
- **A looping tween replays its own `currentTime` every cycle**, so it cannot serve as a phase offset; see `{baseDir}/references/animation-patterns.md` → *Same motion for every player*.
- **Delete the `TweenSequence` along with the `Tween`** when the motion ends or is replaced. A leftover sequence (an empty looping one included) reverses or restarts the next `Tween` you write on that entity.

**`tweenCompleted` on a sequence differs per client:** desktop reports only the end of the whole sequence (never, when it loops), mobile the end of each leg. To run code after a leg, use no `TweenSequence`: start the next `Tween` yourself each time `tweenSystem.tweenCompleted(entity)` is true.

Other mobile gaps: `{baseDir}/../sdk-scenes/references/mobile-parity.md`.

## Custom Animation Systems

For motion a tween cannot express, write `Transform.getMutable(entity)` from a system, marking the entities with a custom component (e.g. `Spinner`). Each moving entity costs a CRDT update per frame, so keep it to a few.

**Material values (a pulsing glow, a fade, a colour cycle) are not tweenable**, and rebuilding the material every frame is costly: quantise and write on change, or animate a texture or a transform instead (**advanced-rendering** → *Emissive (Glow Effects)*).

### Following / easing toward a moving goal: tween first, `dt`-based smoothing second

- **Default: `Tween.setMoveContinuous` / `setRotateContinuous`** for a pet, homing pickup or follower, re-aimed only when the direction changes materially. The motion is frame-rate independent with no per-frame writes. It moves at **constant speed** and has no destination: stop it with `Tween.deleteFrom` on a distance check, or the stop-after `duration`. Full chase loop: `{baseDir}/references/animation-patterns.md` → *Follow a constantly changing target*.
- **Use a system** when the motion must *decelerate into* the goal, or the eased value is not a transform (volume, a UI number, a material color).
- **In a system, never use a fixed lerp factor per frame** (`x += (goal - x) * 0.1`): the feel changes with the player's frame rate. Make the factor depend on `dt` (seconds):

```typescript
const RATE = 8 // per second; ~5 = floaty, ~12 = snappy
engine.addSystem((dt) => {
  const pos = Transform.get(follower).position
  const goal = Transform.get(engine.PlayerEntity).position
  if (Vector3.distanceSquared(pos, goal) < 0.0001) return // settled: stop writing
  const t = 1 - Math.exp(-RATE * dt)                      // same feel at any frame rate
  Transform.getMutable(follower).position = Vector3.lerp(pos, goal, t)
})
```

For rotations use `Quaternion.slerp(current, target, t)`; for plain numbers, `Scalar.lerp` (all from `@dcl/sdk/math`).

### Smoothing motion your code steps every tick (custom physics, AI)

A `Transform` written once per scene tick stutters when the scene runs slower than the display. Hand each step to the renderer as a **one-tick linear tween**: `Tween.setMove(entity, lastPosition, newPosition, Math.max(1, dt * 1000), EasingFunction.EF_LINEAR)`, where `lastPosition` is the position *you* sent last tick, not `Transform.get(entity)` (which trails and snaps back). The model is drawn one tick behind the simulation, which does not show.

- Skip the write when the position is unchanged. For a jump (respawn, teleport), `Tween.deleteFrom(entity)` and write the `Transform` directly, or the entity slides across the scene.
- Put the position on a parent and the rotation (`Tween.setRotate`, same duration) on a child.
- **It costs a component update and a new renderer tween per entity every tick.** Keep it to tens of entities, not hundreds, and let still or distant ones fall back to plain `Transform` writes. For motion you can describe in advance (a lift, a patrol), set one tween for the whole leg.

### Moving or removing a floor the player stands on

The Explorer carries an avatar with the collider it stands on, through **any** change to that collider's `Transform`: moving, rotating, or scaling it to zero. Move platforms and lifts with a `Tween`, so the avatar rides them.

- **Never reuse or hide a platform someone may stand on by changing its `Transform`:** that drags the player along. Take the collider away first (`invisibleMeshesCollisionMask` / `MeshCollider` to `CL_NONE`, or delete the collider), wait one frame, then move or hide the visual, and use another entity for the new position.
- **Scene logic that needs a tweened platform's exact position this frame** should compute it from the same timeline (same start, duration and linear easing) rather than read `Transform` back, which trails by 1–3 frames. With any other easing or duration the two drift apart.

## Example scenes

- [73,-8-animator-tests-shark](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/73,-8-animator-tests-shark): two clips, `weight` and a concurrent blend.
- [73,-9-animation-finish](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/73,-9-animation-finish): clip completion and chaining.
- [78,-4-tweens](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/78,-4-tweens): every tween mode, pause toggle, mixed-mode `TweenSequence`.
- [77,-5-tweens-moving-platforms](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/77,-5-tweens-moving-platforms): bobbing and multi-waypoint platforms, retrigger from a `TriggerArea`.
- [79,-4-tween-following-cube](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/79,-4-tween-following-cube): chasing the player with `setMoveContinuous` vs the jittery `setMove`, switched live.
- [0,3-texture-movement](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/0,3-texture-movement): `TMT_OFFSET` vs `TMT_TILING`, loops.
- [10,0-move-to-test](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/10,0-move-to-test): per-frame spin system with a `Spinner` component.
