# Effects budget manager (lights and particles on phones)

Companion to **optimize-scene** → *Mobile Scene Limits*. The mobile limits count **authored** `LightSource` and `ParticleSystem` components (8 lights, 8 emitters soft), so a scene that wants more (a torch per corridor, an emitter per hazard, a burst per hit) keeps every effect as data and puts the real components only on the few that matter right now. Desktop gets them all.

Rules:

- **Definitions are data.** Scene code calls `light(entity, def)` / `emitter(entity, def, burst?)` instead of `LightSource.create` / `ParticleSystem.create`, and `dropEffect(entity)` before removing the entity. The manager decides which ones get a component.
- **Lean until the platform is known.** `getPlatform()` returns `null` until the client answers (**advanced-input** → *Platform detection*). Treat that time as a phone, so a phone never holds more than its budget even for a second, and decide after a timeout (a few seconds) if no answer comes.
- **On a phone, rank every 0.3 s:** the newest few bursts first (what just happened in front of the player), then standing effects nearest to the player or camera, up to the budget. Distance of an effect that already has its component is multiplied by 0.85, so two effects at similar distance don't swap back and forth. Skip effects switched off and those beyond a cut-off distance.
- **Shadows off on phones** (the mobile shadow budget is 2): grant lights with `shadow: false`.
- **Desktop keeps everything:** when the platform turns out to be desktop, create every pending component once.

```typescript
import { engine, Entity, LightSource, ParticleSystem, PBLightSource, PBParticleSystem, Transform } from '@dcl/sdk/ecs'
import { getPlatform } from '@dcl/sdk/platform'

const MAX_LIGHTS = 8, MAX_EMITTERS = 8, MAX_BURSTS = 3, CUTOFF = 70, KEEP_BIAS = 0.85
type Fx = { kind: 'light' | 'emitter'; def: PBLightSource | PBParticleSystem; burst: boolean; born: number; shown: boolean }
const effects = new Map<Entity, Fx>()
let born = 0
let lean = true // until the platform is known
let waited = 0
let since = 0

export function light(e: Entity, def: PBLightSource) { effects.set(e, { kind: 'light', def, burst: false, born: born++, shown: false }) }
export function emitter(e: Entity, def: PBParticleSystem, burst = false) { effects.set(e, { kind: 'emitter', def, burst, born: born++, shown: false }) }
export function dropEffect(e: Entity) { effects.delete(e) }

function show(e: Entity, fx: Fx, on: boolean) {
  if (fx.shown === on) return
  fx.shown = on
  if (fx.kind === 'light') {
    if (on) LightSource.createOrReplace(e, lean ? { ...(fx.def as PBLightSource), shadow: false } : (fx.def as PBLightSource))
    else LightSource.deleteFrom(e)
  } else {
    if (on) ParticleSystem.createOrReplace(e, fx.def as PBParticleSystem)
    else ParticleSystem.deleteFrom(e)
  }
}

engine.addSystem((dt) => {
  waited += dt
  const platform = getPlatform()
  if (lean && (platform === 'desktop' || platform === 'web' || (platform === null && waited > 6))) lean = false
  since += dt
  if (since < 0.3) return
  since = 0
  if (!lean) { for (const [e, fx] of effects) show(e, fx, true); return }

  const me = Transform.getOrNull(engine.PlayerEntity)?.position
  const ranked: { e: Entity; fx: Fx; d: number }[] = []
  for (const [e, fx] of effects) {
    const t = Transform.getOrNull(e) // effects on child entities: compute world positions instead
    if (!t || !me) { show(e, fx, false); continue }
    const d = Math.hypot(t.position.x - me.x, t.position.z - me.z) * (fx.shown ? KEEP_BIAS : 1)
    if (d > CUTOFF) { show(e, fx, false); continue }
    ranked.push({ e, fx, d })
  }
  const keep = new Set<Entity>()
  const bursts = ranked.filter((r) => r.fx.burst).sort((a, b) => b.fx.born - a.fx.born).slice(0, MAX_BURSTS)
  bursts.forEach((r) => keep.add(r.e))
  ranked.filter((r) => r.fx.kind === 'emitter' && !r.fx.burst).sort((a, b) => a.d - b.d)
    .slice(0, MAX_EMITTERS - bursts.length).forEach((r) => keep.add(r.e))
  ranked.filter((r) => r.fx.kind === 'light').sort((a, b) => a.d - b.d).slice(0, MAX_LIGHTS).forEach((r) => keep.add(r.e))
  for (const r of ranked) show(r.e, r.fx, keep.has(r.e))
})
```

- An effect switched off by gameplay (`active: false`) is dropped from the ranking by the scene, not counted against the budget: call `dropEffect` or keep an `active` flag in `Fx` and skip it.
- A timeout treating a silent client as desktop is a guess; on a scene where a phone overloaded at start would be costly, keep `lean` on a silent client instead.
- Pooling a fixed set of light entities and moving them between fixtures (**lighting-environment** → *Mobile light budget*) is the alternative when fixtures are static and many.
