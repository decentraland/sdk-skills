# Spawning a Composite at Runtime

A composite file (a self-contained `.composite`, or a Custom Item stored as `composite.json`) can be instantiated as many times as you like: **load once** (async), then **instance** (sync, repeatable).

```ts
import { engine, Composite, getCompositeProvider, Transform } from '@dcl/sdk/ecs'
import { Vector3 } from '@dcl/sdk/math'

const src = 'assets/barrel.composite'

export async function spawnBarrel(position: Vector3) {
  // Registered automatically by @dcl/sdk at module load.
  const provider = getCompositeProvider()!

  // Cached by `src`: calling it again returns the loaded resource.
  const resource = await provider.loadComposite!(src)

  // Returns the ROOT entity of the spawned tree.
  const root = Composite.instance(engine, resource, provider)

  // instance() has no transform option: set the root's Transform afterwards.
  Transform.createOrReplace(root, { position })
  return root
}
```

- `Composite.instance(engine, compositeData: Composite.Resource, compositeProvider, options?): Entity`. Keep the returned **root entity** to read, mutate or remove the spawned tree later. `engine.addEntityFromComposite(src)` from older docs does not exist.
- The provider's `loadComposite(src): Promise<Composite.Resource>` accepts JSON `.composite` and binary `.composite.bin`; `getCompositeOrNull(src)` is the synchronous cache lookup.
- `InstanceCompositeOptions`: `rootEntity?` (reuse an existing entity as the root), `entityMapping?` (`EMM_NEXT_AVAILABLE` with `getNextAvailableEntity`, or `EMM_DIRECT_MAPPING` with `getCompositeEntity`), `alreadyRequestedSrc?`.
- **`rootEntity: engine.RootEntity` needs `@dcl/sdk` 7.28.0+.** On an older pin the composite's top-level entities hang off an invisible, component-less entity instead of the scene root; instance into a normal entity you created yourself.
- **Nested composites resolve only from the synchronous cache**: call `loadComposite` on every composite the spawned one references first, or keep spawned composites self-contained. Directly or indirectly recursive references throw.
- From `@dcl/sdk` 7.25.0 loading composites needs no `TextDecoder` global: scene code that called `polyfillTextEncoder()` from `@dcl/sdk/text-codec` only for composites can drop the call. Scene code that uses `TextEncoder` / `TextDecoder` itself still needs it on the desktop client (**scene-runtime** → *Runtime globals*).
- Scene Editor equivalent: the no-code **"Spawn Entity"** action (Source + Position). Make an item spawnable via right-click → **"Add to filesystem"**. Spawned smart items keep their own independent actions/triggers, unlike **Clone**.
