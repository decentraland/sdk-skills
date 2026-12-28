# SDK6 → SDK7 API Mapping

Every common SDK6 API and its SDK7 equivalent. Search it by symbol.

## Imports

SDK6 symbols (`Entity`, `Transform`, `Vector3`, `engine`, `log`, `Color3`, etc.) were globals from `decentraland-ecs`. In SDK7, **every symbol must be explicitly imported**.

```typescript
// SDK7 — typical migration import block
import {
  engine,
  Entity,
  Transform,
  GltfContainer,
  MeshRenderer,
  MeshCollider,
  Material,
  TextShape,
  Animator,
  AudioSource,
  Billboard,
  VisibilityComponent,
  pointerEventsSystem,
  inputSystem,
  InputAction,
  PointerEventType,
  Schemas
} from '@dcl/sdk/ecs'
import { Vector3, Quaternion, Color3, Color4, Scalar } from '@dcl/sdk/math'
```

Asset paths in this file use the new `assets/` folders: `SKILL.md` → step 3.

## Entities

| SDK6 | SDK7 |
|------|------|
| `const e = new Entity()` | `const e = engine.addEntity()` |
| `engine.addEntity(e)` | (already returned from `engine.addEntity()`) |
| `engine.removeEntity(e)` | `engine.removeEntity(e)` (unchanged) |
| `e.alive` | No equivalent — track liveness with `Component.has(entity)` or a custom flag |
| `e.uuid` | Entity itself is an integer ID — use it directly |
| `e.setParent(parent)` | `Transform.getMutable(e).parent = parent` (or pass `parent` in `Transform.create`) |
| `Entity` (type) | `Entity` (type, but now an integer, not a class) |
| `IEntity` (type) | `Entity` |

## Components — general access

| SDK6 | SDK7 |
|------|------|
| `e.addComponent(new C(...))` | `C.create(e, {...})` |
| `e.addComponentOrReplace(new C(...))` | `C.createOrReplace(e, {...})` |
| `e.getComponent(C)` (for reading) | `C.get(e)` — returns READ-ONLY reference |
| `e.getComponent(C)` (for writing) | `C.getMutable(e)` — returns mutable reference |
| `e.getComponentOrCreate(C)` | `C.getOrCreateMutable(e)` |
| `e.getComponentOrNull(C)` | `C.getOrNull(e)` |
| `e.hasComponent(C)` | `C.has(e)` |
| `e.removeComponent(C)` | `C.deleteFrom(e)` |

## Defining custom components

`@Component('name') class X { ... }` → `engine.defineComponent('name', schema, defaults)`. Constructor and methods such as `reset()` become free functions that take the entity. Before/after: `{baseDir}/references/migration-example.md` → Components.

**Schemas available** (from `@dcl/sdk/ecs`):
- Primitives: `Schemas.Boolean`, `.String`, `.Number`, `.Int`, `.Float`, `.Int64`, `.Byte`
- Math: `Schemas.Vector3`, `.Quaternion`, `.Color3`, `.Color4`
- Containers: `Schemas.Array(s)`, `.Map({...})`, `.Optional(s)`, `.OneOf({...})`
- Enums: `Schemas.EnumString(enumObj, defaultValue)` / `Schemas.EnumNumber(enumObj, defaultValue)` — the default (second arg) is required. There is no bare `Schemas.Enum`.

There is no `Schemas.Vector2`: flatten Vector2 fields into two `Schemas.Number` fields (e.g. `posX`, `posY`), or use `Schemas.Map({ x: Schemas.Number, y: Schemas.Number })`.

## Systems

| SDK6 | SDK7 |
|------|------|
| `class MoveGems implements ISystem { update(dt) {...} }` | `function moveGemsSystem(dt: number) { ... }` |
| `engine.addSystem(new MoveGems())` | `engine.addSystem(moveGemsSystem)` |
| `engine.removeSystem(systemInstance)` | `engine.removeSystem(systemFunctionRef)` |
| `engine.getComponentGroup(A, B)` + `.entities` | `engine.getEntitiesWith(A, B)` returning iterable of `[entity, a, b]` |

## Transforms & math

| SDK6 | SDK7 |
|------|------|
| `new Transform({ position, rotation, scale })` | `Transform.create(e, { position, rotation, scale, parent? })` |
| `transform.position = new Vector3(x, y, z)` | `Transform.getMutable(e).position = Vector3.create(x, y, z)` |
| `transform.scale.setAll(0.5)` | `Transform.getMutable(e).scale = Vector3.create(0.5, 0.5, 0.5)` |
| `new Vector3(x, y, z)` | `Vector3.create(x, y, z)` |
| `Vector3.Zero()` / `.One()` / `.Up()` / `.Forward()` | Same names — `Vector3.Zero()`, `.One()`, `.Up()`, `.Forward()` (still PascalCase factories) |
| `Vector3.Lerp(a, b, t)` | `Vector3.lerp(a, b, t)` (lowercase `l`) |
| `Vector3.GetAngleBetweenVectors(a, b, up)` | `Vector3.getAngleBetweenVectors(a, b, normal)` (lowercase `g`) |
| `Quaternion.Euler(x, y, z)` | `Quaternion.fromEulerDegrees(x, y, z)` |
| `Quaternion.Identity` | `Quaternion.Identity()` |
| `Scalar.Lerp(a, b, t)` | `Scalar.lerp(a, b, t)` |
| `Color3.Blue()` / `.Red()` / `.Green()` / `.White()` / `.Black()` | `Color4.Blue()` / `.Red()` / etc. (most component fields use Color4) — `Color3.X()` still exists in `@dcl/sdk/math` for the few that need it |
| `RAD2DEG` constant | `RAD2DEG` (and `DEG2RAD`) from `@dcl/sdk/math` |

**Omit optional Transform fields instead of passing `undefined`.** `Transform.create` spreads the value after its defaults, so an explicit `rotation: undefined` / `scale: undefined` overrides the identity rotation / unit scale and is stored as `undefined`; serialization then throws `Cannot read properties of undefined (reading 'x')`. From a partial object, build only the fields you have:

```typescript
const out: Partial<TransformType> = { position }
if (rotation) out.rotation = rotation
if (scale) out.scale = scale
if (parent !== undefined) out.parent = parent
Transform.create(entity, out)
```

## Primitive shapes

| SDK6 | SDK7 |
|------|------|
| `new BoxShape()` | `MeshRenderer.setBox(e)` + (if collisions wanted) `MeshCollider.setBox(e)` |
| `new SphereShape()` | `MeshRenderer.setSphere(e)` + `MeshCollider.setSphere(e)` |
| `new PlaneShape()` | `MeshRenderer.setPlane(e)` + `MeshCollider.setPlane(e)` |
| `new CylinderShape()` | `MeshRenderer.setCylinder(e)` + `MeshCollider.setCylinder(e)` |
| `new ConeShape()` | `MeshRenderer.setCylinder(e, 1, 0)`: the arguments are `(entity, radiusBottom, radiusTop)`, so this is a cone with its point at the top |
| `shape.withCollisions = true` (default) | Add a `MeshCollider.setX(e)` separately. Use `ColliderLayer.CL_POINTER` mask for clicks, `CL_PHYSICS` for player blocking |
| `shape.visible = false` | `VisibilityComponent.create(e, { visible: false })` |

## GLTF models

| SDK6 | SDK7 |
|------|------|
| `new GLTFShape('models/x.glb')` | `GltfContainer.create(e, { src: 'assets/Models/x.glb' })` (path after the step-3 folder move) |
| `shape.withCollisions = true` | `visibleMeshesCollisionMask: 3` (clickable + physics) — see **add-3d-models** for the full mask table |
| `shape.isPointerBlocker = true` | `visibleMeshesCollisionMask: 1` (CL_POINTER only) |
| `shape.visible = false` | `VisibilityComponent.create(e, { visible: false })` |
| `entity.addComponentOrReplace(new GLTFShape('models/new.glb'))` | `GltfContainer.createOrReplace(e, { src: 'assets/Models/new.glb' })` — but re-verify Transform per the **swap rule** in **add-3d-models** |

## Materials & textures

| SDK6 | SDK7 |
|------|------|
| `new Material()`, set `albedoColor` / `metallic` / `roughness`, `e.addComponent(mat)` | `Material.setPbrMaterial(e, { albedoColor: Color4.Blue(), metallic: 0, roughness: 1 })` (no separate object) |
| `new BasicMaterial()` + `basic.texture = new Texture(url)` | `Material.setBasicMaterial(e, { texture: Material.Texture.Common({ src: url }) })` |
| `new Texture(url)` | `Material.Texture.Common({ src: url })` or `Material.Texture.Avatar({...})` or `Material.Texture.Video({...})` |
| `Color3.Blue()` etc. | Generally `Color4.Blue()` for PBR fields |

## Text

| SDK6 | SDK7 |
|------|------|
| `new TextShape('hello')` | `TextShape.create(e, { text: 'hello' })` |
| `ts.fontSize = 1` | Field on the create payload: `TextShape.create(e, { fontSize: 1, ... })` |
| `ts.color = Color3.White()` | `textColor: Color4.White()` (note rename: `color` → `textColor`) |
| `ts.shadowColor = Color3.Gray()` / `ts.shadowOffsetX/Y` | Same fields exist on SDK7 `TextShape`: `shadowColor` (`Color3`), `shadowBlur`, `shadowOffsetX`, `shadowOffsetY`. (`outlineWidth` / `outlineColor` are often preferred for legibility.) |
| `ts.font` (string name) | `font: Font.F_SANS_SERIF` (enum). Only `F_SANS_SERIF` / `F_SERIF` / `F_MONOSPACE` exist. For an SDK6 custom font, ship its `.ttf` in the scene and set `fontSrc` (`@dcl/sdk` 7.31.0+), keeping the closest `Font` as the fallback. See **fonts**. |

## Animations (model clips)

```typescript
// SDK6
const animator = new Animator()
entity.addComponent(animator)
const openClip = new AnimationState('Open')
openClip.looping = false
animator.addClip(openClip)
openClip.play()
openClip.stop()

// SDK7
Animator.create(entity, {
  states: [
    { clip: 'Open',  playing: false, loop: false },
    { clip: 'Close', playing: false, loop: false }
  ]
})
Animator.playSingleAnimation(entity, 'Open')
Animator.stopAllAnimations(entity)
// To stop one clip only: flip that state's `playing` through Animator.getMutable(entity)
```

**Clip registration and autoplay differ from SDK6.** SDK6's `getClip(name)` created a clip on first use; SDK7's `playSingleAnimation` silently ignores a clip missing from `states[]`, so walk every `playAnimation` / `getClip` call in the SDK6 source and list each clip per entity. A model with clips and no `Animator` autoplays a clip on its own, where SDK6 stayed in bind pose. Rules, the lazy-registering wrapper and the SDK6-port clip-switch helper: **animations-tweens** → Which clip plays.

## Pointer events / clicks

| SDK6 | SDK7 |
|------|------|
| `new OnPointerDown(handler, opts)` on entity | `pointerEventsSystem.onPointerDown({ entity, opts: { button: InputAction.IA_POINTER, hoverText: 'Open' } }, handler)` |
| `new OnPointerUp(...)` | `pointerEventsSystem.onPointerUp({entity, opts}, handler)` |
| `new OnPointerHoverEnter(...)` | `pointerEventsSystem.onPointerHoverEnter({entity, opts}, handler)` |
| `new OnPointerHoverExit(...)` | `pointerEventsSystem.onPointerHoverLeave({entity, opts}, handler)` |
| Remove handler (was: drop the component) | `pointerEventsSystem.removeOnPointerDown(entity)` etc. |
| `ActionButton.POINTER` | `InputAction.IA_POINTER` |
| `ActionButton.PRIMARY` (E) | `InputAction.IA_PRIMARY` |
| `ActionButton.SECONDARY` (F) | `InputAction.IA_SECONDARY` |
| `ActionButton.ACTION_3..6` (1-4 keys) | `InputAction.IA_ACTION_3 .. IA_ACTION_6` |
| `ActionButton.JUMP` | `InputAction.IA_JUMP` |
| `ActionButton.WALK` | `InputAction.IA_WALK` |
| `ActionButton.FORWARD/BACKWARD/LEFT/RIGHT` | `InputAction.IA_FORWARD/BACKWARD/LEFT/RIGHT` |

**Critical**: SDK7 pointer events require the entity to have a `CL_POINTER` collider. For primitives add `MeshCollider.setBox(e)`. For GLTFs set `visibleMeshesCollisionMask: 1` (or `3` for clicks + physics). See **add-interactivity**.

## Global input (key down/up anywhere)

| SDK6 | SDK7 |
|------|------|
| `Input.instance.subscribe('BUTTON_DOWN', btn, false, cb)` | `inputSystem.isTriggered(action, PointerEventType.PET_DOWN)` inside a system |
| `Input.instance.subscribe('BUTTON_UP', btn, false, cb)` | `inputSystem.isTriggered(action, PointerEventType.PET_UP)` inside a system |
| `Input.instance.isButtonPressed(btn)` | `inputSystem.isPressed(action)` |
| Event `e.hit` / `e.origin` / `e.direction` | `inputSystem.getInputCommand(action, eventType)` returns the full event, or use `pointerEventsSystem.onPointerDown` with a per-entity handler whose callback receives `{ hit }` |

Call these inside a system. Full polling API: **advanced-input**.

## Click interception across entities (key/tool acting on a target)

SDK6 keys, magnets or inventory tools used `Input.instance.subscribe('BUTTON_DOWN', ActionButton.POINTER, true, …)` to **intercept clicks globally** and act when the hit entity was their target (a key clicked on its chest). SDK7 has no global pointer subscriber that returns a hit result: `pointerEventsSystem.onPointerDown` is per-entity only. Instead, the item registers itself under its **target entity name**, and the target consults that registry inside its own handler:

```typescript
// key registry (shared between key.ts and target items like chest.ts)
type Entry = { isEquipped: () => boolean; use: () => void }
const keysByTarget = new Map<string, Entry>()

export function registerKey(target: string, e: Entry) { keysByTarget.set(target, e) }
export function tryUseKeyOn(target: string): boolean {
  const e = keysByTarget.get(target)
  if (e && e.isEquipped()) { e.use(); return true }
  return false
}

// in key.ts on spawn:
registerKey('chestPirates', { isEquipped: () => equipped, use: () => { unequip(); dispatch(onUse) } })

// in chest.ts pointer handler:
pointerEventsSystem.onPointerDown({ entity: door, opts: {...} }, () => {
  if (!tryUseKeyOn('chestPirates')) dispatch(onClick) // "you need a key"
})
```

Two items can't both call `onPointerDown` on the target: the last call silently overwrites the previous handler.

## Trigger areas (player-entry regions)

SDK6 had no native trigger area; the community `@dcl/ecs-scene-utils` library ("the Utils library") polled the local player's position every frame. SDK7 has a **native** `TriggerArea` component: replace the polling entirely with it.

```typescript
import { engine, Transform, TriggerArea, triggerAreaEventsSystem } from '@dcl/sdk/ecs'
import { Vector3 } from '@dcl/sdk/math'

const area = engine.addEntity()
Transform.create(area, {
  position: Vector3.create(8, 0, 8),
  scale: Vector3.create(4, 4, 4)        // box dimensions come from Transform.scale
})
TriggerArea.setBox(area)                 // or TriggerArea.setSphere(area)

triggerAreaEventsSystem.onTriggerEnter(area, (result) => {
  if (result.trigger?.entity !== engine.PlayerEntity) return   // local-player guard, see below
  /* local player entered */
})
triggerAreaEventsSystem.onTriggerExit(area, (result) => {
  if (result.trigger?.entity !== engine.PlayerEntity) return
  /* local player exited */
})
```

| SDK6 (Utils library) | SDK7 (native) |
|---|---|
| `new utils.TriggerBoxShape(size, offset)` | `TriggerArea.setBox(entity)` — size driven by `Transform.scale`; offset by `Transform.position` |
| `new utils.TriggerSphereShape(radius, offset)` | `TriggerArea.setSphere(entity)` — `Transform.scale` is the **diameter**, so set it to `2 × radius` |
| `new utils.TriggerComponent(shape, { onCameraEnter, onCameraExit })` | `triggerAreaEventsSystem.onTriggerEnter(entity, cb)` + `.onTriggerExit(entity, cb)` |
| (no continuous "while inside" callback — had to add a per-frame system) | `triggerAreaEventsSystem.onTriggerStay(entity, cb)` — fires every frame an entity is inside |
| Custom per-frame system polling `Camera.instance.position` against the region | Delete it |

**Keep "local player only".** The Utils trigger fired only for the current local player. `TriggerArea` defaults to the `CL_PLAYER` layer, which fires for ANY player, local OR remote, so keep the guard in the handler. **The field naming is counterintuitive**: use `result.trigger?.entity` (nested: the entity that entered), NOT `result.triggeredEntity` (top-level: the trigger area's own entity, which never equals `engine.PlayerEntity`).

**Other gotchas:**

- The second argument of `TriggerArea.setBox(entity, layerMask)` is a `ColliderLayer` bitmask, NOT a size. Leave it off to keep the default `CL_PLAYER`.
- Register handlers once at scene setup; inside a system they re-register every frame.

See **add-interactivity** for the full TriggerArea reference and **player-physics** for examples of the `engine.PlayerEntity` guard in trigger callbacks.

## Camera & Player

| SDK6 | SDK7 |
|------|------|
| `Camera.instance.position` | `Transform.get(engine.CameraEntity).position` |
| `Camera.instance.rotation` | `Transform.get(engine.CameraEntity).rotation` |
| `Camera.instance.cameraMode` | `CameraMode.get(engine.CameraEntity).mode` |
| `Camera.instance.feetPosition` (player feet) | `Transform.get(engine.PlayerEntity).position` |
| `Camera.instance.worldPosition` | Read on `engine.CameraEntity` Transform — already world-space if no parent |

### Attaching items to the player

Map by **what kind of item** it is, not to a bone anchor:

| SDK6 | SDK7 (porting target) |
|------|----------------------|
| `entity.setParent(Attachable.FIRST_PERSON_CAMERA)` | `Transform.getMutable(e).parent = engine.CameraEntity` (or `parent` in `Transform.create`) + local `position` offset. Tracks camera yaw **and pitch**: the default for guns, reticles, flashlights |
| `entity.setParent(Attachable.AVATAR)` | `Transform.getMutable(e).parent = engine.PlayerEntity` + local `position` offset. Yaw only, no pitch: for body-fixed items that stay level |
| (no SDK6 equivalent) | `AvatarAttach` on a bone anchor: cosmetics only (hats, backpacks). The bone animates, so a held gun on `AAPT_RIGHT_HAND` jitters and cannot aim |

Decision table, with a starting offset for a gun: **player-avatar** → Held items vs cosmetic items. Camera-mode forcing when equipping a weapon: **camera-control**.

## Billboards

SDK6's renderer pointed a billboarded model's +Z at the camera; SDK7 points −Z at it, so a model that faced the camera under `new Billboard(false, true, false)` shows its **back** under `Billboard.create(e, { billboardMode: BillboardMode.BM_Y })`. Text billboards already used −Z under SDK6 and keep their facing. `Billboard` has no flip flag, so fix it in the Transform: **rotate the displayed model 180° on Y** (`Quaternion.fromEulerDegrees(0, 180, 0)`). With a `Billboard`'d parent and a child model, rotate the **child**: the billboarded entity's own rotation is owned by the component. Apply this to every ported billboarded model. Component reference: **advanced-rendering** (Billboard).

## Audio

| SDK6 | SDK7 |
|------|------|
| `new AudioClip(url)` + `new AudioSource(clip)` | `AudioSource.create(e, { audioClipUrl: url, playing: false, loop: false, volume: 1 })` |
| `source.playOnce()` | Set `playing: true` then back to `false` after the clip ends, OR toggle `playing` to retrigger |
| `source.playing = true/false` | `AudioSource.getMutable(e).playing = true/false` |
| `source.volume` | Field on `AudioSource` |
| `source.loop` | Field on `AudioSource` |
| Streaming via `AudioStream` (URL) | `AudioStream.create(e, { url, playing, volume })` |

See **audio-video**.

## Timers / delays

SDK6 scenes used the community Utils library (`decentraland-ecs-utils`, `@dcl/ecs-scene-utils`, later `@dcl-sdk/utils`). In SDK7 use the engine-bound `timers` object from `@dcl/sdk/ecs`:

| SDK6 (community Utils library) | SDK7 (`timers` from `@dcl/sdk/ecs`) |
|---|---|
| `entity.addComponent(new utils.Delay(ms, cb))` | `timers.setTimeout(cb, ms)`; `timers.clearTimeout(id)` cancels |
| `entity.addComponent(new utils.ExpireIn(ms))` (removes entity) | `timers.setTimeout(() => engine.removeEntity(entity), ms)` |
| `entity.addComponent(new utils.Interval(ms, cb))` | `timers.setInterval(cb, ms)`; `timers.clearInterval(id)` cancels |
| "Timer entity" created just to host a `Delay` component | Delete the entity |
| Custom per-frame `timerSystem` that accumulates `dt` to fire delayed callbacks | Delete the system |

**The argument order flips**: SDK6 `Delay(ms, cb)` puts the duration first; `timers.setTimeout(cb, ms)` puts the callback first. Call `timers` directly at each site; a wrapper that preserves the SDK6 order is a known footgun.

Never use the global `setTimeout` / `setInterval`: they differ between clients. Full reference: **scene-runtime** → *Timers*.

## UI

SDK6 UI (`UICanvas`, `UIImage`, `UIText`, `UIClickable`…) was component instances on a canvas entity. **SDK7 UI is React-ECS (JSX)**, so a port almost always needs a from-scratch rewrite. See **build-ui**.

```typescript
import ReactEcs from '@dcl/sdk/react-ecs'
import { ReactEcsRenderer, UiEntity, Label } from '@dcl/sdk/react-ecs'

const Hud = () => (
  <UiEntity uiTransform={{ width: 200, height: 50 }}>
    <Label value="Hello" fontSize={18} />
  </UiEntity>
)

// Always pass a virtual canvas size — see "UI sizing" below
ReactEcsRenderer.setUiRenderer(Hud, { virtualWidth: 1920, virtualHeight: 1080 })
```

### UI sizing — virtual canvas (critical for ports)

| SDK6 | SDK7 |
|------|------|
| UI sizes/positions are raw pixels against a **fixed** screen size (e.g. `width = 200`, `positionX = -350`) | Pixel values are scaled against a virtual canvas. On 7.26.0+, if you don't choose one a per-platform default applies (`1920x1080`, or `1600x720` on mobile) — very likely **not** the grid the SDK6 UI was authored against. Below 7.26.0, not choosing one means no scaling at all |
| No virtual canvas concept | `ReactEcsRenderer.setUiRenderer(ui, { virtualWidth, virtualHeight })` defines a virtual coordinate space; the engine scales it to the real screen |

Pass the virtual canvas explicitly during a port: the default is a guess about your reference resolution, and if the SDK6 UI targeted something else, every ported coordinate lands in the wrong place by that ratio.

Picking the right size:

- Open the SDK6 source (the legacy ECS reference is https://github.com/decentraland/ecs) and read the `UICanvas`/`UIImage`/`UIText` setup to see what pixel grid the original UI was authored against.
- Pass those numbers as `virtualWidth` / `virtualHeight`. `1920x1080` is a reasonable default when the source doesn't say.
- Only one `setUiRenderer` call per scene.
- On SDK 7.26.0+, two behaviors can silently change the grid your coordinates land on: a **16:9 size is overridden to `1600x720` on mobile**, and a size with any value `<= 0` **disables** scaling entirely (raw canvas pixels). Neither is usually what a port wants.

Below 7.26.0 both dimensions are required and there is no `screenInset` option, so check `@dcl/sdk` in `package.json` before emitting it. From 7.26.0 `screenInset?: 'device' | 'interactable' | 'none'` selects which screen area the UI sits in; its `'device'` default keeps UI clear of a phone's notch and status bar (a no-op on desktop), so ports can leave it alone. Details: **build-ui**.

## Logging

| SDK6 | SDK7 |
|------|------|
| `log('hello', x)` | `console.log('hello', x)` |
| `log(obj)` | `console.log(obj)` — note that complex objects may serialize differently |

## Missing or renamed concepts

- **`Vector2`** as a math type: not exported from `@dcl/sdk/math`. Use plain `{ x: number; y: number }` objects or flatten into two scalars in component schemas.
- **`Entity.children`** / `Entity.parent` traversal: not directly available. To find children, iterate `engine.getEntitiesWith(Transform)` and check `transform.parent === myEntity`.
- **`engine.entities`** array: not exposed. Use `engine.getEntitiesWith(Component)` queries instead.
- **`NFTShape`** → `NftShape` (lowercase 't'). See **nft-blockchain**.
