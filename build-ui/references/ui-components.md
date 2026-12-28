# UI Components Reference — React ECS

Prop reference for the five React-ECS elements plus the renderer, inset and canvas APIs. Everything here works in both editable and coded UI unless marked *coded-only*. In an editable file every style value is a literal or a bare `state.x` / `props.x`: `Color4.White()` and `Color4.create(...)` are calls, so use `{ r, g, b, a }` literals or a bound color there.

## Setup

```typescript
import ReactEcs, { ReactEcsRenderer, UiEntity, Label, Button, Input, Dropdown } from '@dcl/sdk/react-ecs'

export function setupUi() {
  ReactEcsRenderer.setUiRenderer(MyUI)
}
```

- One `setUiRenderer` per scene; independent modules use `addUiRenderer` / `removeUiRenderer` (`SKILL.md` → **Coded UI**, `coded-ui.md`).
- The options arg is `{ virtualWidth?, virtualHeight?, screenInset?, zIndex? }`. The editable aggregator passes none; coded UI passes the size explicitly. Defaults, and what changes below SDK 7.26.0: `coded-ui.md` → DEFAULT RULE and SDK VERSION GATE.
- **The virtual size is a minimum, not the canvas shape.** The scale factor is a contain-fit, `Math.min(canvasWidth / virtualWidth, canvasHeight / virtualHeight)`, so a `100%` root spans the virtual size on the tighter axis and more on the other: 1920×1200 on a 16:10 display, wider than 1920 on an ultrawide. Full-screen art stretched to `100%` distorts. Build it cover-fit around a centred stage of the virtual size (art larger than the stage, cropped by the edges), and size overlays such as a reticle in virtual units, never from `UiCanvasInformation` pixels.

## UiEntity — All Props

```tsx
<UiEntity
  uiTransform={{
    // Size
    width: 300,                  // Pixels or '50%'
    height: 200,
    minWidth: 100,
    maxWidth: 500,
    minHeight: 50,
    maxHeight: 400,

    // Position
    positionType: 'absolute',    // 'absolute' | 'relative' (default)
    position: { top: 10, right: 10, bottom: 10, left: 10 },

    // Display
    display: 'flex',             // 'flex' | 'none'

    // Flexbox
    flexDirection: 'column',     // 'row' | 'column'
    justifyContent: 'center',    // 'flex-start' | 'center' | 'flex-end' | 'space-between' | 'space-around'
    alignItems: 'center',        // 'flex-start' | 'center' | 'flex-end' | 'stretch'
    alignContent: 'center',      // cross-axis alignment of wrapped lines
    alignSelf: 'center',         // override parent's alignItems for this element
    flexWrap: 'wrap',            // 'nowrap' | 'wrap'
    overflow: 'scroll',          // 'hidden' | 'visible' | 'scroll'
    flexGrow: 1,                 // Fill remaining space in parent

    // Spacing (values: number px, '50%', '400px', or 'auto'; margin also accepts CSS shorthand '16px 0 8px 270px')
    padding: { top: 10, bottom: 10, left: 10, right: 10 },  // or single number
    margin: { top: 5, bottom: 5, left: 5, right: 5 },       // or single number, or shorthand string

    // Layering
    opacity: 1,                  // 0–1; on the root fades whole UI, cascades multiplicatively to children
    zIndex: 0,                   // stacking among siblings; negatives allowed; does not cross parents (whole renderers: zIndex renderer option)

    // Pointer
    pointerFilter: 'none',       // 'none' (default, clicks pass through) | 'block' (captures clicks over the whole rect, no listener needed)

    // Border (also valid on Button / Input / Dropdown uiTransform)
    borderWidth: 2,
    borderColor: Color4.White(),
    borderRadius: 8              // a plain number: a bare string is dropped
  }}

  uiBackground={{
    color: Color4.create(0, 0, 0, 0.8),           // Solid color; when combined with texture, acts as a TINT
    texture: { src: 'images/bg.png' },             // Image (src is relative to scene root)
    textureMode: 'stretch',                         // 'stretch' | 'nine-slices' | 'center'
    textureSlices: { top: 0.1, bottom: 0.1, left: 0.1, right: 0.1 },  // For nine-slices
    uvs: [0, 0, 0, 1, 1, 1, 1, 0],                  // 8 floats, see Backgrounds
    avatarTexture: { userId: 'user-id' }           // Avatar portrait (use instead of texture)
  }}

  uiText={{                    // coded-only: the editor does not model a text bag on a UiEntity — use a Label child
    value: 'Hello!',
    fontSize: 18,
    color: Color4.White(),
    textAlign: 'middle-center',
    font: 'sans-serif',          // 'sans-serif' | 'serif' | 'monospace'
    fontSrc: 'assets/fonts/MyFont-Regular.ttf'  // optional .ttf or Google Fonts family name, `font` is the fallback; see the fonts skill
  }}

  uiInputBinding={{ actions: [InputAction.IA_JUMP] }}  // see uiInputBinding below

  // Events every client fires: () => void, no coordinates, all bound to IA_POINTER
  onMouseDown={() => { }}
  onMouseUp={() => { }}
  onMouseEnter={() => { }}
  onMouseLeave={() => { }}
/>
```

## Pointer events on UI elements

**Hover is scoped to the element under the cursor.** Entering a child does not fire `onMouseEnter` on its parent container, so a parent that must know its subtree is hovered tracks it from the children's handlers.

**Track hover with an open count (`enters - leaves`), not a boolean** (coded UI; editable UI uses `hover` layers). The count is 0 (idle) or 1 (hovered); any other value is a delivery defect you can see, where a boolean hides it. **Removing a hovered element delivers no leave**, so a close/unmount path clears the count itself, or the element paints as hovered the next time it mounts.

**Scale a button's picture, not its hit box.** Put the listeners on a fixed-size element and draw the art in an absolutely positioned, centred child that the hover/press animation scales. The rect that decides enter/leave then never changes under the cursor, and siblings in the same flex row do not shift. In editable UI the child's size is a driver-written px state variable.

## Label

```tsx
<Label
  value="Score: 100"
  fontSize={18}
  color={Color4.White()}
  textAlign="middle-center"
  font="serif"
  textWrap="nowrap"
  uiTransform={{ width: 200, height: 30 }}
/>
```

**textAlign values:** `top-left`, `top-center`, `top-right`, `middle-left`, `middle-center`, `middle-right`, `bottom-left`, `bottom-center`, `bottom-right`

**font values:** `sans-serif` (default), `serif`, `monospace`

**textWrap values:** `wrap` (default when unset), `nowrap`. Also on `Button`. Single-line text uses `nowrap`: `SKILL.md` → **Sizing and mobile**.

**fontSrc:** path to a `.ttf` in the scene content, or a Google Fonts family name (desktop shows the fallback for a family name), with `font` as its fallback. Also on `Button`, `Input` and `Dropdown`. SDK version, client support matrix, mobile limits and testing: the **fonts** skill.

`value` supports simple markup like `<b>`. An explicit box and the no-emoji rule: `SKILL.md` → **Sizing and mobile**.

## Button

```tsx
<Button
  value="Click Me"
  textWrap="nowrap"
  variant="primary"           // 'primary' | 'secondary'
  fontSize={16}
  color={Color4.White()}      // Text color
  disabled={false}
  uiTransform={{ width: 150, height: 40 }}
  uiBackground={{ color: Color4.Blue() }}  // Override default style
  onMouseDown={() => { console.log('clicked') }}
  onMouseUp={() => { }}
/>
```

A `Button` can also carry a textured background and border props, e.g. a nine-slices image button:

```tsx
<Button
  value="<b>OK</b>"
  textWrap="nowrap"
  textAlign="middle-center"
  fontSize={28}
  color={Color4.White()}
  uiTransform={{ width: 214, height: 74 }}
  uiBackground={{ texture: { src: 'images/ok_button.png' }, textureMode: 'nine-slices' }}
  onMouseDown={() => {}}
/>
```

Alternatively, a plain `UiEntity` with a `Label` child (or `uiText` in coded UI), `uiBackground` and `onMouseDown` behaves as a clickable button without the `Button` component's default styling — this is the shape editable UI uses for hover/press layers.

### `disabled` — what it actually does

- Halves the alpha of the button's text and background colors (visual dimming only).
- Sets `onMouseDown` and `onMouseUp` to `undefined`. **`onMouseEnter` / `onMouseLeave` still pass through** — a disabled Button can still run hover handlers, so guard them yourself if that matters.
- On `@dcl/sdk` 7.29.0+ a disabled Button has **no `PET_DOWN` `PointerEvents` entry at all**, so the renderer stops advertising the interaction (**add-interactivity**).
- Below 7.28.0 only: clone palette colors before passing them to a `Button`, so they survive the dimming.

## Input

```tsx
<Input
  placeholder="Enter text..."
  placeholderColor={Color4.Gray()}
  color={Color4.Black()}
  fontSize={16}
  font="sans-serif"
  textAlign="middle-left"
  disabled={false}
  uiTransform={{ width: 250, height: 40 }}           // also accepts borderWidth/borderColor/borderRadius
  uiBackground={{ color: Color4.White() }}
  onChange={(value) => { console.log('Changing:', value) }}
  onSubmit={(value) => { console.log('Submitted:', value) }}
/>
```

- **Not a React controlled component.** `onChange` / `onSubmit` fire with the current value, but the field does not re-read the `value` prop every frame. Read typed text from `onChange`, not from a bound `value`.
- **To clear it**, set `value` to a non-empty sentinel (`' '`) for one frame, then back to `''`:

  ```tsx
  let clearInput = false
  function Panel() {
    const inputValue = clearInput ? ' ' : ''
    if (clearInput) clearInput = false
    return <Input value={inputValue} onChange={(v) => { typed = v }} />
  }
  // on submit: typed = ''; clearInput = true
  ```
- **Known issue (client-side, open):** a controlled `Input` displays a value the scene writes, but **does not follow a programmatic reset**: the box keeps showing the old string while the scene's state is empty, so a form can submit `""` from boxes that look populated. Re-writing the *same* string after such a reset fires **no `onChange`**. Trust your scene state, never the rendered field, and label the read-back value separately if the player needs to see it.
- **`onChange` fires on edits, `onSubmit` on Enter.** A submit **commits and clears the field**, and the client emits **`onSubmit` first, then `onChange`**, so a submit also bumps any change counter. A `disabled` `Input` accepts no writes and fires neither.
- **Removing a focused `Input` inside its own `onSubmit` / `onChange` handler is safe**: the explorer restores the input maps the focus had blocked, so movement and Enter-to-chat come back.

## Dropdown

```tsx
<Dropdown
  options={['Option A', 'Option B', 'Option C']}
  selectedIndex={0}
  onChange={(index) => { console.log('Selected:', index) }}
  fontSize={16}
  color={Color4.Black()}
  font="sans-serif"
  textAlign="middle-left"
  uiTransform={{ width: 200, height: 40 }}            // also accepts borderWidth/borderColor/borderRadius
  uiBackground={{ color: Color4.Teal() }}
  acceptEmpty={true}
  emptyLabel="-- Select --"
  disabled={false}
/>
```

`onChange` receives the selected **index**. With `acceptEmpty` the empty entry is index-shifted. Like `Input`, it does not re-read `selectedIndex` every frame; drive it from a module variable / state variable to control it externally (prev/next buttons).

## uiInputBinding (bind InputActions to UI elements)

The `uiInputBinding` prop on `UiEntity` binds `InputAction` values to a UI element so they fire continuously while it is touched: the way to build on-screen action buttons on mobile. **Only the mobile app reads it**; on desktop a mouse click on the element raises nothing. When the button must also work on desktop, give it an `onMouseDown` that calls the same handler your input system runs for that action, and attach that handler only when `isMobile()` is false, so one press never counts twice.

```tsx
import { InputAction } from '@dcl/sdk/ecs'

<UiEntity
  uiTransform={{ width: 80, height: 80 }}
  uiBackground={{ color: Color4.Red() }}
  uiInputBinding={{ actions: [InputAction.IA_JUMP] }}
/>
```

While the element is held, `InputAction.IA_JUMP` fires as if the player pressed the spacebar. Several actions can be bound to one element. The underlying component is `PBUiInputBinding { actions: InputAction[] }`. Rebinding while pressed and the other rules: **advanced-input** → *On-screen touch controls*.

Combine with `TouchScreenControls` (**advanced-input**): hide the native buttons, then bind the same actions to your own UI. In a scene that uses the MobileHUD panel, that config belongs to the panel (`SKILL.md` → **MobileHUD**).

## Backgrounds

Texture `src` paths are relative to the scene root (`'images/panel.png'`), not `src/`.

```tsx
// image background
<UiEntity uiTransform={{ width: 200, height: 200 }}
  uiBackground={{ textureMode: 'stretch', texture: { src: 'images/logo.png' } }} />

// stretch + tint — color beside texture tints the image; borders deform when the element is non-square
<UiEntity uiTransform={{ width: '50%', height: 244 }}
  uiBackground={{ color: tint, textureMode: 'stretch', texture: { src: 'img.png' } }} />

// nine-slices — borders stay crisp while the center stretches (panels, buttons)
<UiEntity uiTransform={{ width: 256, height: 256 }}
  uiBackground={{ textureMode: 'nine-slices', texture: { src: 'img.png' },
    textureSlices: { top: 0.1, bottom: 0.1, left: 0.1, right: 0.1 } }} />

// center — texture drawn at native size, centered
<UiEntity uiTransform={{ width: 300, height: 180 }}
  uiBackground={{ textureMode: 'center', texture: { src: 'img.png' } }} />

// avatar portrait — use avatarTexture instead of texture
<UiEntity uiTransform={{ width: 200, height: 200 }}
  uiBackground={{ textureMode: 'center', avatarTexture: { userId } }} />
```

**Nine-slice borders are a fixed number of virtual pixels, not a share of the element.** Each border is `textureSlices` fraction × the texture's pixel size, whatever the element measures: a 128 px texture with `left: 0.125` gives a 16 px corner on a 100 px button and the same 16 px on a 1,400 px panel, where a chamfer is nearly invisible.

- Decide the corner in virtual px from the design, and draw the texture so that `fraction × texture px` equals it. This needs a fixed virtual canvas, which is the default.
- Each `textureSlices` value must reach at least as far as the art's corner (rounding, bevel, chamfer) on that side: measure the PNG. A smaller slice puts part of the curve into the edge cells, which stretch, so the rounding smears along the edges.
- One texture per **size class** when buttons and panels are cut differently (e.g. 16 px for buttons, 48 px for cards and full panels): a larger `textureSlices` on the same art does not enlarge the corner. Two or three textures cover a whole UI kit.
- Geometry (plain rectangles plus a triangle image sized in code) only where the cut must follow a bound, continuously varying size. Translucent colours on such shapes band on mobile: `SKILL.md` → **Sizing and mobile**.
- The same textures serve mobile: the border is the same number of virtual px on desktop and phone (the phone only draws each virtual px larger). On mobile the edge and centre cells tile (`SKILL.md` → **Gotchas**).

**Texture UVs.** `uvs` selects a region of a texture: 8 numbers (4 UV pairs) in the order bottom-left, top-left, top-right, bottom-right, values 0–1, with `textureMode: 'stretch'`. A literal crop round-trips in the editor; computed UVs (sprite-sheet helpers, rotation) are in `coded-ui.md`, and in editable UI a driver writes a `number[]` state variable.

```tsx
// Display the left half of a texture
<UiEntity
  uiTransform={{ width: 200, height: 300 }}
  uiBackground={{ textureMode: 'stretch', texture: { src: 'images/card-atlas.png' }, uvs: [0, 0, 0, 1, 0.5, 1, 0.5, 0] }}
/>
```

Older mobile apps ignore `color` tint and alpha on `uvs` crops: `{baseDir}/../sdk-scenes/references/mobile-parity.md`.

**`uvs` apply only in `stretch` mode.** `nine-slices` and `center` draw the whole texture and ignore `uvs` on desktop and mobile, so an atlas sprite cannot be nine-sliced. A panel that must stretch and lives in an atlas is three `stretch` elements in a row, each with its own `uvs`: the two end caps at their native width × the UI's scale, the middle with `flexGrow: 1` taking the rest. For a panel that stretches both ways, ship it as its own nine-slice PNG instead.

**An empty slot keeps its place.** A slot in a row or grid with nothing to show keeps its box and drops only its background: `uiBackground={hasIcon ? iconBackground : undefined}` in coded UI; in editable UI, put the image on a child of the fixed-size slot and gate the child with an `active` display layer. `display: 'none'` on the slot itself collapses it and shifts every later sibling (and a `space-between` row re-spaces). Never pass `texture: { src: '' }` for "no image": leave the texture out.

**Atlas sprites: crop to the artwork first.** `stretch` maps the whole image (or the whole `uvs` rect) onto the box, transparent margins included, so art exported centred in a large square file arrives squashed and anything placed against it lands off. When packing UI sprites into an atlas, crop each to its alpha bounds (treat alpha ≤ 2 as empty: a soft glow trails off into rows of alpha 1 that inflate the box), keep a 2 px transparent gutter so filtering does not bleed between sprites, and generate a table of named regions (uvs plus pixel width and height). Size each element from that table and look sprites up by name, so a repack cannot silently shift one.

**Desktop client limits:**

- `borderRadius` rounds colour fills but does not clip a `stretch` or `center` texture. For a rounded image, bake the corners into the art.
- A nine-slice PNG's transparent border margin was seen painted black. Check nine-sliced art with transparent edges in-world before shipping it.
- A just-mounted texture draws one frame after the text and fills around it: `SKILL.md` → **Troubleshooting**.

## Opacity & zIndex (elements)

`opacity` (0–1) and `zIndex` (integer, negatives allowed) live on `uiTransform`. Root opacity fades the whole UI and cascades multiplicatively to children. `zIndex` orders overlapping siblings; higher renders on top; it does not cross parent boundaries. Whole renderers stack with the renderer `zIndex` option below.

```tsx
<UiEntity uiTransform={{ width: '100%', height: '100%', opacity: rootOpacity }}>
  <UiEntity
    uiTransform={{
      width: 500, height: 200,
      positionType: 'absolute', position: { top: '50%', left: '45%' },
      margin: { top: -140, left: -250 },   // negative margins to center an absolute box
      zIndex: redZIndex, opacity: redOpacity
    }}
    uiBackground={{ color: Color4.Red() }}
  />
</UiEntity>
```

## screenInset, ScreenInsetArea and InteractableArea

Two ways to keep UI inside a safe part of the screen. They read the same areas:

| `screenInset` value | Wrapper | Area the UI is placed in | Source |
|---|---|---|---|
| `'device'` **(default)** | `<ScreenInsetArea>` | Device safe area: excludes notch, status bar, home indicator, rounded corners. Zero insets on desktop. Does **not** avoid Decentraland's own controls (joystick left; chat/profile/camera top-right; action buttons bottom-right) | `UiCanvasInformation.screenInsetArea` |
| `'interactable'` | `<InteractableArea>` | Area free of the client's own HUD (minimap, chat, left-side controls); on the desktop client the left ~25% is excluded. It excludes the **left column only**: the bottom-right action buttons are drawn over it by design | `UiCanvasInformation.interactableArea` |
| `'none'` | none | Whole screen, `0,0` at top-left | — |

**Which to use**

- **Coded UI, SDK 7.26.0+:** the renderer option `screenInset` (type `UiScreenInset`). Use a wrapper only to inset one subtree.
- **Below 7.26.0:** `screenInset` does not exist; the wrappers are the only mechanism, with nothing to stack on.
- **Editable UI:** the aggregator places the wrappers (`SKILL.md` → **The aggregator**).
- **By where the element sits:** a corner HUD can use `'interactable'` and sit hard against its corner. Anything centred horizontally uses `'device'`: the interactable area's centre lies right of the screen's. A window or modal uses `'none'` on the renderer with a `<ScreenInsetArea>` around the content, so the dimmed backdrop covers the whole screen while buttons stay in the safe area.

**Never stack a wrapper on the matching renderer inset.** The renderer's default is `'device'`, so a hand-placed wrapper on 7.26.0+ applies the margin twice unless the renderer passes `screenInset: 'none'`.

```tsx
import ReactEcs, { ReactEcsRenderer, UiEntity, ScreenInsetArea, InteractableArea } from '@dcl/sdk/react-ecs'

ReactEcsRenderer.setUiRenderer(MyUI, { virtualWidth: 1920, virtualHeight: 1080, screenInset: 'interactable' })
ReactEcsRenderer.addUiRenderer(owner, MyWidget, { virtualWidth: 1920, virtualHeight: 1080, screenInset: 'none' }) // independent of the main UI

// Wrapper form: backdrop full-screen, content in the safe area
ReactEcsRenderer.setUiRenderer(() => (
  <UiEntity uiTransform={{ width: '100%', height: '100%' }} uiBackground={{ color: { r: 0, g: 0, b: 0, a: 0.5 } }}>
    <ScreenInsetArea uiTransform={{ padding: 10, flexDirection: 'column', alignItems: 'center' }}>
      {/* a child sized 100%×100% fills the safe area exactly */}
      <UiEntity uiTransform={{ width: '100%', height: '100%' }} />
    </ScreenInsetArea>
    {/* InteractableArea takes the same props: a subtree kept clear of the client's own HUD */}
    <InteractableArea><CornerHud /></InteractableArea>
  </UiEntity>
), { virtualWidth: 1920, virtualHeight: 1080, screenInset: 'none' })
```

**How they behave**

- `screenInset` is **per renderer** (the virtual size is scene-wide). Insets are re-read every tick (rotation, system bars) and compensated for the UI scale factor, so they are correct at any virtual size. Without `UiCanvasInformation`, `InteractableArea` falls back to zero insets.
- The wrappers own `positionType: 'absolute'` and `position`: values you pass for those in `uiTransform` are **ignored**. All other `uiTransform`, `uiBackground` and event props forward normally. The two can be nested to apply both areas.
- **An inset does not clip.** It sets no `overflow`, so a child positioned past it, or larger than the area, renders *into* the reserved zone. That is a placement bug to fix, not something to hide with `overflow: 'hidden'`.
- **Renderers with different insets do not share a coordinate space.** A percentage is a share of the renderer's own area. To aim an element in one at an element in another (an item flying into a HUD button), work in canvas pixels: add the area's margins from `UiCanvasInformation`, convert px sizes with the UI scale factor, then express the result in the target renderer's frame.

**The preview's interactable area is smaller than production's.** In a local preview the mobile client adds developer buttons (console, stats, reload) to the top-left cluster beside the profile button, so the reported left inset is much larger than players get, and panels sized from it come out small and pushed right ([UNVERIFIED]: observed in the emulator and on an iPhone, not found in client code). Do not tune sizes against it alone: cap the left margin at the room the production icons take, or check against a production build.

## Renderer zIndex (Stacking Between Renderers)

SDK 7.29.0+. By default renderers stack in the order they first render, the latest on top; among those first rendered in the same tick (typically everything registered before the first frame) the main UI goes at the back, then the added ones in order. The `zIndex` renderer option overrides that. **`0` means "unset"**, not "the bottom layer": use a negative value to push a renderer behind the others.

```ts
ReactEcsRenderer.setUiRenderer(MainHud, { zIndex: -10 })          // behind every module
ReactEcsRenderer.addUiRenderer(owner, Inventory, { zIndex: 10 })  // in front, however early it was registered
ReactEcsRenderer.addUiRenderer(owner, Inventory, { zIndex: 20 })  // same owner: replaced in place, new zIndex applied
```

- Per renderer, on `setUiRenderer` and `addUiRenderer` alike. Re-register the same owner entity with new options to change it at runtime — the renderer keeps its place.
- Orders renderers against each other only; `uiTransform.zIndex` inside a renderer keeps ordering its own siblings.
- Applied to the renderer's root container. With `screenInset: 'none'` a whole-screen root is added to carry it, so the renderer's own root becomes a child of it.
- **Keep scene renderers below 1000.** The Admin Tools smart item's toolkit UI from `@dcl/asset-packs` is an extra renderer at `zIndex: 1000`, so its toggle button stays above scene UI. Before `@dcl/asset-packs` 2.21.1, **every renderer `zIndex` in a scene with Admin Tools was silently ignored**: if stacking does nothing there, check that version first.
- **Raw-ECS `UiTransform` siblings:** react-ecs chains siblings through `rightOf`. Scenes that create `UiTransform` directly may leave `rightOf` at its default on every child: those siblings keep **creation order**, each still honours its own `zIndex`, and removing and re-adding one makes it the newest. `PBUiTransform` has **no partial form**: every field is required, so spell out the whole proto-default object and override from there.

## UiCanvasInformation (Responsive Design)

Fields: `width`, `height`, `devicePixelRatio` (all numbers), plus `screenInsetArea` and `interactableArea` (`BorderRect` — `top` / `bottom` / `left` / `right`). `devicePixelRatio` is a display-density hint, useful for picking a 1x/2x/3x texture; it does not take part in UI layout.

⚠️ **`width`, `height` and the two `BorderRect`s are raw canvas pixels, not virtual units.** Use them for *decisions* (which layout, which texture resolution); before computing a size from them, convert (`coded-ui.md` → *Responsive sizing from UiCanvasInformation*).

```typescript
import { UiCanvasInformation, engine } from '@dcl/sdk/ecs'

const canvasInfo = UiCanvasInformation.get(engine.RootEntity)   // throws if not yet present
const canvasInfoSafe = UiCanvasInformation.getOrNull(engine.RootEntity) // null-safe
```

Read it in a system: touching `engine.RootEntity` during initial scene load can error. In editable UI the driver writes the resulting px into a state variable.

## Example scenes

Engine-team test scenes, ground truth for the APIs above, under https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/ :

- `0,6-ui-zindex-and-opacity`: element `zIndex` / `opacity`; renderer stacking (`src/renderer-stacking.tsx`), Admin Tools (`src/admin-toolkit-stacking.tsx`), raw `UiTransform` siblings with the full proto-default `PBUiTransform` (`src/raw-siblings.tsx`)
- `70,-9-sdk7-ui-backgrounds`: every texture mode, tint, `avatarTexture`, `textureSlices`
- `80,-3-ui`: all five elements, `uiText`, `margin` shorthand strings, `'auto'` sizing, `SelfDeletingInputExample`
- `81,-3-ui-2`: array return, `disabled`, border props, input clear trick, textured `Button`
- `76,-10-UiCanvasInformation`: responsive sizing
- `81,-2-ui-screen-inset-area`: the three `screenInset` modes side by side
- `149,149-synthetic-input-showcase`: one root composing three panels (`src/stations/ui_root.tsx`), open-count hover tracker (`s11_ui_hover.tsx`)
- `8,7-portable-experience-hide-ui`: hiding a portable experience's UI via `featureToggles.portableExperiences: "hideUi"` in `scene.json`
