# Effects budget manager (lights and particles on phones)

Companion to **optimize-scene** → *Mobile Scene Limits*. The mobile limits count **authored** `LightSource` and `ParticleSystem` components (8 lights, 8 emitters soft), so a scene that wants more (a torch per corridor, an emitter per hazard, a burst per hit) keeps every effect as data and puts the real components only on the few that matter right now. Desktop gets them all.

Rules:

- **Definitions are data.** Scene code calls `light(entity, def)` / `emitter(entity, def, burstSeconds?)` instead of `LightSource.create` / `ParticleSystem.create`, and `dropEffect(entity)` before removing the entity or when gameplay switches the effect off. The manager decides which ones get a component. A light and an emitter on the same entity are two effects.
- **Lean until the platform is known.** `getPlatform()` returns `null` until the client answers (**advanced-input** → *Platform detection*). Treat that time as a phone, so a phone never holds more than its budget even for a second, and treat a client still silent after a few seconds as desktop. Recompute the mode every tick, so a phone that answers late still drops back to its budget.
- **On a phone, rank every 0.3 s, and at once when a burst arrives:** the newest few bursts first (what just happened in front of the player), then standing effects nearest to the player, up to the budget. Distance of an effect that already has its component is multiplied by 0.85, so two effects at similar distance don't swap back and forth. Skip effects beyond a cut-off distance.
- **Bursts expire.** A one-shot burst is given its lifetime and drops itself when it ends; otherwise a finished burst keeps a slot and replays when it is granted again.
- **Shadows off on phones** (the mobile shadow budget is 2): lights shown in lean mode get `shadow: false`, and every shown light is rewritten with its own definition when the mode changes.
- **Desktop keeps everything:** out of lean mode every effect has its component.

```typescript
import { engine, Entity, LightSource, ParticleSystem, PBLightSource, PBParticleSystem, Transform } from '@dcl/sdk/ecs'
import { getPlatform } from '@dcl/sdk/platform'

const MAX_LIGHTS = 8, MAX_EMITTERS = 8, MAX_BURSTS = 3, CUTOFF = 70, KEEP_BIAS = 0.85, SILENT_AS_DESKTOP = 6
type Kind = 'light' | 'emitter'
type Fx = { e: Entity; kind: Kind; def: PBLightSource | PBParticleSystem; endsAt: number | null; born: number; shown: boolean }
const effects = new Map<string, Fx>() // keyed by entity and kind
const key = (e: Entity, kind: Kind) => `${e}:${kind}`
let born = 0, clock = 0, waited = 0, since = 0
let lean = true // until the platform is known
let rankNow = false

function register(e: Entity, kind: Kind, def: Fx['def'], endsAt: number | null) {
  const old = effects.get(key(e, kind))
  const fx: Fx = { e, kind, def, endsAt, born: born++, shown: false }
  effects.set(key(e, kind), fx)
  if (old?.shown) apply(fx) // keep the component, with the new definition
  if (endsAt !== null) rankNow = true
}
export function light(e: Entity, def: PBLightSource) { register(e, 'light', def, null) }
/** `burstSeconds`: a one-shot that drops itself after that long. */
export function emitter(e: Entity, def: PBParticleSystem, burstSeconds?: number) {
  register(e, 'emitter', def, burstSeconds === undefined ? null : clock + burstSeconds)
}
export function dropEffect(e: Entity) {
  for (const kind of ['light', 'emitter'] as const) {
    const fx = effects.get(key(e, kind))
    if (fx) { show(fx, false); effects.delete(key(e, kind)) }
  }
}

function apply(fx: Fx) {
  fx.shown = true
  if (fx.kind === 'light') LightSource.createOrReplace(fx.e, lean ? { ...(fx.def as PBLightSource), shadow: false } : (fx.def as PBLightSource))
  else ParticleSystem.createOrReplace(fx.e, fx.def as PBParticleSystem)
}
function show(fx: Fx, on: boolean) {
  if (fx.shown === on) return
  if (on) return apply(fx)
  fx.shown = false
  if (fx.kind === 'light') LightSource.deleteFrom(fx.e)
  else ParticleSystem.deleteFrom(fx.e)
}

engine.addSystem((dt) => {
  clock += dt
  waited += dt
  const platform = getPlatform()
  const nowLean = platform === 'mobile' || (platform === null && waited <= SILENT_AS_DESKTOP)
  if (nowLean !== lean) {
    lean = nowLean
    for (const fx of effects.values()) if (fx.shown && fx.kind === 'light') apply(fx) // shadows back on, or off
    rankNow = true
  }
  for (const fx of [...effects.values()]) if (fx.endsAt !== null && clock >= fx.endsAt) { show(fx, false); effects.delete(key(fx.e, fx.kind)) }

  since += dt
  if (since < 0.3 && !rankNow) return
  since = 0
  rankNow = false
  if (!lean) { for (const fx of effects.values()) show(fx, true); return }

  const me = Transform.getOrNull(engine.PlayerEntity)?.position
  const ranked: { fx: Fx; d: number }[] = []
  for (const fx of effects.values()) {
    const t = Transform.getOrNull(fx.e) // effects on child entities: compute world positions instead
    if (!t || !me) { show(fx, false); continue }
    const d = Math.hypot(t.position.x - me.x, t.position.z - me.z) * (fx.shown ? KEEP_BIAS : 1)
    if (d > CUTOFF) { show(fx, false); continue }
    ranked.push({ fx, d })
  }
  const keep = new Set<Fx>()
  const bursts = ranked.filter((r) => r.fx.endsAt !== null).sort((a, b) => b.fx.born - a.fx.born).slice(0, MAX_BURSTS)
  bursts.forEach((r) => keep.add(r.fx))
  ranked.filter((r) => r.fx.kind === 'emitter' && r.fx.endsAt === null).sort((a, b) => a.d - b.d)
    .slice(0, MAX_EMITTERS - bursts.length).forEach((r) => keep.add(r.fx))
  ranked.filter((r) => r.fx.kind === 'light').sort((a, b) => a.d - b.d).slice(0, MAX_LIGHTS).forEach((r) => keep.add(r.fx))
  for (const r of ranked) show(r.fx, keep.has(r.fx))
})
```

- An effect switched off by gameplay leaves the ranking through `dropEffect`, which also removes its component; register it again to switch it back on.
- Treating a client that stays silent as desktop is a guess. On a scene where an overloaded phone at start would be costly, raise `SILENT_AS_DESKTOP` or keep lean mode on a silent client.
- A burst granted after another one was dropped starts from its beginning: keep `burstSeconds` close to the effect's real length so a late grant never replays a finished hit.
- Pooling a fixed set of light entities and moving them between fixtures (**lighting-environment** → *Mobile light budget*) is the alternative when fixtures are static and many.
