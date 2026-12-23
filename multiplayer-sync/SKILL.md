---
name: multiplayer-sync
description: "Serverless (peer-to-peer) multiplayer in Decentraland with CRDT syncEntity and MessageBus. Use when the user wants synced entities, shared world state, broadcast events, player-to-player communication without a server, to decide whether a game or activity is shared or runs per visitor, to connect a third-party realtime server or client library (Colyseus and similar), or to test a scene with two local players. For server-authoritative state, anti-cheat or persistence see authoritative-server."
---

# Multiplayer Synchronization in Decentraland

> **Smart wearables:** none of this works there — no `syncEntity`, no `MessageBus`. Only the wearer's avatar position and emotes reach other players; anything else needs a third-party server. See **smart-wearables** → Multiplayer.

## Shared or per-visitor? Decide first

Every scene is a shared space: other visitors are there, and they watch each other play. Before writing the core state of a game or activity (the round, the puzzle, an NPC's behaviour, a race), decide which it is and record it in the design:

1. **Per-visitor instance.** Each client runs its own copy and syncs nothing. Say so in `display.description` and on screen ("solo run: other visitors play their own"), because others otherwise see a player react to things they can't see. Optionally hide other avatars inside the play area (`AvatarModifierArea` with `AMT_HIDE_AVATARS` and the local player's own address in `excludeIds`, so each visitor still sees themself: **player-avatar** → Avatar Modifier Areas) or give each visitor their own spot. A social space never runs its shared content this way.
2. **Shared.** Shared game state lives on an authoritative server, which validates every input: **authoritative-server**. Serverless `syncEntity` (below) suits shared props where a conflicting write is harmless (a door, a light, a decoration).

A shared NPC that routes around obstacles needs one owner that moves it: **npc-navigation** → `references/movement-and-recovery.md` → *Choose who moves shared NPCs* (server-run recipe: [Move an NPC on the Multiplayer Server](https://github.com/decentraland/sdk7-test-scenes/blob/main/scenes/95,-11-ground-navigation/docs/authoritative-navigation.md)).

For a shared game:

- **Don't build host election over `MessageBus`.** Host election, clock offsets from `Date.now()` and "trust whoever is host" break under loss, late joiners and two clients that both think they are host. Put the state on the server.
- **A shared mode ships only after it has run with two clients**, joining and leaving mid-round (*Multiplayer Testing* below). A network layer never run with two real clients, or shipped switched off behind a flag, is a per-visitor scene that doesn't say so.

## Sync Strategy Decision Tree

First: can every client work it out without a message, from something they already share? Then sync nothing.

- **From the clock.** Every scene has `Date.now()`: ambient loops and scheduled events take their phase from `Date.now() % periodMs`, and a shuffle every client agrees on takes its seed from `Math.floor(Date.now() / intervalMs)`. Late joiners are right automatically. Device clocks differ by seconds, so keep this to cosmetic state, and lock a choice once it is on screen rather than re-picking it at the next block boundary.
- **From what the platform already replicates.** An emote playing on any avatar, remote ones included, is in `AvatarEmoteCommand` on that avatar's entity (**player-avatar**).

Otherwise pick per need, and combine freely:

| Need | Use | Persistence |
|---|---|---|
| Every player sees the same state, late joiners included (doors, switches, elevators) | `syncEntity` | While at least one player stays in the scene; it resets once the scene is empty |
| Fire-and-forget event for players present now (sound effects, particle triggers, chat) | `MessageBus` | None: late joiners miss past messages |
| State that outlives the last player, or must be validated (scores, rewards, inventory) | The Multiplayer Server (**authoritative-server**), or `signedFetch` to a backend you already run | On the server |
| Read or write an external service (weather, prices) | `fetch`; `signedFetch` when it must know which player is asking | On that service |
| Continuous two-way traffic with your own realtime server | `WebSocket` | Connection only |

`syncEntity` resolves conflicts by CRDT last-write-wins: if two players change the same component at once, the last write stays.

> **`syncEntity` and `MessageBus` are not entirely reliable.** If it matters that all players see the same state change, or you need validation or anti-cheat, use **authoritative-server**. A complete competitive game (server-side proximity validation, checkpoint-only Storage, components split by change rate): Gem Rush, [`92,-9-authoritative-server-gem-rush`](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/92,-9-authoritative-server-gem-rush).

## syncEntity Essentials

`syncEntity(entity, componentIds[], syncId?)`, from `@dcl/sdk/network`. Call it from `main()` or later, never at module load.

`componentIds` governs updates, not creation: the first write of every component on a synced entity reaches peers whatever the list says, and a late joiner receives the entity's whole component state. List every component that changes after creation; a mesh or material set once needs no entry, and a second write to an unlisted component stays local.

### Enum Sync IDs (Predefined Entities)

Every predefined synced entity MUST have a unique numeric ID. Use an enum to avoid collisions:

```typescript
import { engine, Transform, MeshRenderer } from '@dcl/sdk/ecs'
import { syncEntity } from '@dcl/sdk/network'
import { Vector3 } from '@dcl/sdk/math'

enum SyncIds {
	DOOR = 1,
	ELEVATOR = 2,
	SCOREBOARD = 3,
}

// call from main()
export function setupDoor() {
	const door = engine.addEntity()
	Transform.create(door, { position: Vector3.create(8, 1, 8) })
	MeshRenderer.setBox(door)
	syncEntity(door, [Transform.componentId, MeshRenderer.componentId], SyncIds.DOOR)
}
```

- **Lifetime:** predefined entities (with a sync ID) persist after the creating player leaves. Player-created entities (no sync ID) are removed when that player disconnects.
- **Give every singleton, and any small fixed set of well-known entities, a stable sync ID.** With an auto ID, a singleton that is destroyed and recreated can stay invisible on remote clients even though it works in local preview.
- **Create a fixed-ID entity once and reuse it** (reset its components, mark it inactive) instead of removing it: recreating it with the same ID throws `id provided is already in use`.

Failure signature and the reuse pattern, for an entity that comes and goes or never appears on remote clients: `{baseDir}/references/networking-patterns.md` → *syncEntity identity*.

### Auto-Generated IDs (Player-Spawned Entities)

Omit `syncId` only for genuinely dynamic, many-instance, create-and-forget entities that players spawn at runtime (a projectile): `syncEntity(projectile, [Transform.componentId])`.

## Custom Synced Components

```typescript
import { engine, Entity, Schemas } from '@dcl/sdk/ecs'
import { syncEntity } from '@dcl/sdk/network'

const ScoreBoard = engine.defineComponent('scoreBoard', {
	score: Schemas.Int,
	playerName: Schemas.String,
	lastUpdated: Schemas.Int64,
})

let board: Entity

// call from main()
export function setupScoreBoard() {
	board = engine.addEntity()
	ScoreBoard.create(board, { score: 0, playerName: '', lastUpdated: 0 })
	syncEntity(board, [ScoreBoard.componentId], SyncIds.SCOREBOARD) // a singleton: stable ID
}

function addScore(points: number) {
	const data = ScoreBoard.getMutable(board)
	data.score += points
	data.lastUpdated = Date.now()
}
```

**Custom schemas must be deterministic:** the same component name must map to the same schema across all clients.

### Schema Types

- **Timestamps and other large numbers go in `Schemas.Int64`.** `Schemas.Number` and `Schemas.Float` are 32-bit floats: a `Date.now()` value comes back rounded to the nearest 131,072 ms (up to ±65 s off). `Schemas.Int` is 32-bit and overflows. `Schemas.Int64` is exact but serializes through `BigInt`, so round first: a fractional value throws.
- **Detect changes with a counter the writer increments** (`version: Schemas.Int`), not a timestamp: in a `Schemas.Number` holding `Date.now()`, two updates up to about two minutes apart can round to the same value, and `if (state.updatedAt === shown) return` silently drops the second.
- The boolean is `Schemas.Boolean` (there is no `Schemas.Bool`). `Schemas.Map` is a struct with named fields, not a key→value map. Enum types need a default.

Every type, with enum / `OneOf` / `Optional` examples and how falsy or unset values behave per SDK version: `{baseDir}/references/schemas.md`. Read it before using any of those three, or on `@dcl/sdk` older than 7.28.0.

## Player-Specific Data

`engine.getEntitiesWith(PlayerIdentityData)` iterates the players present; each entry has `address` and `isGuest`.

Another player's `Transform` is in the same scene-relative frame as the local player's, which is what distance checks, proximity leaderboards and follow cameras rely on. The safety-critical rule: **player-avatar** → *Remote players' positions are scene-relative*.

## Parent-Child Sync Relationships

For synced entities, set parents with `parentEntity()` instead of `Transform.parent`:

```typescript
import { syncEntity, parentEntity, getParent, getChildren, removeParent } from '@dcl/sdk/network'

// inside main() or a function it calls
const parent = engine.addEntity()
const child = engine.addEntity()
syncEntity(parent, [Transform.componentId], 1)
syncEntity(child, [Transform.componentId], 2)

parentEntity(child, parent) // NOT Transform.parent

const parentRef = getParent(child)
const childrenArray = Array.from(getChildren(parent))
removeParent(child)
```

## Connection State

```typescript
import { isStateSyncronized } from '@dcl/sdk/network' // the SDK's spelling, not "Synchronized"

engine.addSystem(() => {
	if (!isStateSyncronized()) return // wait for sync
	// safe to read/write synced state
})
```

**The first synced state a late joiner reads is history, not news.** A spin result, a winner or a round counter that arrives with the initial sync describes something that already happened. Snap the scene to it with no animation, sound or "YOU WON", and play an effect only when the value changes after that first read (keep a counter or nonce in the synced component and compare against the value seen at sync).

## MessageBus

Messages between players, for transient effects only. The SDK marks `MessageBus` `@deprecated` and the docs say it may be removed in a future version; it still works.

```typescript
import { MessageBus } from '@dcl/sdk/message-bus'

const bus = new MessageBus()

bus.on('hit', (data: { damage: number }, sender: string) => {
	console.log('Took damage:', data.damage, 'from', sender)
})

bus.emit('hit', { damage: 10 })
```

- **Every received payload is written by another client**, and `on()` swallows any exception your handler throws, without a log line. Validate each payload, take identity from the callback's `sender` argument, and wrap the handler body in your own `try/catch` that logs. Read `{baseDir}/references/networking-patterns.md` → *MessageBus Typed Payloads* before writing a handler.
- **Authoritative-server scenes:** call `.on()` only inside the client branch (`if (!isServer())`, from `main()`); the comms subscription it starts fails on the server. Use `registerMessages` instead (**authoritative-server** → Messages). With `authoritativeMultiplayer`, the mobile app sends every MessageBus message to the auth server only, so relay effects through the server: **authoritative-server** → *MessageBus is client-only*.
- **Many messages per second, large payloads, or data that is already binary:** `sendBinary` skips the JSON encoding: `{baseDir}/references/networking-patterns.md` → *Binary messages*.

## REST API and Signed Fetch

Calls run inside `executeTask`. A plain `fetch` proves nothing about who sent it: fine for public data, never for scores or rewards. `signedFetch` proves the player's wallet identity. Code and body rules: **scene-runtime** → *HTTP*.

**A score your backend ranks must not come from the request body.** Anyone can send your endpoint any body, with any `address` or `score` in it. The server takes the player's identity from the verified `signedFetch` headers (the signer of the `x-identity-auth-chain-*` chain), never from the body or a query string, and times or recomputes the result itself: the client reports what happened (run started, run finished), never the time or score. Checks the server needs besides the signature: **scene-runtime** → *Your own backend*. With a Multiplayer Server, the same recipe without HTTP: **authoritative-server** → `references/runs-and-hit-claims.md` → *Server-timed runs*.

## WebSocket Connections

The scene's `WebSocket` differs from a browser's: **scene-runtime** → *WebSocket*. Reconnect and heartbeat gotchas: `{baseDir}/references/networking-patterns.md` → *Reconnection*.

A browser-oriented realtime client library (a Colyseus or similar SDK) runs in the scene only after you supply the browser globals it expects and do its matchmaking with `signedFetch`. Read `{baseDir}/references/third-party-realtime-client.md` before adding one: wiring, identity, remote visuals driven by state changes, and reconnection.

## Player Enter/Leave Events

```typescript
import { onEnterScene, onLeaveScene } from '@dcl/sdk/src/players'

onEnterScene((player) => console.log('Player entered:', player.userId))
onLeaveScene((userId) => console.log('Player left:', userId))
```

- **Both fire repeatedly, for the local player too.** The local player is tracked by position against the scene's parcels (SDK 7.34.0+), so they fire each time they step on or off the parcels; remote players are tracked by their `PlayerIdentityData` / `AvatarBase` components. That makes them usable for zone logic at the scene boundary (start a round on entry, pause it on exit).
- **Gap:** a teleport away from a nearby scene may never fire `onLeaveScene`.
- An `@dcl/sdk@auth-server` build older than 7.34 fires `onEnterScene` once for the local player and never `onLeaveScene`; check the installed version before relying on this.
- Timing details: **player-avatar** → `references/avatar-apis.md` → Scene Entry/Exit.
- `@dcl/sdk/observables` (`onEnterSceneObservable`, `onPlayerConnectedObservable`, `onPlayerClickedObservable`, `onRealmChangedObservable`, `onPlayerExpressionObservable`, `onProfileChanged` and the matching leave/disconnect ones) is all `[DEPRECATED]` SDK6 carry-over. The enter/leave and connected/disconnected ones are fed by the helper above, so they too fire on every walk in and out, not once per session. Use the helper.

## Per-player visuals are NOT automatically shared

Some components that *look* multiplayer are evaluated or stored **per client**, so each player can see something different:

- **`Billboard`** (camera-facing) is recomputed in each client, so every player sees it facing their own camera; it needs no `syncEntity`. A `Billboard` with a `targetEntity` faces that entity instead, so all players see it oriented the same way: use it when the orientation must agree (e.g. a sign pointing at a shared object). Details: **advanced-rendering** → *Billboard (Face the Camera)*.
- **`AvatarNametag`** (the rank/role plate above an avatar, `@dcl/sdk` 7.28.0+) is client-local: writing it on a remote player's entity changes only what the writing client sees, and `syncEntity` cannot relay it (player entities are engine-owned). If every player should see the same plate on everyone, each client must compute and write the whole set itself. The mobile app never draws it on other players (local player and `AvatarShape` NPCs only, app 1.16.5+), so never make it the only carrier of information a player needs (**player-avatar** → *Custom Nametag Plates* → Gotchas).
- **`AvatarShape` on a player entity** (scene wearables: a costume or uniform on a real player) shows only on the client that writes it, and nothing relays it. For everyone to see it, every client writes it on every player from synced state: each client syncs its own choice on an entity of its own (this skill), or an authoritative server validates the choices; both in **player-avatar** → `references/scene-wearables.md` → *Everyone sees it*.
- **Engine-reserved entities never take a peer's write.** The SDK accepts messages for the root, player, camera and avatar entities only from the renderer (`@dcl/sdk` 7.36.0+), so a component another peer writes on `engine.PlayerEntity`, `engine.CameraEntity` or a player's entity is dropped on arrival. Sync on entities the scene creates.
- **Most Creator Hub button, sign, effect and invisible-blocker Smart Items** change only for the player who triggered them; doors, chests, levers, seats, platforms and video screens sync. The list, and how to share one (the **Multiplayer** component, or `syncEntity`): **script-components** → `references/smart-items.md` → *Which items sync*.

Two ways to make a client-local visual agree across clients:

1. **Derive it** from data every client already has. E.g. sort all `PlayerIdentityData` addresses and index a fixed roster — same address list, same result on every client, independent of join order. No messages, no drift. This is the pattern in `scenes/4,24-avatar-nametag`; the full roster code (diff check, throttled re-scan) is in **player-avatar** `references/avatar-nametag.md`.
2. **Replicate the *input*, not the visual.** Sync the assignment (a synced component or a `MessageBus` message), then have every client apply it locally to the player entity it resolves for that user id.

In both cases: resolve the target `Entity` from the user id on **every** write. Player entity ids are recycled across disconnects, so a cached `Entity` can land the write on a different player.

**To hang a marker over a remote player, use `AvatarAttach` with their address — never `Transform.parent`.** The engine writes a remote player's `Transform` only for the scene to read; an entity parented to it falls back to the scene root and sits at the origin. `AvatarAttach.create(anchor, { avatarId: address, anchorPointId: AvatarAnchorPointType.AAPT_NAME_TAG })` from `PlayerIdentityData.address` follows the avatar, and a `Billboard` label parented to that anchor rides along. Worked example and the entity-reuse rebuild loop: **player-avatar** → `references/avatar-apis.md` → *Voice activity*.

## Multiplayer Testing

Every client connected to the local preview realm counts as a separate player — but **the desktop Explorer only allows one instance at a time**. Pressing **Play** a second time in the Creator Hub re-focuses the window that is already open; it does not add a second player. Two ways to get a second local client:

- **Second desktop instance**: in Creator Hub open **Play Options** (the dropdown arrow on the **Play** button), hover the **Desktop Client** row to open its flyout, and tick **Multi-Instance Preview** (requires `@dcl/sdk` >= 7.20.4); or run `npx sdk-commands start --multi-instance`. Then press **Play** / run the command again. Multi-instance needs each window to authenticate as a *different* account, so it disables Skip Auth Screen — expect an auth screen per instance and sign in with a different wallet in each, otherwise both windows are the same player. The `start` command's `-n` flag is not a substitute: its `open-deeplink-in-new-instance` deep-link parameter makes the Explorer show an unsafe-parameters dialog, and no second instance starts.
- **Desktop + browser**: leave the desktop client open and add the Bevy web client as player 2 — **Play Options** → select the **Web (Bevy)** client row, or `npx sdk-commands start --web` (alias `--bevy-web`), which opens `https://decentraland.org/bevy-web/?preview=true&realm=<local realm origin>` (`.zone` under `--dclenv zone`). Browser tabs have no instance limit.

The `decentraland://` deep link Preview fires (`realm=…&position=…&dclenv=…&local-scene=true`) is subject to the same single-instance rule unless it carries `multi-instance=true`; let the CLI or Creator Hub build it rather than typing it by hand.

### Offline Mode

For Decentraland Worlds that do not need multiplayer, in `scene.json`:

```json
{
	"worldConfiguration": {
		"fixedAdapter": "offline:offline"
	}
}
```

## Troubleshooting

- **`Profile not initialized. Call syncEntity inside main()`**: `syncEntity` ran at module top level. Move every `syncEntity` call, and the entity creation it depends on, into a function called from `main()`.
- **State not syncing**: the changed component is missing from the `syncEntity` list, or the entity was never passed to `syncEntity`.
- **`id provided is already in use`**: two entities share a sync ID, or a fixed-ID entity was removed and recreated (*Enum Sync IDs*).
- **Wrong state on join**: it was read before sync completed. Guard with `isStateSyncronized()`.
- **Local preview exits with `TypeError: message.recipients is not iterable` (`WsPeerUpdate.encode`)** once clients exchange updates, and restarts in a loop: `@dcl/sdk-commands` older than 7.35.1 (auth-server builds included) relays through `@dcl/mini-comms`, and the lockfile holds a `@dcl/protocol` build whose encoder throws on those updates. Run `npm update @dcl/protocol` in the scene (stays within its version ranges), or update `@dcl/sdk` to 7.35.1+. The Creator Hub runs that update itself when it opens or installs the scene.

## Example scenes

- **Serverless** (the pattern here): [`88,-13-avatar-masks`](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/88,-13-avatar-masks). An `enum SyncId` gives two singletons stable IDs, and `parentEntity` / `removeParent` hand a shared crate between players; any client may mutate it.
- **Server-authoritative**, for contrast: [`90,-9-authoritative-server-leaderboard`](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/90,-9-authoritative-server-leaderboard). Only the server calls `syncEntity`, and `validateBeforeChange` locks the synced components so clients can only read them and send messages.
- Published games in the docs example catalog (`{baseDir}/../sdk-scenes/references/example-scenes.md`) that sync without a server: **Clean The Club** (one shared component poll feeding several systems; other players' carried props via `AvatarAttach`), **Kick Off** (kick message plus immediate local ball motion), **Alien Scrapyard** (round-state cinematic cameras). Player queues and scoreboards for multiplayer mini games: `@dcl-sdk/mini-games` (catalog id `mini-games-library`).
