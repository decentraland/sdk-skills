# Mode scope and game-time jobs

Two teardown tools for scenes made of modes (levels, minigames, menu, results) and for timed gameplay events. Read **SKILL.md** → *Timers* first: `timers.setTimeout` stays the default for plain delays.

## Mode scope: one teardown for a mode's entities, systems and cleanups

A root entity removed with `removeEntityWithChildren` frees a mode's entities, but not its systems, its `timers` ids or its other handles (a `MessageBus` subscription, a pooled light it borrowed). A mode scope records all of them as the mode creates them, so switching modes is one call.

- Mode code imports `scope` from this module instead of using `engine` directly for `addEntity` / `addSystem`; everything else (components, `engine.PlayerEntity`) is unchanged.
- Each system is wrapped with an owner check, so it stops acting the moment its mode is unmounted, even before `removeSystem` takes effect.
- `unmount` is usually called from a callback (a button, a trigger, a round end), which runs inside a system: the removals are deferred to the start of the next tick so they skip no other system (**SKILL.md** → *Adding and removing systems mid-tick*).
- Entities are removed in reverse creation order; parent-child pairs still work because children are created after their parents.

```typescript
import { engine, timers, type Entity } from '@dcl/sdk/ecs'

type SystemFn = (dt: number) => void
type Mode = { entities: Entity[]; systems: SystemFn[]; cleanups: (() => void)[] }
let active: Mode | undefined

export const scope = {
  addEntity(): Entity {
    const entity = engine.addEntity()
    active?.entities.push(entity)
    return entity
  },
  addSystem(fn: SystemFn, priority?: number, name?: string) {
    const owner = active
    const run: SystemFn = (dt) => { if (active === owner) fn(dt) } // no-op once its mode is gone
    engine.addSystem(run, priority, name)
    owner?.systems.push(run)
  },
  /** Anything else to undo when the mode ends: timers.clearTimeout(id), an unsubscribe, a pooled item. */
  onUnmount(cleanup: () => void) {
    active?.cleanups.push(cleanup)
  }
}

/** Ends the current mode (if any) and starts `start` as the new one. */
export function mount(start: () => void) {
  const old = active
  active = { entities: [], systems: [], cleanups: [] }
  if (old) {
    for (const cleanup of old.cleanups) cleanup()
    for (const e of old.entities.reverse()) engine.removeEntity(e)
    timers.setTimeout(() => { for (const s of old.systems) engine.removeSystem(s) }, 0)
  }
  start()
}
```

Avoid patching SDK exports (`Transform.create`, `engine.addEntity`) to get the same effect: a wrapper module keeps the scope explicit, and the rest of the scene and the SDK's own helpers keep the real behaviour.

## Game-time job queue

`timers` run on wall-clock `dt` and know nothing about the game. For gameplay events scheduled by an action (a boss attack's wind-up spark at 65 %, its hit at 100 %, its recovery at the end), keep a queue advanced by the game's own clock instead:

- **Pause and hit-stop** stop the game clock, so the queue freezes with it; `timers` would keep firing.
- **Cancel with the action:** each job carries the token of the action that queued it, and a job whose action has been cancelled (the boss was staggered, the round restarted) is dropped instead of firing.
- **Deterministic:** jobs fire in time order at fixed game times, so a seeded replay or a headless test fires them the same way every run (`references/testing.md`).

```typescript
type Job = { at: number; run: () => void; token?: number }

export class GameClock {
  now = 0
  paused = false
  private jobs: Job[] = []
  private cancelled = new Set<number>()

  later(seconds: number, run: () => void, token?: number) {
    this.jobs.push({ at: this.now + seconds, run, token })
  }
  cancel(token: number) { this.cancelled.add(token) }
  clear() { this.jobs.length = 0; this.cancelled.clear() }

  /** Call once per tick from the game's system. */
  step(dt: number) {
    if (this.paused) return
    this.now += dt
    this.jobs.sort((a, b) => a.at - b.at)
    while (this.jobs.length && this.jobs[0].at <= this.now) {
      const job = this.jobs.shift()!
      if (job.token === undefined || !this.cancelled.has(job.token)) job.run()
    }
  }
}
```

A job queued from inside another job can wait until the next `step`. Clear the queue in the mode's teardown (`scope.onUnmount(() => clock.clear())`).
