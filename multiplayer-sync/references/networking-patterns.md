# Networking Patterns Reference

## Reconnection

- Reconnect with a delay that grows after each failure (`timers.setTimeout(connect, 1000 * attempts)`, `timers` from `@dcl/sdk/ecs`) and a maximum number of attempts; reset the count on `onopen`. The desktop socket can fail with `onerror` and no close event (**scene-runtime** → *WebSocket*).
- **Register the listeners again on each new connection:** `onmessage` / `onclose` (or a client library's room callbacks) go inside `connect()`.
- **Set a service's "initialized" flag only after setup succeeds**, and clear it on disconnect. Set before there is a connection, the service can never be initialized again, and its later calls register nothing without an error.
- **Heartbeat:** send a ping about every 30 seconds with `timers.setInterval` while `ws.readyState === WebSocket.OPEN`, and clear the interval otherwise.

## MessageBus Typed Payloads

```typescript
import { engine, Transform } from '@dcl/sdk/ecs'
import { Vector3 } from '@dcl/sdk/math'
import { MessageBus } from '@dcl/sdk/message-bus'

type SpawnMessage = {
	position: { x: number; y: number; z: number }
}

type ChatMessage = {
	// No sender field: anything in the payload is written by the sending client
	text: string
	timestamp: number
}

const SCENE_SIZE = 16 // metres per side: 16 per parcel
const MAX_HEIGHT = 20
const MAX_CHAT_LENGTH = 200

const inRange = (n: unknown, max: number) => typeof n === 'number' && n >= 0 && n <= max // NaN fails too

const bus = new MessageBus()

bus.on('spawn', (message: SpawnMessage) => {
	const p = message?.position
	// the payload is another client's input
	if (!inRange(p?.x, SCENE_SIZE) || !inRange(p?.y, MAX_HEIGHT) || !inRange(p?.z, SCENE_SIZE)) return
	const entity = engine.addEntity()
	Transform.create(entity, {
		position: Vector3.create(p.x, p.y, p.z),
	})
})

bus.on('chat', (msg: ChatMessage, sender: string) => {
	if (typeof msg?.text !== 'string' || msg.text.length > MAX_CHAT_LENGTH) return
	// Use the sender the callback receives, never an address inside the payload.
	// Your own emit() is delivered locally with sender 'self', not your address.
	console.log(`[${sender}]: ${msg.text}`)
})
```

Don't put a player's address in the payload and act on it (claiming a seat, releasing someone else's): a modified client can name anyone. Use the `sender` argument for display, and move anything that matters (seats, scores, ownership) to a server.

On receive, treat the payload as hostile input:

- **Shape and range.** Check each field's type; clamp numbers, cap string length, accept only listed enum values. An index into a local table is bounds-checked *before* anything is created, or the handler throws halfway and leaks what it already built.
- **Asset paths.** Accept only paths inside the scene's own folder (a prefix such as `assets/` and no `..`), never a URL: a remote client must not point yours at arbitrary content.
- **Volume.** Rate-limit per `sender`, force an expiry on anything shown on screen, and cap any list a message can grow (a queue, a set of names).
- **Lifetime.** Remove what a player's messages created when that player leaves (`SKILL.md` → *Player Enter/Leave Events*); a "release" message alone is never guaranteed to arrive.
- **Errors.** `on()` runs your handler inside `try { … } catch (_) {}`, so an exception in it disappears without a log line. Wrap the body in your own `try/catch` that logs.

## Binary messages

`sendBinary` sends raw `Uint8Array` data on the transport `syncEntity` uses internally, with no JSON step on either end. Use it for many messages per second (continuous movement streams), large payloads, or data that is already binary; keep `MessageBus` for low-frequency events.

```typescript
import { sendBinary } from '~system/CommunicationsController'
import { executeTask } from '@dcl/sdk/ecs'

// Send a binary message to all peers (or a specific subset via peerData)
executeTask(async () => {
	const payload = new Uint8Array([1, 2, 3, 4]) // your encoded data
	const response = await sendBinary({
		data: [payload],
		peerData: undefined, // optional: target specific peers
	})
	// response.data is a Uint8Array[] of messages received from other peers
	for (const incoming of response.data) {
		handleBinaryMessage(incoming)
	}
})
```

There is no on/emit/topic layer: one call sends your pending messages and returns the incoming ones, so drive it from a system on each tick. Encode and decode the payloads yourself (`DataView`, `TextEncoder` / `TextDecoder`, or protobuf); on desktop the text codec needs a polyfill (**scene-runtime** → *Runtime globals*).

## syncEntity identity: stable IDs vs auto IDs

- `syncEntity(entity, componentIds)`: **auto ID.** Network identity = the creating peer's `profile.networkId` + that peer's **local engine entity number**. The engine RECYCLES local entity numbers after `removeEntity`, so this identity is per-peer and reused over time.
- `syncEntity(entity, componentIds, MY_ENUM_ID)`: **stable ID.** Pins `networkId = 0`, `entityId = MY_ENUM_ID`, identical across all clients.

**Failure mode (auto ID + short-lived singleton).** A singleton destroyed and recreated repeatedly (e.g. once per round) with an auto ID is fragile over real comms: latency, reordering, server cold-starts. A remote client can fail to reconcile the entity and never see it for its entire lifetime; no later resync re-creates it. Long-lived runtime entities tolerate this because they reconcile eventually; dynamic many-instance ones can still be fragile if short-lived and frequently recreated. Symptoms:

- The entity's component data never appears on remote clients (anything reading it, UI or visuals, shows defaults).
- A separately created **persistent** synced entity in the same scene syncs fine.
- It never reproduces in local preview, which uses a single in-process transport with no loss.

**Fix:** a stable ID from a central reserved `enum`, on an entity created once and never removed.

**A fixed ID cannot be reused after `removeEntity`.** `engine.removeEntity` deletes every component except the internal `NetworkEntity`, and nothing clears that on the peer that removed the entity. While it exists, `syncEntity` with the same explicit ID THROWS `syncEntity failed because the id provided is already in use`, however many ticks have passed. For a fixed-ID singleton that comes and goes (a round timer, a build ghost, a flag), reset its components and mark it inactive (an empty owner field, parked out of view):

```typescript
enum SyncId {
	GAME_STATE = 1,
	SHARED_CURSOR = 2,
}

// Create once; "remove" = reset + mark inactive, "respawn" = reactivate.
// `defaults`: the initial values of your own GameState component; `active` is a field of its schema.
let gameState: Entity

// call from main()
export function setupGameState() {
	gameState = engine.addEntity()
	GameState.create(gameState, defaults)
	syncEntity(gameState, [GameState.componentId], SyncId.GAME_STATE)
}

function endRound() {
	GameState.createOrReplace(gameState, { ...defaults, active: false })
}
function startRound() {
	GameState.getMutable(gameState).active = true
}
```

## Client-side prediction

With `syncEntity`, a client's own write shows locally at once and sync propagates it. When a client instead changes a synced entity through client→server messages, waiting for the round trip feels laggy or blind (and shows nothing if the entity isn't reconciling). Use **optimistic local prediction + authoritative reconcile**:

- The entity's OWN controlling client renders from a LOCAL prediction that mirrors the server's mutation logic exactly (seeded from the same defaults), applied immediately on input.
- All other clients render purely from the synced entity.

**Every refusal must undo the prediction.** When a server request applied locally first (an item bought, a pickup hidden, tokens spent) comes back refused, or never comes back, re-fetch the authoritative state instead of patching the local copy; otherwise the player keeps a purchase that never happened until some later success.

- Send only the intent (`{ itemId, quantity }`, never the price the UI computed).
- Route every request of a kind through one function that keeps a pending set keyed by target id, so spam clicks during the round trip send one request.
- Clear a pending mark when fresh state confirms it, or after a timeout, not wholesale on any reply: a refetch for another target can land first.
