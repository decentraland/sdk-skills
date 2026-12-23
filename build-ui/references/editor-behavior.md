# How the Creator Hub UI editor behaves

What the UI Designer writes into the scene and what its canvas shows, so hand-written code matches it. How it saves and parses: `SKILL.md` → **How the editor reads code**.

## Layout model: two independent axes

| Axis | Panel control | Property written |
|---|---|---|
| Flow | **Flow** (row / column / **Free**) | `flexDirection` only. **Free means no `flexDirection` at all** — the key is absent, not set to a "free" value |
| Escape from flow | **Ignore Layout Flow** | `positionType` (`'absolute'`) |

Consequences worth writing code around:

- A newly dropped child is seeded `positionType: 'absolute'` **only if its parent is Free**, and it lands at the drop point (`position: { top, left }` from the rounded coordinates). Under a row/column parent it joins the flow instead.
- **Roots are always absolute.**
- **Switching a parent to Free pins every existing child** at its measured position, in one batched edit. Expect a diff that adds `positionType` / `position` to children you did not touch.

## Widget presets

The **Full Screen** widget inserts `uiTransform={{ flexGrow: 1, alignSelf: 'stretch' }}` with **no `width`/`height`** — deliberately not `100%` × `100%`, because `100%` reads back as a Percent unit rather than Fill, and two `100%` siblings overflow Yoga's free space. Under a Free parent it uses the absolute variant instead (`positionType: 'absolute'` with `top/right/bottom/left: 0`). If you hand-write a full-screen wrapper the editor will edit, use the same pair. The `100%`×`100%` literal form also parses; the generated aggregator root and the in-world-verified templates use it.

## Scene Inset

A root-only dropdown that wraps the top-level roots in `<ScreenInsetArea>`, `<InteractableArea>`, or nothing, in the generated `src/ui/index.tsx`. Default is `device`.

**Double inset on mobile.** The generated `setUiRenderer` passes no options, so the renderer's own default `'device'` inset applies and the aggregator's wrapper **nests inside** it. On a phone with non-zero insets a `device` root is inset twice, an `interactable` root gets device + interactable insets, and a `none` root still gets the single device inset rather than the full canvas. On desktop nothing changes. (Read from source, not measured on a device.) Leave `index.tsx` alone; if exact safe-area placement on mobile matters, pick `none` for that root and measure.

The panel labels and the SDK values they write:

| Panel label | `screenInset` value |
| --- | --- |
| **Device Safe Area** | `device`: only offered on the mobile platform preset |
| **Interactable Safe Area** (or "Gameplay Safe Area") | `interactable` |
| **Full Screen** | `none` |

The **Opacity** style field reads as a percentage, default **100%** (opaque).

## Canvas affordances

Artboard framing kicks in when the root has a fixed **px** width **and** height (both in points); the snap grid is **10px** and **Shift overrides** it; tool modes are **Free / Move / Resize** (Free combines drag-move and resize handles; the rotate button exists but is disabled).

Files dragged in from the computer anywhere in 2D mode open the import dialog. An image dropped on an Image fill's **Path** field imports it and sets it as that node's image; a file of the wrong type shows the field's error and imports nothing.

## Mode persistence

The 2D/3D mode is stored **per scene in `.editor/project.json`** as `uiDesignerOpen`, **not in the composite**. It is editor state, not scene content.

## Bevy renderer

Under the Bevy renderer, opening 2D mode **freezes the scene** (and resumes on returning to 3D if it had been running). Expect no ticks while the user is laying out UI on Bevy — a driver's clock does not advance.

The 3D viewport **hides the scene UI while the scene is stopped** (on open and after Stop), shows it on the viewport toolbar's **Run** and keeps it on **Pause**. The 2D canvas shows the UI in every state. "My UI disappeared in the editor" while stopped is expected: press **Run**. Full run-state table: **create-scene** → `references/preview-options.md` → *Bevy editor renderer*.

## The mobile preview

Switching the canvas to **mobile** frames the UI inside a **phone body with a landscape notch**, at `1600x720` — the same virtual canvas react-ecs uses on mobile, so `fitScale` is 1 and there is **no letterbox**. Desktop stays `1920x1080`. Other screens are selectable (mobile: `1600x720` DCL reference, `2340x1080` 19.5:9, `2048x1536` 4:3; desktop: `1920x1080`, `2560x1080` ultrawide, `1440x900`), and a non-default preset does letterbox.

The canvas draws two guide areas, matching the renderer `screenInset` in use, plus a toggleable set of **reference HUD controls** (joystick, jump, F/E, emote, profile, chat, compass, counter, pointer) drawn as non-interactive discs. The HUD toggle is the game-controller button in the canvas zoom pill (mobile only); it shows by default in the safe-area modes and is hidden by default in full-screen.

The zoom percentage in that pill can be typed (**10–200 %**). Zoom never changes the emitted source.

What this means when you author:

- **`interactable` excludes the LEFT HUD column only**, so an element anchored bottom-right competes with the action buttons. Use the HUD guides to place around them.
- **Overflow past the safe-area outline is shown, not clipped**, because that is what happens in-world. It is a placement warning to fix.
- **The preview's inset numbers are a static approximation** (iPhone 14 Pro landscape: device area ~86% wide, interactable ~65% wide, 6% top/bottom margin), not live values. In-world the explorer reports the real `UiCanvasInformation.screenInsetArea` / `interactableArea` per tick. **The emitted react-ecs source is identical either way** — a wrong-looking preview is never a codegen bug, and a correct-looking one does not prove the layout on a given device.

## MobileHUD panel

Rules for agents are in `SKILL.md` → **MobileHUD**. The panel writes a single `TouchScreenControls.createOrReplace(engine.RootEntity, { … })` with `hideJoystick`, `hideCrosshair`, `mainAction` (default `IA_JUMP`), and per-button `{ hide, icon }` for `IA_JUMP`, `IA_POINTER`, `IA_PRIMARY` (E), `IA_SECONDARY` (F), `IA_ACTION_3`–`IA_ACTION_6` (1–4). "Hide Input Actions" is derived (every action hidden), not a stored field. Icons are **scene images only**: no external URL, avatar or video texture. There is no drag-reorder: the explorer renders buttons in a fixed priority order and only `mainAction` promotes one to the central slot.

`touchInputs` is always written (at minimum `touchInputs: []`), but lists only the buttons the designer hid or gave an icon; `mainAction` is written only when it differs from `IA_JUMP`. `createOrReplace` replaces the whole list and an unlisted button is shown, hence the eight buttons of an empty config.

The generated `src/mobile-hud.ts` emits **every other required `PBTouchScreenControls` field, including zero values**, because `createOrReplace` takes the full protobuf message rather than a `Partial`. Omitting a default there is a `TS2741` compile error — the opposite of react-ecs authoring props, where omitting a default is correct. Resetting every field, or deleting the last GUI, removes the module *and* strips the `src/index.ts` wiring.
