---
name: particle-system
description: "Emit particles from an entity with the ParticleSystem component: fire, smoke, sparks, rain, snow, fireworks, magic, trails, explosion bursts. Use for any particle or VFX effect. For entity motion see animations-tweens; for UI effects see build-ui."
---

# ParticleSystem (SDK7)

Emit particles from an entity. One `ParticleSystem` component per entity, attached alongside a `Transform`. No mesh required — particles render from the component itself.

## RULE: Size particles with `initialSize` / `sizeOverTime` (Transform.scale is ignored)

Particle size comes only from `initialSize` and `sizeOverTime` (FloatRange), and the emitter's extent only from the shape's own size fields (Sphere radius, Box size, Cone radius). The entity's `Transform.scale` affects neither.

## RULE: Particles only render to players inside scene parcels

Players viewing the scene from outside its parcels see nothing. Particles are not part of the scene LOD silhouette. Position emitters within parcel bounds.

## RULE: Budget particles — ≤ 8 emitters, `maxParticles` summing to ≤ 1,000

The desktop (Unity) explorer budgets **1,000 live particles per scene** and scales down emission rates across all active systems when the total would exceed it. `maxParticles` defaults to 1,000 per system, so a single system left at the default can claim the whole scene budget: set `maxParticles` on every system so the sum stays within 1,000, and prefer fewer impactful systems over many small ones. This desktop budget is the design target for a cross-platform scene; the mobile limits below are looser.

Mobile limits (soft = a warning in the mobile performance panel; above hard, the panel turns the metric red):

| | Soft | Hard |
| --- | --- | --- |
| VFX emitters (particle systems in the scene) | 8 | 10 |
| Live particles | 25,000 | 50,000 |

Above a hard value the scene has still loaded (observed 2026-11: 59/16 lights and 38/4 shadow lights on mobile 1.16.3; 12/10 VFX emitters in another scene, **optimize-scene** → *Mobile Scene Limits*). Treat the hard values as the target, not as a predictable load failure, and confirm on a phone.

Mobile also clamps at runtime to 5,000 particles per emitter and 50,000 per scene. Full mobile limit table: **optimize-scene** → *Mobile Scene Limits*. `ParticleSystem` itself is supported on mobile.

More emitters than the budget (one per hazard, torch or burst): keep them as data and give the `ParticleSystem` component only to the nearest few and the newest bursts: **optimize-scene** → `references/mobile-effects-budget.md`.

## RULE: prewarm requires loop = true

`prewarm: true` only takes effect when `loop: true`. On a one-shot system (`loop: false`) prewarm is silently ignored.

## RULE: faceTravelDirection overrides billboard

When `faceTravelDirection: true`, particles orient along their velocity vector and `billboard` is ignored. Use this for trails/streaks (asteroids, bullets, sparks). Set `billboard: false` explicitly to avoid confusion.

## Import

```typescript
import { engine, Transform, ParticleSystem } from '@dcl/sdk/ecs'
import {
	PBParticleSystem_BlendMode,
	PBParticleSystem_PlaybackState,
	PBParticleSystem_SimulationSpace,
} from '@dcl/sdk/ecs'
import { Color4, Vector3, Quaternion } from '@dcl/sdk/math'
```

Aliases `ParticleSystemBlendMode` and `ParticleSystemPlaybackState` are also exported from `@dcl/sdk/ecs` and are interchangeable with the `PB`-prefixed names. **There is no `ParticleSystemSimulationSpace` alias** — only `PBParticleSystem_SimulationSpace`. Prefer the `PB`-prefixed names everywhere for consistency.

## Field reference

| Field                  | Type                                 | Default            | Notes                                                                           |
| ---------------------- | ------------------------------------ | ------------------ | ------------------------------------------------------------------------------- |
| `active`               | `boolean`                            | `true`             | Master on/off for new emission.                                                 |
| `rate`                 | `number`                             | `10`               | Particles emitted per second (continuous). Set to `0` when using `bursts`.      |
| `maxParticles`         | `number`                             | `1000`             | Cap on simultaneous live particles for this system. See the budget RULE.        |
| `lifetime`             | `number`                             | `5`                | Particle lifespan in seconds.                                                   |
| `gravity`              | `number`                             | `0`                | Multiplier on scene gravity (~ -9.81 m/s²). Negative = particles rise.          |
| `additionalForce`      | `Vector3`                            | —                  | Constant force on each particle, in the `simulationSpace` frame (see Gotchas).  |
| `initialSize`          | `FloatRange`                         | `{start:1, end:1}` | Random size at spawn.                                                           |
| `sizeOverTime`         | `FloatRange`                         | `{start:1, end:1}` | Size lerped start→end over particle lifetime.                                   |
| `initialRotation`      | `Quaternion`                         | identity           | Spawn orientation (3D).                                                         |
| `rotationOverTime`     | `Quaternion`                         | identity           | Per-axis angular velocity (quaternion converted to Euler XYZ rad/s-equivalent). |
| `faceTravelDirection`  | `boolean`                            | `false`            | Orient along velocity. See RULE above.                                          |
| `initialColor`         | `ColorRange`                         | `{white,white}`    | Random color at spawn.                                                          |
| `colorOverTime`        | `ColorRange`                         | `{white,white}`    | Color lerped start→end over lifetime. Use alpha=0 at end to fade out.           |
| `initialVelocitySpeed` | `FloatRange`                         | `{start:1, end:1}` | Initial speed in m/s, randomized per particle.                                  |
| `texture`              | `Texture`                            | white quad         | Particle sprite. Same `Texture` shape as Material textures.                     |
| `blendMode`            | `PBParticleSystem_BlendMode`         | `PSB_ALPHA`        | `PSB_ALPHA` \| `PSB_ADD` \| `PSB_MULTIPLY`.                                     |
| `billboard`            | `boolean`                            | `true`             | Particles always face camera. Disable for 3D-oriented particles.                |
| `spriteSheet`          | `{tilesX, tilesY, framesPerSecond?}` | —                  | Texture-atlas frame animation. `framesPerSecond` defaults to 30.                |
| `shape`                | oneof Point/Sphere/Cone/Box          | Point              | Emitter geometry — see below.                                                   |
| `loop`                 | `boolean`                            | `true`             | Loop the emission cycle. `false` = one-shot.                                    |
| `prewarm`              | `boolean`                            | `false`            | Start as if one full loop has already simulated. See RULE above.                |
| `simulationSpace`      | `PBParticleSystem_SimulationSpace`   | `PSS_LOCAL`        | `PSS_LOCAL` (move with entity) \| `PSS_WORLD` (stay put after spawn).           |
| `limitVelocity`        | `{speed, dampen?}`                   | —                  | Clamp top speed. `dampen` 0–1, default `1` = hard clamp.                        |
| `playbackState`        | `PBParticleSystem_PlaybackState`     | `PS_PLAYING`       | `PS_PLAYING` \| `PS_PAUSED` \| `PS_STOPPED`.                                    |
| `bursts`               | `{values: Burst[]}`                  | —                  | Discrete emission events (see Bursts).                                          |

`FloatRange = { start: number, end: number }` — random value sampled per particle.
`ColorRange = { start: Color4, end: Color4 }` — random color sampled per particle (each end of the range is sampled independently of the other particle randoms).

Only `initialSize`, `initialColor` and `initialVelocitySpeed` take a random range (`sizeOverTime` and `colorOverTime` use theirs as a lerp). `initialRotation` and `rotationOverTime` are one `Quaternion` each (`particle_system.proto`): passing `{ start, end }` fails the type-check, and there is no random spawn angle.

## Emitter shapes

Build with the `ParticleSystem.Shape.*` helpers — never assemble the `oneof` manually:

```typescript
shape: ParticleSystem.Shape.Point()
shape: ParticleSystem.Shape.Sphere({ radius: 1 }) // default radius=1
shape: ParticleSystem.Shape.Cone({ angle: 25, radius: 1 }) // angle = half-angle in degrees
shape: ParticleSystem.Shape.Box({ size: Vector3.create(1, 1, 1) })
```

- **Point** — emits from the entity origin.
- **Sphere** — random points inside a sphere of `radius`.
- **Cone** — emits from base disk, projecting outward within `angle` half-angle. Default cone direction is the entity's local forward; rotate the parent Transform to aim it.
- **Box** — random points inside an axis-aligned box of `size`.

To **rotate the emission direction** (e.g. point a cone downward for snow/rain), rotate the parent entity's `Transform.rotation`. Example: snow falling from a cone uses `rotation: Quaternion.fromEulerDegrees(180, 0, 0)` on the entity, or any orientation that flips the cone axis.

- **No ring or path shape.** For a band along a shoreline or around an arena, lay a few long `Box` emitters end to end along it and derive each one's `rate` and `maxParticles` from its length, so density stays even. Each box counts against the emitter budget above.
- **Flat rings on water or the floor** (ripples, shockwaves): `billboard: false`, `initialRotation: Quaternion.fromEulerDegrees(90, 0, 0)` so the sprite lies flat, a `Box` a millimetre tall, `PSS_WORLD`, `PSB_ADD`, `sizeOverTime` growing and `colorOverTime` ending at alpha 0.

## Bursts

Discrete emission events at specific times. Set `rate: 0` to use bursts only, or combine with `rate > 0` for continuous + bursty.

```typescript
bursts: {
	values: [{ time: 0, count: 100, cycles: 1, interval: 0.01, probability: 1.0 }]
}
```

Burst fields: `time` (s from cycle start), `count` (particles per burst), `cycles` (default `1`, `0` = infinite), `interval` (s between cycles, default `0.01`), `probability` (0–1 chance per cycle, default `1`).

Multiple bursts in one cycle = staggered ignition pattern (fireworks).

A staggered one-shot (one particle every 0.1 s, five times) is one entry, `{ time: 0, count: 1, cycles: 5, interval: 0.1 }`, not five entries. No event reports that the last particle died: remove or recycle the emitter on a `timers.setTimeout` of `(cycles - 1) * interval + lifetime` plus a margin.

## Common patterns

Anatomy of a `ParticleSystem` definition — attach to an entity that also has a `Transform`:

```typescript
const emitter = engine.addEntity()
Transform.create(emitter, { position: Vector3.create(8, 1, 8) })
ParticleSystem.create(emitter, {
	rate: 20, // particles per second
	lifetime: 2, // seconds each particle lives
	maxParticles: 100,
	initialSize: { start: 0.1, end: 0.3 }, // FloatRange sampled per particle
	sizeOverTime: { start: 1.0, end: 0.0 }, // shrink to nothing over lifetime
	initialVelocitySpeed: { start: 1, end: 2 },
	colorOverTime: {
		// fade out via alpha = 0 at end
		start: Color4.create(1, 1, 1, 1),
		end: Color4.create(1, 1, 1, 0),
	},
	shape: ParticleSystem.Shape.Point(), // emitter geometry
})
```

For full production-ready configurations, see `{baseDir}/references/particle-presets.md` — 17 presets: Fire Ember, Magic Aura, Snowfall, Vortex Spiral, Gravity Fountain, Bat Swarm, Tumbling Leaves, Lightning Sparks, Heavy Rain, One-Shot Burst, Asteroid Trail, Purple Swirl, Bee Swarm, Fireworks Loop, Campfire, Flame Wisps, Moving Trail. The explosion/pickup VFX (Point/Cone + ADD fire, one-shot Sphere burst) all live there — e.g. **Fire Ember** (preset 1), the **One-Shot Burst** explosion (preset 10), and looping **Fireworks Loop** (preset 14).

## Creator Hub editor integration

The Creator Hub inspector has a dedicated **ParticleSystem panel** (works on multi-entity selections). The recommended way to create and tune particle effects in Creator Hub scenes is:

1. Add a `ParticleSystem` component to an entity in the editor.
2. Tweak all fields live in the inspector panel -- no code, no scene reload.

An emitter placed in the scene is a composite entity like any static content (**sdk-scenes** → *CRITICAL RULE — Composite-first scene authoring*). Reserve code (`ParticleSystem.create`/`getMutable` in `src/` or via a Script component) for dynamic runtime behavior only: toggling emitters from game logic, wiring play/stop to triggers/actions, or computing configs at runtime.

### Programmatic / composite component name

- Component name: `core::ParticleSystem` (component id `1217`).
- `shape` is a protobuf oneof, serialized as `{"$case":"sphere","sphere":{"radius":1}}`, `{"$case":"cone","cone":{"angle":25,"radius":1}}`, `{"$case":"box","box":{"size":{"x":1,"y":1,"z":1}}}`, or `{"$case":"point","point":{}}`.
- `texture` is a flat `Texture` (NOT `TextureUnion`), serialized as `{"src":"assets/Images/spark.png"}`. The `$case`/`tex` wrapper used by `Material` does not apply here.

## Playback control

```typescript
const ps = ParticleSystem.getMutable(entity)

// Pause emission and freeze existing particles
ps.playbackState = PBParticleSystem_PlaybackState.PS_PAUSED

// Resume
ps.playbackState = PBParticleSystem_PlaybackState.PS_PLAYING

// Stop and clear all live particles
ps.playbackState = PBParticleSystem_PlaybackState.PS_STOPPED

// Disable new emission (existing particles continue to live out their lifetime)
ps.active = false
```

Use `playbackState = PS_STOPPED` for a hard cut. Use `active = false` for a graceful trail-off.

**Hide or stop an emitter with these fields, not `VisibilityComponent`.** The desktop client applies no visibility to particles (unity-explorer `Visibility/Systems` handle GLB, primitives and text only), so a hidden emitter keeps emitting; the mobile client does hide it. For an emitter reused at different spots (a splash, a footstep puff), create it once with `active: false` and park it out of sight, then move it to the spot and set `active`; rewrite `rate`, `lifetime` or size only when the effect's state changes (walking to standing), not per frame.

## Sprite-sheet animation

Texture atlas with frames laid out in a grid (left-to-right, top-to-bottom). Total frames = `tilesX * tilesY`.

```typescript
texture: { src: 'assets/Images/flame-sheet.png' },
spriteSheet: { tilesX: 4, tilesY: 3, framesPerSecond: 12 }   // 12 frames, plays at 12fps
```

Test-scene examples use `4x4` (16 frames, bat swarm @24fps), `4x3` (12 frames, fire/flame @10–12fps), and `1x20` (20-frame strip, bee @30fps) sheets.

- **`tilesX` / `tilesY` must match the artwork.** A wrong grid does not fail: a `4x4` setting on an `8x8` sheet samples cells holding four frames each and draws a smear.
- **There is no start-frame field.** The Explorer plays the grid by `framesPerSecond` from each particle's birth (Unity `textureSheetAnimation`, FPS mode), so particles born together animate in step: a burst of bats flaps in unison. Split the burst into several smaller bursts spread across one animation cycle (`time` offsets in `bursts.values`).
- One pass of the sheet per lifetime reads as a single puff: `framesPerSecond ≈ tilesX × tilesY / lifetime`.

## Simulation space (local vs world)

- `PSS_LOCAL` (default) — particles move with the emitter. A moving emitter drags its particle cloud along. Suits aura/halo effects on a moving entity.
- `PSS_WORLD` — particles stay at their spawn position in world space, so a moving emitter leaves a trail behind it.

For a Tween-driven emitter (verified in `0,7-particle-system`, "Moving Trail"): `PSS_LOCAL` keeps the cloud attached to the entity as it moves; switch to `PSS_WORLD` if you want the spawned particles to stay put and form a persistent trail. The test scene demonstrates the effect with `PSS_LOCAL` — pick the space by the look you want, not as a hard requirement.

## Texture field

The `texture` field uses the same `Texture` type as `Material`. Common case (local file):

```typescript
texture: {
	src: 'assets/Images/spark.png'
}
```

The full Texture form supports filterMode/wrapMode but particle systems generally only need `src`. Avatar/Video textures on particles are unverified — stick with file textures.

**One white-to-grey sheet serves every colour.** `initialColor` / `colorOverTime` multiply the texture, so author the sprite white-to-grey and tint it in code: one file instead of one per colour. Multiplying only darkens, so the texture must reach white where the tint should show at full strength.

**Colour components above 1 do not over-brighten.** The desktop client hands `initialColor` to Unity unclamped (unity-explorer `PBParticleSystemDefaults.cs`), but Unity stores particle colour as 8-bit per channel; the mobile client bakes continuous emission's colour into an 8-bit gradient texture (godot-explorer `particle_system.rs`). So `Color4.create(3, 3, 1.5, 1)` draws as white and cannot drive bloom. For a hot glow, use `PSB_ADD` with overlapping particles and a bright sprite.

## Gotchas

- **Texture path** — textures go in `assets/Images/` (folder conventions: **add-3d-models** → Asset folder conventions). Legacy scenes may have them under `assets/scene/Images/` or `assets/scene/textures/`; that still works, so reference those paths as-is.
- **White quads instead of the sprite:** the texture failed to load. After its retries the Explorer keeps the white quad and doesn't request the texture again until `texture.src`, `wrapMode` or `filterMode` changes. Check the file is in the deployed entity (exact path, case, `.dclignore`); if it is there and still blank only in the published scene, report it with **report-sdk-issue**.
- **A newly created emitter can flash white quads for one frame**, before its texture is bound (desktop, observed 2026-11 on one-shot impact bursts). Create it with `colorOverTime` black at alpha 0 (`Color4.create(0, 0, 0, 0)` at start and end, invisible even with additive blending) and set the real colours on the next tick. A pool of emitters that are already bound avoids it too, at the cost of a frame's wait before each burst.
- **Transparent surfaces can cover particles.** Particles render transparent without depth writes and sort as one object against other transparent surfaces: a large alpha-blended plane (a water surface) whose centre is nearer the camera than the emitter can draw over all of them. Under particles, make the surface `MTM_OPAQUE` [UNVERIFIED in-world].
- **Quaternion rotation fields** — `rotationOverTime` is interpreted as per-axis angular velocity (quaternion → Euler XYZ). `Quaternion.fromEulerDegrees(0, 90, 0)` = spin 90°/s on Y. Identity = no spin.
- **On desktop, `additionalForce` follows `simulationSpace`**: with `PSS_LOCAL` (the default) it is in the emitter's local axes and turns with the entity, with `PSS_WORLD` it is in world axes (unity-explorer `ParticleSystemApplyPropertiesSystem.cs` sets the force module's space from `simulationSpace`). The protocol comment says "world space", and the mobile client folds the force into a world-space gravity vector [UNVERIFIED how that behaves on a rotated `PSS_LOCAL` emitter]. For a drift that must point the same world direction on a rotated emitter, use `PSS_WORLD`, or on `PSS_LOCAL` rotate the vector into the emitter's frame (one scene did this for turned portals) and check both clients. Test: a `PSS_LOCAL` emitter under a parent rotated 90° about Y with `additionalForce {0,0,1}`; capture the drift, repeat with `PSS_WORLD`.
- **`limitVelocity.dampen = 1`** = hard clamp (particles never exceed `speed`). Lower values let velocity exceed cap briefly then decay.
- **Fade particles out with alpha 0 at the end of `colorOverTime`**, alongside or instead of `sizeOverTime` ending at 0.
- **Bursts ignore `active = false`** at the moment of evaluation — `active` is checked once per frame for continuous rate; setting it after a burst time will not retroactively cancel that burst.
- **No mesh attached to the emitter entity** — adding `MeshRenderer` is unrelated; particles render via the ParticleSystem component itself.
- **An emitter does not follow motion inside a GLB clip.** An `Animator` clip moves the model's internal nodes, not the entity's `Transform`, so an emitter on (or parented to) that entity stays at the model's rest position. Move the emitter with its own `Tween` matching the clip, or move the whole entity instead of animating inside the clip.
- **Remove an emitter rig with `engine.removeEntityWithChildren`**, and give its root a `Transform` (an `AvatarAttach`-only root makes that call a no-op: **optimize-scene** → *Remove Unused Entities*).
- **Use the enum names, never numbers.** The `PBParticleSystem_*` enums are exported from `@dcl/sdk/ecs` (see *Import*). Code that hard-codes them must know `PS_PLAYING = 0`, `PS_PAUSED = 1`, `PS_STOPPED = 2`: a continuous emitter created with a `2` copied from a burst emitter's setup never emits, and nothing reports it.

## Performance

- Keep `lifetime * rate` low; that product is the steady-state live count.
- Disable systems out of view via `playbackState = PS_STOPPED` or `active = false`.
- Prefer `PSB_ALPHA` for opaque/translucent effects. `PSB_ADD` is best for glow/fire (it stacks visually) but multi-layer additive overdraw is the most expensive case.
- Sprite sheets are cheap; multiple textures per system is not supported (one texture per system).
- **Cap each per-player effect type.** In a multiplayer scene where every player can trigger an effect (a power-up aura, a celebration burst), keep a list of live instances per type with a cap (about 8). When it is full, stop the oldest instance that belongs to another player, and never evict the local player's own: their effect is the feedback for their action. Expiry, manual stop and eviction all go through one stop function per instance.
- **Create emitters once and leave them alone.** Each change to a `ParticleSystem` is a CRDT update the renderer reapplies (**optimize-scene** → *Write Components Only When the Value Changes*). [UNVERIFIED, one scene, desktop, 2026: re-firing bursts through `playbackState` thousands of times an hour, and re-setting four emitters' fields every frame, preceded repeated client crashes (`EXC_BAD_ACCESS`) that stopped once those emitters were removed; root cause not established.] For a short burst that repeats every few seconds, that team used a fixed pool of billboarded planes with their material set once, changing only `Transform` and `VisibilityComponent` at runtime, and kept `ParticleSystem` for continuous effects.

## Resources

- `{baseDir}/references/particle-presets.md` — the 17 presets listed above.
- Live tuner: `ParticleLab.dcl.eth` (open with Decentraland client).

## Example scenes

- `https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/0,7-particle-system` — engine-team ground truth: all 17 presets above, every shape (Point/Sphere/Cone/Box), `PSB_ADD`/`PSB_ALPHA`, continuous `rate` vs `bursts` (one-shot + looping fireworks), `spriteSheet` (4×4/4×3/1×20), `limitVelocity`, `initialRotation`/`rotationOverTime` with `billboard: false`, `faceTravelDirection`, `additionalForce`, and a Tween-driven emitter demonstrating `simulationSpace`.
