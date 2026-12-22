# Per-system profiler (scene JS time)

Read this when a scene's tick is slow (scene FPS low, input lag on a phone) and you need to know which of its systems costs the time. It measures scene JavaScript only; rendering cost is in the performance panel (`SKILL.md` → *Scene Statistics Monitoring*).

How it works (`@dcl/ecs` `engine/systems.ts`, `engine/index.ts`):

- `engine.addSystem(fn, priority = 100e3, name?)` and `engine.removeSystem(fnOrName): boolean` are plain properties of `engine`, so replacing them wraps every system added afterwards with a timer.
- Systems run in **descending** priority each tick. A system at `Number.MAX_SAFE_INTEGER` runs before every scene system (only the SDK's startup system, at `Infinity`, runs earlier) and one at `Number.MIN_SAFE_INTEGER` runs after all of them; the span between them is the tick's system time.
- Not covered: CRDT receive and send, which `engine.update` runs before and after the systems, and any system added before `installPerfLog()` (SDK internals, systems added at module load). Those show up only in `tick` and `rest`.
- `Date.now()` has 1 ms resolution: a cheap system reads 0 on most ticks, but the averages over a window still add up.

```typescript
// src/perfLog.ts
import { engine, SystemFn } from '@dcl/sdk/ecs'

export const PERF = { enabled: false, everySeconds: 5, top: 8 } // off for release

type Stat = { total: number; max: number }
const stats = new Map<string, Stat>()
let tickStart = 0, ticks = 0, tickTotal = 0, tickMax = 0, uiTotal = 0, windowStart = 0, anon = 0

function record(name: string, ms: number) {
  let s = stats.get(name)
  if (!s) stats.set(name, (s = { total: 0, max: 0 }))
  s.total += ms
  if (ms > s.max) s.max = ms
}

/** Call first in main(), before any init function adds a system. */
export function installPerfLog() {
  if (!PERF.enabled) return
  const add = engine.addSystem.bind(engine)
  const remove = engine.removeSystem.bind(engine)
  const wrapped = new Map<SystemFn, SystemFn>()
  engine.addSystem = (fn: SystemFn, priority?: number, name?: string) => {
    const label = name ?? (fn.name || `system#${++anon}`)
    const timed: SystemFn = (dt) => {
      const t0 = Date.now()
      fn(dt)
      record(label, Date.now() - t0)
    }
    wrapped.set(fn, timed)
    add(timed, priority, label) // same name, so removeSystem('name') still works
  }
  engine.removeSystem = (selector: string | SystemFn) => {
    if (typeof selector === 'string') return remove(selector)
    const timed = wrapped.get(selector)
    wrapped.delete(selector)
    return remove(timed ?? selector)
  }
  windowStart = Date.now()
  add(() => { tickStart = Date.now() }, Number.MAX_SAFE_INTEGER, 'perf-tick-start')
  add(tickEnd, Number.MIN_SAFE_INTEGER, 'perf-tick-end')
}

/** Wrap the function passed to ReactEcsRenderer.setUiRenderer to time the UI tree build. */
export function timedRender<T>(render: () => T): () => T {
  if (!PERF.enabled) return render
  return () => {
    const t0 = Date.now()
    const out = render()
    uiTotal += Date.now() - t0
    return out
  }
}

function tickEnd() {
  const now = Date.now()
  const tick = now - tickStart
  ticks++
  tickTotal += tick
  if (tick > tickMax) tickMax = tick
  const elapsed = (now - windowStart) / 1000
  if (elapsed < PERF.everySeconds) return
  let systems = 0
  for (const s of stats.values()) systems += s.total
  const avg = (v: number) => (ticks > 0 ? v / ticks : 0)
  console.log(`[PERF] ${(ticks / elapsed).toFixed(1)} ticks/s | tick ${avg(tickTotal).toFixed(1)} ms avg, ${tickMax} max | systems ${avg(systems).toFixed(1)} | ui ${avg(uiTotal).toFixed(1)} | rest ${avg(tickTotal - systems - uiTotal).toFixed(1)}`)
  const top = [...stats.entries()].sort((a, b) => b[1].total - a[1].total).slice(0, PERF.top)
  console.log(`[PERF]   ${top.map(([n, s]) => `${n} ${avg(s.total).toFixed(2)} avg / ${s.max} max`).join(', ')}`)
  stats.clear()
  ticks = tickTotal = tickMax = uiTotal = 0
  windowStart = now
}
```

Reading it:

- Give systems names (`engine.addSystem(fn, undefined, 'bots')`) or named functions; inline arrows show as `system#N`.
- `rest` is UI diffing and component writes by react-ecs plus every unwrapped system. A large `rest` with a small `ui` points at the UI tree's size, not its build function.
- On a phone, open the log through the mobile preview's console button (**build-ui** → `references/ui-components.md` → the preview's interactable area). Compare windows taken in the same spot; one window is noise.
- Install it from `main()`, never at module scope, and leave `enabled: false` in a release build: the wrapper itself costs two `Date.now()` calls per system per tick.
