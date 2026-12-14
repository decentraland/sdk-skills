# TouchScreenControls — button layout, icons, worked examples

Details extracted from the `advanced-input` SKILL.md. Read this file when a task needs the button ordering rules, custom button icons, or a full configuration example. The API surface (fields + helpers) stays in SKILL.md.

Available from `@dcl/ecs` **7.26.0**; not present in 7.25.0 or earlier. Component id `1218` (`PBTouchScreenControls`). `showDefault()` and the default-button-set behavior arrived in **7.32.0**.

## How the button layout works

The gamepad buttons form a single **priority stack** with a fixed order:

1. `IA_JUMP`
2. `IA_POINTER`
3. `IA_PRIMARY` (E)
4. `IA_SECONDARY` (F)
5. `IA_ACTION_3` (1)
6. `IA_ACTION_4` (2)
7. `IA_ACTION_5` (3)
8. `IA_ACTION_6` (4)

The on-screen slots are fixed too. Visible buttons fill those slots from the top of the stack down, so a scene controls *which* buttons are visible and *which one leads* — never their order or their coordinates.

| Action | Result |
| --- | --- |
| Hide a button (any, including `IA_JUMP`) | Every lower-priority button moves up to fill the gap. Hide jump and `IA_POINTER` takes the central spot. |
| Change nothing | The default set applies: `IA_JUMP` central, `IA_POINTER` and `IA_PRIMARY` beside it, the other five hidden. Three visible buttons, no "+" overflow. |
| Set `mainAction` | That action moves to the front of the stack and becomes the central button; the others keep their relative order. |
| Set `mainAction` on a button that is also hidden | Hiding wins — the button stays hidden. That includes F and 1–4, which the default set hides: show the button too ([SKILL.md → Lead with F](../SKILL.md#lead-with-f)). |
| Leave 5 or fewer buttons visible | All show directly (central button + up to 4 around it); no "+" overflow toggle. |
| Leave more than 5 buttons visible | The "+" takes the last slot: 4 show directly (central + 3), the rest sit behind the "+" overflow. |

The `1`/`2`/`3`/`4` buttons (`IA_ACTION_3`..`IA_ACTION_6`) and `IA_SECONDARY` (F) are hidden by the default set, so a scene that wants them must name them with `hide: false` (or call `showAll()`). `showAll()` leaves eight visible: the central button and three around it show directly, and the other four sit behind the "+"; to get them all on screen directly, keep the visible count to five or fewer — see *The default button set* in SKILL.md.

**It is a stack, not a swap.** `mainAction` pulls one action to the front, and everything else re-packs in priority order behind it — it does not trade places with the old main button. Making `IA_PRIMARY` (E) the main action puts E in the big central slot and lands `IA_JUMP` in the **first cluster slot**, not in E's old position. Hiding buttons re-packs the rest with no gaps.

The "+" reflow (8, 6 and 5 visible) matches the docs screenshots retaken on mobile app 1.16.3 (docs *On-screen Controls*, 2026-12). [UNVERIFIED on a device: the `mainAction` re-pack order comes from the docs and the Creator Hub MobileHUD preview. Check slot order on a device when a layout depends on it.]

**In a Creator Hub scene that uses the UI Designer, all of this is edited from the MobileHUD panel**, which owns `src/mobile-hud.ts`. Do not hand-write `TouchScreenControls` there — see the **build-ui** skill > "MobileHUD".

## Custom button icons

`icon` on a `touchInputs` entry replaces the button glyph with a scene image. It is a `TextureUnion`; use the `texture` variant with a content-mapped `src` (a file shipped in the scene):

```typescript
import { engine, TouchScreenControls, InputAction } from '@dcl/sdk/ecs'

TouchScreenControls.createOrReplace(engine.RootEntity, {
  hideJoystick: false,
  hideCrosshair: true,
  mainAction: InputAction.IA_PRIMARY,
  touchInputs: [
    {
      inputAction: InputAction.IA_PRIMARY,
      hide: false,
      icon: { tex: { $case: 'texture', texture: { src: 'assets/Images/grab.png' } } }
    }
  ]
})
```

- Only scene-content paths — not external URLs, `avatarTexture`, or `videoTexture`.
- If the path cannot be resolved, the built-in glyph is used (silent fallback).
- On `IA_JUMP` the icon replaces **all** of that button's dynamic states (jump / double-jump / glide), so one static image covers all three.
- The icon also appears in the hover hint of every pointer event bound to that `InputAction`: the mobile client's hint pill reads the same icon table as the touch buttons and applies the scene's override so the two always match (godot-explorer `ui/tooltip_label.rs`, `apply_custom_icon_override`; observed 2026-11: a crosshair on `IA_POINTER` showed on a gun's "Pick Up" hint). Without an override the hint shows the default glyph for `IA_POINTER` / `IA_JUMP`, a keycap letter for `IA_PRIMARY`, `IA_SECONDARY` and `IA_ACTION_3`–`6` (E, F, 1–4), the mapped key for any other action, and "Any" for `IA_ANY`. When `IA_POINTER` carries a weapon icon, keep pickups, talk and other non-shooting interactions on another action, such as `IA_SECONDARY`, and give it an icon of its own if a letter does not read.

## Raw form with state-driven icons

What the helpers write for you. `createOrReplace` replaces the whole config; tear down with `touchInputs: []`. Re-call it whenever the icons should follow scene state. From `33,20-spectate-mode`, which swaps zoom-in/zoom-out for raise/lower depending on whether a follow target is selected:

```typescript
import { engine, InputAction, TouchScreenControls } from '@dcl/sdk/ecs'

const ICON_DIR = 'assets/Images/spectate-mode'
const textureIcon = (src: string) => ({ tex: { $case: 'texture' as const, texture: { src } } })

TouchScreenControls.createOrReplace(engine.RootEntity, {
  hideJoystick: false,
  hideCrosshair: false,
  touchInputs: [
    { inputAction: InputAction.IA_ACTION_3, hide: false, icon: textureIcon(`${ICON_DIR}/icon-next.png`) },
    { inputAction: InputAction.IA_ACTION_5, hide: true },
    { inputAction: InputAction.IA_PRIMARY, hide: false, icon: textureIcon(`${ICON_DIR}/icon-zoomIn.png`) }
  ]
})
```

## Adapting the scene's own HUD with `isMobile()`

`isMobile()` (`@dcl/sdk/platform`) is the switch for the scene's own UI; `TouchScreenControls` needs no guard (a no-op on desktop). `33,20-spectate-mode` branches its HUD on `isMobile()`: it hides pointer-lock affordances, swaps keyboard instruction text for joystick/tap text, renders icon caps instead of W/A/S/D keycaps, and enlarges tap targets from 32 px to 48 px. 48 px is that scene's choice, not a published Decentraland minimum: start there and check on a device.

## Worked example — declutter and re-icon

Hide the joystick and give the central jump button a scene image. The numbered buttons are listed with `hide: true` even though the default set already hides them: this runs inside `main()`, after the SDK's startup write, and `createOrReplace` replaces the whole `touchInputs` list — so any button left out of the list shows. (The "lists any button counts as choosing" check only matters for a write that runs *before* the first frame, at the top level of `src/index.ts`; see SKILL.md → *The default button set*.)

```typescript
import { engine, TouchScreenControls, InputAction } from '@dcl/sdk/ecs'

export function main() {
  TouchScreenControls.createOrReplace(engine.RootEntity, {
    hideJoystick: true,
    hideCrosshair: false,
    touchInputs: [
      { inputAction: InputAction.IA_SECONDARY, hide: true },
      { inputAction: InputAction.IA_ACTION_3, hide: true },
      { inputAction: InputAction.IA_ACTION_4, hide: true },
      { inputAction: InputAction.IA_ACTION_5, hide: true },
      { inputAction: InputAction.IA_ACTION_6, hide: true },
      {
        inputAction: InputAction.IA_JUMP,
        hide: false,
        icon: { tex: { $case: 'texture', texture: { src: 'assets/Images/banana.png' } } }
      }
    ]
  })
}
```

## Worked example — full custom touch UI

Clear the native controls entirely, then draw scene UI in their place (see the `build-ui` skill). Field-tested on the production mobile client: joystick, crosshair, and all eight gamepad buttons hidden as documented.

```typescript
import { engine, TouchScreenControls, InputAction } from '@dcl/sdk/ecs'

TouchScreenControls.create(engine.RootEntity, {
  hideJoystick: true,
  hideCrosshair: true,
  touchInputs: [
    InputAction.IA_POINTER,
    InputAction.IA_PRIMARY, // the E button
    InputAction.IA_SECONDARY, // the F button
    InputAction.IA_JUMP,
    InputAction.IA_ACTION_3,
    InputAction.IA_ACTION_4,
    InputAction.IA_ACTION_5,
    InputAction.IA_ACTION_6
  ].map((inputAction) => ({ inputAction, hide: true }))
})
```

Equivalent with helpers (they merge into the existing value, so order does not matter):

```typescript
TouchScreenControls.hideAll()
TouchScreenControls.hideJoystick()
TouchScreenControls.hideCrosshair()
```

Hiding the joystick removes the only native way to walk on mobile — replace it, or leave the scene unwalkable on purpose (a fixed-camera minigame). Gate this behind `isMobile()` only if the scene's desktop path differs; on desktop the component is a no-op either way.

## One owner for the touch controls

When several features hide or show controls (a dialog, a loading cover, a ride), derive the wanted `TouchScreenControls` value in one system each frame from the features' state (a table of named predicates such as `dialogOpen`, `riding`), compare it with the current value and write only when it differs. Then no close path can leave the joystick hidden, and no feature has to know about the others.

## Context button

A button bound through `uiInputBinding` whose action follows the aimed entity (Pick up, then Throw once the item is in hand). Changing `actions` while the button is held releases the held action (SKILL.md → *Restoring controls and gotchas*), so:

- **Latch the action from the button's own `onMouseDown` to its `onMouseUp`**, with a cap of about 1 s in case the release is missed. Read the release from the button, not from the game input: the mobile client reports a world `PET_UP` only to entities that registered one (**add-interactivity** → *Register every event type you read*).
- **The label needs hover results on mobile**, which arrive only for registered hover events (same section). Keep the last aimed action for about 0.25 s after the hover leaves, so the label does not flicker when the crosshair slips off an edge.

## Helper semantics

All helpers read the current `RootEntity` value, mutate a copy, and `createOrReplace` it — safe to call from anywhere, any number of times.

- `hide(actions)` merges per-action: an existing entry for that action keeps its `icon` and only flips `hide` to `true`.
- `hideAll()` is `hide(ALL_BUTTONS)` over the eight gamepad actions.
- `showAll()` sets `touchInputs` to `[]` — it does not flip `hide` to `false`. **Any custom `icon` set through `touchInputs` is discarded.** Re-apply icons after calling it. With the empty list, all eight buttons show.
- `showDefault()` merges instead: existing entries keep their `icon` and their position in the list, every entry is flipped to `hide: false`, then `IA_SECONDARY` and `IA_ACTION_3`..`IA_ACTION_6` are set to `hide: true` (appended if they were absent). This is the one helper that restores the scene's starting HUD without losing icons.
- `showAll()` and `showDefault()` never touch `hideJoystick` / `hideCrosshair`; use `showJoystick()` / `showCrosshair()`.
- All four button-visibility helpers (`hide`, `hideAll`, `showAll`, `showDefault`) also mark the scene as having chosen its buttons, which suppresses the SDK's default write when they run before the first frame — see SKILL.md → *The default button set*.
- No helper clears `mainAction`; `setMainAction` only sets it, and never un-hides the button. To go back to the default central button, write the component directly with `mainAction` omitted.
- `TouchScreenControls.deleteFrom(engine.RootEntity)` removes the scene's config, and all eight buttons show.
