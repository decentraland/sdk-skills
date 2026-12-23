---
name: scene-runtime
description: "Cross-cutting runtime APIs for Decentraland SDK7 scenes. Use when the user needs async work (executeTask), HTTP (fetch/signedFetch) or WebSocket, timers, realm/scene metadata, restricted actions (teleportTo / realm change, external URLs, NFT dialog, explorer panels, clipboard), system execution order/priority or tick rate, or to write scene tests. Do NOT use for UI (see build-ui), multiplayer sync (see multiplayer-sync), avatar/player data (see player-avatar), or polling-based input (see advanced-input)."
---

# Scene Runtime APIs

## Async Tasks

Scenes run in a single-threaded QuickJS sandbox with no Node.js APIs (`fs`, `http`, `path`, `process`). Wrap any async work in `executeTask()` (or an async function) — bare promises are silently dropped:

```typescript
import { executeTask } from "@dcl/sdk/ecs";

executeTask(async () => {
  const res = await fetch("https://api.example.com/data");
  const data = await res.json();
  console.log(data);
});
```

**A throw in `main()` costs everything after it.** The SDK's startup catches the exception (or the rejected promise of an `async main`) and only logs it, so the scene keeps running with half its setup done and nothing obviously wrong on screen. Run each optional feature's setup in its own `try/catch` that logs the feature's name, and put essentials before decorations.

**A system that throws every frame stops the whole scene in under a second.** The Explorer tolerates 30 JavaScript exceptions per rolling minute; the 31st puts the scene in the `JavaScriptError` state and it stops ticking (unity-explorer `SceneExceptionsHandler`, `JAVASCRIPT_EXCEPTIONS_PER_MINUTE_TOLERANCE = 30`; engine-side exceptions get 3). Give each system its own guard: wrap the body in `try/catch`, log the first failure with the system's name, count the repeats, and fix the cause. Write that wrapper as a helper your systems use (`addGuardedSystem(name, fn)`) instead of reassigning `engine.addSystem`. A catch that logs once and then stays quiet hides a broken feature for the rest of the session: keep the count visible in preview (Creator Fund review, 2026-12: seven of 25 funded scenes wrapped their systems in catches, three by reassigning `engine.addSystem`, some logging only the first error).

**A scene reload starts from nothing.** A hot reload on save, the explorer's reload command or MCP `reload_scene` disposes the scene and starts a fresh JavaScript context that runs `main()` again (Unity explorer `ECSReloadScene`): no module-level or `static` state survives it. State that must outlive a reload lives on a server (**authoritative-server** → Storage, or your own backend).

## HTTP: fetch & signedFetch

**Everything in the scene bundle is public**, constants and "server" files included: an API key or campaign key in scene code can be read by anyone and used on their own schedule. Keep secrets on a server (**authoritative-server** → *Environment Variables*, or your own backend reached with `signedFetch`).

**Plain fetch** works for public APIs:

```typescript
const res = await fetch("https://api.example.com/data");
```

The scene's `fetch` is the runtime's own, not the browser's (`@dcl/js-runtime` typings; the Unity explorer's `FetchApi.js`): the request `body` is a string, and the `Response` has only `json()` and `text()`, readable once, with no `arrayBuffer()`, `blob()` or stream. A scene cannot read binary data (image bytes, texture pixels): compute image-derived values on a server or at build time and fetch them as JSON.

**On the desktop client a `fetch` body must be JSON text.** The client's `fetch` runs `JSON.parse` on `init.body` and re-serializes the result (`Init.js`, `FetchApi.js`): a JSON body arrives re-formatted (integers past 2^53 lose precision), any other text (form-encoded, plain) rejects with a `SyntaxError` before a request is made, and the parsed object replaces `body` on the `init` you passed, so reusing one `init` object for a retry fails the same way. Build a fresh `init` per call, and send a non-JSON body with `signedFetch`, which passes the string as given. The mobile client and the Bevy runtimes send the string unchanged.

**signedFetch** proves the player's identity to your backend. Use `getHeaders()` to obtain only the signed headers (useful when a library manages its own fetch):

```typescript
import { signedFetch, getHeaders } from "~system/SignedFetch";

// Full signed request
const res = await signedFetch({
  url: "https://your-server.com/api",
  init: { method: "POST", body: JSON.stringify(payload) },
});

// Get signed headers only (for custom fetch calls)
const { headers } = await getHeaders({ url: "https://your-server.com/api" });
```

`signedFetch` returns `{ ok, status, statusText, headers, body }` where `body` is a **string** (call `JSON.parse(response.body)` yourself — there is no `.json()`). The signed identity headers are added automatically; your backend verifies them per ADR-44.

### Your own backend: what to check besides the signature

Verifying the signature proves *who* signed, not *for which scene*. Any scene or smart wearable the player visits can call `getHeaders({ url: 'https://your-server/...' })` (above) with your URL, with no prompt, and send those headers to your server within the time window. So the backend must also check the **signed metadata** (ADR-289). When your own scene builds headers with `getHeaders` for a POST, pass the same `init` (method and body) you will send: without them the headers are signed as a `get` with no body and fail a method check.

- **Identity from the headers only.** The player is the address at the start of the verified auth chain (`x-identity-auth-chain-0`, whose `payload` is the signer address), never an `address`, `name` or `score` field in the body. A score or time the client sends is the client's claim: record the start and finish on the server and time it there (**multiplayer-sync** → *REST API and Signed Fetch*).
- **Scene id, then realm.** The signer is always `decentraland-kernel-scene`, for every scene and wearable on both clients: checking it only rules out non-scene signers. The **scene id** is what binds a request to your scene: accept the scene id of your current deployment. On a World, also pin the realm (`realm.serverName` is the World name). A Genesis City scene is reached through several realms, so a fixed realm allow-list there can lock players out. The scene id changes on every publish: look it up from the content server (cache it, re-check on a mismatch) and accept recent ids for a short grace period so players who haven't reloaded still get in. Don't keep a hand-written list; one forgotten update after a publish locks everyone out. On a World, parcel coordinates prove nothing. The request host is not part of the signed text.
- **A smart wearable worn inside your realm** signs with that realm too. Decide whether it may act as your scene; if not, tell them apart by the signed scene id.
- **Body.** The signed text covers the body only through `metadata.hashPayload`, the SHA-256 hex of the UTF-8 body. When `hashPayload` is present **and non-empty**, compare it with `sha256(body)` and refuse a mismatch; otherwise valid headers can be sent with a different body. (The desktop client writes an empty string, not null, when there is no body.) `@dcl/crypto-middleware` does not check it for you. When it is absent, as on every phone request, nothing binds the body: for calls that change state, carry a nonce or single-use ticket in the body, or make the call idempotent.
- **Time.** Accept seconds of clock skew, not minutes, in both directions: `@dcl/crypto-middleware` only refuses expired timestamps, so also refuse one more than a few seconds in the future. Then remember used signatures for their lifetime so one can't be replayed.
- **The two clients sign different metadata.** The mobile client (godot-explorer, as of 2026-11) sends no `hashPayload`, and always sends `isGuest: false` and `tld: "org"` (`network` is `"mainnet"` on both clients). So verify `hashPayload` when present rather than requiring it (requiring it refuses every phone player), and don't rely on `isGuest` to tell guests apart on phones.
- **Roll it out log-only first.** Log what the check *would* refuse across at least one real publish, on desktop and mobile, before enforcing it, with each request's client and which metadata fields it carried.

Once signed in, keep the session's limits per wallet rather than per connection (one wallet can open many sockets), make any ticket you hand out single-use, and send it in the first socket message rather than the URL. Check what your **host** logs, not only your own log lines: request logs can keep each player's IP, approximate location and the full URL. Fail closed: if a secret or setting the backend needs is missing, refuse everyone instead of treating everyone as verified, and keep test-only sign-ins behind `isPreview` in the scene *and* a check on the server. A switch that fakes server replies for offline testing follows `isPreview` too, never a constant someone must remember to flip before deploying.

> **Permission**: a scene needs none — scenes and portable experiences run with every permission granted. Only a **smart wearable** must declare `"USE_FETCH"` for `fetch` (and `"USE_WEBSOCKET"` for sockets) in `requiredPermissions`, or the call fails with `Fetch API: permission denied`; `signedFetch` is gated by no permission (**smart-wearables** → Permissions). `fetch` and `signedFetch` need no prior player interaction.

## WebSocket

```typescript
const ws = new WebSocket("wss://your-server.com/ws");
ws.onopen = () => ws.send("hello");
ws.onmessage = (event) => console.log(event.data);
ws.onclose = () => console.log("disconnected");
```

The desktop socket differs from a browser's:

- only the four `on*` handler properties, no `addEventListener`;
- the `protocols` argument is ignored;
- the close event is `{ type: 'close' }` with no `code` or `reason`, and a receive that fails calls `onerror` and stops with no close event, so watch errors too;
- binary frames (`Uint8Array` / `ArrayBuffer`) work on desktop and mobile despite the `send(data: string)` typing; `binaryType` accepts only `'arraybuffer'`.

A client library on top of the socket: **multiplayer-sync** → `references/third-party-realtime-client.md`.

## Runtime globals

Not a browser and not Node. What each runtime puts on `globalThis` (the Multiplayer Server runs the native Bevy runtime):

| Global | Desktop | Mobile | Multiplayer Server |
|---|---|---|---|
| `fetch`, `WebSocket`, `console`, `setTimeout` family | yes | yes | yes |
| `TextEncoder` / `TextDecoder` | only after `polyfillTextEncoder()` from `@dcl/sdk/text-codec` (SDK 7.24.0+) | yes | yes |
| `Headers` | no | yes | no |
| `URL`, `URLSearchParams`, `XMLHttpRequest`, `btoa`, `atob` | no | no | no |

The Bevy web client runs scenes in a browser worker, where some browser globals resolve as bare names but not through `globalThis`: a scene that works there proves nothing about the desktop and mobile clients. The `@dcl/js-runtime` typings declare only `fetch`, `WebSocket`, `console` and the timers, so code that compiles against them can still fail at runtime on a missing global. Base64 needs a small encoder of your own over `TextEncoder` bytes. Supplying globals for a third-party library: **multiplayer-sync** → `references/third-party-realtime-client.md`.

## Scene & Realm Information

```typescript
import { getSceneInformation, getRealm, getExplorerInformation } from "~system/Runtime";

executeTask(async () => {
  // Scene info: URN, content mappings, metadata JSON, baseUrl
  const scene = await getSceneInformation({});
  const metadata = JSON.parse(scene.metadataJson);
  // metadata.scene?.parcels (parcel list), metadata.display?.title (scene title)
  console.log(scene.urn, scene.baseUrl, metadata);

  // Realm info: baseUrl, realmName, isPreview, networkId (1 = mainnet, 5 = goerli), commsAdapter
  const realm = await getRealm({});
  console.log(realm.realmInfo?.realmName, realm.realmInfo?.isPreview); // realmName e.g. "peer-us-1"

  // Explorer info: agent string, platform, configurations
  const explorer = await getExplorerInformation({});
  console.log(explorer.agent, explorer.platform);
});
```

Check `realm.realmInfo?.isPreview` to detect preview mode and gate debug features.

`realm.realmInfo.baseUrl` is the realm the client entered through, which can be a gateway or realm-provider URL rather than a catalyst (observed 2026-11: a reward API refused it on a World and for some Genesis City players). Don't pass it where a catalyst or content-server URL is expected; for profiles use `peer.decentraland.org` (**player-avatar** → profile fetch).

## World Time

```typescript
import { getWorldTime } from "~system/Runtime";

executeTask(async () => {
  const { seconds } = await getWorldTime({});
  // seconds = coordinated world time (cycles 0-86400 for day/night)
});
```

## Read Deployed Files

Read files deployed with the scene at runtime — use it for data files like JSON configs or level data:

```typescript
import { readFile } from "~system/Runtime";
import { polyfillTextEncoder } from "@dcl/sdk/text-codec";

polyfillTextEncoder(); // desktop has no TextDecoder global (Runtime globals)

executeTask(async () => {
  const result = await readFile({ fileName: "data/config.json" });
  const text = new TextDecoder().decode(result.content);
  const config = JSON.parse(text);
});
```

## EngineInfo Component

Frame-level timing plus scene visibility, on `engine.RootEntity`:

```typescript
import { EngineInfo, engine } from "@dcl/sdk/ecs";

engine.addSystem(() => {
  const info = EngineInfo.getOrNull(engine.RootEntity);
  if (info) {
    console.log(info.frameNumber, info.tickNumber, info.totalRuntime);
    // info.sceneHidden: true while the loading screen covers the scene.
    // The map, backpack and settings don't change it.
    if (info.sceneHidden) {
      // Pause expensive work, audio, animations — the player cannot see or
      // interact with the scene while it is hidden.
    }
  }
});
```

### EngineInfo fields

| Field | Type | Description |
|---|---|---|
| `frameNumber` | `number` | Frame counter of the engine |
| `tickNumber` | `number` | Tick counter of the scene (per ADR-148) |
| `totalRuntime` | `number` | Total runtime of this scene in seconds |
| `sceneHidden` | `boolean` | `true` while the Explorer's loading screen covers the scene. The map, backpack, settings and camera reel don't change it. Written at the "physics" stage alongside `frameNumber`/`tickNumber`. Use to pause gameplay, audio, animations, and expensive systems until the loading screen fades out. Default `false`. |


### Detecting when the loading screen fades out

`sceneHidden` is `true` while the Explorer's loading screen covers the scene and flips to `false` the moment it fades out. **This is the only signal a scene gets for the first moment the player actually sees it.** `onSceneReady`-style timing based on `totalRuntime`, a frame counter, or a `utils.timers` delay is guesswork — the loading screen lasts as long as it lasts, and varies per player and per machine.

Use it to hold back anything the player is meant to witness: intro cinematics, welcome sounds/VO, an opening tween, a title UI, or an analytics event that shouldn't fire while the player is still staring at a loading screen.

```typescript
import { EngineInfo, engine } from "@dcl/sdk/ecs";

let revealed = false;
engine.addSystem(function waitForSceneRevealed() {
  if (revealed) return;
  const info = EngineInfo.getOrNull(engine.RootEntity);
  if (!info || info.sceneHidden) return;

  revealed = true; // one-shot
  // the player is now looking at the scene — start the intro here
});
```

- The scene keeps ticking normally while `sceneHidden` is `true` — it is not paused, just not displayed. Don't use this flag to gate scene logic, only to time presentation.
- Always guard with `getOrNull` — the component may not exist on the very first frames.
- End it with a `done` flag, as above, or with a deferred `removeSystem` (*Adding and removing systems mid-tick* below); otherwise it re-runs every frame.

## System Execution Order & Priority

`engine.addSystem(fn, priority?, name?)` runs `fn(dt)` every frame. The `priority` parameter controls **when** in the frame it runs relative to other systems.

**Tick rate = render frame rate, for the scene the player stands in.** At 60 FPS its systems run 60 times a second (`dt` ≈ 1/60), with no 30-tick cap. Every other loaded scene, and every portable experience, ticks at the slower rate of its distance partition. So scale every gradual change by `dt`, and measure frame rate with `EngineInfo.frameNumber` over `totalRuntime`, never by counting your own ticks, which reads low in a portable experience and in any scene the player is not standing in (**optimize-scene** → *Low-FPS settings prompt*).

A tick can also take longer than a frame: after an overlong tick the desktop client starts the next one right away, so one tick can span several render frames. A value the renderer rewrites every frame, such as `PrimaryPointerInfo.screenDelta`, then holds only the last frame's movement and the earlier frames' movement is lost. Scale such a per-frame delta by the change in `EngineInfo.frameNumber` since the previous tick (**advanced-input** → *Field details*).

**HIGHER priority number = runs EARLIER in the frame** (systems sort descending), the opposite of Unity/Godot. "Make this run first" means a **large** number; a system with priority `1` runs almost last.

Key numbers:

- **Default priority is `100000`** (`SYSTEMS_REGULAR_PRIORITY = 100e3`). `engine.addSystem(fn)` with no priority uses this.
- `@dcl/react-ecs` registers its UI renderer system at `100000` (and a UI-scale system at `100001`). So UI runs alongside/just before default-priority systems.
- To run **before** all regular systems, pass a priority **above** `100000` (e.g. `engine.addSystem(fn, 1000000)`). To run **after** them, pass a priority **below** `100000` (e.g. `10`, or the default `0` used by scripts).

```typescript
engine.addSystem(earlySystem, 1000000);  // runs before regular systems
engine.addSystem(regularSystem);          // priority 100000 (default)
engine.addSystem(lateSystem, 10);         // runs after regular systems
```

- Physics libraries (e.g. cannon.js) stepped inside a system's `update(dt)` obey the same rule — there is no separate physics loop. Give the physics-stepping system a high priority if other systems must read post-step state the same frame.
- Systems with the **same** priority currently run in insertion order, but the engine does not guarantee a stable tie-break (noted as a TODO in the source). Do not rely on ordering between equal-priority systems.
- Removing systems by name, and one shared system that adds itself on first use and removes itself when idle: **optimize-scene** → *Remove Systems When Not Needed*. Delays are `timers` (*Timers*), not a system per delay.
- **Look up a fixed entity once, not every frame.** `[...engine.getEntitiesWith(X)][0]` walks every entity holding `X` and builds an array, and `getEntityOrNullByName` / `getEntitiesByTag` scan every named or tagged entity (`@dcl/ecs` `engine/index.ts`). For an entity that never changes (the arena, the scoreboard, a composite prop), resolve it in `main()` or on first use and keep it in a variable; query per frame only for sets that change.
- **The UI render callback is not a system to put logic in.** `setUiRenderer`'s function runs every frame but has no `dt`: advance game state, timers and randomness in your systems and let the UI only read (**build-ui** → `references/coded-ui.md` → State management).

### Adding and removing systems mid-tick

The engine runs the tick with `for (const system of engine's system array)` over the live array, and `addSystem` / `removeSystem` change that same array at once (`@dcl/ecs` `engine/index.ts` `update`, `engine/systems.ts`: `splice`, `push`, then a re-sort). So, while systems are running:

- **Removing a system that already ran this tick (itself included) makes the next system skip this tick.** A self-removing one-shot system therefore drops one frame of whatever runs after it, and a skipped system that reads per-frame input (`inputSystem.isTriggered`, `getInputCommand`) loses that frame's press for good.
- **Adding a system with a higher priority than the one running re-runs the running system** in the same tick; the new one first runs next tick. A lower or equal priority one runs later in this tick.

Every SDK callback (pointer events, trigger areas, raycasts, tween ends) is called from inside a system, so the same holds for an `addSystem` / `removeSystem` there. `main()` and `timers` callbacks are the safe places: `main()` runs from a startup system at priority `Infinity` (sdk-commands `bundle.ts`) and timers from one at `Number.MAX_SAFE_INTEGER`, both ahead of every scene system, so what they add or remove lies after them. To end a system from inside itself or from a callback, either keep it and return early on a flag (a permanent idle system costs one function call per frame), or defer the change:

```typescript
import { engine, timers } from '@dcl/sdk/ecs'

/** Removes `system` at the start of the next tick, before it would run again. */
export function endSystem(system: string | ((dt: number) => void)) {
  timers.setTimeout(() => engine.removeSystem(system), 0)
}
```


## Restricted Actions

They run only while the player is inside the scene. `openExplorerUi` and `openExplorerUiAndWait` also need a fresh player gesture (see their sections); `openExternalUrl`, `teleportTo`, `changeRealm` and `openNftDialog` ask the player to confirm first. Player movement and emotes (`movePlayerTo`, `triggerEmote`, `triggerSceneEmote`, `stopEmote`): **player-avatar**. Import from `~system/RestrictedActions`:

```typescript
import {
  teleportTo,
  changeRealm,
  openExternalUrl,
  openNftDialog,
  copyToClipboard,
  setCommunicationsAdapter,
  openExplorerUi,
} from "~system/RestrictedActions";

// Teleport to coordinates in Genesis City
teleportTo({ worldCoordinates: { x: 50, y: 70 } });

// Teleport into another realm / World. `realm` takes a World name
// (`foo.dcl.eth`) or a realm URL; the client does a FULL RECONNECT to
// that realm, then lands on the parcel. Requires @dcl/sdk 7.28.0+.
// The player is asked to confirm first ("Are you sure you want to enter
// this World?"); the switch only happens if they accept.
teleportTo({ realm: "foo.dcl.eth", worldCoordinates: { x: 0, y: 0 } });

// Omit worldCoordinates to land on that realm's default spawn.
// This replaces changeRealm.
teleportTo({ realm: "foo.dcl.eth" });

// Land on a named spawn point of the scene at that parcel (@dcl/sdk 7.36.0+).
// Bevy web client only; elsewhere the player lands on the default spawn.
teleportTo({ worldCoordinates: { x: 50, y: 70 }, spawnPoint: "arena" });

// Open URL in browser (prompts user)
openExternalUrl({ url: "https://decentraland.org" });

// Open NFT detail dialog
openNftDialog({
  urn: "urn:decentraland:ethereum:erc721:0x06012c8cf97BEaD5deAe237070F9587f8E7A266d:558536",
});

// Copy text to clipboard
copyToClipboard({ text: "Hello from Decentraland!" });

// [DEPRECATED] changeRealm — use teleportTo({ realm }) instead.
// The player always gets a confirmation dialog. `message` is OPTIONAL:
// omit it to show the default text, include it to show custom text.
changeRealm({ realm: "https://peer.decentraland.org" }); // default prompt text
changeRealm({ realm: "other-realm.dcl.eth", message: "Join this realm?" }); // custom prompt text
```

#### `changeRealm` is `[DEPRECATED]` — prefer `teleportTo({ realm })`

`changeRealm` resolves when the request is *accepted*, not when the new realm is *live*, so `changeRealm(...)` followed by `teleportTo(coords)` lands on the parcel in the **old** realm. Use one `teleportTo({ realm, worldCoordinates })` call. `changeRealm` still works; it is the only one that sets custom prompt text (`message`). Signature: `{baseDir}/references/runtime-apis.md` → teleportTo.

### openExplorerUi -- Open Explorer Panels

Open a fullscreen explorer panel (map, backpack, settings, etc.) from scene code. The call must land in the tick of a **player gesture** or the next one, otherwise it returns `REJECTED_NO_USER_GESTURE`.

```typescript
import { openExplorerUi } from "~system/RestrictedActions";
import { ExplorerUi } from "@dcl/sdk/ecs";

// Open the map panel
openExplorerUi({ ui: ExplorerUi.EU_MAP });
```

The call resolves to `{ openResult }`, an `OpenExplorerUiResult` (also from `~system/RestrictedActions`; a logged result prints as the number in brackets): `OPENED` (1), `WAS_ALREADY_OPEN` (2: another panel is already on screen: the panels share one slot, and the player may have opened that one by hand, so this is a normal outcome, not a bug), `REJECTED_NOT_CURRENT_SCENE` (3: the player is not in this scene), `REJECTED_FEATURE_DISABLED` (4: the client has that panel turned off, or the `ui` value is not a panel it knows), `REJECTED_NO_USER_GESTURE` (5: not called from a player interaction), plus the default `UNSPECIFIED` (0). Treat only `OPENED` as success: on anything else, show the information another way or tell the player what to open.

**What counts as a gesture**: a click on a 3D entity (`pointerEventsSystem.onPointerDown` / `onPointerUp`), a click on scene UI (`onMouseDown` / `onMouseUp`), a pointer click with nothing under the cursor (`inputSystem.isTriggered(InputAction.IA_POINTER, PointerEventType.PET_DOWN)`), or an activation button (`E`, `F`, `1`-`4`: `IA_PRIMARY`, `IA_SECONDARY`, `IA_ACTION_3`-`IA_ACTION_6`) read with `inputSystem.isTriggered` on `PET_DOWN` / `PET_UP`. Hover, movement keys, `main()`, timers and trigger areas are not gestures. The window is the gesture's tick plus one, so call `openExplorerUi` **first** inside the handler: an `await` on a fetch, a timer or another restricted action before it pushes the call outside the window.

```typescript
import { openExplorerUi, OpenExplorerUiResult } from "~system/RestrictedActions";
import { ExplorerUi, InputAction, pointerEventsSystem } from "@dcl/sdk/ecs";

pointerEventsSystem.onPointerDown(
  { entity: placesSign, opts: { button: InputAction.IA_POINTER, hoverText: "Places" } },
  async () => {
    const { openResult } = await openExplorerUi({ ui: ExplorerUi.EU_PLACES });
    if (openResult !== OpenExplorerUiResult.OPENED) {
      showHint("Open Places from the menu to find more scenes"); // your own UI fallback
    }
  },
);
```

`ExplorerUi` enum values (imported from `@dcl/sdk/ecs`): `EU_SETTINGS` (0), `EU_MAP` (1), `EU_BACKPACK` (2), `EU_CAMERA_REEL` (3), `EU_COMMUNITIES` (4), `EU_PLACES` (5), `EU_EVENTS` (6). The enum is shared between `openExplorerUi` and `ExplorerUiEventsResult` -- no casts needed when comparing. The types also carry `EU_ITEM_PURCHASE` (7), and from SDK **7.35.2** `EU_SHOP` (8) and `EU_SHOP_NAMES` (9): the desktop explorer has these flows behind remote feature switches (item purchase still answered `REJECTED_FEATURE_DISABLED` to every call in 2026-11), and a client without the flow answers the same. Expect that answer and keep a fallback that always works (a web shop through `openExternalUrl`).

Reusable pattern with `EU_SETTINGS`: detect a low frame rate and offer a button that opens the settings panel, **optimize-scene** → *Low-FPS settings prompt*.

### openExplorerUiAndWait -- Wait Until the Panel Closes

`openExplorerUiAndWait` (`@dcl/sdk/explorer-ui`, SDK **7.30.0+**) opens a panel and resolves when the player closes it. Use it when the scene continues only after the player is done (sent to the backpack to equip something, to the map to pick a destination). Same gesture rule: call it first inside the handler; the `await` on its result is fine because the panel is already requested. The module re-exports `ExplorerUi` and `OpenExplorerUiResult`, and the bare-enum overload `openExplorerUiAndWait(ExplorerUi.EU_MAP)` is equivalent to `{ ui: ExplorerUi.EU_MAP }`. Every lifecycle outcome resolves, but the promise **rejects** when the underlying `openExplorerUi` RPC throws or when an event cannot be matched to this call, so wrap it in `try` / `catch`: an unhandled rejection inside an `async` pointer callback is silent.

```typescript
import { openExplorerUiAndWait, ExplorerUi, OpenExplorerUiResult } from "@dcl/sdk/explorer-ui";
import { InputAction, pointerEventsSystem } from "@dcl/sdk/ecs";

pointerEventsSystem.onPointerDown(
  { entity: wardrobe, opts: { button: InputAction.IA_POINTER, hoverText: "Change outfit" } },
  async () => {
    try {
      const outcome = await openExplorerUiAndWait({ ui: ExplorerUi.EU_BACKPACK }, { timeoutMs: 60_000 });
      if (outcome.$case === "closed") startFashionShow();
      else if (outcome.$case === "notOpened") {
        // openResult is a numeric enum; index it for the name (e.g. REJECTED_FEATURE_DISABLED)
        showHint(`Backpack unavailable (${OpenExplorerUiResult[outcome.openResult]})`);
      }
    } catch (error) {
      console.error("openExplorerUiAndWait failed", error);
    }
  },
);
```

`outcome.$case`: `closed` (the panel this call opened was closed, the normal end), `notOpened` (nothing opened; `outcome.openResult` is the `OpenExplorerUiResult` reason, resolves immediately), `timedOut` (`timeoutMs` elapsed with the panel still open), `matched` (an `until` condition fired first; the panel may still be open). There is no default timeout: a panel can stay open for minutes, so pass `timeoutMs` whenever the scene must move on regardless. `until` / `collect` options and event channels: `{baseDir}/references/runtime-apis.md` → openExplorerUiAndWait.

### ExplorerUiEventsResult -- Follow the Panels Your Scene Opened

`ExplorerUiEventsResult` is a grow-only value set (APPEND semantics) on `engine.RootEntity`. **It carries only panels your own scene opened** with `openExplorerUi` / `openExplorerUiAndWait`: one `opened` entry when the panel appears, one `closed` when it goes away (the player's *Esc* included). A panel the player opens from the Explorer's own menus produces no entry, so a scene that never calls `openExplorerUi` never sees one: this is not a scene-wide view of the Explorer UI.

**`get()` returns the whole accumulated set (up to the 100 most recent), not what arrived since the last frame.** A system that iterates it blindly re-handles every past event on every tick. Keep a watermark on `timestamp`, or use `onChange`, which runs once per new entry:

```typescript
import { engine, ExplorerUiEventsResult, ExplorerUi } from "@dcl/sdk/ecs";

let lastHandledTick = -1;
engine.addSystem(() => {
  if (!ExplorerUiEventsResult.has(engine.RootEntity)) return; // grow-only set: no getOrNull
  const results = ExplorerUiEventsResult.get(engine.RootEntity);
  let newestTick = lastHandledTick;
  for (const entry of results.values()) {
    if (entry.timestamp <= lastHandledTick) continue; // already handled
    if (entry.timestamp > newestTick) newestTick = entry.timestamp;
    if (entry.ui === ExplorerUi.EU_MAP && entry.event?.$case === "closed") onMapClosed();
  }
  lastHandledTick = newestTick; // after the loop, so several entries on one tick are all handled
});
```

Each entry has: `ui` (`ExplorerUi` enum), `timestamp` (the scene tick it happened on), `requestId` (the `requestId` your `openExplorerUi` call passed, `0` when it passed none; tells several calls in flight apart), `event` (oneof: `{ $case: 'opened' }` or `{ $case: 'closed' }`). Component id 1220. Test scene with every verdict, the gesture gate, a panel already open, `requestId` correlation and each `openExplorerUiAndWait` outcome: [sdk7-test-scenes `80,-6-explorer-ui-events`](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/80,-6-explorer-ui-events).

## Timers

**Always use the engine-bound `timers` object from `@dcl/sdk/ecs`** (`timers.setTimeout`, `timers.setInterval`). QuickJS also exposes the JS-standard globals, but they are not bound to the scene's engine.

```typescript
import { timers } from "@dcl/sdk/ecs";

const timeoutId = timers.setTimeout(() => console.log("delayed"), 2000);
timers.clearTimeout(timeoutId);

const intervalId = timers.setInterval(() => console.log("tick"), 1000);
timers.clearInterval(intervalId);
```

The signatures match the JS-standard timers:

```ts
timers.setTimeout(callback: () => void, ms: number): number
timers.clearTimeout(timerId: number): void
timers.setInterval(callback: () => void, ms: number): number
timers.clearInterval(timerId: number): void
```

**Argument order is `(callback, ms)`**, as in standard JS.

**Timer error handling:** if a timer callback throws, subsequent timers still measure correctly. The SDK clears the internal timing context via `try/finally` so a thrown exception in one callback does not corrupt elapsed-time tracking for later timers.

For a custom engine instance, use `createTimers(engineInstance)` from `@dcl/sdk/ecs` to get a `Timers` object scoped to that engine.

**Timers that end with a level or round.** Keep each round's timer ids in a set and clear them all on teardown: timers are not tied to entities. (`pointerEventsSystem` and `triggerAreaEventsSystem` drop an entity's handlers once it is removed, so only handlers on entities that outlive the round need removing.) A hand-rolled `dt` queue for this must iterate the live `Map`, as the SDK's does, or check the timer still exists before calling it: looping over a copy (`[...timers]`) calls a timer that an earlier callback in the same frame cleared, possibly after the round was torn down. Parent everything a round spawns, short-lived effects too, under one root entity and remove it with `removeEntityWithChildren`, so an effect whose removal timer was cleared does not leak. When a mode also adds systems and cleanups (a level, a minigame, a menu scene), give it a **mode scope**: a thin wrapper over `engine` whose `addEntity` and `addSystem` record what they create, so one `unmount()` removes the mode's systems, runs its cleanups and removes its entities, and a system of an unmounted mode returns at once even before it is removed. Gameplay events that must pause with the game, replay the same way every run and die with the attack that queued them go on a **game-time job queue**, advanced by the game's own clock, rather than on `timers`. Both: `{baseDir}/references/mode-scope.md`.

**Callbacks vs per-frame state.** A one-shot or periodic **callback** (do X in 2 s, every 1 s) is `timers.setTimeout` / `setInterval`; `timers` is itself an engine system that accumulates `dt`, so it is already frame-synchronized. **Per-frame game state** you update or read every tick (a cooldown bar, regeneration, a countdown shown in UI) is a `dt` accumulator inside your own system:

```typescript
let cooldown = 0; // seconds left; a UI bar reads it every frame
engine.addSystem((dt: number) => {
  if (cooldown > 0) cooldown = Math.max(0, cooldown - dt);
});
```

**Timers and awaits outlive what they drive.** `engine.removeEntity` cancels no timer, and a pending `await` resumes after the feature is gone. Keep every timer id a feature creates and clear it in the feature's teardown, or have the callback re-check the state it was scheduled for. For an async loop (`await` a delay, spawn, repeat), capture a session number at the start, compare it after every `await` and return on a mismatch; `stop()` just increments the number:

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

**A game made of stages** (intro, round, results) runs as one system that calls `steps[current].update(dt)`; pause the whole game with a flag that system checks first (removing it from a callback skips another system that tick: *Adding and removing systems mid-tick*). Apply the same counter to stages: increment a generation number on every stage change and every stop, have each timer or promise callback capture it at creation and do nothing if it has changed, so a timer from an earlier stage cannot act on the next one. A step that finishes itself mid-update returns right after, so the rest of its update does not run on a stage that has ended.

The `dt` passed to systems (and so to `timers`) is capped at 0.1 s. A long frame (asset load, hitch) advances a `dt` sum by only 0.1 s, so the sum falls behind wall time. Anything that must stay in step with audio or real time computes elapsed time from `Date.now()`, anchored at its start event.

## Component.onChange() Listener

React to component changes on any entity:

```typescript
Transform.onChange(engine.PlayerEntity, (newValue) => {
  if (newValue) {
    console.log("Player moved to", newValue.position);
  }
});
```

### Writes leave once per tick

A component goes out (to the renderer and, if synced, to other players) as the value it holds at the end of the tick. A write through `getMutable` is not sent at all when its bytes equal what was last sent; `createOrReplace` and the helpers built on it (`MeshRenderer.setBox`, `Material.setPbrMaterial`, …) always send (**optimize-scene** → *Write Components Only When the Value Changes*). So two writes in one tick collapse into the last one: writing `stopped` then `playing` on something already playing sends nothing and restarts nothing. Split them across ticks (write the first, then the second from a system or a short timer on a later tick), or use a helper built for it (`AudioSource.playSound`, **audio-video**).

## Entity Removal

### engine.removeEntity(entity): boolean

Removes all components from an entity and releases its id for reuse. Returns `boolean` (`@dcl/sdk` 7.27.0+; earlier SDKs return `void` and can purge a live remote avatar's components):
- `true` — entity accepted; components purged, id released for recycling.
- `false` — entity refused; components **untouched**, id stays reserved. This happens for entity ids in the renderer-reserved range (avatar entities, numbers 3 through `reservedStaticEntities - 1` at any version). The three named static entities (`engine.RootEntity`, `engine.PlayerEntity`, `engine.CameraEntity`) are also reserved and never released, but their components **are** still purged (the renderer accepts scene deletes on those three).

**Gotcha — avatar entity collision:** `engine.removeEntity` refuses renderer-reserved ids, so it cannot purge a live remote player's avatar entity. Never call `removeEntity` on an entity returned by iterating `PlayerIdentityData` unless you specifically intend to clear a named static entity.

### removeEntityWithChildren

Recursively remove an entity and all its children — reach for this when cleaning up complex entity hierarchies:

```typescript
import { removeEntityWithChildren } from "@dcl/sdk/ecs";

removeEntityWithChildren(engine, parentEntity);
```

**Caveat — the tree is built from `Transform` only.** It collects the entities that carry a `Transform` and walks their `parent` fields; a root without `Transform` (one that holds only `AvatarAttach`, say) is not in that set, so the call removes **nothing**, the root and every child included. Give every grouping root an empty `Transform` (`Transform.create(root, {})`).

**Caveat — partial completion:** `removeEntityWithChildren` can complete only partially without reporting it. If a renderer-reserved node (e.g. an avatar entity) appears anywhere in the Transform tree, that node's removal is refused by `removeEntity` while its descendants are still removed, leaving the surviving node's `Transform.parent` pointing at a removed entity. This is reachable only if a scene parents a reserved entity under a scene entity. The function returns `void` — there is no per-node result.

## Portable Experiences

Spawning, listing and killing portable experiences from a scene (`~system/PortableExperiences`, keyed by `ens` / `pid`, never `urn`), and the host scene's `featureToggles.portableExperiences`: `{baseDir}/references/runtime-apis.md` → Portable Experiences. Building one that runs while a wearable is equipped: **smart-wearables**.

## Testing Framework

Writing scene tests with `@dcl/sdk/testing` (generator tests, the four assertions, where tests run), and testing game rules in plain Node without a preview: `{baseDir}/references/testing.md`.

## Logging

Only `console.log()` and `console.error()` are declared in the runtime — `console.warn()`, `.info()`, `.debug()`, `.trace()` are NOT available.

## Example scenes

Engine-team test scenes exercising these APIs against the real runtime:

- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/66,6-signed-fetch — `signedFetch` on click; reads `response.ok`/`.status`/`.body`, inspects the auto-added signed headers.
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/2,0-skybox-scene-json — `executeTask` + `getSceneInformation({})` reading the scene's own `scene.json` at runtime: `JSON.parse(sceneInfo.metadataJson)`, then walking `worldConfiguration.skyboxConfig` with a fallback to top-level `skyboxConfig`. The sibling https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/3,0-skybox-world-json is the same code against a `worldConfiguration` deployment.
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/80,-4-restricted-actions — every RestrictedAction via UI buttons: `movePlayerTo` (with `cameraTarget` and `avatarTarget`), `teleportTo`, `triggerEmote`, `triggerSceneEmote`, `openExternalUrl`, `openNftDialog`, `changeRealm` (with and without `message`).
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/8,8-portable-experience — `spawn({ ens })` / `kill({ pid })` from the spawn response; host `scene.json` has `portableExperiences: "enabled"`.
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/8,9-portable-experience-disabled — same, but host `scene.json` sets `portableExperiences: "disabled"` (spawn suppressed).
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/8,7-portable-experience-hide-ui — host `scene.json` sets `portableExperiences: "hideUi"` (PX run, their UI hidden).

`setCommunicationsAdapter`, `teleportTo({ realm })` details, `openExplorerUiAndWait` `until` / `collect` options and extra `executeTask` variants (error handling, sequential): `{baseDir}/references/runtime-apis.md`.
