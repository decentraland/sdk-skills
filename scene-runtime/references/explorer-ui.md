# Explorer panels: openExplorerUi, openExplorerUiAndWait, ExplorerUiEventsResult

`SKILL.md` → *openExplorerUi* has the basic call. Test scene with every verdict, the gesture gate, a panel already open, `requestId` correlation and each `openExplorerUiAndWait` outcome: [sdk7-test-scenes `80,-6-explorer-ui-events`](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/80,-6-explorer-ui-events).

## Result: `OpenExplorerUiResult`

`openExplorerUi` resolves to `{ openResult }` (enum from `~system/RestrictedActions`; a logged result prints as the number):

| Value | Meaning |
|---|---|
| `UNSPECIFIED` (0) | Default |
| `OPENED` (1) | Success |
| `WAS_ALREADY_OPEN` (2) | Another panel is on screen. The fullscreen panels share one slot and the player may have opened that one by hand, so this is a normal outcome, not a bug |
| `REJECTED_NOT_CURRENT_SCENE` (3) | The player is not in this scene |
| `REJECTED_FEATURE_DISABLED` (4) | The client has that panel turned off, or the `ui` value is not a panel it knows |
| `REJECTED_NO_USER_GESTURE` (5) | Not called from a player interaction |

**The mobile app has no `openExplorerUi`** (app 1.16.6, checked 2026-12), so on a phone the call throws and `openExplorerUiAndWait` rejects: no result comes back. Catch it and show the same fallback as for a panel that did not open, or the button does nothing for mobile players.

## What counts as a gesture

- a click on a 3D entity (`pointerEventsSystem.onPointerDown` / `onPointerUp`);
- a click on scene UI (`onMouseDown` / `onMouseUp`);
- a pointer click with nothing under the cursor (`inputSystem.isTriggered(InputAction.IA_POINTER, PointerEventType.PET_DOWN)`);
- an activation button (`E`, `F`, `1`-`4`: `IA_PRIMARY`, `IA_SECONDARY`, `IA_ACTION_3`-`IA_ACTION_6`) read with `inputSystem.isTriggered` on `PET_DOWN` / `PET_UP`.

Hover, movement keys, `main()`, timers and trigger areas are not gestures. The window is the gesture's tick plus one: an `await` on a fetch, a timer or another restricted action before the call pushes it outside.

## Panels: `ExplorerUi`

From `@dcl/sdk/ecs`, the same enum in `ExplorerUiEventsResult`: `EU_SETTINGS` (0), `EU_MAP` (1), `EU_BACKPACK` (2), `EU_CAMERA_REEL` (3), `EU_COMMUNITIES` (4), `EU_PLACES` (5), `EU_EVENTS` (6).

`EU_SHOP` (8) opens the in-game Shop and `EU_SHOP_NAMES` (9) its Names section, where the player claims a NAME (SDK **7.35.2+**). The scene is not told what was bought there.

`EU_ITEM_PURCHASE` (7) opens the purchase confirmation for one Wearable or Emote, paid with Credits: *Sell a Wearable or Emote* below.

**In local preview the desktop client answers `REJECTED_FEATURE_DISABLED` to all three**, because these features are switched on for the live client only. Test them in the published scene, and keep a fallback for clients without them (a Marketplace link through `openExternalUrl`).

## Sell a Wearable or Emote (`EU_ITEM_PURCHASE`)

Pass only the item's urn: the Explorer looks up the price and handles the payment. **Purchases are real** and spend the player's Credits. Same gesture rule as every panel.

```typescript
import { ExplorerUi, ItemPurchase, OpenExplorerUiResult, openExplorerUiAndWait } from "@dcl/sdk/explorer-ui";
import { InputAction, pointerEventsSystem } from "@dcl/sdk/ecs";

// urn:decentraland:matic:collections-v2:<contract>:<itemId>
const ITEM_URN = "urn:decentraland:matic:collections-v2:0x1234567890abcdef1234567890abcdef12345678:0";

pointerEventsSystem.onPointerDown(
  { entity: shopCounter, opts: { button: InputAction.IA_POINTER, hoverText: "Buy" } },
  async () => {
    let outcome;
    try {
      outcome = await openExplorerUiAndWait(
        { ui: ExplorerUi.EU_ITEM_PURCHASE, itemPurchase: { urn: ITEM_URN } },
        { collect: [ItemPurchase], timeoutMs: 600_000 },
      );
    } catch (error) {
      // Every mobile player lands here: the mobile app has no openExplorerUi
      console.error("purchase panel unavailable", error);
      showMarketplaceLink(); // openExternalUrl to the item's Marketplace page
      return;
    }
    if (outcome.$case === "notOpened") {
      // Already open (a double click): leave the live purchase alone
      if (outcome.openResult !== OpenExplorerUiResult.WAS_ALREADY_OPEN) showMarketplaceLink();
      return;
    }
    const status = outcome.events.find((e) => e.channel === "itemPurchase")?.event.status?.$case;
    if (status === "purchased") giveThankYouEffect();
    else if (status === "failed") showHint("The purchase didn't go through"); // the client may show nothing
  },
);
```

- **The mobile app has none of these three panels**: there the Marketplace link is the only way to buy, so never leave it out.

- The item must be on **primary sale** (sold by its creator). A secondary listing, an unlisted item or a malformed urn reports `failed` with nothing shown to the player.
- `status.$case` is `purchased`, `dismissed` or `failed`. `dismissed` does not prove nothing was bought: a purchase still processing when the player closes the window reports it too.
- The confirmation has its own slot, shared by all scenes, so it can open while a fullscreen panel is up.
- The result is known only to the client. Before granting anything of value, check ownership on a server (**authoritative-server** → *Never trust the client*).
- Without the helper, read the grow-only `ExplorerItemPurchaseResult` on `engine.RootEntity` like `ExplorerUiEventsResult` below. Test scene: [`79,-5-item-purchase`](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/79,-5-item-purchase).

## openExplorerUiAndWait -- Wait Until the Panel Closes

`openExplorerUiAndWait` (`@dcl/sdk/explorer-ui`, SDK **7.30.0+**) opens a panel and resolves when the player closes it. Use it when the scene continues only after the player is done (sent to the backpack to equip something, to the map to pick a destination). Same gesture rule: call it first inside the handler; the `await` on its result is fine because the panel is already requested. Wrap it in `try` / `catch`: an unhandled rejection inside an `async` pointer callback is silent.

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
      showHint("Open the backpack from the menu"); // the mobile app has no openExplorerUi
    }
  },
);
```

`outcome.$case`:

- `closed`: the panel this call opened was closed, the normal end;
- `notOpened`: nothing opened, resolves immediately; `outcome.openResult` is the reason;
- `timedOut`: `timeoutMs` elapsed with the panel still open. There is no default timeout and a panel can stay open for minutes, so pass `timeoutMs` whenever the scene must move on regardless;
- `matched`: an `until` condition fired first; the panel may still be open.

The promise rejects when the `openExplorerUi` RPC throws, when a channel name is reused with a different component, or when an event carries no `requestId` and nothing else identifies its call (an explorer that does not echo `requestId` combined with a panel that can share the screen with another one).

### `until` and `collect`

```typescript
openExplorerUiAndWait<const C extends readonly AnyChannel[] = []>(request: OpenExplorerUiRequest, options?: WaitOptions<C>): Promise<WaitOutcome<C>>
openExplorerUiAndWait(ui: Exclude<ExplorerUi, ExplorerUi.EU_ITEM_PURCHASE>): Promise<WaitOutcome<[]>>   // bare-enum overload, no options

type OpenExplorerUiRequest =
  | { ui: Exclude<ExplorerUi, ExplorerUi.EU_ITEM_PURCHASE>; itemPurchase?: undefined }
  | { ui: ExplorerUi.EU_ITEM_PURCHASE; itemPurchase: { urn: string } }
type StopCondition = AnyChannel | Variant
type WaitOptions<C> = {
  timeoutMs?: number
  until?: StopCondition          // stop early when an event arrives on this channel (or this $case of it)
  collect?: C                    // channels whose events are returned in outcome.events; default none
}
```

Channels are exported by `@dcl/sdk/explorer-ui`:

- `ExplorerUiEvents`: the `opened` / `closed` entries that belong to the panel **this call opened**, correlated by `requestId`. Events of other panels and of other calls are dropped, so `until` cannot watch other panels.
- `ItemPurchase`: events of an `EU_ITEM_PURCHASE` call.
- `variant(channel, '$case')` narrows a channel to one case.
- `channel(name, component)` wraps any grow-only component whose entries carry `timestamp` and `requestId`, for a result component the SDK ships no channel for. The name must be unique within the scene.

The panel closing always ends the wait as `closed`, even when `until` is set; `until` firing first ends it as `matched`. `outcome.events` (on `closed`, `matched` and `timedOut`) holds everything collected, each as `{ channel, event }`; the matching event is included only when its channel is also listed in `collect`.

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

## ExplorerUiEventsResult -- Follow the Panels Your Scene Opened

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

Each entry has: `ui` (`ExplorerUi` enum), `timestamp` (the scene tick it happened on), `requestId` (the `requestId` your `openExplorerUi` call passed, `0` when it passed none; tells several calls in flight apart), `event` (oneof: `{ $case: 'opened' }` or `{ $case: 'closed' }`). Component id 1220.
