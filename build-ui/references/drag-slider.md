# Drag sliders in React-ECS UI

Read this when the user asks for a slider, a drag handle, a scrub bar, or any UI driven by dragging.

**Drag sliders are supported** (confirmed in-world on the Unity and Bevy explorers). Build them with `PrimaryPointerInfo.screenDelta`: the UI listeners carry no pointer position, and the drag listeners (`onMouseDrag`, `onMouseDragLocked`, `onMouseDragEnd`) fire only on the Bevy client. You cannot tell *where* a click landed, but you can track how far the mouse has *moved* since the drag started.

`PrimaryPointerInfo.screenDelta` (on `engine.RootEntity`) is a `Vector2` of pixels moved since the last frame, whatever the cursor is over. When a scene tick spans several render frames it holds only the last frame's movement, so a drag reads slow under load unless the delta is scaled by the change in `EngineInfo.frameNumber` (**advanced-input** → *Field details*).

## The pattern

1. `onMouseDown` on the track sets the value and names the slider being dragged (`state.dragTarget`).
2. A system (the driver, outside `src/ui/`) accumulates `screenDelta.x` into the value each frame while the drag is active, and derives the fill px and the readout text.
3. A full-screen, pointer-blocking overlay shown **only while dragging** catches the release, so letting go outside the narrow track still ends the drag. It is safe *only* because it is gated: never move its `pointerFilter: 'block'` / `onMouseUp` onto a permanent full-screen wrapper (`SKILL.md` → **Pointer blocking**).

**On mobile `screenDelta` is always 0**, so the slider is *only* its tap-to-step zones (or stepper buttons). Make them a full interface on their own.

## 1. The editable slider component (`src/ui/KitSlider.tsx`)

10 unrolled 40-px click zones give tap-to-step, and each press also begins the drag through the same `onChange` callback.

```tsx
/** @jsx ReactEcs.createElement */
import ReactEcs, { Label, UiEntity } from '@dcl/sdk/react-ecs'

export interface State {}
export const state: State = {}

type UiAction = { state: State; props: Parameters<typeof KitSlider>[0]; value?: unknown }

/** @ui-action */
function pressStep({ props, value }: UiAction) {
  props.onChange?.(value)
}

// A stepped slider: 10 click zones over a 400px track. The parent binds
// fillPx (0..400, derived by the driver from the current step) and receives
// the clicked step index (0..9) through onChange.
/** @ui-component */
export function KitSlider(props: {
  label?: string
  valueText?: string
  fillPx?: number
  onChange?: (value?: unknown) => void
}) {
  return (
    <UiEntity uiTransform={{ width: 400, height: 70, flexDirection: 'column', margin: { bottom: 10 } }}>
      <UiEntity
        uiTransform={{
          width: '100%',
          height: 26,
          flexDirection: 'row',
          justifyContent: 'space-between',
          alignItems: 'center',
        }}
      >
        <Label
          value={`${props.label}`}
          fontSize={16}
          textWrap="nowrap"
          textAlign="middle-left"
          color={{ r: 0.95, g: 0.95, b: 0.98, a: 0.9 }}
          uiTransform={{ width: 200, height: 26 }}
        />
        <Label
          value={`${props.valueText}`}
          fontSize={16}
          textWrap="nowrap"
          textAlign="middle-right"
          color={{ r: 0.95, g: 0.8, b: 0.4, a: 1 }}
          uiTransform={{ width: 180, height: 26 }}
        />
      </UiEntity>
      <UiEntity uiTransform={{ width: '100%', height: 44 }}>
        <UiEntity
          uiTransform={{
            positionType: 'absolute',
            position: { top: 16, left: 0 },
            width: '100%',
            height: 12,
            borderRadius: 6,
          }}
          uiBackground={{ color: { r: 0.95, g: 0.95, b: 0.98, a: 0.15 } }}
        >
          <UiEntity
            uiTransform={{ width: props.fillPx, height: 12, borderRadius: 6 }}
            uiBackground={{ color: { r: 0.55, g: 0.4, b: 0.88, a: 1 } }}
          >
            <UiEntity
              uiTransform={{
                positionType: 'absolute',
                position: { right: -10, top: -4 },
                width: 20,
                height: 20,
                borderRadius: 10,
              }}
              uiBackground={{ color: { r: 0.95, g: 0.95, b: 0.98, a: 1 } }}
            />
          </UiEntity>
        </UiEntity>
        <UiEntity uiTransform={{ width: '100%', height: '100%', flexDirection: 'row' }}>
          <UiEntity uiTransform={{ width: 40, height: '100%' }} onMouseDown={() => pressStep({ state, props, value: 0 })} />
          <UiEntity uiTransform={{ width: 40, height: '100%' }} onMouseDown={() => pressStep({ state, props, value: 1 })} />
          <UiEntity uiTransform={{ width: 40, height: '100%' }} onMouseDown={() => pressStep({ state, props, value: 2 })} />
          <UiEntity uiTransform={{ width: 40, height: '100%' }} onMouseDown={() => pressStep({ state, props, value: 3 })} />
          <UiEntity uiTransform={{ width: 40, height: '100%' }} onMouseDown={() => pressStep({ state, props, value: 4 })} />
          <UiEntity uiTransform={{ width: 40, height: '100%' }} onMouseDown={() => pressStep({ state, props, value: 5 })} />
          <UiEntity uiTransform={{ width: 40, height: '100%' }} onMouseDown={() => pressStep({ state, props, value: 6 })} />
          <UiEntity uiTransform={{ width: 40, height: '100%' }} onMouseDown={() => pressStep({ state, props, value: 7 })} />
          <UiEntity uiTransform={{ width: 40, height: '100%' }} onMouseDown={() => pressStep({ state, props, value: 8 })} />
          <UiEntity uiTransform={{ width: 40, height: '100%' }} onMouseDown={() => pressStep({ state, props, value: 9 })} />
        </UiEntity>
      </UiEntity>
    </UiEntity>
  )
}
```

- The zone layer is a `100%`×`100%` sibling of the track row, rendered after the absolute groove, so it sits on top and gives a **44-px tall hit area** over a 12-px visible groove. The handlers sit on the 40×44 px zones, never on the wrapper.
- The driver derives `fillPx` and formats `valueText`; the component contains no math.

## 2. The screen: state, actions, and the drag catcher

Excerpts from a screen that hosts three of these sliders (`src/ui/ParticleSettings.tsx`). `state.dragTarget` is a `string`, not a boolean: `''` means "no drag running", otherwise it names the slider, so one overlay and one system serve every slider on the screen.

```tsx
export interface State {
  menuVisible: boolean
  dragTarget: string
  hueStep: number
  amountStep: number
  sizeStep: number
  colorFillPx: number
  amountFillPx: number
  sizeFillPx: number
  colorText: string
  amountText: string
  sizeText: string
}
export const state: State = {
  menuVisible: false,
  dragTarget: '',
  hueStep: 8,
  amountStep: 4,
  sizeStep: 4,
  colorFillPx: 356,
  amountFillPx: 178,
  sizeFillPx: 178,
  colorText: 'Purple',
  amountText: 'x1',
  sizeText: 'x1',
}
```

Each slider's `onChange` action jumps to the tapped step and starts the drag:

```tsx
/** @ui-action */
function setHue({ state, value }: UiAction) {
  state.hueStep = value as number
  state.dragTarget = 'hue'
}

// setAmount and setSize: the same with amountStep / 'amount' and sizeStep / 'size'

/** @ui-action */
function endDrag({ state }: UiAction) {
  state.dragTarget = ''
}
```

The release catcher: **always present in the tree**, gated off whenever no drag is running.

```tsx
  const dragCatcher = useInteraction(
    {
      base: {
        uiTransform: {
          positionType: 'absolute',
          position: { top: 0, left: 0 },
          width: '100%',
          height: '100%',
          pointerFilter: 'block',
        },
      },
      active: { uiTransform: { display: 'none' } },
    },
    state.dragTarget === '',
  )
```

The catcher is the **last child of the root**: rendered before the panel it sits underneath it, and releases over the panel never reach it.

```tsx
  return (
    <UiEntity uiTransform={{ width: '100%', height: '100%' }}>
      <UiEntity {...panel}>
        …
        <KitSlider
          label="Color"
          valueText={state.colorText}
          fillPx={state.colorFillPx}
          onChange={(value?: unknown) => setHue({ state, props, value })}
        />
        …
      </UiEntity>
      <UiEntity {...dragCatcher} onMouseUp={() => endDrag({ state, props })} />
    </UiEntity>
  )
```

## 3. The driver's drag section (`src/ui-behaviors.ts`)

```ts
import {
  engine,
  InputAction,
  inputSystem,
  PointerEventType,
  PrimaryPointerInfo,
  UiCanvasInformation,
} from '@dcl/sdk/ecs'
import { state as menu } from './ui/ParticleSettings'

const TRACK_PX = 400 // must match KitSlider's track width
const HUE_NAMES = ['Red', 'Orange', 'Yellow', 'Lime', 'Green', 'Turquoise', 'Cyan', 'Blue', 'Purple', 'Magenta']
const AMOUNT_MULT = [0.2, 0.4, 0.6, 0.8, 1, 1.5, 2, 3, 4, 5]
const SIZE_MULT = [0.2, 0.4, 0.6, 0.8, 1, 1.25, 1.5, 2, 2.5, 3]

// Default virtual canvas on desktop (drags are desktop-only: screenDelta is
// always 0 on mobile, where the sliders fall back to tap-to-step).
const VIRTUAL_WIDTH = 1920
const VIRTUAL_HEIGHT = 1080

function stepToPx(step: number): number {
  return Math.round((step / 9) * TRACK_PX)
}

function clampStep(v: number): number {
  return Math.min(9, Math.max(0, v))
}

// Piecewise-linear interpolation over the step tables, so dragged fractional
// values map smoothly between the designed anchor points.
function lerpTable(table: number[], v: number): number {
  const i = Math.floor(v)
  if (i >= table.length - 1) return table[table.length - 1]
  return table[i] + (table[i + 1] - table[i]) * (v - i)
}

// screenDelta is in real screen pixels; the UI is laid out in virtual pixels.
// Mirrors @dcl/react-ecs's own UiScaleSystem (SDK 7.26.0+ form, no
// devicePixelRatio divisor).
function uiScaleFactor(): number {
  const c = UiCanvasInformation.getOrNull(engine.RootEntity)
  if (!c?.width || !c?.height) return 1
  const s = Math.min(c.width / VIRTUAL_WIDTH, c.height / VIRTUAL_HEIGHT)
  return Number.isFinite(s) && s > 0 ? s : 1
}

// While a drag is active, accumulate cursor movement into the dragged value.
// The full-screen catcher in the UI ends the drag on release; the PET_UP check
// is the safety net for releases the overlay misses.
function updateDrag() {
  if (menu.dragTarget === '') return
  if (inputSystem.isTriggered(InputAction.IA_POINTER, PointerEventType.PET_UP)) {
    menu.dragTarget = ''
    return
  }
  const delta = PrimaryPointerInfo.getOrNull(engine.RootEntity)?.screenDelta
  if (!delta || delta.x === 0) return
  const dSteps = (delta.x / uiScaleFactor()) * (9 / TRACK_PX)
  if (menu.dragTarget === 'hue') menu.hueStep = clampStep(menu.hueStep + dSteps)
  else if (menu.dragTarget === 'amount') menu.amountStep = clampStep(menu.amountStep + dSteps)
  else if (menu.dragTarget === 'size') menu.sizeStep = clampStep(menu.sizeStep + dSteps)
}

export function registerUiBehaviors() {
  engine.addSystem(() => {
    updateDrag()

    // Derived values the UI binds — the editor sees only their rest state.
    menu.colorFillPx = stepToPx(menu.hueStep)
    menu.amountFillPx = stepToPx(menu.amountStep)
    menu.sizeFillPx = stepToPx(menu.sizeStep)
    menu.colorText = HUE_NAMES[Math.round(menu.hueStep)] ?? ''
    menu.amountText = `x${Math.round(lerpTable(AMOUNT_MULT, menu.amountStep) * 10) / 10}`
    menu.sizeText = `x${Math.round(lerpTable(SIZE_MULT, menu.sizeStep) * 10) / 10}`
  })
}
```

Register it from `main()` alongside `setupUi()`.

The stepped values become fractional as soon as the player drags, so numeric readouts interpolate between the designed steps (`lerpTable`) and discrete labels (`HUE_NAMES`) round.

## 4. Coded variant (non-editable UI)

For a slider inside a coded panel (`coded-ui.md`). The mechanic, `uiScaleFactor()` and the gotchas are the same; what differs:

- The drag state is a module variable holding the slider's range and setter instead of `state.dragTarget`.
- The release catcher is conditionally rendered instead of gated. It is still the **last child of the root**, never inside the slider: there it covers only the slider's parent, and releases outside it are missed.
- The fill can be a computed percent.

```ts
// imports, VIRTUAL_WIDTH / VIRTUAL_HEIGHT and uiScaleFactor(): as in section 3
type DragArgs = {
  unitsPerVirtualPx: number // (max - min) / trackWidthInVirtualPx
  min: number
  max: number
  start: number             // value when the drag began
  set: (v: number) => void
}

let drag: (DragArgs & { current: number }) | null = null // the accumulator owns `current`

export const isDragging = () => drag !== null
export const endDrag = () => { drag = null }
export const beginDrag = (a: DragArgs) => { drag = { ...a, current: a.start } }

// register once: engine.addSystem(dragSliderSystem)
export function dragSliderSystem() {
  if (!drag) return
  if (inputSystem.isTriggered(InputAction.IA_POINTER, PointerEventType.PET_UP)) { drag = null; return }
  const delta = PrimaryPointerInfo.getOrNull(engine.RootEntity)?.screenDelta
  if (!delta || delta.x === 0) return
  drag.current = Math.min(drag.max, Math.max(drag.min, drag.current + (delta.x / uiScaleFactor()) * drag.unitsPerVirtualPx))
  drag.set(drag.current)
}
```

```tsx
const TRACK_WIDTH_PX = 208 // track width in VIRTUAL px — must match the layout below

function Slider(props: { value: number; min: number; max: number; onChange: (v: number) => void }) {
  const { value, min, max, onChange } = props
  const pct = Math.max(0, Math.min(1, (value - min) / (max - min))) * 100

  return (
    <UiEntity
      uiTransform={{ width: TRACK_WIDTH_PX, height: 10 }}
      uiBackground={{ color: Color4.create(0.15, 0.15, 0.18, 0.9) }}
      onMouseDown={() =>
        beginDrag({ unitsPerVirtualPx: (max - min) / TRACK_WIDTH_PX, min, max, start: value, set: onChange })
      }
    >
      <UiEntity uiTransform={{ width: `${pct}%`, height: '100%' }} uiBackground={{ color: Color4.create(1, 0.6, 0.2, 1) }} />
    </UiEntity>
  )
}

// the UI root: one catcher for every slider
const uiComponent = () => (
  <UiEntity uiTransform={{ width: '100%', height: '100%' }}>
    <SettingsPanel /> {/* your panel, with its Sliders */}
    {isDragging() && (
      <UiEntity
        uiTransform={{ positionType: 'absolute', position: { top: 0, left: 0 }, width: '100%', height: '100%', pointerFilter: 'block' }}
        onMouseUp={endDrag}
      />
    )}
  </UiEntity>
)
```

If the track is sized with `flexGrow: 1`, compute `TRACK_WIDTH_PX` from the parent: e.g. a 300-wide panel with `padding: 14` and two 26px buttons with 6px margins gives `300 - 28 - 26 - 26 - 12 = 208`. Pair the track with `-` / `+` stepper `Button`s — fine adjustment on desktop and the whole interface on mobile. Branch with `isMobile()` from `@dcl/sdk/platform` to hide the track entirely if wanted.

## Gotchas

- **Do not read the current value back through a JSX closure.** `get: () => props.value` captures the props object from the frame where the drag began, so the slider jitters around its start value. The drag state (or the editable `state` object) owns its own accumulator.
- **The track width constant must match the rendered track width in virtual px** (`TRACK_PX` 400 = the ten 40-px zones; `TRACK_WIDTH_PX` 208 in the coded example), or drag speed won't match the cursor and the fill overshoots or falls short of the end.
- **Always divide by the UI scale factor**, with `VIRTUAL_WIDTH` / `VIRTUAL_HEIGHT` equal to what the renderer resolved to: `1920x1080` on desktop both for the generated `index.tsx` and for the default coded call.
- **The formula is SDK-version dependent: check `@dcl/sdk` in the scene's `package.json`.** `uiScaleFactor()` above is the **7.26.0+** form. Below 7.26.0 (coded UI only) react-ecs also divides its layout by `devicePixelRatio`, so the helper must too. Remove that divisor from inherited slider code when the scene is on 7.26.0+.

  ```ts
  // Below SDK 7.26.0 ONLY
  const s = Math.min(c.width / VIRTUAL_WIDTH, c.height / VIRTUAL_HEIGHT) / (c.devicePixelRatio || 1)
  ```
- **Keep both the overlay's `onMouseUp` and the `PET_UP` check.** `PET_UP` catches releases the overlay misses (pointer leaving the window, focus loss); a stuck `dragTarget` means the slider follows the cursor forever.
- **Read `screenDelta` inside a system.** It holds one frame of movement, and touching `engine.RootEntity` during initial scene load can error.
- **Vertical sliders**: the screen origin is top-left, so positive `delta.y` means the mouse moved down. Invert it for a track that fills upwards.
- **Do not use `PrimaryPointerInfo.screenCoordinates` to jump to the clicked position.** It forces you to hardcode the track's screen rect, breaks when the track sits inside a flex layout or an inset wrapper, and freezes at the screen center whenever the cursor is locked.
