# Rounds, stages, mode scope and game-time jobs

Teardown for scenes made of modes (rounds, levels, minigames, menu, results) and for timed gameplay events. `timers.setTimeout` (**SKILL.md** → *Timers*) stays the default for plain delays.

## Rounds: clear what the round started

- Keep each round's timer ids in a set and clear them all on teardown: timers are not tied to entities.
- `pointerEventsSystem` and `triggerAreaEventsSystem` drop an entity's handlers once it is removed, so only handlers on entities that outlive the round need removing.
- Parent everything a round spawns, short-lived effects too, under one root entity and remove it with `removeEntityWithChildren`, so an effect whose removal timer was cleared does not leak.
- A hand-rolled `dt` queue must iterate the live `Map`, as the SDK's does, or check the timer still exists before calling it: looping over a copy (`[...timers]`) calls a timer that an earlier callback in the same frame cleared, possibly after the round was torn down.

**An async loop** (`await` a delay, spawn, repeat) captures a session number at the start, compares it after every `await` and returns on a mismatch; `stop()` just increments the number:

```typescript
let session = 0;
export async function startRain() {
  const mine = ++session;
  for (let i = 0; i < 20; i++) {
    spawnDrop();
    await delay(300);              // your timers.setTimeout-based promise
    if (mine !== session) return;  // stopped or restarted meanwhile
  }
}
export function stopRain() { session++; }
```

**A game made of stages** (intro, round, results) runs as one system that calls `steps[current].update(dt)`:

- Pause the whole game with a flag that system checks first (removing it from a callback skips another system that tick: **SKILL.md** → *Adding and removing systems mid-tick*).
- Increment a generation number on every stage change and every stop; each timer or promise callback captures it at creation and does nothing if it has changed, so a timer from an earlier stage cannot act on the next one.
- A step that finishes itself mid-update returns right after, so the rest of its update does not run on a stage that has ended.

## Mode scope: one teardown for a mode's entities, systems and cleanups

A root entity removed with `removeEntityWithChildren` frees a mode's entities, but not its systems, its `timers` ids or its other handles (a `MessageBus` subscription, a pooled light it borrowed). A mode scope records all of them as the mode creates them, so switching modes is one call.

- Mode code imports `scope` from this module instead of using `engine` directly for `addEntity` / `addSystem`; everything else (components, `engine.PlayerEntity`) is unchanged.
- Each system is wrapped with an owner check, so it stops acting the moment its mode is unmounted, even before `removeSystem` takes effect.
- The engine holds the wrapper, not your function, so `engine.removeSystem(fn)` and `endSystem(fn)` find nothing for a scoped system. To end one before its mode ends, call the remover `scope.addSystem` returns.
- `unmount()` ends the current mode with nothing after it; `mount(start)` calls it before starting the next mode. Either is usually called from a callback (a button, a trigger, a round end), which runs inside a system: the removals are deferred to the start of the next tick so they skip no other system (**SKILL.md** → *Adding and removing systems mid-tick*).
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
  /** Returns a remover: call it to end this system before its mode ends (safe from inside the system). */
  addSystem(fn: SystemFn, priority?: number, name?: string): () => void {
    const owner = active
    let ended = false
    const run: SystemFn = (dt) => { if (!ended && active === owner) fn(dt) } // no-op once ended or its mode is gone
    engine.addSystem(run, priority, name)
    owner?.systems.push(run)
    return () => {
      if (ended) return
      ended = true
      if (owner) owner.systems = owner.systems.filter((s) => s !== run)
      timers.setTimeout(() => engine.removeSystem(run), 0) // deferred: no other system skips a tick
    }
  },
  /** Anything else to undo when the mode ends: timers.clearTimeout(id), an unsubscribe, a pooled item. */
  onUnmount(cleanup: () => void) {
    active?.cleanups.push(cleanup)
  }
}

/** Ends the current mode, if any: its cleanups, entities and (at the next tick) systems. */
export function unmount() {
  const old = active
  active = undefined
  if (!old) return
  for (const cleanup of old.cleanups) cleanup()
  for (const e of old.entities.reverse()) engine.removeEntity(e)
  timers.setTimeout(() => { for (const s of old.systems) engine.removeSystem(s) }, 0)
}

/** Ends the current mode (if any) and starts `start` as the new one. */
export function mount(start: () => void) {
  unmount()
  active = { entities: [], systems: [], cleanups: [] }
  start()
}
```

Avoid patching SDK exports (`Transform.create`, `engine.addEntity`) to get the same effect: a wrapper module keeps the scope explicit, and the rest of the scene and the SDK's own helpers keep the real behaviour.

## Game-time job queue

`timers` run on the engine's `dt` and know nothing about the game. For gameplay events scheduled by an action (a boss attack's wind-up spark at 65 %, its hit at 100 %, its recovery at the end), keep a queue advanced by the game's own clock instead:

- **Pause and hit-stop** stop the game clock, so the queue freezes with it; `timers` would keep firing.
- **Cancel with the action:** each job carries the token of the action that queued it, and a job whose action has been cancelled (the boss was staggered, the round restarted) is dropped instead of firing.
- **Deterministic for a given run of `dt`s:** each job runs with `now` at its own due time, and a job queued from inside another is timed from its parent's due time, not from the tick. Such a job runs at the next `step` at the earliest, even with a zero delay (so a self-requeuing job can't hang the tick), and it can come after a job due later in the same step: with A at 1.00 queuing B at 1.02 and C at 1.05, a 0.1 s tick runs A, C, B and a 0.01 s tick runs A, B, C. Where that order matters, step the clock at a fixed `dt` (accumulate the frame's `dt` and call `step(FIXED)` while at least `FIXED` is left), which also makes a seeded replay or a headless test fire the jobs the same way every run (`references/testing.md`).

```typescript
type Job = { at: number; run: () => void; token?: number }

export class GameClock {
  now = 0
  paused = false
  private jobs: Job[] = []
  private cancelled = new Set<number>()
  private generation = 0 // bumped by clear(), so a step can tell that a job tore the mode down

  later(seconds: number, run: () => void, token?: number) {
    this.jobs.push({ at: this.now + seconds, run, token })
  }
  cancel(token: number) { this.cancelled.add(token) }
  clear() { this.jobs.length = 0; this.cancelled.clear(); this.generation++ }

  /** Call once per tick from the game's system. */
  step(dt: number) {
    if (this.paused) return
    const end = this.now + dt
    const generation = this.generation
    this.jobs.sort((a, b) => a.at - b.at)
    let due = 0
    while (due < this.jobs.length && this.jobs[due].at <= end) due++
    const batch = this.jobs.splice(0, due) // only what was due when the step began
    for (let i = 0; i < batch.length; i++) {
      const job = batch[i]
      if (job.token !== undefined && this.cancelled.has(job.token)) continue
      this.now = job.at // the job's own game time, even when it runs a tick late: `later` inside it counts from here
      job.run()
      if (this.generation !== generation) break // the job ended the mode (clear()): drop the rest of the batch
      if (this.paused) { this.jobs.push(...batch.slice(i + 1)); return } // hit-stop from a job: the rest waits, the clock stops here
    }
    this.now = end
  }
}
```

Clear the queue in the mode's teardown (`scope.onUnmount(() => clock.clear())`). A job that ends the round that way stops the step too: the jobs due in the same tick are dropped with the rest of the queue instead of running on the torn-down mode. A job that pauses the clock (a hit-stop) leaves the rest of its tick's jobs queued for when it resumes.
