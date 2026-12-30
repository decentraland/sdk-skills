---
name: add-interactivity
description: Event-driven interactivity on Decentraland entities - clicks and hover (pointerEventsSystem), E/F presses near an entity (proximity events), enter/exit zones (TriggerArea), raycasts. For per-frame key polling, cursor lock, InputModifier or the action bar see advanced-input; for screen buttons see build-ui.
---

# Adding Interactivity to Decentraland Scenes

Code samples for every section, the option table and the raycast options: `{baseDir}/references/input-reference.md`.

## RULE: Fetch composite entities — never re-create them

A clickable static prop lives in the composite like any static entity (**sdk-scenes** → *CRITICAL RULE — Composite-first scene authoring*). Attach its handlers in code, inside `main()` or later, to the entity you look up by name (`engine.getEntityOrNullByName(EntityNames.Door_1)`; use the `EntityNames` member and log a `null` lookup, **composites** → By Name) or by tag (`engine.getEntitiesByTag('Crystal')`). `engine.addEntity()` would create a duplicate. Patterns: `{baseDir}/../composites/composite-reference.md` → Referencing Composite Entities from Code.

## Decision Tree

| Need                                                  | Approach         | API                                         |
| ----------------------------------------------------- | ---------------- | ------------------------------------------- |
| Click/hover on a specific entity                      | Pointer events   | `pointerEventsSystem.onPointerDown()`       |
| Button press when player is nearby (no aiming needed) | Proximity events | `pointerEventsSystem.onProximityDown()`     |
| Detect player entering an area                        | Trigger area     | `TriggerArea` + `triggerAreaEventsSystem`   |
| Detect objects in a direction                         | Raycasting       | `raycastSystem` or `Raycast` component      |
| Poll key state every frame, keys not tied to an entity | **advanced-input** | `inputSystem.isTriggered()` / `isPressed()` |
| Read cursor position / lock state                     | **advanced-input** | `PointerLock`, `PrimaryPointerInfo`         |

Mobile has no keyboard: rely on pointer events and on-screen buttons rather than key presses.

## Pointer Events (Click / Hover)

`pointerEventsSystem.onPointerDown()`, `.onPointerUp()`, `.onPointerHoverEnter()`, `.onPointerHoverLeave()`. Set `maxDistance` in the opts (8–16m typical) and a `hoverText` that tells players the outcome. Remove with `.removeOnPointerDown(entity)` etc. when the entity is removed.

### Colliders

- Pointer events reach only an entity with a collider on `ColliderLayer.CL_POINTER`. Primitive or invisible hitbox: `MeshCollider.setBox(entity)`. GLB: set its collision masks per **add-3d-models** → *RULE: Always check for built-in colliders* (`visibleMeshesCollisionMask` defaults to `0`, so a GLB without `_collider` meshes is not clickable until you set it).
- **Occluders need `CL_POINTER` too.** The pointer ray stops at the closest collider on `CL_POINTER` and ignores `CL_PHYSICS`-only ones, so a clickable behind a physics-only wall, floor or door stays reachable. Give enclosing geometry mask `3` (`CL_PHYSICS | CL_POINTER`).
- **Faces seen from behind don't stop the ray.** A wall of single-sided panels, or a window's paper facing outward, lets hovers and clicks through from its back side even with `CL_POINTER`. Put an invisible `CL_POINTER` box behind it, or build the panel with both windings.
- **Register the handler on the entity that owns the collider.** On a parent group, or on a child with no collider of its own, it never fires. When the collider mesh is on a child of an empty parent, register on the child or give the parent its own `MeshCollider`.
- **Hiding is not disabling.** A prop hidden with `VisibilityComponent` keeps its colliders: it still takes clicks, fires its handler and occludes clickables behind it (**advanced-rendering** → *VisibilityComponent*). An invisible click box your logic stopped reacting to blocks the ray too. To switch a clickable off, remove its handler and its collider together (`MeshCollider.deleteFrom`, or the GLB masks set to `CL_NONE` as that section shows), and add them back together.
- **A handler without a collider is logged** every 10 s, once per entity: `Missing MeshCollider component on entity <n>` (has `PointerEvents`, but no `GltfContainer`, no `UiTransform` and no `MeshCollider` on `CL_POINTER`).

### Skinned-mesh exception

A skinned / armature-rigged GLB (NPCs, characters) with no `_collider` mesh does not receive pointer events through `visibleMeshesCollisionMask: ColliderLayer.CL_POINTER` (observed; the exact rigging conditions are undocumented, so verify per model). Add an invisible box collider on `CL_POINTER`, parented to the entity so it tracks movement, and register the handler on the collider:

```typescript
import { engine, MeshCollider, ColliderLayer, pointerEventsSystem, InputAction, Transform } from '@dcl/sdk/ecs'
import { Vector3 } from '@dcl/sdk/math'

// `npc` is the rigged GLB entity (with GltfContainer + Animator); its visibleMeshesCollisionMask can stay 0
const clicker = engine.addEntity()
// scale to the avatar bounds
Transform.create(clicker, { position: Vector3.create(0, 0.45, 0), scale: Vector3.create(2, 2.9, 2), parent: npc })
MeshCollider.setBox(clicker, ColliderLayer.CL_POINTER)

pointerEventsSystem.onPointerDown(
  { entity: clicker, opts: { button: InputAction.IA_PRIMARY, hoverText: 'Talk', showFeedback: true } },
  () => { /* handle click */ }
)
```

An `AvatarShape` NPC has no mesh collider at all and needs the same child collider: **npcs** Option A.

### Distance rules (`maxDistance` / `maxCameraDistance` / `maxPlayerDistance`)

- `maxDistance` is the distance from the **avatar**, not the camera; default `10`. Older SDK/protocol comments calling it a camera distance are wrong.
- `maxCameraDistance` (`@dcl/sdk` 7.28.0+, unset by default) measures from the active camera and combines with `maxDistance` as an **OR**. Use it only when the check belongs to the camera (e.g. a fixed `VirtualCamera`).
- `maxPlayerDistance` is a `[DEPRECATED]` alias of `maxDistance`; set it only on proximity events, which also have a shorter range (see *Proximity Events*).

When a range or outline behaves differently from what you computed, read `{baseDir}/references/input-reference.md#distance-and-outline-rules` (combination table, measurement origins, what the hover outline draws).

### Feedback options: `showFeedback` gates `hoverText`

- `showFeedback` (default `true`) enables the hover UI. With `false`, no hover text shows regardless of `hoverText`. With `true` and no `hoverText`, desktop shows "Interact"; an empty string shows no tooltip.
- `showHighlight` (default `true`) is the entity outline on hover. It also needs `showFeedback` on to be visible.
- The outline covers the hit entity and its **descendants** only. An invisible hitbox beside a model outlines nothing: make the visible parts children of the hitbox. A hint marker, light beam or particle mesh parented under a clickable lights up with it: keep it on a sibling anchor.

### PITFALL: never (re-)register a pointer handler from inside its own callback

Calling `onPointerDown` / `removeOnPointerDown` (or the Up / Hover variants) for an entity **from within that entity's own pointer callback** makes one click fire the handler several times: the SDK is still iterating that entity's handlers and visits the re-inserted one again. Register each handler exactly once, never from a callback or a per-frame system. To change hover text, mutate the existing component in place:

```typescript
import { Entity, PointerEvents } from '@dcl/sdk/ecs'

function setHoverText(entity: Entity, hoverText: string) {
  const pe = PointerEvents.getMutableOrNull(entity)
  if (!pe) return
  for (const entry of pe.pointerEvents) {
    if (entry.eventInfo) entry.eventInfo.hoverText = hoverText
  }
}
```

### Callbacks run before your systems

`pointerEventsSystem` callbacks run before every scene system at the default priority (`100e3`) in the same tick. Handle a click in one place: a callback that sets a flag or removes an entity hides that click from a system of yours that would also have read it through `inputSystem.isTriggered(..., entity)`.

### Input actions

The `button` in `opts` is an `InputAction` (`IA_POINTER` left mouse, `IA_PRIMARY` E, `IA_SECONDARY` F, `IA_ACTION_3`–`IA_ACTION_6` keys 1–4, …). Full key map: **advanced-input** → *All InputAction Values*. The mouse wheel is **not available** as an input.

### All Event Types

`PointerEventType`: `PET_DOWN`, `PET_UP`, `PET_HOVER_ENTER`, `PET_HOVER_LEAVE` (cursor), `PET_PROXIMITY_ENTER`, `PET_PROXIMITY_LEAVE` (player walks into or out of the entity's range; desktop only).

### Register every event type you read

The mobile client and Bevy report only the event types, and buttons, listed in an entity's `PointerEvents`. The desktop client sends down and up for every button once the entity is in range (give all its entries the same `maxDistance`: the last one listed decides), but hover only for registered hover entries with button `IA_POINTER` or `IA_ANY`. A scene that polls a type it never registered works on desktop and is silent on phones.

- **Release:** an entity whose `PET_UP` you read (`inputSystem.getInputCommand(IA_POINTER, PET_UP, entity)`, a hold-and-release mechanic) also registers it: `pointerEventsSystem.onPointerUp`, or a `PET_UP` entry in its `PointerEvents`.
- **Hover as aim:** to know what the player aims at (a mobile action button's label, a throw target), no scene raycast is needed: the client resolves the hovered entity against every collider in the way, under the cursor, or under the crosshair while the cursor is locked and on mobile.
  - Register `onPointerHoverEnter` / `onPointerHoverLeave` beside the click with the click's own `maxDistance`, so hover is reported exactly where the click would work.
  - Pass `showFeedback: false, showHighlight: false`: the click's entry keeps the hint, but on desktop these flags remove the entity's outline.
  - Keep the default button (`IA_ANY`): the mobile client reports hover with it.
- **Click or camera drag:** where the press that clicks can also turn the camera, guard a click that must be deliberate (placing an object at the spot clicked): store the camera rotation (`Transform.get(engine.CameraEntity).rotation`) on `PET_DOWN` and ignore the `PET_UP` if it has changed by more than about 0.01 per quaternion component. Register both types. This is rare on mobile (what a tap does there: **advanced-input** → *Mobile considerations*).

### Handler removal keeps the `PointerEvents` entry in step (`@dcl/sdk` 7.29.0+)

- Every `removeOn…` helper removes exactly the `PointerEvents` entry its own registration created, whether or not `hoverText` was passed: `removeOnClick` and `onPointerDown` (both `PET_DOWN` + `CURSOR`) are independent.
- **`onProximityDown` and `onPointerDown` coexist** on the same entity, and **both callbacks fire** when both conditions are met.
- On an older pin, a removal without `hoverText` leaves its entry behind (the interaction stays advertised and re-registering grows the array), and `onProximityDown` replaces an existing `onPointerDown` on the same entity.

**Opening a client panel from a handler**: `openExplorerUi` opens Explorer panels (map, backpack, places, events, …), and `openExplorerUiAndWait` (`@dcl/sdk/explorer-ui`) resolves when the player closes it. A click or button-press callback (`onPointerDown` / `onPointerUp`, not hover or proximity) counts as the user gesture only for its own tick plus one: call them **first** in the handler, before any `await`. See **scene-runtime** > "openExplorerUi -- Open Explorer Panels".

## Proximity Events (Nearby Interactions Without Aiming)

`pointerEventsSystem.onProximityDown()` and `.onProximityUp()` react to a button press while the player is near and roughly facing the entity, without aiming the cursor at it. Same signature as pointer events. Three gates must all pass:

1. **Distance**, measured from the capsule center (~1m above the feet). On desktop 3 m is both the default and the ceiling; a larger value is silently clamped. Beyond that, use a `TriggerArea` or a cursor pointer event.
2. **Facing cone**: the entity is inside a ~120 degree horizontal cone in front of the **avatar** (its facing, not the camera's).
3. **Occlusion raycast**: nothing sits between the player and the entity.

- **Set both `maxDistance` and `maxPlayerDistance` to the same value, 3 or less.** Desktop uses the larger of the two. The mobile app reads only `maxPlayerDistance` here and treats it as 0 when unset, so without it the interaction never fires on a phone. This is the one place to use that deprecated option.
- **`.onProximityEnter()` / `.onProximityLeave()`** (`@dcl/sdk` 7.22.2+) report the player walking into or out of range, on desktop only. **Pass `button: InputAction.IA_POINTER`**: with the default (`IA_ANY`) or any other button the callback never runs. The mobile app never fires them: use a `TriggerArea` for anything a mobile player needs.
- **Priority:** a pointer interaction the player is aiming at always wins over a proximity one, whatever their `priority`. Among proximity entities in range only one responds: the highest `priority`, then the closest.
- Only one proximity registration per event type per entity. Register once at setup, outside any system. Remove with `.removeOnProximityDown(entity)` etc.
- `maxCameraDistance` is ignored on this path; the other pointer options apply.

Door example: `{baseDir}/references/input-reference.md` → *Proximity Interactions*. Declarative form (`InteractionType.PROXIMITY` in the `PointerEvents` component, for polling or for pointer + proximity on one entity): same file → *Declarative Pointer Events Component*.

## Trigger Areas (Proximity Detection)

`TriggerArea` detects an entity entering a region. Prefer it over checking the player position every frame and over the older `@dcl-sdk/utils` `triggers.addTrigger()` helper.

**Scene open in the Creator Hub?** Place the `utils` **Trigger Area** Smart Item instead of hand-building the entity; it arrives with the shape param, collider filter and Reactions wiring (see **creator-hub-mcp**).

```typescript
import {
  engine,
  Transform,
  TriggerArea,
  triggerAreaEventsSystem,
  ColliderLayer
} from '@dcl/sdk/ecs'
import { Vector3 } from '@dcl/sdk/math'

const zone = engine.addEntity()
Transform.create(zone, {
  position: Vector3.create(8, 1, 8),
  scale: Vector3.create(4, 2, 4) // 4m × 2m × 4m box
})
TriggerArea.setBox(zone, ColliderLayer.CL_PLAYER)

triggerAreaEventsSystem.onTriggerEnter(zone, (result) => {
  if (result.trigger?.entity !== engine.PlayerEntity) return // local player only
  console.log('player entered')
})
triggerAreaEventsSystem.onTriggerExit(zone, (result) => {
  if (result.trigger?.entity !== engine.PlayerEntity) return
  console.log('player left')
})
triggerAreaEventsSystem.onTriggerStay(zone, (result) => { /* every tick while result.trigger?.entity is inside */ })
```

- **Callbacks:** `onTriggerEnter` and `onTriggerExit` fire once, `onTriggerStay` every tick while inside. Detach with `removeOnTriggerEnter/Stay/Exit(entity)`. Use these rather than reading the `TriggerAreaResult` component.
- **Filter on `result.trigger?.entity`**, the entity that entered. `result.triggeredEntity` is the trigger area itself, despite its name. `CL_PLAYER` fires for remote players too, so guard every physics/UI side effect with the check above. All fields: `{baseDir}/references/input-reference.md#trigger-area-callback-fields`.
- **The Transform *is* the volume.** `PBTriggerArea` carries only `mesh` and `collision_mask`; size, position and rotation come from the entity's `Transform` (parent chain included), and the volume tracks scale changes made at any time. `AvatarModifierArea` and `CameraModeArea` are the opposite: their explicit `area: Vector3` overrides `Transform.scale`, so scaling those entities later changes nothing (**player-avatar**, **camera-control**).
- **Sphere:** `TriggerArea.setSphere(entity, ColliderLayer.CL_PLAYER)`. The scale is the **diameter** (`scale 6` → 3 m radius). Keep it uniform; the result of a non-uniform scale is undefined.
- **Collision mask:** default `CL_PLAYER`; bitwise-OR other `ColliderLayer` values to react to more. **To make a scene entity trip an area**, give it a `MeshCollider`/`GltfContainer` collider on a custom layer (e.g. `visibleMeshesCollisionMask: ColliderLayer.CL_CUSTOM4`) and include that layer in the area's mask (`ColliderLayer.CL_PLAYER | ColliderLayer.CL_CUSTOM4`). A `TriggerArea` can also ride on a moving or falling entity to detect when *it* enters another volume.
- **Create the area once; gate the reaction with your own flag.** Deleting and re-adding `TriggerArea` gives a player standing inside a new enter, which repeats a grant or reward. Changing the `collisionMask` of a live area also sends enter or exit to entities already inside whose layers now match or stop matching.

### PITFALL: a thin trigger never fires

The avatar capsule never overlaps a ~0.1m slab it stands on, so a pressure plate or floor marker with the `TriggerArea` on the slab silently never fires. Keep the slab as the visual and put the trigger in a **separate invisible box ~2m tall** on it:

```typescript
const plateTrigger = engine.addEntity()
Transform.create(plateTrigger, {
  position: Vector3.create(plate.x, plate.y + 1, plate.z), // centered 1m up
  scale: Vector3.create(3, 2, 3),                           // 2m tall
})
TriggerArea.setBox(plateTrigger)
```

### PITFALL: overlapping zones, recompute from occupancy

When two zones each install some state (an `InputModifier`, a camera mode, an ambience track), do not set it on enter and clear it on exit. A teleport (`movePlayerTo`) that crosses both volumes can deliver the destination's enter **before** the origin's exit, which then wipes what the enter installed, and the order is not deterministic in either direction. Handlers only flip an occupancy flag; one function derives the state from all flags:

```typescript
let insideZoneA = false
let insideZoneB = false

// every enter/exit handler: set its flag, then call this
function applyModifierFromOccupancy() {
  if (insideZoneA) InputModifier.createOrReplace(engine.PlayerEntity, { mode: { $case: 'standard', standard: { disableAll: true } } })
  else if (insideZoneB) InputModifier.createOrReplace(engine.PlayerEntity, { mode: { $case: 'standard', standard: { disableRun: true } } })
  else InputModifier.deleteFrom(engine.PlayerEntity)
}
```

### Pickups / collectibles: polish details

Full example: `{baseDir}/references/input-reference.md` → *Collectible Pickup*.

- **Delay the removal ~0.12 s.** On collect, start the feedback (sound, particle burst, scale-out tween) and remove the entity with `timers.setTimeout(() => engine.removeEntityWithChildren(coin), 120)` (`timers` from `@dcl/sdk/ecs`, never the JS global); removed in the same tick, the item blinks out before the effect reads. Gate the handler with a `collected` flag so it cannot fire twice meanwhile.
- **Play the pickup sound from a separate, persistent entity**: removing an entity cuts its `AudioSource`. Vary its pitch per pickup (see **audio-video**).
- **A flat coin edge-on is invisible.** `MeshRenderer.setCylinder` is Y-axis aligned, so a thin disc (`scale` y ≈ 0.06) lies flat like a manhole. Put the disc on a **child** rotated 90° on X so it stands upright, and spin the **parent** around Y (`Tween.setRotateContinuous`).

## Raycasting

**Callback-based** (recommended): `raycastSystem.registerLocalDirectionRaycast()` (relative to the entity's world rotation), `.registerGlobalDirectionRaycast()` (world-space, ignores it), `.registerGlobalTargetRaycast()` (aim at a position), `.registerTargetEntityRaycast()` (aim at an entity). Remove with `.removeRaycasterEntity()`.

**Component-based**: create `Raycast`, read `RaycastResult` in a system (`globalOrigin`, a normalized `direction`, `hits[]`, `timestamp`, `tickNumber`). Set `continuous: false` unless you need per-frame results: `true` re-casts every frame. Samples, direction types and all options: `{baseDir}/references/input-reference.md` → *Raycasts*.

- **Always pass `collisionMask`.** The `raycastSystem` helpers default to `CL_PHYSICS`. A raw `Raycast` with no mask hits only `CL_PHYSICS` on desktop but `CL_POINTER | CL_PHYSICS` on mobile.
- **`RaycastQueryType.RQT_HIT_FIRST` returns the closest hit** on desktop and mobile. `RQT_QUERY_ALL` returns every hit in no particular order. The desktop client examines at most 10 colliders per ray, not necessarily the nearest 10, so in dense geometry narrow the mask or shorten the ray (shortening has no effect on mobile, next point). `RQT_NONE` skips the cast and, on desktop, writes no result, so a callback never fires.
- **Filter hits by range yourself.** The mobile app casts at least 1000 m whatever `maxDistance` says, so ignore any hit whose `length` exceeds your range: `result.hits.filter((hit) => hit.length <= range)`.
- **Origin:** the entity's world position (parent chain applied) plus `originOffset`. Hit `position` is in scene coordinates: convert it to the parent's local space before writing it into a parented `Transform`.
- **What the player looks at:** cast from `engine.CameraEntity`. Along the cursor (locked or free), use `PrimaryPointerInfo.worldRayDirection` as the direction, and check that it is defined first: an unset field copied into a component throws when that component serializes (**advanced-input** → *Field details*).
- **Hitting other players (shooters):** a ray hit on a remote avatar carries no `entityId`. Attach invisible colliders to each enemy with `AvatarAttach` on `ColliderLayer.CL_CUSTOM1` only, and cast with that layer: `{baseDir}/references/input-reference.md` → *Hit volumes on players*.
- **One pending ray per entity:** registering a second callback ray on the same entity replaces the first. To cast many (snapping falling props to the ground), keep one dedicated raycaster entity with only a `Transform`, queue the requests, move it to each origin and cast the next when the previous answers. Casting from the prop itself can hit the prop.
- **A one-shot ray answers two scene ticks after you create it**, at any distance (desktop).
  - Guard the callback against state that changed meanwhile (an epoch counter, `Transform.has(target)`), and add a timeout: the desktop client leaves rays on entities more than about 64 m from the camera pending, so their callback never comes.
  - For an action that must hit what the player aims at *now* (a shot, a placement), keep a `continuous: true` ray on a child of `engine.CameraEntity` while the action is available and read its latest `RaycastResult` in the click handler. Remove it (`removeRaycasterEntity`) when the action is off.
  - A chain of one-shot rays (reflections off moving mirrors) lags further behind each step: trace it in scene code against your own geometry.

## Smart Items: behavior is Script code, not a trigger graph

Most catalog Smart Items are `asset-packs::Script` code with `@action` methods, not an Actions/Triggers graph: their "When X" hooks are optional `ActionCallback` params. Doors, chests and levers share their state between players; most buttons, signs and effects do not. Before inspecting, extending or making one shared: **script-components** → *Script-based Smart Items*.

## Example scenes

Ground truth, under https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/ : `3,2-proximity-interactions`, `30,20-pointer-events-feedback`, `34,20-pointer-events-distances`, `75,-9-trigger-areas`, `149,149-synthetic-input-showcase` (tall trigger box, occupancy recompute), `0,0-cube-spawner` (declarative `PointerEvents`), `77,-1-raycast-unit-tests`.
