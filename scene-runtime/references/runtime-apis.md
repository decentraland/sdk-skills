# Runtime APIs Reference

Long-tail extensions to `scene-runtime/SKILL.md`. Core teaching (executeTask basics, the restricted-actions list + player-interaction rule, canonical action examples, realm/scene metadata) lives in the SKILL. This file holds additional variants, the restricted actions the SKILL imports but does not detail, and portable experiences.

## executeTask Variants

Basic usage is in SKILL.md. Additional patterns:

```typescript
import { executeTask } from '@dcl/sdk/ecs'

// With error handling
executeTask(async () => {
	try {
		const res = await fetch('https://api.example.com/data')
		if (!res.ok) throw new Error(`HTTP ${res.status}`)
		const data = await res.json()
		// Use data
	} catch (error) {
		console.error('Failed:', error)
	}
})

// Sequential async operations
executeTask(async () => {
	const config = await loadConfig()
	const data = await fetchData(config.apiUrl)
	initializeScene(data)
})
```

## Restricted Actions — extended

The full list, which actions need a player gesture (`openExplorerUi` and `openExplorerUiAndWait`) or a confirmation, and canonical examples (`teleportTo`, `openExternalUrl`, `openNftDialog`, `copyToClipboard`, `changeRealm`) are in SKILL.md → *Restricted Actions*. `movePlayerTo` and emotes live in **player-avatar**. Details below extend those.

### teleportTo — signature

```typescript
teleportTo({ worldCoordinates?: Vector2, realm?: string, spawnPoint?: string }): Promise<TeleportToResponse>
```

All fields optional (`@dcl/js-runtime` 7.28.0+; `spawnPoint` 7.36.0+). `realm` = World name (`foo.dcl.eth`) or realm URL; setting it shows the player a confirmation prompt (default text, not customizable), and on acceptance forces a full reconnect (even to the realm the player is already in), then lands on the parcel. `realm` with no `worldCoordinates` = that realm's default spawn; no `realm` = teleport within the current realm. `changeRealm` is `[DEPRECATED]` in favor of this — see SKILL.md for the race condition it fixes.

`spawnPoint` is the `name` of a `spawnPoints` entry in `scene.json` of the scene at that parcel, compared in lowercase; omitted or unknown = that scene's default spawn (protocol `restricted_actions.proto`). Only the Bevy web client reads it: the desktop client and the mobile app pass only coordinates and realm (unity-explorer `RestrictedActionsAPIWrapper.TeleportTo`, godot-explorer `RestrictedActions.js`), so their players land on the default spawn. On the Bevy client a name longer than 128 bytes does not fall back: the teleport fails with `spawn point name is longer than 128 bytes`.

### movePlayerTo, triggerEmote, triggerSceneEmote

Player movement and emotes, including the `_emote.glb` naming rule and the `src` path rule: **player-avatar** → *Teleporting the Player* and *Triggering Emotes*.

### setCommunicationsAdapter — custom comms

Change the scene's communication channel (imported in SKILL.md but not detailed there). Used for custom multiplayer infrastructure beyond the default CRDT sync:

```typescript
import { setCommunicationsAdapter } from '~system/RestrictedActions'
setCommunicationsAdapter({ connectionString: 'wss://custom-comms.example.com/room/my-scene' })
```

### openExplorerUiAndWait — `until` and `collect`

```typescript
openExplorerUiAndWait<const C extends readonly AnyChannel[] = []>(request: OpenExplorerUiRequest, options?: WaitOptions<C>): Promise<WaitOutcome<C>>
openExplorerUiAndWait(ui: Exclude<ExplorerUi, ExplorerUi.EU_ITEM_PURCHASE>): Promise<WaitOutcome<[]>>   // bare-enum overload, no options

type OpenExplorerUiRequest =
  | { ui: Exclude<ExplorerUi, ExplorerUi.EU_ITEM_PURCHASE>; itemPurchase?: undefined }
  | { ui: ExplorerUi.EU_ITEM_PURCHASE; itemPurchase: { urn: string } } // gated per client: SKILL.md → openExplorerUi
type StopCondition = AnyChannel | Variant
type WaitOptions<C> = {
  timeoutMs?: number
  until?: StopCondition          // stop early when an event arrives on this channel (or this $case of it)
  collect?: C                    // channels whose events are returned in outcome.events; default none
}
```

Channels are exported by `@dcl/sdk/explorer-ui`: `ExplorerUiEvents` (the `opened` / `closed` entries of `ExplorerUiEventsResult` that belong to the panel **this call opened**, correlated by `requestId`; events of other panels and of other calls are dropped, so `until` cannot watch other panels) and `ItemPurchase` (events of an `EU_ITEM_PURCHASE` call, which is gated per client: SKILL.md → openExplorerUi). `variant(channel, '$case')` narrows a channel to one case. `channel(name, component)` wraps any grow-only component whose entries carry `timestamp` and `requestId` into a channel, so a result component the SDK ships no channel for is usable in `collect` / `until` without waiting for an SDK release; the name must be unique within the scene. The panel closing always ends the wait as `closed`, even when `until` is set; `until` firing first ends it as `matched`. `outcome.events` (on `closed`, `matched` and `timedOut`) holds everything collected, each as `{ channel, event }`; the matching event is included only when its channel is also listed in `collect`.

The promise rejects (so wrap the call in `try` / `catch`) when the `openExplorerUi` RPC throws, when a channel name is reused with a different component, or when an event carries no `requestId` and nothing else identifies its call (an explorer that does not echo `requestId` combined with a panel that can share the screen with another one). Every lifecycle outcome, `notOpened` included, resolves.

```typescript
import { openExplorerUiAndWait, ExplorerUi, ExplorerUiEvents, variant } from "@dcl/sdk/explorer-ui";
import { InputAction, pointerEventsSystem } from "@dcl/sdk/ecs";

pointerEventsSystem.onPointerDown(
  { entity: mapKiosk, opts: { button: InputAction.IA_POINTER, hoverText: "Open map" } },
  async () => {
    try {
      // Resolve as soon as the map this call opened reports `opened`, instead of waiting for the close
      const outcome = await openExplorerUiAndWait(
        { ui: ExplorerUi.EU_MAP },
        { collect: [ExplorerUiEvents], until: variant(ExplorerUiEvents, "opened"), timeoutMs: 10_000 },
      );
      if (outcome.$case === "matched") {
        for (const { event } of outcome.events) console.log(event.ui, event.event?.$case);
      }
    } catch (error) {
      console.error("openExplorerUiAndWait failed", error);
    }
  },
);
```

## Portable Experiences

Scenes that persist across world navigation. Import from `~system/PortableExperiences`.

```typescript
import {
  spawn,
  kill,
  exit,
  getPortableExperiencesLoaded,
} from "~system/PortableExperiences";

// Spawn by ENS name (a deployed World) OR by pid. NOT by "urn".
const result = await spawn({ ens: "boedo.dcl.eth" });
// result: { pid, parentCid, name, ens }

// Kill a running one by its pid (from the spawn response). NOT by urn.
if (result.pid) await kill({ pid: result.pid });

// List currently loaded portable experiences
const { loaded } = await getPortableExperiencesLoaded({});

// Exit self (only if THIS scene IS a portable experience)
await exit({});
```

- `spawn({ ens?, pid? })` → `SpawnResponse { pid, parentCid, name, ens? }`. Field is `ens`/`pid`, **not `urn`**.
- `kill({ pid })` returns `{ status: boolean }`; `kill({ pid })` and `getPortableExperiencesLoaded({})` both key off `pid`, never `urn`.
- To build a portable experience that runs while a wearable is equipped, see the **smart-wearables** skill.
- The **host scene** must enable them in `scene.json`: `"featureToggles": { "portableExperiences": "enabled" }`. Values: `"enabled"` | `"disabled"` | `"hideUi"` (spawns PX but hides their UI). With `"disabled"`, `spawn()` is a no-op / rejected.
