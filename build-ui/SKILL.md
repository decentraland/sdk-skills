---
name: build-ui
description: "Build 2D screen-space UI for Decentraland scenes with React-ECS: HUDs, menus, dialogs, health bars, form inputs, sliders. Use for any on-screen UI, UI editable in the Creator Hub UI Designer, or adapting existing coded UI for the editor. For 3D in-world text see advanced-rendering; for clickable 3D objects see add-interactivity."
---

# Building UI with React-ECS

Decentraland SDK7 draws 2D overlays with a React-like JSX system (`@dcl/sdk/react-ecs`). There are two ways to write that code, and **the editable way is the default**:

| Mode | What it is | When |
|---|---|---|
| **Editable** (default) | React-ECS written to the contract the Creator Hub's 2D UI editor (UI Designer) can parse, render on a canvas and write back | Every HUD, menu, dialog, toast, scoreboard, settings panel, health bar, timer, slider: anything a designer may later restyle without touching code |
| **Coded** (corner case) | Free-form React-ECS: `.map()` over data, conditional subtrees, computed styles, helper components, any file layout | Only when the UI is data-driven or dynamic in a way the contract cannot express (**Choosing the mode**) |

Both are ordinary React-ECS and run anywhere; the editable contract is a *subset*. Do not ask the user which mode they want: pick editable unless the UI hits a coded-only trigger, and say so when it does.

**Every px is on a virtual canvas: 1920×1080 on desktop, 1600×720 on phones** (7.26.0+). A fixed-px panel designed on desktop must still fit 720 units of height: a 900-unit dialog runs off a phone screen. `UiCanvasInformation` reports raw screen pixels: choose a layout from them, but convert to virtual units before sizing anything (`{baseDir}/references/coded-ui.md` → *Responsive sizing from UiCanvasInformation*).

## When to use which UI approach

| Need | Approach | See |
|---|---|---|
| Screen-space HUD, menus, buttons, inputs | React-ECS (this skill) | below |
| 3D text floating in the world | `TextShape` + `Billboard` | **advanced-rendering** |
| Open a web page | `openExternalUrl` | **scene-runtime** |
| Open the client's map / backpack / places / events panel | `openExplorerUi`; `openExplorerUiAndWait` (`@dcl/sdk/explorer-ui`) resolves when the player closes it. Both need a user gesture | **scene-runtime** |
| Clickable objects in 3D space | pointer events | **add-interactivity** |
| On-screen buttons that fire InputActions (mobile) | `uiInputBinding` on a `UiEntity` + `TouchScreenControls` (7.26.0+) to hide the native joystick / crosshair / buttons. The client's own HUD (chat, profile, emote wheel) cannot be hidden | `{baseDir}/references/ui-components.md`, **advanced-input** |
| A custom font (`fontSrc`) on any text | Load **fonts** before writing it: `fontSrc` needs 7.31.0+ and fails silently below, always takes `font` as its fallback, and the desktop client shows only a shipped `.ttf`, not a Google Fonts family name | **fonts** |
| Text in the player's language | `getPlayerLanguage()` / `onPlayerLanguageChanged` from `@dcl/sdk/platform` (7.30.0+; BCP-47 tag). Returns `'en'` until the explorer answers: read it in a system (the driver), not at module scope | **advanced-input** → *Player language* |
| Login / nickname entry, chat box, friends list, emote menu, profile outfit editor, loading screen | **Don't build it**: the Explorer provides each one. Build a scene version only if the design needs a different one, such as a cover that hides the scene's own model loading (mount it first in `main()`, gate it with **add-3d-models** → `references/model-patterns.md` → *Waiting for every model*). A UI that picks a scene costume and writes it is fine | `{baseDir}/../create-scene/references/platform-provided.md`; scene outfits: **player-avatar** → *Dress the Player* |

## Choosing the mode

Send a UI, or just one panel of it, to **coded** only when it needs one of these, which the editor cannot represent:

- Rows built from a runtime collection (players, inventory items, chat messages) whose count is unknown at authoring time. A fixed set of up to a handful of rows is unrolled by hand and stays editable.
- Per-call arbitrary content: a function rendering different *structure* or a *set* of alternative textures per call (`showPopup(title, body, imageSrc)` with N images). One text slot per value and one `texture.src` per image is fine editable.
- Generic wrappers with children/slots (`<Card>{children}</Card>`): component refs take no children.
- Per-row draft objects, per-row closures, remount hacks for uncontrolled inputs.

Almost everything else that looks dynamic (fill bars, timers, eased motion, auto-hide, canvas-responsive px sizes, spinners) is a driver-maintained state variable and stays editable.

If only one panel needs coded, keep the rest editable and mount that panel separately (`{baseDir}/references/coded-ui.md` → *Hybrid scenes*). Tell the user which part is not editable and why. When adapting an existing coded UI, expect a **larger** result (unrolled loops and variants are the price of editability); report that trade-off rather than half-porting.

**Prerequisite:** `@dcl/sdk` **7.26.0+**. Below it, entering 2D mode shows "UI Editor Unavailable", an SDK-upgrade notice with an **Update SDK** button, instead of the canvas. The UI editor itself is always on in the Creator Hub.

## How the editor reads code

The editor has **no saved format of its own**: the `.tsx` files directly under `src/ui/` *are* the document. It parses them into a node tree and writes visual edits back at once as minimal text splices (no manual save); a 1 s disk watcher picks up external edits, so the files are live while the editor is open. Code the parser cannot statically understand degrades silently:

| Degradation | Trigger | Effect |
|---|---|---|
| **Frozen node** | any `uiTransform` / `uiBackground` value, or any `Label`/`Input`/`Dropdown` prop, that is neither a literal nor a bare `state.x` / `props.x` reference | node renders on the canvas, but the panel refuses **every** edit on it |
| **Opaque node** | unknown element name, a spread other than one `useInteraction` const, conditional/logical/`.map()` children, JSX comments | grey read-only block; **its children are not walked**, so the subtree disappears from the canvas |

Read `{baseDir}/references/editor-behavior.md` before hand-writing layout the editor will edit: layout axes, the Full Screen preset, Scene Inset, canvas tools, the Bevy freeze, the mobile preview's limits.

## Setup (editable)

### File layout

```
src/ui/
  index.tsx        <- GENERATED aggregator. Never hand-edit.
  interaction.tsx  <- reserved helper (useInteraction). Verbatim.
  platform.tsx     <- reserved helper (usePlatform). Verbatim.
  MyHud.tsx        <- a top-level UI root (rendered by the aggregator)
  KitToast.tsx     <- a reusable component (marked /** @ui-component */)
src/ui-behaviors.ts  <- driver: outside src/ui/, never parsed by the editor
src/mobile-hud.ts    <- GENERATED by the MobileHUD panel. Never hand-edit.
```

Steps for a new UI:

1. One component per file, `src/ui/<ComponentName>.tsx`. The basename is a PascalCase identifier **equal to the exported function name** (the editor ignores any other file), with exactly one exported component (the editor reads the first exported function that returns JSX). Every file starts with `/** @jsx ReactEcs.createElement */` and imports `ReactEcs` from `@dcl/sdk/react-ecs`. Use `//` comments only: `{/* JSX comments */}` are opaque.
2. Create `src/ui/interaction.tsx` and (for platform variants) `src/ui/platform.tsx` **verbatim** from `{baseDir}/references/interaction-helper.md`.
3. Write each component to **The contract**. Start from `{baseDir}/references/component-template.md`.
4. Write `src/ui/index.tsx` in the exact shape below and call `setupUi()` from `main()` in `src/index.ts`. Check first whether the editor already did both (next section).
5. **When you write `index.tsx` by hand, remove `src/ui.tsx` in the same change**: delete the template stub, or move a file holding real coded UI to `src/ui.tsx.bak` and port it. While both exist, `import { setupUi } from './ui'` resolves to `src/ui.tsx`, so the scene builds without errors and renders the stub's empty UI.
6. Put every clock, easing, timer, formatter and state machine in a `.ts` file **outside** `src/ui/` (**The driver pattern**).
7. Run the **Self-check list** over every file.

**The editor deletes `src/ui.tsx`.** Every time it regenerates the aggregator (also after the last root is removed) it moves the file to `src/ui.tsx.bak` with no warning, overwriting the previous backup; an empty file is deleted with no backup. Editable UI goes under `src/ui/`; coded UI goes where **Coded UI (corner cases)** says. To port an existing coded UI, follow `{baseDir}/references/adapting-coded-ui.md`.

### The aggregator (`src/ui/index.tsx`)

Generated from the list of top-level roots. Until the UI Designer panel has been opened in the current Creator Hub session (it starts hidden) the editor generates nothing. It regenerates the file on that first open if a root exists, and from then on within a second or two of a root being added, renamed, removed (in the editor or on disk) or re-inset in the editor. It also wires `setupUi()` into `src/index.ts`. **Any hand edit is lost.** An inset changed on disk for a root the editor already knows is not re-read: its cached value is written back. Emit exactly:

```tsx
/** @jsx ReactEcs.createElement */
import ReactEcs, { UiEntity, ReactEcsRenderer, ScreenInsetArea } from '@dcl/sdk/react-ecs'
import { MyHud } from './MyHud'

export function setupUi() {
  ReactEcsRenderer.setUiRenderer(() => (
    <UiEntity uiTransform={{ width: '100%', height: '100%' }}>
      <ScreenInsetArea>
        <MyHud />
      </ScreenInsetArea>
    </UiEntity>
  ))
}
```

Screen inset is a per-root choice (the editor's **Scene Inset** dropdown):

| Editor inset | Wrapper in `index.tsx` | Intended for |
|---|---|---|
| `device` (**default**) | `<ScreenInsetArea>` | normal scene UI, kept in the device safe area (notch, status bar, home indicator, rounded corners); desktop insets are zero |
| `interactable` | `<InteractableArea>` | UI that must also avoid the explorer's own controls (minimap, chat, left side) |
| `none` | bare `<Component />` | letterbox bars, full-screen backdrops, deliberately drawing where platform UI lives |

- `setUiRenderer` is called with **no options**, so the scene gets the platform default canvas (desktop `1920x1080`, mobile `1600x720`). Never hand-add `virtualWidth`/`virtualHeight`: regeneration drops them.
- The renderer's own `'device'` inset applies underneath the wrapper, so on mobile the two nest (`{baseDir}/references/editor-behavior.md` → *Scene Inset*).
- Both wrapper elements belong **only in `index.tsx`**: inside a component file they are opaque.

## Elements

Only five element names are modeled: **`UiEntity`, `Label`, `Input`, `Dropdown`, `Button`**, plus a **reference to another `src/ui/` file** (`<KitToast />`), the sanctioned reuse unit. Any other element name is opaque. Full prop tables: `{baseDir}/references/ui-components.md`.

- **`UiEntity`**: container, with `uiTransform`, `uiBackground`, `uiInputBinding` and the four pointer listeners. `texture.wrapMode` is a string, `'clamp' | 'repeat' | 'mirror'`, not the material `TextureWrapMode.TWM_*` enum. No rotation prop: spin an image by rotating its `uvs` (`{baseDir}/references/coded-ui.md` → *Rotating a UI image*).
- **`Label`** / **`Button`**: the only places text lives: `value` (accepts simple markup like `<b>`), `fontSize`, `textAlign`, `color`, `font`, `textWrap`; `Button` adds `variant` (`'primary'` | `'secondary'`), `disabled`. A `uiText={{…}}` bag on a `UiEntity` is **not modeled**: use a `Label` child (coded UI may still use it).
- **`Input`**: `placeholder`, `value`, `color`, `placeholderColor`, `disabled`, `textAlign`, `font`, `fontSize`, `onChange`, `onSubmit`. Not a React controlled component (**Gotchas**).
- **`Dropdown`**: `acceptEmpty`, `emptyLabel`, `options` (`string[]`), `selectedIndex`, `disabled`, `color`, `textAlign`, `font`, `fontSize`, `onChange(index)`.
- **Component ref** `<KitToast … />`: selectable, movable, per-instance editable props. It cannot be moved or sized from outside: give each instance a wrapper `UiEntity` with explicit `width`/`height` **and** its margin/position. Accepts **no nested JSX children**.

The listeners every client fires are `onMouseDown` / `onMouseUp` / `onMouseEnter` / `onMouseLeave`, all hardcoded to `InputAction.IA_POINTER`; write them as `() => void`. `onMouseDrag`, `onMouseDragLocked` and `onMouseDragEnd` fire only on the Bevy client, so build drags with `PrimaryPointerInfo.screenDelta` (`{baseDir}/references/drag-slider.md`).

## The contract

### State: the binding surface

```ts
export interface State {
  score: number
  label: string
  visible: boolean
  panelWidth: number
  labelColor: { r: number; g: number; b: number; a: number }
  options: string[]
}
export const state: State = {
  score: 0, label: '00.00', visible: false, panelWidth: 320,
  labelColor: { r: 1, g: 1, b: 1, a: 1 }, options: ['A', 'B'],
}
```

Module-level `export interface State` + `export const state: State` is the recognized signature; every property is an editable variable. Types: `number`, `string`, `boolean`, `string[]` and colors, annotated **structurally** as `{ r; g; b; a }` (matched by members, not by the name `Color4`). A `number[]` (e.g. a `uvs` quad) binds and works but the panel mislabels it as a string list.

- Module state is shared by every instance of a file. Per-instance values live in the parent and arrive as props.
- Hooks exist only as `ReactEcs.useState` / `ReactEcs.useEffect`; keep UI state module-level. The UI re-renders every frame, so mutations show immediately.

### Style bindings

Any `uiTransform` / `uiBackground` key whose value is a **bare reference** (`state.x` or `props.x`, no operators, calls or concatenation) is an editable binding:

```tsx
uiTransform={{ width: state.panelWidth, position: { top: state.panelTop }, borderColor: state.frameColor }}
uiBackground={{ color: state.panelColor, texture: { src: state.iconSrc } }}
```

Recognized positions: top-level keys, members of the edge groups (`position` / `margin` / `padding` → `{ left: state.x }`), whole groups (`borderColor: state.c`), and the dotted paths `texture.src` / `avatarTexture.userId`. Literal and bound siblings mix freely; nesting is one level deep. Element props bind the same way: `value={state.label}`, `color={state.labelColor}`, `fontSize={state.size}`, `selectedIndex={state.i}`, `options={state.options}`.

### Mixed text

A template literal whose interpolations are **all bare references** round-trips as ordered literal/binding segments:

```tsx
<Label value={`Score: <b>${state.score}</b>`} … />
<Label value={`env: ${state.realm}\nplayers: ${state.count}`} … />
```

One computed interpolation (`${state.a + 1}`, `${fmt(state.t)}`) freezes the node: format in the driver, interpolate the finished value.

### Actions (event handlers)

```tsx
type UiAction = { state: State; props: Parameters<typeof MyHud>[0]; value?: unknown }

/** @ui-action */
function openPanel({ state }: UiAction) {
  state.visible = true
}
```

Wire with the canonical thunk `onMouseDown={() => openPanel({ state, props })}`, or `onChange={(value) => setName({ state, props, value })}` for value-bearing events. Recognized: the four pointer listeners, and `onChange` / `onSubmit` on `Input` / `Dropdown`. Handler **bodies are free-form code**; an unrecognized handler expression (an inline arrow with a block body) is simply not shown as bound and does not freeze the node. Actions mutate state synchronously: anything time-based is a flag the driver picks up next frame.

### Interaction layers

`useInteraction` is the recognized construct for per-state styling. Layers deep-merge in precedence `base → active → hover → press`; the second argument drives `active` and may be **any expression** (stored verbatim).

```tsx
const panel = useInteraction(
  {
    base: { uiTransform: { display: 'flex', width: 320, height: 200 } },
    active: { uiTransform: { display: 'none' } },
  },
  state.visible !== true,
)
return <UiEntity {...panel}>…</UiEntity>
```

- **Visibility is always an `active` display gate.** Never `{state.visible && <X/>}` (opaque) and never `display: state.visible ? 'flex' : 'none'` (frozen). Elements are hidden, not unmounted; the canvas renders the `base` layer, so all states appear stacked while editing. That is expected.
- **Hover/press feedback is always a `hover` / `press` layer**, never hand-tracked booleans.
- `{...someInteractionConst}` is the **only** spread the parser accepts. Extra attributes may sit beside it (`<UiEntity {...panel} onMouseDown={…}>`) and win over it.
- **The spread carries all four pointer listeners unconditionally**, even for a `base` + `active` gate, so it captures clicks: put it on the panel, never on a full-screen wrapper (**Pointer blocking**).
- For UI that animates **out**, use two variables: `visible` (intent, flipped by actions) plus `hidden` (render gate, set by the driver only after the exit animation). Gate on `state.hidden === true`. The panel's buttons stay live until `hidden` flips, so an action that closes the panel and takes effect later (a delayed server request, a use-item) can fire twice during the exit: start each such action with `if (state.visible !== true) return`.

### Component props

```tsx
/** @ui-component */
export function KitToast(props: { message?: string; fillPx?: number; on?: boolean; onClose?: (value?: unknown) => void }) {
```

- The marker makes the file a reusable component (rendered only where another root nests it). Without it, the file is a top-level root the aggregator renders.
- Props are an **inline object type** on the single `props` parameter, always optional; supported types `number`, `string`, `boolean`, callback `(value?: unknown) => void`. Anything else shows read-only.
- Inside, `props.x` joins the binding surface: style keys, text values, the `active` expression (`props.active === true`).
- No color, texture-set or children prop. A `variant` prop that picks a color is not expressible: unroll every variant as siblings gated with `active` display layers (`{baseDir}/references/component-template.md` §6).
- `value={props.label}` fails strict TS (`string | undefined`); use `` value={`${props.label}`} ``, still a recognized binding (renders `undefined` if a parent omits the prop).
- Forward a child's callback up with a one-line action: `/** @ui-action */ function forwardClose({ props }: UiAction) { props.onClose?.() }`.

### Platform variants: the only structural conditional

```tsx
const platform = usePlatform()
return platform === 'mobile' ? <PhoneMenu /> : <DesktopBar />
```

Recognized at the component's `return` and as a JSX child; both branches must be a single JSX element or the literal `null`, and at least one must be an element (all accepted shapes: `{baseDir}/references/interaction-helper.md`). Use it for genuinely different structure per device (a bottom sheet instead of a side rail); per-property overrides are not modeled.

`usePlatform()` reads `isMobile()` on every render, so it reports desktop for the first frames and switches by itself once the explorer answers. Code that resolves a per-platform value **once** (a layout table, a module constant, a driver's setup) reads the desktop branch forever if it runs at module load or in `main()`. Run it from a system that waits for `getPlatform() !== null` (**advanced-input** → *Platform detection*), with a cap of a few seconds that keeps the desktop values: if the explorer's answer fails, `getPlatform()` stays `null`.

### What is never expressible

| Not expressible | Substitute |
|---|---|
| loops / `.map()` over data | unroll every element by hand; factor a row repeated more than ~3× into its own `@ui-component` file |
| shared theme constants (`color: THEME.primary`) | inline `{ r, g, b, a }` literals at every site; a palette change is a find-and-replace |
| computed style values (arithmetic, `Math.*`, calls, concat, ternaries) | one driver-maintained state variable per derived value |
| percent-string bindings (`width: state.pct + '%'`) | bind a px number; static percent **literals** (`width: '90%'`) are fine |
| conditional element props (`disabled={state.i === -1}`) | a pre-computed boolean state variable |
| local helper components in the same file | a separate `src/ui/` file marked `/** @ui-component */` |
| children/slots on a component | keep the layout inline in the screen file; factor out leaf widgets only |
| a color or texture-set as a prop | unroll the variants inside the component (`texture.src` **can** bind to a string prop; `uvs` cannot) |
| data-driven rows with per-row drafts and closures | not portable: coded UI in its own module outside `src/ui/` |

Nine-slice backgrounds (`textureMode: 'nine-slices'` + `textureSlices`), literal 8-float `uvs` atlas crops, `overflow: 'scroll'` (static rows still scroll), `pointerFilter`, border props and the whole flex model round-trip.

## The driver pattern

The editor never parses files outside `src/ui/`, and `state` is a plain exported object: **the editor owns structure, style and rest values; a driver (`src/ui-behaviors.ts`, registered from `main()` next to `setupUi()`) owns the clock and the math.** It imports a component's `state` and writes it from an `engine.addSystem`. Read `{baseDir}/references/driver-pattern.md` before writing one: eased open/close, timers, exit gates, action handshakes.

- **Replace a bound object, never mutate it.** react-ecs diffs each prop against the object it received on the previous frame (same reference → equal; otherwise compared by `JSON.stringify`), so a colour, `uvs` array or group object changed in place is never seen and the renderer keeps the old value. Assign a new object (`state.c = { ...state.c, a: t }`), or switch between pre-built objects, one per animation step. Plain numbers and strings are safe to overwrite.
- Every bound variable's initial value in `state` is its **designable rest state**: capture it at registration and animate around it, so a designer can restyle from the panel without touching the driver.
- Belongs in the driver: clocks, easings, auto-hide deadlines (`timers.setTimeout` from `@dcl/sdk/ecs`, never the JS global), rounding and text formatting, state machines, derived values (px from percent, sizes from `UiCanvasInformation`), drag accumulation, `TouchScreenControls` toggles, anything reading the ECS.

## Common widgets

Build every widget from the primitives; there is no widget library.

| Ask | Editable pattern |
|---|---|
| Dialog / prompt / confirmation | full-screen positioning wrapper + gated panel + buttons: `{baseDir}/references/component-template.md` §4 (add a second button for accept/reject) |
| Toast / notification / popup | `KitToast` component (§2) with `visible` prop; auto-hide is a driver countdown (`driver-pattern.md`, `*AutoHide`). Several stacked at once: coded, `coded-ui.md` → *Notification stack* |
| Timed announcement / flash message | a gated panel with one `Label`; the driver decrements `hideIn` and flips `visible` |
| Score / counter / timer readout | mixed-text `Label` (§3); the driver formats the string (`driver-pattern.md` §2) |
| Health / progress / fill bar | `KitProgressBar` (§5): the driver writes `fillPx` from a percent against the literal track width |
| Menu / button with hover | `hover` / `press` layers (§3) |
| Settings form (`Input` / `Dropdown`) | `@ui-action` with `value` |
| Slider / scrub bar / drag handle | `{baseDir}/references/drag-slider.md` (tap-to-step zones + drag, gated release catcher) |
| Full-screen modal that pauses play | gated panel + driver toggling `TouchScreenControls` (**Placement**) |
| Inventory grid / list of unknown length | coded: `coded-ui.md` |

## Sizing and mobile

**Every box is explicit.** Sizing from text or from children differs across the surfaces that render this code, so a correct preview on one proves nothing about the others:

| Surface | Unset `Label` dimension / auto-sized parent |
|---|---|
| Bevy explorer | measures rendered text and feeds it into flex layout: looks correct |
| Unity explorer | contributes ~0 to layout; glyphs still draw on the zero-height node → stacked labels **overlap**, parents **collapse** to padding |
| Creator Hub canvas | a component root or ref wrapper with an unset dimension renders as **0** (collapsed instance, panel reads height 0) even though Yoga lays it out at runtime |

Boxes:

- Every `Label` (and `Button`) declares a `uiTransform` `width` AND `height`; every container that stacks labels has an explicit height. Wrapped text: height = line count × line height (two lines at `fontSize: 20` → 60). A label filling a fixed parent uses `100%` / `100%`.
- The root of every `/** @ui-component */` file declares `width` AND `height` (px numbers or percent literals). So does every wrapper `UiEntity` around a component ref, matching the component's root size: a wrapper carrying only `margin` / `position` collapses identically.
- Every **bound** size or position is a plain px `number`. Static percent literals in unbound keys are the right tool for fluid layout.
- **No `aspectRatio` property.** `height: '50%'` is half the *parent's* height, and `'auto'` follows children, not the image. For a fixed-ratio image set both axes in px (`height = width × ratio`), or derive the px width from the container's known px width; never a percent width with an `'auto'` height.
- Give `borderRadius` and `borderWidth` plain numbers: react-ecs drops a bare string (`'50%'`, `'8px'`) on every client, although it type-checks.
- A scrolling list needs only `overflow: 'scroll'` on a parent with a fixed size, set only while the content overflows (desktop always draws both scrollbars). A collection that can grow large pages a fixed pool of slots instead (`{baseDir}/references/coded-ui.md` → *Scrollable container*, *Inventory grid*).

Text:

- Body text `fontSize` ≥ 16, ≥ 20 for anything read while moving. From an HTML/CSS mockup, re-check every font size against this floor instead of copying it 1:1.
- UI text sits on a panel or has a contrasting edge. `Label` has no outline, so the edge is a backing panel or one offset copy in a dark colour behind the text.
- **Single-line text needs `textWrap="nowrap"`**: button text, titles, chips, numbers. Unset means wrap, and the desktop client breaks a line with no space inside the word ("LEADERBOA / RD"). This also applies to bound text that can grow but must stay on one line: size the box for the longest value.
- A scene cannot measure rendered text (no measuring API, no auto-fit), so give a box sized from an estimated text width 15–20% more. Under `nowrap`, wider text overflows onto its neighbours, or is cut with no ellipsis where the box or an ancestor clips. With a `fontSrc` font, check the UI once on its fallback: **fonts** → *Testing a custom font*.
- Multi-line copy uses `textWrap="wrap"` (the default) with an explicit width and a height for its line count.
- **Text drawn twice wraps twice**: two offset copies can break lines at different words. Break multi-line copy yourself (`\n` at a character budget per line, measured once for the font and `fontSize`) and set `nowrap` on both copies.
- **No emoji or decorative Unicode in any text value** (`Label` / `Button` `value`, `uiText.value`, `Input` `placeholder`, `Dropdown` options, bound strings): the Unity explorer has no emoji glyphs, so they vanish or show as □. Use ASCII plus the accented letters the copy needs, and put icons in a small `UiEntity` with `uiBackground={{ texture: { src: 'images/icon.png' } }}` beside the label, or an atlas sprite via `uvs`.

Mobile and screen shapes:

- The mobile canvas is 33% shorter: anchor to edges and use flex/percent for the fluid axis rather than offsets computed for one height. Start from desktop sizes and scale up only what measures small on a device: on 7.26.0+ pixel UI is already ~2–3× larger on a phone, and the mobile canvas adds ~1.2×.
- The virtual size is a minimum: on another aspect ratio the `100%` root grows on the looser axis (1920×1200 on a 16:10 display). Build full-screen art cover-fit around a centred stage of the virtual size (`{baseDir}/references/ui-components.md` → *Setup*).
- Touch targets ≥ ~48 px on the virtual canvas. Hover does nothing on touch: never the only affordance or the only way to read a value.
- **A window taller than 720 units needs a per-window scale on mobile** (about 0.7 for a near-full-height window), while its buttons, close icons and body text scale up to the minimums above. Resolve the factor when the window opens, since `isMobile()` settles after startup, and centre the window with flex rather than per-platform percent offsets.
- **Translucent colours on overlapping pieces band on mobile.** A shape assembled from overlapping `UiEntity` pieces blends a translucent `uiBackground.color` once per overlap. Use opaque pre-blended colours, or tile the pieces edge to edge. (Unity not checked.)
- **Testing on the mobile client:** the godot-explorer repo ships a `mobile-dev-debug-tool` skill (`.claude/skills/mobile-dev-debug-tool`) that drives a desktop debug build of the app, and a phone over the `scene-inspector` deeplink: scene state, logs, screenshots and taps. A production app opened by deeplink gives scene state and logs only. The preview's interactable area may be smaller than production's ([UNVERIFIED]): `{baseDir}/references/ui-components.md` → *screenInset, ScreenInsetArea and InteractableArea*.

Full-screen or large UI flashes (damage, hit, transitions): at most 3 per second, no saturated red full-view flash, and a way to turn intense effects down (**lighting-environment** → *RULE: Photosensitivity*).

## Placement: never anchor to the top-left; keep mobile UI off the action buttons

The most common layout mistake in generated scenes is a panel pinned to the top-left (`position: { top: 0, left: 0 }`, or a full-canvas root whose children flow from the origin). That corner, and the whole left edge on desktop, is where the explorer draws **its own** UI (minimap, chat, on mobile the virtual joystick). Scene UI there renders *underneath* it: occluded, buttons frequently unclickable, and nothing warns. In order of preference:

1. **Small HUD (score, timer, a couple of buttons)** → **center** it at the top (`justifyContent: 'center'` on the root), or anchor to the **right** edge below the preview tools: `positionType: 'absolute', position: { top: 150, right: 40 }`. No `left: 0` without an interactable inset.
   **The top-right corner is covered in every local preview** (Creator Hub Play, `npm run start`) by the Explorer's LOCAL TOOLS sidebar: 10 px from the top and right edges, about 130 px tall with its default rows. Keep top-right content below about 140 px and screenshot the HUD in preview, not only deployed.
2. **Needs a reliable safe area** → the `interactable` inset (editable: the root's Scene Inset; coded: `screenInset: 'interactable'` on the renderer, 7.26.0+, below that `<InteractableArea>`). It excludes the minimap, chat and left-side controls, so `left: 0` inside it is safe on desktop. It excludes the **left column only**: the bottom-right action cluster sits *inside* it by design.
3. **Mobile: the bottom-right action buttons are drawn on top of the interactable area** and take the taps there (by default jump, pointer and E on SDK 7.32.0+; all eight on older SDKs).
   - A **gameplay HUD** stays clear: top-center or right edge, nothing interactive bottom-right on mobile (`UiCanvasInformation.interactableArea` has the exact margins; the button slots are fixed).
   - **UI that interrupts gameplay** (scoreboard, results, shop, rules card) hides the touch controls while open: `TouchScreenControls.hideAll()` + `hideJoystick()` on open, **`showDefault()`** + `showJoystick()` on close (no-ops on desktop). Route **every** close path through one function so controls are never left hidden. Editable: the driver does this when `state.visible` flips; coded: `{baseDir}/references/coded-ui.md` → *Full-screen modal*.
   - `showDefault()` is **7.32.0+** (`Property 'showDefault' does not exist` on 7.26.0–7.31.x, where `showAll()` is the restore). From 7.32.0 do not restore with `showAll()`: it reveals all eight buttons and clears every per-button setting, custom icons included, while `showDefault()` restores the set the scene started with and keeps the icons.
   - Optionally add `InputModifier` `disableAll` on `engine.PlayerEntity` for the same span (desktop and mobile; no effect in the legacy web explorer), through the scene's single lock owner when other features also restrict movement (**advanced-input** → *One owner for the player lock*).
4. **A card the player dismisses with a key needs a tap path on mobile.** With the touch controls hidden, a "press E to continue" card is a dead end on a phone. Put `uiInputBinding={{ actions: [InputAction.IA_PRIMARY] }}` on a visible **Continue** button (the documented pattern), or on the card itself so a tap anywhere advances it (not checked on a device yet): it fires the action as if the key were pressed, so the existing `inputSystem` check keeps working. Only the mobile client acts on it, so the key stays as the desktop path. If the card has no tappable control, keep the touch controls visible.

## Rules: show, don't tell

Any panel that explains the game is one screen, no scrolling, 3–5 short lines (≤ 8 words each), and shows (icon, diagram, highlighted first target) rather than tells; an in-world sign says one thing in ≤ 10 words. Before writing an intro pop-up, tutorial, rules card or instruction sign, read `{baseDir}/references/rules-and-instructions.md`.

## Pointer blocking

**A UI element with any listener, or `pointerFilter: 'block'`, captures pointer input over its WHOLE rect**, not just its visible pixels, blocking clicks to the 3D world and every UI element behind it. A transparent background changes nothing. An element with no listeners and the default `pointerFilter: 'none'` lets clicks through.

**NEVER put a handler, a `{...useInteraction}` spread, or `pointerFilter: 'block'` on a `100%`×`100%` wrapper.** The player could then click no other UI and nothing in the world, while the UI still *looks* correct because the visible panel is small. The spread counts even when used only as a visibility gate. Attach handlers and gates to the smallest element that needs them (panel, button, row); layout wrappers stay plain literal-styled `UiEntity`s that only position. Before/after: `{baseDir}/references/component-template.md` §4.

Two blocking full-screen overlays are legitimate, both deliberately gated: a **modal backdrop** meant to swallow clicks while open, and a **drag-release catcher** shown only while a drag runs (`{baseDir}/references/drag-slider.md`). In editable UI the gate is an `active` `display: 'none'` layer; in coded UI, conditional rendering.

## MobileHUD (`src/mobile-hud.ts`): editor-owned, do not hand-write

**MobileHUD** is a fixed first entry in the UI Designer's GUIs rail (once the scene has at least one GUI). It edits the scene's `TouchScreenControls` (native joystick, crosshair, gamepad buttons) and generates `src/mobile-hud.ts`, whose `setupMobileHud` is called in `src/index.ts` next to `setupUi()`.

- **Never hand-write or edit that file, and never write a second `TouchScreenControls.createOrReplace` elsewhere** in such a scene. Code the panel cannot parse is silently reduced to defaults, and with one component on `engine.RootEntity` the last write wins. Change the mobile HUD in the panel. The file exists only while the config deviates from SDK defaults.
- **A MobileHUD scene can show more buttons than a plain one:** every button the panel's config omits is shown, so a config that hides nothing puts all eight on screen. To keep the stock three, hide `IA_SECONDARY` and `IA_ACTION_3`–`IA_ACTION_6` in the panel. This holds when `setupMobileHud()` runs inside `main()`, where the panel puts it. [UNVERIFIED on a device]
- *Runtime* control (hiding buttons during a cutscene or modal) goes in a driver outside `src/ui/`, accepting that it fights the panel's static call.

The panel's fields and the generated format: `{baseDir}/references/editor-behavior.md` → *MobileHUD panel*. The component API: **advanced-input**.

## Coded UI (corner cases)

Everything above about elements, sizing, placement and pointer blocking still applies. Read `{baseDir}/references/coded-ui.md` before writing any; the rules that differ:

- **File location.** With an editable component under `src/ui/`, now or planned, coded UI goes in its own module outside `src/ui/` (e.g. `src/coded-ui/Inventory.tsx`), registered with `addUiRenderer`, because the editor deletes `src/ui.tsx`. A single-file `src/ui.tsx` works only in a scene with no editable component.
- **Always pass `{ virtualWidth: 1920, virtualHeight: 1080 }`** to `setUiRenderer` / `addUiRenderer`, never a single dimension.
- Root `<UiEntity>` sets `width: '100%', height: '100%'` and stays pointer-transparent.
- **Only one `setUiRenderer` per scene: a second call silently overwrites the first.** Independent modules use `addUiRenderer(ownerEntity, Widget, options)`. In a scene with an editable `src/ui/`, the aggregator owns `setUiRenderer`.

## Player-supplied text and texture preloading

- **Text players supply carries markup too.** A display name, team or room title shown in a `Label` (or a `TextShape`) can contain the same tags you use for styling. Strip `<`, `>` and control characters before display, on the server too if names pass through one. When a name hasn't loaded yet, show a neutral placeholder ("Player"), never the wallet address.
- **Hidden UI images keep textures loaded at a script cost** (95 hidden 1-pixel images took one scene's idle tick from 4.5 to 7.1 ms), so keep them for the few that must show with no delay and accept a short load on first show for the rest. Preloading with `AssetLoad` does not help: `uiBackground` textures use a different cache key (desktop; **optimize-scene** → `references/asset-preloading.md`).

## Gotchas

- **`Input` and `Dropdown` are not React controlled components**: the field does not re-read `value` / `selectedIndex` every frame. Trust your scene state, never the rendered field. Clearing a field, event order and focus: `{baseDir}/references/ui-components.md` → *Input*.
- **`Button` `disabled`** halves text/background alpha and drops `onMouseDown` / `onMouseUp` only; `onMouseEnter` / `onMouseLeave` still fire.
- **`zIndex` is per-sibling-group**: it does not lift an element above a different branch. Use tree order for that, and the renderer `zIndex` *option* (7.29.0+) to stack whole renderers (`ui-components.md` → *Renderer zIndex*; the Admin Tools smart item sits at 1000).
- **`opacity` multiplies down the tree.** A child at 0.8 inside a root at 0.5 renders at 0.4.
- **`textureMode: 'stretch'` deforms non-uniform art**; use `'nine-slices'` + `textureSlices` for panels/buttons, `'center'` for native size. `color` beside `texture` tints it. **On mobile a nine-slice's edge and centre cells tile** instead of stretching, so a gradient or a single large motif in them repeats: author those cells uniform and check on a device. More texture limits: `ui-components.md` → *Backgrounds*.
- Texture `src` paths are relative to the scene root (`'images/panel.png'`), not `src/`.
- **Insets do not clip, and a hand-placed `ScreenInsetArea` / `InteractableArea` stacks on the renderer's own `screenInset`**: `ui-components.md` → *screenInset, ScreenInsetArea and InteractableArea*.

## Troubleshooting

Work through the wiring causes first; they are the cause by a wide margin.

| Problem | Cause | Solution |
|---|---|---|
| Nothing on screen (most common) | `setupUi()` not called from `main()` in `src/index.ts`; or `ReactEcsRenderer.setUiRenderer(...)` missing from `setupUi()`; or `src/ui.tsx` shadows `src/ui/` | Add the call; restore the aggregator shape; remove `src/ui.tsx` |
| UI blank on first frames, appears later | root component returns `null` / falsy on first render | Render a placeholder or a gated root instead |
| One UI missing | more than one `setUiRenderer` | **Coded UI** |
| Desktop: switching screens flashes one frame of text and colour fills with no textured backgrounds | a just-mounted `uiBackground` texture draws one frame after the text and fills of the same tree; pre-rendering the textures in 1 px boxes or under a solid veil did not help | Keep the next screen mounted but hidden (`opacity: 0`) during the previous phase and reveal it, or cover the switch with a wipe |
| An image shows its previous picture for a moment after its `src` changes | the Explorer keeps drawing the old texture until the new `src` has downloaded | Mount each picture as its own element keyed by what it shows (`key={'render-' + level}`), and fetch the likely next picture ahead in a 1 px element at alpha 0.01 |
| The empty or old scene shows for a moment before a loading screen or fade appears | the Explorer draws UI a frame or more after it applies world changes made in the same tick | Show the cover first; unload, spawn or `movePlayerTo` at least two frames later (300 ms has worked) |
| Absolute-positioned children misplaced or missing | root `<UiEntity>` lacks `width: '100%', height: '100%'` | Add it |
| Absolute children of a bordered element sit down and right of where you computed | an absolute child's `position` is measured from the inside of the parent's border (seen on desktop) | Compute from the inner size, `width − 2 × borderWidth`, or draw the border on a separate sibling layer behind the content |
| Labels overlap / panel squashed, often on Unity only; or height 0 on the editor canvas | a box with no explicit size, or a missing `flexDirection: 'column'` | **Sizing and mobile** |
| A layout is wrong and no wiring cause fits | a container's size comes from a different source than assumed (px, `%` of parent, `'auto'` from children, text with no box) | Temporarily set `borderWidth: 1` + a loud `borderColor` on every container, screenshot, and write down each container's width/height source before changing anything |
| Buttons near the left edge, top-left, or mobile bottom-right not clickable or partly hidden | the explorer's HUD or action buttons take the clicks | **Placement** |
| **Nothing on screen is clickable any more** | a full-screen wrapper captures the pointer | **Pointer blocking** |
| An element stays painted as hovered after it is clicked, closed or reopened | hover tracked as a boolean, or an element removed while hovered (a removed element gets no leave) | Track `enters - leaves` and clear it on close (`ui-components.md` → *Pointer events on UI elements*) |
| JSX errors at compile time | file is `.ts` not `.tsx` | Rename |
| Panel refuses edits on a node, or a subtree is missing from the canvas | frozen or opaque node | **How the editor reads code**, then **What is never expressible** |
| Drag slider jitters / wrong speed | value read through a stale closure, or `TRACK_PX` / scale-factor mismatch | `{baseDir}/references/drag-slider.md` |

## Self-check list

Run over **every** `.tsx` under `src/ui/` you write or adapt. Items 1–9 are silent editor failures if violated.

1. Basename is PascalCase and equals the single exported component; first line is `/** @jsx ReactEcs.createElement */`; no `{/* */}` comments.
2. Every element name is one of the five, or a component from another `src/ui/` file.
3. No `&&`, ternary, `.map()` or array-built children, except a `usePlatform()` variant.
4. Grep every `uiTransform` / `uiBackground` object for `?`, `+`, `*`, a subtraction (a negative literal such as `right: -10` is fine), `Math.`, `(` and bare identifiers other than `state.x` / `props.x`: each is a frozen node. Same for template literals in props.
5. The only spread is a single `useInteraction` const; visibility and hover are its layers.
6. No `uiText` bag; all text is `Label` / `Button` `value`.
7. `State` + `state` exported with supported types; props an inline type of optional members; every handler a `/** @ui-action */` function wired through a thunk.
8. The component root and every wrapper around a component ref declare `width` and `height`; bound sizes are px numbers.
9. `src/ui/index.tsx` matches the generated shape exactly, each root in `ScreenInsetArea` unless full-canvas control was asked for.
10. **No listener, spread or `pointerFilter: 'block'` on a full-screen element** (or an unsized one that fills the screen), apart from the two gated exceptions.
11. No clock, `Date.now()`, `setTimeout`, easing, rounding or string formatting anywhere in `src/ui/`.
12. Every `Label` / `Button` has a box; single-line text has `textWrap="nowrap"` and spare width; no emoji.
13. Mobile pass: the layout survives `1600x720`, touch targets ≥ ~48 px, no hover-only affordances, nothing anchored top-left, nothing interactive bottom-right.
14. UI-Designer scene: grep `TouchScreenControls`. The only `createOrReplace` is in `src/mobile-hud.ts`; every other hit is a runtime toggle in a driver.
15. Coded or hybrid scene: every `setUiRenderer(` / `addUiRenderer(` outside the aggregator passes `{ virtualWidth: 1920, virtualHeight: 1080 }`, and sizes are px on that canvas (no `vw`/`vh` or canvas-pixel arithmetic).

## References

| Read | When |
|---|---|
| `{baseDir}/references/component-template.md` | writing any editable component: seed file, toast, timer panel, dialog, fill bar, variants, composed screen, aggregator with mixed insets |
| `{baseDir}/references/interaction-helper.md` | creating `interaction.tsx` / `platform.tsx`; checking a shape the parser accepts |
| `{baseDir}/references/driver-pattern.md` | anything that moves, counts, formats or hides itself |
| `{baseDir}/references/drag-slider.md` | a slider, scrub bar or drag handle |
| `{baseDir}/references/adapting-coded-ui.md` | porting an existing coded UI, and what to tell the user cannot be ported |
| `{baseDir}/references/editor-behavior.md` | what the editor writes and shows, the mobile preview, the MobileHUD panel's fields |
| `{baseDir}/references/ui-components.md` | props of the five elements, pointer events, `uiInputBinding`, backgrounds and nine-slices, `zIndex`, insets, `UiCanvasInformation`, engine test scenes |
| `{baseDir}/references/coded-ui.md` | coded or hybrid UI, the 7.26.0 version gate, from-scratch widget patterns and their editable equivalents |
| `{baseDir}/references/rules-and-instructions.md` | intro pop-ups, tutorials, rules cards, instruction signs |
| **creator-hub-mcp** | editing the open scene live (entities, smart items, settings) |
| [ui-animations](https://github.com/decentraland/sdk7-goerli-plaza/tree/main/ui-animations) | a worked example of animated UI (sprite sheets, loading indicators). It is coded: port its animation into a driver for editable UI |
