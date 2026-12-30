# Interactivity Reference: code and option tables

The rules are in `../SKILL.md`; this file holds the samples and tables. Contents: Pointer events, Options, Distance and outline rules, Declarative component, Proximity Interactions, Trigger areas (layers, collectible, callback fields), Raycasts (options, camera, hit volumes on players).

## Pointer events

```typescript
import { engine, Transform, MeshRenderer, MeshCollider, pointerEventsSystem, InputAction } from '@dcl/sdk/ecs'
import { Vector3 } from '@dcl/sdk/math'

const cube = engine.addEntity()
Transform.create(cube, { position: Vector3.create(8, 1, 8) })
MeshRenderer.setBox(cube)
MeshCollider.setBox(cube) // without a CL_POINTER collider the handler never fires

pointerEventsSystem.onPointerDown(
  { entity: cube, opts: { button: InputAction.IA_POINTER, hoverText: 'Click me!', maxDistance: 10 } },
  (event) => { console.log('Cube clicked!', event.hit?.position) }
)
```

`onPointerUp`, `onPointerHoverEnter`, `onPointerHoverLeave` and the four `onProximity…` functions take the same two arguments. Each has a remover that takes the entity: `removeOnPointerDown(cube)`, and likewise `removeOnPointerUp`, `removeOnPointerHoverEnter`, `removeOnPointerHoverLeave`, `removeOnProximityDown`, `removeOnProximityUp`, `removeOnProximityEnter`, `removeOnProximityLeave`.

For a GLB with no `_collider` meshes, the collider is `GltfContainer.create(entity, { src: 'assets/Models/button.glb', visibleMeshesCollisionMask: ColliderLayer.CL_POINTER })`.

## Options

| Option | Description |
|---|---|
| `button` | `InputAction` to listen for. |
| `maxDistance` | Meters from the player's **avatar**. Default `10` for cursor events; proximity events on desktop use 3 m, default and ceiling. |
| `maxPlayerDistance` | `[DEPRECATED]` alias of `maxDistance`; if both are set, the **larger** wins. Set it on proximity events: the mobile app reads only this one there (0 when unset). |
| `maxCameraDistance` | Meters from the **active camera**. Unset by default. ORs with `maxDistance`; ignored for proximity. `@dcl/sdk` 7.28.0+. |
| `hoverText` | Hint text shown while the entity is hovered or in range. |
| `showFeedback` | Show the hover hint. Default `true`. |
| `showHighlight` | Outline the entity. Default `true`. |
| `priority` | Which proximity entity responds when several are in range; higher wins. |

## Distance and outline rules

Read when an interaction range or hover outline behaves differently from what you computed. Example scene: `34,20-pointer-events-distances`.

| Set | Interaction allowed when |
|---|---|
| only `maxDistance` | player distance <= `maxDistance` |
| only `maxCameraDistance` | camera distance <= `maxCameraDistance` |
| both | player distance <= `maxDistance` **OR** camera distance <= `maxCameraDistance` (OR, not AND) |
| neither | player distance <= 10 (the implicit default) |

The default third-person camera trails the avatar by ~7m, so a camera-only rule of 10m is much tighter in practice than it reads.

Measurement origins (matters when a threshold behaves ~1m off):

- Cursor player distance: avatar ROOT (feet, `Transform.get(engine.PlayerEntity).position`) to the hit point on the collider surface.
- Cursor camera distance: the ray length from the camera to the hit point.
- Proximity distance: from the capsule **center** (~1m above the feet), not the feet and not the hit point, so it differs from the cursor reading by roughly 1m on the same spot.

### What the outline draws

The renderers of the entity that owns the hit collider (which must also carry `PointerEvents`) **plus all its descendants**, never its parent or siblings. Only `MeshRenderer` primitives and GLBs are outlined; `TextShape` never is. So:

- An invisible hitbox (collider + `PointerEvents`, no mesh) outlines nothing unless the visible parts are its **children**. Placed beside the model or as a child of it, it gives events and hover text but no outline.
- A prop made of several entities, each with its own collider and handler, outlines one part at a time. Put one collider and the `PointerEvents` on a root, with the visible parts as children, or make the prop a single GLB.

## Declarative Pointer Events Component

The `PointerEvents` component with polling, instead of callbacks. Here one entity takes E when aimed at and F when nearby:

```typescript
import { engine, inputSystem, InputAction, InteractionType, PointerEvents, PointerEventType } from '@dcl/sdk/ecs'

PointerEvents.create(myEntity, {
  pointerEvents: [
    {
      eventType: PointerEventType.PET_DOWN,
      // interactionType omitted → InteractionType.CURSOR
      eventInfo: { button: InputAction.IA_PRIMARY, hoverText: 'Aim & Press E', showFeedback: true, maxDistance: 3 },
    },
    {
      eventType: PointerEventType.PET_DOWN,
      interactionType: InteractionType.PROXIMITY,
      eventInfo: { button: InputAction.IA_SECONDARY, hoverText: 'Press F nearby', maxDistance: 3, maxPlayerDistance: 3 },
    },
  ],
})

engine.addSystem(() => {
  if (inputSystem.isTriggered(InputAction.IA_PRIMARY, PointerEventType.PET_DOWN, myEntity)) {
    console.log('Aimed at and pressed!')
  }
  if (inputSystem.isTriggered(InputAction.IA_SECONDARY, PointerEventType.PET_DOWN, myEntity)) {
    console.log('Proximity button pressed!')
  }
})
```

- **`interactionType` is a sibling of `eventType` and `eventInfo`.** Inside `eventInfo` it is silently ignored and the event defaults to `InteractionType.CURSOR`.
- `PET_PROXIMITY_ENTER` / `PET_PROXIMITY_LEAVE` entries also take `interactionType: InteractionType.PROXIMITY`, and `button: InputAction.IA_POINTER`, in the entry and in the call that reads it (desktop only). With `IA_ANY` only `isTriggered(InputAction.IA_ANY, …)` sees the event, never `getInputCommand` on the entity; with any other button it never fires.
- Use `inputSystem.getInputCommand()` instead of `isTriggered` to read the `hit` data.

## Proximity Interactions

A door on a pivot, opened with E when nearby. `onProximityUp` is called the same way. `onProximityEnter` and `onProximityLeave` (desktop only) need `button: InputAction.IA_POINTER`: with the default (`IA_ANY`) or any other button the callback never runs.

```typescript
import { engine, GltfContainer, InputAction, pointerEventsSystem, Transform, Tween } from '@dcl/sdk/ecs'
import { Quaternion, Vector3 } from '@dcl/sdk/math'

const doorPivot = engine.addEntity()
Transform.create(doorPivot, { position: Vector3.create(3, 0, 4) })

const door = engine.addEntity()
GltfContainer.create(door, { src: 'assets/Models/door.glb' })
Transform.create(door, { position: Vector3.create(-1, 0, 0), parent: doorPivot })

let isDoorOpen = false
const closedRot = Quaternion.fromEulerDegrees(0, 0, 0)
const openRot = Quaternion.fromEulerDegrees(0, 90, 0)

pointerEventsSystem.onProximityDown(
  {
    entity: door,
    opts: {
      button: InputAction.IA_PRIMARY,
      hoverText: 'Open / Close',
      maxDistance: 3,
      maxPlayerDistance: 3, // the mobile app reads only this one
      priority: 1,
    },
  },
  () => {
    Tween.setRotate(doorPivot, isDoorOpen ? openRot : closedRot, isDoorOpen ? closedRot : openRot, 700)
    isDoorOpen = !isDoorOpen
  }
)
```

```typescript
import { InputAction, pointerEventsSystem } from '@dcl/sdk/ecs'

// Enter and leave: desktop only
const nearOpts = { button: InputAction.IA_POINTER, hoverText: 'Nearby', maxDistance: 3 }
pointerEventsSystem.onProximityEnter({ entity: myEntity, opts: nearOpts }, () => { console.log('Player entered proximity') })
pointerEventsSystem.onProximityLeave({ entity: myEntity, opts: nearOpts }, () => { console.log('Player left proximity') })
```

## Trigger area on custom layers

```typescript
import { ColliderLayer, engine, MeshCollider, Transform, TriggerArea } from '@dcl/sdk/ecs'
import { Vector3 } from '@dcl/sdk/math'

// `area` reacts only to custom layers
TriggerArea.setBox(area, ColliderLayer.CL_CUSTOM1 | ColliderLayer.CL_CUSTOM2)

// a moving entity that activates it
const mover = engine.addEntity()
Transform.create(mover, { position: Vector3.create(8, 0, 8) })
MeshCollider.setBox(mover, ColliderLayer.CL_CUSTOM1)
```

## Collectible Pickup (spinning coin, delayed removal)

```typescript
import {
  engine, Transform, MeshRenderer, Tween, TriggerArea, triggerAreaEventsSystem,
  AudioSource, EasingFunction, timers
} from '@dcl/sdk/ecs'
import { Vector3, Quaternion } from '@dcl/sdk/math'

// One shared SFX entity that outlives the coins (removing an entity silences its AudioSource)
const sfx = engine.addEntity()
Transform.create(sfx, { position: Vector3.create(8, 1, 8) })
AudioSource.create(sfx, { audioClipUrl: 'assets/Audio/coin.mp3', playing: false })

function spawnCoin(position: Vector3) {
  const coin = engine.addEntity() // parent: position, trigger, spin around world Y
  Transform.create(coin, { position })
  Tween.setRotateContinuous(coin, Quaternion.fromEulerDegrees(0, 90, 0), 180) // 180°/s
  TriggerArea.setBox(coin) // 1 m box from the parent's unit scale

  const disc = engine.addEntity() // child: thin cylinder stood upright so its face shows
  Transform.create(disc, {
    parent: coin,
    rotation: Quaternion.fromEulerDegrees(90, 0, 0),
    scale: Vector3.create(0.6, 0.06, 0.6)
  })
  MeshRenderer.setCylinder(disc)

  let collected = false
  triggerAreaEventsSystem.onTriggerEnter(coin, (result) => {
    if (collected || result.trigger?.entity !== engine.PlayerEntity) return
    collected = true // gate repeats: enter can fire again before removal
    Transform.getMutable(sfx).position = position
    AudioSource.getMutable(sfx).pitch = 1 + (Math.random() * 2 - 1) * 0.06
    AudioSource.playSound(sfx, 'assets/Audio/coin.mp3')
    Tween.setScale(disc, Vector3.create(0.6, 0.06, 0.6), Vector3.Zero(), 120, EasingFunction.EF_EASEINBACK)
    timers.setTimeout(() => {
      triggerAreaEventsSystem.removeOnTriggerEnter(coin)
      engine.removeEntityWithChildren(coin)
    }, 120) // the scale-out covers the disappearance
  })
}
```

## Trigger Area Callback Fields

The callback receives a `DeepReadonlyObject<PBTriggerAreaResult>`.

**Top level, the trigger area itself:**
- `triggeredEntity` — the area's own entity, never the player. A guard written as `result.triggeredEntity !== engine.PlayerEntity` is always true; use `result.trigger?.entity`.
- `triggeredEntityPosition`, `triggeredEntityRotation` — the area's `Transform` values
- `eventType` — `TAET_ENTER` (0), `TAET_STAY` (1), or `TAET_EXIT` (2)
- `timestamp` — tick timestamp

**Nested `trigger: { ... }`, the entity that entered or exited:**
- `trigger.entity` — compare against `engine.PlayerEntity` for the local player
- `trigger.layers` — that entity's collision layers, not the area's mask. A scene entity reports its own collider layers; the local player `(CL_PLAYER | CL_MAIN_PLAYER) & areaMask`; a remote avatar `CL_PLAYER & areaMask`
- `trigger.position`, `trigger.rotation`, `trigger.scale` — an avatar's in scene coordinates; a scene entity's `Transform` values

Positions of avatars and of unparented scene entities are in scene coordinates, the frame of `getPlayer().position`, so compare them directly. A parented scene entity (the area or the one that entered) reports local values: compose the parents' transforms first.

## Raycasts

### Callback helpers

```typescript
import { raycastSystem, RaycastQueryType, ColliderLayer } from '@dcl/sdk/ecs'
import { Vector3 } from '@dcl/sdk/math'

raycastSystem.registerLocalDirectionRaycast(
  { entity: myEntity, opts: { queryType: RaycastQueryType.RQT_HIT_FIRST, direction: Vector3.Forward(), maxDistance: 16, collisionMask: ColliderLayer.CL_POINTER } },
  (result) => {
    if (result.hits.length > 0) console.log('Hit:', result.hits[0].entityId)
  }
)

// registerGlobalDirectionRaycast takes the same opts, with a world-space `direction`

// the helper option is `target`; `globalTarget` exists only as the `$case` of the raw component
raycastSystem.registerGlobalTargetRaycast(
  { entity: myEntity, opts: { target: Vector3.create(8, 0, 8), maxDistance: 20, collisionMask: ColliderLayer.CL_PHYSICS } },
  (result) => { /* handle result */ }
)

raycastSystem.registerTargetEntityRaycast(
  { entity: sourceEntity, opts: { targetEntity: targetEntity, maxDistance: 15, collisionMask: ColliderLayer.CL_PHYSICS } },
  (result) => { /* handle result */ }
)

raycastSystem.removeRaycasterEntity(myEntity)
```

### Component

```typescript
import { ColliderLayer, engine, Raycast, RaycastResult, RaycastQueryType } from '@dcl/sdk/ecs'
import { Vector3 } from '@dcl/sdk/math'

const rayEntity = engine.addEntity()
Raycast.create(rayEntity, {
  direction: { $case: 'localDirection', localDirection: Vector3.Forward() },
  // or { $case: 'globalDirection', globalDirection: Vector3.Down() }
  // or { $case: 'globalTarget', globalTarget: Vector3.create(10, 0, 10) }
  // or { $case: 'targetEntity', targetEntity: entityId }
  maxDistance: 16,
  queryType: RaycastQueryType.RQT_HIT_FIRST,
  collisionMask: ColliderLayer.CL_POINTER | ColliderLayer.CL_PHYSICS, // the default differs per client
  continuous: false
})

engine.addSystem(() => {
  const result = RaycastResult.getOrNull(rayEntity)
  if (result && result.hits.length > 0) {
    const hit = result.hits[0]
    console.log('Hit entity:', hit.entityId, 'at', hit.position)
  }
})
```

### Raycast Options

```typescript
{
  direction: Vector3.Forward(), // helpers; the raw component takes the `$case` form above
  maxDistance: 16, // mobile casts at least 1000 m: also check hit.length
  queryType: RaycastQueryType.RQT_HIT_FIRST,  // closest hit; RQT_QUERY_ALL = all, unordered; RQT_NONE = skip
  originOffset: Vector3.create(0, 0.5, 0),     // offset from entity world origin (parent chain applied)
  collisionMask: ColliderLayer.CL_PHYSICS | ColliderLayer.CL_CUSTOM1,
  continuous: false // true = every frame, false = one-shot
}
```

### Camera Raycast

```typescript
raycastSystem.registerGlobalDirectionRaycast(
  {
    entity: engine.CameraEntity,
    opts: {
      direction: Vector3.rotate(Vector3.Forward(), Transform.get(engine.CameraEntity).rotation),
      maxDistance: 16,
      collisionMask: ColliderLayer.CL_POINTER | ColliderLayer.CL_PHYSICS // default is CL_PHYSICS only
    }
  },
  (result) => {
    if (result.hits.length > 0) console.log('Looking at:', result.hits[0].entityId)
  }
)
```

### Hit volumes on players (shooters)

A ray that hits another player's avatar on `CL_PLAYER` reports no `entityId`, so it cannot tell whom it hit. Give each enemy avatar invisible colliders of your own, on a custom layer, and cast against that layer:

- An `AvatarAttach` anchor per volume (`AAPT_HIP` for the body, `AAPT_HEAD` for the head), and the collider on a **child** of the anchor: the Explorer overwrites the anchor's own position and rotation (**player-avatar** → *Avatar Attachments*).
- The colliders on `ColliderLayer.CL_CUSTOM1` only. Without `CL_PHYSICS` they never block or lift anyone; the default (no layer passed) is `CL_POINTER | CL_PHYSICS`.
- The layer is the **4th** argument of `MeshCollider.setCylinder(entity, radiusBottom?, radiusTop?, colliderLayers?)` and the 2nd of `setBox`, `setSphere` and `setPlane`. `setCylinder(e, ColliderLayer.CL_CUSTOM1)` type-checks and builds a solid cylinder of radius 256 on the default layers.
- Cast with `collisionMask: CL_CUSTOM1 | CL_PHYSICS` so walls stop the shot, and `RQT_QUERY_ALL`, because the head box sits inside the top of the body volume and the ray reaches the body first. Sort `hits` by `length`; the nearest wall hit closer than a volume blocks it.
- Volumes only on enemies, created when a round starts and removed when it ends or the player leaves; keep a `Map<Entity, address>` to resolve a hit.

```typescript
import { AvatarAnchorPointType, AvatarAttach, ColliderLayer, engine, Entity, MeshCollider, Transform } from '@dcl/sdk/ecs'
import { Vector3 } from '@dcl/sdk/math'

export const HIT_LAYER = ColliderLayer.CL_CUSTOM1
export const hitOwner = new Map<Entity, { address: string; part: 'body' | 'head' }>()

export function addHitVolumes(address: string): Entity[] {
  const bodyAnchor = engine.addEntity()
  AvatarAttach.create(bodyAnchor, { avatarId: address, anchorPointId: AvatarAnchorPointType.AAPT_HIP })
  const body = engine.addEntity()
  Transform.create(body, { parent: bodyAnchor, scale: Vector3.create(1.2, 1.8, 1.2) }) // unit cylinder: 1 m tall, 1 m wide
  MeshCollider.setCylinder(body, 0.5, 0.5, HIT_LAYER) // layer 4th

  const headAnchor = engine.addEntity()
  AvatarAttach.create(headAnchor, { avatarId: address, anchorPointId: AvatarAnchorPointType.AAPT_HEAD })
  const head = engine.addEntity()
  Transform.create(head, { parent: headAnchor, position: Vector3.create(0, 0.1, 0), scale: Vector3.create(0.6, 0.6, 0.6) })
  MeshCollider.setBox(head, HIT_LAYER) // layer 2nd

  hitOwner.set(body, { address, part: 'body' })
  hitOwner.set(head, { address, part: 'head' })
  return [body, bodyAnchor, head, headAnchor] // remove all four (and the map entries) when the round ends
}
```

Sizes are a starting point: draw the volumes with a translucent `MeshRenderer` while tuning, and size them generously, since the shooter sees the target where it was a moment ago. For an `AvatarShape` NPC, parent the volumes to the NPC entity itself (offsets from its feet). The server re-checks each claimed hit: **authoritative-server** → *Hit and projectile claims (shooters)*.
