# Timed Runs and Hit Claims

How the server checks results that only a client can observe. Base rules: `{baseDir}/SKILL.md` → *Never trust the client* and *Server Reading Player Positions*.

## Server-timed runs

A ranked time or score comes from the server's clock and state. The client says what happened (a run started, a run finished); it never sends the time, the score or the rank.

1. **Start only while the room is ready.** The client sends `runStart { run }` with a fresh id per attempt, and only when `room.isReady()`: a start that waited in the send queue reaches the server late, and the server would rank a shorter time than the player took. The server stores `{ run, start: Date.now() }` under `context.from`.
2. **Count progress as it happens.** Checkpoints, pickups and hits are their own intent messages, each validated on arrival (phase, proximity). A total sent at the end is a claim.
3. **Finish.** On `runEnd { run }` the server refuses a run with no matching start for that wallet, one shorter than the fastest plausible run or longer than a cap, and a run id it already answered. It computes the result from its own elapsed time and counts.
4. **Publish from the server only.** The board is a synced entity only the server writes, persisted at checkpoints (`{baseDir}/references/storage.md`). Cap the length of any display name a client sends.

```typescript
// server: register before the first await of startup
import { engine, PlayerIdentityData, Transform } from '@dcl/sdk/ecs'
import { Vector3 } from '@dcl/sdk/math'
import { room } from '../shared/messages' // runStart: { run }, runEnd: { run }, checkpoint: { run, id }

const MIN_RUN_MS = 25_000  // faster than the best possible route: refused
const MAX_RUN_MS = 900_000
const CHECKPOINTS = [Vector3.create(8, 1, 20), Vector3.create(30, 4, 42)] // the course's checkpoints, in order
const runs = new Map<string, { run: string; start: number; checkpoints: number }>()

function playerPosition(address: string): Vector3 | null {
  for (const [entity, id] of engine.getEntitiesWith(PlayerIdentityData)) {
    if (id.address.toLowerCase() !== address) continue
    const t = Transform.getOrNull(entity)
    if (t) return t.position // a reconnect can leave an older entity for the same address without one
  }
  return null
}

room.onMessage('runStart', (data, context) => {
  if (!context || typeof data.run !== 'string' || data.run.length > 40) return
  runs.set(context.from.toLowerCase(), { run: data.run, start: Date.now(), checkpoints: 0 })
})
room.onMessage('checkpoint', (data, context) => {
  if (!context) return
  const who = context.from.toLowerCase()
  const r = runs.get(who)
  if (!r || r.run !== data.run || data.id !== r.checkpoints || r.checkpoints >= CHECKPOINTS.length) return // this run, in order, once each
  const pos = playerPosition(who)
  // the server's copy of a position lags the client's: SKILL.md → Server Reading Player Positions
  if (!pos || Vector3.distance(pos, CHECKPOINTS[data.id]) > 6) return
  r.checkpoints += 1
})
room.onMessage('runEnd', (data, context) => {
  if (!context) return
  const who = context.from.toLowerCase()
  const r = runs.get(who)
  if (!r || r.run !== data.run) return // no start, or an old run
  runs.delete(who) // one result per run
  const ms = Date.now() - r.start
  if (ms < MIN_RUN_MS || ms > MAX_RUN_MS || r.checkpoints < CHECKPOINTS.length) return
  recordResult(who, ms) // writes the server-owned board; Storage at checkpoints
})
```

A client timer may drive the on-screen clock; compare it with the server's only within a margin (**SKILL.md** → *Time runs on the server*). A leaderboard that is a local mock, or seeded with invented names, is not a leaderboard: leave it out of the build until the server path works.

### Replay-verified solo runs

When a solo score depends on how the player played (a boss beaten, a perfect run), the server can replay the run rather than trust a total:

1. **Ticket.** On `runStart` the server issues an id, a seed and an expiry, stored under `context.from`.
2. **Deterministic simulation in `shared/`.** The game's rules run at a fixed step (1/30 s, never the frame `dt`), take randomness only from a generator seeded with the ticket's seed (mulberry32 in `{baseDir}/references/encounters.md`), and read only the recorded inputs. The client runs this code to play; rendering only reads its state.
3. **Tape.** The client records each input with its step number, quantised (positions to 1 mm, angles to fixed decimals) so both sides compute the same floats, caps inputs per step, and uploads the tape in chunks (`{baseDir}/references/room-messages.md` → *Chunking large room payloads*), then `runEnd { ticket }`.
4. **Replay on the server, sliced.** The server runs the same simulation over the tape as a generator that yields every ~120 steps, and advances at most a few jobs (4) for at most ~5 ms per server tick, so verification never stalls everyone else. It accepts the result only if the replay reaches the same outcome; the replay computes the score.

Limits: a replay proves the inputs were legal, not that a human produced them (a bot can generate a perfect tape). Cap the step count, expire unfinished tickets, version the tape format so a rules change rejects old tapes, and keep the reward for one run modest.

## Hit and projectile claims (shooters)

Only the shooter's client knows what the player aimed at, so the client detects the hit (a raycast against hit volumes on enemy avatars: **add-interactivity** → *Raycasting* → hitting other players) and the server re-checks every claim against its own state.

1. **One shot geometry, shared.** Put the shot's path and the hit tests in `shared/` with no `@dcl/sdk/ecs` import, so client, server and Node tests run the same code (**scene-runtime** → `references/testing.md`). A hitscan shot is one segment of fixed range. A ballistic one is a list of segments stepped at a **fixed** timestep (1/30 s), never the frame `dt`, or each machine computes a different arc.
2. **Two messages per shot.** On fire, `shot { shotId, origin, direction }` with a per-client counter as `shotId`. When the client's ray or simulated flight reaches an enemy's hit volume, `hit { shotId, target, headshot }`. The client sends no hit point and no damage.
3. **On `shot`**, before storing it: `Number.isFinite` on every coordinate (a NaN passes every `>` check and would be rebroadcast to all clients); phase, shooter alive, ammo; a cooldown measured on the server with a jitter allowance; `origin` within about 4 m of the shooter's server-read position (no server position refuses the shot). Store it under `` `${from}:${shotId}` `` and rebroadcast it to the other clients for the visual.
4. **On `hit`**: the shot exists, is unused, and is younger than a maximum age (6 s worked); the target is a valid enemy. Rebuild the path from the **stored** origin and direction, and accept only if it passes within body radius + projectile radius + tolerance of the target's position as the server sees it. Then mark the shot used: one claim per shot.
5. **Downgrade instead of refusing.** A claimed headshot whose path misses the head counts as a body hit.
6. **Log every refusal with its miss distance and the allowed reach.** Tune the tolerances from those lines.
7. **The visible projectile is cosmetic**: tween it from the hand to the hit point. No outcome depends on it.

```typescript
// shared/shots.ts: no @dcl/sdk/ecs import, so it runs on client, server and in Node tests
import { Vector3 } from '@dcl/sdk/math'

export type Vec = { x: number; y: number; z: number }
export const RANGE = 60           // hitscan length, metres
export const BODY = { radius: 0.6, height: 1.8 } // generous capsule; a player's Transform is at the feet
export const SHOT_RADIUS = 0.2

export function shotSegment(origin: Vec, direction: Vec): [Vec, Vec] {
  return [origin, Vector3.add(origin, Vector3.scale(Vector3.normalize(direction), RANGE))]
}

/** Distance from segment a-b to the body axis of a player standing at `feet`. */
export function distanceToBody(a: Vec, b: Vec, feet: Vec): number {
  const low = Vector3.create(feet.x, feet.y + BODY.radius, feet.z)
  const high = Vector3.create(feet.x, feet.y + BODY.height - BODY.radius, feet.z)
  return segmentDistance(a, b, low, high)
}

const clamp01 = (v: number) => Math.max(0, Math.min(1, v))
/** Closest distance between segments p1-q1 and p2-q2 (Ericson, Real-Time Collision Detection 5.1.9). */
export function segmentDistance(p1: Vec, q1: Vec, p2: Vec, q2: Vec): number {
  const d1 = Vector3.subtract(q1, p1), d2 = Vector3.subtract(q2, p2), r = Vector3.subtract(p1, p2)
  const a = Vector3.dot(d1, d1), e = Vector3.dot(d2, d2), f = Vector3.dot(d2, r)
  let s = 0, t = 0
  if (a < 1e-9 && e < 1e-9) return Vector3.distance(p1, p2)
  if (a < 1e-9) t = clamp01(f / e)
  else {
    const c = Vector3.dot(d1, r)
    if (e < 1e-9) s = clamp01(-c / a)
    else {
      const b = Vector3.dot(d1, d2), denom = a * e - b * b
      s = denom !== 0 ? clamp01((b * f - c * e) / denom) : 0
      t = (b * s + f) / e
      if (t < 0) { t = 0; s = clamp01(-c / a) } else if (t > 1) { t = 1; s = clamp01((b - c) / a) }
    }
  }
  return Vector3.distance(Vector3.add(p1, Vector3.scale(d1, s)), Vector3.add(p2, Vector3.scale(d2, t)))
}
```

```typescript
// server: inside the server branch, registered before the first await of startup
const COOLDOWN = 0.4, JITTER = 0.25, ORIGIN_TOLERANCE = 4, MAX_AGE = 6, HIT_TOLERANCE = 2.5
const shots = new Map<string, { origin: Vec; direction: Vec; time: number; used: boolean }>()
const lastShot = new Map<string, number>()
const finiteVec = (v: Vec | undefined) =>
  !!v && Number.isFinite(v.x) && Number.isFinite(v.y) && Number.isFinite(v.z)

room.onMessage('shot', (data, context) => {
  if (!context) return
  const from = context.from.toLowerCase()
  // NaN fails every comparison, so a NaN origin would pass the distance check below
  if (!finiteVec(data.origin) || !finiteVec(data.direction) || !Number.isInteger(data.shotId)) return
  if (!canShoot(from)) return // phase, alive, ammo: your game state
  const last = lastShot.get(from)
  if (last !== undefined && now - last < COOLDOWN - JITTER) return
  const pos = serverPosition(from) // null when the server has no position for the shooter: refused below
  if (!pos || Vector3.length(data.direction) < 1e-3 || Vector3.distance(pos, data.origin) > ORIGIN_TOLERANCE) {
    console.log(`[SERVER] shot from ${from} refused: ${pos ? 'origin too far' : 'no server position'}`)
    return
  }
  lastShot.set(from, now)
  shots.set(`${from}:${data.shotId}`, { origin: data.origin, direction: data.direction, time: now, used: false })
  room.send('shotFired', { from, origin: data.origin, direction: data.direction }) // visuals only
})

room.onMessage('hit', (data, context) => {
  if (!context) return
  const from = context.from.toLowerCase()
  const shot = shots.get(`${from}:${data.shotId}`)
  const target = data.target.toLowerCase()
  if (!shot || shot.used || now - shot.time > MAX_AGE || !isEnemy(from, target)) return
  const [a, b] = shotSegment(shot.origin, shot.direction)
  const reach = BODY.radius + SHOT_RADIUS + HIT_TOLERANCE
  const candidates = positionsToTest(target, shot.time) // see Lag rewind below
  const miss = Math.min(...candidates.map((p) => distanceToBody(a, b, p)))
  if (!(miss <= reach)) { // also refuses an empty candidate list (Infinity)
    console.log(`[SERVER] hit ${from} -> ${target} refused: ${miss.toFixed(2)} m from the path, reach ${reach.toFixed(2)}`)
    return
  }
  shot.used = true
  applyHit(from, target, !!data.headshot && headOnPath(a, b, target)) // a missed head counts as a body hit
})
```

`now` is the server's clock in seconds (`Date.now() / 1000`; summed `dt` falls behind wall time); `canShoot`, `isEnemy`, `serverPosition`, `headOnPath`, `applyHit` and `movingTargets` are the game's own. Clear `shots` at each round change, and wrap the handlers in try/catch if they are `async`.

### Lag rewind for moving targets

The shooter saw the target where it was one network delay ago, and the claim takes another delay to come back, so a target that keeps moving fails a check against its current server position, and a larger fixed tolerance only lets more misses through. The gap is worse for a target the server itself moves (a bot, an NPC), since clients see each move late.

Keep a short history per target and test the claim against the positions in a short window around the shot. **Anchor the window to the time the server received the `shot` message, never to the claim's arrival**: a window that runs until the claim arrives grows up to `MAX_AGE`, and every extra second of a running target's path is metres more of free reach.

```typescript
// seconds. REWIND: how far the shooter's view of the target can trail the server's when the
// shot arrives (about one round trip; more for targets the server moves). FLIGHT: 0 for hitscan,
// the longest flight time for a ballistic shot. Both small; widen them only from logged refusals.
const STEP = 0.05, REWIND = 1, FLIGHT = 0
const KEEP = MAX_AGE + REWIND // a claim may arrive MAX_AGE after its shot
const history = new Map<string, Array<{ t: number; p: Vec }>>()

function recordPositions() { // call from the server system every tick
  for (const [id, p] of movingTargets()) {
    let h = history.get(id)
    if (!h) history.set(id, (h = []))
    if (h.length > 0 && now - h[h.length - 1].t < STEP) continue
    h.push({ t: now, p: { x: p.x, y: p.y, z: p.z } })
    while (h.length > 0 && now - h[0].t > KEEP) h.shift()
  }
}

function positionsToTest(id: string, shotTime: number): Vec[] {
  const from = shotTime - REWIND, until = shotTime + FLIGHT + STEP
  const window = (history.get(id) ?? []).filter((h) => h.t >= from && h.t <= until).map((h) => h.p)
  if (window.length > 0) return window
  const current = serverPosition(id) // no history (a target that is not tracked): current only
  return current ? [current] : []
}
```

Targets the server moves need the rewind most, and may need extra slack (one shooter used 1.5 m on bots). Players can be rewound with the same code, or checked against their current server position with 2.5 m of tolerance, since server and shooter both receive a player's position through comms. Neither choice was measured.
