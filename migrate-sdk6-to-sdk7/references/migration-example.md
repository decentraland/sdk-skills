# Migration Example: 2048 Game (SDK6 → SDK7)

Before/after snippets from porting a real SDK6 game, for the patterns a symbol table can't show. Symbol conversions: `{baseDir}/references/api-mapping.md`.

File layout: SDK6 kept data classes and systems together per feature (`src/modules/board.ts`, `gems.ts`, `openchest.ts`, `swiping.ts`) with `src/game.ts` as the entry point. The port has `src/index.ts` (`main()`), `src/components.ts` (schemas), `src/systems.ts` (system functions) and `src/game.ts` (entity setup).

## Components

### Plain data class → defineComponent

**SDK6 (`board.ts`)**:
```typescript
export class BoardData {
  won: boolean
  lost: boolean
  size: number = 4
  fourProbability: number = 0.1
  deltaX: number[] = [-1, 0, 1, 0]
  deltaY: number[] = [0, -1, 0, 1]
  tutorialDone: boolean = false
}
// usage:
const board = new BoardData()
board.tutorialDone = true
```

**SDK7 (`components.ts`)**:
```typescript
export const BoardData = engine.defineComponent('boardData', {
  won: Schemas.Boolean,
  lost: Schemas.Boolean,
  size: Schemas.Number,
  fourProbability: Schemas.Number,
  deltaX: Schemas.Array(Schemas.Number),
  deltaY: Schemas.Array(Schemas.Number),
  tutorialDone: Schemas.Boolean
}, {
  won: false,
  lost: false,
  size: 4,
  fourProbability: 0.1,
  deltaX: [-1, 0, 1, 0],
  deltaY: [0, -1, 0, 1],
  tutorialDone: false
})
// usage:
let board: Entity  // singleton entity that carries BoardData
board = engine.addEntity()
BoardData.create(board)
const bd = BoardData.getMutable(board)
bd.tutorialDone = true
```

**Pattern**: a module-scope singleton in SDK6 (`BoardData` had no `@Component`) becomes one "singleton entity" carrying the component, so systems can find it.

### @Component class with methods → defineComponent + free functions

**SDK6 (`gems.ts`)**:
```typescript
@Component('gemData')
export class GemData {
  val: number
  pos: Vector2
  nextPos: Vector2
  oldPos: Vector2
  lerp: number
  sizeLerp: number
  willDie: boolean
  willUpgrade: boolean
  constructor(val?: number, x?: number, y?: number) {
    this.val = val
    this.pos = new Vector2(x, y)
    // ...
  }
  reset(val: number, x: number, y: number) {
    this.val = val
    this.pos = new Vector2(x, y)
    // ...
  }
}
```

**SDK7 (`components.ts`)** — flatten `Vector2` to scalar pairs:
```typescript
export const GemData = engine.defineComponent('gemData', {
  val: Schemas.Number,
  posX: Schemas.Number,
  posY: Schemas.Number,
  nextPosX: Schemas.Number,
  nextPosY: Schemas.Number,
  oldPosX: Schemas.Number,
  oldPosY: Schemas.Number,
  lerp: Schemas.Number,
  sizeLerp: Schemas.Number,
  willDie: Schemas.Boolean,
  willUpgrade: Schemas.Boolean
}, {
  val: 2, posX: 0, posY: 0,
  nextPosX: 0, nextPosY: 0,
  oldPosX: 0, oldPosY: 0,
  lerp: 1, sizeLerp: 0,
  willDie: false, willUpgrade: false
})
// The constructor is gone. Initial values are passed to .create():
GemData.create(ent, {
  val: 2,
  posX: x, posY: y,
  nextPosX: x, nextPosY: y,
  oldPosX: x, oldPosY: y,
  lerp: 1, sizeLerp: 0,
  willDie: false, willUpgrade: false
})
// reset() becomes a free function:
export function resetGem(entity: Entity, val: number, x: number, y: number) {
  GemData.createOrReplace(entity, {
    val,
    posX: x, posY: y,
    nextPosX: x, nextPosY: y,
    oldPosX: x, oldPosY: y,
    lerp: 1, sizeLerp: 0,
    willDie: false, willUpgrade: false
  })
}
```

The component ID `'gemData'` is the SDK6 `@Component('gemData')` name, so composites and multiplayer sync that reference it by name keep working.

## Systems

### ISystem class → free function

**SDK6 (`gems.ts`)**:
```typescript
const gems = engine.getComponentGroup(Transform, GemData)

export class GrowGems implements ISystem {
  update(dt: number) {
    for (const gem of gems.entities) {
      const data = gem.getComponent(GemData)
      const transform = gem.getComponent(Transform)
      if (data.sizeLerp < 1) {
        data.sizeLerp += dt
        transform.scale.setAll(Scalar.Lerp(0.05, 0.5, data.sizeLerp))
      }
    }
  }
}
engine.addSystem(new GrowGems())
```

**SDK7 (`systems.ts`)**:
```typescript
export function growGemsSystem(dt: number) {
  for (const [entity, gemData] of engine.getEntitiesWith(GemData, Transform)) {
    if (gemData.sizeLerp < 1) {
      const mutableGemData = GemData.getMutable(entity)
      mutableGemData.sizeLerp += dt
      const mutableTransform = Transform.getMutable(entity)
      const scale = Scalar.lerp(0.05, 0.5, gemData.sizeLerp)
      mutableTransform.scale = Vector3.create(scale, scale, scale)
    }
  }
}
engine.addSystem(growGemsSystem)
```

### System that captured arguments → use defineComponent or module state

**SDK6**:
```typescript
class MoveGems implements ISystem {
  gemModels: GLTFShape[]
  constructor(models) { this.gemModels = models }
  update(dt) { /* uses this.gemModels */ }
}
engine.addSystem(new MoveGems(gemModels))
```

System constructor args don't carry across. Use module-level state (simplest, and what the 2048 port does: `gemValues` is exported from `components.ts` and imported by `systems.ts`), or store the data in a singleton component.

## Entity setup

### Static entity (island) — model + transform

**SDK6 (`game.ts`)**:
```typescript
const island = new Entity()
island.addComponent(new GLTFShape('models/Island.gltf'))
island.addComponent(new Transform({
  position: new Vector3(8, 0, 10.25),
  rotation: Quaternion.Euler(0, 270, 0)
}))
engine.addEntity(island)
```

**SDK7 (`game.ts`)**:
```typescript
const island = engine.addEntity()
GltfContainer.create(island, {
  src: 'assets/Models/Island.gltf',
  visibleMeshesCollisionMask: 3
})
Transform.create(island, {
  position: Vector3.create(8, 0, 10.25),
  rotation: Quaternion.fromEulerDegrees(0, 270, 0)
})
```

Set the collision mask explicitly if you want clicks or physics: SDK6 had `withCollisions: true` by default.

### Parented entity

**SDK6**:
```typescript
const map = new Entity()
map.setParent(boardWrapper)
map.addComponent(new Transform({ position: new Vector3(0, 1, 0), ... }))
map.addComponent(new GLTFShape('models/Map.gltf'))
engine.addEntity(map)
```

**SDK7**:
```typescript
const map = engine.addEntity()
Transform.create(map, {
  parent: boardWrapper,                  // a Transform field now
  position: Vector3.create(0, 1, 0),
  rotation: Quaternion.fromEulerDegrees(0, 180, 0),
  scale: Vector3.create(2, 2, 2)
})
GltfContainer.create(map, { src: 'assets/Models/Map.gltf' })
```

### Primitive plane with a colored material

**SDK6**:
```typescript
const buttonMaterial = new Material()
buttonMaterial.albedoColor = Color3.Blue()

const button = new Entity()
button.addComponent(new PlaneShape())
button.addComponent(buttonMaterial)
button.setParent(boardWrapper)
button.addComponent(new Transform({ position: new Vector3(0, -2.5, -0.5) }))
engine.addEntity(button)
```

**SDK7**:
```typescript
const button = engine.addEntity()
Transform.create(button, {
  parent: boardWrapper,
  position: Vector3.create(0, -2.5, -0.5)
})
MeshRenderer.setPlane(button)
Material.setPbrMaterial(button, {
  albedoColor: Color4.Blue()
})
```

## Global input — swipe detection

**SDK6** — `Input.instance.subscribe`:
```typescript
const input = Input.instance
input.subscribe('BUTTON_DOWN', ActionButton.POINTER, false, (e) => {
  swipeChecker.buttonDown(e.direction)
})
input.subscribe('BUTTON_UP', ActionButton.POINTER, false, (e) => {
  const direction = swipeChecker.buttonUp(e.direction)
  shiftBlocks(direction)
})
```

**SDK7**: pointer events on the playing-field mesh, which also give the world-space hit point:
```typescript
let swipeStart: Vector3 | null = null
pointerEventsSystem.onPointerDown(
  { entity: map, opts: { button: InputAction.IA_POINTER } },
  (event) => { swipeStart = event.hit?.position ?? null }
)
pointerEventsSystem.onPointerUp(
  { entity: map, opts: { button: InputAction.IA_POINTER } },
  (event) => {
    if (!swipeStart) return
    const end = event.hit?.position
    if (!end) return
    // compute swipe direction from swipeStart → end
  }
)
```

For global hotkeys that need no target, poll `inputSystem.isTriggered` in a system instead.

## Entity pool

SDK6 used `entity.alive` to track free pool entries; SDK7 has no `alive` flag. Either drop the pool (the 2048 port calls `engine.addEntity()` every time, fine for low-volume spawning) or track it with a component:

```typescript
const Pooled = engine.defineComponent('pooled', { inUse: Schemas.Boolean }, { inUse: false })
// grab a free one by querying for entities where inUse === false
```
