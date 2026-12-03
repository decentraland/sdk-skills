---
name: authoritative-server
description: "Build multiplayer Decentraland scenes with a headless Multiplayer Server, and debug deployed ones. Use when the user wants authoritative multiplayer, anti-cheat, server-side validation, persistent storage, server messages, or to pay players Decentraland Credits from the scene, or asks to search/tail deployed server logs, investigate errors or restarts, or diagnose server CPU, memory or performance of a deployed Multiplayer Server. Do NOT use for basic CRDT multiplayer without a server (see multiplayer-sync)."
---

# Multiplayer Server

For debugging an **already deployed authoritative scene**, read `{baseDir}/references/scene-insights.md` first and use its bounded, read-only search, tail and metrics workflow. Reuse a valid scoped session automatically within the requested investigation; ask the user to sign in only when needed. Before telling a user to run any `sdk-commands` subcommand, confirm it exists in the installed build with `node_modules/.bin/sdk-commands --help` (and `<command> --help`, reading stderr too); the `auth-server` and stable builds ship different command sets. If `scene-insights` is unavailable, explain the required SDK update without upgrading automatically. Investigation does not require adding a server; an older CLI may need updating and granting `logsPermissions` requires redeploying. For client rendering/FPS problems, use Explorer diagnostics instead.

**📔 Note**: The Multiplayer Server was previously called the **Authoritative Server**. Only the name changed, the feature is the same. The SDK branch to install is still named `auth-server`.

**IMPORTANT**: Always notify the user and ask them if they want to proceed before adding it to the scene. Mention that it requires installing the `@dcl/sdk@auth-server` branch instead of the standard SDK.

Build multiplayer Decentraland scenes where a **headless server** controls game state, validates changes, and prevents cheating. The same codebase runs on both server and client, with the server having full authority. Decentraland hosts and deploys the server automatically. For basic CRDT multiplayer (no server), see the `multiplayer-sync` skill instead.

> **Not for smart wearables:** the Multiplayer Server doesn't work in a smart wearable. Use a third-party server there; see **smart-wearables** → Multiplayer.

## Setup

You **must** use `npm install --save-exact @dcl/sdk@auth-server @dcl/js-runtime@auth-server` — the standard `@dcl/sdk` does NOT include authoritative server APIs. **`"authoritativeMultiplayer": true`** at the **root** of `scene.json` is what enables the headless server (without it the scene runs as ordinary serverless CRDT and `isServer()` never returns `true`), and the `@dcl/sdk@auth-server` sdk-commands adds it on every build and preview when it is absent. Keep it in `scene.json`. Add `logsPermissions` (root-level array of wallet addresses) to authorize reading production server logs; World owners, deployment collaborators covering the whole World or every deployed parcel, and Genesis City owners or delegated LAND managers of the scene's base parcel already have access — see `{baseDir}/references/server-patterns.md` → Production Logs. The preview automatically starts a local server in the background.

**In the Creator Hub, enabling it is the same install plus the flag**: the Hub has no Multiplayer Server setting (its Scene settings dropped the *Advanced* block with *Enable Multiplayer Server* and *Log Access & Storage*). Run the `npm install` above in the scene folder yourself, after the user agrees (no `npm` on PATH: use the Hub's bundled one, **creator-hub-mcp** → *Gotchas*); close the scene in the Hub first and reopen it afterwards. The auth-server sdk-commands then adds `authoritativeMultiplayer` on the next build or preview. The Hub keeps both `scene.json` fields as they are on open and save, and its preview still starts the server for a scene that has the flag. Write `logsPermissions` (and the flag, if you need it before a build) with `set_component` on entity `0`; `set_scene_settings` carries neither (**creator-hub-mcp** → *Gotchas*). To go back to the stable SDK, install `@dcl/sdk@latest @dcl/js-runtime@latest` and set the flag to `false`.

Keep the dependency on the tag, not a caret range: write `"@dcl/sdk": "auth-server"` and `"@dcl/js-runtime": "auth-server"` in `package.json` (the official test scenes pin `@dcl/sdk` this way) or install with `--save-exact`, as above. The `^7.x.y-<build>` range that a plain `npm install @dcl/sdk@auth-server` writes is satisfied by the next stable release, which has no server APIs, so a fresh `npm install` can silently drop them. Delete or rewrite the template's `upgrade-sdk` scripts — they install `@latest`. Features with a stable version floor (`fontSrc` 7.31.0+ and the like) must be checked against the installed typings on this build, not the version string: **sdk-scenes** → *A feature that needs a newer SDK*.

## Server/Client Branching

Use `isServer()` from `@dcl/sdk/network` to branch logic in a single codebase. Server runs headlessly (no rendering) and has access to all player positions via `PlayerIdentityData`.

For **shared/library code** that resolves the role itself via the low-level `isServer()` from `~system/EngineApi` (async, unlike the sync `@dcl/sdk/network` helper), use the defensive idiom: resolve the role once at startup, have systems return early while it is still unknown, keep client-only features permanently off on the server, and treat a *failed* query as **client** — so a real client never loses functionality if the query errors.

## Synced Components with Validation

Define custom components that sync from server to all clients. **Always** use `validateBeforeChange()` to prevent clients from modifying server-authoritative state. **Always guard `validateBeforeChange()` (and any helper that wraps it, like `protectServerEntity()`) inside an `isServer()` block** — both overloads (per-entity and global no-entity) only have meaning on the server, and calling either on a client produces errors. This applies even to global custom-component validators in shared files: define the component at module scope, but place the `validateBeforeChange()` call inside an `isServer()` guard (e.g. inside `main()` or inside an `if (isServer()) { ... }` block in `shared/schemas.ts`).

The validator callback receives `{ entity, currentValue, newValue, senderAddress, createdBy }`. Read component fields from `value.newValue.<field>` (NOT `value.<field>` — that field does not exist). `currentValue` is the pre-change value (`undefined` if component was not present). `newValue` is `undefined` when the component is being deleted. `senderAddress` is the wallet address of the sender; equals `AUTH_SERVER_PEER_ID` when sent by the server. Always compare addresses with `.toLowerCase()`.

### Validation Patterns

- **Pattern 1 — Server-only writes** (strictest): `Score.validateBeforeChange((v) => v.senderAddress === AUTH_SERVER_PEER_ID)`
- **Pattern 2 — Validate the value itself**: reject impossible values (e.g. `value.newValue.position.y > 0`)
- **Pattern 3 — Proximity validation** (anti-cheat): check player is near the object via `PlayerIdentityData` + `Transform`. Server-read player `Transform.position` is **scene-local** metres — the same frame the client sees and the same frame scene entities use — so compare it directly to entity positions with `Vector3.distance()`, no base-parcel offset math. Canonical example: the official `90,-9-authoritative-server-leaderboard` test scene (deployed at non-origin parcels) compares server-read player position directly to a scene-local target. A `null` player `Transform` is its own failure, not "too far": *Server Reading Player Positions* below.
- **Pattern 4 — Admin-only writes**: use `getSceneAdmins()` from `@dcl/asset-packs/dist/admin-toolkit-ui/ModerationControl/api` to restrict to admins. For a lightweight fixed allow-list, gate the message handler on the **server-verified** sender instead: keep a lower-cased `ADMINS: string[]` in shared config and check `ADMINS.includes(context.from.toLowerCase())` inside `room.onMessage(...)` (never trust a client-reported role). Clients may read the same list to decide whether to *show* a privileged button, but only the server's check is authoritative.

Use `isPreview()` from `@dcl/asset-packs/dist/admin-toolkit-ui/fetch-utils` (sync, no args, returns `boolean`) to relax validation during local development. The deep `dist/...` import path is the only working one — the package has no top-level re-export.

**Custom components** use global validation: `GameState.validateBeforeChange((value) => ...)`. **Built-in components** (Transform, GltfContainer) use per-entity validation: `Transform.validateBeforeChange(entity, (value) => ...)`.

After creating and protecting an entity, sync it with `syncEntity(entity, [Transform.componentId, GameState.componentId])`. **In an authoritative-server scene, only the server should call `syncEntity()`** — wrap the call in `if (isServer())`. The server creates and shares the entity instance; all clients receive the sync. This is different from the `multiplayer-sync` pattern (serverless), where every client calls `syncEntity` on its own. Calling `syncEntity` on the client in an authoritative scene produces errors, and avoiding client-side calls also removes the need to worry about entity-id consistency across peers.

### Per-Player Synced Entities

For server-created entities that exist one-per-player (score, hold time, wallet), **never derive an explicit sync id from the player's address** (e.g. `hash(address) % N`). An explicit sync id is a *global* network identity with a hard collision check — a hashed id throws `syncEntity failed because the id provided is already in use` both when two addresses hash into the same slot (~50% odds by ~370 players for a 100k range) and when the same player reconnects after their old entity was removed (a removed entity keeps its id taken). Instead **omit the id** (`syncEntity(entity, [Comp.componentId])`) — auto-allocation is unique by construction — and store the player's address in a component field (`playerId`); all readers (client systems and server-restart reconciliation) match on that field, never on the network id. Reserve explicit enum ids for fixed singletons (game state, flag, leaderboard).

Long-running servers recycle entity slots, so cached `Map<address, Entity>` handles can go stale (component gone while the map still points at the dead entity). Validate the cache with `Comp.getOrNull(entity)` before reuse and recreate on a stale hit; in per-frame systems use `getMutableOrNull` + guard so a transient miss skips one tick instead of throwing `[mutable] Component <name> for <id> not found` every frame. When adopting entities from an `engine.getEntitiesWith(Comp)` scan (e.g. rebuilding the map after a server restart), skip any entity whose number (`entity & 0xffff`) is below 512 — those are reserved/avatar-range slots owned by the runtime; never cache or `removeEntity()` them. Full pattern with code: `{baseDir}/references/server-patterns.md` → Per-Player Synced Entities.

## Messages

Use `registerMessages()` for client-to-server and server-to-client communication. Define message schemas with `Schemas.Map(...)` — plain JS objects will fail binary serialization.

**Clients send intent, never results.** When scores, prizes or shared resources are at stake, a client message names an action (`claimPoint`, `harvest`), never a score, amount won or new state. The server validates it (sender, phase, proximity, what remains) and is the only writer of game state. Reference: the leaderboard example below.

The same holds for what **other players see**: boards, labels, names next to a seat and clocks should be built by the server from its own state, not relayed from one player's client. Cap the length of every string and the range of every number a client sends; a seated player who can publish "the board" can show everyone a fake one, or a megabyte string every client then receives. Don't send private state (a locked room's contents, a hidden hand) to clients that may not see it: moving a player out of an area is not access control. Rate-limit per sender wallet (`context.from`), and when a reward is earned per wallet, remember new wallets are free: limit what counts per pair of players per day and decide whether guests can earn it (signed `isGuest` is not reliable on the mobile client: **scene-runtime** → Your own backend).

**Module-load timing (critical):** `registerMessages()` defines a component internally, and `engine.defineComponent()` in `shared/schemas.ts` defines components too. Both MUST run during initial module load, before the engine seals. Reach them via **static** `import` (e.g. `import './shared/messages'` at the top of `index.ts`), NOT via a dynamic `import()` inside `main()` — a dynamic import runs after the seal and throws `Engine is already sealed`. Only server-only modules (those importing `@dcl/sdk/server`) should be dynamically imported inside the `isServer()` branch, and only if they define no components at module scope — this keeps `@dcl/sdk/server` out of the client bundle path.

- Client sends: `room.send('playerJoin', { displayName: 'Alice' })`
- Server sends to all: `room.send('gameEvent', { ... })`
- Server sends to one: `room.send('gameEvent', { ... }, { to: [playerAddress] })`
- Receive: `room.onMessage('playerJoin', (data, context) => { ... })` — `context.from` is the sender's wallet

Clients must wait for `isStateSyncronized()` (note SDK typo) to return `true` before sending messages.

**IMPORTANT — message size limit**: Never send messages larger than **13 KB**. The transport will silently drop any message that exceeds this limit. Split large payloads into smaller chunks if needed.

**`MessageBus` is client-only.** `MessageBus` (from `@dcl/sdk/message-bus`) subscribes to the legacy `EngineApi.subscribe('comms')` event, which the headless server runtime does not implement — on the server it fails with `RemoteError: not implemented`. Because module-scope code runs on both sides, never construct one at module scope (`const bus = new MessageBus()`) in an authoritative-server scene; construct it only inside the client branch (`if (!isServer())`). It remains fine client-side for transient client-to-client effects, but the server can neither send nor receive on it — all client↔server communication must go through `registerMessages()` + `room`.

### Schema Types Reference

Message and component schemas use the same `Schemas.*` types as **multiplayer-sync** → *Schema Types*: the boolean is `Schemas.Boolean`, and `Date.now()` and other 13+ digit numbers go in `Schemas.Int64`.

## Server Reading Player Positions

Read actual server-verified positions via `engine.getEntitiesWith(PlayerIdentityData)` + `Transform.getOrNull(entity)`. Never trust client-reported positions.

**`Transform.getOrNull` can return `null` for a player the server lists.** Observed 2026-11 in local preview (SDK `7.32.1` auth-server build, one scene): the server saw two `PlayerIdentityData` entities and no `Transform` on either, so every proximity check failed as "too far" and the scene saved no progress for a day before anyone looked. Not checked on a deployed World. Treat a missing transform as its own case — log it by name, never as a distance failure — so a server that receives no player transforms shows up in the logs instead of looking like cheating. If it reproduces in a minimal scene, file it (**report-sdk-issue**).

## Storage

Persist data across server restarts. **Server-only** — guard with `isServer()`. Import from `@dcl/sdk/server`.

- **Scene Storage** (global, shared across all players): `Storage.set/get/delete(key)` — top-level methods on `Storage`
- **Player Storage** (per-player, scoped by wallet address): `Storage.player.set/get/delete(address, key)`

Values are JSON: `set` serializes any JSON-serializable value (it throws on `undefined`, `NaN`/`Infinity`, functions, `Map`/`Set`), and `get<T>` resolves the parsed value, or `null` **only** when the key does not exist. A **failed read throws** — it is never reported as `null`. Stringified JSON (`JSON.stringify` on write, `JSON.parse` on read) still works, since a string is valid JSON.

- **Load or create — never assign defaults on join.** Writing a fresh save every time a player joins wipes their progress. `get` first; create only on `null`; keep the loaded object with `saves[address] ??= …`. Never catch a failed read and fall back to defaults followed by a write.
- **Validate every transfer server-side.** Reject an `amount` that is not a positive finite integer (`Number.isInteger(amount) && amount > 0`) and check the sender holds enough; otherwise a negative amount moves currency the wrong way. `Schemas.Int` does not constrain the sign.
- **Idle/offline progress from timestamps, not timers.** Save the server's `Date.now()` with the state; on the next visit add `rate × elapsed` (capped), then advance the timestamp. Never trust a client-sent time.
- Code for all three: `{baseDir}/references/server-patterns.md` → *Load-or-create a player save*, *Validate every transfer on the server*, *Progress while nobody is in the scene*.

Local dev storage is at `node_modules/@dcl/sdk-commands/.runtime-data/server-storage.json`. Production storage at [decentraland.org/storage](https://decentraland.org/storage). CLI: `npx sdk-commands storage scene/player set/get/delete ...`. Storage persists across deploys (scoped to world, not hash). Every preview of the same project folder reads and writes this one local file (per key, under a lock), so two previews of one checkout — yours and an agent's — share and overwrite each other's local keys; use separate clones for independent local data.

Also `Storage.getValues({ prefix?, limit?, offset? })` → `{ data: { key, value }[], pagination: { offset, total } }` lists keys (page until `entries.length >= pagination.total`), and `Storage.get(key, { fresh: true })` skips the SDK's read cache — not the Storage service, which can serve an old value of a key for an hour or more.

`Storage.player.getValues(address, { prefix?, limit?, offset? })` lists one player's keys, but nothing lists player addresses — not the SDK, the CLI (`storage player` is set/get/delete/clear only) or the web UI. If you will ever need to back up, migrate or iterate per-player data, have the server maintain an index key (or a snapshot key) of the wallets it has written to. For a one-off backup start with the web UI's JSON export (observed 2026-10); a file in the local `{env, world, players}` shape dropped into `.runtime-data/server-storage.json` lets you test against production data locally.

There is **no append and no compare-and-set**, and reads can be stale, so **never read-modify-write a key that two writers (old and new deploy overlapping) or a stale read can touch** — rewriting one log key in place lost rows on a live World. For a growing log (playtest answers, round history, telemetry) write each flush to a **new, unique, time-sortable key**, list by prefix, merge by row id, verify the new key by read-back, and delete only the write-once keys you merged: `{baseDir}/references/server-patterns.md` → *Append-only logs: write-once versioned keys in Storage*, the pattern the Scene Feedback module uses.

**IMPORTANT — storage writes are capped, do NOT write on every change/tick**: A scene that fires a `Storage.set` per score change / per event / per tick hits the isolate's shared in-flight host-call cap; the excess write fails **silently** — the SDK resolves it to **`false`** rather than throwing. **`Storage.set`/`Storage.player.set` return `Promise<boolean>` — check it** (`false` = the write did not persist; retry or surface it). Keep live/working state **in memory** (faster and correct for a server) and persist to Storage only at meaningful checkpoints: game over, player leaves, or a periodic debounced save. Persist only data that must survive server restarts/deploys. For the cap mechanism and the checkpoint pattern, see `{baseDir}/references/server-patterns.md` → Storage Patterns and Server Resource Limits.

**Live storage web UI** ([decentraland.org/storage](https://decentraland.org/storage), also reachable from Creator Hub **Manage** → three dots next to a published place → **View Storage**). Three tabs — **Scene**, **Player**, **Environment**. Edits apply to the running scene **live, without republishing**:
- **Scene** tab: view/edit/delete the shared variables (leaderboard, door state). Handy for tweaking live values, e.g. resetting a leaderboard.
- **Player** tab: look up a player by wallet address or name and inspect/edit/clear their stored data. Main use is **support** — un-wedge a player stuck in a bad state (e.g. contradictory data from an older scene version) without redeploying.

## Environment Variables

Configure values without hardcoding. **Server-only**. `EnvVar.get(key: string): Promise<string>` from `@dcl/sdk/server` — always resolves to a string, returns `''` (empty string) when the variable isn't set or the fetch fails (never `undefined`). The `|| 'fallback'` pattern still works for defaults since `'' || 'x'` evaluates to `'x'`. Use `.env` file locally (add to `.gitignore`). Deploy with `npx sdk-commands storage env set KEY --value VALUE`. Production UI at [decentraland.org/storage](https://decentraland.org/storage) → **Environment** tab (or Creator Hub → Manage → three dots → **View Storage**).
- **Right place for secrets** (private keys, reward/claim codes, API keys) — the values only ever exist on the server, never reach the client or the published scene code.
- **Fail closed on a missing secret.** Because a missing variable reads as `''`, never write `(await EnvVar.get('SECRET')) || 'dev'` for a secret or a security switch: check for `''` and refuse to run the protected action instead. A rollback or a new environment otherwise turns the check off silently.
- **Write-only in the UI**: you can add, overwrite, or delete a variable, but you **cannot read the current value back** (intentional, to protect secrets).
- Also ideal for **live-tunable game parameters / feature flags** (match duration, max player count) you want to adjust on the running scene without republishing.

## Paying Players Credits

`grantCredits` from `~system/SceneCredits` pays a player Decentraland Credits out of a **Credits program**. Only the deployed scene's Multiplayer Server can pay: every explorer (desktop, web, mobile) and the local preview's server answer `{ ok: false, error: GrantCreditsError.GCE_NOT_AVAILABLE }`, and still load a scene that imports the module. Call it in server code only, after the server itself decided the outcome (a match it ran, a goal it validated), never because a client message claims a win (*Clients send intent* under Messages). This is not the Rewards server, which gives wearables and emotes.

- **Program first.** Decentraland sets a program up for a studio and pins it to the scene's place (World, or Genesis City base parcel) and the studio's deployer wallets; creators cannot create one, so ask the user to get a program id (a UUID) from their Decentraland contact. Redeploys by those wallets keep paying; once another wallet deploys there, calls get `GCE_NOT_AUTHORIZED`. The program owns amount, budget, schedule, per-player caps and eligibility; the scene names only `programId`, `recipient` and `outcomeId`, and holds no key (the server's own credential identifies the scene). The program id is not a secret: a constant, or `EnvVar` to switch programs without redeploying.
- **Request** `{ programId, recipient, outcomeId }`: `recipient` is lowercase `0x` + 40 hex; `outcomeId` is 1–128 chars of `A-Za-z0-9._:-` naming what was earned (`win:<matchId>`). Other formats → `GCE_INVALID_REQUEST`.
- **Response** `{ ok, replayed?, receiptId?, credits?, error? }`: `ok: true` sets `replayed`, `receiptId` and `credits` (whole-number decimal string, e.g. `"5"`); `ok: false` sets only `error`.
- **Pay once.** A program pays one recipient for one `outcomeId` at most once; calling again returns the first receipt with `replayed: true`. Derive `outcomeId` from state that is unique across server restarts (the server's `Date.now()` at match start, a counter kept in Storage), never an in-memory counter that restarts at 1: a reused id returns the old receipt and pays nothing.
- **Retry** only `GCE_UNAVAILABLE` (outcome unknown, may have been paid) and `GCE_RATE_LIMITED`, with backoff and the **same** `programId`, `recipient` and `outcomeId`. Every other code, including one you don't know, is a refusal: resend it only after its condition changes (a paused program resumes, a budget is refilled), with the same `outcomeId`. If retries run out on `GCE_UNAVAILABLE`, keep the request (Storage) and retry it later unchanged.
- **Pay while the player is in the scene.** A new payment needs the recipient connected to the scene, else `GCE_RECIPIENT_NOT_CONNECTED`. A retry of an already-paid outcome returns its receipt even after they left.
- **Limits:** at most 4 calls in flight per scene (more → `GCE_RATE_LIMITED`, never queued), so pay several winners one after another; each call times out after 15 s server-side (→ `GCE_UNAVAILABLE`).
- **Typings:** `@dcl/js-runtime` 7.35.2+ declares `~system/SceneCredits`; an `auth-server` build can lag behind (`TS2307: Cannot find module '~system/SceneCredits'` fails the build). Check `node_modules/@dcl/js-runtime/apis.d.ts` for `declare module "~system/SceneCredits"`; if absent, add the local declaration from the reference below, and delete it once the installed typings declare the module (both together fail with `TS6200`).
- Error table, payout function with retries, server → client result message and the local declaration: `{baseDir}/references/scene-credits.md`.

Invited studios can also gift Credits by hand, without code, from the Studio page at [decentraland.org/shop/studio](https://decentraland.org/shop/studio) (invite-only beta).

## Recommended Project Structure

```
src/
├── index.ts              # Entry point — isServer() branching
├── client/
│   ├── setup.ts          # Client init, input handlers, message senders
│   └── ui.tsx            # React ECS UI (reads synced state, sends messages)
├── server/
│   ├── server.ts         # Server init, systems, message handlers
│   └── gameState.ts      # Server state management class
└── shared/
    ├── schemas.ts        # Synced component definitions + validateBeforeChange
    └── messages.ts       # Message definitions via registerMessages()
```

## Performance Best Practices

Every component change sends the **entire** component data. Prefer atomic components over monolithic ones — group fields that change together, separate fast-changing data from slow-changing data. Throttle frequent messages (never send every frame). For derivable state, broadcast every ~30s and compute locally between.

## Server Lifecycle

The server is **only active while at least one player is in the scene**. After the last player leaves it stays up for roughly two minutes, then shuts down. The next visit cold-starts a fresh instance, which takes **~15 seconds in production**. Local preview launches the server instantly — which is exactly why server-readiness bugs almost always escape into production unnoticed. Always test the "no players have been here for a while" path against a real deploy.

**`isStateSyncronized()` is not a server-readiness check.** It only confirms the CRDT room transport is connected. The room's CRDT snapshot can hold state persisted from a *previous* server run, so a fresh client may see "valid" state while the server is still booting — or while it never wakes up at all because this client is the only one and the platform hasn't started one yet. Messages sent in that window are silently lost and the scene wedges waiting for a server response that will never come.

The reliable pattern is a **server heartbeat**: the server writes `Date.now()` to a synced component field every ~2 s; the client tracks the **client-side time at which it observed the value last change** (not the server's timestamp) and treats the server as alive only if a tick has been observed within ~3× the interval. Tracking client-observed time, not the heartbeat value, means a stale snapshot from a long-gone server run does not read as live, and clock skew between server and client is irrelevant. Publish the first heartbeat *inside* the server's state-init function so the first client to connect doesn't have to wait a full interval.

Distinguish two failure modes at the UI layer — they look similar but behave very differently. Room-not-synced is transient (~1 s during scene load): buffer the action and auto-fire it from a retry system. Server-not-alive can last 15 s or more on a cold start and may never resolve: surface a "server waking up" popup rather than silently buffering, and auto-dismiss it the moment a heartbeat lands so a player who waited isn't left staring at a stale dialog. See `{baseDir}/references/auth-server-examples.md` → Server Liveness Heartbeat for a full implementation.

## Version Control of Deploys

Client and server always move together (paired by hash). Existing players keep the old version until they rejoin. `Storage` data persists across versions.

## Testing & Debugging

- **Log prefixes**: Use `[SERVER]` and `[CLIENT]` in `console.log()`
- **Local multi-player**: pressing **Play** again does not add a player; to run two local clients, see **multiplayer-sync** → *Multiplayer Testing*.
- **Production logs and metrics**: check the installed `node_modules/.bin/sdk-commands scene-insights --help`, including stderr; if unavailable, explain the required SDK update without upgrading automatically. Read `{baseDir}/references/scene-insights.md` for session checks, permissions and bounded diagnostics. Use `scene-insights logs`, `executions` and `metrics` with `--json` for persisted evidence, or `scene-insights tail --for 30s --lines 20 --json` for live output. The user signs in when needed; scene access is required for every request.
- **Server-log noise signatures**: two recurring errors in *server* logs both mean client-only code is running in the server branch. `RemoteError: not implemented` on `EngineApi.subscribe('comms')` → a `MessageBus` was constructed on the server (see Messages). `400 Invalid metadata content` from `comms-gatekeeper.decentraland.org` → server code called a client-context platform API via `signedFetch`. Neither crashes the server, but the repeating noise buries real server logs — gate the offending code behind `!isServer()`.
- **Per-player entity error signatures**: `syncEntity failed because the id provided is already in use` → an explicit sync id collided (usually a hash-derived per-player id, or a remove-and-recreate with the same id: create fixed-id entities once and reuse them, **multiplayer-sync** → `references/networking-patterns.md`); `[mutable] Component <name> for <id> not found` repeating every frame → a cached entity handle went stale on a long-running server. Fixes for per-player entities in Per-Player Synced Entities above.
- **Stale CRDT files**: Delete `main.crdt` and `main1.crdt` and restart
- **Storage inspection**: Check local JSON file or [decentraland.org/storage](https://decentraland.org/storage)
- **Timers**: `timers.setTimeout` / `timers.setInterval` from `@dcl/sdk/ecs` for one-shot and periodic callbacks; a `dt` accumulator in a system for per-frame state (**scene-runtime** → Timers)
- **Entity sync**: Verify `syncEntity(entity, [componentIds])` with correct `.componentId` values

### Running locally

- `npm start` and Creator Hub **Play** both spawn the Multiplayer Server next to the preview (`Starting Multiplayer Server (bevy) with realm: http://localhost:<port>`; preview port 8000, or the next free one; under the Bevy renderer **Play** shares the editor realm's server instead, below). The server binds no local port, so a leftover preview does not block a restart — a leftover *server* does: only one may own a scene, and a second exits with code 1 (`already served by another local server`). Before restarting, kill the old preview's process tree (or run the new one with `--no-server`); a `server-storage.json.lock` left by a crashed preview is reported by pid and must be deleted by hand.
- The CLI never restarts the Multiplayer Server: on `Multiplayer Server exited with code N. The preview keeps running without it`, clients stay unsynced (`isStateSyncronized()` false) until you restart the preview. `auth-server` builds older than `7.31.1-40536151736` exited on every file save; reinstall from the tag if saving kills the server.
- An exception that escapes a server system is thrown again on every tick, and the local server exits with code 1 within a fraction of a second (local preview log, 2026-11-16). Wrap each server system and each `room.onMessage` handler in a try/catch that logs the stack and skips that tick or message, and decide what the game state falls back to (for example the lobby). On the client, show a waiting state while `isStateSyncronized()` is false instead of rendering nothing.
- A preview can open without its server. If clients never sync, search the CLI output or the Creator Hub log for `Failed to start Multiplayer Server`, `Multiplayer Server is not running` or `Multiplayer Server exited` before debugging scene code.
- **Creator Hub with the Bevy renderer on** (Settings > Experimental): the editor realm (a `sdk-commands start --no-client --data-layer` of the scene) runs the scene's Multiplayer Server only when the scene uses the `@dcl/sdk@auth-server` SDK (no other sdk-commands spawns one). **Play** then starts its preview with `--no-server` (passed only when the scene's sdk-commands declares that flag, as the auth-server builds do), so there is one server per scene and the preview console shows that server's `[Server]` lines. A **Play** pressed before the editor realm is up still spawns a second server, which exits with code 1.
  - **The editor restarts that server after a crash**: after 1 s, 3 s, then 9 s, at most 3 restarts in 60 s, with a toast and a **Retry** button once it gives up. Exit code 78 (the server cannot run on this machine) is never restarted: the realm goes on without a server and the editor says so once.
  - **If the editor realm stops while a Play preview runs** (renderer switched, realm crash), that preview has no server until it restarts; its console says so, and the next **Play** relaunches it with its own server.
- From the Creator Hub, the local server's output (including the scene's server-side `console.log`) is in the Hub's main log, on lines containing `[UtilityProcess]` and `[Server]`; read from the last `Starting Multiplayer Server` line. Log paths: **creator-hub-mcp** → `reference/recovery.md`.

## Example scenes

- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/90,-9-authoritative-server-leaderboard — full end-to-end authoritative leaderboard. Clients send a `claimPoint` action (never a score); the headless server validates proximity to a "score orb" (scene-local coordinates, compared directly), increments the score itself, persists per-player totals to `Storage`, and broadcasts a synced top-N `Leaderboard` component that all clients render. Shows: `authoritativeMultiplayer: true` in `scene.json`, `isServer()` branching, static-import of `registerMessages()`/`defineComponent()` for module-load timing, custom-component `validateBeforeChange` gated by `isServer()` (server-only writes via `AUTH_SERVER_PEER_ID`), server-only `syncEntity`, atomic components (heartbeat kept separate from the board), and the server-liveness heartbeat with client-observed-time tracking.

- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/92,-9-authoritative-server-gem-rush — full competitive game with anti-cheat + checkpoint persistence. Key patterns: server-side proximity validation via `PlayerIdentityData` + `Transform` (never trust client positions, server reads player transform directly and compares with `Vector3.distance`); position stored in a guarded custom component (not synced Transform) to prevent client write-back; atomic component split by change rate (countdown separate from scoreboard separate from hall of fame); Storage writes ONLY at round end (1 scene SET + N player SETs per round, 0 calls during gameplay); `antiCheat: true` flag in rejection messages; `ServerHeartbeat` with `Date.now()` pulsed on boot + every ~2 s; per-player stats lazy-loaded from `Storage.player.get` once per session and cached in memory.
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/93,-9-authoritative-server-limits-lab — stress-tests every server runtime limit; the values (and how the comms byte cap relates to the 13 KB message rule) are in `{baseDir}/references/server-patterns.md` → Server Resource Limits.
- Published Multiplayer Server games in the docs example catalog (`{baseDir}/../sdk-scenes/references/example-scenes.md`), each with commit-pinned code highlights: **Goal Legends**, **Astro Crew**, **Sky Chaser**, **Flag Tag** (server-run matches, persistent leaderboards), **Fastlane Bowling** (server-simulated physics, batched state updates), **Bloom Garden** (persistent shared state, server-clock offset estimation), **Prime Drive** (leaderboard, record ghosts). Without a Multiplayer Server, the catalog's third-party **guest book**, **leaderboard** and **player authentication** examples keep data on an external HTTP service.
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/0,-1-scene-feedback — the **Scene Feedback** playtest-questionnaire module, and the reference implementation of an **append-only log in Storage**: in-memory buffer, ack-on-buffer, 400 KB CSV parts written as write-once versions (`scene-feedback-<part>-<UTC time>-<random>.csv`, merged by row id, old versions deleted only after read-back) with a head-key hint, a fake-Storage race test suite (`test/flush.test.ts`), server-side dedup on a client-generated `requestId`, per-address rate cap, CSV escaping and spreadsheet-formula protection. Installing, configuring and analyzing it: **scene-feedback**.

For full code examples (validation patterns, messages, Storage, EnvVar, performance), see `{baseDir}/references/auth-server-examples.md`. For server setup patterns, see `{baseDir}/references/server-patterns.md`. For paying players Credits, see `{baseDir}/references/scene-credits.md`.
