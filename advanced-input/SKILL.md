---
name: advanced-input
description: System-level input polling, player movement control, platform and language detection, and mobile on-screen controls in Decentraland. Covers inputSystem, InputModifier, PointerLock, PrimaryPointerInfo, getPlatform/getPlayerLanguage, and TouchScreenControls. Use when the user wants continuous key polling, WASD-controlled entities, to freeze the player during a cutscene, FPS-style cursor lock, multi-key combo patterns, mobile-specific behavior, localized text in the player's language, or to hide/customize the mobile joystick, crosshair, or on-screen buttons. For event-driven clicks and hover on entities see add-interactivity.
---

# Advanced Input Handling in Decentraland

## Pointer Lock State

Detect whether the cursor is captured (first-person mode) or free:

```typescript
import { engine, PointerLock } from '@dcl/sdk/ecs'

function checkPointerLock() {
  const isLocked = PointerLock.get(engine.CameraEntity).isPointerLocked

  if (isLocked) {
    // Cursor is captured — player is in first-person control
  } else {
    // Cursor is free — player can click UI elements
  }
}

engine.addSystem(checkPointerLock)
```

### Requesting / releasing pointer lock (writable)

`PointerLock.isPointerLocked` is a plain writable boolean — a scene can request or release cursor capture by mutating it, from a click handler or a system:

```typescript
PointerLock.createOrReplace(engine.CameraEntity, { isPointerLocked: false })
// request lock (e.g. from a button)
PointerLock.getMutable(engine.CameraEntity).isPointerLocked = true
// release lock
PointerLock.getMutable(engine.CameraEntity).isPointerLocked = false
```

PITFALL: `getMutable(engine.CameraEntity)` throws if `PointerLock` was never created on the camera. Call `PointerLock.createOrReplace(engine.CameraEntity, { isPointerLocked: false })` once in `main()` before mutating. Writing `true` is a _request_; the client/player may still control actual capture (e.g. Esc unlocks).

### Desktop lock behaviour

- **Right-click releases the lock exactly like Esc**, and there is no right-click `InputAction` to tell the two apart (unity-explorer `DCLInput.inputactions`: the Camera map's `Unlock` action binds `<Mouse>/rightButton` and `<Keyboard>/escape`). An "unlocked means paused" design therefore opens the pause menu on every right-click; give pause its own key or UI button and treat an unlock as a prompt to click back in.
- **A left click on a free cursor still fires `IA_POINTER`**, including a click aimed at scene UI (observed 2026-11: clicking a UI music button spent ammo). On desktop, gate gameplay clicks on `PointerLock.get(engine.CameraEntity).isPointerLocked`; skip the gate on mobile (`isMobile()`), which has no cursor to lock.
- Writing `isPointerLocked = true` once from a system at round start (no click needed) locks the cursor (verified in-world).
- **Lock when the gameplay that needs it starts, release when it ends.** A first-person game played with a locked cursor locks as the game starts; an aiming mode inside a larger scene locks when the mode opens. Write `false` when it ends, restarts or the local player leaves (`onLeaveScene`). Never re-assert it from a system: a player who unlocked with Esc to use chat or the UI gets the cursor taken back. Lock again on their next deliberate action in the game (a click).

### Pointer Lock Change Detection

```typescript
PointerLock.onChange(engine.CameraEntity, (pointerLock) => {
  if (pointerLock?.isPointerLocked) {
    console.log('Cursor locked')
  } else {
    console.log('Cursor unlocked')
  }
})
```

## Cursor Position and World Ray

Get the cursor's screen position and the ray it casts into the 3D world:

```typescript
import { engine, PrimaryPointerInfo } from '@dcl/sdk/ecs'

function readPointer() {
  const pointerInfo = PrimaryPointerInfo.getOrNull(engine.RootEntity) // read-only: the renderer owns it
  if (!pointerInfo) return
  console.log('Cursor position:', pointerInfo.screenCoordinates)
  console.log('Cursor delta:', pointerInfo.screenDelta)
  console.log('World ray direction:', pointerInfo.worldRayDirection)
}

engine.addSystem(readPointer)
```

### Field details

- `screenCoordinates` _(optional Vector2)_ — cursor position in pixels. **Origin is the top-left corner of the screen** (positive Y = down — the same space as `UiCanvasInformation`). The values are real canvas pixels, while UI is laid out in virtual pixels: divide both by one scale factor, `Math.min(canvas.width / virtualWidth, canvas.height / virtualHeight)`, before using them as a UI `position` (**build-ui** → `references/coded-ui.md` → *Responsive sizing from UiCanvasInformation*). When the cursor is locked, freezes at the screen center.
- `screenDelta` _(optional Vector2)_ — how many pixels the mouse moved since the last frame. Positive `x` = right, positive `y` = down (same top-left origin as `screenCoordinates`), so moving the mouse *up* reports a **negative** `y`. **Keeps reporting raw mouse movement while the cursor is locked** — unlike `screenCoordinates` and `worldRayDirection`, which freeze at screen center. This makes `screenDelta` the only way to read mouse movement during pointer lock, and the correct input for mouselook / FPS camera controls (see the **camera-control** skill's mouselook pattern). **It holds the last render frame's movement only, not the movement since the scene's last tick.** The desktop client writes it every render frame and each write replaces the pending one (unity-explorer `PrimaryPointerInfoSystem.cs`, `OutgoingCRDTMessagesProvider.cs`), so when a tick runs longer than a frame, the earlier frames' movement is dropped and a mouselook or drag reads slow and uneven under load. Scale the delta by the frames that passed: the change in `EngineInfo.frameNumber` since the previous tick (clamped to a few frames). `screenDelta` is always 0 on mobile (no continuous cursor). `worldRayDirection` works on both platforms; on mobile `screenCoordinates` follows the touch only while a scene `VirtualCamera` is active and otherwise reports the crosshair's position (*Mobile considerations*).
- `worldRayDirection` _(optional Vector3)_ — direction from the camera through the cursor. Freezes at center ray while locked.
- `pointerType` — `0` for none, `1` for mouse.

**Read it with `getOrNull`, never a mutable accessor.** The renderer writes `PrimaryPointerInfo` and no client reads scene writes of it (unity-explorer `PrimaryPointerInfoSystem.cs` is its only user; godot-explorer overwrites it each tick, `update_scene.rs`). `getOrCreateMutable` creates a default value the scene then sends, and every mutable access marks the component dirty, so the SDK re-serializes it each tick to compare with the last value received (`@dcl/ecs` `createGetCrdtMessagesForLww`). Until the renderer's first write, `getOrNull` returns `null`: skip that frame.

PITFALL: every field is optional. Null-check each field (`pointerInfo.screenCoordinates?.x ?? 0`). An unset field copied into another component (`Raycast` `globalDirection = pointerInfo.worldRayDirection`) throws while that component serializes and stops the scene. `worldRayDirection` feeds directly into a camera raycast direction (the "spawn at cursor" pattern in `0,5-primary-cursor-info`).

## Input Polling with inputSystem

### Per-Entity Input Commands

Check if a specific input action occurred on a specific entity:

```typescript
import { engine, inputSystem, InputAction, PointerEventType } from '@dcl/sdk/ecs'

function myInputSystem() {
  // Check for click on a specific entity
  const clickData = inputSystem.getInputCommand(
    InputAction.IA_POINTER,
    PointerEventType.PET_DOWN,
    myEntity
  )

  if (clickData) {
    console.log('Entity clicked via system:', clickData.hit?.entityId)
  }
}

engine.addSystem(myInputSystem)
```

The returned command carries `hit` data (position and entity) — use `getInputCommand()` when you need to know what was clicked.

Pass `InputAction.IA_ANY` to match any action — `getInputCommand(InputAction.IA_ANY, PointerEventType.PET_DOWN)` returns a command for whatever key was pressed, and `cmd.button` tells you which one.

`getInputCommand` returns one command. To read every command of the last tick (two keys pressed in one tick, a press and its release, clicks on several entities), iterate `inputSystem.getInputCommands(): Generator<PBPointerEventsResult>` (`@dcl/sdk` 7.36.0+): each entity's commands come together, oldest first; read `button`, `state` and `hit` on each (`@dcl/ecs` `engine/input.ts`).

For the Tag-based per-entity cookbook (mark entities with a Tag, fetch them with `engine.getEntitiesByTag`, and poll each with `getInputCommand` inside a system), see `{baseDir}/references/input-patterns.md` → "Per-Entity Input Command Cookbook (Tag-based)".

### Global Input Checks

Check if a specific key was pressed, regardless of if the player's cursor was pointing at an entity or not.

**Entity-less calls answer from every entity.** Called without an entity (or with `engine.RootEntity`, which is `0` and takes the same branch), `isTriggered` / `getInputCommand` read the results of every entity that has `PointerEventsResult`, so a click on any entity counts as the "global" press. That is right for "was E pressed at all". To read only presses that hit no entity (scene-root input), read `PointerEventsResult.get(engine.RootEntity)` with a timestamp watermark: `{baseDir}/references/input-patterns.md` → *Root-Entity Input (timestamp watermark)*. Which presses reach entity 0 differs by client: the desktop client writes them there only in a frame when no entity of the scene got a click result (unity-explorer `WritePointerEventResultsSystem.cs`); the mobile client writes every press and release there, hit or not (godot-explorer `pointer_events.rs`); Bevy writes every one the scene's entities did not consume (bevy-explorer `pointer_results.rs`). So "nothing was hit" logic built on entity 0 holds on desktop only; on the other clients, check the result's `hit` before treating a root press as a miss.

Use `isTriggered()` for one-shot actions (fire a weapon, open a door) — it returns true only on the frame the key is first pressed. Use `isPressed()` for continuous actions (movement, holding a shield) — it returns true every frame while held.

```typescript
function globalInputSystem() {
  // Was the key just pressed this frame?
  if (inputSystem.isTriggered(InputAction.IA_PRIMARY, PointerEventType.PET_DOWN)) {
    console.log('E key pressed!')
  }

  // Is the key currently held down?
  if (inputSystem.isPressed(InputAction.IA_SECONDARY)) {
    console.log('F key is held!')
  }
}

engine.addSystem(globalInputSystem)
```

Below `@dcl/sdk` 7.28.0, a key pressed over one entity in the same frame the pointer is released over another is dropped: `isPressed` and the global `isTriggered` read `false` while that entity's `isTriggered` reads `true`. Upgrade the pin rather than work around it.

## All InputAction Values

| InputAction    | Key/Button                                                       |
| -------------- | ---------------------------------------------------------------- |
| `IA_POINTER`   | Left mouse button / tap                                          |
| `IA_PRIMARY`   | E key                                                            |
| `IA_SECONDARY` | F key                                                            |
| `IA_ACTION_3`  | 1 key                                                            |
| `IA_ACTION_4`  | 2 key                                                            |
| `IA_ACTION_5`  | 3 key                                                            |
| `IA_ACTION_6`  | 4 key                                                            |
| `IA_JUMP`      | Space key                                                        |
| `IA_FORWARD`   | W key                                                            |
| `IA_BACKWARD`  | S key                                                            |
| `IA_LEFT`      | A key                                                            |
| `IA_RIGHT`     | D key                                                            |
| `IA_WALK`      | Control key                                                      |
| `IA_MODIFIER`  | Shift key (run)                                                  |
| `IA_ANY`       | Matches any input action (wildcard — use with `getInputCommand`) |

## Event Types

`PointerEventType` values (`PET_DOWN`, `PET_UP`, hover and proximity enter/leave): **add-interactivity** → *All Event Types*.

## InputModifier (Movement Restriction)

Restrict or freeze the player's movement. The component on `engine.PlayerEntity` is the whole lock:

```typescript
import { engine, InputModifier } from '@dcl/sdk/ecs'

// Freeze player completely
InputModifier.createOrReplace(engine.PlayerEntity, {
  mode: InputModifier.Mode.Standard({ disableAll: true })
})

// Restrict specific movement (all flags optional; a false/omitted flag is ignored)
InputModifier.createOrReplace(engine.PlayerEntity, {
  mode: InputModifier.Mode.Standard({
    disableWalk: true,
    disableJog: true,
    disableRun: true,
    disableJump: true,
    disableEmote: true,
    disableDoubleJump: true,
    disableGliding: true
  })
})

// Restore normal movement
InputModifier.deleteFrom(engine.PlayerEntity)
```

### One owner for the player lock

There is one `InputModifier` per player, so every write replaces every other feature's lock and `deleteFrom` lifts all of them: a cutscene that ends during a seated interaction frees the seated player, and the last writer wins with no error. In any scene where more than one feature restricts movement, route every lock through one small module keyed by reason: it merges the flags of all active reasons and deletes the component only when the last reason is released. Nothing else writes `InputModifier`. Helper: `{baseDir}/references/input-patterns.md` → *Player lock owner*. (`InputModifier.create` also throws when a lock is already present, which is one more reason to keep writes in one place.)

**Every lock has a release path for every way the activity ends:** finished, restarted, an exception in the code that took it (release in `finally`), and the local player leaving (`onLeaveScene`, which fires for the local player on `@dcl/sdk` 7.34.0+: **multiplayer-sync** → *Player Enter/Leave Events*). It is detected from the player's position, which the Explorer may never send after a teleport out to a nearby scene (js-sdk-toolchain #1670, known limit), so the event can be missed: never make it the only release (for a timed freeze, the deadline below is the fallback). The client lifts the modifier while the player is outside the scene and applies it again when they walk back in (unity-explorer `InputModifierHandlerSystem`), so a forgotten lock re-freezes a returning visitor. Give a timed freeze (a cutscene, a stun) a deadline too, longer than its intended length: a frozen player cannot walk out, and a teleport is their only way out. A freeze that lasts the whole game is a valid design (a game with its own controls); make it deliberate and keep the release paths above. Cameras follow the same rule: **camera-control** → *Handing control back*.

**Standard flags** (all optional booleans): `disableAll`, `disableWalk`, `disableJog`, `disableRun`, `disableJump`, `disableEmote`, `disableDoubleJump`, `disableGliding`. A `false`/omitted flag is ignored (consumes no bandwidth). `InputModifier.Mode.Standard({...})` and the raw `{ $case: 'standard', standard: {...} }` form are equivalent.

`disableJog` is separate from `disableWalk` / `disableRun`: jog is the default movement speed, so disabling only walk and run still lets the player jog.

**Creator Hub, no code:** the **Player** entity's **+** menu → **Input Modifier**: *Freeze the player* writes `disableAll`; the **Block** checkboxes (Walk, Jog, Run, Jump, Double jump, Glide, Emotes) write the other flags. It is stored in the composite, so it holds for every visit from scene start; a **Restrict Actions** smart item in the scene rewrites it at start (the panel warns), and so does any code that writes `InputModifier`. Use it for a scene-wide restriction; timed or conditional locks stay in code (owner module above).

**Behavior when frozen:** gravity and external forces still apply, camera rotation stays available, global input events are still detectable, and the restrictions lift automatically when the player leaves the scene bounds. **A freeze taken mid-glide leaves the glider open until the player lands:** the open glider closes only when the client sees the jump button released or the player near the ground, and `disableAll` or `disableGliding` stops the jump button being read at all, so the last state, pressed, sticks (unity-explorer `UpdateInputJumpSystem.cs`, `ApplyGliding.cs`; desktop). For a lock that may start in the air and only needs to stop walking (a climb, a grab), block `disableWalk`, `disableJog`, `disableRun` and `disableJump`, and leave `disableGliding` off: the jump button stays read in the air and the glider closes when the player lets go (`disableJump` blocks only the jump from the ground). The player can then also open the glider during that lock. To lock input for an action, pair it with `triggerSceneEmote` or `movePlayerTo` (**player-avatar**) and remove the modifier when the action ends.

**Clients:** works on desktop and mobile. On mobile, `disableAll` stops the touch joystick and buttons from moving the player but leaves them on screen; hide them with `TouchScreenControls` if they should disappear.

### Cutscene Pattern

For the worked cutscene flow (freeze the player with `disableAll` during a cinematic through the lock owner, then release it on every exit path), see `{baseDir}/references/input-patterns.md` → "Cutscene Pattern (freeze player during a cinematic)".

## WASD Movement Pattern

For the WASD-driven custom-entity pattern (poll `IA_FORWARD`/`IA_BACKWARD`/`IA_LEFT`/`IA_RIGHT` with `isPressed` to move a `Transform`, plus the note on freezing the avatar with `InputModifier` and how polling WASD relates to player movement), see `{baseDir}/references/input-patterns.md` → "WASD Movement Pattern (drive a custom entity)".

## Combining Input Patterns

For the action-bar / number-key pattern (map `IA_ACTION_3`–`IA_ACTION_6` to ability slots via `isTriggered`), see `{baseDir}/references/input-patterns.md` → "Action Bar with Number Keys".

## Platform detection

Detect whether the scene is running on mobile to conditionally adapt controls and UI:

```typescript
import { getPlatform, isMobile } from '@dcl/sdk/platform'

// getPlatform() returns 'mobile' | 'desktop' | 'web' | null
// Returns null until the explorer reports its platform (async, shortly after scene start)
// Defer platform-dependent setup until getPlatform() is non-null:
let platformKnown = false
function platformCheckSystem() {
  if (platformKnown || getPlatform() === null) return
  platformKnown = true // a flag, not removeSystem: removing a system mid-tick skips the next one (scene-runtime)
  if (isMobile()) {
    // mobile-specific setup here (e.g. larger UI, touch-friendly interactions)
  }
}
engine.addSystem(platformCheckSystem)
```

Import from `@dcl/sdk/platform`.

- **`isMobile()` is `false` until the explorer answers** (`getExplorerInformation`, resolved asynchronously after the SDK loads). An `if (isMobile())` at module scope or at the top of `main()` takes the desktop branch on a phone, and anything decided there (which props to spawn, UI sizes, renderer options) stays desktop for the session. Make every per-platform decision inside the check above, once, and share its result.
- **Give the wait a timeout that keeps the desktop path** (a few seconds): an unrecognized platform string is logged and leaves `getPlatform()` `null` for good. If setup can run twice while waiting (an area entered, left and re-entered), set a "started" flag before the wait so it builds once.

## Player language (`getPlayerLanguage`)

**Requires `@dcl/sdk` 7.30.0+.** Check the scene's pin before using it on an older project.

Same module, `@dcl/sdk/platform`. Use it to pick localized strings for UI text, NPC dialogue, signage, and hover text.

```typescript
import { getPlayerLanguage, onPlayerLanguageChanged } from '@dcl/sdk/platform'

const STRINGS: Record<string, string> = { en: 'Press E to open', es: 'Pulsa E para abrir' }

function label() {
	const lang = getPlayerLanguage()             // 'es', 'pt-BR', …
	return STRINGS[lang] ?? STRINGS[lang.split('-')[0]] ?? STRINGS.en
}

onPlayerLanguageChanged.add(({ language }) => {
	// the player switched the client language mid-session — rebuild any cached strings
})
```

- **`getPlayerLanguage(): string`** — a BCP-47 tag (`'es'`, `'pt-BR'`). Sourced from `getExplorerInformation().configurations['locale']`, with `_` normalized to `-` (`pt_BR` → `pt-BR`) and surrounding whitespace trimmed. A value that does not match `^[a-zA-Z]{2,3}(-[a-zA-Z0-9]{2,8})*$` falls back to `'en'`.
- **GOTCHA — it is synchronous and returns `'en'` until the explorer has answered.** Unlike `getPlatform()`, which returns `null` while unknown, there is no "not yet" value here: calling it in `main()` reliably gives you `'en'` on every client. Either read it inside a system after the first frames, or re-read it from `onPlayerLanguageChanged`.
- **`onPlayerLanguageChanged: Observable<{ language: string }>`** fires only on a *real* change (setting the same tag twice notifies once).
- Returns `'en'` when the client reports no locale, when `configurations` is missing, and when the `getExplorerInformation` RPC rejects. Region subtags are passed through verbatim — match on the full tag first, then fall back to the primary subtag, then to `'en'`.
- Under the hood this adds a `localeChanged: { locale: string }` scene event to `IEvents`; **importing `@dcl/sdk/platform` subscribes to it for you**, so there is nothing to wire up.
- **`getSystemLanguage(): string`** (`@dcl/sdk` 7.36.0+, same module) — the language of the player's device (operating system) as a BCP-47 tag (`'es-AR'`), which can differ from the client language above. Read from `configurations['systemLocale']`, normalized the same way, with no change event. The desktop client and the Bevy-based clients do not report it, so there it is always `'en'`; a mobile app reports it only when its build includes godot-explorer #3393 (merged 2026-12-08), and returns `'en'` otherwise. Use it only as a hint, for example to suggest a language when `getPlayerLanguage()` is `'en'`, never as the language the scene must use.

## On-screen touch controls (`TouchScreenControls`)

Brief: configures the mobile client's **native** on-screen controls — the virtual joystick, the crosshair, and the gamepad buttons. SDK **7.26.0+**.

```typescript
import { engine, TouchScreenControls, InputAction } from '@dcl/sdk/ecs'
```

- Set it on **`engine.RootEntity`** — the client reads it nowhere else.
- Applied while the player is inside the scene; the client restores its own controls the moment the player leaves.
- **Every scene starts from the default button set** (SDK **7.32.0+**): `IA_JUMP`, `IA_POINTER` and `IA_PRIMARY` visible; `IA_SECONDARY` and `IA_ACTION_3`..`IA_ACTION_6` hidden. On 7.26.0–7.31.x there is no default write: all eight buttons show unless the scene hides some. See *The default button set* below.
- **A scene that uses F or 1–4 must turn those buttons on.** Reacting to `IA_SECONDARY` or `IA_ACTION_3`..`IA_ACTION_6` through `PointerEvents` or `inputSystem` does not show the button, so without a `TouchScreenControls` write mobile players cannot press it.
- **No-op** on platforms without native on-screen controls (desktop), and no effect in VR. Safe to write unconditionally — no `isMobile()` guard needed.
- Covers **input controls only**. The client's own HUD (emote wheel, profile, chat, minimap) is not affected by this component.
- **If the scene uses the Creator Hub UI Designer, this component is the editor's.** The Creator Hub ships a **MobileHUD** entry in the UI Designer that edits `TouchScreenControls` visually and owns `src/mobile-hud.ts` (lazily written, auto-deleted when the config returns to defaults). There is one component on `engine.RootEntity` and last write wins, so a hand-written `createOrReplace` elsewhere in such a scene clobbers the panel's config or gets clobbered by it. Check for `src/mobile-hud.ts` before writing `TouchScreenControls` by hand, and see the **build-ui** skill > "MobileHUD".

`PBTouchScreenControls` fields:

| Field           | Type                                 | Default     | Description                                                                                  |
| --------------- | ------------------------------------ | ----------- | -------------------------------------------------------------------------------------------- |
| `touchInputs`   | `PBTouchScreenControls_TouchInput[]` | `[]`        | Per-button overrides. A button not listed is **shown** with its default glyph — so a hand-written list that omits `IA_ACTION_3`..`IA_ACTION_6` reveals them. The proto default is the empty list; the three-button *default set* is written by SDK startup (7.32.0+), not by the field. |
| `mainAction`    | `InputAction \| undefined`           | `undefined` | Which action the large central button triggers. When unset, the default (`IA_JUMP`) is kept. |
| `hideJoystick`  | `boolean`                            | `false`     | Removes the native virtual joystick.                                                         |
| `hideCrosshair` | `boolean`                            | `false`     | Hides the on-screen crosshair / reticle.                                                     |

`TouchInput` entry: `{ inputAction: InputAction, hide: boolean, icon?: TextureUnion }` — `icon` overrides the button glyph with a scene image; on `IA_JUMP` it replaces all of its dynamic states (jump / double-jump / glide).

**Only gamepad actions map to an on-screen button**: `IA_POINTER` (interaction), `IA_PRIMARY` (E), `IA_SECONDARY` (F), `IA_JUMP` (central), `IA_ACTION_3`..`IA_ACTION_6` (1/2/3/4). Any other `InputAction` — movement actions, `IA_ANY`, `IA_MODIFIER`, unknown/future values — is ignored: a `touchInputs` entry naming one has no effect, and a `mainAction` that isn't a valid gamepad action falls back to `IA_JUMP`.

Convenience helpers on the component (each writes `RootEntity` and merges with the current value, so they can be called from anywhere):

| Helper                                                     | Effect                                                                                       |
| ---------------------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| `TouchScreenControls.hide(actions: InputAction[])`         | Hide the given buttons, merged into the current config.                                      |
| `TouchScreenControls.hideAll()`                            | Hide all eight gamepad buttons.                                                              |
| `TouchScreenControls.showDefault()`                        | Restore the default set (jump + pointer + primary visible, the other five hidden). **7.32.0+**; on older SDKs the only restore is `showAll()`. |
| `TouchScreenControls.showAll()`                            | Clear `touchInputs`, making **all eight** visible. Does **not** touch joystick/crosshair.    |
| `TouchScreenControls.setMainAction(action: InputAction)`   | Set the large central button's action. Does **not** show a hidden button: to lead with F or a numbered button, show it too. |
| `TouchScreenControls.hideJoystick()` / `.showJoystick()`   | Toggle the native virtual joystick.                                                          |
| `TouchScreenControls.hideCrosshair()` / `.showCrosshair()` | Toggle the crosshair / reticle.                                                              |

```typescript
TouchScreenControls.hideJoystick()
TouchScreenControls.setMainAction(InputAction.IA_PRIMARY)
TouchScreenControls.hide([InputAction.IA_ACTION_3, InputAction.IA_ACTION_4])
```

### The default button set

`IA_JUMP`, `IA_POINTER` and `IA_PRIMARY` are visible; `IA_SECONDARY` and `IA_ACTION_3`..`IA_ACTION_6` are hidden. The SDK writes that set onto `RootEntity` at scene start **unless the scene already chose its buttons**, meaning either:

- a button-visibility helper — `hide()`, `hideAll()`, `showAll()`, `showDefault()` — already ran; or
- the `RootEntity` value already lists at least one button, e.g. authored in `main.composite` or written by the MobileHUD panel.

`hideJoystick()` / `showJoystick()` / `hideCrosshair()` / `showCrosshair()` / `setMainAction()` do **not** count as choosing buttons — a scene that only calls those still gets the default set.

**Where you call the helper changes the result.** The default is applied between module evaluation and the first frame, and `main()` runs *inside* the first frame (the SDK wraps it in a startup system at priority `Infinity`). So:

| Call site                              | Result                                                                          |
| -------------------------------------- | --------------------------------------------------------------------------------- |
| Top level of `src/index.ts`            | Suppresses the default entirely — only what you wrote applies, every other button shows. |
| Inside `main()`, or any later system   | Layers on top of the default — the five default-hidden buttons stay hidden.      |

`TouchScreenControls.hide([InputAction.IA_POINTER])` therefore leaves seven buttons on screen from the top level (eight minus pointer), and two from inside `main()` (the default three minus pointer). When the exact set matters, write it in full with `createOrReplace` instead of relying on a merge.

**To reveal `IA_SECONDARY` or the numbered buttons, name them explicitly** with `hide: false`, or call `showAll()` and then `hide([...])` the ones the scene does not use. Note that `createOrReplace` replaces the whole list, so any button it omits is shown; after a `createOrReplace` that sets icons, call `showDefault()` to hide F and 1–4 again while keeping the icons. `TouchScreenControls.deleteFrom(engine.RootEntity)` also shows all eight.

### Lead with F

To make F (or a numbered button) the central button: `showAll()` → `hide` the unused → `setMainAction`, all inside `main()`:

```typescript
export function main() {
  TouchScreenControls.showAll()
  TouchScreenControls.hide([InputAction.IA_ACTION_3, InputAction.IA_ACTION_4, InputAction.IA_ACTION_5, InputAction.IA_ACTION_6])
  TouchScreenControls.setMainAction(InputAction.IA_SECONDARY)
}
```

### Restoring controls and gotchas

**Restoring controls after a full-screen UI closes: `showDefault()`, not `showAll()`.** `showAll()` reveals all eight buttons, which is a different HUD from the one the player started with. `showDefault()` keeps existing `touchInputs` entries (so their icons and list positions survive), flips the three default-visible buttons to `hide: false`, and re-hides the other five. Neither touches `hideJoystick`, `hideCrosshair` or `mainAction`.

Gotchas:

- `showAll()` resets `touchInputs` to `[]`, which also **discards any custom `icon`** set through it. Re-apply icons afterwards, or use `showDefault()`, which preserves them.
- Hiding a button does not disable the action — `inputSystem` still reports it if it can be triggered another way. Hiding removes the _button_, not the _input_.
- Hiding the joystick leaves mobile players with no native way to walk; replace it with scene UI or make the scene intentionally stationary.
- Buttons cannot be repositioned. Their slots are fixed; a scene only chooses which are visible and which one leads.
- `createOrReplace` **replaces** the whole config (the helpers merge instead); `icon` is a nested `TextureUnion`, not a plain path. Its TypeScript type requires `hideJoystick`, `hideCrosshair`, `touchInputs` and each entry's `hide`.

Combine with `UiInputBinding` (the `uiInputBinding` prop on `UiEntity`, see **build-ui**) to build custom on-screen action buttons: hide the native buttons here, then bind the same `InputAction`s to your own scene UI. Existing click, E and F listeners then work unchanged.

- **Mobile only.** The mobile client implements it; the desktop clients have no handler for the component (no `UiInputBinding` in unity-explorer or bevy-explorer), so keep the keyboard path for desktop.
- **`IA_POINTER` held through a binding fires at the crosshair** under the player camera (where the crosshair sits: *Mobile considerations*), like the native pointer button (godot-explorer `scene_manager.rs`). Pointer events on what the crosshair is over fire as from a desktop click.
- **Keep the bound actions fixed while the button is pressed.** Changing `actions` releases the held actions at once, and the new ones are held only from the next press (protocol `ui_input_binding.proto`; godot-explorer `dcl_ui_control.rs`). A context button whose action follows the aimed entity (Pick up, then Throw): `{baseDir}/references/touch-screen-controls.md` → *Context button*.

For the button priority stack and the "+" overflow rules, custom icons, the raw `createOrReplace` form with per-state icon swaps, adapting the scene HUD with `isMobile()`, one owner for the controls when several features hide them (a dialog, a loading cover, a ride), and full worked examples, see `{baseDir}/references/touch-screen-controls.md`.

## Mobile considerations

- **Touch only:** no hover states, keyboard shortcuts, right-click or mouse movement (`screenDelta` stays 0). Every action a player needs must be reachable from a tap, an on-screen button, or a scene UI button.
- **Hover hints show the bound touch button's icon.** A pointer event's hint on a phone shows the glyph of the touch button bound to its `InputAction`, and the mobile client swaps in a scene's custom `icon` for that action by design, so the hint matches the button (godot-explorer `ui/tooltip_label.rs`): a crosshair set on `IA_POINTER` for shooting showed on the gun's `IA_POINTER` "Pick Up" hint too (observed 2026-11). By default `IA_POINTER` and `IA_JUMP` hints show a glyph while `IA_PRIMARY`, `IA_SECONDARY` and `IA_ACTION_3`–`6` show their keycap letter (E, F, 1–4). Put other interactions on an action whose hint fits, or give that action its own icon: `{baseDir}/references/touch-screen-controls.md` → *Custom button icons*.
- **Small world props: pick up by walking up on mobile.** With one thumb steering and the other on the camera, holding the crosshair on a small prop long enough to tap its prompt is hard (a tap on the prop itself does nothing under the player camera, see above). On mobile, treat entering a radius around it (about 2.5 m, flat distance) as the pickup; keep the click on desktop, where an automatic pickup would grab whatever players walk past. Decide the branch after platform detection settles (*Platform detection*).
- **On-screen controls are scene-configurable** (SDK 7.26.0+) through `TouchScreenControls` above; their positions are fixed. The joystick floats: it starts wherever the thumb lands in the lower-left part of the screen, not only on its resting spot.
- **Under the player camera a tap on the world fires no pointer event.** A free tap only turns the camera; pointer events come from tapping the interaction prompt, an action button or a bound UI element, and hit what the crosshair is over (screen centre in first person; above the head and to one side in third person). Only while a scene `VirtualCamera` is active does a tap hit what is under the finger (dragging then stops turning the camera, and pinch stops switching mode). Picking among several on-screen targets by tapping (spots on a character, pieces on a board) needs a scene camera; otherwise have the player aim the crosshair at the target and tap its prompt or an action button, or use walk-up triggers or UI buttons. Mechanism and sources: `{baseDir}/../sdk-scenes/references/mobile-parity.md` → *Behaves differently*.
- **Camera gestures are not `InputAction`s.** Under the player camera, dragging rotates the camera; pinching switches first/third person (also **Settings** > **Gameplay**). `inputSystem` sees neither, and a scene that forces the camera mode (`CameraModeArea`) blocks both switches (**camera-control** → *CameraModeArea*).
- **`InputModifier` on mobile:** app version floors and the `disableAll` caveat: `{baseDir}/../sdk-scenes/references/mobile-parity.md`.
- Mobile UI sizing, safe area and borders: **build-ui**. Every other mobile gap (`Animator` blending, Draco GLBs, `AvatarNametag`, colliders, movement) and what each app version supports: `{baseDir}/../sdk-scenes/references/mobile-parity.md`. Flat mobile scene limits: **optimize-scene** → *Mobile Scene Limits*.

## Example scenes

Engine-team test scenes exercising these APIs (ground truth):

- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/0,1-input-modifier — InputModifier standard flags (incl. `disableWalk`/`disableJog`), `getInputCommand(IA_ANY, PET_DOWN)` to read whichever key was pressed (an entity-less call; see *Global Input Checks*).
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/149,149-synthetic-input-showcase — 2x2-parcel rig of ten stations (S1-S10) exercising the whole synthetic-input surface under the Unity Explorer MCP: walk, camera look, click/hover, key presses, UI text entry and clicks. Source of the root-entity input pattern (references/input-patterns.md), the tall-invisible-`TriggerArea` fix, and the occupancy-recompute `InputModifier` pattern.
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/33,20-spectate-mode — spectate/free-cam: two-entity `VirtualCamera` rig, `InputModifier disableAll` to freeze the avatar, an `onEnterScene`/`onLeaveScene` roster for cycling follow targets, and full `TouchScreenControls` + `isMobile()` mobile parity (icon swaps per state). Its README documents only the desktop bindings; the mobile handling is in the source.
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/31,20-pointer-lock-control — writing `PointerLock.isPointerLocked` to request/release cursor capture; `PointerLock.onChange`.
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/0,5-primary-cursor-info — reading `PrimaryPointerInfo` (screen coords/delta/worldRayDirection) each frame; feeding `worldRayDirection` into a camera raycast.
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/2,22-virtual-cameras — WASD-driven controllable camera via `isPressed(IA_FORWARD/...)`; toggling InputModifier alongside a VirtualCamera.
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/0,0-cube-spawner — system-based per-entity click via `getEntitiesWith(Cube, PointerEvents)` + `inputSystem.isTriggered(IA_POINTER, PET_DOWN, entity)`.
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/32,20-virtual-camera-mouse-look — `PrimaryPointerInfo.screenDelta` driving mouselook camera while pointer locked; shows `screenDelta` continuing to report raw mouse movement during lock (while `screenCoordinates` freezes at screen center).

## References

- `{baseDir}/references/input-patterns.md` — branch-specific worked patterns: Tag-based per-entity input cookbook, root-entity input with a timestamp watermark, cutscene freeze/restore flow, WASD-driven custom entity, action-bar number-key mapping.
- `{baseDir}/references/touch-screen-controls.md` — `TouchScreenControls`: button priority stack and "+" overflow rules, custom button icons, raw form with state-driven icons, mobile HUD adaptation, one owner for the controls, context button, declutter/full-custom-HUD examples, helper semantics.

For basic pointer events and click handlers, see the `add-interactivity` skill.
