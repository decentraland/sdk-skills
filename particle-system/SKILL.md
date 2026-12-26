---
name: particle-system
description: "Emit particles from an entity with the ParticleSystem component: fire, smoke, sparks, rain, snow, fireworks, magic, trails, explosion bursts. Use for any particle or VFX effect. For entity motion see animations-tweens; for UI effects see build-ui."
---

# ParticleSystem (SDK7)

One `ParticleSystem` component per entity, alongside a `Transform`. No mesh is needed.

## RULE: Size particles with `initialSize` / `sizeOverTime` (Transform.scale is ignored)

Particle size comes only from `initialSize` and `sizeOverTime`, and the emitter's extent only from the shape's own fields (Sphere radius, Box size, Cone radius). The entity's `Transform.scale` affects neither.

## RULE: Particles only render to players inside scene parcels

Players outside the scene's parcels see nothing. Position emitters within parcel bounds.

## RULE: Budget particles — ≤ 8 emitters, `maxParticles` summing to ≤ 1,000

- **Desktop** budgets **1,000 live particles per scene** and scales down emission across all systems when the total would exceed it. `maxParticles` defaults to 1,000, so one system left at the default can claim the whole budget: set it on every system, and prefer fewer impactful systems over many small ones. This is the design target for a cross-platform scene.
- **Mobile** limits, soft / hard: **8 / 10** emitters and **25,000 / 50,000** live particles, clamped at runtime to 5,000 per emitter and 50,000 per scene. Treat the hard values as the target and confirm on a phone (**optimize-scene** → *Mobile Scene Limits*).
- **More emitters than the budget** (one per hazard, torch or burst): keep them as data and give the component only to the nearest few and the newest bursts: **optimize-scene** → `references/mobile-effects-budget.md`.
- Steady-state live count is `lifetime * rate`: keep it low.

## Import

```typescript
import {
	engine,
	Transform,
	ParticleSystem,
	PBParticleSystem_BlendMode,
	PBParticleSystem_PlaybackState,
	PBParticleSystem_SimulationSpace,
} from '@dcl/sdk/ecs'
import { Color4, Vector3, Quaternion } from '@dcl/sdk/math'
```

- `ParticleSystemBlendMode` and `ParticleSystemPlaybackState` are aliases, but **there is no `ParticleSystemSimulationSpace` alias**: use the `PB`-prefixed names everywhere.
- **Use the enum names, never numbers.** `PS_PLAYING = 0`, `PS_PAUSED = 1`, `PS_STOPPED = 2`: a continuous emitter given a copied `2` never emits, and nothing reports it.

## Field reference

| Field | Type | Default | Notes |
| --- | --- | --- | --- |
| `active` | `boolean` | `true` | Master on/off for new emission. |
| `rate` | `number` | `10` | Particles per second (continuous). `0` for bursts only. |
| `maxParticles` | `number` | `1000` | Cap on live particles for this system. See the budget RULE. |
| `lifetime` | `number` | `5` | Particle lifespan in seconds. |
| `gravity` | `number` | `0` | Multiplier on scene gravity (~ -9.81 m/s²). Negative = particles rise. |
| `additionalForce` | `Vector3` | — | Constant force on each particle, in the `simulationSpace` frame (see Gotchas). |
| `initialSize` | `FloatRange` | `{start:1, end:1}` | Random size at spawn. |
| `sizeOverTime` | `FloatRange` | `{start:1, end:1}` | Multiplier on `initialSize`, start→end over the lifetime. |
| `initialRotation` | `Quaternion` | identity | Spawn orientation (3D). |
| `rotationOverTime` | `Quaternion` | identity | Spin per second: `Quaternion.fromEulerDegrees(0, 90, 0)` = 90°/s on Y. |
| `faceTravelDirection` | `boolean` | `false` | Orient along velocity, for streaks (asteroids, bullets, sparks). **Overrides `billboard`.** |
| `initialColor` | `ColorRange` | white | Random color at spawn. |
| `colorOverTime` | `ColorRange` | white | Multiplies `initialColor`, start→end over the lifetime. End at alpha 0 to fade out. |
| `initialVelocitySpeed` | `FloatRange` | `{start:1, end:1}` | Initial speed in m/s, random per particle. |
| `texture` | `Texture` | white quad | `{ src: 'assets/Images/spark.png' }`. One per system. See Texture and color. |
| `blendMode` | `PBParticleSystem_BlendMode` | `PSB_ALPHA` | `PSB_ALPHA` \| `PSB_ADD` (glow, fire; the most expensive when layered) \| `PSB_MULTIPLY`. |
| `billboard` | `boolean` | `true` | Particles face the camera. Disable for 3D-oriented particles. |
| `spriteSheet` | `{tilesX, tilesY, framesPerSecond?}` | — | Texture-atlas animation. `framesPerSecond` defaults to 30. |
| `shape` | Point/Sphere/Cone/Box | Point | See Emitter shapes. |
| `loop` | `boolean` | `true` | `false` = one-shot. |
| `prewarm` | `boolean` | `false` | Start as if one full loop has already run. **Ignored unless `loop: true`.** |
| `simulationSpace` | `PBParticleSystem_SimulationSpace` | `PSS_LOCAL` | `PSS_LOCAL`: the cloud moves with the entity (aura, halo). `PSS_WORLD`: particles stay where they spawned, so a moving emitter leaves a trail. |
| `limitVelocity` | `{speed, dampen?}` | — | Clamp top speed. `dampen` 0–1, default `1` = hard clamp; lower values let speed exceed the cap briefly, then decay. |
| `playbackState` | `PBParticleSystem_PlaybackState` | `PS_PLAYING` | `PS_PLAYING` \| `PS_PAUSED` \| `PS_STOPPED`. |
| `bursts` | `{values: Burst[]}` | — | Discrete emission events (see Bursts). |

`FloatRange = { start: number, end: number }`, `ColorRange = { start: Color4, end: Color4 }`. Only `initialSize`, `initialColor` and `initialVelocitySpeed` take a random range. `initialRotation` and `rotationOverTime` are one `Quaternion` each: `{ start, end }` fails the type-check, and there is no random spawn angle.

## Emitter shapes

In code, always build `shape` with the `ParticleSystem.Shape.*` helpers; the `$case` JSON form belongs in composites and Creator Hub MCP calls (see Creator Hub editor integration).

```typescript
shape: ParticleSystem.Shape.Point()
shape: ParticleSystem.Shape.Sphere({ radius: 1 }) // random points inside; default radius=1
shape: ParticleSystem.Shape.Cone({ angle: 25, radius: 1 }) // from the base disk; angle = half-angle in degrees
shape: ParticleSystem.Shape.Box({ size: Vector3.create(1, 1, 1) }) // random points inside
```

- **Aim with the entity's `Transform.rotation`.** Cone and Box emit along local +Z, so without rotation they spray horizontally: `Quaternion.fromEulerDegrees(90, 0, 0)` points them down (snow, rain) and `(-90, 0, 0)` up; 180 points them sideways.
- **No ring or path shape.** For a band along a shoreline or around an arena, lay a few long `Box` emitters end to end and derive each one's `rate` and `maxParticles` from its length, so density stays even. Each box counts against the emitter budget.
- **Flat rings on water or the floor** (ripples, shockwaves): `billboard: false`, `initialRotation: Quaternion.fromEulerDegrees(90, 0, 0)` so the sprite lies flat, a `Box` a millimetre tall, `PSS_WORLD`, `PSB_ADD`, `sizeOverTime` growing and `colorOverTime` ending at alpha 0.

## Bursts

```typescript
rate: 0, // bursts only; rate > 0 combines both
bursts: {
	values: [{ time: 0, count: 100, cycles: 1, interval: 0.01, probability: 1.0 }]
}
```

- `time` (s from cycle start), `count` (particles per burst), `cycles` (default `1`, `0` = infinite), `interval` (s between cycles, default `0.01`), `probability` (0–1 per cycle, default `1`).
- Several entries make a staggered pattern (fireworks). One particle every 0.1 s, five times, is one entry: `{ time: 0, count: 1, cycles: 5, interval: 0.1 }`.
- **No event reports that the last particle died**: remove or recycle the emitter on a `timers.setTimeout` of `(cycles - 1) * interval + lifetime` plus a margin.

## A complete emitter

```typescript
const emitter = engine.addEntity()
Transform.create(emitter, { position: Vector3.create(8, 1, 8) })
ParticleSystem.create(emitter, {
	rate: 20,
	lifetime: 2,
	maxParticles: 100,
	initialSize: { start: 0.1, end: 0.3 },
	sizeOverTime: { start: 1.0, end: 0.0 }, // shrink to nothing
	initialVelocitySpeed: { start: 1, end: 2 },
	colorOverTime: { start: Color4.create(1, 1, 1, 1), end: Color4.create(1, 1, 1, 0) }, // fade out
	shape: ParticleSystem.Shape.Point(),
})
```

**For a named effect, start from a preset** in `{baseDir}/references/particle-presets.md`: fire, embers, campfire, aura, vortex, snow, rain, fountain, sprite swarms, leaves, sparks, streaks, explosion burst, fireworks, moving trail.

## Creator Hub editor integration

The Creator Hub inspector has a **ParticleSystem panel** that tunes every field live, on several entities at once: the recommended way to create effects in Creator Hub scenes. An emitter placed in the scene is a composite entity (**sdk-scenes** → *CRITICAL RULE — Composite-first scene authoring*). Keep code for runtime behaviour: toggling from game logic, wiring to triggers or actions, configs computed at runtime.

In a composite or through the Creator Hub MCP:

- Component name: `core::ParticleSystem` (component id `1217`).
- `shape` is serialized as `{"$case":"sphere","sphere":{"radius":1}}`, `{"$case":"cone","cone":{"angle":25,"radius":1}}`, `{"$case":"box","box":{"size":{"x":1,"y":1,"z":1}}}`, or `{"$case":"point","point":{}}`.
- `texture` is a flat `Texture`, `{"src":"assets/Images/spark.png"}`, without the `$case`/`tex` wrapper `Material` uses.

## Playback control

Through `ParticleSystem.getMutable(entity)`:

- `active = false`: no new emission, and live particles finish their lifetime (graceful trail-off).
- `playbackState = PBParticleSystem_PlaybackState.PS_STOPPED`: stop and clear all particles (hard cut).
- `PS_PAUSED`: pause emission and freeze existing particles. `PS_PLAYING`: resume.

**Hide or stop an emitter with these fields, not `VisibilityComponent`**: the desktop client applies no visibility to particles, so a hidden emitter keeps emitting; the mobile client does hide it.

**Reuse emitters.** For one used at different spots (a splash, a footstep puff), create it once with `active: false` and park it out of sight, then move it and set `active`. Rewrite `rate`, `lifetime` or size only when the effect's state changes, never per frame.

## Sprite-sheet animation

Frames laid out in a grid, left-to-right, top-to-bottom:

```typescript
texture: { src: 'assets/Images/flame-sheet.png' },
spriteSheet: { tilesX: 4, tilesY: 3, framesPerSecond: 12 }   // 12 frames
```

- **`tilesX` / `tilesY` must match the artwork.** A wrong grid does not fail: a `4x4` setting on an `8x8` sheet samples cells holding four frames each and draws a smear.
- **There is no start-frame field.** Each particle plays from its birth, so particles born together animate in step: a burst of bats flaps in unison. Split the burst into several smaller ones spread across one animation cycle (`time` offsets in `bursts.values`).
- One pass of the sheet per lifetime reads as a single puff: `framesPerSecond ≈ tilesX × tilesY / lifetime`.

## Texture and color

- Textures go in `assets/Images/` (**add-3d-models** → Asset folder conventions). Legacy scenes may use `assets/scene/Images/` or `assets/scene/textures/`; reference those as-is. Avatar and video textures on particles are unverified: use image files.
- **One white-to-grey sheet serves every colour.** `initialColor` / `colorOverTime` multiply the texture, so tint in code. Multiplying only darkens, so the texture must reach white where the tint should show at full strength.
- **Colour components above 1 do not over-brighten** on desktop or mobile: `Color4.create(3, 3, 1.5, 1)` draws as white and cannot drive bloom. For a hot glow, use `PSB_ADD` with overlapping particles and a bright sprite.
- **White quads instead of the sprite:** the texture failed to load. After its retries the Explorer doesn't request it again until `texture.src`, `wrapMode` or `filterMode` changes. Check the file is in the deployed entity (exact path, case, `.dclignore`); if it is there and still blank only in the published scene, report it with **report-sdk-issue**.
- **A newly created emitter can flash white quads for one frame** on desktop, before its texture is bound. Create it with `colorOverTime` at `Color4.create(0, 0, 0, 0)` for start and end (invisible even with additive blending) and set the real colours on the next tick. A pool of already bound emitters avoids it too, at the cost of a frame's wait before each burst.

## Gotchas

- **Transparent surfaces can cover particles.** Particles sort as one object against other transparent surfaces: a large alpha-blended plane (water) whose centre is nearer the camera than the emitter can draw over all of them. Under particles, make the surface `MTM_OPAQUE` [UNVERIFIED in-world].
- **On desktop, `additionalForce` follows `simulationSpace`**: with `PSS_LOCAL` it is in the emitter's local axes and turns with the entity, with `PSS_WORLD` it is in world axes. The mobile client treats it as a world-space vector [UNVERIFIED how that behaves on a rotated `PSS_LOCAL` emitter]. For a drift that must point the same world direction on a rotated emitter, use `PSS_WORLD`, or rotate the vector into the emitter's frame, and check both clients. To test it, put a `PSS_LOCAL` emitter under a parent rotated 90° about Y with `additionalForce: Vector3.create(0, 0, 1)`, capture the drift, then repeat with `PSS_WORLD`.
- **An emitter does not follow motion inside a GLB clip.** An `Animator` clip moves the model's internal nodes, not the entity's `Transform`. Move the emitter with its own `Tween` matching the clip, or move the whole entity instead of animating inside the clip.
- **Remove an emitter rig with `engine.removeEntityWithChildren`**, and give its root a `Transform` (an `AvatarAttach`-only root makes that call a no-op: **optimize-scene** → *Remove Unused Entities*).

## Performance

- Stop systems that are out of view.
- **Cap each per-player effect type.** Where every player can trigger an effect (a power-up aura, a celebration burst), keep a list of live instances per type with a cap (about 8). When it is full, stop the oldest instance that belongs to another player, never the local player's own: it is the feedback for their action. Expiry, manual stop and eviction all go through one stop function per instance.
- **Create emitters once and leave them alone.** Each change is an update the renderer reapplies (**optimize-scene** → *Write Components Only When the Value Changes*), and constant re-firing through `playbackState` or per-frame field writes preceded repeated desktop client crashes (`EXC_BAD_ACCESS`) in one scene [UNVERIFIED, root cause not established]. For a short burst that repeats every few seconds, use a fixed pool of billboarded planes with their material set once, changing only `Transform` and `VisibilityComponent`, and keep `ParticleSystem` for continuous effects.

## Resources

- Live tuner: `ParticleLab.dcl.eth` (open with a Decentraland client).
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/0,7-particle-system: every preset, shape and blend mode, bursts, sprite sheets and a Tween-driven emitter.
