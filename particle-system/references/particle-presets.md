# ParticleSystem Presets

Complete `ParticleSystem.create(...)` payloads adapted from the engine test scene (`https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/0,7-particle-system`), for an `entity` that has a `Transform`. Imports: SKILL.md → *Import*. Fields left at their default are omitted. Most look best with a sprite `texture`; many leave it out so they need no extra files.

| Effect | Preset | Key fields |
| --- | --- | --- |
| Glowing fire / embers | Fire Ember, Campfire | Point/Cone, `PSB_ADD`, gravity < 0 |
| Magic glow / aura | Magic Aura | Sphere, `PSB_ALPHA`, slow rotation |
| Swirl with a sideways drift | Vortex Spiral | `additionalForce`, `rotationOverTime` |
| Falling weather (snow/rain) | Snowfall, Heavy Rain | Cone or flat Box, entity rotated downward, gravity > 0 |
| Sparks / streaks | Lightning Sparks, Asteroid Trail | Short lifetime, high speed, `PSB_ADD`, optional `faceTravelDirection` |
| Fountain | Gravity Fountain | Cone aimed up, gravity > 0 |
| Swarms (animated sprites) | Bat Swarm | Sphere, sprite-sheet texture, `PSB_ALPHA` |
| One-shot pickup / explosion | One-Shot Burst | `loop: false`, `rate: 0`, single burst |
| Looping fireworks | Fireworks Loop | `rate: 0`, multiple staggered bursts, gravity < 0 |
| Tumbling debris | Tumbling Leaves | `billboard: false`, 3D `rotationOverTime` |
| Trails on moving emitters | Moving Trail | Tween + `simulationSpace` |

Variants the test scene also has, as the fields to change in the parent preset:

- **Bee Swarm:** Bat Swarm with `rate: 8`, `lifetime: 5`, `initialSize: { start: 0.4, end: 0.6 }`, `sizeOverTime: { start: 1, end: 1 }`, `initialVelocitySpeed: { start: 0.3, end: 0.8 }`, `rotationOverTime: Quaternion.fromEulerDegrees(0, 0, 10)`, `texture: { src: 'assets/Images/bee.png' }`, `spriteSheet: { tilesX: 1, tilesY: 20, framesPerSecond: 30 }` (a 1×20 strip) and `shape: ParticleSystem.Shape.Sphere({ radius: 1 })`.
- **Flame Wisps:** Campfire with `rate: 10`, `lifetime: 2`, `maxParticles: 50`, `initialSize: { start: 0.5, end: 1 }`, `sizeOverTime: { start: 1, end: 0 }`, `initialColor: { start: Color4.create(1, 0.8, 0.6, 0.9), end: Color4.create(1, 0.5, 0.2, 0.9) }`, `colorOverTime: { start: Color4.create(1, 0.7, 0.4, 0.8), end: Color4.create(0.8, 0.2, 0.05, 0) }`, `initialVelocitySpeed: { start: 0.5, end: 1.2 }`, `gravity: -0.4`, `rotationOverTime: Quaternion.fromEulerDegrees(0, 0, 30)`, `texture: { src: 'assets/Images/sprite_flame.png' }`, `spriteSheet: { tilesX: 4, tilesY: 3, framesPerSecond: 10 }` and `shape: ParticleSystem.Shape.Cone({ angle: 20, radius: 0.3 })`.
- **Purple Swirl:** Magic Aura with `rate: 25`, `lifetime: 4`, `initialSize: { start: 0.15, end: 0.35 }`, `sizeOverTime: { start: 0.8, end: 1.2 }`, `initialColor: { start: Color4.create(0.6, 0.1, 1, 1), end: Color4.create(0.8, 0.3, 1, 1) }`, `colorOverTime: { start: Color4.create(0.7, 0.2, 1, 1), end: Color4.create(0.4, 0, 0.8, 0) }`, `initialVelocitySpeed: { start: 0.5, end: 1.5 }`, `rotationOverTime: Quaternion.fromEulerDegrees(0, 0, 180)`, `additionalForce: Vector3.create(0.5, 0, 0)` and `shape: ParticleSystem.Shape.Sphere({ radius: 0.3 })`.

## Fire Ember: Point + ADD, warm orange/red, slight upward drift

```typescript
const entity = engine.addEntity()
Transform.create(entity, { position: Vector3.create(6, 1, 6) })

ParticleSystem.create(entity, {
	rate: 40,
	lifetime: 2,
	maxParticles: 200,
	initialSize: { start: 0.1, end: 0.3 },
	sizeOverTime: { start: 1.0, end: 0.0 },
	initialColor: { start: Color4.create(1, 0.6, 0.1, 1), end: Color4.create(1, 0.2, 0, 1) },
	colorOverTime: { start: Color4.create(1, 0.5, 0.1, 1), end: Color4.create(0.2, 0, 0, 0) },
	initialVelocitySpeed: { start: 1.5, end: 2.5 },
	gravity: -0.3, // negative = rises
	blendMode: PBParticleSystem_BlendMode.PSB_ADD,
	shape: ParticleSystem.Shape.Point(),
})
```

## Magic Aura: Sphere r=0.8, ALPHA, blue-to-white, slow rotation

```typescript
ParticleSystem.create(entity, {
	rate: 20,
	lifetime: 3,
	maxParticles: 150,
	initialSize: { start: 0.2, end: 0.5 },
	sizeOverTime: { start: 0.5, end: 1.2 },
	initialColor: { start: Color4.create(0.2, 0.5, 1, 1), end: Color4.create(0.5, 0.8, 1, 1) },
	colorOverTime: { start: Color4.create(0.4, 0.6, 1, 1), end: Color4.create(1, 1, 1, 0) },
	initialVelocitySpeed: { start: 0.5, end: 1.0 },
	rotationOverTime: { x: 0, y: 0, z: 0.7071, w: 0.7071 }, // ≈ 90°/s spin around Z
	blendMode: PBParticleSystem_BlendMode.PSB_ALPHA,
	shape: ParticleSystem.Shape.Sphere({ radius: 0.8 }),
})
```

## Snowfall: Cone aimed downward, gravity 1.5

```typescript
const entity = engine.addEntity()
Transform.create(entity, {
	position: Vector3.create(26, 5, 6),
	rotation: Quaternion.fromEulerDegrees(50, -90, 0),
})

ParticleSystem.create(entity, {
	rate: 30,
	lifetime: 4,
	maxParticles: 300,
	initialSize: { start: 0.06, end: 0.14 },
	sizeOverTime: { start: 1.0, end: 0.8 },
	initialColor: { start: Color4.create(0.9, 0.95, 1, 0.9), end: Color4.create(0.9, 0.95, 1, 0.9) },
	colorOverTime: { start: Color4.create(1, 1, 1, 0.8), end: Color4.create(1, 1, 1, 0) },
	initialVelocitySpeed: { start: 2, end: 3 },
	gravity: 1.5,
	blendMode: PBParticleSystem_BlendMode.PSB_ALPHA,
	shape: ParticleSystem.Shape.Cone({ angle: 15, radius: 2 }),
})
```

## Vortex Spiral: Cone, ADD, billboard OFF, tilted with rotation over time

```typescript
const initRot = Quaternion.fromEulerDegrees(45, 0, 0)
const rotOverTime = Quaternion.fromEulerDegrees(0, 90, 30) // spin per second

ParticleSystem.create(entity, {
	rate: 35,
	lifetime: 3,
	maxParticles: 200,
	initialSize: { start: 0.15, end: 0.3 },
	sizeOverTime: { start: 1.0, end: 0.2 },
	initialColor: { start: Color4.create(0.3, 0.8, 1, 1), end: Color4.create(0.6, 0.2, 1, 1) },
	colorOverTime: { start: Color4.create(0.5, 0.6, 1, 0.9), end: Color4.create(0.8, 0.1, 1, 0) },
	initialVelocitySpeed: { start: 1.5, end: 3.0 },
	gravity: -0.8,
	additionalForce: Vector3.create(0.3, 0, 0),
	billboard: false,
	initialRotation: initRot,
	rotationOverTime: rotOverTime,
	blendMode: PBParticleSystem_BlendMode.PSB_ADD,
	shape: ParticleSystem.Shape.Cone({ angle: 15, radius: 0.3 }),
})
```

## Gravity Fountain: Cone aimed up, gravity pulls down

Rotate the entity `Quaternion.fromEulerDegrees(-90, 0, 0)` so the cone points up.

```typescript
ParticleSystem.create(entity, {
	rate: 30,
	lifetime: 3,
	maxParticles: 200,
	initialSize: { start: 0.15, end: 0.25 },
	sizeOverTime: { start: 1.0, end: 0.5 },
	initialColor: { start: Color4.create(0.3, 0.8, 1, 1), end: Color4.create(0.1, 0.5, 1, 1) },
	colorOverTime: { start: Color4.create(0.5, 0.9, 1, 1), end: Color4.create(0.1, 0.3, 0.8, 0) },
	initialVelocitySpeed: { start: 3, end: 5 },
	gravity: 1, // positive = falls
	blendMode: PBParticleSystem_BlendMode.PSB_ALPHA,
	shape: ParticleSystem.Shape.Cone({ angle: 15, radius: 0.1 }),
})
```

## Bat Swarm: Sphere r=1.5, sprite-sheet 4×4 (16 frames at 24fps)

```typescript
ParticleSystem.create(entity, {
	rate: 5,
	lifetime: 4,
	maxParticles: 40,
	initialSize: { start: 0.6, end: 1.0 },
	sizeOverTime: { start: 1.0, end: 0.8 },
	colorOverTime: { start: Color4.create(1, 1, 1, 1), end: Color4.create(1, 1, 1, 0) },
	initialVelocitySpeed: { start: 0.5, end: 1.5 },
	rotationOverTime: { x: 0, y: 0, z: 0.1305, w: 0.9914 },
	blendMode: PBParticleSystem_BlendMode.PSB_ALPHA,
	texture: { src: 'assets/Images/32x32-bat-sprite.png' },
	spriteSheet: { tilesX: 4, tilesY: 4, framesPerSecond: 24 },
	shape: ParticleSystem.Shape.Sphere({ radius: 1.5 }),
})
```

## Tumbling Leaves: Sphere r=1, billboard OFF, 3D rotation

```typescript
const initRot = Quaternion.fromEulerDegrees(30, 60, 0)
const rotOverTime = Quaternion.fromEulerDegrees(20, 0, 45) // spin per second

ParticleSystem.create(entity, {
	rate: 6,
	lifetime: 5,
	maxParticles: 50,
	initialSize: { start: 0.3, end: 0.5 },
	sizeOverTime: { start: 1.0, end: 0.7 },
	initialColor: { start: Color4.create(0.4, 0.7, 0.2, 0.9), end: Color4.create(0.8, 0.6, 0.1, 0.9) },
	colorOverTime: { start: Color4.create(0.6, 0.7, 0.2, 0.8), end: Color4.create(0.5, 0.3, 0.05, 0) },
	initialVelocitySpeed: { start: 0.2, end: 0.6 },
	gravity: 0.4,
	billboard: false,
	initialRotation: initRot,
	rotationOverTime: rotOverTime,
	blendMode: PBParticleSystem_BlendMode.PSB_ALPHA,
	shape: ParticleSystem.Shape.Sphere({ radius: 1.0 }),
})
```

## Lightning Sparks: Point + ADD, very fast, short life, velocity-clamped

```typescript
ParticleSystem.create(entity, {
	rate: 80,
	lifetime: 0.4,
	maxParticles: 200,
	initialSize: { start: 0.05, end: 0.12 },
	sizeOverTime: { start: 1.0, end: 0.0 },
	initialColor: { start: Color4.create(0.5, 1, 1, 1), end: Color4.create(0, 0.8, 1, 1) },
	colorOverTime: { start: Color4.create(0.6, 1, 1, 1), end: Color4.create(0, 0.5, 0.8, 0) },
	initialVelocitySpeed: { start: 6, end: 12 },
	limitVelocity: { speed: 4, dampen: 0.9 },
	blendMode: PBParticleSystem_BlendMode.PSB_ADD,
	shape: ParticleSystem.Shape.Point(),
})
```

## Heavy Rain: Box(6, 6, 0.1), entity rotated to point down

```typescript
const entity = engine.addEntity()
Transform.create(entity, {
	position: Vector3.create(26, 6, 22),
	rotation: Quaternion.fromEulerDegrees(90, 0, 0), // local +Z points down
})

ParticleSystem.create(entity, {
	rate: 100,
	lifetime: 3,
	maxParticles: 600,
	initialSize: { start: 0.04, end: 0.07 },
	sizeOverTime: { start: 1.0, end: 0.8 },
	initialColor: { start: Color4.create(0.7, 0.8, 1, 0.7), end: Color4.create(0.6, 0.7, 0.9, 0.7) },
	colorOverTime: { start: Color4.create(0.7, 0.8, 1, 0.6), end: Color4.create(0.5, 0.6, 0.8, 0) },
	initialVelocitySpeed: { start: 4, end: 6 },
	limitVelocity: { speed: 5, dampen: 1 },
	gravity: 2,
	blendMode: PBParticleSystem_BlendMode.PSB_ALPHA,
	shape: ParticleSystem.Shape.Box({ size: Vector3.create(6, 6, 0.1) }),
})
```

## One-Shot Burst: Sphere, single 100-particle burst, no loop

```typescript
ParticleSystem.create(entity, {
	loop: false,
	rate: 0,
	lifetime: 3,
	maxParticles: 150,
	initialSize: { start: 0.1, end: 0.25 },
	sizeOverTime: { start: 1.0, end: 0.0 },
	initialColor: { start: Color4.create(1, 0.8, 0.3, 1), end: Color4.create(1, 0.5, 0.1, 1) },
	colorOverTime: { start: Color4.create(1, 0.7, 0.2, 1), end: Color4.create(1, 1, 1, 0) },
	initialVelocitySpeed: { start: 2, end: 4 },
	limitVelocity: { speed: 2, dampen: 0.6 },
	blendMode: PBParticleSystem_BlendMode.PSB_ALPHA,
	shape: ParticleSystem.Shape.Sphere({ radius: 0.5 }),
	bursts: { values: [{ time: 0, count: 100, cycles: 1, interval: 0.01, probability: 1.0 }] },
})
```

## Asteroid Trail: Cone, ADD, faceTravelDirection (streaks along velocity)

```typescript
ParticleSystem.create(entity, {
	rate: 50,
	lifetime: 1.5,
	maxParticles: 200,
	initialSize: { start: 0.05, end: 0.15 },
	sizeOverTime: { start: 1.0, end: 0.0 },
	initialColor: { start: Color4.create(1, 0.7, 0.2, 1), end: Color4.create(0.8, 0.3, 0.1, 1) },
	colorOverTime: { start: Color4.create(1, 0.6, 0.1, 1), end: Color4.create(0.2, 0, 0, 0) },
	initialVelocitySpeed: { start: 5, end: 8 },
	limitVelocity: { speed: 3, dampen: 0.5 },
	gravity: -0.5,
	blendMode: PBParticleSystem_BlendMode.PSB_ADD,
	faceTravelDirection: true, // overrides billboard
	shape: ParticleSystem.Shape.Cone({ angle: 10, radius: 0.1 }),
})
```

## Fireworks Loop: Cone + ADD, three staggered bursts per cycle

```typescript
ParticleSystem.create(entity, {
	rate: 0,
	lifetime: 2,
	maxParticles: 300,
	initialSize: { start: 0.08, end: 0.18 },
	sizeOverTime: { start: 1.0, end: 0.0 },
	initialColor: { start: Color4.create(1, 0.9, 0.4, 1), end: Color4.create(1, 0.4, 0.1, 1) },
	colorOverTime: { start: Color4.create(1, 0.8, 0.5, 1), end: Color4.create(0.8, 0.2, 0, 0) },
	initialVelocitySpeed: { start: 3, end: 6 },
	gravity: -1,
	blendMode: PBParticleSystem_BlendMode.PSB_ADD,
	shape: ParticleSystem.Shape.Cone({ angle: 30, radius: 0.2 }),
	bursts: {
		values: [
			{ time: 0, count: 40, cycles: 2, interval: 0.15, probability: 1.0 },
			{ time: 0.5, count: 60, cycles: 1, interval: 0.01, probability: 0.8 },
			{ time: 1.2, count: 30, cycles: 3, interval: 0.1, probability: 0.9 },
		],
	},
})
```

## Campfire: Point + ADD, fire sprite-sheet 4×3

```typescript
ParticleSystem.create(entity, {
	rate: 12,
	lifetime: 1.8,
	maxParticles: 40,
	initialSize: { start: 0.8, end: 1.4 },
	sizeOverTime: { start: 1.0, end: 0.3 },
	initialColor: { start: Color4.create(1, 0.9, 0.7, 1), end: Color4.create(1, 0.7, 0.3, 1) },
	colorOverTime: { start: Color4.create(1, 0.8, 0.5, 1), end: Color4.create(0.4, 0.1, 0, 0) },
	initialVelocitySpeed: { start: 0.3, end: 0.8 },
	gravity: -0.5,
	blendMode: PBParticleSystem_BlendMode.PSB_ADD,
	texture: { src: 'assets/Images/sprite_fire3.png' },
	spriteSheet: { tilesX: 4, tilesY: 3, framesPerSecond: 12 },
	shape: ParticleSystem.Shape.Point(),
})
```

## Moving Trail: tweened emitter

With `PSS_LOCAL` the cloud follows the entity. For a persistent trail behind it, set `simulationSpace: PBParticleSystem_SimulationSpace.PSS_WORLD`.

```typescript
import { Tween, TweenSequence, TweenLoop, EasingFunction } from '@dcl/sdk/ecs'

const entity = engine.addEntity()
const posA = Vector3.create(6, 1, 44)
const posB = Vector3.create(26, 1, 44)
Transform.create(entity, { position: posA })

ParticleSystem.create(entity, {
	rate: 40,
	lifetime: 2,
	maxParticles: 200,
	initialSize: { start: 0.1, end: 0.2 },
	sizeOverTime: { start: 1.0, end: 0.0 },
	initialColor: { start: Color4.create(0.2, 1, 0.5, 1), end: Color4.create(0.1, 0.8, 1, 1) },
	colorOverTime: { start: Color4.create(0.3, 1, 0.7, 1), end: Color4.create(0, 0.3, 0.5, 0) },
	initialVelocitySpeed: { start: 0.5, end: 1.5 },
	blendMode: PBParticleSystem_BlendMode.PSB_ADD,
	shape: ParticleSystem.Shape.Point(),
	simulationSpace: PBParticleSystem_SimulationSpace.PSS_LOCAL,
})

Tween.create(entity, {
	mode: Tween.Mode.Move({ start: posA, end: posB }),
	duration: 3000,
	easingFunction: EasingFunction.EF_LINEAR,
})
TweenSequence.create(entity, {
	sequence: [
		{
			mode: Tween.Mode.Move({ start: posB, end: posA }),
			duration: 3000,
			easingFunction: EasingFunction.EF_LINEAR,
		},
	],
	loop: TweenLoop.TL_RESTART,
})
```
