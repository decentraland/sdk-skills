# Multiplayer Server Code Examples

Entry point, shared schemas and messages, and server logic: `{baseDir}/references/server-patterns.md` → *Complete Server Setup*. Storage code: `{baseDir}/references/storage.md`.

## Validation Patterns

Numbered as in `{baseDir}/SKILL.md` → *Validation Patterns*. Run every snippet from `main()` or a function it calls, never at module scope, where `isServer()` is still `false`.

### Pattern 2: Validate the value itself

```typescript
import { Transform } from '@dcl/sdk/ecs'
import { isServer } from '@dcl/sdk/network'

if (isServer()) {
  Transform.validateBeforeChange(entity, (value) => {
    // value: { entity, currentValue, newValue, senderAddress, createdBy }
    // newValue is null when the component is being deleted
    return !!value.newValue && value.newValue.position.y > 0
  })
}
```

### Pattern 3: Proximity validation (anti-cheat)

```typescript
import { engine, PlayerIdentityData, Transform } from '@dcl/sdk/ecs'
import { Vector3 } from '@dcl/sdk/math'
import { isServer } from '@dcl/sdk/network'

if (isServer()) {
  Transform.validateBeforeChange(pickableEntity, (value) => {
    for (const [playerEntity, identity] of engine.getEntitiesWith(PlayerIdentityData)) {
      if (identity.address.toLowerCase() !== value.senderAddress.toLowerCase()) continue
      const playerTransform = Transform.getOrNull(playerEntity)
      const objectTransform = Transform.getOrNull(pickableEntity)
      if (!playerTransform || !objectTransform) return false
      return (
        Vector3.distance(playerTransform.position, objectTransform.position) <= 5
      )
    }
    return false
  })
}
```

### Pattern 4: Admin-only writes

```typescript
import { isServer } from '@dcl/sdk/network'
// isPreview and getSceneAdmins are NOT exported from @dcl/sdk. The only working
// import paths are the deep dist paths below (the asset-packs package has no
// exports field and no top-level re-export).
import { isPreview } from '@dcl/asset-packs/dist/admin-toolkit-ui/fetch-utils'
import { getSceneAdmins } from '@dcl/asset-packs/dist/admin-toolkit-ui/ModerationControl/api'

if (isServer()) {
  let adminAddresses = new Set<string>()

  async function updateAdminAddresses() {
    if (isPreview()) return
    // Go-style tuple: [error, response]. Response shape:
    //   { id: string; name: string; admin: string; active: string; canBeRemoved: boolean }[]
    const [error, response] = await getSceneAdmins()
    if (error) {
      adminAddresses = new Set()
      return
    }
    adminAddresses = new Set((response ?? []).map((a) => a.admin.toLowerCase()))
  }
  // Register the validator before awaiting the list: until it exists, any client can write the component.
  VideoPlayer.validateBeforeChange(videoEntity, (value) => {
    if (isPreview()) return true
    return adminAddresses.has(value.senderAddress.toLowerCase())
  })
  await updateAdminAddresses()
}
```

`isPreview()` reads a cached realm fetch: call it after the SDK has started (inside `main()`/`initServer()`), not at module top level.

## Wait for the Room

A one-off message can be sent right away, since it is queued until the room is ready. Gate whatever needs the server's answer, such as a timeout or a "connecting" state, on readiness:

```typescript
let started = false
function onRoomReady() {
  if (started) return
  started = true
  room.send('playerJoin', { displayName: 'Player' })
  // start reply timeouts here, not before
}
room.onReady((ready) => { if (ready) onRoomReady() }) // returns an unsubscribe function
if (room.isReady()) onRoomReady() // onReady does not fire for the current state
```

## Server Liveness Heartbeat

Use it only to notice a server that dies while the room stays connected; `isStateSyncronized()` already proves that it booted. The server pulses a value into a synced component. The client tracks the **time *it* observed the value change**, not the value, which sidesteps clock skew, and treats the server as dead after ~3× the interval.

```typescript
// shared/schemas.ts — add a heartbeat field to a state component
export const MatchState = engine.defineComponent('myscene::MatchState', {
  // ...other fields...
  serverHeartbeatAt: Schemas.Int64  // Int64 — Date.now() is 13 digits
})
```

```typescript
// server/matchLoop.ts — pulse the heartbeat from a system
import { isServer } from '@dcl/sdk/network'

const HEARTBEAT_MS = 2000
let lastHeartbeatAt = 0
let stateEntity: Entity | null = null

export function initMatchState(): void {
  stateEntity = engine.addEntity()
  // Publish a heartbeat immediately so the first client doesn't wait an interval.
  MatchState.create(stateEntity, { /* ...fields..., */ serverHeartbeatAt: Date.now() })
  syncEntity(stateEntity, [MatchState.componentId])
}

export function matchLoopSystem(): void {
  if (!isServer() || stateEntity === null) return
  const now = Date.now()
  if (now - lastHeartbeatAt < HEARTBEAT_MS) return
  lastHeartbeatAt = now
  MatchState.getMutable(stateEntity).serverHeartbeatAt = now
}
```

```typescript
// client/serverReadiness.ts — probe liveness from the client
import { engine } from '@dcl/sdk/ecs'
import { isStateSyncronized } from '@dcl/sdk/network'
import { MatchState } from '../shared/schemas'

const HEARTBEAT_FRESHNESS_MS = 6000  // ~3× the server interval

let lastSeenValue = 0
let lastSeenAtClient = 0

export function isServerAlive(): boolean {
  if (!isStateSyncronized()) return false
  for (const [, data] of engine.getEntitiesWith(MatchState)) {
    if (data.serverHeartbeatAt !== lastSeenValue) {
      lastSeenValue = data.serverHeartbeatAt
      lastSeenAtClient = Date.now()
    }
    break
  }
  if (lastSeenAtClient === 0) return false  // never observed a tick yet
  return Date.now() - lastSeenAtClient < HEARTBEAT_FRESHNESS_MS
}
```

## Environment Variables

Behaviour, secrets and failing closed: `{baseDir}/SKILL.md` → *Environment Variables*.

```typescript
import { EnvVar } from '@dcl/sdk/server'
const maxPlayers = parseInt((await EnvVar.get('MAX_PLAYERS')) || '4')
const debugMode = (await EnvVar.get('DEBUG')) === 'true'
```

Locally, one `KEY=value` per line in `.env`. In production:

```bash
npx sdk-commands storage env set MAX_PLAYERS --value 8
npx sdk-commands storage env delete OLD_VAR
npx sdk-commands storage env clear --confirm

# Target specific environment
npx sdk-commands storage env set MY_KEY --value my_value --target https://storage.decentraland.zone
```
