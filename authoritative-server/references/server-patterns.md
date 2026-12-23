# Multiplayer Server Patterns

Wiring for the server itself. Rules and API essentials: `{baseDir}/SKILL.md`. Patterns with their own file:

| Pattern | File in `{baseDir}/references/` |
|---|---|
| *Server-timed runs*, *Replay-verified solo runs*, *Hit and projectile claims (shooters)*, *Lag rewind for moving targets* | `runs-and-hit-claims.md` |
| *Request/reply over room messages*, *Sizing a synced component*, *Chunking large room payloads* | `room-messages.md` |
| *Client signs, server adds the secret*, claims paid once, *Self-healing resend across two backends* | `external-apis.md` |
| Player saves, transfers, *Progress while nobody is in the scene (idle / offline)*, append-only logs | `storage.md` |
| *Server Resource Limits* | `server-limits.md` |

## Complete Server Setup

### Entry Point (index.ts)

```typescript
import { isServer } from '@dcl/sdk/network'
// Every import is static. A module first evaluated after the engine seals throws
// "Engine is already sealed" if it, or an SDK module first loaded with it (@dcl/sdk/react-ecs
// defines the UI components), defines a component.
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

Only the *calls* branch on `isServer()`. Keep the top-level code of server and client modules to definitions: a top-level system, entity or `~system` call runs on both sides.

### Shared Schemas (shared/schemas.ts)

Components are defined at module scope, since both sides need them. The `validateBeforeChange()` calls go in a function that `main()` calls.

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

The server is the single source of truth: clients read the synced state and send messages, and only server systems change `GameState`.

## Deny-by-default write guard

A component without a validator accepts every client write, on any entity, including entities the client invents. Close that with one global validator per component that refuses client writes unless a rule allows them. The server's own writes never pass through validators, so refusing everything does not stop the server.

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

- **One global slot per component.** The guard replaces every global validator registered before it, the `GameState` one from `registerValidators()` above included, and a later `X.validateBeforeChange(cb)` replaces the guard for `X`. With the guard installed, move each rule into `CLIENT_WRITABLE` (a server-only component such as `GameState` needs no entry) and drop the separate global validators. Per-entity validators (`protectServerEntity`) still apply on top: a write must pass both.
- **Check values, not only who may write.** `isValidScreenState` (yours) bounds every field: an index within the scene's own list, timestamps near the server's `Date.now()`.
- **Room messages never reach validators.** Check every field in each `onMessage` handler.

## Per-Player Synced Entities

One server-created synced entity per connected player (score, hold time, wallet):

1. **Never derive an explicit sync id from the player's address** (e.g. `hash(address) % 100000`). An explicit id is a *global* network identity with a hard collision check that throws `syncEntity failed because the id provided is already in use`. Hashed ids collide across players (~50% chance by ~370 addresses in a 100k range), and when the *same* player reconnects after their entity was removed (`removeEntity` leaves the id taken: **multiplayer-sync** → `references/networking-patterns.md`). Omit the id: auto-allocation is unique by construction. Store the address in a component field (`playerId`) and match every lookup on it, never on the network id.
2. **Validate cached entity handles before reuse.** Long-running servers recycle entity slots, so a `Map<address, Entity>` can point at an entity whose component is gone. `getMutable()` then throws `[mutable] Component <name> for <id> not found` on every frame, and any round-end or cleanup logic that touches the entity fails with it.
3. **Never adopt reserved-range entities from component scans.** Scene-created entities have an entity *number* ≥ 512 (`entity & 0xffff`; the upper bits are the version). Lower numbers are reserved/avatar slots owned by the runtime: a cached one goes stale when the host recycles the slot, and `engine.removeEntity()` refuses them.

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

In per-frame systems use `getMutableOrNull` and a guard, so a stale handle skips one tick instead of throwing every frame:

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

## One request at a time per wallet

Two messages from one player that arrive together both run their handler, and each one that `await`s Storage reads the same stored value: both grant, or the second write erases the first. Chain each wallet's requests and keep its loaded record in memory, so each request builds on the previous one and none is dropped (an in-flight set refuses the second instead):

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

- **Server:** decides the seats (first request pilots, later ones ride, all from `context.from`). Accept a `pose` message only from the recorded pilot, check every number with `Number.isFinite`, keep the position inside the route's bounds and the step within the vehicle's top speed since the last accepted pose, then write a server-only synced component. Free the seat with the presence sweep above.
- **Pilot:** send the pose at a fixed rate (10 Hz) only while it changes.
- **Everyone else:** move toward the synced pose each frame with a frame-rate-independent factor (`t = Math.min(1, sharpness * dt)`, `Vector3.lerp` / `Quaternion.slerp`), and snap when the gap exceeds a distance (a teleport, the first pose).
- **Leaving:** a player who steps off locally sets a pending flag until the server's state shows them gone, so the stale synced state does not seat them again.
