---
name: authoritative-server
description: Build multiplayer Decentraland scenes with a headless Multiplayer Server, and debug deployed ones. Use when the user wants authoritative multiplayer, anti-cheat, server-side validation, persistent storage, or server messages, or asks to search/tail deployed server logs, investigate errors or restarts, or diagnose server CPU, memory or performance of a deployed Multiplayer Server. Do NOT use for basic CRDT multiplayer without a server (see multiplayer-sync).
---

# Multiplayer Server

A **headless server** runs the same codebase as the clients, controls game state, validates changes and prevents cheating. Decentraland hosts and deploys it automatically. It was previously called the **Authoritative Server**; the SDK branch is still named `auth-server`. For CRDT multiplayer without a server, use **multiplayer-sync**.

**Ask the user before adding it to a scene.** Say that it needs the `@dcl/sdk@auth-server` branch instead of the standard SDK.

**Not for smart wearables:** the Multiplayer Server doesn't work there. Use a third-party server: **smart-wearables** → Multiplayer.

**Read the reference that matches the task:**

| Task | File in `{baseDir}/references/` |
|---|---|
| Debug a **deployed** scene: server logs, errors, restarts, CPU, memory. Read it before running any command | `scene-insights.md` |
| Write the server: entry point, schemas, write guard, per-player entities, presence sweep, seats and vehicles | `server-patterns.md` |
| Save anything: player saves, transfers, idle progress, leaderboards, logs, the storage CLI and web UI | `storage.md` |
| Round trips with timeouts, payloads near 12 KB, large synced lists | `room-messages.md` |
| Ranked times or scores, shooters, hits on moving targets | `runs-and-hit-claims.md` |
| Rewards, third-party APIs, a second game backend | `external-apis.md` |
| Bosses, raids, waves, several parties at once | `encounters.md` |
| Heavy fetching, many messages, large in-memory state | `server-limits.md` |
| Preview without a server, clients that never sync, recurring server errors | `local-testing.md` |
| Code for value, proximity and admin validators, room readiness, heartbeat, `EnvVar` | `auth-server-examples.md` |

Before telling a user to run any `sdk-commands` subcommand, confirm the installed build has it with `node_modules/.bin/sdk-commands --help` (and `<command> --help`, reading stderr too): the `auth-server` and stable builds ship different command sets. If one is missing, explain the SDK update it needs; don't upgrade without asking.

## Setup

1. **Install the branch**, with the user's agreement: `npm install --save-exact @dcl/sdk@auth-server @dcl/js-runtime@auth-server`. The standard `@dcl/sdk` does NOT include the server APIs.
2. **Pin the exact version or the tag** (`"@dcl/sdk": "auth-server"`, `"@dcl/js-runtime": "auth-server"`), never a caret range. The `^7.x.y-<build>` range a plain install writes is satisfied by the next stable release, so a fresh `npm install` can silently drop the server APIs.
3. **Delete or rewrite the template's `upgrade-sdk` scripts**: they install `@latest`.
4. **Keep `"authoritativeMultiplayer": true`** at the **root** of `scene.json`. The auth-server sdk-commands adds it on every build and preview when absent. Without it the scene runs as serverless CRDT and `isServer()` never returns `true`.
5. **Optional: `logsPermissions`**, a root-level array of wallet addresses that may read the production server logs. World owners and some collaborators and LAND managers already have access; adding an address needs a redeploy and exposes the retained history (`{baseDir}/references/scene-insights.md` → *Access and Signing In*).

```json
{
  "authoritativeMultiplayer": true,
  "logsPermissions": ["0xYourWalletAddress"]
}
```

Both Genesis City and Worlds are supported, multi-scene Worlds included. `worldConfiguration.name` is needed only to deploy to a World.

**In the Creator Hub** it is the same install plus the flag; the Hub has no setting for it.
- Close the scene in the Hub, run the install in the scene folder yourself, then reopen it. No `npm` on PATH: use the Hub's bundled one (**creator-hub-mcp** → *Gotchas*).
- The Hub keeps both `scene.json` fields on open and save, and its preview starts the server for a scene that has the flag.
- Write `logsPermissions` (and the flag, if needed before a build) with `set_component` on entity `0`; `set_scene_settings` carries neither.

**Changing builds.** Before moving to any other build (a stable release or `next`), confirm that it ships the server APIs: `node_modules/@dcl/sdk/server/` exists after installing it. Check features with a stable version floor (`fontSrc` 7.31.0+ and the like) against the installed typings, not the version string: **sdk-scenes** → *A feature that needs a newer SDK*. To go back to the stable SDK, install `@dcl/sdk@latest @dcl/js-runtime@latest` and set the flag to `false`.

## Server/Client Branching

Branch with `isServer()` from `@dcl/sdk/network`. The server has no rendering and sees all players through `PlayerIdentityData`.

- **Branch inside `main()`, never at module scope.** `isServer()` starts `false` and turns `true` when an async host call answers, which cannot happen while modules are being evaluated. A module-scope `if (isServer()) { … }` never runs on the server, and `if (!isServer())` runs there too. `main()` runs on the first tick, when the answer is in.
- **One bundle runs on both sides.** Every module's top-level code also runs on the server, so create entities and systems and call `~system` APIs (such as `getRealm`) in init functions called from the right branch.
- **Import every module statically**, client and server ones included, and branch only the calls. The engine seals before the first tick, so a module first evaluated by a dynamic `import()` in `main()` throws `Engine is already sealed` if it defines a component, or is the first to load an SDK module that does: `@dcl/sdk/react-ecs` defines the UI components, so a lazily imported UI file can fail even when your code defines nothing.
- **Everything ships to every client**, `server/` files included, and a dynamic import does not change that. Keep secrets in `EnvVar` or Storage, never in a constant.
- **Shared library code** that asks the async `isServer()` of `~system/EngineApi` itself: resolve the role once at startup, have systems return early while it is unknown, keep client-only features off on the server, and treat a *failed* query as **client**, so a real client never loses functionality.

```
src/
├── index.ts              # Entry point: isServer() branching
├── client/setup.ts, ui.tsx   # Input, message senders, UI that reads synced state
├── server/server.ts, gameState.ts   # Systems, message handlers, state
└── shared/
    ├── schemas.ts        # Synced components + registerValidators()
    └── messages.ts       # registerMessages()
```

A larger scene can slice by feature: `feature/fooSync.ts` (components and its own `registerMessages`, no client-only imports), `fooServer.ts`, `foo.ts` (client). Working entry point and files: `{baseDir}/references/server-patterns.md` → *Complete Server Setup*.

## Synced Components with Validation

Define components at module scope in shared code. Protect them with `validateBeforeChange()`, **called from `main()`** or a function it calls, such as a `registerValidators()` that starts with `if (!isServer()) return`. A shared `fooSync.ts` that ends with a module-scope `if (isServer()) { Foo.validateBeforeChange(...) }` reads as correct but never installs the guard: every client can write the component and nothing logs. Validators do nothing on a client.

The callback receives `{ entity, currentValue, newValue, senderAddress, createdBy }`:
- `newValue`: read fields from `value.newValue.<field>`, NOT `value.<field>`. It is `null` when the component is being deleted, so test for that first. A validator that throws refuses the write, and the server sends that client no correction.
- `currentValue`: the value before the change, `undefined` if the component was not present.
- `senderAddress`: the client that sent this write. Never `AUTH_SERVER_PEER_ID`: the server's own writes skip validators. Compare addresses with `.toLowerCase()`.
- `createdBy`: the entity's **creator**, not the sender: the client whose write first made the server create the entity, or `AUTH_SERVER_PEER_ID` for a server-made one. A rule built on `createdBy === AUTH_SERVER_PEER_ID` alone lets any client write that entity; check `senderAddress` or the value too.

### Validation Patterns

- **Pattern 1: Server-only writes** (strictest): `Score.validateBeforeChange((v) => v.senderAddress === AUTH_SERVER_PEER_ID)`, with the constant from `@dcl/sdk/network/message-bus-sync`. False for every client write (same effect as `() => false`).
- **Pattern 2: Validate the value**: reject impossible values.
- **Pattern 3: Proximity** (anti-cheat): check that the player is near the object, via `PlayerIdentityData` + `Transform`. Server-read player positions are **scene-local** metres, the same frame as scene entities: compare with `Vector3.distance()`, with no base-parcel offset.
- **Pattern 4: Admin-only**: `getSceneAdmins()` from `@dcl/asset-packs/dist/admin-toolkit-ui/ModerationControl/api`. For a fixed allow-list, keep a lower-cased `ADMINS: string[]` in shared config and check `ADMINS.includes(context.from.toLowerCase())` inside the message handler, never a role the client reports. Clients may read the list to decide whether to *show* a button; only the server's check counts.

`isPreview()` from `@dcl/asset-packs/dist/admin-toolkit-ui/fetch-utils` (sync, no args, `boolean`) can relax checks in local development. Only these deep `dist/...` paths work: the package has no top-level re-export. Code for patterns 2 to 4: `{baseDir}/references/auth-server-examples.md`.

### Validator slots and defaults

- **Two slots per component**, built-ins such as `Transform` included: `X.validateBeforeChange(cb)` (global) and `X.validateBeforeChange(entity, cb)` (one entity). A write must pass both. A second call for the same slot **replaces** the first, so put all rules for a component in one global callback.
- **Default-allow, including entities a client invents.** A component with no validator accepts every client write. For an unknown network id the server creates the entity, applies the write and rebroadcasts it, so a modified client can place a `GltfContainer`, `AudioStream`, `VideoPlayer` or `TextShape` on every player's screen. Protecting your own entities one by one leaves this open: install the guard on every component, then allow specific writes (`{baseDir}/references/server-patterns.md` → *Deny-by-default write guard*).

### Syncing entities

- **Only the server calls `syncEntity()`**: `if (isServer()) syncEntity(entity, [Transform.componentId, GameState.componentId])`. All clients receive the entity. (In serverless **multiplayer-sync** scenes every client calls it.)
- `syncEntity` has no role check. A client that calls it has its writes applied and rebroadcast, late joiners included, so any client can write that entity unless a validator refuses. A client call with a fixed id throws `syncEntity failed because the id provided is already in use` once the server's entity with that id has arrived.
- A client-synced entity fits only state any visitor may change (a shared screen's play/pause). Sync an index into a list the scene holds rather than a URL, allow only that component on that id in the guard, and check its values there.

### Per-Player Synced Entities

For one server-made entity per player: **omit the sync id**, `syncEntity(entity, [Comp.componentId])`, and store the player's address in a component field that every reader matches on. An id derived from the address (`hash(address) % N`) collides between players and on reconnect. Reserve explicit ids for fixed singletons (game state, flag, leaderboard). Before writing this code read `{baseDir}/references/server-patterns.md` → *Per-Player Synced Entities*: cached handles go stale, and entity numbers below 512 must never be adopted.

## Messages

Declare messages with `registerMessages()` and `Schemas.Map(...)`; plain JS objects fail binary serialization. Load `shared/messages.ts` statically on both sides. Schema types are those of **multiplayer-sync** → *Schema Types*: the boolean is `Schemas.Boolean`, and `Date.now()` and other 13+ digit numbers need `Schemas.Int64`.

```typescript
room.send('playerJoin', { displayName: 'Alice' })                  // client → server
room.send('gameEvent', { eventType: 'START' })                     // server → everyone
room.send('gameEvent', { eventType: 'WIN' }, { to: [address] })    // server → one player
room.onMessage('playerJoin', (data, context) => { /* context.from: sender's wallet */ })
```

- **`to: []` sends to everyone**, the same as no `to`. When recipients are computed (a team, a party), skip the send if the list is empty, or a party whose last member just left sends its private messages to the whole scene.
- `send()` returns a `Promise<void>` that never rejects (errors are logged): write `void room.send(...)`. Awaiting it proves nothing about delivery.
- **Names are unique across the scene.** Features may each call `registerMessages({...})`; all calls merge into one registry and return the same room. A second registration of a name silently replaces the first schema, so prefix names per feature (`shopBuy`, `doorToggle`).
- **Echoes.** When the server rebroadcasts a player's action, include the originator's address so that client can skip what it already applied. Compare lower-cased with `getPlayer()?.userId` (**player-avatar**) or `myProfile.userId` from `@dcl/sdk/network`, which stays `undefined` until the explorer's user data arrives.
- **Register every server `onMessage` before the first `await` of startup**: a message whose type has no handler on arrival is dropped. `onMessage` returns an unsubscribe function.

**Room readiness: start reply timers on `onReady`, not on `send()`.**
- A `send()` before the room is ready is **queued** and goes out when it becomes ready, so a timeout started at `send()` fires on every ~15 s cold start. Bound the wait for readiness separately.
- `room.isReady()` tells whether sends go out now. `room.onReady((isReady) => …)` fires on each change, not for the current state, and returns an unsubscribe function; also check `isReady()` once.
- A client's room turns ready when the server's state reply arrives, the moment `isStateSyncronized()` (SDK typo) turns true, and not-ready when the scene room disconnects.
- Messages carry no request id and no error channel. Request/reply recipe: `{baseDir}/references/room-messages.md`.

**Size limits: keep each room message under 13 KB and each synced component value under 12 KB.**
- `room.send()` does not split payloads. A message over **13,269 bytes** is lost (the tick's others still go out), with `binary message not sent: N bytes, the limit is 13269 bytes (warned once per scene)` on the first drop only. Unity players silently drop any message over 13 KiB, received or sent.
- For synced components the SDK splits CRDT batches at 12 KB and drops any single component update over 12 KB, with a `Message too large (N bytes)` console error.
- Sizing a list from its schema, and splitting by UTF-8 bytes: `{baseDir}/references/room-messages.md`. Never forward an upstream response body (an HTML error page) to a client unchecked.

**`MessageBus` is client-only.** On the server its first `.on()` fails with `RemoteError: not implemented`. In a scene with `authoritativeMultiplayer` the mobile app sends `MessageBus` messages only to the server, where nothing receives them, so desktop players never see a phone player's effects. Send client-to-client effects through `room` and have the server rebroadcast them with the sender from `context.from`.

## Never trust the client

**Clients send intent, never results.** A message names an action (`claimPoint`, `harvest`), never a score, an amount won or new state. The server validates it (sender, phase, proximity, what remains) and is the only writer of game state.

**The sender is `context.from`, and only that.** Key every record, score, save and rate limit by the lower-cased `context.from`. A `playerId`, `userId` or `address` in the payload is something the client typed: keying by it, or falling back to it, lets any client write another player's data. When `context.from` is missing, refuse the message.

**Every `room.onMessage` handler is public.** Any client can send any registered message, whatever the UI shows, and a debug panel behind a key sequence is public too. Guard each dev or test handler (`devRollCycle`, `skipTutorial`) one of three ways:
- register it only when `isPreview()` is true;
- check the admin list of Pattern 4 at its top;
- check an `EnvVar` flag set only in the local `.env` (it reads `''` in production unless someone sets it there), together with the game phase the handler is meant for.

**Results the client computes.** A minigame won or a catch landed is a guaranteed win for a modified client: decide it on the server, or bound it (minimum plausible duration, per-wallet daily cap) and keep its reward cheap. A claim the server cannot decide ("a trap hit me") still gets every check it can make: `Number.isFinite` on each number, a per-wallet interval, the player's server-read position inside the region where it can happen, guest status from `PlayerIdentityData`, one reward per wallet. Hits in a shooter are this kind of claim: `{baseDir}/references/runs-and-hit-claims.md`.

**What other players see comes from the server's own state**: boards, labels, names by a seat, clocks.
- Cap the length of every string and the range of every number a client sends. Otherwise one player can show everyone a fake board or a megabyte string.
- **Display names**: read `AvatarBase.getOrNull(entity)?.name` on the entity whose `PlayerIdentityData.address` matches `context.from`, not a `join { name }` payload, which lets anyone appear as anyone. It is missing until the player's deployed profile is fetched, and for wallets with no deployed profile (guests). Until then use a neutral placeholder, or a client name capped in length and stripped of markup (**build-ui** → *Player-supplied text and texture preloading*), and refresh it when a server-read name arrives. Key board entries by address and store the name beside it.
- **Private state** (a locked room's contents, a hidden hand) must not be sent to clients that may not see it. Moving a player out of an area is not access control.

**Rate limits.**
- Give every message that costs the server work a per-sender cooldown, plus an in-flight set cleared in `finally` for slow calls, or a per-wallet queue when no request may be lost (`{baseDir}/references/server-patterns.md` → *One request at a time per wallet*). All of the server's third-party calls leave from one address, so one flooding client can get the whole scene rate-limited upstream.
- New wallets are free. For rewards per wallet, limit what counts per pair of players per day and decide whether guests can earn (signed `isGuest` is not reliable on the mobile client: **scene-runtime** → Your own backend).
- **Size the throttle for a reconnect burst.** A client that queued messages while the server was down sends them all in one frame, and a limit that drops silently loses the tail (progress steps, a finish). On the client, collapse "latest state" messages into one queued entry each and cap the queue. On the server, answer a throttled message with "retry", or exempt the few types that record progress.

## Server Reading Player Positions

Read positions with `engine.getEntitiesWith(PlayerIdentityData)` + `Transform.getOrNull(entity)`. **One address can have several `PlayerIdentityData` entities** (a reconnect can leave the old one behind): scan them all and use the one that has a `Transform`.

**A position the client reports is whatever the client typed.** The production server writes a player's `Transform` from that player's comms position updates, which every other player also sees; a position sent in a scene message costs nothing to fake. When the server has no `Transform` for a player, refuse the claim; never fall back to a reported position for anything that grants or decides (ammo, heals, pickups, a shot's origin). If a game shows a reported position at all, check it for plausibility (inside the play area, no faster than the avatar can move since the last accepted one, continuous with the last server-read position) and use it only for low-stakes display.

**The server's copy of a position runs behind the client.** A player who reports "I reached the exit" may not be there yet in the server's view, or may already have moved on.
- Stamp each message on arrival, keep about a second of recent positions per player, and accept if any position from shortly before arrival matches. If none does, re-check for a few seconds before rejecting (1 s of look-back and 3 s of grace have worked).
- Messages queued during a cold start arrive long after the moment they describe, so their position checks fail: decide what that costs (for example, keep the progress and drop only the leaderboard time).
- A claim about a **moving target** (a hit, a tag, a catch) needs the target's position history too: `{baseDir}/references/runs-and-hit-claims.md` → *Lag rewind for moving targets*.

**Time runs on the server.** Measure elapsed time between the arrivals of the start and stop messages. Accept the client's own timer only as a cross-check within a margin (such as 2 s + 3 %). Ranked runs: `{baseDir}/references/runs-and-hit-claims.md` → *Server-timed runs*; a solo score that depends on how the run was played can be checked by replaying its input tape on the server (*Replay-verified solo runs*, same file).

**Countdowns cross the wire as time remaining.** Send milliseconds left (`remainingMs`); the client sets a local deadline on arrival (`localNow + remainingMs`). A server epoch (`roundEndTimeMs`) compared with the client's `Date.now()` is wrong by that player's clock skew, often seconds on a phone. For many timers, keep one offset: each server message carries the server's `now`, the client stores `serverNow - localNow` (keep the sample with the least delay over a window) and reads `serverNow()` from it.

## Storage

`Storage` from `@dcl/sdk/server` persists JSON values across restarts and deploys. **Server-only.** Scene-wide: `Storage.set(key, value)`, `get(key)`, `delete(key)`. Per player: the same on `Storage.player`, with the address first. **Read `{baseDir}/references/storage.md` before writing any save, leaderboard or log.** The rules that lose data when broken:

- **`set` resolves `false` when the write failed**; it does not throw, so a retry in `.catch()` never runs. Check the boolean and retry.
- **`get` resolves `null` only when the key does not exist; a failed read throws.** Load or create: `get` first, create only on `null`, and never catch a failed read and write defaults. Assigning defaults on join wipes the player's save.
- **Keep live state in memory and save at checkpoints** (game over, player leaves, a periodic debounced save), never per event or tick: Storage, `fetch` and `signedFetch` share 5 request slots and everything else waits.
- **No append and no compare-and-set, and reads can be stale.** Never read-modify-write a key that an overlapping old and new deploy can both touch; run multi-key saves through one promise chain.
- **Key by the lower-cased address**, and never read a key named by the client without an allow-list.
- **Validate every transfer**: `Number.isInteger(amount) && amount > 0`, and the sender holds enough. `Schemas.Int` does not constrain the sign.
- **Offline progress** comes from saved server timestamps, not timers.

## Environment Variables

`EnvVar.get(key): Promise<string>` from `@dcl/sdk/server`. **Server-only.** It resolves `''` when the variable isn't set or the fetch fails, never `undefined`, so `|| 'fallback'` works for defaults. Locally use a `.env` file (add it to `.gitignore`). In production use `npx sdk-commands storage env set KEY --value VALUE`, or the **Environment** tab of [decentraland.org/storage](https://decentraland.org/storage) (for a World, also Creator Hub → **Manage** → three dots → **View Storage**).

- **The place for secrets** (private keys, claim codes, API keys): they never reach the client or the published code. When an API needs both the player's signature and a secret: `{baseDir}/references/external-apis.md` → *Client signs, server adds the secret*.
- **Fail closed on a missing secret.** Never write `(await EnvVar.get('SECRET')) || 'dev'` for a secret or a security switch: check for `''` and refuse the action, or a new environment silently turns the check off.
- **Write-only in the UI**: you can add, overwrite or delete a variable, but not read its value back.
- **Drop a cached credential when it is refused** (`401`/`403`), so a value corrected in the UI takes effect without a redeploy. The runtime has no `btoa`: a Basic-auth header needs `TextEncoder` and your own base64 function (**scene-runtime** → *Runtime globals*).
- Also suits **live-tunable parameters** (match duration, max players) changed without republishing.

## Server runtime gaps

- **No `crypto`.** A library that calls `crypto.getRandomValues` (wallet signing, uuid) throws on every call. A `Math.random` polyfill keeps it running but makes keys and nonces guessable: generate secrets outside the scene.
- **`Raycast`** works on the server against `MeshCollider` primitives and the `_collider` meshes of `GltfContainer` models. Hit tests against players use your own segment math.
- **`TriggerArea`** is evaluated by the server engine, but this was not tried in a deployed scene: until you have seen it fire there, use distance checks on player `Transform`s.
- **Redirects are not followed** by a server `fetch`, and memory (512 MiB of JS heap), requests and messages are capped: `{baseDir}/references/server-limits.md`.
- **Wrap every server system and every `async` `room.onMessage` handler in try/catch, in production too.** An exception that escapes a server system is thrown again on every tick, and the local server exits with code 1 within a fraction of a second. (The room catches and logs a synchronous handler's throw.) Log the stack, skip that tick or message, and decide what the game state falls back to, such as the lobby.

## A second backend beside the Multiplayer Server

When a scene also runs its own game server (an economy service, a third-party realtime framework), **a rule that needs facts from both is enforced by neither**. If one decides which zone is active and the other pays out per zone, the client is the only link and can name any zone. Put the fact on the backend that grants the reward, or have one call the other server to server. Progress recorded on one and proven on the other: `{baseDir}/references/external-apis.md` → *Self-healing resend across two backends*. Client wiring for a third-party realtime client: **multiplayer-sync** → `references/third-party-realtime-client.md`.

## Co-op encounters (bosses, raids, waves)

Server-decided attacks drawn in sync from a seed, hits accepted inside a server window, the encounter lifecycle, and several parties sharing one server and arena: `{baseDir}/references/encounters.md`.

## Performance Best Practices

Every component change sends the **entire** component: group fields that change together and split fast-changing data from slow. Never send messages every frame. For derivable state, broadcast every ~30 s and compute locally between.

## Server Lifecycle

The server is **only active while at least one player is in the scene**. It stays up roughly two minutes after the last one leaves, and the next visit cold-starts a fresh instance in **~15 seconds in production**. Local preview starts it instantly, so readiness bugs escape into production: test the "nobody has been here for a while" path against a real deploy.

- **`isStateSyncronized()` turning true proves the server is up**: only the server's own state reply sets it. While it is false, show "server waking up" rather than nothing; messages sent meanwhile are queued.
- It does not notice a server that dies later while the room stays connected. To detect that, add a heartbeat: `{baseDir}/references/auth-server-examples.md` → *Server Liveness Heartbeat*.
- Answer "is the server alive?" and "do I have this data yet?" with separate timers, or every cold start reads as an outage. Liveness comes from the heartbeat (or a ping/pong started on `onReady(true)` that tolerates one miss). Data gets its own short per-item deadline, after which a client may fetch it itself.

## Version Control of Deploys

Client and server move together (paired by hash), and players inside keep the old version until they rejoin. **Old and new servers share `Storage`**: after a redeploy with players inside, the old server runs beside the new one until those players leave (in a World, about a minute longer), and in Genesis City a server for a superseded deploy can even be started again. An old server that holds saves it read hours ago can overwrite newer ones. This is a platform limitation with no supported workaround yet.

## Testing & Debugging

- **Deployed scene**: `{baseDir}/references/scene-insights.md`. Investigating does not require adding a server. For client rendering or FPS problems use Explorer diagnostics instead.
- Prefix logs with `[SERVER]` and `[CLIENT]`.
- **Two local players**: pressing **Play** again does not add one; see **multiplayer-sync** → *Multiplayer Testing*.
- **Stale state**: delete `main.crdt` and `main1.crdt` and restart.
- **Timers**: `timers.setTimeout` / `timers.setInterval` from `@dcl/sdk/ecs`, or a `dt` accumulator in a system (**scene-runtime** → Timers).

### Running locally

`npm start` and Creator Hub **Play** both spawn the server next to the preview. **If clients never sync, check for a server before debugging scene code**: search the CLI output or the Creator Hub log for `Failed to start Multiplayer Server`, `Multiplayer Server is not running` or `Multiplayer Server exited`. Only one server may own a scene (`already served by another local server`), and the CLI never restarts one that exited: restart the preview. Two servers, crash loops, Hub behaviour, log locations and error strings: `{baseDir}/references/local-testing.md`.

## Example scenes

- [Leaderboard](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/90,-9-authoritative-server-leaderboard): the smallest end-to-end reference. `claimPoint` intents, proximity check, per-player totals in `Storage`, a synced server-only top-N board, a heartbeat kept separate from the board.
- [Gem Rush](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/92,-9-authoritative-server-gem-rush): a full competitive game. Positions kept in a guarded custom component rather than a synced `Transform`, components split by change rate, Storage writes only at round end, player stats loaded once per session.
- [Limits lab](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/93,-9-authoritative-server-limits-lab): stress-tests every server limit.
- [Scene Feedback](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/0,-1-scene-feedback): the reference for an append-only log in Storage. Installing and analyzing it: **scene-feedback**.
- Published games in the docs catalog (`{baseDir}/../sdk-scenes/references/example-scenes.md`), with commit-pinned highlights: **Goal Legends**, **Astro Crew**, **Sky Chaser**, **Flag Tag** (server-run matches, persistent leaderboards), **Fastlane Bowling** (server-simulated physics, batched updates), **Bloom Garden** (persistent shared state, clock offset), **Prime Drive** (leaderboard, record ghosts). The catalog's **guest book**, **leaderboard** and **player authentication** examples use an external HTTP service instead.
