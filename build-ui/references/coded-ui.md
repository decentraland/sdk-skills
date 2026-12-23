# Coded UI — free-form React-ECS

Read this only when **Choosing the mode** in `SKILL.md` sent a UI (or one panel of it) to the coded path: the UI is data-driven or dynamic in a way the Creator Hub UI editor cannot represent. Everything in `SKILL.md` about elements, sizing, placement and pointer blocking still applies. This file adds the freedom the editor takes away — and the rules that come with it. Full prop tables live in `ui-components.md`.

## Setup

### File: src/ui.tsx

Use this path only in a scene with no editable component under `src/ui/`. Once one exists, the Creator Hub moves `src/ui.tsx` to `src/ui.tsx.bak` and deletes it on every aggregator regeneration, so the coded UI disappears without an error: put it in a module outside `src/ui/` registered with `addUiRenderer` instead (**Hybrid scenes** below).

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
    {/* Labels always declare an explicit box — an unset text dimension is
        measured on Bevy but contributes 0 to layout on Unity. */}
    <Label value="Hello Decentraland!" fontSize={24} uiTransform={{ width: 400, height: 40 }} />
  </UiEntity>
)

export function setupUi() {
  ReactEcsRenderer.setUiRenderer(MyUI, { virtualWidth: 1920, virtualHeight: 1080 })
}
```

### File: src/index.ts

```typescript
import { setupUi } from './ui'

export function main() {
  setupUi()
}
```

Canonical renderer call — use verbatim unless the user specifies otherwise:

```tsx
ReactEcsRenderer.setUiRenderer(MyUI, { virtualWidth: 1920, virtualHeight: 1080 })
```

Only one `setUiRenderer` per scene. **A second call does not throw — it silently overwrites the first** (`system.ts` just assigns `uiComponent = ui`), so only the last root renders and the earlier UI vanishes with no error. Independent modules go through `addUiRenderer` (below). The renderer function may also return an **array** — `setUiRenderer(() => [PanelA(), PanelB()])` — where later items render on top of earlier ones.

## DEFAULT RULE: always set the virtual screen size to 1920x1080

The SDK uses a virtual screen to scale UI consistently across display resolutions: when a virtual size is active, all pixel values in `uiTransform` are relative to the virtual canvas, not the physical screen.

**Whenever you generate coded UI, pass `{ virtualWidth: 1920, virtualHeight: 1080 }` to `setUiRenderer` and `addUiRenderer` by default — without waiting for the user to ask.** Only deviate if the user explicitly requests a different reference resolution. (The editable aggregator is generated without options and gets the platform default — the same canvas.)

Why: pixel values are only meaningful against a reference resolution. Stating it pins the layout intent instead of leaving it to a per-platform default that differs between mobile and desktop. `1920x1080` matches the most common displays and the assumption in most community examples.

The options argument is optional at the API level. **On SDK 7.26.0+, omitting it does not mean "no scaling"** — a platform default applies:

| Case | Resulting virtual screen |
|---|---|
| No virtual size passed, non-mobile | `1920x1080` |
| No virtual size passed, mobile | `1600x720` |
| A 16:9 size passed (e.g. `1920x1080`), mobile | overridden to `1600x720`, logged once to console |
| A non-16:9 size passed | used as-is on every platform |
| A size with any value `<= 0` | virtual screen **disabled** — raw canvas pixels, no scaling. Silent: this is the documented opt-out |
| Only one of the two dimensions passed | also **disabled** (both are required), and logged once per size — treated as a mistake, not an opt-out |

The mobile 16:9 override exists because phone screens are much wider than 16:9 — a 16:9 canvas would letterbox the UI there.

So on 7.26.0+, `{ virtualWidth: 0, virtualHeight: 0 }` — not omitting the options — is how you opt into raw-pixel layout. Only do that if the user explicitly asks. **Below 7.26.0 there are no defaults: omitting the options is what disables scaling.** Because the default rule has you pass the size explicitly either way, generated code behaves identically on both sides of that boundary.

The virtual size is scene-wide, resolved as: the size on `setUiRenderer` wins → else the first `addUiRenderer` that passed one → else the platform default. Options carrying only a `screenInset` or `zIndex` don't count as a passed size. `setUiRenderer` wins the arbitration if it mentions *either* dimension, even when the size is incomplete and therefore invalid — `setUiRenderer(ui, { virtualWidth: 1920 })` disables the virtual screen for the whole scene and discards a valid size passed to any `addUiRenderer`. Never emit a single dimension.

API (verified against `@dcl/react-ecs` `src/system.ts`):

```ts
type UiScreenInset = 'device' | 'interactable' | 'none'
type UiRendererOptions = {
  virtualWidth?: number   // optional
  virtualHeight?: number  // optional
  screenInset?: UiScreenInset  // defaults to 'device'
  zIndex?: number              // 7.29.0+; stacking between renderers, higher in front. Default: first-render order, main UI at the back within a tick
}
setUiRenderer(ui: UiComponent, options?: UiRendererOptions): void
addUiRenderer(entity: Entity, ui: UiComponent, options?: UiRendererOptions): void
```

`screenInset` picks the area a renderer's UI is positioned in and is **per renderer**; `zIndex` stacks whole renderers. Both are detailed in `ui-components.md` (→ screenInset, → Renderer zIndex). **Do NOT wrap UI in `<ScreenInsetArea>` / `<InteractableArea>` while leaving the matching `screenInset` on the renderer** — the inset is applied twice. Rely on `screenInset`, or pass `screenInset: 'none'` and place the wrapper yourself.

## SDK VERSION GATE: 7.26.0 changed three UI-layout behaviors

**Check the scene's `@dcl/sdk` version in its `package.json` before relying on any row below.** `"latest"`, `"^7.x"` or a fresh `create-scene` project means current, so assume 7.26.0+ unless the pin says otherwise. (The editable path requires 7.26.0+ outright, so this gate only matters for coded UI on older scenes.)

| Behavior | 7.26.0 and later | Below 7.26.0 |
|---|---|---|
| **Virtual screen default** | Omitting the size applies `1920x1080` (`1600x720` mobile); a 16:9 size is overridden to `1600x720` on mobile; `<= 0` disables scaling | No default at all — omitting the size means raw canvas pixels, no scaling. `virtualWidth` / `virtualHeight` are **required** when the options object is passed |
| **`screenInset` option** | Exists, defaults to `'device'` — UI is inset from the device safe area automatically | **Does not exist.** Passing it is a type error. To inset UI you must wrap it in `<ScreenInsetArea>` / `<InteractableArea>` yourself |
| **UI scale factor and `vw` / `vh`** | `Math.min(canvasWidth / virtualWidth, canvasHeight / virtualHeight)`; `1vw` is 1% of canvas width, as in CSS | Both additionally divide by `devicePixelRatio`, so the same pixel value renders smaller on a high-density screen |

What this means when writing code:

- **Passing the virtual size explicitly is version-safe** — same layout on both sides. Prefer it always.
- **`screenInset` is not version-safe.** Only emit it on 7.26.0+. Below that, wrap in `<ScreenInsetArea>` instead — the wrapper is *correct* there, since there is no renderer-level inset to double up with. The renderer `zIndex` option is 7.29.0+.
- **Any code that recomputes the scale factor by hand must match the scene's SDK version** — most commonly drag sliders. Below 7.26.0 the `devicePixelRatio` divisor belongs in that formula; from 7.26.0 it does not. See `drag-slider.md`.
- **When migrating a scene up to 7.26.0+**, expect two visible shifts: UI that previously had no scaling now scales against a default virtual screen, and UI gains a device inset on mobile. An existing `<ScreenInsetArea>` wrapper starts double-applying — drop it or pass `screenInset: 'none'`.

## Convention: root `<UiEntity>` sets `width: '100%', height: '100%'`

Set it on the root returned to `setUiRenderer` / `addUiRenderer` whenever the UI uses absolute positioning. Do this by default. Rationale (**empirically verified**, tested in-engine June 2026):

- Without a full-canvas root, absolute-positioned children using `position: { top, right }` may fail to render entirely. In testing, a root with no explicit `width`/`height` caused a `top-right` positioned child to disappear while a `bottom-left` child rendered correctly. Adding the size fixed it.
- A full-canvas root gives absolute-positioned children a known, full-screen positioning context — the implicit assumption most HUD code makes.
- It avoids edge-case layout surprises with Yoga's default sizing for unspecified `width`/`height`.

Some engine test scenes that lay everything out with flow / `margin` (no absolute children) use a smaller root (`90%`, `50%`) and render fine — a full-canvas root is the safe default and never hurts.

**The corollary: that full-canvas root — and every other `100%`×`100%` wrapper — must stay pointer-transparent.** `uiTransform` and `uiBackground` only; never a listener, never `pointerFilter: 'block'` (`SKILL.md` → **Pointer blocking**).

## addUiRenderer (independent UI modules)

`ReactEcsRenderer.addUiRenderer(ownerEntity, MyWidget, { virtualWidth: 1920, virtualHeight: 1080 })` renders a UI module alongside the main UI without replacing it — smart items, modular scene components, or a coded panel next to an editable `src/ui/`. Remove with `ReactEcsRenderer.removeUiRenderer(owner)`; if the owner entity is destroyed, the UI is removed automatically. Re-registering the same owner replaces the renderer in place (new options applied).

A scene that only ever calls `addUiRenderer` still gets the platform default virtual screen and the default `'device'` inset — the defaults are not tied to the main renderer. The virtual size passed here is ignored if `setUiRenderer` already passed one; `screenInset` and `zIndex` are honored per renderer.

Register renderers at startup without waiting for the platform: react-ecs resolves the virtual size from the options and `isMobile()` on every tick (`resolveVirtualSize` in `system.ts`), so a renderer registered before the explorer answers moves to `1600x720` by itself on a phone. Wait for `getPlatform()` only for values your own code computes from it (a per-window scale, a layout table).

By convention the root returned to `addUiRenderer` follows the same shape as `setUiRenderer`: a full-canvas wrapper containing any absolute-positioned children.

```tsx
import ReactEcs, { ReactEcsRenderer, UiEntity, Label } from '@dcl/sdk/react-ecs'
import { engine } from '@dcl/sdk/ecs'

const MyWidget = () => (
  <UiEntity uiTransform={{ width: '100%', height: '100%' }}>
    <UiEntity uiTransform={{ positionType: 'absolute', position: { top: 150, right: 40 }, width: 120, height: 24 }}>
      <Label value="Widget" fontSize={16} uiTransform={{ width: '100%', height: '100%' }} />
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

Renderers stack in the order they first render, the latest on top (main UI at the back within a tick). To pin a module in front or behind regardless, pass `zIndex` in the options (SDK 7.29.0+; `0` means "unset", use a negative value to push behind):

```tsx
// A modal registered at module load, but meant to cover every later HUD element
ReactEcsRenderer.addUiRenderer(owner, Modal, { virtualWidth: 1920, virtualHeight: 1080, zIndex: 100 })
```

Keep scene renderers below `1000` — the Admin Tools smart item's toolkit UI lives there (`ui-components.md` → Renderer zIndex).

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

- The aggregator passes no size, so the `addUiRenderer` size becomes the scene-wide virtual size: `1920x1080` on desktop, overridden to `1600x720` on mobile — identical to the platform defaults the editable roots are designed against, so nothing shifts (follows from `getActiveVirtualSize` / `resolveVirtualSize` in `system.ts`).
- The coded renderer gets the default `'device'` inset once (no extra wrapper), while the editable `device` roots are inset twice on mobile (`SKILL.md` → **The aggregator**). On desktop both are zero.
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
        uiTransform={{ width: 300, height: 400, positionType: 'absolute', position: { top: '50%', left: '50%' } }}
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

`display: 'none'` hides an element without removing it. UI renders as a 2D overlay on top of the 3D scene.

The render function runs every frame, as a system at priority 100000 with no `dt`, so keep it to reading values. Game state, timers and countdowns advance in your own systems, never in the render callback; and nothing in it may change on every call (`Math.random()`, `Date.now()` text), or every UI element it touches is re-sent every frame. Resolve atlas UVs, `UiTexture` objects and lookup tables once (at init or on first open) into module variables, and rebuild strings and colours only when their input changes. Replace an object you change, never mutate it in place: react-ecs diffs props by reference, then by `JSON.stringify`, so a `Color4` or `uvs` array changed in place is never seen (`SKILL.md` → **The driver pattern**). The same goes for a cache of `UiTexture` objects keyed by `src` alone: a caller that sets `filterMode` on the shared object changes it for every user of that image, unseen by the renderer. Key the cache by every texture field, or hand out copies.

**`display: 'none'` skips the draw, not the render function.** A hidden element's props are still evaluated every frame, so every getter a pooled slot calls must answer before its feature is initialised and for an index past the current data: return a shared empty object (`EMPTY_ROW`), never `undefined.field`, and allocate nothing.

## Patterns

### Health bar

```tsx
let health = 100

const HealthBar = () => (
  <UiEntity
    uiTransform={{ width: 200, height: 20, positionType: 'absolute', position: { bottom: 20, left: '50%' } }}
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

For UI that interrupts gameplay (scoreboard, results, shop, rules card). On mobile the native jump / E / F / interaction buttons are drawn **over** the interactable area, so a large panel is partly covered and taps there go to the client. Hide the controls while the modal is open and restore them on close. `TouchScreenControls` is a no-op on desktop, so no `isMobile()` guard is needed. Optional: freeze the avatar too with `InputModifier` (desktop and mobile; no effect only in the legacy web explorer). **If the modal is dismissed with a key (`IA_PRIMARY` on a title or ending card), hiding the controls removes the only way forward on mobile** — give the card a tappable `uiInputBinding={{ actions: [InputAction.IA_PRIMARY] }}` button, or bind the card itself, or leave the controls visible (`SKILL.md` → **Placement**, item 3). In a scene that uses the UI Designer's MobileHUD panel, this runtime toggle fights the panel's static call (`SKILL.md` → **MobileHUD**).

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
  TouchScreenControls.showDefault()  // 7.32.0+; restores the scene's starting button set, icons intact (showAll() would reveal all eight and drop the icons). Below 7.32.0 use showAll()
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

Always route every close path (close button, timer, leaving the area) through `closeScoreboard()` so the controls are never left hidden. `InputModifier` on the player is a single component shared by every feature, so this `deleteFrom` also lifts a lock that a cutscene or another panel set: in a scene with other movement locks, take and release the lock through one owner (**advanced-input** → *One owner for the player lock*). If the modal is a **rules card**, keep its content to 3–5 short lines or a diagram image (`{baseDir}/SKILL.md` → *Rules: show, don't tell*).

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
      {/* Dark backing panel keeps white text legible over any background. Explicit sizes,
          not auto-sizing from the text: an unset text dimension contributes 0 on Unity. */}
      <UiEntity
        uiTransform={{ width: 900, height: 64, padding: { top: 8, bottom: 8, left: 24, right: 24 } }}
        uiBackground={{ color: Color4.create(0, 0, 0, 0.6) }}
      >
        <Label value={announcement} fontSize={40} color={Color4.White()} textAlign="middle-center" uiTransform={{ width: '100%', height: '100%' }} />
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

Set `overflow: 'scroll'` on a parent with fixed dimensions; content that exceeds it scrolls via drag or mouse wheel. The desktop client always draws both scrollbars on a scroll container, even when there is nothing to scroll (unity-explorer `UiElementUtils.cs`; react-ecs exposes no prop to hide them), and the scroll view takes the clicks over its area. Set `'scroll'` only while the content is taller than the box, and `'hidden'` otherwise. Values: `'hidden'` (clip), `'visible'` (overflow extends beyond parent), `'scroll'`.

```tsx
<UiEntity uiTransform={{ width: 300, height: 400, overflow: 'scroll', flexDirection: 'column' }}>
  {items.map((item, i) => (
    <UiEntity
      key={i}
      uiTransform={{ width: '100%', height: 80 }}
      uiBackground={{ color: i % 2 === 0 ? Color4.create(0.2, 0.2, 0.2, 1) : Color4.create(0.25, 0.25, 0.25, 1) }}
    >
      <Label value={item.name} fontSize={14} uiTransform={{ width: '100%', height: '100%' }} />
    </UiEntity>
  ))}
</UiEntity>
```

A typed function component rejects `key` (`TS2322`) unless its props type declares `key?: string | number`: React-ECS's JSX types have no `IntrinsicAttributes`. Add it to the props type; the component doesn't need to read it.

Fixed header + scrollable body with `flexGrow: 1`:

```tsx
<UiEntity uiTransform={{ width: 400, height: 500, flexDirection: 'column' }}>
  <UiEntity uiTransform={{ width: '100%', height: 60 }}>
    <Label value="Inventory" fontSize={20} textWrap="nowrap" uiTransform={{ width: '100%', height: '100%' }} />
  </UiEntity>
  <UiEntity uiTransform={{ width: '100%', flexGrow: 1, overflow: 'scroll', flexDirection: 'column' }}>
    {items.map((item, i) => (
      <UiEntity key={i} uiTransform={{ width: '100%', height: 80 }}>
        <Label value={item.name} fontSize={14} uiTransform={{ width: '100%', height: '100%' }} />
      </UiEntity>
    ))}
  </UiEntity>
</UiEntity>
```

### Inventory grid (flex wrap)

For a collection that can grow large, render a fixed pool of slots addressed by index and page through the data, rather than `.map()` over everything inside an `overflow: 'scroll'` box. Per-frame cost is then bounded by the page size, slot keys and per-slot animation targets stay stable across pages, and paging works from keys or buttons without a scroll gesture. The `.map()` form below suits small lists.

```tsx
<UiEntity uiTransform={{ width: 350, flexDirection: 'row', flexWrap: 'wrap' }}>
  {items.map((item, i) => (
    <UiEntity
      key={i}
      uiTransform={{ width: 70, height: 70, margin: 5, alignItems: 'center', justifyContent: 'center' }}
      uiBackground={{ color: Color4.create(0.3, 0.3, 0.3, 1) }}
      uiText={{ value: item.name, fontSize: 10 }}
      onMouseDown={() => selectItem(i)}
    />
  ))}
</UiEntity>
```

### Hover events (hand-tracked)

```tsx
<UiEntity
  uiTransform={{ width: 100, height: 40 }}
  onMouseEnter={() => { isHovered = true }}
  onMouseLeave={() => { isHovered = false }}
  uiBackground={{ color: isHovered ? Color4.White() : Color4.Gray() }}
/>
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

**Rotating a UI image.** `uiTransform` has no rotation, so rotate the *sampled texture* instead: the explorer draws a stretched background as one 4-vertex quad that takes the four UV pairs verbatim, so spinning the UV quad around (0.5, 0.5) spins the image inside a box that never moves. Only the picture turns: the element's bounds, hit area, children and text stay axis-aligned. Keep the element square (the texture would squash on a non-square box) and keep the art inside the inscribed circle with a transparent margin: past 45° the corners of the quad sample outside 0–1 and the explorer clamps to the edge pixels (`wrapMode` defaults to `'clamp'` in the Unity explorer and is forwarded when set), so an opaque edge smears. Pattern from the [ui-animations](https://github.com/decentraland/sdk7-goerli-plaza/tree/main/ui-animations) example (`ui_components/UISpinner.tsx`, degrees); radians below.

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

### Stacked panels via array return (verified in test scene 81,-3)

```tsx
ReactEcsRenderer.setUiRenderer(() => [Panel4(), Panel3(), Panel2(), Panel1()],
  { virtualWidth: 1920, virtualHeight: 1080 })
```

Each panel is a full-canvas root; later items render on top.

### Uncontrolled input — clear trick (verified in test scene 81,-3)

```tsx
let clearInput = false
function Panel() {
  const inputValue = clearInput ? ' ' : ''
  if (clearInput) clearInput = false
  return <Input value={inputValue} onChange={(v) => { typed = v }} />
}
// on submit: typed = ''; clearInput = true
```

### Responsive sizing from UiCanvasInformation

For a share of the screen, use a percent literal (`width: '80%'`). A percent is never multiplied by the UI scale factor, while numbers and `px` are (`@dcl/react-ecs` `uiTransform/utils.ts`): a `%` box holding fixed-px children overflows whenever the screen is narrower or wider than the virtual canvas. Size a box that holds px content in px. `UiCanvasInformation.width` / `height` are raw canvas pixels, and every px value in `uiTransform` is multiplied by the UI scale factor, so feeding canvas pixels (or your own `canvas / 1920` factor) into a size applies the fit twice: far too big on a high-density screen, too small in a small window. When code needs the screen size in the units it lays out in (to place one element against another), divide by the same contain-fit factor react-ecs uses:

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

### Dropdown driven externally

Drive `selectedIndex` from a module variable to control it from prev/next buttons:

```tsx
<Dropdown options={['Option A', 'Option B', 'Option C']} selectedIndex={selectedIdx}
  onChange={(idx) => { selectedIdx = idx }} fontSize={14} color={Color4.White()} disabled={false} />
```

## Editable equivalents

Every coded pattern above has an editable form; use it unless the pattern is genuinely data-driven.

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
| `TouchScreenControls` on open/close | driver reacts to `state.visible`; MobileHUD panel owns the static config |
