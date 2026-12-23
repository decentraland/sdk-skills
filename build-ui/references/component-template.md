# Editable component templates

Every example here is code that the editor's parser reads as fully first-class (zero opaque nodes, zero frozen nodes). Copy the shapes exactly.

## 1. The seed the editor itself writes

A new root starts as:

```tsx
/** @jsx ReactEcs.createElement */
import ReactEcs from '@dcl/sdk/react-ecs'

export interface State {}
export const state: State = {}

export function MyScreen(props: {}) {
  return
}
```

No `/** @ui-component */` marker means top-level: the aggregator renders it. Add the marker to make it a reusable component instead.

## 2. Minimal reusable component

```tsx
/** @jsx ReactEcs.createElement */
import ReactEcs, { Label, UiEntity } from '@dcl/sdk/react-ecs'
import { KitCloseButton } from './KitCloseButton' // another component file of yours
import { useInteraction } from './interaction'

export interface State {}
export const state: State = {}

type UiAction = { state: State; props: Parameters<typeof KitToast>[0]; value?: unknown }

/** @ui-action */
function forwardClose({ props }: UiAction) {
  props.onClose?.()
}

/** @ui-component */
export function KitToast(props: {
  message?: string
  visible?: boolean
  onClose?: (value?: unknown) => void
}) {
  const toastBox = useInteraction(
    {
      base: {
        uiTransform: {
          width: 320,
          height: 56,
          borderRadius: 12,
          flexDirection: 'row',
          justifyContent: 'space-between',
          alignItems: 'center',
          padding: { left: 16, right: 10 },
        },
        uiBackground: { color: { r: 0.243, g: 0.047, b: 0.369, a: 0.95 } },
      },
      active: { uiTransform: { display: 'none' } },
    },
    props.visible !== true,
  )
  return (
    <UiEntity {...toastBox}>
      <Label
        value={`${props.message}`}
        fontSize={16}
        textWrap="nowrap"
        textAlign="middle-left"
        color={{ r: 0.973, g: 0.976, b: 0.98, a: 1 }}
        uiTransform={{ width: 240, height: 24 }}
      />
      <KitCloseButton onPress={(value?: unknown) => forwardClose({ state, props, value })} />
    </UiEntity>
  )
}
```

- `State` may be empty: a component whose values all arrive as props still declares the pair.
- Every root, wrapper and label in this file states its own `width` and `height`; keep that when you adapt one (`SKILL.md` → **Sizing and mobile**).

## 3. Bindings, mixed text, hover, and a two-variable exit gate

```tsx
/** @jsx ReactEcs.createElement */
import ReactEcs, { Label, UiEntity } from '@dcl/sdk/react-ecs'
import { useInteraction } from './interaction'

// The driver (src/ui-behaviors.ts) owns the clock: it formats `label`, eases
// `panelTop` and `panelColor.a`, and clears `hidden` only after the fade-out.
export interface State {
  visible: boolean
  hidden: boolean
  hintVisible: boolean
  label: string
  score: number
  panelTop: number
  panelWidth: number
  labelColor: { r: number; g: number; b: number; a: number }
  panelColor: { r: number; g: number; b: number; a: number }
  nextRequested: boolean
}
export const state: State = {
  visible: false,
  hidden: true,
  hintVisible: true,
  label: '00.00',
  score: 0,
  panelTop: 32,
  panelWidth: 480,
  labelColor: { r: 1, g: 1, b: 1, a: 1 },
  panelColor: { r: 0, g: 0, b: 0, a: 0.8 },
  nextRequested: false,
}

type UiAction = { state: State; props: Parameters<typeof GpTimerPanel>[0]; value?: unknown }

/** @ui-action */
function pressNext({ state }: UiAction) {
  state.nextRequested = true // the driver reacts; the action never waits
}

/** @ui-action */
function dismiss({ state }: UiAction) {
  state.visible = false // intent only — the driver clears `hidden` after the animation
}

/** @ui-component */
export function GpTimerPanel(props: { hint?: string }) {
  // The gate goes on the PANEL, never on the full-screen wrapper below.
  const panel = useInteraction(
    {
      base: {
        uiTransform: {
          width: 520,
          height: 220,
          flexDirection: 'column',
          justifyContent: 'flex-start',
          alignItems: 'center',
          margin: { top: state.panelTop },
        },
      },
      active: { uiTransform: { display: 'none' } },
    },
    state.hidden === true,
  )
  const hint = useInteraction(
    {
      base: {
        uiTransform: { width: 520, height: 26, justifyContent: 'center', alignItems: 'center', margin: { bottom: 4 } },
      },
      active: { uiTransform: { display: 'none' } },
    },
    state.hintVisible !== true,
  )
  const nextButton = useInteraction({
    base: {
      uiTransform: { width: 200, height: 48, justifyContent: 'center', alignItems: 'center', borderRadius: 10 },
      uiBackground: { color: { r: 1, g: 0.2, b: 0.36, a: 1 } },
    },
    hover: { uiBackground: { color: { r: 1, g: 0.2, b: 0.36, a: 0.85 } } },
    press: { uiBackground: { color: { r: 0.8, g: 0.15, b: 0.29, a: 1 } } },
  })
  return (
    <UiEntity
      uiTransform={{
        width: '100%',
        height: '100%',
        flexDirection: 'column',
        justifyContent: 'flex-start',
        alignItems: 'center',
      }}
    >
      <UiEntity {...panel}>
        <UiEntity {...hint}>
          <Label
            value={`${props.hint}`}
            fontSize={20}
            textWrap="nowrap"
            textAlign="middle-center"
            color={{ r: 1, g: 1, b: 1, a: 0.6 }}
            uiTransform={{ width: '100%', height: '100%' }}
          />
        </UiEntity>
        <UiEntity
          uiTransform={{
            width: state.panelWidth,
            height: 96,
            flexDirection: 'column',
            justifyContent: 'center',
            alignItems: 'center',
            padding: { left: 20, right: 20, top: 8, bottom: 8 },
            borderRadius: 8,
          }}
          uiBackground={{ color: state.panelColor }}
        >
          <Label
            value={state.label}
            fontSize={35}
            textWrap="nowrap"
            textAlign="middle-center"
            color={state.labelColor}
            uiTransform={{ width: '100%', height: 44 }}
          />
          <Label
            value={`Score: <b>${state.score}</b>`}
            fontSize={20}
            textWrap="nowrap"
            textAlign="middle-center"
            color={{ r: 1, g: 1, b: 1, a: 1 }}
            uiTransform={{ width: '100%', height: 28 }}
          />
        </UiEntity>
        <UiEntity {...nextButton} onMouseDown={() => pressNext({ state, props })}>
          <Label
            value="Next [E]"
            fontSize={18}
            textAlign="middle-center"
            textWrap="nowrap"
            color={{ r: 1, g: 1, b: 1, a: 1 }}
            uiTransform={{ width: '100%', height: '100%' }}
          />
        </UiEntity>
      </UiEntity>
    </UiEntity>
  )
}
```

- Every dynamic value is a bare reference; nothing is computed in the file.
- **The `100%`×`100%` root is a plain literal-styled `UiEntity` with no spread and no handler.** The visibility gate lives on the 520-px panel (`SKILL.md` → **Pointer blocking**).
- **The slide-in animates `margin.top`, not `position.top`.** With the panel in flow inside a centering wrapper, a bound `margin` member gives the same eased drop while keeping horizontal centering.

## 4. Dialog: full-screen wrapper + gated panel (before/after)

A dialog is where the pointer-blocking mistake gets made, because it *is* a small panel inside a full-screen layout box.

```tsx
// BEFORE — BROKEN. The gate is on the layout wrapper.
// The spread carries pointer listeners, so this 100%x100% element captures every
// click: no other UI element and nothing in the world can be clicked.
const root = useInteraction(
  {
    base: { uiTransform: { width: '100%', height: '100%', justifyContent: 'flex-end', alignItems: 'center' } },
    active: { uiTransform: { display: 'none' } },
  },
  state.visible !== true,
)
return (
  <UiEntity {...root}>
    <UiEntity uiTransform={{ width: 720, height: 210, flexDirection: 'column' }}>…</UiEntity>
  </UiEntity>
)
```

```tsx
// AFTER — the wrapper is plain; the gate moved onto the 720px panel.
/** @jsx ReactEcs.createElement */
import ReactEcs, { Label, UiEntity } from '@dcl/sdk/react-ecs'
import { useInteraction } from './interaction'

export interface State {
  visible: boolean
}
export const state: State = {
  visible: true,
}

type UiAction = { state: State; props: Parameters<typeof WizardDialog>[0]; value?: unknown }

/** @ui-action */
function closeDialog({ state }: UiAction) {
  state.visible = false
}

export function WizardDialog(props: {}) {
  const panel = useInteraction(
    {
      base: {
        uiTransform: {
          width: 720,
          height: 210,
          flexDirection: 'column',
          alignItems: 'center',
          padding: { left: 28, right: 28, top: 20, bottom: 20 },
          borderRadius: 16,
          borderWidth: 2,
          borderColor: { r: 0.85, g: 0.7, b: 0.35, a: 1 },
        },
        uiBackground: { color: { r: 0.07, g: 0.05, b: 0.14, a: 0.92 } },
      },
      active: { uiTransform: { display: 'none' } },
    },
    state.visible !== true,
  )
  const okButton = useInteraction({
    base: {
      uiTransform: {
        width: 180,
        height: 48,
        justifyContent: 'center',
        alignItems: 'center',
        borderRadius: 10,
        margin: { top: 20 },
      },
      uiBackground: { color: { r: 0.45, g: 0.3, b: 0.75, a: 1 } },
    },
    hover: { uiBackground: { color: { r: 0.55, g: 0.4, b: 0.88, a: 1 } } },
    press: { uiBackground: { color: { r: 0.35, g: 0.22, b: 0.6, a: 1 } } },
  })
  return (
    <UiEntity
      uiTransform={{
        width: '100%',
        height: '100%',
        flexDirection: 'column',
        justifyContent: 'flex-end',
        alignItems: 'center',
        padding: { bottom: 48 },
      }}
    >
      <UiEntity {...panel}>
        <Label
          value="Eldrin the Wizard"
          fontSize={24}
          textAlign="middle-left"
          textWrap="nowrap"
          color={{ r: 0.95, g: 0.8, b: 0.4, a: 1 }}
          uiTransform={{ width: '100%', height: 30, margin: { bottom: 10 } }}
        />
        <Label
          value="Welcome, traveler. You stand within a magical forest, alive with ancient enchantments. But heed my warning: do not come here at night."
          fontSize={20}
          textAlign="middle-left"
          textWrap="wrap"
          color={{ r: 0.95, g: 0.95, b: 0.98, a: 1 }}
          uiTransform={{ width: '100%', height: 60 }}
        />
        <UiEntity {...okButton} onMouseDown={() => closeDialog({ state, props })}>
          <Label
            value="Understood"
            fontSize={18}
            textAlign="middle-center"
            textWrap="nowrap"
            color={{ r: 1, g: 1, b: 1, a: 1 }}
            uiTransform={{ width: '100%', height: '100%' }}
          />
        </UiEntity>
      </UiEntity>
    </UiEntity>
  )
}
```

- The full-screen wrapper does all the positioning with plain literals and stays pointer-transparent. The panel carries its styling and the gate, so only its 720-px box captures clicks, and only while the dialog is open.
- The body `Label`'s height reserves the two lines it wraps into; the one-line name and the button label set `textWrap="nowrap"`.

## 5. Props-driven styling (a fill bar)

A `props.x` reference binds a style key inside a component, so one file serves many differently-sized instances.

```tsx
/** @jsx ReactEcs.createElement */
import ReactEcs, { Label, UiEntity } from '@dcl/sdk/react-ecs'

export interface State {}
export const state: State = {}

/** @ui-component */
export function KitProgressBar(props: { label?: string; percent?: number; fillPx?: number }) {
  return (
    <UiEntity uiTransform={{ width: 560, height: 36, flexDirection: 'column' }}>
      <UiEntity
        uiTransform={{ width: '100%', height: 24, flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' }}
      >
        <Label
          value={`${props.label}`}
          fontSize={14}
          textWrap="nowrap"
          textAlign="middle-left"
          color={{ r: 0.973, g: 0.976, b: 0.98, a: 0.9 }}
          uiTransform={{ width: 400, height: 24 }}
        />
        <Label
          value={`${props.percent}%`}
          fontSize={14}
          textAlign="middle-right"
          textWrap="nowrap"
          color={{ r: 0.973, g: 0.976, b: 0.98, a: 0.7 }}
          uiTransform={{ width: 140, height: 24 }}
        />
      </UiEntity>
      <UiEntity
        uiTransform={{ width: '100%', height: 12, borderRadius: 6 }}
        uiBackground={{ color: { r: 0.973, g: 0.976, b: 0.98, a: 0.15 } }}
      >
        <UiEntity
          uiTransform={{ width: props.fillPx, height: 12, borderRadius: 6 }}
          uiBackground={{ color: { r: 1, g: 0.459, b: 0.22, a: 1 } }}
        />
      </UiEntity>
    </UiEntity>
  )
}
```

The driver derives `fillPx` from a percent against this track's literal 560 px width. The root's `height: 36` is the sum of its two children (24 + 12); omitting it is the most common editor bug: correct in-world, height 0 on the canvas.

## 6. Unrolled visual variants (no color props)

A `variant` prop cannot pick a color. Author every variant as a sibling and gate the unused ones off:

```tsx
export interface State {}
export const state: State = {}

type UiAction = { state: State; props: Parameters<typeof KitButton>[0]; value?: unknown }

/** @ui-action */
function press({ props }: UiAction) {
  props.onPress?.()
}

/** @ui-component */
export function KitButton(props: { label?: string; variant?: string; onPress?: (value?: unknown) => void }) {
  const primary = useInteraction(
    {
      base: { uiTransform: { width: 180, height: 48, justifyContent: 'center', alignItems: 'center', borderRadius: 8 },
              uiBackground: { color: { r: 1, g: 0.459, b: 0.22, a: 1 } } },
      hover: { uiBackground: { color: { r: 1, g: 0.55, b: 0.32, a: 1 } } },
      active: { uiTransform: { display: 'none' } },
    },
    (props.variant ?? 'primary') !== 'primary',
  )
  const danger = useInteraction(
    {
      base: { uiTransform: { width: 180, height: 48, justifyContent: 'center', alignItems: 'center', borderRadius: 8 },
              uiBackground: { color: { r: 0.9, g: 0.2, b: 0.25, a: 1 } } },
      hover: { uiBackground: { color: { r: 1, g: 0.28, b: 0.33, a: 1 } } },
      active: { uiTransform: { display: 'none' } },
    },
    (props.variant ?? 'primary') !== 'danger',
  )
  return (
    <UiEntity uiTransform={{ width: 180, height: 48, flexDirection: 'row' }}>
      <UiEntity {...primary} onMouseDown={() => press({ state, props })}>
        <Label
          value={`${props.label}`}
          fontSize={18}
          textWrap="nowrap"
          textAlign="middle-center"
          color={{ r: 1, g: 1, b: 1, a: 1 }}
          uiTransform={{ width: '100%', height: '100%' }}
        />
      </UiEntity>
      <UiEntity {...danger} onMouseDown={() => press({ state, props })}>
        <Label
          value={`${props.label}`}
          fontSize={18}
          textWrap="nowrap"
          textAlign="middle-center"
          color={{ r: 1, g: 1, b: 1, a: 1 }}
          uiTransform={{ width: '100%', height: '100%' }}
        />
      </UiEntity>
    </UiEntity>
  )
}
```

The `active` expression may be any code, so the coalescing default and the comparison live there safely; only **style values** must stay bare references. The root states the variants' `180x48` box itself.

## 7. The screen that composes them

A top-level root (no `@ui-component` marker) is pure composition. A component ref cannot be moved or sized from outside, so each instance that needs positioning gets a wrapper `UiEntity` with explicit `width`/`height` matching the component's root box.

```tsx
/** @jsx ReactEcs.createElement */
import ReactEcs, { UiEntity } from '@dcl/sdk/react-ecs'
import { GpTimerPanel } from './GpTimerPanel'
import { KitProgressBar } from './KitProgressBar'
import { KitToast } from './KitToast'
import { usePlatform } from './platform'
// MobileControls and DesktopHotkeyHints: two more component files of yours
import { MobileControls } from './MobileControls'
import { DesktopHotkeyHints } from './DesktopHotkeyHints'

export interface State {
  toastMessage: string
  toastVisible: boolean
  downloadPx560: number
}
export const state: State = { toastMessage: 'Saved', toastVisible: false, downloadPx560: 0 }

type UiAction = { state: State; props: Parameters<typeof MyHud>[0]; value?: unknown }

/** @ui-action */
function closeToast({ state }: UiAction) {
  state.toastVisible = false
}

export function MyHud(props: {}) {
  const platform = usePlatform()
  return (
    <UiEntity uiTransform={{ width: '100%', height: '100%' }}>
      <GpTimerPanel hint="REACH THE TOP" />
      <UiEntity
        uiTransform={{ width: 560, height: 36, positionType: 'absolute', position: { left: 40, bottom: 40 } }}
      >
        <KitProgressBar label="Download" percent={42} fillPx={state.downloadPx560} />
      </UiEntity>
      <UiEntity
        uiTransform={{ width: 320, height: 56, positionType: 'absolute', position: { right: 40, top: 150 } }}
      >
        <KitToast
          message={state.toastMessage}
          visible={state.toastVisible}
          onClose={(value?: unknown) => closeToast({ state, props })}
        />
      </UiEntity>
      {platform === 'mobile' ? <MobileControls /> : <DesktopHotkeyHints />}
    </UiEntity>
  )
}
```

Instance props take literals (`label="Download"`, `percent={42}`) or bare state references (`fillPx={state.downloadPx560}`) — both are editable per instance from the panel.

## 8. The aggregator

The single-root form and its rules: `SKILL.md` → **The aggregator**. Mixed insets in one scene, with the HUD inside the safe area and a letterbox root at full canvas:

```tsx
/** @jsx ReactEcs.createElement */
import ReactEcs, { UiEntity, ReactEcsRenderer, ScreenInsetArea } from '@dcl/sdk/react-ecs'
import { GpCinematicBars } from './GpCinematicBars'
import { MyHud } from './MyHud'

export function setupUi() {
  ReactEcsRenderer.setUiRenderer(() => (
    <UiEntity uiTransform={{ width: '100%', height: '100%' }}>
      <GpCinematicBars />
      <ScreenInsetArea>
        <MyHud />
      </ScreenInsetArea>
    </UiEntity>
  ))
}
```

`InteractableArea` is the third option and imports from the same module.

Then, in `src/index.ts`:

```ts
import { setupUi } from './ui'
import { registerUiBehaviors } from './ui-behaviors'

export function main() {
  setupUi()
  registerUiBehaviors()
}
```
