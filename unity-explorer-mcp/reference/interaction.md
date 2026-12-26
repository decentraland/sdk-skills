# Interaction testing reference

Read before the first click, hover, key press, or scene-UI call of a session. Most of these are silent failures, not errors.

## Clicking and aiming

- **Two id spaces, and the tools use the one your scene's logs do not print.** `entityId` on `click_entity`/`get_entity_details` and every id from `list_scene_entities` are the *engine's* entity ids; the `crdtEntityId` in click/hover results, and every id a scene logs itself (`engine.addEntity()` values printed by its own `console.log`), are *CRDT* ids. They are different numbers for the same object, neither is a range you can recognise, and pasting a scene-logged id into `click_entity` silently clicks a different entity. Map one to the other with `list_scene_entities crdtEntity:<crdt id>`, which returns that entity's engine `id` in one call (every listed entry carries both `id` and `crdtEntity`), or with `get_entity_details <engine id>`, whose dump lists `CRDTEntity` alongside the components. Address by world point (`x/y/z`) when you know where a thing is and only have its CRDT id.
- **`click_entity` sends the left click by default** (`button: pointer`, `IA_POINTER`). A handler bound to E or F (`InputAction.IA_PRIMARY` / `IA_SECONDARY`) never fires from it: pass `button: primary` / `secondary`, or `press_input action:primary` with the `entityId`. `hit:true` with a `warning` that *the entity declares no PointerEvents entry for pet_down/pointer; it listens for: …* means the aim was right and the button wrong.
- **A click needs a `PointerEvents` component, a collider, range and a clear line.** The aim is a real camera-origin raycast.
  - Range is the entity's `maxDistance` (default 10 m), measured from the **avatar**, not the camera, to where that ray enters the collider. Move the avatar close first.
  - The player must stand on the scene's parcel: off-parcel clicks fail with "no running current scene".
  - For GLTF entities whose collider sits away from the pivot, pass an explicit `x/y/z` aim point.
- **`look_at` the aim point immediately before every `click_entity`, `hover_entity` or aimed press.** A stale orbit can put another entity in the line, or refuse a target the player stands well within. `move_to` with `lookAt*` aims as well. That pose photographs worst, since the avatar then occludes the target: verify from the scene's own channel (`get_scene_logs`, `get_entity_details`), or `move_to` a mark offset sideways from the camera→target line before capturing.

**Reading a pointer result:**

| Field | Meaning |
|---|---|
| `hit` | The verdict: assert on it. Then **compare the returned `crdtEntityId` with the one you aimed at**. |
| `blockedBy*` | An occluder with no `PointerEvents` of its own is in the way: reposition and retry. A **clickable** occluder is not reported: an aim without `entityId` returns `hit:true` for that wrong entity and fires its handler. With an `entityId`, the click reaches that entity or nobody. |
| `distance`, `hit distance` | The camera-to-hit ray length, never the gated number: it can exceed `maxDistance` on a successful call, and in a refusal it is no proof the player stands too far away. |
| `upRayMissed: true` | The release did not reach the target (it moved, or something slid into the line, e.g. a door starting to swing). The scene got the press and **no** release, so a scene that tracks held pointers is left holding one. |
| `rootBroadcast: true` | The edge went to the scene **root**. A refused `x/y/z`-only aim or a `click_at` miss posts one `PET_DOWN` there (`PET_UP` follows on a later tick), so a scene's global counters climb while you drive negative cases. A refused hover posts only a hover edge, which moves no counter. A refusal also fires `PetHoverEnter`/`PetHoverLeave` on whatever the ray reached. |

- **An edge that lands on an entity never also reaches the scene root**, a wrong-button click included: that entity still gets a raw `PointerEventsResult` for the button you sent (`inputSystem.isTriggered(IA_POINTER, PET_DOWN, entity)` sees it), and a root counter that stays put is the expected reading.
- **Observing the root:** `inputSystem.isTriggered` and `getInputCommand` cannot read the scene root in ANY form. Without an entity they scan every entity's result, and `engine.RootEntity` is `0`, which the SDK's `if (entity)` guard treats as absent. The scene must read `PointerEventsResult.get(engine.RootEntity)` with a timestamp watermark. Check the scene's measurement before blaming the client: a counter that only increments inside an active state stays at zero both when nothing was sampled and when every sample missed.
- **To drag a held pointer across the world, use `sweep_pointer`, not `ui_drag`.** It presses on a target (`entityId` or `x/y/z`, with `PointerEvents` in range, like `click_entity`), turns the camera while held (`deltaX`/`deltaY`/`seconds`; calibrate the unit per [`camera-and-movement.md`](camera-and-movement.md)), then releases. It is the only gesture that drags the ray a scene samples from `PrimaryPointerInfo`; `click_at`/`click_entity` do not move it.
  - **`look_at` the target immediately before**: a press on something off screen still reports `hit`, but parks no pointer, so the camera turns and no ray is dragged.
  - Read `pressed.hit` too: a press that landed on nothing armed nothing.
- **Your calls are serialised.** A held `press_input` issued together with a `camera_look` holds with the camera pinned, then turns after the release; `sweep_pointer` exists for that. A read in the same batch is serialised too, so make no claim about concurrency from it: only a **detached background poller** started before the gesture (raw JSON-RPC `get_player_state` on a ~135 ms loop) can show it. `screenshot` does *not* queue this way (SKILL.md: one per batch).
- **`get_reticle` is the "can a player find this by aiming" check.** `look_at` first, then read what the ray reaches: `kind` is `scene_entity` (with `crdtEntityId`, `hoverText`, `withinRange`, `hoverQualified`), `avatar`, `world` or `nothing`. A prompt that `click_entity` reaches by id but `get_reticle` never names is one a player cannot find. It errors while the cursor is panning or the in-world camera is open.
  - The ray goes through the screen centre while the cursor is locked, and through the cursor when it is free.
  - With `cursor.onScreen` false (normal when you drive from a terminal, or in the Unity Editor), the ray goes through the off-screen pixel while `center` is clamped to the edge. Never feed that `center` to `click_at`: lock the cursor or aim by `x/y/z`.
- **`get_visible_entities` answers "is it in frame" without an image**: rendered entities in the camera frustum, largest on screen first. **Occlusion is not evaluated** and a bounds box is larger than its mesh, so it proves framing, never visibility through walls. Avatars are not included.
- `hover_entity` holds the reticle on an entity without clicking and reports the hover tooltip text.

## Input actions

- `press_input` sends any SDK input action (primary/secondary/action_3…). It does NOT move the player: combine with `walk` when a scene expects movement keys.
- **Always aim it (`entityId` or `x/y/z`) when you want a specific target.** An unaimed `press_input` binds to whatever the client's cursor pixel rests over, wherever the human left it, even outside the window, and neither `look_at` nor a preceding aimed gesture controls that. It can hit an interactable many metres away and tens of degrees off the camera's axis, which also suppresses the root broadcast you meant to send. A `warning` names an off-window cursor: read it before reading the scene.
- **For a deliberate root broadcast**, pitch the view into empty sky with `camera_look deltaY:8 seconds:1.5`, repeating until the returned `cameraRotationEuler.x` shows an empty view (Unity eulers: `351.82` is -8°, `306` is -54°, the third-person clamp). **`entityBound: false` says where the press was sent, not that the scene received it**: confirm in the scene's own channel (*Observing the root*, above).
- **A rejected argument says what arrived.**
  - `... (y arrived as string "3.0", not a number)`: some MCP clients send a whole number written `N.0` as a string. Write `3`, not `3.0`. An `x/y/z` that is not three numbers is refused, never replaced by a default aim.
  - `action does not accept string "PRIMARY"; the values are lowercase, one of: …`: enum values are lowercase and matched exactly (`primary`, `action_3`, never `PRIMARY`, `IA_PRIMARY` or `action3`).
  - `ui_drag has no argument 'device'; its arguments are: …`: that key belongs to a sibling tool.

## Movement

- `walk` moves relative to the camera and requires a direction: `directionY: 1` for forward (`directionX` strafes). Scene `InputModifier` locks apply to `walk` exactly as they do to WASD, so a zero-distance result inside a freeze zone proves the lock works; pass `ignoreInputModifiers: true` to escape deliberately.
- **`move_to` is a teleport and scenes notice.** Movement observers see a superhuman burst (e.g. `distance=16m over 0.05s avgSpeed=320m/s`), and a teleport from one trigger volume into another can deliver `enter(B)` **before** `exit(A)`: the late exit handler then clears the state just installed, so a scene-wide `InputModifier` silently ends up cleared while the player stands inside the zone that set it. Use `walk` when the scene watches movement or trigger boundaries, and re-enter a zone on foot before trusting its state.
- Collider checks beat pixels for physics: `look_at` straight at the target, `walk` forward, then compare `get_player_state` positions to prove passage or blockage.

## Scene UI (`ReactEcsRenderer` panels)

**Finding and clicking elements**

- `ui_list stack:sdk` lists the interactable elements with their CRDT ids and screen rects; `ui_click`/`ui_set_text` fire the events a user produces.
- **Re-run `ui_list` after any click that opens, closes or re-lays out UI, and after every `reload_scene`, hot reload or relaunch**: ids and rects change, and clicks planned from a stale listing land on the wrong elements.
- A covered element fails with `blockedBy` instead of clicking through: that is the check working. Rows fully covered by the scene's own debug panel can be missing from the listing altogether: when an expected element is absent, hide your own overlays first.
- **An invisible client panel can eat your click.** The chat feed's viewport is transparent, sorts above scene UI and still takes clicks, even with the chat collapsed, and how far up it reaches varies with screen size and chat state. Don't pre-empt it: issue the plain click and read the result. On `blockedBy: ".../ChatMessages/Viewport"` a real click there focuses the chat too, so move the element, or pass `force: true` deliberately for that one call.
- **A `disabled` element is refused**, since a user cannot type into or click one; `ui_list` marks it `disabled: true`. `force` only skips the occlusion check.
- **`click_at` cannot address UI**: it rays into the 3D world. Click UI with `ui_click`, by `crdtId` (sdk) or `path`/`id` (ugui). A `click_at` on a pixel covered by UI **fails** with the cover in `blockedByUi`; for scene UI it names the `crdtId` ("the scene's UI (crdtId 598)"), which you can feed to `ui_click`. `force: true` only when you deliberately want the world through an overlay.
- **Read `delivered` on every scene-UI `ui_click` result**: `{enter, down, up}`, each `consumed` (the scene received it), `not_declared` (the element has no handler for it, which is fine) or `not_drained` (nothing reached the element, or the scene has not read it). An unconsumed press or release fails the call, so a success is evidence of delivery. An element that declares neither a press nor a release handler fails outright ("declares no PET_DOWN or PET_UP handler") instead of answering `ok` for a click that told the scene nothing.
- Every left click on scene UI also posts one `IA_POINTER` down/up to the scene root, exactly as a human's does: expected, not a leak.

**Text input**

- **Trust the scene, never the pixels, for an `<Input />` value.** The write reaches `onChange`, but the rendered field is a separate buffer repainted only when the scene's own `value` prop changes, so it can keep *old* text after the scene clears it. Verify through `get_scene_logs`, `get_entity_details` or an echo label.
- **`submit: true` empties the box, and that is the submit working**, as when a human presses Enter.

**Hover**

- **`ui_hover` parks the pointer**: `ui_hover` (`stack:sdk crdtId:<id>`) → screenshot / `get_scene_logs` → `ui_hover leave:true`. Verify hover-only UI (a tooltip, a hover label) from such a capture, never from code; for a hover state the scene keeps outside the element, force it visible in code for the capture.
- The hover also ends at the next `ui_*` gesture, whose result then carries `hoverEnded`, so a hover count across a click is off by one from a human's.
- Only the addressed element is entered: a container's `onMouseEnter` needs the container's own `crdtId`. A covered element needs `force: true`.
- An element removed while hovered never gets a leave, so the scene's `onMouseLeave` never fires.

**Dragging and scrolling**

- **Pass `path:"sdk"` whenever a `ui_drag` targets the scene's UI.** It delivers a press on the start element and a release on the end element, nothing in between, and fails with the reason when it cannot apply. The default `path:"auto"` can fall back to the virtual mouse (result `path:"device"` with a `pathReason`) and drag the 3D world instead, and identical calls can take different paths while the UI is still laying out.
- **Feed `ui_drag` an element's `center`; never divide its `screenRect` by the screenshot size.** `screenRect` is in *screen* pixels, on a HiDPI display far larger than the image (~3424x1926 while `screenshot` returns 1280x720). For any other point, normalize against the result's `screen: {width, height}`.
- **`path:"device"` drives the world or client UI only, and verifies no target.** `ok` means the mouse states were replayed: read `pointerOver: {start, end}`, which names what each end was over, or `"world"`. Over the world it drags nothing and does not move the camera; it can fail with "the drag panned the camera instead of dragging", or "pointer gestures need a free cursor" while the cursor is locked.
- `ui_scroll`'s **positive `dy` scrolls the content down**. "Did not move" means a clamp (already at that end, or nothing overflows), not a broken call.

**The device path (`ui_click device:true`, `ui_hover device:true`, `ui_drag path:"device"`)**

- Use it only when hit-testing itself is under test; the semantic path is the default and does not go through the devices.
- It refuses while the game would not receive device input, naming the cause: *the Unity Editor's Game view is not focused…* or *the automation mouse is disabled…*. Click into the Game view (or focus the Explorer window) and retry.
- `ui_click device:true` reaches scene UI with the same `delivered` verdict, but `force` cannot aim it *through* a client surface: the cover takes it and the verdict reads `not_drained`. `ui_hover device:true` is client UI only.

## Trigger areas

- Trigger areas fire `onTriggerEnter` immediately after `reload_scene` if the player is already inside one: reposition the player outside all triggers before testing enter/exit sequencing, and treat post-reload trigger logs as stale state.
- **Thin `TriggerArea` volumes never fire.** A 0.1 m-tall slab (a floor plate or zone marker) does not overlap the avatar capsule standing on top of it. Keep the thin box as the visual and put the trigger in a separate invisible box ~2 m tall centred at capsule height.

## Sound

`get_audio_state` is the one channel through which a sound cue can be judged at all: every `AudioSource`, `AudioStream` and `VideoPlayer` of the current scene, nearest to the player first. `onlyPlaying: true` narrows it to what is sounding; `limit` defaults to 50.

- It is a snapshot of this frame, so a cue fired for 0.3 s needs the read to land inside that window, or a log line beside it.
- `state` is `not_created` while the scene has declared the emitter but the client has not built it, then `loading`/`ready`/`playing`/`paused`/`error`…
- `volume` has `authored` (from the scene) and `live` (from the client, 0 while the scene is not current).
- A spatial emitter farther than its `maxDistance` is inaudible even while `playing`: compare it with `distance`.
