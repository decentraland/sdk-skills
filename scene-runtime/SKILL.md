---
name: scene-runtime
description: "Runtime APIs for Decentraland SDK7 scenes: async tasks, HTTP and signed requests (fetch/signedFetch), WebSocket, timers, realm and scene metadata, restricted actions (teleport to a scene or realm, external URLs, NFT dialog, Explorer panels, clipboard), portable experiences, system order and tick rate, scene tests, entity removal."
---

# Scene Runtime APIs

## Async Tasks

Scenes run in a single-threaded, sandboxed JS runtime with no Node.js APIs (`fs`, `http`, `path`, `process`). Wrap any async work in `executeTask()` (or an async function) — bare promises are silently dropped:

```typescript
import { executeTask } from "@dcl/sdk/ecs";

executeTask(async () => {
  const res = await fetch("https://api.example.com/data");
  const data = await res.json();
  console.log(data);
});
```

**A throw in `main()` costs everything after it.** The SDK's startup catches the exception (or the rejected promise of an `async main`) and only logs it, so the scene keeps running with half its setup done and nothing obviously wrong on screen. Run each optional feature's setup in its own `try/catch` that logs the feature's name, and put essentials before decorations.

**A system that throws every frame stops the whole scene in under a second.** The Explorer tolerates 30 JavaScript exceptions per rolling minute; the 31st puts the scene in the `JavaScriptError` state and it stops ticking (engine-side exceptions get 3). Write a helper your systems use (`addGuardedSystem(name, fn)`) instead of reassigning `engine.addSystem`: it wraps the body in `try/catch`, logs the first failure with the system's name and counts the repeats. Keep the count visible in preview, or the catch hides a broken feature for the rest of the session.

**A scene reload starts from nothing.** A hot reload on save, the explorer's reload command or MCP `reload_scene` starts a fresh JavaScript context that runs `main()` again: no module-level or `static` state survives. State that must outlive a reload lives on a server (**authoritative-server** → Storage, or your own backend).

## HTTP: fetch & signedFetch

**Everything in the scene bundle is public**, constants and "server" files included: an API key or campaign key in scene code can be read by anyone and used on their own schedule. Keep secrets on a server (**authoritative-server** → *Environment Variables*, or your own backend reached with `signedFetch`).

**Plain `fetch`** works for public APIs, but it is the runtime's own, not the browser's: the request `body` is a string, and the `Response` has only `json()` and `text()`, readable once, with no `arrayBuffer()`, `blob()` or stream. A scene cannot read binary data (image bytes, texture pixels): compute image-derived values on a server or at build time and fetch them as JSON.

**On the desktop client a `fetch` body must be JSON text.** The client runs `JSON.parse` on `init.body` and re-serializes the result (mobile and the Bevy runtimes send the string unchanged):

- a JSON body arrives re-formatted (integers past 2^53 lose precision);
- any other text (form-encoded, plain) rejects with a `SyntaxError` before a request is made: send it with `signedFetch`, which passes the string as given;
- the parsed object replaces `body` on the `init` you passed, so reusing one `init` object for a retry fails the same way. Build a fresh `init` per call.

**`signedFetch`** proves the player's identity to your backend:

```typescript
import { executeTask } from "@dcl/sdk/ecs";
import { signedFetch } from "~system/SignedFetch";

executeTask(async () => {
  try {
    const res = await signedFetch({
      url: "https://your-server.com/api",
      init: {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      },
    });
    if (!res.ok) {
      console.error("HTTP error:", res.status, res.statusText);
      return;
    }
    const result = JSON.parse(res.body); // body is a string: there is no .json()
  } catch (error) {
    console.error("Request failed:", error);
  }
});
```

It returns `{ ok, status, statusText, headers, body }`. The signed identity headers are added automatically; your backend verifies them per ADR-44.

When a library manages its own fetch, get only the signed headers: `const { headers } = await getHeaders({ url })`, also from `~system/SignedFetch`. For a POST, pass the same `init` (method and body) you will send.

> **Permission**: a scene needs none; scenes and portable experiences run with every permission granted. Only a **smart wearable** must declare `"USE_FETCH"` for `fetch` (and `"USE_WEBSOCKET"` for sockets) in `requiredPermissions`, or the call fails with `Fetch API: permission denied`; `signedFetch` is gated by no permission (**smart-wearables** → Permissions). `fetch` and `signedFetch` need no prior player interaction.

### Your own backend: what to check besides the signature

The signature proves *who* signed, not *for which scene*: any scene or smart wearable the player visits can sign headers for your URL, with no prompt, and send them. So the backend also checks the signed metadata: the scene id, the body hash (`metadata.hashPayload`, absent on phones), the time and replays, and takes the player's identity from the headers only, never from the body. **Read `{baseDir}/references/your-own-backend.md` before writing or reviewing an endpoint that a scene calls**: each check, what the desktop and mobile clients sign differently, and how to roll it out without locking players out.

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

`realm.realmInfo.baseUrl` is the realm the client entered through, which can be a gateway or realm-provider URL rather than a catalyst. Don't pass it where a catalyst or content-server URL is expected (a reward API refused it on a World and for some Genesis City players); for profiles use `peer.decentraland.org` (**player-avatar** → profile fetch).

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

Frame-level timing plus scene visibility, on `engine.RootEntity`. Always read it with `getOrNull`: it may not exist on the very first frames.

| Field | Type | Description |
|---|---|---|
| `frameNumber` | `number` | Frame counter of the engine |
| `tickNumber` | `number` | Tick counter of the scene (per ADR-148) |
| `totalRuntime` | `number` | Total runtime of this scene in seconds |
| `sceneHidden` | `boolean` | `true` while the Explorer's loading screen covers the scene. The map, backpack, settings and camera reel don't change it. Default `false` |

### Detecting when the loading screen fades out

`sceneHidden` flipping to `false` is **the only signal a scene gets for the first moment the player actually sees it**; a delay, a frame counter or `totalRuntime` is guesswork, since loading time varies per player and machine. Use it to hold back anything the player is meant to witness: intro cinematics, welcome sounds/VO, an opening tween, a title UI, an analytics event.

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

The scene keeps ticking normally while hidden: use the flag only to time presentation, not to gate scene logic. End the system with a one-shot variable, as `revealed` in the sample, or with a deferred `removeSystem` (*Adding and removing systems mid-tick*); otherwise it re-runs every frame.

## System Execution Order & Priority

`engine.addSystem(fn, priority?, name?)` runs `fn(dt)` every frame. The `priority` parameter controls **when** in the frame it runs relative to other systems.

**Tick rate = render frame rate, for the scene the player stands in.** At 60 FPS its systems run 60 times a second (`dt` ≈ 1/60), with no 30-tick cap. Every other loaded scene, and every portable experience, ticks at the slower rate of its distance partition. So scale every gradual change by `dt`, and measure frame rate with `EngineInfo.frameNumber` over `totalRuntime`, never by counting your own ticks, which reads low in a portable experience and in any scene the player is not standing in (**optimize-scene** → *Low-FPS settings prompt*).

A tick can also take longer than a frame: after an overlong tick the desktop client starts the next one right away, so one tick can span several render frames. A value the renderer rewrites every frame, such as `PrimaryPointerInfo.screenDelta`, then holds only the last frame's movement and the earlier frames' movement is lost. Scale such a per-frame delta by the change in `EngineInfo.frameNumber` since the previous tick (**advanced-input** → *Field details*).

**HIGHER priority number = runs EARLIER in the frame** (systems sort descending), the opposite of Unity/Godot. "Make this run first" means a **large** number; a system with priority `1` runs almost last.

```typescript
engine.addSystem(earlySystem, 1000000);  // runs before regular systems
engine.addSystem(regularSystem);          // default priority: 100000
engine.addSystem(lateSystem, 10);         // runs after regular systems
```

- The UI renderer of `@dcl/react-ecs` runs at `100000` (and a UI-scale system at `100001`), alongside or just before default-priority systems. Scripts default to `0`, after them.
- Physics libraries (e.g. cannon.js) stepped inside a system's `update(dt)` obey the same rule — there is no separate physics loop. Give the physics-stepping system a high priority if other systems must read post-step state the same frame.
- Systems with the **same** priority currently run in insertion order, but the engine does not guarantee a stable tie-break. Do not rely on ordering between equal-priority systems.
- Removing systems by name, and one shared system that adds itself on first use and removes itself when idle: **optimize-scene** → *Remove Systems When Not Needed*. Delays are `timers` (*Timers*), not a system per delay.
- **Look up a fixed entity once, not every frame.** `[...engine.getEntitiesWith(X)][0]` walks every entity holding `X` and builds an array, and `getEntityOrNullByName` / `getEntitiesByTag` scan every named or tagged entity. For an entity that never changes (the arena, the scoreboard, a composite prop), resolve it in `main()` or on first use and keep it in a variable; query per frame only for sets that change.
- **The UI render callback is not a system to put logic in.** `setUiRenderer`'s function runs every frame but has no `dt`: advance game state, timers and randomness in your systems and let the UI only read (**build-ui** → `references/coded-ui.md` → State management).

### Adding and removing systems mid-tick

The engine loops over the live system array, and `addSystem` / `removeSystem` change that same array at once. So, while systems are running:

- **Removing a system that already ran this tick (itself included) makes the next system skip this tick.** A self-removing one-shot system therefore drops one frame of whatever runs after it, and a skipped system that reads per-frame input (`inputSystem.isTriggered`, `getInputCommand`) loses that frame's press for good.
- **Adding a system with a higher priority than the one running re-runs the running system** in the same tick; the new one first runs next tick. A lower or equal priority one runs later in this tick.

Every SDK callback (pointer events, trigger areas, raycasts, tween ends) is called from inside a system, so the same holds for an `addSystem` / `removeSystem` there. `main()` and `timers` callbacks are the safe places: both run ahead of every scene system (priorities `Infinity` and `Number.MAX_SAFE_INTEGER`).

To end a system from inside itself or from a callback, either keep it and return early on a flag (a permanent idle system costs one function call per frame), or defer the change:

```typescript
import { engine, timers } from '@dcl/sdk/ecs'

/** Removes `system` at the start of the next tick, before it would run again. */
export function endSystem(system: string | ((dt: number) => void)) {
  timers.setTimeout(() => engine.removeSystem(system), 0)
}
```

## Restricted Actions

They run only while the player is inside the scene. `openExplorerUi` and `openExplorerUiAndWait` also need a fresh player gesture (below); `openExternalUrl`, `teleportTo`, `changeRealm` and `openNftDialog` ask the player to confirm first. Player movement and emotes (`movePlayerTo`, `triggerEmote`, `triggerSceneEmote`, `stopEmote`): **player-avatar**. Import from `~system/RestrictedActions`:

```typescript
import {
  teleportTo,
  changeRealm,
  openExternalUrl,
  openNftDialog,
  copyToClipboard,
} from "~system/RestrictedActions";

// Teleport to coordinates in Genesis City
teleportTo({ worldCoordinates: { x: 50, y: 70 } });

// Teleport into another realm / World (@dcl/sdk 7.28.0+). `realm` takes a World
// name or a realm URL; the client does a FULL RECONNECT, then lands on the parcel.
teleportTo({ realm: "foo.dcl.eth", worldCoordinates: { x: 0, y: 0 } });

// Omit worldCoordinates to land on that realm's default spawn.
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

// [DEPRECATED] use teleportTo({ realm }) instead. `message` (optional) sets the prompt text.
changeRealm({ realm: "other-realm.dcl.eth", message: "Join this realm?" });
```

### `changeRealm` is `[DEPRECATED]` — prefer `teleportTo({ realm })`

`changeRealm` resolves when the request is *accepted*, not when the new realm is *live*, so `changeRealm(...)` followed by `teleportTo(coords)` lands on the parcel in the **old** realm. Use one `teleportTo({ realm, worldCoordinates })` call. `changeRealm` still works; it is the only one that sets custom prompt text (`message`). Full `teleportTo` signature and `spawnPoint` rules, and `setCommunicationsAdapter` (custom comms): `{baseDir}/references/runtime-apis.md`.

### openExplorerUi -- Open Explorer Panels

Opens a fullscreen explorer panel (map, backpack, settings, places…) from scene code. The call must land in the tick of a **player gesture** (a click or an activation button, not hover, a timer, `main()` or a trigger area) or the next one, otherwise it returns `REJECTED_NO_USER_GESTURE`. So call it **first** inside the handler: an `await` before it pushes the call outside the window.

```typescript
import { openExplorerUi, OpenExplorerUiResult } from "~system/RestrictedActions";
import { ExplorerUi, InputAction, pointerEventsSystem } from "@dcl/sdk/ecs";

pointerEventsSystem.onPointerDown(
  { entity: placesSign, opts: { button: InputAction.IA_POINTER, hoverText: "Places" } },
  async () => {
    try {
      const { openResult } = await openExplorerUi({ ui: ExplorerUi.EU_PLACES });
      if (openResult === OpenExplorerUiResult.OPENED) return;
    } catch {
      // the mobile app has no openExplorerUi, so the call throws there
    }
    showHint("Open Places from the menu to find more scenes"); // your own UI fallback
  },
);
```

Treat only `OPENED` as success: on anything else (another panel already on screen is a normal case, and on mobile the call always throws), show the information another way or tell the player what to open.

Read `{baseDir}/references/explorer-ui.md` for the panel and result enums, exactly what counts as a gesture, *openExplorerUiAndWait -- Wait Until the Panel Closes* (`@dcl/sdk/explorer-ui`: continue the scene after the player is done), and `ExplorerUiEventsResult` (follow the panels your scene opened). It also covers opening the in-game Shop and selling a Wearable or Emote for Credits (`EU_ITEM_PURCHASE`). To offer the settings panel on a low frame rate: **optimize-scene** → *Low-FPS settings prompt*.

## Timers

**Always use the engine-bound `timers` object from `@dcl/sdk/ecs`**; the JS-standard globals differ between clients. Signatures and argument order `(callback, ms)` match the standard ones:

```typescript
import { timers } from "@dcl/sdk/ecs";

const timeoutId = timers.setTimeout(() => console.log("delayed"), 2000);
timers.clearTimeout(timeoutId);

const intervalId = timers.setInterval(() => console.log("tick"), 1000);
timers.clearInterval(intervalId);
```

- **Callbacks vs per-frame state.** A one-shot or periodic **callback** (do X in 2 s, every 1 s) is a timer; `timers` is itself an engine system that accumulates `dt`, so it is already frame-synchronized. **Per-frame game state** you update or read every tick (a cooldown bar, regeneration, a countdown shown in UI) is a `dt` accumulator inside your own system: `cooldown = Math.max(0, cooldown - dt)`.
- **`dt` is capped at 0.1 s**, for systems and so for `timers`. A long frame (asset load, hitch) advances a `dt` sum by only 0.1 s, so the sum falls behind wall time. Anything that must stay in step with audio or real time computes elapsed time from `Date.now()`, anchored at its start event.
- **Timers and awaits outlive what they drive.** `engine.removeEntity` cancels no timer, and a pending `await` resumes after the feature is gone. Keep every timer id a feature or round creates and clear it in the teardown, or have the callback re-check the state it was scheduled for.
- A timer callback that throws does not corrupt elapsed-time tracking for later timers.
- For a custom engine instance, `createTimers(engineInstance)` from `@dcl/sdk/ecs` returns a `Timers` object scoped to that engine.

Read `{baseDir}/references/mode-scope.md` when the scene has rounds, levels, stages or async spawn loops (what to clear on teardown, and how a late callback knows it is stale), when a mode adds systems and cleanups (a **mode scope**), or when gameplay events must pause with the game or die with the attack that queued them (a **game-time job queue**).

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

Never call `removeEntity` on an entity returned by iterating `PlayerIdentityData` unless you specifically intend to clear a named static entity.

### removeEntityWithChildren

Removes an entity and all its children:

```typescript
import { removeEntityWithChildren } from "@dcl/sdk/ecs";

removeEntityWithChildren(engine, parentEntity);
```

**Caveat — the tree is built from `Transform` only.** It collects the entities that carry a `Transform` and walks their `parent` fields; a root without `Transform` (one that holds only `AvatarAttach`, say) is not in that set, so the call removes **nothing**, the root and every child included. Give every grouping root an empty `Transform` (`Transform.create(root, {})`).

**Caveat — partial completion:** if a scene parents a renderer-reserved entity (e.g. an avatar) under a scene entity, that node's removal is refused while its descendants are still removed, leaving its `Transform.parent` pointing at a removed entity. The function returns `void`, so nothing reports it.

## Portable Experiences

Spawning, listing and killing portable experiences from a scene (`~system/PortableExperiences`, keyed by `ens` / `pid`, never `urn`), and the host scene's `featureToggles.portableExperiences`: `{baseDir}/references/runtime-apis.md` → Portable Experiences. Building one that runs while a wearable is equipped: **smart-wearables**.

## Testing Framework

Writing scene tests with `@dcl/sdk/testing` (generator tests, the four assertions, where tests run), and testing game rules in plain Node without a preview: `{baseDir}/references/testing.md`.

## Logging

Use only `console.log()` and `console.error()`: they are the two every client has, and `console.warn()` throws on desktop.

## Example scenes

- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/66,6-signed-fetch — `signedFetch` on click; reads `response.ok`/`.status`/`.body`, inspects the auto-added signed headers.
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/2,0-skybox-scene-json — `getSceneInformation({})` reading the scene's own `scene.json` at runtime: `worldConfiguration.skyboxConfig` with a fallback to top-level `skyboxConfig`. The sibling `3,0-skybox-world-json` runs the same code against a `worldConfiguration` deployment.
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/80,-4-restricted-actions — every RestrictedAction via UI buttons: `movePlayerTo` (with `cameraTarget` and `avatarTarget`), `teleportTo`, `triggerEmote`, `triggerSceneEmote`, `openExternalUrl`, `openNftDialog`, `changeRealm` (with and without `message`).
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/8,8-portable-experience — `spawn({ ens })` / `kill({ pid })` from the spawn response; host `scene.json` has `portableExperiences: "enabled"`.
  Siblings: `8,9-portable-experience-disabled` (`"disabled"`, spawn suppressed) and `8,7-portable-experience-hide-ui` (`"hideUi"`, PX run with their UI hidden).
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/80,-6-explorer-ui-events — `openExplorerUi`: every verdict, the gesture gate, `requestId` correlation and each `openExplorerUiAndWait` outcome.
