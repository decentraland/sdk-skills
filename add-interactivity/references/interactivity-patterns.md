# Interactivity Patterns & Code Examples

## Pointer Events

### Basic Click Handler (Helper System)
```typescript
import { engine, Transform, MeshRenderer, pointerEventsSystem, InputAction } from '@dcl/sdk/ecs'
import { Vector3 } from '@dcl/sdk/math'

const cube = engine.addEntity()
Transform.create(cube, { position: Vector3.create(8, 1, 8) })
MeshRenderer.setBox(cube)

pointerEventsSystem.onPointerDown(
  {
    entity: cube,
    opts: {
      button: InputAction.IA_POINTER,    // Left click
      hoverText: 'Click me!',
      maxDistance: 10
    }
  },
  (event) => {
    console.log('Cube clicked!', event.hit?.position)
  }
)
```

### Pointer Up (Release)
```typescript
pointerEventsSystem.onPointerDown(
  { entity: cube, opts: { button: InputAction.IA_POINTER, hoverText: 'Hold me' } },
  () => { console.log('Pressed!') }
)

pointerEventsSystem.onPointerUp(
  { entity: cube, opts: { button: InputAction.IA_POINTER } },
  () => { console.log('Released!') }
)
```

### Hover Enter and Leave
```typescript
pointerEventsSystem.onPointerHoverEnter(
  { entity: myEntity, opts: { button: InputAction.IA_POINTER } },
  () => { console.log('Cursor started hovering over entity') }
)

pointerEventsSystem.onPointerHoverLeave(
  { entity: myEntity, opts: { button: InputAction.IA_POINTER } },
  () => { console.log('Cursor stopped hovering over entity') }
)
```

### Removing Handlers
```typescript
pointerEventsSystem.removeOnPointerDown(cube)
pointerEventsSystem.removeOnPointerUp(cube)
pointerEventsSystem.removeOnPointerHoverEnter(cube)
pointerEventsSystem.removeOnPointerHoverLeave(cube)
```

### Colliders for Pointer Events

Pointer events only work on entities with a collider using the `ColliderLayer.CL_POINTER` layer:

```typescript
import { MeshCollider } from '@dcl/sdk/ecs'
MeshCollider.setBox(entity) // Invisible box collider
```

For GLTF models:
```typescript
GltfContainer.create(entity, {
  src: 'assets/Models/button.glb',
  visibleMeshesCollisionMask: ColliderLayer.CL_POINTER
})
```

---

## Proximity Events

### Proximity Button Presses
```typescript
pointerEventsSystem.onProximityDown(
  {
    entity: myEntity,
    opts: {
      button: InputAction.IA_PRIMARY,
      hoverText: 'Press E',
      maxDistance: 3,
      maxPlayerDistance: 3, // the mobile app reads only this one
    },
  },
  () => { console.log('Player pressed button near entity') }
)

pointerEventsSystem.onProximityUp(
  {
    entity: myEntity,
    opts: {
      button: InputAction.IA_PRIMARY,
      hoverText: 'Release E',
      maxDistance: 3,
      maxPlayerDistance: 3, // the mobile app reads only this one
    },
  },
  () => { console.log('Player released button near entity') }
)
```

### Proximity Enter and Leave

Desktop only: the mobile app never fires these. Use a `TriggerArea` for anything a mobile player needs.

```typescript
pointerEventsSystem.onProximityEnter(
  {
    entity: myEntity,
    opts: { button: InputAction.IA_POINTER, hoverText: 'Nearby', maxDistance: 3 },
  },
  () => { console.log('Player entered proximity') }
)

pointerEventsSystem.onProximityLeave(
  {
    entity: myEntity,
    opts: { button: InputAction.IA_POINTER, hoverText: 'Nearby', maxDistance: 3 },
  },
  () => { console.log('Player left proximity') }
)
```

### Priority
```typescript
pointerEventsSystem.onProximityDown(
  {
    entity: doorEntity,
    opts: { button: InputAction.IA_PRIMARY, hoverText: 'Open door', maxDistance: 3, maxPlayerDistance: 3, priority: 2 },
  },
  () => { console.log('Door activated') }
)

pointerEventsSystem.onProximityDown(
  {
    entity: floorEntity,
    opts: { button: InputAction.IA_PRIMARY, hoverText: 'Step here', maxDistance: 3, maxPlayerDistance: 3, priority: 1 },
  },
  () => { console.log('Floor activated') }
)
```

### Remove Proximity Callbacks
```typescript
pointerEventsSystem.removeOnProximityDown(myEntity)
pointerEventsSystem.removeOnProximityUp(myEntity)
pointerEventsSystem.removeOnProximityEnter(myEntity)
pointerEventsSystem.removeOnProximityLeave(myEntity)
```

### Proximity Door Example
```typescript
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
    opts: { button: InputAction.IA_PRIMARY, hoverText: 'Open / Close', maxDistance: 3, maxPlayerDistance: 3, priority: 1 },
  },
  () => {
    if (isDoorOpen) {
      Tween.setRotate(doorPivot, openRot, closedRot, 700)
      isDoorOpen = false
    } else {
      Tween.setRotate(doorPivot, closedRot, openRot, 700)
      isDoorOpen = true
    }
  }
)
```

### System-Based Proximity Events

For more control, use the system-based approach with `InteractionType.PROXIMITY`:

> **Warning:** `interactionType` is a field of the pointer event entry — a sibling of `eventType` and `eventInfo`, NOT a field inside `eventInfo`. Placing it inside `eventInfo` is silently ignored and the event defaults to `InteractionType.CURSOR`.
>
> For range, set `maxDistance` inside `eventInfo`: it is **avatar distance** on both paths (default `10` for the cursor; for proximity, 3 m on desktop, default and ceiling). `maxPlayerDistance` is a `[DEPRECATED]` alias of it (larger of the two wins if both are set). On the proximity path also set `maxPlayerDistance` to the same value: the mobile app reads only that one there and treats it as 0 when unset. `maxCameraDistance` measures from the active camera and is **ignored entirely on the proximity path**. See `add-interactivity/SKILL.md` > "Distance rules".

```typescript
import { PointerEvents, InteractionType, inputSystem, PointerEventType } from '@dcl/sdk/ecs'

PointerEvents.create(myEntity, {
  pointerEvents: [
    {
      eventType: PointerEventType.PET_DOWN,
      interactionType: InteractionType.PROXIMITY,
      eventInfo: {
        button: InputAction.IA_PRIMARY,
        hoverText: 'Press E',
        maxDistance: 3,
        maxPlayerDistance: 3, // the mobile app reads only this one
      },
    },
  ],
})

engine.addSystem(() => {
  if (inputSystem.isTriggered(InputAction.IA_PRIMARY, PointerEventType.PET_DOWN, myEntity)) {
    console.log('Proximity button pressed!')
  }
})
```

Combining pointer and proximity on the same entity:

```typescript
PointerEvents.create(myEntity, {
  pointerEvents: [
    {
      eventType: PointerEventType.PET_DOWN,
      // interactionType omitted → defaults to InteractionType.CURSOR (cursor aim)
      eventInfo: { button: InputAction.IA_PRIMARY, hoverText: 'Aim & Press E' },
    },
    {
      eventType: PointerEventType.PET_DOWN,
      interactionType: InteractionType.PROXIMITY,
      eventInfo: { button: InputAction.IA_SECONDARY, hoverText: 'Press F nearby', maxDistance: 3, maxPlayerDistance: 3 },
    },
  ],
})
```

---

## Trigger Areas

### Basic Setup
```typescript
import { engine, Transform, TriggerArea } from '@dcl/sdk/ecs'
import { triggerAreaEventsSystem } from '@dcl/sdk/ecs'
import { Vector3 } from '@dcl/sdk/math'

const area = engine.addEntity()
TriggerArea.setBox(area) // or TriggerArea.setSphere(area)
Transform.create(area, {
  position: Vector3.create(8, 0, 8),
  scale: Vector3.create(4, 4, 4)
})

triggerAreaEventsSystem.onTriggerEnter(area, (event) => {
  console.log('Entity entered trigger:', event.trigger?.entity)
})

triggerAreaEventsSystem.onTriggerExit(area, () => {
  console.log('Entity exited trigger')
})

triggerAreaEventsSystem.onTriggerStay(area, () => {
  // Called every frame while an entity is inside
})
```

### ColliderLayer Filtering
```typescript
import { ColliderLayer, MeshCollider } from '@dcl/sdk/ecs'

// Area that only reacts to custom layers
TriggerArea.setBox(area, ColliderLayer.CL_CUSTOM1 | ColliderLayer.CL_CUSTOM2)

// Mark a moving entity to activate the area
const mover = engine.addEntity()
Transform.create(mover, { position: Vector3.create(8, 0, 8) })
MeshCollider.setBox(mover, ColliderLayer.CL_CUSTOM1)
```

### Collectible Pickup (spinning coin, delayed removal)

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

---

## Raycasting

### Callback-Based Raycasting (Recommended)
```typescript
import { raycastSystem, RaycastQueryType, ColliderLayer } from '@dcl/sdk/ecs'

// Local direction raycast
raycastSystem.registerLocalDirectionRaycast(
  { entity: myEntity, opts: { queryType: RaycastQueryType.RQT_HIT_FIRST, direction: Vector3.Forward(), maxDistance: 16, collisionMask: ColliderLayer.CL_POINTER } },
  (result) => {
    if (result.hits.length > 0) {
      console.log('Hit:', result.hits[0].entityId)
    }
  }
)

// Global direction raycast
raycastSystem.registerGlobalDirectionRaycast(
  { entity: myEntity, opts: { queryType: RaycastQueryType.RQT_HIT_FIRST, direction: Vector3.Down(), maxDistance: 20 } },
  (result) => { /* handle hits */ }
)

// Target position raycast — the helper option is `target` (`GlobalTargetRaycastSystemOptions`);
// `globalTarget` exists only as the `$case` of the raw `Raycast.direction` union (see input-reference.md)
raycastSystem.registerGlobalTargetRaycast(
  { entity: myEntity, opts: { target: Vector3.create(8, 0, 8), maxDistance: 20 } },
  (result) => { /* handle result */ }
)

// Target entity raycast
raycastSystem.registerTargetEntityRaycast(
  { entity: sourceEntity, opts: { targetEntity: targetEntity, maxDistance: 15 } },
  (result) => { /* handle result */ }
)

// Remove raycast from entity
raycastSystem.removeRaycasterEntity(myEntity)
```

### Component-Based Raycasting
```typescript
import { ColliderLayer, engine, Raycast, RaycastResult, RaycastQueryType } from '@dcl/sdk/ecs'
import { Vector3 } from '@dcl/sdk/math'

const rayEntity = engine.addEntity()
Raycast.create(rayEntity, {
  direction: { $case: 'localDirection', localDirection: Vector3.Forward() },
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

A ray that hits another player's avatar on `CL_PLAYER` reports no `entityId` (unity-explorer `ExecuteRaycastSystem.DoesHitColliderQualify`: "No CRDT entity ID to report for a remote avatar"), so it cannot tell whom it hit. Give each enemy avatar invisible colliders of your own, on a custom layer, and cast against that layer:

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

Sizes are a starting point: draw the volumes with a translucent `MeshRenderer` while tuning, and size them generously, since the shooter sees the target where it was a moment ago. For an `AvatarShape` NPC, parent the volumes to the NPC entity itself (offsets from its feet). The server re-checks each claimed hit: **authoritative-server** → `references/server-patterns.md` → *Hit and projectile claims (shooters)*.

---

## Global Input Handling

Key presses read from a system, and why an entity-less `isTriggered` also fires on entity clicks: **advanced-input** → *Input Polling with inputSystem*.

---

## Cursor State

Pointer lock and the cursor's position and world ray: **advanced-input** → *Pointer Lock State* and *Cursor Position and World Ray*.

---

## Toggle Pattern (Click to Switch States)
```typescript
let doorOpen = false

pointerEventsSystem.onPointerDown(
  { entity: door, opts: { button: InputAction.IA_POINTER, hoverText: 'Toggle door' } },
  () => {
    doorOpen = !doorOpen
    const mutableTransform = Transform.getMutable(door)
    mutableTransform.rotation = doorOpen
      ? Quaternion.fromEulerDegrees(0, 90, 0)
      : Quaternion.fromEulerDegrees(0, 0, 0)
  }
)
```
