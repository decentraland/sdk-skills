# Coded UI — free-form React-ECS

Read this only when **Choosing the mode** in `SKILL.md` sent a UI (or one panel of it) to the coded path. Everything in `SKILL.md` about elements, sizing, placement and pointer blocking still applies. Prop tables: `ui-components.md`.

## Setup

### File: src/ui.tsx

Use this path only in a scene with no editable component under `src/ui/`: the Creator Hub deletes the file otherwise (`SKILL.md` → **Setup (editable)**), so there the coded UI goes in a module outside `src/ui/` (**Hybrid scenes** below).

```tsx
import ReactEcs, { ReactEcsRenderer, UiEntity, Label, Button } from '@dcl/sdk/react-ecs'

const MyUI = () => (
  // Required: root must fill the canvas for absolute positioning to work reliably.
  <UiEntity
    uiTransform={{
      width: '100%',
      height: '100%',
      justifyContent: 'center',
      alignItems: 'center'
    }}
  >
    <Label value="Hello Decentraland!" fontSize={24} textWrap="nowrap" uiTransform={{ width: 400, height: 40 }} />
  </UiEntity>
)

export function setupUi() {
  ReactEcsRenderer.setUiRenderer(MyUI, { virtualWidth: 1920, virtualHeight: 1080 })
}
```

Call `setupUi()` from `main()` in `src/index.ts`. The `setUiRenderer` call above is the canonical one: use it verbatim unless the user specifies otherwise, and only once per scene.

## DEFAULT RULE: always set the virtual screen size to 1920x1080

With a virtual size active, every pixel value in `uiTransform` is relative to the virtual canvas, not the physical screen. **Pass `{ virtualWidth: 1920, virtualHeight: 1080 }` to `setUiRenderer` and `addUiRenderer` by default, without waiting for the user to ask.** Deviate only if the user explicitly requests another reference resolution. Stating the size is version-safe: the layout is the same on both sides of the version gate below.

What each case gives on SDK 7.26.0+:

| Case | Resulting virtual screen |
|---|---|
| No virtual size passed | `1920x1080`; `1600x720` on mobile |
| A 16:9 size passed (e.g. `1920x1080`) | used as is; overridden to `1600x720` on mobile, logged once to console |
| A non-16:9 size passed | used as-is on every platform |
| A size with any value `<= 0` | virtual screen **disabled**: raw canvas pixels, no scaling. This is the silent, documented opt-out (`{ virtualWidth: 0, virtualHeight: 0 }`); only if the user explicitly asks |
| Only one of the two dimensions passed | also **disabled**, logged once per size. Never emit a single dimension |

The virtual size is scene-wide: the size on `setUiRenderer` wins → else the first `addUiRenderer` that passed one → else the platform default. Options carrying only a `screenInset` or `zIndex` don't count as a passed size. `setUiRenderer` wins if it mentions *either* dimension, so `setUiRenderer(ui, { virtualWidth: 1920 })` disables the virtual screen for the whole scene and discards a valid size passed to any `addUiRenderer`.

```ts
type UiScreenInset = 'device' | 'interactable' | 'none'
type UiRendererOptions = {
  virtualWidth?: number
  virtualHeight?: number
  screenInset?: UiScreenInset  // 7.26.0+, per renderer; defaults to 'device'
  zIndex?: number              // 7.29.0+, per renderer; stacking between renderers, higher in front
}
setUiRenderer(ui: UiComponent, options?: UiRendererOptions): void
addUiRenderer(entity: Entity, ui: UiComponent, options?: UiRendererOptions): void
```

`screenInset` and the wrapper components (never both): `ui-components.md` → *screenInset, ScreenInsetArea and InteractableArea*. Stacking: → *Renderer zIndex*.

## SDK VERSION GATE: 7.26.0 changed three UI-layout behaviors

**Check the scene's `@dcl/sdk` version in its `package.json` before relying on any row below.** `"latest"`, `"^7.x"` or a fresh `create-scene` project means current, so assume 7.26.0+ unless the pin says otherwise.

| Behavior | 7.26.0 and later | Below 7.26.0 |
|---|---|---|
| **Virtual screen default** | the table above | No default: omitting the options means raw canvas pixels, no scaling. `virtualWidth` / `virtualHeight` are **required** when the options object is passed |
| **`screenInset` option** | Exists, defaults to `'device'` | **Does not exist** (passing it is a type error). Wrap in `<ScreenInsetArea>` / `<InteractableArea>` yourself |
| **UI scale factor and `vw` / `vh`** | `Math.min(canvasWidth / virtualWidth, canvasHeight / virtualHeight)`; `1vw` is 1% of canvas width, as in CSS | Both additionally divide by `devicePixelRatio`, so the same pixel value renders smaller on a high-density screen |

- **Code that recomputes the scale factor by hand must match the scene's SDK version** (most commonly drag sliders, `drag-slider.md`).
- **When migrating a scene up to 7.26.0+**, expect UI that had no scaling to scale against a default virtual screen, and UI to gain a device inset on mobile. An existing `<ScreenInsetArea>` wrapper starts double-applying: drop it or pass `screenInset: 'none'`.

## Convention: root `<UiEntity>` sets `width: '100%', height: '100%'`

Do this by default on the root returned to `setUiRenderer` / `addUiRenderer`. Without a full-canvas root, absolute-positioned children may fail to render: a `top-right` child disappeared while a `bottom-left` one rendered correctly. A UI laid out only with flow / `margin` works with a smaller root, but the full-canvas root never hurts.

That root, and every other `100%`×`100%` wrapper, must stay pointer-transparent (`SKILL.md` → **Pointer blocking**).

## addUiRenderer (independent UI modules)

`ReactEcsRenderer.addUiRenderer(ownerEntity, MyWidget, { virtualWidth: 1920, virtualHeight: 1080 })` renders a UI module alongside the main UI without replacing it — smart items, modular scene components, or a coded panel next to an editable `src/ui/`. Remove with `ReactEcsRenderer.removeUiRenderer(owner)`; if the owner entity is destroyed, the UI is removed automatically. Re-registering the same owner replaces the renderer in place (new options applied).

A scene that only ever calls `addUiRenderer` still gets the platform default virtual screen and the default `'device'` inset — the defaults are not tied to the main renderer. The virtual size passed here is ignored if `setUiRenderer` already passed one; `screenInset` and `zIndex` are honored per renderer.

Register renderers at startup without waiting for the platform: react-ecs resolves the virtual size from the options and `isMobile()` on every tick, so a renderer registered before the explorer answers moves to `1600x720` by itself on a phone. Wait for `getPlatform()` only for values your own code computes from it (a per-window scale, a layout table).

```tsx
import ReactEcs, { ReactEcsRenderer, UiEntity, Label } from '@dcl/sdk/react-ecs'
import { engine } from '@dcl/sdk/ecs'

const MyWidget = () => (
  <UiEntity uiTransform={{ width: '100%', height: '100%' }}>
    <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 150, right: 40 }, width: 120, height: 24 }}>
      <Label value="Widget" fontSize={16} textWrap="nowrap" uiTransform={{ width: '100%', height: '100%' }} />
    </UiEntity>
  </UiEntity>
)

export function setupWidget() {
  const owner = engine.addEntity()
  ReactEcsRenderer.addUiRenderer(owner, MyWidget, { virtualWidth: 1920, virtualHeight: 1080 })
}

// To remove:
// ReactEcsRenderer.removeUiRenderer(owner)
```

To pin a module in front of or behind the others, pass `zIndex` (7.29.0+; `0` means "unset"; stay below `1000`: `ui-components.md` → *Renderer zIndex*):

```tsx
// A modal registered at module load, but meant to cover every later HUD element
ReactEcsRenderer.addUiRenderer(owner, Modal, { virtualWidth: 1920, virtualHeight: 1080, zIndex: 100 })
```

**Mount a large panel only while it is open.** `addUiRenderer` on open and `removeUiRenderer` once its exit animation has finished: a closed panel then costs nothing per frame, and the re-added renderer is the newest, so it lands on top of whatever opened since. Guard the delayed removal with a token so a quick reopen is not torn down:

```ts
let showToken = 0
export function closePanel() {
  const token = ++showToken
  startExitAnimation()
  timers.setTimeout(() => { if (token === showToken) ReactEcsRenderer.removeUiRenderer(panelOwner) }, 300)
}
export function openPanel() { ++showToken; ReactEcsRenderer.addUiRenderer(panelOwner, Panel, OPTIONS) }
```

Its buttons stay live until the removal: guard each action on the panel's logical open flag, not on whether it is drawn (`SKILL.md` → *Interaction layers*, two-variable exit gate). Always-on HUD pieces belong in the main renderer instead.

**One screen region, one owner.** When several independent modules can each put a panel in the same place (a bottom-centre HUD), the last one shown draws over the first and the last one hidden frees the region while another still uses it. Keep a module-level holder that a feature claims by name before drawing and releases on close; ambient UIs register a "hide yourself" callback so a claim can evict them, and a UI that must not be interrupted (a minigame in progress) registers none, so the claim fails.

## Hybrid scenes: a coded panel next to editable roots

The editable aggregator (`src/ui/index.tsx`) owns `setUiRenderer` with no options. Mount the coded part from a module **outside** `src/ui/` (e.g. `src/coded-ui/Inventory.tsx`) with `addUiRenderer` from `main()`:

```ts
// src/index.ts
import { setupUi } from './ui'                 // editable roots (generated aggregator)
import { registerUiBehaviors } from './ui-behaviors'
import { setupInventory } from './coded-ui/Inventory'

export function main() {
  setupUi()
  registerUiBehaviors()
  setupInventory()   // addUiRenderer(owner, Inventory, { virtualWidth: 1920, virtualHeight: 1080 })
}
```

- The aggregator passes no size, so the `addUiRenderer` size becomes the scene-wide one. `1920x1080` equals the platform defaults the editable roots are designed against, so nothing shifts.
- The coded renderer gets the default `'device'` inset once, while editable `device` roots are inset twice on mobile (`editor-behavior.md` → *Scene Inset*).
- Use the renderer `zIndex` option to put the coded panel above or below the editable HUD deterministically instead of relying on registration order.
- Keep the coded module's own state and systems in its file; the editable roots' `state` objects stay the driver's business. Tell the user which panel is not editable and why.

## State management

Use module-level variables for state (hooks exist only as `ReactEcs.useState` / `ReactEcs.useEffect`); the renderer re-renders every frame, so changes show immediately. Export functions to update state from game logic. Conditional rendering and `.map()` are fine here (this is exactly what makes the file non-editable):

```tsx
import { Color4 } from '@dcl/sdk/math'

let score = 0
let showMenu = false

const GameUI = () => (
  <UiEntity uiTransform={{ width: '100%', height: '100%' }}>
    {/* HUD - always visible */}
    <Label
      value={`Score: ${score}`}
      fontSize={20}
      textWrap="nowrap"
      uiTransform={{ width: 240, height: 30, positionType: 'absolute', position: { top: 150, right: 40 } }}
    />

    {/* Menu - conditionally shown */}
    {showMenu && (
      <UiEntity
        uiTransform={{ width: 300, height: 400, flexDirection: 'column', alignItems: 'center', positionType: 'absolute', position: { top: '50%', left: '50%' }, margin: { top: -200, left: -150 } }}
        uiBackground={{ color: Color4.create(0.1, 0.1, 0.1, 0.9) }}
      >
        <Label value="Game Menu" fontSize={24} textWrap="nowrap" uiTransform={{ width: '100%', height: 40, margin: { bottom: 12 } }} />
        <Button value="Resume" variant="primary" textWrap="nowrap" onMouseDown={() => { showMenu = false }} uiTransform={{ width: 200, height: 40 }} />
      </UiEntity>
    )}
  </UiEntity>
)

export function addScore(points: number) { score += points }
export function toggleMenu() { showMenu = !showMenu }
```

The render function runs every frame, as a system at priority 100000 with no `dt`, so keep it to reading values:

- Game state, timers and countdowns advance in your own systems, never in the render callback.
- Nothing in it may change on every call (`Math.random()`, `Date.now()` text), or every UI element it touches is re-sent every frame.
- Resolve atlas UVs, `UiTexture` objects and lookup tables once (at init or on first open) into module variables; rebuild strings and colours only when their input changes.
- Replace an object you change, never mutate it in place (`SKILL.md` → **The driver pattern**). A cache of `UiTexture` objects keyed by `src` alone has the same trap: a caller that sets `filterMode` on the shared object changes it for every user of that image, unseen by the renderer. Key the cache by every texture field, or hand out copies.

**`display: 'none'` skips the draw, not the render function.** A hidden element's props are still evaluated every frame, so every getter a pooled slot calls must answer before its feature is initialised and for an index past the current data: return a shared empty object (`EMPTY_ROW`), never `undefined.field`, and allocate nothing.

## Patterns

### Health bar

```tsx
let health = 100

const HealthBar = () => (
  <UiEntity
    uiTransform={{ width: 200, height: 20, positionType: 'absolute', position: { bottom: 20, left: '50%' }, margin: { left: -100 } }}
    uiBackground={{ color: Color4.create(0.3, 0.3, 0.3, 0.8) }}
  >
    <UiEntity
      uiTransform={{ width: `${health}%`, height: '100%' }}
      uiBackground={{ color: Color4.create(0.2, 0.8, 0.2, 1) }}
    />
  </UiEntity>
)
```

**Textured fill (stars, a painted gauge):** shrink the element and sample the same share of the texture, so the art is revealed rather than squashed. No clipping parent is needed.

```tsx
// f in 0..1; for a vertical fill, shrink height and crop V instead
<UiEntity
  uiTransform={{ width: 64 * f, height: 64, display: f > 0 ? 'flex' : 'none' }}
  uiBackground={{ textureMode: 'stretch', texture: { src: 'assets/Images/star.png' }, uvs: [0, 0, 0, 1, f, 1, f, 0] }}
/>
```

Rebuild the `uvs` array only when `f` changes (`uvs` apply only in `stretch` mode: `ui-components.md` → Backgrounds).

### Modal dialog / OK prompt

One-button confirmation. A two-button choice adds a second `Button` and an `onReject` handler.

```tsx
let promptOpen = false
let promptText = ''
let onPromptAccept = () => {}

export function showPrompt(text: string, onAccept: () => void) {
  promptText = text
  onPromptAccept = onAccept
  promptOpen = true
}

const OkPrompt = () => {
  if (!promptOpen) return null
  return (
    <UiEntity
      uiTransform={{ width: '100%', height: '100%', positionType: 'absolute', alignItems: 'center', justifyContent: 'center' }}
      uiBackground={{ color: Color4.create(0, 0, 0, 0.5) }}
    >
      <UiEntity
        uiTransform={{ width: 400, height: 200, flexDirection: 'column', alignItems: 'center', justifyContent: 'space-between', padding: 20 }}
        uiBackground={{ color: Color4.create(0.15, 0.15, 0.15, 1) }}
      >
        <Label value={promptText} fontSize={20} color={Color4.White()} textAlign="middle-center" uiTransform={{ width: '100%', height: 100 }} />
        <Button
          value="OK"
          variant="primary"
          textWrap="nowrap"
          uiTransform={{ width: 120, height: 40 }}
          onMouseDown={() => { promptOpen = false; onPromptAccept() }}
        />
      </UiEntity>
    </UiEntity>
  )
}
```

The `100%`×`100%` backdrop deliberately has **no** pointer handler and no `pointerFilter`: only the `OK` button does. If the modal should swallow background clicks while open, add `pointerFilter: 'block'` to the backdrop as a conscious choice — safe here only because the component returns `null` when closed, so the blocking rect does not exist the rest of the time.

### Full-screen modal that hides the touch controls

For UI that interrupts gameplay (scoreboard, results, shop, rules card): hide the native controls while it is open and restore them on close. Why, the `showDefault()` / `showAll()` versions, and the tap path a key-dismissed card needs: `SKILL.md` → **Placement**, items 3 and 4. `TouchScreenControls` is a no-op on desktop, so no `isMobile()` guard is needed. In a scene with a MobileHUD panel this toggle fights the panel's static call (`SKILL.md` → **MobileHUD**).

```tsx
import { engine, InputModifier, TouchScreenControls } from '@dcl/sdk/ecs'
import { Color4 } from '@dcl/sdk/math'

let scoreboardOpen = false

export function openScoreboard() {
  scoreboardOpen = true
  TouchScreenControls.hideAll()
  TouchScreenControls.hideJoystick()
  InputModifier.createOrReplace(engine.PlayerEntity, {
    mode: InputModifier.Mode.Standard({ disableAll: true })
  })
}

export function closeScoreboard() {
  scoreboardOpen = false
  TouchScreenControls.showDefault()  // 7.32.0+; below it use showAll()
  TouchScreenControls.showJoystick()
  InputModifier.deleteFrom(engine.PlayerEntity)
}

const Scoreboard = () => {
  if (!scoreboardOpen) return null
  return (
    <UiEntity
      uiTransform={{ width: '100%', height: '100%', positionType: 'absolute', alignItems: 'center', justifyContent: 'center' }}
      uiBackground={{ color: Color4.create(0, 0, 0, 0.7) }}
    >
      <UiEntity
        uiTransform={{ width: 700, height: 500, flexDirection: 'column', alignItems: 'center', justifyContent: 'space-between', padding: 24 }}
        uiBackground={{ color: Color4.create(0.12, 0.12, 0.12, 1) }}
      >
        <Label value="Scoreboard" fontSize={32} textWrap="nowrap" color={Color4.White()} uiTransform={{ width: '100%', height: 48 }} textAlign="middle-center" />
        {/* rows … */}
        <Button value="Close" variant="primary" textWrap="nowrap" uiTransform={{ width: 160, height: 48 }} onMouseDown={closeScoreboard} />
      </UiEntity>
    </UiEntity>
  )
}
```

Always route every close path (close button, timer, leaving the area) through `closeScoreboard()` so the controls are never left hidden. `InputModifier` on the player is a single component shared by every feature, so this `deleteFrom` also lifts a lock that a cutscene or another panel set: in a scene with other movement locks, take and release the lock through one owner (**advanced-input** → *One owner for the player lock*). If the modal is a **rules card**, keep its content to 3–5 short lines or a diagram image (`SKILL.md` → **Rules: show, don't tell**).

### Timed announcement

Centered flash message that clears itself. Uses `timers.setTimeout` from `@dcl/sdk/ecs` (not the native global).

```tsx
import { timers } from '@dcl/sdk/ecs'
import { Color4 } from '@dcl/sdk/math'

let announcement = ''

export function announce(text: string, seconds: number = 3) {
  announcement = text
  timers.setTimeout(() => { announcement = '' }, seconds * 1000)
}

const Announcement = () => {
  if (!announcement) return null
  return (
    <UiEntity
      uiTransform={{ width: '100%', height: '100%', positionType: 'absolute', alignItems: 'center', justifyContent: 'center' }}
    >
      {/* Dark backing panel keeps white text legible over any background */}
      <UiEntity
        uiTransform={{ width: 900, height: 64, padding: { top: 8, bottom: 8, left: 24, right: 24 } }}
        uiBackground={{ color: Color4.create(0, 0, 0, 0.6) }}
      >
        <Label value={announcement} fontSize={40} textWrap="nowrap" color={Color4.White()} textAlign="middle-center" uiTransform={{ width: '100%', height: '100%' }} />
      </UiEntity>
    </UiEntity>
  )
}
```

Mount `OkPrompt` and `Announcement` as children of the root UI component so they overlay the rest of the HUD. Both full-screen wrappers carry **no** pointer handler and no `pointerFilter`.

### Notification stack

Several toasts at once, queued per screen position. Rules (no `.map()` over a growing list):

- **A fixed pool per position, one slot more than the visible limit**, so the evicted toast can animate out while the new one animates in. Write the slots out by hand or `.map()` over the fixed pool.
- **Callers hold a notification id, never a slot index.** A slot is reused as soon as it frees, so a stale index would hide whichever toast took it.
- **Lower limits on mobile** (e.g. 5 per position on desktop, 2 on a phone), read on each request, since `isMobile()` settles after startup.
- **Resolve everything the view reads when a slot is bound** (text, colours, a new background object per binding so the renderer sees the change); render only reads.
- **Only clickable toasts block the pointer** (`pointerFilter: 'block'` and a handler); the rest stay click-through.
- **Toasts other players can trigger** (a broadcast) are clamped on receipt: duration, text length, font size, scale, icons limited to the scene's own `assets/` paths (**multiplayer-sync** → `references/networking-patterns.md` → *MessageBus Typed Payloads*).

### Scrollable container

Set `overflow: 'scroll'` on a parent with fixed dimensions; content that exceeds it scrolls via drag or mouse wheel. The desktop client always draws both scrollbars on a scroll container, even when there is nothing to scroll (react-ecs has no prop to hide them), and the scroll view takes the clicks over its area. Set `'scroll'` only while the content is taller than the box, and `'hidden'` otherwise. Values: `'hidden'` (clip), `'visible'` (overflow extends beyond parent), `'scroll'`.

```tsx
<UiEntity uiTransform={{ width: 300, height: 400, overflow: 'scroll', flexDirection: 'column' }}>
  {items.map((item, i) => (
    <UiEntity
      key={i}
      uiTransform={{ width: '100%', height: 80 }}
      uiBackground={{ color: i % 2 === 0 ? Color4.create(0.2, 0.2, 0.2, 1) : Color4.create(0.25, 0.25, 0.25, 1) }}
    >
      <Label value={item.name} fontSize={14} textWrap="nowrap" uiTransform={{ width: '100%', height: '100%' }} />
    </UiEntity>
  ))}
</UiEntity>
```

A typed function component rejects `key` (`TS2322`) unless its props type declares `key?: string | number`. The component doesn't need to read it.

Fixed header + scrollable body with `flexGrow: 1`:

```tsx
<UiEntity uiTransform={{ width: 400, height: 500, flexDirection: 'column' }}>
  <UiEntity uiTransform={{ width: '100%', height: 60 }}>
    <Label value="Inventory" fontSize={20} textWrap="nowrap" uiTransform={{ width: '100%', height: '100%' }} />
  </UiEntity>
  <UiEntity uiTransform={{ width: '100%', flexGrow: 1, overflow: 'scroll', flexDirection: 'column' }}>
    {items.map((item, i) => (
      <UiEntity key={i} uiTransform={{ width: '100%', height: 80 }}>
        <Label value={item.name} fontSize={14} textWrap="nowrap" uiTransform={{ width: '100%', height: '100%' }} />
      </UiEntity>
    ))}
  </UiEntity>
</UiEntity>
```

### Inventory grid (flex wrap)

For a collection that can grow large, render a fixed pool of slots addressed by index and page through the data, rather than `.map()` over everything inside an `overflow: 'scroll'` box. Per-frame cost is then bounded by the page size, slot keys and per-slot animation targets stay stable across pages, and paging works from keys or buttons without a scroll gesture. The `.map()` form below suits small lists.

```tsx
<UiEntity uiTransform={{ width: 360, flexDirection: 'row', flexWrap: 'wrap' }}>
  {items.map((item, i) => (
    <UiEntity
      key={i}
      uiTransform={{ width: 110, height: 70, margin: 5, alignItems: 'center', justifyContent: 'center' }}
      uiBackground={{ color: Color4.create(0.3, 0.3, 0.3, 1) }}
      uiText={{ value: item.name, fontSize: 16 }}
      onMouseDown={() => selectItem(i)}
    />
  ))}
</UiEntity>
```

### Tween-driven motion

A `Tween` on an entity that has only a `Transform` gives coded UI every SDK easing for free: the Explorer animates the entity and writes its `Transform` back, and the render reads it into sizes and offsets.

```tsx
import { engine, Transform, Tween, EasingFunction } from '@dcl/sdk/ecs'
import { Vector3 } from '@dcl/sdk/math'

const pulse = engine.addEntity()
Transform.create(pulse, { scale: Vector3.One() })

export function press() {
  Tween.createOrReplace(pulse, {
    mode: Tween.Mode.Scale({ start: Transform.get(pulse).scale, end: Vector3.create(0.9, 0.9, 0.9) }),
    duration: 120,
    easingFunction: EasingFunction.EF_EASEOUTQUAD
  })
}

// in render: const s = Transform.get(pulse).scale.x
// <UiEntity uiTransform={{ width: 96 * s, height: 96 * s }} … />
```

- Start from the entity's current value (`Transform.get(pulse).scale`), so an interrupted animation continues from where it is.
- Remove the `Tween` (or the entity) when the motion ends: a finished `Tween` left on the entity still costs a serialization every tick (**animations-tweens** → *Delete a one-shot `Tween` once it completes*).
- In editable UI the multiplication freezes the node: move the easing to a driver (`adapting-coded-ui.md` §2).
- **One entity per value that can animate at the same time.** An entity holds one `Tween`, so a slide that can start while a progress bar runs needs two entities. Carry each 0..1 value on its own axis (`position.x` for a slide, `scale.x` for a progress bar); an overshooting easing (`EF_EASEOUTBACK`) then reads as a slide past the rest position.
- **A timed bar is a linear tween** over the same duration as the auto-hide timer it shows.
- **Chain stages with `TweenSequence`**, not with `timers.setTimeout` between `Tween`s: an interrupted sequence of timers still fires its later stages.
- **Snap to rest** (resetting a pooled slot) with `Tween.deleteFrom(entity)` plus a direct `Transform` write.
- **Content sized by a spawn tween that starts at 0 stays invisible on any path that skips the tween** (reopening an already-open panel, a reused slot): set the rest value whenever the animation is not run.
- **Several staggered elements from one clock:** a system advances one phase time; each element computes its own offset and alpha from `phaseTime - index * stagger` in render. Move an in-flow element with `positionType: 'relative'` and `position: { top: offset }`: the offset does not reflow its siblings.

### Texture UV helpers (sprite sheets, rotation)

Static crops and the UV order are in `ui-components.md` → Backgrounds. Computed UVs are coded-only (in editable UI a driver writes a `number[]` state variable — `driver-pattern.md` `*SpinUvs`).

```tsx
function getFrameUVs(col: number, row: number, totalCols: number, totalRows: number): number[] {
  const stepU = 1 / totalCols
  const stepV = 1 / totalRows
  const left = col * stepU
  const right = (col + 1) * stepU
  const top = 1 - row * stepV
  const bottom = 1 - (row + 1) * stepV
  return [left, bottom, left, top, right, top, right, bottom]
}

// Display column 2, row 0 of a 4x2 sprite sheet
<UiEntity
  uiTransform={{ width: 128, height: 128 }}
  uiBackground={{ textureMode: 'stretch', texture: { src: 'images/spritesheet.png' }, uvs: getFrameUVs(2, 0, 4, 2) }}
/>
```

**Rotating a UI image.** `uiTransform` has no rotation, so rotate the *sampled texture*: spinning the UV quad around (0.5, 0.5) spins the image inside a box that never moves. Only the picture turns: bounds, hit area, children and text stay axis-aligned. Keep the element square (the texture would squash otherwise) and the art inside the inscribed circle with a transparent margin: past 45° the quad's corners sample outside 0–1 and clamp to the edge pixels (`wrapMode` defaults to `'clamp'`), so an opaque edge smears. Another worked example: [ui-animations](https://github.com/decentraland/sdk7-goerli-plaza/tree/main/ui-animations) (`ui_components/UISpinner.tsx`, degrees; radians below).

```tsx
function rotate2D(angle: number, x: number, y: number, cx: number, cy: number): number[] {
  const cos = Math.cos(angle)
  const sin = Math.sin(angle)
  return [cos * (x - cx) - sin * (y - cy) + cx, sin * (x - cx) + cos * (y - cy) + cy]
}

// Rotates the full-texture quad around its center; same 8-float order as a static crop
function rotateUVs(angle: number): number[] {
  const uv00 = rotate2D(angle, 0, 0, 0.5, 0.5)
  const uv01 = rotate2D(angle, 0, 1, 0.5, 0.5)
  const uv11 = rotate2D(angle, 1, 1, 0.5, 0.5)
  const uv10 = rotate2D(angle, 1, 0, 0.5, 0.5)
  return [uv00[0], uv00[1], uv01[0], uv01[1], uv11[0], uv11[1], uv10[0], uv10[1]]
}

let spinnerAngle = 0
engine.addSystem((dt: number) => { spinnerAngle = (spinnerAngle + dt * 5) % (Math.PI * 2) })

// rotateUVs allocates a new array each frame. For a steady spin, precompute a full turn once
// (e.g. 64 steps: const SPIN = Array.from({ length: 64 }, (_, i) => rotateUVs(i * Math.PI / 32)))
// and render SPIN[step]; the fixed arrays also satisfy the "replace, don't mutate" diff rule.

// Square element, square texture with transparent corners (e.g. a ring on a 128x128 transparent PNG)
<UiEntity
  uiTransform={{ width: 128, height: 128 }}
  uiBackground={{
    textureMode: 'stretch',
    texture: { src: 'images/spinner.png', wrapMode: 'clamp' },
    uvs: rotateUVs(spinnerAngle)
  }}
/>
```

### Stacked panels via array return

```tsx
ReactEcsRenderer.setUiRenderer(() => [Panel4(), Panel3(), Panel2(), Panel1()],
  { virtualWidth: 1920, virtualHeight: 1080 })
```

Each panel is a full-canvas root; later items render on top.

### Responsive sizing from UiCanvasInformation

- For a share of the screen, use a percent literal (`width: '80%'`). A percent is never multiplied by the UI scale factor, while numbers and `px` are, so a `%` box holding fixed-px children overflows whenever the screen is narrower or wider than the virtual canvas. Size a box that holds px content in px.
- `UiCanvasInformation.width` / `height` are raw canvas pixels. Feeding them (or your own `canvas / 1920` factor) into a size applies the fit twice: far too big on a high-density screen, too small in a small window.
- When code needs the screen size in the units it lays out in (to place one element against another), divide by the same contain-fit factor react-ecs uses:

```typescript
// index.ts: canvas size in virtual px, refreshed each frame
import { isMobile } from '@dcl/sdk/platform'
export const canvasInfo = { width: 1920, height: 1080 }

engine.addSystem(() => {
  const c = UiCanvasInformation.getOrNull(engine.RootEntity)
  if (!c) return
  // the active virtual size: 1920x1080 passed to the renderer, overridden to 1600x720 on mobile (7.26.0+)
  const [vw, vh] = isMobile() ? [1600, 720] : [1920, 1080]
  const scale = Math.min(c.width / vw, c.height / vh)
  canvasInfo.width = c.width / scale
  canvasInfo.height = c.height / scale
})
```

```tsx
// ui.tsx: one of the two equals the virtual size, the other grows on wider or taller screens
<UiEntity uiTransform={{ width: canvasInfo.width - 200, height: 120 }} />
```

Only with the virtual screen disabled (`{ virtualWidth: 0, virtualHeight: 0 }`, or no size below 7.26.0) are canvas pixels layout units as they stand.

**A cursor position goes through the same factor.** `PrimaryPointerInfo.screenCoordinates` is in canvas pixels: in a `screenInset: 'none'` renderer the virtual position is `x / scale`, `y / scale` with the one `scale` above, read every frame (the window can be resized). Mapping each axis on its own (`x / c.width * 1920`, `y / c.height * 1080`) drifts from the cursor on any window that is not 16:9, and the constants are wrong on mobile's `1600x720`. In an inset renderer, also subtract that area's margins first.

## Editable equivalents

Use the editable form unless the pattern is genuinely data-driven.

| Coded pattern | Editable form |
|---|---|
| `{cond && <X/>}` / `return null` | `useInteraction` `active` `display: 'none'` gate on the element being hidden |
| `${health}%` fill width | driver writes `fillPx` (px) against the literal track width (`component-template.md` §5) |
| `timers.setTimeout` auto-hide | driver decrements `hideIn` per frame and flips `visible` |
| hand-tracked `isHovered` | `hover` / `press` layers |
| `.map()` over a fixed set | unrolled siblings; a `@ui-component` file for the row |
| `.map()` over runtime data | **stays coded** (own module, `addUiRenderer`) |
| `uiText` bag on a `UiEntity` | a `Label` child |
| computed UVs (spinner) | driver writes a `number[]` state variable bound to `uvs` |
| `canvasInfo.width * 0.8` | a percent literal (`'80%'`), or a driver px variable converted to virtual px (Responsive sizing above) |
| array-return stacking | tree order inside one root, or separate roots in the aggregator |
| `TouchScreenControls` on open/close | driver reacts to `state.visible` |
