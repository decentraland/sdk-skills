# TouchScreenControls: fields, helpers, button layout, icons, examples

SDK **7.26.0+**; `showDefault()` and the default button set need **7.32.0+**. Component id `1218` (`PBTouchScreenControls`), on `engine.RootEntity`.

**In a Creator Hub scene that uses the UI Designer, the MobileHUD panel owns this component** through `src/mobile-hud.ts`. Do not hand-write it there: see the **build-ui** skill > "MobileHUD".

## Fields

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `touchInputs` | `PBTouchScreenControls_TouchInput[]` | `[]` | Per-button overrides. A button not listed is **shown** with its default glyph, so a hand-written list that omits `IA_ACTION_3`..`IA_ACTION_6` reveals them. |
| `mainAction` | `InputAction \| undefined` | `undefined` | Which action the large central button triggers. Unset: `IA_JUMP`. |
| `hideJoystick` | `boolean` | `false` | Removes the native virtual joystick. |
| `hideCrosshair` | `boolean` | `false` | Hides the on-screen crosshair / reticle. |

`TouchInput` entry: `{ inputAction: InputAction, hide: boolean, icon?: TextureUnion }`. The TypeScript type requires `hideJoystick`, `hideCrosshair`, `touchInputs` and each entry's `hide`.

**Only the eight gamepad actions map to a button** (`IA_POINTER`, `IA_PRIMARY`, `IA_SECONDARY`, `IA_JUMP`, `IA_ACTION_3`..`IA_ACTION_6`). A `touchInputs` entry naming any other `InputAction` has no effect, and a `mainAction` that isn't one of them falls back to `IA_JUMP`.

## Helpers

Methods of `TouchScreenControls`. Each merges into the current `RootEntity` value: safe from anywhere, any number of times. A raw `createOrReplace` replaces the whole config instead.

| Helper | Effect |
| --- | --- |
| `hide(actions: InputAction[])` | Hides the given buttons; an existing entry keeps its `icon`. |
| `hideAll()` | Hides all eight. |
| `showDefault()` | **7.32.0+.** Restores the default set: three visible, the other five hidden. Existing entries keep their `icon` and list position, so this is the restore to use after a full-screen UI closes or after a `createOrReplace` that sets icons. On older SDKs the only restore is `showAll()`. |
| `showAll()` | Resets `touchInputs` to `[]`: **all eight** show, and **any custom `icon` is discarded**. Re-apply icons afterwards. |
| `setMainAction(action: InputAction)` | Sets the central button's action. Never un-hides the button. No helper clears it: write the component with `mainAction` omitted. |
| `hideJoystick()` / `showJoystick()` | Toggle the joystick. |
| `hideCrosshair()` / `showCrosshair()` | Toggle the crosshair. |

The four button-visibility helpers never touch `hideJoystick`, `hideCrosshair` or `mainAction`. `TouchScreenControls.deleteFrom(engine.RootEntity)` removes the config, and all eight buttons show.

## When the SDK writes the default set

On 7.32.0+ the SDK writes the default set (`IA_JUMP`, `IA_POINTER`, `IA_PRIMARY` visible, the other five hidden) onto `RootEntity` at scene start **unless the scene already chose its buttons**, meaning either:

- `hide()`, `hideAll()`, `showAll()` or `showDefault()` already ran (the joystick, crosshair and `setMainAction` helpers do **not** count); or
- the `RootEntity` value already lists at least one button, e.g. authored in `main.composite` or written by the MobileHUD panel.

**Where you call the helper changes the result.** The default is applied between module evaluation and the first frame, and `main()` runs *inside* the first frame:

| Call site | Result | Visible after `hide([InputAction.IA_POINTER])` |
| --- | --- | --- |
| Top level of `src/index.ts` | Suppresses the default entirely: only what you wrote applies, every other button shows. | seven buttons |
| Inside `main()`, or any later system | Layers on top of the default: the five default-hidden buttons stay hidden. | two buttons |

When the exact set matters, write it in full with `createOrReplace` instead of relying on a merge. To reveal `IA_SECONDARY` or the numbered buttons, name them with `hide: false`, or call `showAll()` and then `hide([...])` the ones the scene does not use (example: SKILL.md → *The default button set*).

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
| Set `mainAction` on a button that is also hidden | Hiding wins: the button stays hidden. That includes F and 1–4, which the default set hides, so show the button too. |
| Leave 5 or fewer buttons visible | All show directly (central button + up to 4 around it); no "+" overflow toggle. |
| Leave more than 5 buttons visible | The "+" takes the last slot: 4 show directly (central + 3), the rest sit behind the "+" overflow. |

So after `showAll()`, the central button and three around it show directly, and the other four sit behind the "+".

**It is a stack, not a swap.** Making `IA_PRIMARY` (E) the main action puts E in the big central slot and lands `IA_JUMP` in the **first cluster slot**, not in E's old position.

The "+" reflow (8, 6 and 5 visible) matches mobile app 1.16.3. [UNVERIFIED on a device: the `mainAction` re-pack order comes from the docs and the Creator Hub MobileHUD preview. Check slot order on a device when a layout depends on it.]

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
- The icon also appears in the hover hint of every pointer event bound to that `InputAction`. Without an override the hint shows the default glyph for `IA_POINTER` / `IA_JUMP`, a keycap letter for `IA_PRIMARY`, `IA_SECONDARY` and `IA_ACTION_3`–`6` (E, F, 1–4), the mapped key for any other action, and "Any" for `IA_ANY`. When `IA_POINTER` carries a weapon icon, keep pickups, talk and other non-shooting interactions on another action, such as `IA_SECONDARY`, and give it an icon of its own if a letter does not read.

## Raw form with state-driven icons

Re-call `createOrReplace` whenever the icons should follow scene state; tear down with `touchInputs: []`. From `33,20-spectate-mode`, which swaps zoom-in/zoom-out for raise/lower depending on whether a follow target is selected:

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

`33,20-spectate-mode` branches its HUD on `isMobile()`: it hides pointer-lock affordances, swaps keyboard instruction text for joystick/tap text, renders icon caps instead of W/A/S/D keycaps, and enlarges tap targets from 32 px to 48 px. 48 px is that scene's choice, not a published Decentraland minimum: start there and check on a device.

## Worked example — declutter and re-icon

Hide the joystick and give the central jump button a scene image. The numbered buttons are listed with `hide: true` although the default set already hides them: `createOrReplace` replaces the whole `touchInputs` list, so any button left out shows.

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

Clear the native controls entirely, then draw scene UI in their place (see the **build-ui** skill). Hiding the joystick removes the only native way to walk: replace it, or leave the scene unwalkable on purpose (a fixed-camera minigame).

```typescript
TouchScreenControls.hideAll()
TouchScreenControls.hideJoystick()
TouchScreenControls.hideCrosshair()
```

## One owner for the touch controls

When several features hide or show controls (a dialog, a loading cover, a ride), derive the wanted `TouchScreenControls` value in one system each frame from the features' state (a table of named predicates such as `dialogOpen`, `riding`), compare it with the current value and write only when it differs. Then no close path can leave the joystick hidden, and no feature has to know about the others.

## Context button

A button bound through `uiInputBinding` whose action follows the aimed entity (Pick up, then Throw once the item is in hand). Changing `actions` while the button is held releases the held action (SKILL.md → *Custom buttons with `uiInputBinding`*), so:

- **Latch the action from the button's own `onMouseDown` to its `onMouseUp`**, with a cap of about 1 s in case the release is missed. Read the release from the button, not from the game input: the mobile client reports a world `PET_UP` only to entities that registered one (**add-interactivity** → *Register every event type you read*).
- **The label needs hover results on mobile**, which arrive only for registered hover events (same section). Keep the last aimed action for about 0.25 s after the hover leaves, so the label does not flicker when the crosshair slips off an edge.
