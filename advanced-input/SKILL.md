---
name: advanced-input
description: System-level input polling, player movement control, platform and language detection, and mobile on-screen controls in Decentraland. Covers inputSystem, InputModifier, PointerLock, PrimaryPointerInfo, getPlatform/getPlayerLanguage, and TouchScreenControls. Use when the user wants continuous key polling, WASD-controlled entities, to freeze the player during a cutscene, FPS-style cursor lock, multi-key combo patterns, mobile-specific behavior, localized text in the player's language, or to hide/customize the mobile joystick, crosshair, or on-screen buttons. For event-driven clicks and hover on entities see add-interactivity.
---

# Advanced Input Handling in Decentraland

Read the reference for these before writing them:

| Task | Read |
|---|---|
| Any `TouchScreenControls` write: hide, show or re-icon mobile buttons, custom touch UI, context button | `{baseDir}/references/touch-screen-controls.md` |
| Lock the player from more than one feature | `{baseDir}/references/input-patterns.md` → *Player lock owner* |
| Freeze the player during a cinematic | same file → *Cutscene Pattern* |
| Tell a press that hit no entity from a click on one | same file → *Root-Entity Input* |
| WASD drives a custom entity | same file → *WASD Movement Pattern* |
| Number keys 1–4 as ability slots | same file → *Action Bar with Number Keys* |

## Pointer Lock State

Whether the cursor is captured (first-person control) or free (the player can click UI). `isPointerLocked` is writable, so a scene can request or release capture:

```typescript
import { engine, PointerLock } from '@dcl/sdk/ecs'

export function main() {
  // once, before any getMutable: it throws if PointerLock was never created on the camera
  PointerLock.createOrReplace(engine.CameraEntity, { isPointerLocked: false })

  PointerLock.onChange(engine.CameraEntity, (pointerLock) => {
    console.log(pointerLock?.isPointerLocked ? 'Cursor locked' : 'Cursor unlocked')
  })
}

const isLocked = () => PointerLock.get(engine.CameraEntity).isPointerLocked

// request (true) or release (false), from a click handler or a system
const setLock = (locked: boolean) => { PointerLock.getMutable(engine.CameraEntity).isPointerLocked = locked }
```

Writing `true` is a _request_: the client and the player still control actual capture (e.g. Esc unlocks). It works once from a system at round start, no click needed.

### Desktop lock behaviour

- **Right-click releases the lock exactly like Esc**, and no `InputAction` tells the two apart. An "unlocked means paused" design therefore opens the pause menu on every right-click: give pause its own key or UI button and treat an unlock as a prompt to click back in.
- **A left click on a free cursor still fires `IA_POINTER`**, including a click aimed at scene UI. On desktop, gate gameplay clicks on `PointerLock.get(engine.CameraEntity).isPointerLocked`; skip the gate on mobile (`isMobile()`), which has no cursor to lock.
- **Lock when the gameplay that needs it starts, release when it ends**, restarts or the local player leaves (`onLeaveScene`). Never re-assert the lock from a system: a player who unlocked with Esc to use chat or the UI gets the cursor taken back. Lock again on their next deliberate action in the game (a click).

## Cursor Position and World Ray

```typescript
import { engine, PrimaryPointerInfo } from '@dcl/sdk/ecs'

function readPointer() {
  const pointerInfo = PrimaryPointerInfo.getOrNull(engine.RootEntity) // null until the renderer's first write
  if (!pointerInfo) return
  console.log('Cursor position:', pointerInfo.screenCoordinates)
  console.log('Cursor delta:', pointerInfo.screenDelta)
  console.log('World ray direction:', pointerInfo.worldRayDirection)
}

engine.addSystem(readPointer)
```

### Field details

- **Read it with `getOrNull`, never a mutable accessor.** The renderer owns the component and no client reads scene writes of it; a mutable access only makes the SDK re-serialize it each tick.
- **Every field is optional: null-check each one** (`pointerInfo.screenCoordinates?.x ?? 0`). An unset field copied into another component (`Raycast` `globalDirection = pointerInfo.worldRayDirection`) throws while that component serializes and stops the scene.

`screenCoordinates` _(Vector2)_: cursor position in pixels.

- Origin is the **top-left corner of the screen**, positive Y = down (the same space as `UiCanvasInformation`).
- These are real canvas pixels, while UI is laid out in virtual pixels: divide both by one scale factor, `Math.min(canvas.width / virtualWidth, canvas.height / virtualHeight)`, before using them as a UI `position` (**build-ui** → `references/coded-ui.md` → *Responsive sizing from UiCanvasInformation*).
- Frozen at the screen center while the cursor is locked. On mobile it follows the touch only while a scene `VirtualCamera` is active and otherwise reports the crosshair's position (*Mobile considerations*).

`screenDelta` _(Vector2)_: pixels the mouse moved in the last frame.

- Positive `x` = right, positive `y` = down, so moving the mouse *up* reports a **negative** `y`.
- **Keeps reporting while the cursor is locked**, the only field that does: use it for mouselook / FPS cameras (**camera-control**, mouselook pattern).
- **It holds the last render frame's movement only.** When a scene tick runs longer than a frame, the earlier frames' movement is dropped and a mouselook or drag reads slow and uneven under load. Scale the delta by the frames that passed: the change in `EngineInfo.frameNumber` since the previous tick (clamped to a few frames).
- Always 0 on mobile (no continuous cursor).

`worldRayDirection` _(Vector3)_: direction from the camera through the cursor; the center ray while locked. Works on desktop and mobile, and feeds directly into a raycast direction.

`pointerType`: `0` none, `1` mouse.

## Input Polling with inputSystem

### Per-Entity Input Commands

```typescript
import { engine, inputSystem, InputAction, PointerEventType } from '@dcl/sdk/ecs'

engine.addSystem(() => {
  const clickData = inputSystem.getInputCommand(InputAction.IA_POINTER, PointerEventType.PET_DOWN, myEntity)
  if (clickData) console.log('Entity clicked via system:', clickData.hit?.entityId, clickData.hit?.position)
})
```

- Register every event type and button you read in the entity's `PointerEvents` (**add-interactivity** → *Register every event type you read*).
- For many entities sharing one interaction, mark them with a Tag and loop over `engine.getEntitiesByTag('myTag')` in one system.
- `InputAction.IA_ANY` matches any action, with or without an entity; the command's `button` tells you which key it was.
- `getInputCommand` returns one command. To read every command of the last tick (two keys in one tick, a press and its release, clicks on several entities), iterate `inputSystem.getInputCommands(): Generator<PBPointerEventsResult>` (`@dcl/sdk` 7.36.0+): each entity's commands come together, oldest first; read `button`, `state` and `hit` on each.

### Global Input Checks

Without an entity, the check does not depend on what the cursor points at. `isTriggered()` is true only on the frame the key is first pressed (fire a weapon, open a door); `isPressed()` is true every frame while held (movement, holding a shield).

```typescript
engine.addSystem(() => {
  if (inputSystem.isTriggered(InputAction.IA_PRIMARY, PointerEventType.PET_DOWN)) console.log('E key pressed!')
  if (inputSystem.isPressed(InputAction.IA_SECONDARY)) console.log('F key is held!')
})
```

**Entity-less calls answer from every entity**, so a click on any entity counts as the "global" press. `engine.RootEntity` is `0` and takes the same branch. That is right for "was E pressed at all"; for presses that hit no entity, read the root's own `PointerEventsResult`, whose content differs per client: `{baseDir}/references/input-patterns.md` → *Root-Entity Input*.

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

`PointerEventType` values: **add-interactivity** → *All Event Types*.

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
    disableJog: true, // the default movement speed: disabling only walk and run still lets the player jog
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

The raw `{ $case: 'standard', standard: {...} }` form is equivalent to `InputModifier.Mode.Standard({...})`.

### One owner for the player lock

There is one `InputModifier` per player: every write replaces every other feature's lock, `deleteFrom` lifts all of them, and the last writer wins with no error (a cutscene that ends during a seated interaction frees the seated player). `InputModifier.create` throws when a lock is already present. Where more than one feature restricts movement, route every lock through one small module keyed by reason, the only code that writes `InputModifier`: `{baseDir}/references/input-patterns.md` → *Player lock owner*.

**Every lock has a release path for every way the activity ends:**

- Finished, restarted, an exception in the code that took it (release in `finally`), and the local player leaving (`onLeaveScene`, which fires for the local player on `@dcl/sdk` 7.34.0+: **multiplayer-sync** → *Player Enter/Leave Events*).
- `onLeaveScene` can be missed: it is detected from the player's position, which the Explorer may never send after a teleport out to a nearby scene (known limit). Never make it the only release.
- The client lifts the modifier while the player is outside the scene and applies it again when they walk back in, so a forgotten lock re-freezes a returning visitor.
- Give a timed freeze (a cutscene, a stun) a deadline too, longer than its intended length: a frozen player cannot walk out, and a teleport is their only way out.
- A freeze that lasts the whole game is a valid design (a game with its own controls); make it deliberate and keep the release paths above.

Cameras follow the same rule: **camera-control** → *Handing control back*.

### Behavior when frozen

- Gravity and external forces still apply, the camera still rotates, and global input events are still detectable.
- **A freeze taken mid-glide leaves the glider open until the player lands** (desktop): `disableAll` or `disableGliding` stops the jump button being read, so its last state, pressed, sticks. For a lock that may start in the air and only needs to stop walking (a climb, a grab), block `disableWalk`, `disableJog`, `disableRun` and `disableJump` and leave `disableGliding` off: the glider then closes when the player lets go of jump. `disableJump` blocks only the jump from the ground, so the player can also open the glider during that lock.
- On mobile, `disableAll` stops the touch joystick and buttons from moving the player but leaves them on screen; hide them with `TouchScreenControls` if they should disappear.
- To lock input for an action, pair it with `triggerSceneEmote` or `movePlayerTo` (**player-avatar**) and remove the modifier when the action ends.

**Creator Hub, no code:** the **Player** entity's **+** menu → **Input Modifier**: *Freeze the player* writes `disableAll`; the **Block** checkboxes (Walk, Jog, Run, Jump, Double jump, Glide, Emotes) write the other flags. It is stored in the composite, so it holds for every visit from scene start; a **Restrict Actions** smart item in the scene rewrites it at start (the panel warns), and so does any code that writes `InputModifier`. Use it for a scene-wide restriction; timed or conditional locks stay in code.

## Platform detection

```typescript
import { engine } from '@dcl/sdk/ecs'
import { getPlatform, isMobile } from '@dcl/sdk/platform'

// getPlatform(): 'mobile' | 'desktop' | 'web' | null (null until the explorer answers, shortly after scene start)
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

- **`isMobile()` is `false` until the explorer answers.** An `if (isMobile())` at module scope or at the top of `main()` takes the desktop branch on a phone, and anything decided there (which props to spawn, UI sizes, renderer options) stays desktop for the session. Make every per-platform decision inside the check above, once, and share its result.
- **Give the wait a timeout that keeps the desktop path** (a few seconds): an unrecognized platform string leaves `getPlatform()` `null` for good. If setup can run twice while waiting (an area entered, left and re-entered), set a "started" flag before the wait so it builds once.

## Player language (`getPlayerLanguage`)

**Requires `@dcl/sdk` 7.30.0+.** Picks localized strings for UI text, NPC dialogue, signage, and hover text.

```typescript
import { getPlayerLanguage, onPlayerLanguageChanged } from '@dcl/sdk/platform'

const STRINGS: Record<string, string> = { en: 'Press E to open', es: 'Pulsa E para abrir' }

function label() {
	const lang = getPlayerLanguage()             // BCP-47: 'es', 'pt-BR', …
	return STRINGS[lang] ?? STRINGS[lang.split('-')[0]] ?? STRINGS.en
}

onPlayerLanguageChanged.add(({ language }) => {
	// the language changed (only real changes fire): rebuild any cached strings
})
```

- **GOTCHA: it returns `'en'` until the explorer has answered**, with no "not yet" value, so calling it in `main()` gives `'en'` on every client. Read it inside a system after the first frames, or re-read it from `onPlayerLanguageChanged`.
- It also returns `'en'` when the client reports no locale or a malformed one. Region subtags are passed through (`pt_BR` arrives as `pt-BR`), hence the full tag → primary subtag → `'en'` lookup above.
- **`getSystemLanguage(): string`** (`@dcl/sdk` 7.36.0+, same module) is the language of the player's device, as a BCP-47 tag, which can differ from the client's; no change event. It is always `'en'` on the desktop and Bevy-based clients, and on a mobile app whose build predates support for it (merged 2026-12-08). Use it only as a hint, for example to suggest a language when `getPlayerLanguage()` is `'en'`, never as the language the scene must use.

## On-screen touch controls (`TouchScreenControls`)

Configures the mobile client's **native** joystick, crosshair and gamepad buttons (SDK **7.26.0+**), on **`engine.RootEntity`** only. A no-op on desktop and in VR, so no `isMobile()` guard is needed. The client restores its own controls when the player leaves the scene. The client's own HUD (emote wheel, profile, chat, minimap) is not affected.

**Before writing it, read `{baseDir}/references/touch-screen-controls.md`**: fields and helpers, which buttons show after each kind of write, slot order and the "+" overflow, custom icons, one owner when several features hide the controls, full examples.

- **If the scene uses the Creator Hub UI Designer, this component is the editor's.** Its **MobileHUD** panel owns `src/mobile-hud.ts` (written lazily, deleted when the config returns to defaults). There is one component and the last write wins, so a hand-written `createOrReplace` clobbers the panel's config or gets clobbered by it. Check for `src/mobile-hud.ts` first; see the **build-ui** skill > "MobileHUD".
- **Hiding removes the _button_, not the _input_**: `inputSystem` still reports the action if it is triggered another way.
- **Hiding the joystick leaves mobile players with no native way to walk**: replace it with scene UI or make the scene intentionally stationary.
- **Restore after a full-screen UI closes with `showDefault()` (7.32.0+), not `showAll()`**, which reveals all eight buttons and discards custom icons. It does not restore the joystick or crosshair: also call `showJoystick()` / `showCrosshair()` if you hid them.

### The default button set

On SDK **7.32.0+** every scene starts with `IA_JUMP`, `IA_POINTER` and `IA_PRIMARY` visible, and `IA_SECONDARY` and `IA_ACTION_3`..`IA_ACTION_6` hidden. On 7.26.0–7.31.x all eight show unless the scene hides some.

**A scene that uses F or 1–4 must turn those buttons on.** Reacting to the action through `PointerEvents` or `inputSystem` does not show its button, so mobile players cannot press it. For example, to make F the large central button:

```typescript
import { TouchScreenControls, InputAction } from '@dcl/sdk/ecs'

export function main() {
  TouchScreenControls.showAll()
  TouchScreenControls.hide([InputAction.IA_ACTION_3, InputAction.IA_ACTION_4, InputAction.IA_ACTION_5, InputAction.IA_ACTION_6])
  TouchScreenControls.setMainAction(InputAction.IA_SECONDARY) // does not un-hide the button by itself
}
```

### Custom buttons with `uiInputBinding`

To draw your own action buttons, hide the native ones and bind the same `InputAction`s to scene UI with the `uiInputBinding` prop on `UiEntity` (the `UiInputBinding` component, **build-ui**). Existing click, E and F listeners then work unchanged.

- **Mobile only.** The desktop clients have no handler for it, so keep the keyboard path for desktop.
- **`IA_POINTER` held through a binding fires at the crosshair** under the player camera, like the native pointer button. Pointer events on what the crosshair is over fire as from a desktop click.
- **Keep the bound actions fixed while the button is pressed.** Changing `actions` releases the held actions at once, and the new ones are held only from the next press. For a button whose action follows the aimed entity (Pick up, then Throw): `{baseDir}/references/touch-screen-controls.md` → *Context button*.

## Mobile considerations

- **Touch only:** no hover states, keyboard shortcuts, right-click or mouse movement. Every action a player needs must be reachable from a tap, an on-screen button, or a scene UI button.
- **Under the player camera a tap on the world fires no pointer event**, it only turns the camera. Pointer events come from tapping the interaction prompt, an action button or a bound UI element, and hit what the crosshair is over (screen centre in first person; above the head and to one side in third person).
- **While a scene `VirtualCamera` is active, a tap hits what is under the finger** (dragging then stops turning the camera, and pinch stops switching mode). Picking among several on-screen targets by tapping (spots on a character, pieces on a board) needs a scene camera; otherwise have the player aim the crosshair and tap the prompt or an action button, or use walk-up triggers or UI buttons. Mechanism: `{baseDir}/../sdk-scenes/references/mobile-parity.md` → *Behaves differently*.
- **Small world props: pick up by walking up on mobile.** Holding the crosshair on a small prop long enough to tap its prompt is hard. Treat entering a radius around it (about 2.5 m, flat distance) as the pickup; keep the click on desktop, where an automatic pickup would grab whatever players walk past. Decide the branch after platform detection settles.
- **Hover hints show the bound touch button's icon**, including a scene's custom `icon`: a crosshair set on `IA_POINTER` for shooting also shows on a gun's `IA_POINTER` "Pick Up" hint. Put other interactions on an action whose hint fits, or give that action its own icon: `{baseDir}/references/touch-screen-controls.md` → *Custom button icons*.
- **The joystick floats:** it starts wherever the thumb lands in the lower-left part of the screen, not only on its resting spot. The button slots are fixed.
- **Camera gestures are not `InputAction`s.** Dragging rotates the player camera; pinching switches first/third person (also **Settings** > **Gameplay**). `inputSystem` sees neither, and a scene that forces the camera mode (`CameraModeArea`) blocks both switches (**camera-control** → *CameraModeArea*).
- App version floors for `InputModifier`, and every other mobile gap (`Animator` blending, Draco GLBs, `AvatarNametag`, colliders, movement): `{baseDir}/../sdk-scenes/references/mobile-parity.md`. UI sizing, safe area and borders: **build-ui**. Flat mobile scene limits: **optimize-scene** → *Mobile Scene Limits*.

## Example scenes

Ground truth, under https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/ : `0,1-input-modifier`, `31,20-pointer-lock-control`, `0,5-primary-cursor-info` (spawn at cursor), `32,20-virtual-camera-mouse-look` (`screenDelta`), `2,22-virtual-cameras` (WASD camera), `0,0-cube-spawner` (per-entity polling), `33,20-spectate-mode` (`TouchScreenControls` icon swaps per state, `isMobile()`), `149,149-synthetic-input-showcase` (root-entity input).
