# Multiplayer Server Patterns Reference

Reusable server-wiring and architectural patterns that extend the `authoritative-server` SKILL. For conceptual rules and API essentials see `{baseDir}/SKILL.md`; for standalone feature code (validation patterns, messages, storage, env vars, player positions, heartbeat, performance) see `{baseDir}/references/auth-server-examples.md`.

## Complete Server Setup

Recommended project structure: see `{baseDir}/SKILL.md` → Recommended Project Structure.

### Entry Point (index.ts)

```typescript
import { isServer } from '@dcl/sdk/network'
// Every import is static. A module first evaluated after the engine seals throws
// "Engine is already sealed" if it, or an SDK module first loaded with it (@dcl/sdk/react-ecs
// defines the UI components), defines a component. Modules only define things here; nothing runs yet.
import './shared/messages' // registers the message schemas at module load
import { registerValidators } from './shared/schemas'
import { initServer } from './server/server'
import { initClient } from './client/setup'
import { setupUi } from './client/ui'

export async function main() {
  registerValidators() // first, before any await; a no-op on clients (with the deny-by-default guard, its rules move into the guard instead)
  if (isServer()) {
    initServer()
    return
  }
  initClient()
  setupUi()
}
```

Only the *calls* branch on `isServer()`. Server and client modules must therefore keep their top-level code to definitions (components, constants, functions): a top-level system, entity or `~system` call would run on both sides (**SKILL.md** → *Server/Client Branching*).

### Shared Schemas (shared/schemas.ts)

The component definition itself is shared (both server and client need its `componentId`/type) and stays at module scope. The `validateBeforeChange()` calls go in a function that `main()` calls: at module scope `isServer()` is still `false` on the server, so a module-scope guard would never install them (**SKILL.md** → *Server/Client Branching*).

```typescript
import { engine, Schemas, Entity } from '@dcl/sdk/ecs'
import { isServer } from '@dcl/sdk/network'
import { AUTH_SERVER_PEER_ID } from '@dcl/sdk/network/message-bus-sync'

// Custom synced component — definition runs on both sides
export const GameState = engine.defineComponent('game:State', {
  phase: Schemas.String,
  score: Schemas.Int,
  timeRemaining: Schemas.Int
})

// Called first in main(). The callback receives
// { entity, currentValue, newValue, senderAddress, createdBy }.
export function registerValidators(): void {
  if (!isServer()) return
  GameState.validateBeforeChange((value) => {
    return value.senderAddress === AUTH_SERVER_PEER_ID // false for every client write
  })
}

// Minimal structural type used by the helper below. The real callback receives
// { entity, currentValue, newValue, senderAddress, createdBy } — this helper
// only reads senderAddress so it widens to just that field.
type ComponentWithValidation = {
  validateBeforeChange: (entity: Entity, cb: (value: { senderAddress: string }) => boolean) => void
}

// Per-entity validation for one entity's components (Transform, GltfContainer, …).
// Called from server code (server.ts), after main() has branched.
export function protectServerEntity(entity: Entity, components: ComponentWithValidation[]) {
  for (const component of components) {
    component.validateBeforeChange(entity, (value) => {
      return value.senderAddress === AUTH_SERVER_PEER_ID
    })
  }
}
```

### Shared Messages (shared/messages.ts)

Canonical `registerMessages()` setup. Define schemas with `Schemas.Map(...)` (plain JS objects fail binary serialization). See `{baseDir}/SKILL.md` → Messages for the module-load timing rule.

```typescript
import { Schemas } from '@dcl/sdk/ecs'
import { registerMessages } from '@dcl/sdk/network'

export const Messages = {
  // Client → Server
  playerReady: Schemas.Map({ displayName: Schemas.String }),
  playerAction: Schemas.Map({ action: Schemas.String, targetId: Schemas.Int }),

  // Server → Client
  gameStarted: Schemas.Map({ roundNumber: Schemas.Int }),
  playerScored: Schemas.Map({ playerName: Schemas.String, points: Schemas.Int }),
  gameEnded: Schemas.Map({ winnerId: Schemas.String })
}

export const room = registerMessages(Messages)
```

### Server Logic (server.ts)

```typescript
import { engine, PlayerIdentityData, Transform } from '@dcl/sdk/ecs'
import { syncEntity } from '@dcl/sdk/network'
import { room } from '../shared/messages'
import { GameState, protectServerEntity } from '../shared/schemas'

export function initServer() {
  // Create server-managed entities
  const stateEntity = engine.addEntity()
  GameState.create(stateEntity, { phase: 'lobby', score: 0, timeRemaining: 60 })
  protectServerEntity(stateEntity, [Transform]) // pass several components to protect them all, e.g. [Transform, GltfContainer]
  syncEntity(stateEntity, [GameState.componentId], 1)

  // Handle client messages
  room.onMessage('playerReady', (data, context) => {
    if (!context) return
    console.log(`[Server] ${data.displayName} ready (${context.from})`)
  })

  room.onMessage('playerAction', (data, context) => {
    if (!context) return
    // Validate action on server
    const playerPos = getPlayerPosition(context.from)
    if (isValidAction(data.action, playerPos)) {
      applyAction(data)
    }
  })

  // Game loop
  engine.addSystem(gameLoopSystem)
}
```

## Deny-by-default write guard

A component without a validator accepts every client write, on any entity, including entities the client invents (**SKILL.md** → *Validator slots and defaults*). Close that with one global validator per component that refuses client writes unless a rule allows them. The server's own writes never pass through validators, so refusing everything does not stop the server.

```typescript
// server/writeGuard.ts — call installWriteGuard() once, from the server branch of main()
import { engine, Entity, NetworkEntity } from '@dcl/sdk/ecs'

type WriteCheck = (v: { entity: Entity; newValue: unknown; senderAddress: string; createdBy: string }) => boolean

// Every client write the scene accepts, by component name. Here: a shared screen
// any visitor may control, synced by clients under the fixed id 5500.
const CLIENT_WRITABLE: Record<string, WriteCheck> = {
  'myscene::ScreenState': (v) => {
    const net = NetworkEntity.getOrNull(v.entity) // set by the server before validating
    return net !== null && net.networkId === 0 && net.entityId === 5500 && isValidScreenState(v.newValue)
  }
}

export function installWriteGuard(): void {
  // main() runs after the engine is sealed, so this single pass already sees every
  // component the scene will ever have: built-in, custom and SDK-internal.
  for (const component of engine.componentsIter()) {
    const check = CLIENT_WRITABLE[component.componentName]
    component.validateBeforeChange((v) => (check ? check(v) : false))
  }
}
```

- **One global slot per component.** The guard replaces every global validator registered before it, the `GameState` one from `registerValidators()` in *Complete Server Setup* included, and a module that calls `X.validateBeforeChange(cb)` later replaces the guard for `X`. With the guard installed, move each rule into `CLIENT_WRITABLE` (a server-only component such as `GameState` needs no entry: it is refused by default) and drop the separate global validators. Per-entity validators (`protectServerEntity`) still apply on top: a write must pass both.
- **Check values, not only who may write.** `isValidScreenState` (yours) bounds every field: an index within the scene's own list, timestamps near the server's `Date.now()`.
- **Room messages never reach validators.** Check every field in each `onMessage` handler.

## Request/reply over room messages

Room messages have no request id and no error channel, and a `send()` before the room is ready waits in a queue (**SKILL.md** → *Messages*). Build each round trip so a waiting UI always ends:

1. **Correlate.** The reply echoes a key from the request (`name`, `itemId`); the listener ignores replies for other keys.
2. **Time out from readiness.** Bound the wait for the room (a cold start takes ~15 s) and start the reply timeout only once it is ready. Make the client's reply timeout longer than any upstream timeout on the server, so the player sees the server's error rather than a generic timeout.
3. **Memoize only answers.** Drop a timed-out promise from the memo so a later call retries; otherwise every caller for the rest of the session awaits the same dead result.
4. **Server: one reply on every accepted path**, a thrown `Storage.get` included, and every handler registered before the first `await` of startup.

```typescript
// client/requests.ts
import { timers } from '@dcl/sdk/ecs'
import { room } from '../shared/messages' // requestValue: { name }, valueResult: { name, value }

const READY_TIMEOUT_MS = 30_000 // waiting for the room: covers a cold start
const REPLY_TIMEOUT_MS = 8_000  // after the room is ready
const pending = new Map<string, Promise<string>>()

export function requestValue(name: string): Promise<string> {
  const memo = pending.get(name)
  if (memo) return memo
  const promise = new Promise<string>((resolve) => {
    let settled = false
    let clockStarted = false
    let timer = timers.setTimeout(() => finish('', false), READY_TIMEOUT_MS)
    const startReplyClock = () => {
      if (clockStarted) return
      clockStarted = true
      timers.clearTimeout(timer)
      timer = timers.setTimeout(() => finish('', false), REPLY_TIMEOUT_MS)
    }
    const offReply = room.onMessage('valueResult', (data) => { if (data.name === name) finish(data.value, true) })
    const offReady = room.onReady((ready) => { if (ready) startReplyClock() })
    function finish(value: string, answered: boolean) {
      if (settled) return
      settled = true
      timers.clearTimeout(timer)
      offReply()
      offReady()
      if (!answered) pending.delete(name) // a later call retries
      resolve(value)                       // '' is a value every caller already handles
    }
    if (room.isReady()) startReplyClock()  // onReady does not fire for the current state
    room.send('requestValue', { name })    // queued until the room is ready
  })
  pending.set(name, promise)
  return promise
}
```

```typescript
// server/requests.ts — call from server init before its first await
import { Storage } from '@dcl/sdk/server'
import { room } from '../shared/messages'

const READABLE = new Set(['motd', 'eventSchedule']) // allow-list, never a deny-prefix
const COOLDOWN_MS = 2_000
const lastRequestAt = new Map<string, number>()      // key: wallet + name

export function registerRequestHandlers(): void {
  room.onMessage('requestValue', async (data, context) => {
    if (!context) return
    const now = Date.now()
    const throttleKey = `${context.from.toLowerCase()}|${data.name}` // per name: two different requests sent together both pass
    if (now - (lastRequestAt.get(throttleKey) ?? 0) < COOLDOWN_MS) return // a repeat inside the cooldown: the client's timeout retries
    lastRequestAt.set(throttleKey, now)
    if (lastRequestAt.size > 1_000) {                   // bounded: drop entries past their cooldown
      for (const [k, t] of lastRequestAt) if (now - t >= COOLDOWN_MS) lastRequestAt.delete(k)
    }
    let value = ''
    try {
      if (READABLE.has(data.name)) value = JSON.stringify((await Storage.get(data.name)) ?? '')
    } catch (error) {
      console.error('[SERVER] requestValue failed', data.name, error)
    }
    room.send('valueResult', { name: data.name, value }, { to: [context.from] }) // one reply, every accepted path
  })
}
```

**The server as one shared poller.** When every client would poll the same external source (a published sheet, a CMS), let the server poll it once, keep the last value in Storage, seed its cache from Storage at start-up and push only changes; clients keep a direct fetch as the fallback for when the server does not answer. After seeding, broadcast once: clients that asked during start-up got nothing, and the first poll matches the seed, so a change-only push would never send it. Keep the poll-and-diff code in one module both sides import, so the fallback cannot drift.

## Server-timed runs

A ranked time or score comes from the server's clock and the server's state (**SKILL.md** → *Time runs on the server*). The client says what happened (a run started, a run finished); it never sends the time, the score or the rank.

1. **Start only while the room is ready.** The client sends `runStart { run }` with a fresh id per attempt, and only when `room.isReady()`: a start that waited in the send queue (a cold start takes ~15 s) reaches the server late, and the server would rank a shorter time than the player took. The server stores `{ run, start: Date.now() }` under `context.from`.
2. **Count progress as it happens.** Checkpoints, pickups and hits are their own intent messages, each validated on arrival (phase, proximity: **SKILL.md** → *Validation Patterns*; the server's positions lag the client's: *Server Reading Player Positions*). A total sent at the end is a claim.
3. **Finish.** On `runEnd { run }` the server refuses a run with no matching start for that wallet, one shorter than the fastest plausible run of the course or longer than a cap, and a run id it already answered. It computes the result from its own elapsed time and its own counts.
4. **Publish from the server only.** The board is a synced entity the server writes (**SKILL.md** → Pattern 1, server-only writes), persisted at checkpoints (*Storage Patterns*). Cap the length of any display name a client sends.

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

A client timer may still drive the on-screen clock; compare it with the server's only within the margin in **SKILL.md** → *Time runs on the server*. A leaderboard that is a local mock, or seeded with invented names, is not a leaderboard: leave it out of the build until the server path works.

### Replay-verified solo runs

When a solo score depends on how the player played (a boss beaten, a perfect run), the server can check the run by replaying it rather than trusting a total:

1. **Ticket.** On `runStart` the server issues a ticket: an id, a seed and an expiry, stored under `context.from`.
2. **Deterministic simulation in `shared/`.** The game's rules run at a fixed step (1/30 s, never the frame `dt`), take randomness only from a generator seeded with the ticket's seed (`encounters.md` → mulberry32), and read only the recorded inputs. The client runs this code to play; rendering only reads its state.
3. **Tape.** The client records each input with its step number, quantised (positions to 1 mm, angles to fixed decimals) so both sides compute the same floats, caps inputs per step, and uploads the tape in chunks under the message size limit (*Chunking large room payloads*), then `runEnd { ticket }`.
4. **Replay on the server, sliced.** The server runs the same simulation over the tape as a generator that yields every ~120 steps, and advances at most a few jobs (4) for at most ~5 ms per server tick, so verification never stalls the server (*Server Resource Limits*: a turn over 10 s kills the isolate). It accepts the result only if the replay reaches the same outcome; the score is computed by the replay, not sent by the client.

Limits: a replay proves the inputs were legal under the rules, not that a human produced them (a bot can generate a perfect tape). Keep tapes short (cap the step count), expire unfinished tickets, version the tape format so a rules change rejects old tapes, and keep the reward for one run modest.

## Hit and projectile claims (shooters)

Only the shooter's client knows what the player aimed at, so the client detects the hit (a raycast against hit volumes on enemy avatars: **add-interactivity** → *Raycasting* → hitting other players) and the server re-checks every claim against its own state. Pattern from a 5v5 snowball shooter (2026-12):

1. **One shot geometry, shared.** Put the shot's path and the hit tests in `shared/` with no `@dcl/sdk/ecs` import, so client, server and Node tests run the same code (**scene-runtime** → `references/testing.md`). A hitscan shot is one segment of fixed range. A ballistic one is a list of segments stepped at a **fixed** timestep (1/30 s), never the frame `dt`, or each machine computes a different arc.
2. **Two messages per shot.** On fire, `shot { shotId, origin, direction }` with a per-client counter as `shotId`. When the client's ray or simulated flight reaches an enemy's hit volume, `hit { shotId, target, headshot }`. The client sends no hit point and no damage.
3. **On `shot`**, before storing it: `Number.isFinite` on every coordinate of `origin` and `direction` (a NaN passes every `>` check and would be rebroadcast to all clients); match phase, shooter alive, ammo; a cooldown measured on the server with a jitter allowance (`now - last < cooldown - 0.25 s` → drop); `origin` within about 4 m of the shooter's server-read position (no server position for the shooter refuses the shot). Store `{ origin, direction, time, used: false }` under `` `${from}:${shotId}` `` and rebroadcast it to the other clients for the visual.
4. **On `hit`**: the shot exists, is unused, and is younger than a maximum age (6 s worked); the target is a valid enemy. Rebuild the path from the **stored** origin and direction, and accept only if it passes within body radius + projectile radius + tolerance of the target's position as the server sees it. Then mark the shot used: one claim per shot.
5. **Downgrade instead of refusing.** A claimed headshot whose path misses the head counts as a body hit.
6. **Log every refusal with its miss distance and the allowed reach.** The tolerances are tuned from those lines.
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

`now` is the server's clock in seconds (a `dt` accumulator in a system); `canShoot`, `isEnemy`, `serverPosition`, `headOnPath`, `applyHit` and `movingTargets` are the game's own. Clear `shots` at each round change, and wrap both handlers in try/catch (**SKILL.md** → *Running locally*).

### Lag rewind for moving targets

The shooter saw the target where it was one network delay ago, and the claim takes another delay to come back, so a target that keeps moving fails a check against its current server position, and a larger fixed tolerance only lets more misses through. For a target the server itself moves (a bot, an NPC), clients see each move late, and the gap is worse. Keep a short history per target and test the claim against the positions in a short window around the shot, anchored to the time the server received the `shot` message, never to the claim's arrival: a window that runs until the claim arrives grows with every second the claim takes (up to `MAX_AGE`), and every extra second of a running target's path is metres more of free reach.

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

The shooter scene rewound only its server-moved bots (6 s kept, 3 s of rewind, plus 1.5 m of extra slack on bots), testing every position from 3 s before the shot until the claim arrived, a window of up to 9 s with its 6 s claim age: too wide, since a bot running for 9 s covers most of an arena. It checked human targets against their current server position with 2.5 m of tolerance, reasoning that server and shooter both receive a player's position through comms. Rewinding players too is the same code; neither choice was measured. Server and shooter positions also lag for non-combat claims: **SKILL.md** → *Server Reading Player Positions*.

## Sizing a synced component

Size a list held in one component from its serialized form (`@dcl/ecs` schemas): `String` 4 bytes + its UTF-8 bytes, `Number` / `Float` / `Int` 4, `Int64` 8, `Boolean` 1, `Array` 4 + its items, and a `Map` only its fields. A board row `{ address, name, score }` is 46 + (4 + name) + 4 bytes, so 150 rows with 15-character names come to about 10 KB, near the 12 KB per-update limit (SKILL.md → *Messages*): cap name length on the server and give each board its own component.

## Chunking large room payloads

A room message over ~13 KB is refused (**SKILL.md** → *Messages*). Split on code points while counting UTF-8 bytes (`string.length` counts UTF-16 units, so non-ASCII text overshoots), and reassemble per sender, key and version so a live update racing a snapshot never mixes two versions. On the server, where the chunks come from clients, the receiver also range-checks the indices, caps the chunk count and drops abandoned buffers.

```typescript
// shared/chunk.ts
export const CHUNK_BYTES = 8000 // leaves room for the envelope fields under the limit

export function chunkUtf8(text: string, maxBytes = CHUNK_BYTES): string[] {
  const chunks: string[] = []
  let current = ''
  let bytes = 0
  for (const ch of text) { // iterates code points: a surrogate pair is never split
    const cp = ch.codePointAt(0)!
    const size = cp < 0x80 ? 1 : cp < 0x800 ? 2 : cp < 0x10000 ? 3 : 4
    if (bytes + size > maxBytes) { chunks.push(current); current = ''; bytes = 0 }
    current += ch
    bytes += size
  }
  chunks.push(current)
  return chunks
}

// Sender: one message per chunk, { key, version, chunkIndex, chunkCount, payload }.
// Receiver: one buffer per sender + key, reset when version or chunkCount changes.
const MAX_CHUNKS = 32         // caps one payload at 32 × CHUNK_BYTES
const MAX_AGE_MS = 30_000     // an upload not finished by then is dropped
type Buffer = { version: number; parts: string[]; received: number; startedAt: number }
const buffers = new Map<string, Buffer>()

// from: context.from on the server; any constant on a client, where only the server sends.
// On the server, also accept only keys from an allow-list.
export function onChunk(from: string, m: { key: string; version: number; chunkIndex: number; chunkCount: number; payload: string }): string | null {
  const { chunkIndex, chunkCount } = m
  if (!Number.isInteger(chunkCount) || chunkCount < 1 || chunkCount > MAX_CHUNKS) return null
  if (!Number.isInteger(chunkIndex) || chunkIndex < 0 || chunkIndex >= chunkCount) return null
  const now = Date.now()
  const id = `${from.toLowerCase()}|${m.key}`
  let b = buffers.get(id)
  if (!b || b.version !== m.version || b.parts.length !== chunkCount || now - b.startedAt > MAX_AGE_MS) {
    for (const [k, old] of buffers) if (now - old.startedAt > MAX_AGE_MS) buffers.delete(k)
    b = { version: m.version, parts: new Array(chunkCount), received: 0, startedAt: now }
    buffers.set(id, b)
  }
  if (b.parts[chunkIndex] === undefined) b.received++
  b.parts[chunkIndex] = m.payload
  if (b.received < chunkCount) return null
  buffers.delete(id)
  return b.parts.join('') // complete text of this version
}
```

## Client signs, server adds the secret

A `fetch` or `signedFetch` made on the server is not signed as any player, so an API that requires the player's signed-fetch headers refuses it (a reward API answered `sign_required` once claims moved to the server, observed 2026-11). For a third-party API that needs both the player's signature and a secret (a rewards or claim API): the client signs the exact request the server will make (a URL constant both sides import, never one taken from the message) with `getHeaders()` from `~system/SignedFetch`, and sends the headers in a room message. The server keeps only the `x-identity-*` headers, checks that they were signed by `context.from`, throttles per sender, takes the beneficiary from `context.from`, adds the secret to the body and makes the call. The secret never reaches a client, and a client cannot set any other header on the server's request.

```typescript
// shared/config.ts: the one URL both sides use; its host is not covered by the signature
export const REWARD_URL = 'https://rewards.example.com/api/claim'

// client
import { getHeaders } from '~system/SignedFetch'
const { headers } = await getHeaders({ url: REWARD_URL, init: { method: 'POST', headers: { 'Content-Type': 'application/json' } } })
room.send('claim', { rewardId, signedHeaders: JSON.stringify(headers) })

// server (EnvVar from '@dcl/sdk/server')
const CLAIM_COOLDOWN_MS = 10_000
const lastClaimAt = new Map<string, number>()
const inFlight = new Set<string>()

room.onMessage('claim', async (data, context) => {
  if (!context) return
  const from = context.from.toLowerCase()
  const now = Date.now()
  if (inFlight.has(from) || now - (lastClaimAt.get(from) ?? 0) < CLAIM_COOLDOWN_MS) return // reply "busy"
  lastClaimAt.set(from, now)
  if (lastClaimAt.size > 1_000) {                     // bounded: drop entries past their cooldown
    for (const [k, t] of lastClaimAt) if (now - t >= CLAIM_COOLDOWN_MS) lastClaimAt.delete(k)
  }
  inFlight.add(from)
  try {
    const forwarded: Record<string, string> = {}
    for (const [k, v] of Object.entries(JSON.parse(data.signedHeaders) as Record<string, unknown>)) {
      if (/^x-identity-/i.test(k) && typeof v === 'string') forwarded[k.toLowerCase()] = v
    }
    // Link 0 of the auth chain is the SIGNER; its payload is the wallet that signed.
    const signer = JSON.parse(forwarded['x-identity-auth-chain-0'] ?? '{}').payload
    if (typeof signer !== 'string' || signer.toLowerCase() !== from) return // reply with an error
    const key = await EnvVar.get('REWARD_API_KEY')
    if (!key) return // fail closed (SKILL.md → Environment Variables)
    const res = await fetch(REWARD_URL, {
      method: 'POST',
      headers: { ...forwarded, 'Content-Type': 'application/json' },
      body: JSON.stringify({ key, beneficiary: context.from })
    })
    // … reply to context.from with the outcome
  } catch {
    // reply with an error: one reply on every path
  } finally {
    inFlight.delete(from)
  }
})
```

- It works only when the API does not bind the body to the signature: the server changes the body, so an API that checks a non-empty `metadata.hashPayload` (**scene-runtime** → *Your own backend*) refuses it.
- The server must call the exact URL and method the client signed. The headers carry a timestamp the API checks, so forward them as soon as the message arrives rather than queueing them.
- The forwarded headers are a credential for that URL until their timestamp expires: never log them, nor a successful response that carries a reward token.
- Every other value the client sends (`rewardId`, a node name) is still client input: look it up in a server-side allow-list.
- The API verifies the signature; the server's check that the signer is the sender is what ties the reward to the player who asked. If the API does not refuse a second claim by itself, keep a claimed-once record per wallet in Storage.
- Each claim costs a host call (`EnvVar.get`) and an outbound `fetch` on the isolate's shared in-flight cap, and a burst of claims uses up the cap every player's `Storage.set` shares: keep the per-sender throttle (*Server Resource Limits*).

### A claim that survives a crash and never goes out twice

When the server grants rewards itself (on a completion, on rejoin retries), keep a status per reward and player in the player's Storage record: `earned` → `claiming` → `claimed` (with the provider's claim id) or `failed` (with its error).

- **Lock before the first `await`.** Check and add the in-flight key in the same synchronous block, then re-read the reward's status after every `await`. A lock taken after `await EnvVar.get(...)` lets two triggers (a completion and a rejoin retry) both pass the check and both POST.
- **Persist `claiming` before the request, and send only if that save resolved `true`.** On load, turn a leftover `claiming` into `failed` and retry it later: the crash may have come before or after the provider saw the request.
- **Turn on the provider's per-player limit too** (a dispenser's "limit assignments"), so a request that went through but timed out cannot grant twice on retry.
- Decide guest status from server data (`PlayerIdentityData`); a player the server has not seen yet counts as a guest and keeps the reward `earned` until a later check.

## One request at a time per wallet

Two messages from one player that arrive together both run their handler, and each handler that `await`s Storage reads the same stored value: both grant, or the second write erases the first. Chain each wallet's requests and keep its loaded record in memory, so every request builds on the previous one and none is dropped (an in-flight set refuses the second instead):

```typescript
const records = new Map<string, PlayerRecord>()     // loaded once per wallet, then reused
const queues = new Map<string, Promise<void>>()

room.onMessage('questRequest', (data, context) => {
  if (!context) return
  const address = context.from.toLowerCase()
  const next = (queues.get(address) ?? Promise.resolve()).then(() => handleRequest(address, data))
  queues.set(address, next)
  void next.then(() => { if (queues.get(address) === next) queues.delete(address) })
})
// handleRequest catches its own errors: a rejection would break the chain for that wallet
```

Remove a wallet's `records` entry when the presence sweep below finds the player gone (after its last save), or the map grows by every wallet ever seen.

## Free what a player holds with a presence sweep

A "leave" message is never guaranteed: a closed tab or a dropped connection sends nothing. Every 1–2 s, build the set of present addresses from `PlayerIdentityData` and release everything held by a wallet not in it (a seat, a carried prop, a turn). Skip the scan while nothing is held.

```typescript
let sweepTimer = 0
engine.addSystem((dt) => {
  sweepTimer += dt
  if (sweepTimer < 1.5 || holders.size === 0) return
  sweepTimer = 0
  const present = new Set<string>()
  for (const [, id] of engine.getEntitiesWith(PlayerIdentityData)) present.add(id.address.toLowerCase())
  for (const address of holders.keys()) if (!present.has(address)) release(address)
})
```

Clients do the same for per-player visuals they pooled for remote players: release a player's visuals when their address leaves the visible set, whatever messages did or did not arrive.

## A vehicle one player drives

The pilot's client simulates the vehicle so steering feels immediate; the server relays it; everyone else follows.

- **Server:** seat arbitration on the server (first request pilots, later ones ride, all from `context.from`). Accept a `pose` message only from the recorded pilot, check every number with `Number.isFinite`, keep the position inside the route's bounds and the step within the vehicle's top speed since the last accepted pose, then write a server-only synced component (validator: server-only writes). Free the seat with the presence sweep above.
- **Pilot:** send the pose at a fixed rate (10 Hz) only while it changes; nothing while the vehicle is still.
- **Everyone else:** move toward the synced pose each frame with a frame-rate-independent factor (`t = Math.min(1, sharpness * dt)`, `Vector3.lerp` / `Quaternion.slerp`), and snap when the gap exceeds a distance (a teleport, the first pose).
- **Leaving:** a player who steps off locally sets a pending flag until the server's state shows them gone, so the stale synced state does not seat them again.

## Self-healing resend across two backends

Progress recorded on the Multiplayer Server and proven on another backend (SKILL.md → *A second backend beside the Multiplayer Server*). When the client sees the proof (the item is in the inventory the other backend serves) and the step is still missing on this server, it re-sends the step once per visit. The server ignores transitions that do not apply and answers every request with the full state, so a resend is harmless.

## State Reconciliation

When server state diverges from client state, the server always wins:

```typescript
// Server-side: apply authoritative state
function reconcileState() {
  const state = GameState.getMutable(stateEntity)

  // Server calculates correct state
  state.timeRemaining = Math.max(0, state.timeRemaining - 1)

  if (state.timeRemaining <= 0 && state.phase === 'active') {
    state.phase = 'ended'
    room.send('gameEnded', { winnerId: findWinner() })
  }
}
```

Because `validateBeforeChange` blocks client writes, clients can only read the state and send messages. The server is the single source of truth.

## Per-Player Synced Entities

Pattern for one server-created synced entity per connected player (per-player score, hold time, wallet, etc.). Three rules, each learned from a production failure on a long-running headless server:

1. **Never derive an explicit sync id from the player's address** (e.g. `hash(address) % 100000`). An explicit sync id makes the network identity *global* — `(networkId: 0, entityId: <id>)` — with a hard collision check that throws `syncEntity failed because the id provided is already in use`. A hashed per-player id collides both across players (birthday bound: ~50% chance of a collision by ~370 distinct addresses in a 100k range) and when the *same* player reconnects after their previous entity was removed (`removeEntity` leaves the `NetworkEntity`, so the id stays taken: **multiplayer-sync** → `references/networking-patterns.md`). Omit the id — auto-allocation is `(networkId: <this peer>, entityId: <unique local entity>)`, unique by construction — and store the player's address in a component field (`playerId`). All lookups match on that field, never on the network id. Reserve explicit enum ids for fixed singletons (game state, flag, leaderboard).
2. **Validate cached entity handles before reuse.** Long-running servers recycle entity slots, so a `Map<address, Entity>` can end up pointing at an entity whose component is gone. Reusing it blindly makes `getMutable()` throw `[mutable] Component <name> for <id> not found` on every frame — and any round-end/cleanup logic that touches the entity goes down with it.
3. **Never adopt reserved-range entities from component scans.** Scene-created entities always have entity *number* ≥ 512 (`entity & 0xffff` — the upper bits are the version). Numbers below 512 are reserved/avatar-range slots owned by the runtime: caching one hands out a handle that goes stale when the host recycles the slot, and calling `engine.removeEntity()` on one can delete an avatar entity.

```typescript
// server/players.ts
import { engine, Entity } from '@dcl/sdk/ecs'
import { syncEntity } from '@dcl/sdk/network'
import { PlayerScore } from '../shared/schemas'  // has a `playerId: Schemas.String` field

const playerEntities = new Map<string, Entity>()
const RESERVED_ENTITY_LIMIT = 512

export function getOrCreatePlayerEntity(address: string): Entity {
  const key = address.toLowerCase()
  const cached = playerEntities.get(key)

  // Rule 2: only reuse the cached entity if it STILL carries the component.
  if (cached !== undefined && PlayerScore.getOrNull(cached) !== null) return cached
  if (cached !== undefined) {
    playerEntities.delete(key)
    try { engine.removeEntity(cached) } catch { /* already gone */ }
  }

  const entity = engine.addEntity()
  PlayerScore.create(entity, { playerId: key, score: 0 })
  // Rule 1: NO explicit sync id — auto-allocate; identity lives in `playerId`.
  syncEntity(entity, [PlayerScore.componentId])
  playerEntities.set(key, entity)
  return entity
}

// After a server restart, the CRDT snapshot may already contain per-player
// entities from the previous run. Re-adopt them by scanning for the component
// and keying on the playerId FIELD (never the network id), removing duplicates.
export function reconcilePlayerEntities(): void {
  for (const [entity, data] of engine.getEntitiesWith(PlayerScore)) {
    // Rule 3: never adopt or remove a reserved/avatar-range entity.
    if (((entity as number) & 0xffff) < RESERVED_ENTITY_LIMIT) continue
    const key = data.playerId.toLowerCase()
    const existing = playerEntities.get(key)
    if (existing === undefined) {
      playerEntities.set(key, entity)
    } else if (existing !== entity) {
      engine.removeEntity(entity)  // duplicate from a previous run
    }
  }
}
```

In per-frame systems, prefer `getMutableOrNull` + guard over `getMutable` so a transient stale handle skips one tick instead of throwing every frame:

```typescript
export function scoreSystem(dt: number): void {
  for (const key of activePlayers) {
    const entity = getOrCreatePlayerEntity(key)
    const mutable = PlayerScore.getMutableOrNull(entity)
    if (!mutable) continue  // stale this tick — getOrCreate self-heals next call
    mutable.score += computeDelta(key, dt)
  }
}
```

## Storage Patterns

Basic `Storage` API usage (Scene + Player get/set/delete, boolean-checking) and the CLI commands are in `{baseDir}/references/auth-server-examples.md` → Storage. The concurrent host-call cap that makes over-frequent writes fail is documented under Server Resource Limits below. This section covers the **checkpoint persistence pattern** that follows from that cap.

**Key player data by the lower-cased address.** `context.from` arrives exactly as the transport reports it, with no case normalization. Lower-case it once at the top of each handler (`const address = context.from.toLowerCase()`) and use that value for every in-memory map, `dirty` set and Storage call. A mix of raw and lower-cased keys splits one player's data across two entries.

### Persist at Checkpoints, Not on Every Change

Storage is durable persistence for data that must survive restarts/deploys, **not** a live datastore. A server should hold its working state in memory (faster and correct) and flush to Storage only at meaningful checkpoints. Over-frequent writes hit the isolate's in-flight host-call cap (see Server Resource Limits) and the excess `Storage.set` resolves to `false` — a silent, unchecked write loss.

**Anti-pattern — write per event/tick:**
```typescript
// BAD: one Storage.set per score change floods the queue
room.onMessage('claimPoint', async (data, context) => {
  if (!context) return
  const address = context.from.toLowerCase()
  scores[address] = (scores[address] ?? 0) + 1
  await Storage.player.set(address, 'score', String(scores[address])) // fires every claim
})
```

**Correct pattern — keep state in memory, persist at checkpoints / debounced:**
```typescript
// GOOD: mutate in-memory state on every event; persist only on meaningful checkpoints
const scores: Record<string, number> = {}
const dirty = new Set<string>()

room.onMessage('claimPoint', (data, context) => {
  if (!context) return
  const address = context.from.toLowerCase()
  scores[address] = (scores[address] ?? 0) + 1
  dirty.add(address)                    // mark for later flush, no Storage call here
})

// Debounced flush: run periodically (e.g. every ~30s via a dt-accumulator system),
// and always flush the relevant key at real checkpoints (game over, player leaves).
// set() resolves false when the write failed (e.g. host-call cap hit) — keep the
// key dirty so the next flush retries it instead of losing the update.
// Clear the key BEFORE the await: a score change that lands during the write marks it
// dirty again, so the next flush saves it. Clearing after the await would lose that change.
async function flush() {
  for (const address of [...dirty]) {
    dirty.delete(address)
    const ok = await Storage.player.set(address, 'score', String(scores[address]))
    if (!ok) dirty.add(address)
  }
}
```

Persist on: game over, player leaves, round end, or a periodic debounced save. Never persist on: every score change, every position update, every frame/tick.

**Keep a leaving player's state until its last save lands.** Deleting the in-memory record on leave and then saving it loses everything since the last checkpoint when that `set` resolves `false`: the periodic flush only walks players it still holds. Drop the record only after the save resolves `true`; otherwise keep it in `dirty` (or a retry list) for the next flush. Never save a record whose load failed (*Load-or-create* below).

### Serialize multi-key read-modify-write

The SDK serializes writes to **one** key, not a sequence of reads and writes across keys. An end-of-match save that reads each player's totals, adds the match, writes them, then merges the totals into the stored top-N boards interleaves with the next match's save at every `await`, and the later write wins with stale rows. Queue every such task on one promise chain:

```typescript
let queue: Promise<void> = Promise.resolve()
function enqueue(task: () => Promise<void>) {
  queue = queue.then(task).catch((err) => console.log('[SERVER] storage task failed', err))
}

let boardsLoadedFor = '' // set to periodKey() at the end of a successful loadBoards(), never before
async function saveMatch(results: MatchResult[]) {
  if (boardsLoadedFor !== periodKey()) await loadBoards() // a failed load throws here and aborts the save
  // ...read, add and write each player's totals, then merge them into the loaded boards and write those
}
export function recordMatch(results: MatchResult[]) {
  enqueue(() => saveMatch(results))
}
```

- The `.catch` keeps one failed task from breaking every later one.
- Merged top-N boards are written from what is in memory. **Never write them when loading them failed**: the merge of an empty list would replace the stored board. Reload first, and let a failed reload abort the save, as above.
- Read requests that only answer a player (`myStats`) can go through the same queue, so they see the totals the save just wrote.
- The queue orders one server's writes only. Two servers (an old deploy beside a new one: **SKILL.md** → *Version Control of Deploys*) still race, since Storage has no compare-and-set.

### Load-or-create a player save (never overwrite on join)

Assigning default data every time a player joins wipes their save. Read first; create only on a confirmed absence. `Storage.player.get` resolves `null` only when the key does not exist and **throws** when the read fails. Catch the failure, leave the player unloaded and tell the client so it can retry the join. Defaults followed by a write would replace the real save. While the save is unloaded, every handler for that player returns early, so an uncaught throw drops their later actions silently.

```typescript
type PlayerSave = { coins: number; crops: number; grownAt: number }
// In-memory working state, keyed by lower-cased address. No prototype, so a key like
// '__proto__' or 'constructor' never finds an inherited value.
const saves: Record<string, PlayerSave> = Object.create(null)
const dirty = new Set<string>() // addresses whose save changed since the last flush

// Checkpoint flush for this example: writes the whole save under the 'save' key
async function flushSaves() {
  for (const address of [...dirty]) {
    dirty.delete(address) // before the await, so a change during the write stays dirty
    const ok = await Storage.player.set(address, 'save', saves[address]) // false = not persisted, retry next flush
    if (!ok) dirty.add(address)
  }
}

async function loadOrCreate(address: string): Promise<PlayerSave> {
  const key = address.toLowerCase()
  if (saves[key]) return saves[key]                       // already loaded this session
  const stored = await Storage.player.get<PlayerSave>(key, 'save') // throws on failure
  if (stored) return (saves[key] ??= stored)
  const fresh: PlayerSave = { coins: 0, crops: 0, grownAt: Date.now() }
  saves[key] ??= fresh
  dirty.add(key)                                          // persisted at the next checkpoint
  return saves[key]
}

room.onMessage('playerJoin', async (_data, context) => {
  if (!context) return
  const address = context.from.toLowerCase()
  try {
    const save = await loadOrCreate(address)
    if (settleIdle(save)) dirty.add(address) // see below
  } catch (error) {
    console.error(`[Server] could not load save for ${address}`, error)
    room.send('saveUnavailable', {}, { to: [context.from] }) // client re-sends playerJoin after a delay
  }
})
```

`??=` keeps whichever value landed first if two joins race. Same rule for scene-wide state: `Storage.get(key)` → create only on `null`.

**Load a crowd a few at a time.** Each uncached read is a host call, and players who arrive together (an event teleport, a server restart with people inside) send one read per player per key at once. Reads over the in-flight cap (*Server Resource Limits* below) fail, and those players get `saveUnavailable`. Queue joins and keep at most about five loads in flight (Creator Fund review 2026-12: 16 players joining at once made about 64 reads, and the ones over the cap failed). When a player can earn before their save arrives, add the earnings to a pending record and merge it into the save once it loads, so the action still counts.

### Validate every transfer on the server

A client message is a request, not a fact. Validate every field before using it:
- **Addresses:** a client-sent address must match `0x` plus 40 hex digits. Otherwise a value like `'__proto__'` can reach your maps and your `dirty` set. `Storage.player.*` throws a `TypeError` on anything else.
- **Amounts:** an amount must be a positive finite number (an integer, for counts), and the sender must hold enough. Otherwise `amount: -500` moves money *to* the sender. `Schemas.Int` constrains the type, not the sign.

```typescript
const ADDRESS = /^0x[0-9a-f]{40}$/

room.onMessage('giveCoins', (data, context) => {
  if (!context) return
  const fromAddress = context.from.toLowerCase()
  const toAddress = String(data.to).toLowerCase()
  if (!ADDRESS.test(toAddress) || toAddress === fromAddress) return // rejects junk keys and self-transfers
  const from = saves[fromAddress]
  const to = saves[toAddress]
  if (!from || !to) return                              // both players must be in the scene (saves loaded)
  const amount = data.amount
  if (!Number.isInteger(amount) || amount <= 0) return  // rejects NaN, Infinity, negatives, fractions
  if (from.coins < amount) return
  from.coins -= amount
  to.coins += amount
  dirty.add(fromAddress); dirty.add(toAddress)
})
```

This handler only moves coins between players whose saves are loaded, which means both are in the scene. A transfer to anyone else returns without effect. To pay an offline player, validate the address first, then `await loadOrCreate(toAddress)`. Skipping the validation would let any string create a persisted save. After the `await`, read the balances again and run the checks and the update with no further `await`. An `await` between the checks and the update lets a second message run, pass the same checks and spend the same coins again.

Apply the same checks to buys, sells, crafting and rewards: the server computes the price and the result; the client only names what it wants.

### Progress while nobody is in the scene (idle / offline)

Never keep a timer running for crops, restocks or energy refills. Nothing is guaranteed to run while the scene is empty: the players' clients are gone, and the Multiplayer Server may be stopped between visits. Store the time progress was last settled; on the next visit compute progress from elapsed time and move the timestamp forward. Use the **server's** `Date.now()` — a client clock can be set forward to skip waits, so never accept a client-sent timestamp.

```typescript
const MS_PER_CROP = 60_000
const MAX_CROPS = 50

// Returns true when the save changed, so the caller can mark it dirty
function settleIdle(save: PlayerSave, now = Date.now()): boolean {
  const elapsed = Math.max(0, now - save.grownAt)        // ignore backwards clock jumps
  const grown = Math.floor(elapsed / MS_PER_CROP)
  if (grown === 0) return false
  save.crops = Math.min(MAX_CROPS, save.crops + grown)
  // Keep the unfinished remainder; once capped, restart the clock at now.
  save.grownAt = save.crops >= MAX_CROPS ? now : save.grownAt + grown * MS_PER_CROP
  return true
}
```

Call it on join and before any action that reads or spends the progressed value (harvest, buy). When it returns `true`, mark the save dirty and persist it at the next checkpoint like any other state. Scene-wide variants (a shop restock shared by everyone) store the timestamp under a scene key instead.

### Append-only logs: write-once versioned keys in Storage

Storage holds **JSON values keyed by name** (here, CSV text), with no append and **no compare-and-set**. Read-modify-write of one key loses data: rewriting a part in place lost rows on a live World (a CSV shrank from 8183 B to 7852 B between two flushes) through any of three paths — two server instances flushing at once (an old and a new deploy overlap), a read that comes back behind the last write, or a read that misses a key that exists. The Scene Feedback module (`sdk7-test-scenes/scenes/0,-1-scene-feedback`, `src/scene-feedback/lib/server/parts.ts`) is the reference implementation; reuse its shape for any server-side event log (playtest answers, round results, telemetry).

**Rule: never rewrite a key that more than one writer, or a stale read, can touch.** Write each snapshot to a new, unique, time-sortable key, and delete only write-once keys you have read and merged.

Flush, per part:

1. **List** the part's versions by prefix (`scene-feedback-<part>-`), oldest first.
2. **Merge** their rows by row `id`, first seen wins.
3. **Append** only the batch rows whose `id` is not already there.
4. **Write a new version** `scene-feedback-<part>-<YYYYMMDD-HHMMSS UTC>-<4 random base36>.csv`. `Storage.set` returning `false` → throw (the batch stays buffered).
5. **Read it back.** Identical → delete exactly the versions read in step 1. Different → delete nothing; the next flush merges them all again.

A race or a missed read leaves an extra version, never a lost row: a row is always in at least one key, and the next flush merges the versions back into one. Versions left by a race are merged before a full part rolls over; more than **3** versions of one part is logged (new versions keep failing to read back). The head key `scene-feedback-csv-head` is only a hint for the open part — a lost update makes the next flush walk forward again.

Storage on the auth-server SDK, as this pattern uses it (verified on the `auth-server` branch of js-sdk-toolchain):

```typescript
// reads bypass the SDK's read cache; paging until the reported total
const get = <T>(key: string) => Storage.get<T>(key, { fresh: true })
async function list(prefix: string) {
  const entries: { key: string; value: unknown }[] = []
  for (;;) {
    const page = await Storage.getValues({ prefix, offset: entries.length }) // also takes limit
    entries.push(...page.data)
    if (page.data.length === 0 || entries.length >= page.pagination.total) return entries
  }
}
```

**`{ fresh: true }` is not a freshness guarantee.** It skips the SDK's own cache only. The Storage service itself served an old value of a key for an hour or more on a live World, `fresh` or not, across a server restart. Write-once keys are immune (an old read of a key written once is the same value); a key that is still rewritten is not. So a key from before the switch to versions (`scene-feedback-N.csv` here) is merged at every flush and **never deleted by the server** — an instance still on the old code may append to it, and no read proves the merge holds all its rows. The owner deletes it by hand once no server runs the old code and the newest version holds all its ids.

Readers download **every** file of a part (the old-format file plus all versions) and dedupe by `id`; duplicates across files are expected.

Test it against a fake Storage that can lag, miss a read once, get stuck on an old value, and interleave two flushes (every fake method starts with `await Promise.resolve()`); assert both that no row is **lost** and that no file **repeats** an id — a loss-only check passes a broken merge. The module's `test/flush.test.ts` (vitest) does this.

Limits and failure modes this pattern still has (all **design** constraints, not bugs):

- **A crash or redeploy loses up to a minute of acknowledged rows** (more if Storage writes are failing and the buffer keeps growing), and they are never resent — the server **acknowledges a response once it is buffered**, before the write. Never use this for anything that must not be lost (payments, prize state); checkpoint those synchronously and check the boolean.
- **Dedup on a client-generated `id`** so a retried submission is not counted twice.
- **Per-writer rate cap**: the module allows one address at most **100 rows / 10 min**; beyond that it drops. Add an equivalent cap to any append log you expose to clients — otherwise one client can fill a World's storage budget.
- **Bounded buffer**: 2000 rows. Past that the server **stops acknowledging**, and the client retries every 3 s for up to 30 s before giving up.
- **Escape on write**: flatten text to one line, and prefix a leading `= + - @` with `'` so a spreadsheet does not execute a submitted cell as a formula. Player-submitted text in a CSV is untrusted input.
- **Storage ceilings**: **512 KB per value**, **10 MB per World**, shared by every scene in that World. Parts roll over at **400 KB** (`PART_MAX_BYTES`), which is what keeps every version under the per-value ceiling; separately, one flush takes at most 200 KB of new rows (`BATCH_MAX_BYTES`) and leaves the rest for the next flush. Every extra version also counts against the 10 MB until the next flush deletes it.

## Server Resource Limits

The headless server runs each scene in a sandboxed V8 isolate with hard resource/DoS caps. Design scenes to stay well under these — several are enforced by **silently dropping** data or by **terminating the isolate** (killing the server for everyone in the scene). Numbers below are defaults; a scene cannot raise them.

Limits a scene creator can realistically hit and should design around. The concurrent requests, fetch timeout and room message rows are read from the Bevy engine that runs the Multiplayer Server; the others come from the earlier `hammurabi-headless` server. Where they disagree, the Bevy rows win:

| Limit | Value | Enforcement on breach |
|---|---|---|
| In-flight host calls (isolate-wide, incl. Storage) | **40** concurrent | excess call rejects (`too many concurrent host calls`); SDK resolves `Storage.set` to `false` |
| Isolate memory | **256 MB** ceiling | isolate disposed (server dies) |
| Sync execution per turn | **10,000 ms** wall-clock | overrun terminates & disposes the isolate |
| Async turn settle | **60,000 ms** | overrun terminates & disposes the isolate |
| Inbound messages per peer | **300** per **1,000 ms** window | excess data frames dropped |
| Inbound packet size | **131,072 bytes** (128 KB) per packet | oversized packet dropped entirely |
| Concurrent requests: `fetch`, `signedFetch` and Storage together | **5** per scene (bevy-explorer `dcl_js/src/request_policy.rs`) | extra ones wait in a queue for a free slot, so a burst of slow requests delays saves |
| Fetch timeout | **15 s** from when the request is sent until the whole response, body included, has arrived; `fetch` and `signedFetch` alike (bevy-explorer `dcl_js/src/request_policy.rs`) | the call fails and the server never retries. Retry in scene code only what is safe to repeat (a read, or a write the other side deduplicates by id), a few times at most with a growing delay. The request can have succeeded upstream before the deadline, so blindly retrying a reward `POST` can grant it twice |
| Max fetch redirects | **5** hops | fetch fails on the 6th redirect |
| Max fetch response body | **10 MB** | fetch fails |
| Max open WebSockets | **32** concurrent | additional connections rejected |
| Max WebSocket message | **1 MB** (1,048,576 bytes) | oversized send rejected locally |
| Outbound `sendMessages` per tick | **512** | excess messages dropped |
| Room message | **13,269 bytes** | that message is not sent; logged once per scene |
| Live entities | **100,000** max | — (very unlikely to hit) |

Room messages and CRDT sync share the message limits. Message size in detail: SKILL.md → *Messages*. Sending also stops for the tick once the scene has sent 512 messages or made 1,000 RPC calls in it: the rest of the batch is dropped, not carried over (`binary message not sent: the scene sent 512 messages this tick`, `… the scene made 1000 RPC calls this tick`; bevy-explorer `dcl_js/src/comms.rs`).

The in-flight host-call cap is **isolate-wide**: one counter (`maxInflightHostCalls`, default 40, in `decentraland/hammurabi-headless`) shared by every host call the scene makes — `signedFetch`, runtime APIs, and each Storage request — not a per-Storage or storage-service queue. On breach the excess call **rejects** immediately with `Error('too many concurrent host calls')`; nothing is queued or retried. The SDK's Storage wrapper (`@dcl/sdk/server`) catches that rejection (internally `wrapSignedFetch` converts it into an error tuple), logs a `console.error`, and resolves the call to **`false`**: `Storage.set` / `Storage.player.set` never throw on a failed write, so an unchecked write fails silently and persisted state goes stale or is lost. Always check the boolean. The `delete` variants behave differently: a failed delete **throws**, and `false` only means the key did not exist.

Design implications:
- **Storage**: keep working state in memory; persist only at checkpoints (see Storage Patterns above). Never `Storage.set` per event/tick, and always check the boolean it resolves to — `false` means the write did not persist.
- **Memory**: in-memory state is the right place for working data, but it is not unbounded — 256 MB caps how much you can cache. Prune stale per-player state when players leave (*Free what a player holds with a presence sweep*).
- **CPU**: never run unbounded synchronous loops on the server; a single turn exceeding 10 s kills the isolate for all players. Spread heavy work across ticks with a dt-accumulator system.
- **Messages**: throttle client→server sends; a peer exceeding 300 msgs/s has excess frames dropped (they are lost, not queued). Never send per-frame.

Source: `decentraland/hammurabi-headless` Resource / DoS limits (host calls, isolate memory, sync/async execution, inbound rate/packet, fetch, entities, comms message). Values cross-checked against the `93,-9-authoritative-server-limits-lab` shared config (https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/93,-9-authoritative-server-limits-lab). The in-flight cap of 40 is `maxInflightHostCalls` (`HAMMURABI_MAX_INFLIGHT_HOST_CALLS`), enforced isolate-wide in the injected sandbox globals — it is NOT a storage-service limit; Storage requests simply count against it like every other host call.

## Production Logs

Use `scene-insights` for deployed server log search, bounded live tails, execution history and CPU/memory metrics. Logs and metrics are retained for 7 days across restarts and redeploys. Read `{baseDir}/references/scene-insights.md` first for the installed-CLI check, scoped login, target selection and output handling.

```bash
# Genesis City scene: a bounded live tail
npx sdk-commands scene-insights tail --position=-1,2 --for 30s --lines 20 --json

# World: a bounded live tail
npx sdk-commands scene-insights tail --world WORLD_NAME.dcl.eth --for 30s --lines 20 --json
```

The wallet must be in the deployed scene's root-level `logsPermissions` array, or be the World's owner or a deployment collaborator whose grant covers the whole World or every deployed parcel of the scene. For Genesis City, the owner or delegated LAND manager (`operator`, `updateOperator`, `updateManager`, or `approvedForAll`) of the deployed scene's base parcel also has access, without a `logsPermissions` change or redeploy. Rights on another parcel alone do not qualify. See [Scene Insights access](scene-insights.md#access-and-signing-in) for current-permission and retained-history behavior. Report missing permissions; leave wallet selection, permission changes and redeployment to the user unless explicitly authorized. These commands retrieve server logs, not client logs.

**Bring client failures into the server log.** Errors that happen only on players' screens (an asset that failed to load, a caught exception in a system, a mobile-only fallback) never reach `scene-insights`. Send them up as a `report { text }` message: on the client, cut each line to a few hundred characters, send each distinct line once per session, hold lines until the room is ready (`room.isReady()`), and also `console.log` them. On the server, do the cutting again, since a modified client skips its own: cut each line to the same length, strip every control character (`text.replace(/[\u0000-\u001f\u007f-\u009f]/g, ' ')`, not only newlines, since `scene-insights tail` prints it in a terminal), cap lines per wallet (about 20 per server run, or one per second), and log them with the sender's address and their party or instance, so `scene-insights tail` shows which players hit which failure. Treat the text as untrusted: it is logged, never parsed or shown to other players.
