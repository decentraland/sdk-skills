---
name: animations-tweens
description: "Animate entities in Decentraland: play GLB clips with Animator, tween position/rotation/scale, chain TweenSequences, scroll textures. Use for moving platforms, doors, spinning or bobbing props, animated models, texture scrolling. Not for player emotes (player-avatar / avatar-animations), audio/video (audio-video) or physics (player-physics)."
---

# Animations and Tweens in Decentraland

## When to Use Which Animation Approach

| Need                                   | Approach             | When                                                                          |
| -------------------------------------- | -------------------- | ----------------------------------------------------------------------------- |
| Play animation baked into a .glb model | `Animator`           | Character walks, door opens, flag waves — any animation from Blender/Maya     |
| Move/rotate/scale an entity smoothly   | `Tween`              | Sliding doors, floating platforms, growing objects — procedural A-to-B motion |
| Chain multiple animations in sequence  | `TweenSequence`      | Patrol paths, multi-step doors, complex choreography                          |
| Continuous per-frame control           | `engine.addSystem()` | Physics-like motion, following a target, custom easing, input-driven user control |

**Decision flow:**

1. Does the .glb already have the animation? → `Animator`
2. Simple move/rotate/scale between two values? → `Tween`
3. Need frame-by-frame control or custom math? → System with `dt`

## GLTF Animations (Animator)

Play animations embedded in .glb models. Supports **skeletal animations**, **object animations**, and **shape key (morph target) animations**. Shape keys are useful for facial expressions, lip sync, or deformations.

Set up with `Animator.create(entity, { states: [{ clip: 'idle', playing: true, loop: true, speed: 1 }] })`. Play a single animation with `Animator.playSingleAnimation(entity, 'walk')`. Stop all with `Animator.stopAllAnimations(entity)`. Get a clip with `Animator.getClip(entity, 'Walk')`. Blend animations by setting `weight` (0.0-1.0) on multiple states; on mobile keep blends to two clips (see *Blending, and the mobile client*).

### Which clip plays: Animator vs autoplay

- **No `Animator` on a `GltfContainer` with clips:** the renderer autoplays a clip of its own choosing — typically the file's first clip (so it depends on export order: a ghost whose first clip was `die` played `die` forever), and not stable across models. Fine when the model should just spawn animating and never stop or switch. To choose the clip, start still, or switch at runtime, add an `Animator` with the intended clip `playing: true`.
- **`playSingleAnimation(entity, clip)` returns `false` and does nothing, with no warning, when `clip` is not in `Animator.states`.** Register every clip you will play in `states[]` when you build the Animator in code. Animators written by the Creator Hub Inspector and by asset packs / smart items already list every clip.
- **Call `playSingleAnimation` (or any clip-switch helper) on transitions, not every frame:** each call rewrites every state and re-serializes the Animator. Read state per frame with `Animator.get()` only. Its `shouldReset` defaults to `true`, so asking for the clip that is already playing restarts it from frame 0: remember the current clip and skip the call when it is unchanged.
- **Create the `Animator` in the same tick as the `GltfContainer`.** A model that finishes loading before its `Animator` arrives starts autoplaying, and the mobile client may not stop that clip when the `Animator` comes later: a turret whose `Animator` was added only when its system first saw it looped its explosion clip on phones (2026-11). For a model that must start still, list every clip `playing: false` (or the rest clip playing) at spawn.
- **Re-send the `Animator` once a pooled or cached model finishes loading.** On phones, buttons replayed their press clip in later levels, whose models came from the renderer's cache; the suspected cause is that the states sent with the model never reached the cached copy, and the scene never sent them again. To re-send, once per load when `GltfContainerLoadingState` reaches `FINISHED`, replace the component with a copy of itself: `Animator.createOrReplace(entity, { states: Animator.get(entity).states.map((s) => ({ ...s })) })`. `createOrReplace` makes the SDK forget what it last sent, so identical states go out again. `Animator.getMutable(entity)` with nothing changed sends nothing: the SDK skips a component whose bytes match the last ones sent (`@dcl/ecs` `createGetCrdtMessagesForLww`). A re-sent state that is `playing` with `shouldReset: true` restarts its clip. [UNVERIFIED on phones: the scene this came from re-sent with `getMutable`, so the fix itself is untested.]
- **Name the clip in an `Animator` even when autoplay happens to pick the right one.** Blender's glTF export mode decides clip names (one clip per action, a single `Animation`, or `Scene`), so a re-export can rename the clip and silently stop an autoplayed model. After each re-export, check the clip names in the GLB against the `states[]` you play.
- **A GLB with one clip per armature or per animated object** (two rigs animating together; several objects animated in Blender, which exports one clip each by default) needs every one of those states `playing: true`: autoplay picks only one, and `playSingleAnimation` stops all other states, so the other parts freeze. Or merge them into one clip at export (**add-3d-models** → *RULE: Always check for animations*, which also covers material animations that never play).

- **Return a pooled model with every state `playing: false`.** The next grab writes `playing: true` for its clip; if the state was already `true` from the last use, that write changes nothing and is not sent, so the clip does not restart.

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

SDK6 port helpers (short-circuiting per-frame clip switches, `noLoop + revertToIdle`): `{baseDir}/references/animation-patterns.md` → Clip-switch helper for SDK6 ports.

To make something follow a bone or node of an animated GLB (a hand's hitbox, a muzzle, a weak spot), bake a socket table offline: **add-3d-models** → *RULE: Following a bone or node of an animated model*.

### Blending, and the mobile client

- **Mobile app: keep at most two clips `playing` on an entity.** The mobile client builds an animation blend tree sized to the largest number of clips that have been `playing` at once (minimum two) and, as of 2026-12, grows it incorrectly: once the count rises past that size the tree is mis-wired and the skinned model drops to its bind pose (T-pose) (godot-explorer `animator_controller.rs` → `generate_animation_blend_tree_needed`; observed 2026-08 on NPCs that cross-faded through three clips). A two-clip weight cross-fade fits, and so do more clips set `playing` in the entity's first `Animator` write (only growth mis-wires, so start a multi-armature GLB with all its clips playing). Anything else: hard-cut with `playSingleAnimation` on mobile.
- **Stop a faded-out clip with `playing: false`, not only `weight: 0`.** A clip at weight 0 is still a playing clip, so faded-out clips accumulate across cross-fades and push the count past two.
- **Desktop: clips blend by layer, in GLB order.** The desktop client gives each clip its own layer in the order the GLB lists them, so a clip later in the file at weight 1 covers an earlier one whatever that one's weight (unity-explorer `LegacyAnimationPlayerSystem.InitializeAnimation`; the asset-bundle path, `AnimationPlayerSystem`, also drives one layer per clip, layer order there not checked). Cross-fade a pair with weights that sum to 1.
- **`shouldReset: true` left on a playing state restarts it on later writes, in some loads.** A GLB loaded without asset-bundle animators (the desktop's legacy path, `LegacyAnimationPlayerSystem.SetAnimationState`) re-applies every state on each `Animator` change, and stops and replays any playing state whose `shouldReset` is true. So a write that only changes another clip's weight (a mouth or blink layer) restarts the body clip. The asset-bundle path ignores `shouldReset` (`AnimationPlayerSystem`), so the bug can show in one load and not the other. After starting a clip with a reset, set that state's `shouldReset` back to `false` once the restart has landed (about 0.2 s later), before any other write.
- **Keep one clip playing on a skinned model.** On the mobile client a model with no clip `playing` shows its rest pose, and a one-shot holds its last frame until the scene changes the states. For a state that can last indefinitely (an NPC waiting for a click, a dialog step), play a looping clip; in a clip-switch helper, set the target clip `playing: true` before any early return.

### Resting an animated model at its FIRST frame (start-closed doors / graves / lids)

A door/grave/coffin GLB whose "closed" pose is **frame 0** of its open clip can spawn **open**: the renderer auto-plays the clip on load and holds its final frame. Keep a state `playing: true` but frozen with `speed: 0` and `loop: false`, so it holds frame 0 under your control:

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

To open, set the same clip to `speed: 1, playing: true` (a normal `playSingleAnimation` call); to close, play the reverse/close clip. Which clip the renderer auto-plays is renderer behaviour; verify per model.

## Detecting Animation Completion

When a non-looping clip finishes, the engine flips that state's `playing` back to `false` — no `setTimeout(clipLength)` guessing needed. Poll with the READ-ONLY `Animator.get()` and edge-detect the `true → false` transition:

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

**Looping clips report nothing, so keep your own clock to switch at the seam.** For clips that must chain seamlessly (an idle that turns into a wave, a bird's glide into a flap), author them to share their first and last pose, read each clip's length from its last keyframe, and keep a scene clock per model:

- Start the clock when `GltfContainerLoadingState` reaches `FINISHED`, since the renderer starts the clip only once the model is in, and with a timeout fallback (the mobile client may never report `FINISHED`: `{baseDir}/../sdk-scenes/references/mobile-parity.md`).
- Measure it from `Date.now()` anchored at the clip start, not from summed `dt`: system `dt` is capped at 0.1 s, so a summed clock falls behind after a hitch while the renderer keeps playing the clip.
- Write the `Animator` only at a switch, and keep `speed` constant mid-clip, or the clock drifts from what plays. **Hit-stop is the exception:** on an impact, set the playing state's `speed` to 0 for 0.06–0.26 s and back to its old value, writing the `Animator` only at those two moments, and pause the scene's clip clock for the same span (shift its `Date.now()` anchor by the pause). Each speed write reaches the renderer a frame or so late, so the clock drifts by that much per hit-stop: re-anchor it at the next switch. Stop the scene's own game clock for the same span (`{baseDir}/../scene-runtime/references/mode-scope.md` → *Game-time job queue*), so attacks and timers freeze with the pose.
- Switch when the clock crosses the clip's end. If the crossing is noticed more than about two frames late, the clip is already into its next loop: wait for the following end instead.

- **Poll with `Animator.get()` only.** `Animator.getClip()` and `getMutable()` return a mutable ref and mark the component dirty every frame.
- The engine only flips the flag when the clip ends by itself. Looping clips never flip it, `speed: 0` states never finish, and a scene-side `stopAllAnimations()` is your own write (track it yourself if you need to tell them apart).
- Treat the flag as a *notification*, not a guarantee: never hard-block gameplay on it. Where a missed signal would wedge the scene, keep a `timers.setTimeout` fallback sized from the clip length.

## Tweens (Code-Based Animation)

Animate entity properties smoothly over time. Create with `Tween.create(entity, { mode: Tween.Mode.Move/Rotate/Scale({start, end}), duration, easingFunction })`. Duration is in **milliseconds** (1000 = 1 second). An entity can only have one Tween component at a time: for simultaneous motions that one tween cannot express, stack parent entities with one tween each (a move pivot, a rotation pivot under it, the visual under that), and leave alone any `Transform` field a running tween drives (a system writing it fights the tween and the entity flickers).

**Helper methods** (create or replace Tween directly):

- `Tween.setMove(entity, start, end, duration, easing?)`
- `Tween.setRotate(entity, start, end, duration, easing?)`
- `Tween.setScale(entity, start, end, duration, easing?)`
- `Tween.setMoveRotateScale(entity, { position?, rotation?, scale?, duration })` — simultaneous

**Continuous tweens** (move/rotate at a constant speed). Third arg is **speed** (units per second, applied along the direction vector), NOT a duration. Optional final arg `duration` is a stop-after time in **milliseconds** — `0` or omitted = runs forever:

- `Tween.setMoveContinuous(entity, direction: Vector3, speed: number, duration?: number)` — speed in meters/sec
- `Tween.setRotateContinuous(entity, direction: Quaternion, speed: number, duration?: number)` — `speed` is **degrees per second** (a full 360° revolution takes `360/speed` seconds). The `direction` quaternion contributes only its rotation **axis** (its imaginary `x,y,z` part, sign preserved); its rotation **angle/magnitude is ignored** — `Quaternion.fromEulerDegrees(0, 45, 0)` and `(0, 90, 0)` both spin around +Y, only `speed` sets the rate. Negative `speed` reverses direction.
- `Tween.setTextureMoveContinuous(entity, direction: Vector2, speed: number, movementType?: TextureMovementType, duration?: number)` — speed in UV units/sec

**Texture scrolling** (UV animation for waterfalls, conveyor belts):

- `Tween.setTextureMove(entity, start: Vector2, end: Vector2, duration, movementType?: TextureMovementType, easing?)` — `movementType` is the 5th param, easing 6th

**Control**: `Tween.getMutable(entity).playing = false` (pause), `.currentTime = 0` (reset). `currentTime` is a **fraction of `duration` (0 to 1)**, not milliseconds. Toggle a running continuous tween by reading `Tween.getMutableOrNull(entity)` and flipping `.playing` (verified in `78,-4-tweens`). Remove a tween entirely with `Tween.deleteFrom(entity)`; `Tween.has(entity)` checks presence.

**Retrigger / replace at runtime**: use `Tween.createOrReplace(entity, {...})` (and `TweenSequence.createOrReplace`) instead of `create` when the entity may already have a tween — e.g. a platform re-triggered while still moving. Pass `currentTime: 0` in the config to restart from the beginning in case it was mid-flight (verified in `77,-5-tweens-moving-platforms`).

**Move from the CURRENT position / retarget mid-travel**: pass `Transform.get(entity).position` as `start` — the engine writes the tweened entity's interpolated Transform back to the scene every frame a tween is active, so that read is the live mid-flight position. `Tween.setMove(entity, Transform.get(entity).position, target, duration, easing)` therefore moves from wherever the entity currently is, and calling it again while a previous tween is still running smoothly redirects the entity mid-travel — no snap, no teleport (the `set*` helpers use `createOrReplace`, which re-triggers even with identical values) (verified in `79,-4-tween-following-cube`).

**Cost at scale:** that write-back is a message to the scene every frame for every active tween. A few are free; in one scene about 200 looping tweens (fireflies) produced about 100 messages per tick and the tween system took about 10% of an idle tick (measured once, 2026-11). For many repeating ambient movers, prefer a looping clip baked into the model (**Animator**), or run the tweens only near the player (**optimize-scene** → *Activity gates*). For a long scripted flight or route, simulate it once up front, sample it into keyframes and play each pair as one linear tween, chained from script time: `{baseDir}/references/animation-patterns.md` → *Precomputed path as chained tweens*.

**Delete a one-shot `Tween` once it completes.** The SDK's tween system serializes the `Tween` of every entity that holds one, every tick, to detect changes (`@dcl/ecs` `systems/tween.ts`), finished or not, for as long as the component stays. On `tweenSystem.tweenCompleted(entity)`, call `Tween.deleteFrom(entity)` and write the end value into `Transform` yourself so the pose is exact.

**PITFALL — omitting `start` on Move does NOT mean "current position"**: an unset `start` is treated as `(0,0,0)` — the entity teleports to the scene origin before moving. A hardcoded stale `start` likewise causes a visible teleport to that point before the motion begins. Always supply `start`, and read `Transform.get(entity).position` when you mean "from wherever it is now" (verified in `79,-4-tween-following-cube`).

**PITFALL — a CONSTANTLY changing target needs `setMoveContinuous`, not repeated `setMove`**: re-creating a Move tween every frame to chase a moving target (following the player, homing at a runaway entity) makes the entity visibly **stutter**. `Transform.get(entity).position` is what the renderer last wrote back over CRDT, so it trails the entity's real position by ~1-3 frames; the renderer applies the new `start` the instant it arrives, snapping the entity backwards on every re-aim. One correction is invisible, one per frame is jitter — and raising the re-aim threshold only makes the stutter coarser, since the replacement *frequency* is the problem. Use `Tween.setMoveContinuous(entity, direction, speed)` instead: continuous modes take their start from the renderer's own live transform, so replacing them mid-motion cannot snap. Caveats: it has no destination (stop it yourself with `Tween.deleteFrom` on a distance check, or pass the optional stop-after `duration`), and you should only re-aim when the direction has changed materially, or you send a CRDT update per frame. Discrete retargeting (clicks, waypoints) is still fine with `setMove` (verified in `79,-4-tween-following-cube`, which switches between both modes live).

`Tween.Mode.MoveRotateScale({...})` and `setMoveRotateScale` accept a **partial** transform — supply only the axes you want (`position` / `rotation` / `scale`); at least one is required. Omitted axes are left unchanged (verified against SDK source + `78,-4-tweens`). On mobile it needs app 1.15.0+; older mobile apps do not animate it (on those, put the move and the rotation on a parent and a child).

**A `Rotate` tween takes the shorter way round.** `start` and `end` are quaternions, so 0° to 360° is the same orientation and does not move, and a 180° leg has no preferred direction. For a steady spin use `Tween.setRotateContinuous`; for a stepped spin, chain legs of less than 180° each (three 120° legs).

**Texture movement type** (`setTextureMove` / `setTextureMoveContinuous`, and `Tween.Mode.TextureMove`): the `movementType` param is `TextureMovementType.TMT_OFFSET` (default, `=0` — scrolls the UV offset) or `TextureMovementType.TMT_TILING` (`=1` — animates the tiling). Import `TextureMovementType` from `@dcl/sdk/ecs`. The texture must use `wrapMode: TextureWrapMode.TWM_REPEAT` for continuous scrolling to tile seamlessly (verified in `0,3-texture-movement`, `78,-4-tweens`).

## Tween Sequences (Chained Animations)

Chain with `TweenSequence.create(entity, { sequence: [...tweenConfigs], loop })`. Loop modes: `TweenLoop.TL_RESTART` (`=0`, loop from start), `TweenLoop.TL_YOYO` (`=1`, reverse at each end).

**Who runs the sequence.** The desktop client runs sequences itself. On the mobile client the SDK runs them from inside the scene: when the client reports a leg `TS_COMPLETED`, the scene's tween system writes the next leg as a new `Tween` (`@dcl/ecs` `systems/tween.ts`, enabled on any client that does not set `ENABLE_SDK_TWEEN_SEQUENCE = false`; the desktop client sets it, the mobile client does not). So sequences, loops and the empty-sequence idiom below do animate on mobile, with these consequences:

- **Each leg starts a scene tick or more after the previous one ends**, so a sequence runs longer than the sum of its durations and a loop hitches at the seam. Time follow-up logic on `tweenSystem.tweenCompleted(entity)`, never on the summed durations.
- **A looping tween replays its own `currentTime` every cycle**, because the SDK re-creates the same leg value. Do not use `currentTime` as a phase offset on a looping tween; offset the phase another way (`{baseDir}/references/animation-patterns.md` → *Same motion for every player*).
- **Delete the `TweenSequence` along with the `Tween`** when the motion ends or is replaced. A leftover sequence (an empty looping one included) keeps acting on the next `Tween` you write on that entity, reversing or restarting it.

Other mobile gaps: `{baseDir}/../sdk-scenes/references/mobile-parity.md`.

### PATTERN: empty sequence loops the base Tween

`TweenSequence.create(entity, { sequence: [], loop: TweenLoop.TL_YOYO })` on an entity that already has a plain `Tween` makes **that base tween itself** loop/yoyo — no sequence steps needed. This is the idiomatic way to make a single `setMove`/`setRotate`/`setScale`/`setTextureMove` repeat forever (verified in `77,-5-tweens-moving-platforms`, `0,3-texture-movement`). Use `TL_YOYO` for back-and-forth (platform bobbing), `TL_RESTART` for a hard reset each cycle (scrolling texture, one-directional spin).

For a multi-waypoint path, the base `Tween` is the first leg and `sequence[]` holds the remaining legs; each step's `start`/`end` must chain from the previous leg's end (verified in `77,-5-tweens-moving-platforms` platform4).

### PATTERN: delay a tween without a timer

Make the first leg a zero-motion tween (a `Move` whose `start` and `end` are both the start position, with `duration` = the delay) and the real tween the next leg of the `TweenSequence`. Staggered starts (letters of a title popping in one after another, lights coming on in a row) then need no timer per item: create all of them at once, each with its own hold. Or create the tween with `playing: false`, which holds its start value, and flip `playing` when its moment comes. On mobile each leg starts a tick or more late (*Who runs the sequence*), so keep holds longer than a few frames.

## Detecting Tween Completion

Use `tweenSystem.tweenCompleted(entity)` in an `engine.addSystem()` to check if a tween finished this frame.

## Easing Functions

Available from `EasingFunction`: `EF_LINEAR`, `EF_EASEINQUAD`/`EASEOUTQUAD`/`EASEQUAD`, `EF_EASEINSINE`/`EASEOUTSINE`/`EASESINE`, `EF_EASEINEXPO`/`EASEOUTEXPO`/`EASEEXPO`, `EF_EASEINELASTIC`/`EASEOUTELASTIC`/`EASEELASTIC`, `EF_EASEOUTBOUNCE`/`EASEINBOUNCE`/`EASEBOUNCE`, `EF_EASEINBACK`/`EASEOUTBACK`/`EASEBACK`, `EF_EASEINCUBIC`/`EASEOUTCUBIC`/`EASECUBIC`, `EF_EASEINQUART`/`EASEOUTQUART`/`EASEQUART`, `EF_EASEINQUINT`/`EASEOUTQUINT`/`EASEQUINT`, `EF_EASEINCIRC`/`EASEOUTCIRC`/`EASECIRC`.

## Custom Animation Systems

For complex animations, create a system with `engine.addSystem((dt) => { ... })` and modify `Transform.getMutable(entity)` each frame. Use a custom component (e.g. `Spinner`) to mark which entities need animating.

**Material values (a pulsing glow, a fade, a colour cycle) are not tweenable**, and rebuilding the material from a system every frame is the costly way: quantise and write on change, or animate a texture or a transform instead (**advanced-rendering** → *Emissive (Glow Effects)*).

### Following / easing toward a moving goal: tween first, `dt`-based smoothing second

- **Default: continuous tweens.** For an entity that keeps chasing a goal that moves (pet, homing pickup, follower, drifting marker), use `Tween.setMoveContinuous` / `setRotateContinuous`, re-aimed only when the direction changes materially. The renderer interpolates at display frame rate from its own live transform, so motion is frame-rate independent with no per-frame CRDT writes. Full chase loop: `{baseDir}/references/animation-patterns.md` → *Follow a constantly changing target*.
- Continuous modes move at **constant speed** and have no destination. Stop them yourself (`Tween.deleteFrom` on a distance check, or the stop-after `duration`).
- **Use a system instead** when the motion must *decelerate into* the goal (a follow that slows as it arrives) or when the eased value is not a transform (volume, a UI number, a material color). A system writes a CRDT update every frame for each moving entity, so keep it to a few entities.
- **In a system, never use a fixed lerp factor per frame** (`x += (goal - x) * 0.1`). It converges faster at 60 fps than at 30 fps, so the feel changes with the player's frame rate. Make the factor depend on `dt` (seconds):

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

For rotations use `Quaternion.slerp(current, target, t)` with the same `t`; for plain numbers, `Scalar.lerp` (all from `@dcl/sdk/math`).

### Smoothing motion your code steps every tick (custom physics, AI)

A `Transform` written once per scene tick stutters when the scene runs slower than the display. When the scene computes each position itself, hand each step to the renderer as a **one-tick linear tween**: `Tween.setMove(entity, lastPosition, newPosition, Math.max(1, dt * 1000), EasingFunction.EF_LINEAR)`, where `lastPosition` is the position *you* sent last tick, not `Transform.get(entity)` (that trails 1–3 frames and snaps the entity back, as in the pitfall above). The model is drawn one tick behind the simulation, which does not show.

- Skip the write when the position is unchanged. For a jump (respawn, teleport), `Tween.deleteFrom(entity)` and write the `Transform` directly, or the entity slides across the scene.
- One tween per entity: put the position on a parent and the rotation (`Tween.setRotate`, same duration) on a child.
- **It costs a component update per entity every tick**, sent to the renderer, which starts a new tween each time. Keep it to the few entities whose motion the scene computes (tens, not hundreds), write only while they move, and let still or distant ones fall back to plain `Transform` writes. For motion you can describe in advance (a lift, a patrol), set one tween for the whole leg instead (*Tweens (Code-Based Animation)* above).

### Moving or removing a floor the player stands on

The Explorer carries an avatar with the collider it stands on, through **any** change to that collider's `Transform`: moving it, rotating it, or scaling it to zero. Move platforms and lifts with a `Tween`, so the avatar rides it. The same behaviour teleports players by accident:

- **Never reuse or hide a platform someone may stand on by changing its `Transform`.** A pooled bridge plate moved to a new bridge took the player with it; scaling one to zero pulled the player to the old spot (2026-10). Take the collider away first (`invisibleMeshesCollisionMask` / `MeshCollider` to `CL_NONE`, or delete the collider), wait one frame, then move or hide the visual, and use another entity for the new position.
- **Scene logic that needs a tweened platform's exact position this frame** (custom physics resting on it) should compute it from the same timeline (same start, duration and linear easing) rather than read `Transform` back, which trails by 1–3 frames. Any other easing or duration and the two drift apart.

## Troubleshooting

| Problem                                             | Cause                                                                                                                                                                    | Solution                                                                                                                                                                                                           |
| --------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| GLTF animation not playing                          | Wrong clip name                                                                                                                                                          | Check exact clip names (case-sensitive) in a viewer                                                                                                                                                                |
| `playSingleAnimation` does nothing, returns `false` | Clip name not in `Animator.states` for an Animator you built in code                                                                                                     | Add the clip to `states[]` at `Animator.create` time, or use the `playAnim` wrapper above |
| Model autoplays an unexpected animation on spawn    | No `Animator` component — the renderer autoplays a clip of its own choosing | Add `Animator.create` with the intended default clip set to `playing: true` to take control                                                                                                                        |
| Door/grave/lid spawns OPEN instead of closed        | The renderer auto-plays the clip and holds its final (open) frame; the model's closed pose is frame 0 of that clip                                                       | Hold frame 0 with a `playing: true, speed: 0, loop: false` state — see "Resting an animated model at its FIRST frame" above                                                                                          |
| Unnecessary per-frame serialization overhead        | Clip-switch helper calls `getMutableOrNull` every tick with identical values (custom helper or `playSingleAnimation` called from a system / per-frame input callback)     | Call the helper only on state transitions, or short-circuit when the clip is unchanged — see `references/animation-patterns.md` → Clip-switch helper for SDK6 ports |
| Animator has no effect                              | Missing `GltfContainer`                                                                                                                                                  | `Animator` only works on entities with a loaded GLTF model                                                                                                                                                         |
| Need to know when a non-looping clip ends           | Guessing with `timers.setTimeout(clipLength)`                                                                                                                            | Edge-detect `playing` flipping to `false` via read-only `Animator.get()` — see "Detecting Animation Completion" above                                                                                              |
| Tween doesn't move                                  | Same start and end                                                                                                                                                       | Verify values differ in `Tween.Mode.Move()`                                                                                                                                                                        |
| Entity teleports when a Move tween starts           | `start` doesn't match the entity's current position — omitted `start` = `(0,0,0)` (scene origin), hardcoded/stale `start` = wherever you wrote                            | Pass `Transform.get(entity).position` as `start` — it's the live position even while a previous tween is mid-flight                                                                                                |
| Tween plays once then stops                         | No loop                                                                                                                                                                  | Empty-sequence `TweenSequence` with `loop: TweenLoop.TL_YOYO` (or `TL_RESTART`) |
| Spin from 0° to 360° does not move                  | `Rotate` interpolates the shorter way between two quaternions, and 0° and 360° are the same orientation | `Tween.setRotateContinuous`, or legs under 180° each |
| Animation jitters                                   | Creating Tween every frame                                                                                                                                               | Only create Tween once, not inside a system. The one exception is a one-tick tween starting from the position you sent last tick: *Smoothing motion your code steps every tick* |
| Intro animation/tween is over by the time the player sees the scene | It was started at scene startup and played out behind the Explorer's loading screen | Gate it on `EngineInfo.sceneHidden` flipping to `false` (the loading-screen fade-out) — see the **scene-runtime** skill |

For full code examples (Animator setup, all tween types, sequences, helpers, texture scrolling), see `{baseDir}/references/animation-patterns.md`. Motion every player must see in step needs no networking when its phase can be derived from something every client already shares (the device clock, a synced start time, a video's offset): `{baseDir}/references/animation-patterns.md` → *Same motion for every player*.

## Example scenes

Engine-team test scenes (ground-truth API usage):

- `https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/73,-8-animator-tests-shark` — `Animator` with two states + `weight`; clicking cycles `playSingleAnimation('swim')` / `('bite')` and demonstrates concurrent blend by also setting `getClip('bite').playing = true`.
- `https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/73,-9-animation-finish` — animation-completion detection: non-looping `bite` finish flips `playing` to `false` (observed via read-only `Animator.get()`), chains into `swim`; proves looping clips never report finish.
- `https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/78,-4-tweens` — every finite mode (`setMove`/`setRotate`/`setScale`/`setTextureMove`/`setMoveRotateScale`), continuous modes, `createOrReplace`, `deleteFrom`, pause-toggle via `getMutableOrNull().playing`, and mixed-mode `TweenSequence`.
- `https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/77,-5-tweens-moving-platforms` — `Tween.setMove` + empty-sequence `TL_YOYO` for bobbing platforms, multi-waypoint path via `sequence[]`, and `createOrReplace` retrigger from a `TriggerArea`.
- `https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/79,-4-tween-following-cube` — a cube that chases the player, with a pad that switches live between `setMoveContinuous` (smooth, the default) and re-creating a `setMove` tween from `Transform.get(entity).position` on every re-aim (visibly jittery). Both modes share the same re-aim trigger and speed, so the difference is attributable to the tween mode alone. Also shows `Billboard` with `BM_Y` on floating labels.
- `https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/0,3-texture-movement` — `setTextureMove` with `TMT_OFFSET` vs `TMT_TILING`, empty-sequence loop/yoyo, `TWM_REPEAT` tiling.
- `https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/10,0-move-to-test` — custom per-frame spin system (`Quaternion.multiply` + `fromAngleAxis(dt*speed, Up())`) marking entities with a `Spinner` component. (The `movePlayerTo` portion belongs to restricted-actions, not tweens.)
