# Scripts and code for scene models

Measuring and inspecting GLBs, downloading asset-pack items, and waiting for models to load. The rules these serve are in the parent SKILL.md.

## Bounding Box Calculation Script

```js
node -e "
const buf = require('fs').readFileSync('assets/Models/MyModel.glb');
const json = JSON.parse(buf.slice(20, 20 + buf.readUInt32LE(12)));
const mul = (a, b) => a.map((_, i) => [0,1,2,3].reduce((s, k) => s + a[k*4 + i%4] * b[(i>>2)*4 + k], 0));
const local = n => {
  if (n.matrix) return n.matrix;
  const [x,y,z,w] = n.rotation || [0,0,0,1], [a,b,c] = n.scale || [1,1,1], [p,q,r] = n.translation || [0,0,0];
  return [(1-2*(y*y+z*z))*a, 2*(x*y+z*w)*a, 2*(x*z-y*w)*a, 0,
          2*(x*y-z*w)*b, (1-2*(x*x+z*z))*b, 2*(y*z+x*w)*b, 0,
          2*(x*z+y*w)*c, 2*(y*z-x*w)*c, (1-2*(x*x+y*y))*c, 0, p, q, r, 1];
};
const lo = [Infinity,Infinity,Infinity], hi = [-Infinity,-Infinity,-Infinity];
const walk = (i, parent) => {
  const n = json.nodes[i], m = mul(parent, local(n)), mesh = json.meshes?.[n.mesh];
  const collider = ((n.name || '') + (mesh?.name || '')).includes('_collider');
  if (mesh && !collider) for (const prim of mesh.primitives) {
    const acc = json.accessors[prim.attributes.POSITION];
    for (let c = 0; c < 8; c++) {
      const v = [0,1,2].map(k => (c >> k & 1 ? acc.max : acc.min)[k]);
      for (let k = 0; k < 3; k++) {
        const w = m[k]*v[0] + m[4+k]*v[1] + m[8+k]*v[2] + m[12+k];
        lo[k] = Math.min(lo[k], w); hi[k] = Math.max(hi[k], w);
      }
    }
  }
  (n.children || []).forEach(c => walk(c, m));
};
json.scenes[json.scene || 0].nodes.forEach(i => walk(i, [1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1]));
console.log('Rendered size:', hi.map((v, k) => (v - lo[k]).toFixed(2) + 'm').join(' x '));
console.log('World min:', lo.map(v => v.toFixed(2)), 'max:', hi.map(v => v.toFixed(2)));
"
```

It applies every parent's transform and skips `_collider` meshes. A rotated node's box can come out slightly larger than the mesh, never smaller. A skinned mesh is measured in its bind pose.

**The `World min`/`max` are glTF axes, not DCL axes.** Decentraland mirrors the glTF X axis, so convert before comparing against scene bounds: `dclMinX = -gltfMaxX`, `dclMaxX = -gltfMinX`; Y and Z carry over. Without it, any model that isn't symmetric in X lands on the wrong side of its origin. Safe placement zone formula: parent SKILL.md → *RULE: Check bounding boxes before placing models*. Meshes with baked-in placement: [`blender-authoring.md`](blender-authoring.md) → *Blender ↔ Decentraland axes*.

## Collider Detection Script

```js
node -e "
const buf = require('fs').readFileSync('assets/Models/myModel.glb');
const jsonLen = buf.readUInt32LE(12);
const json = JSON.parse(buf.slice(20, 20+jsonLen));
const meshHas = json.meshes?.some(m => m.name && m.name.includes('_collider'));
const nodeHas = json.nodes?.some(n => n.name && n.name.includes('_collider') && n.mesh !== undefined);
const hasCollider = meshHas || nodeHas;
console.log(hasCollider ? 'HAS _collider meshes' : 'NO _collider meshes');
"
```

## Composite Example (GltfContainer and Animator)

```json
{
  "name": "core::GltfContainer",
  "data": {
    "512": {
      "json": {
        "src": "assets/asset-packs/tree_forest_01/Tree_Forest_01.glb",
        "visibleMeshesCollisionMask": 0,
        "invisibleMeshesCollisionMask": 3
      }
    }
  }
}
```

```json
{
  "name": "core::Animator",
  "data": {
    "512": {
      "json": { "states": [{ "clip": "idle", "playing": true, "loop": true }] }
    }
  }
}
```

In code, for a runtime spawn (a model without `_collider` meshes):

```typescript
import { engine, Transform, GltfContainer, Animator } from '@dcl/sdk/ecs'
import { Vector3 } from '@dcl/sdk/math'

const zombie = engine.addEntity()
Transform.create(zombie, { position: Vector3.create(8, 0, 8) })
GltfContainer.create(zombie, {
  src: 'assets/Models/zombie-purple.glb',
  visibleMeshesCollisionMask: 3,
  invisibleMeshesCollisionMask: 0,
})
Animator.create(zombie, {
  states: [
    { clip: 'ZombieWalk', playing: true, loop: true },
    { clip: 'ZombieAttack', playing: false, loop: false },
  ],
})
```

For a parented entity's world-space position and rotation, use `getWorldPosition(engine, entity)` and `getWorldRotation(engine, entity)` from `@dcl/sdk/ecs`.

## Download an asset-pack item (GLB + external textures)

Asset-pack GLBs reference their textures as separate files, so a `curl` of the GLB alone gives an untextured model. Save this helper in the scene root (or your scratch dir) and run it from the scene root with the `id:` from the row in `{baseDir}/references/asset-pack-catalog.md`. It fetches the live catalog, then every file of the item into `assets/asset-packs/<folder>/…`, the same folder the Creator Hub uses. It works for any asset id in the packs, not only the catalogued ones. Node 18+.

```javascript
// dl-asset.mjs — download Creator Hub asset-pack items by id. Run from the scene root:
//   node dl-asset.mjs <asset-id> [<asset-id> ...]
import { mkdir, writeFile } from 'node:fs/promises'
import { dirname } from 'node:path'
const BASE = 'https://builder-items.decentraland.org'
const SKIP = new Set(['thumbnail.png', 'preview.webp'])
const { assetPacks } = await (await fetch(`${BASE}/asset-packs/latest/catalog.json`)).json()
for (const id of process.argv.slice(2)) {
  const asset = assetPacks.flatMap((p) => p.assets).find((a) => a.id === id)
  if (!asset) { console.error(`no catalog asset with id ${id}`); continue }
  const dir = `assets/asset-packs/${asset.name.trim().replaceAll(' ', '_').toLowerCase()}` // same folder the Creator Hub uses
  for (const [rel, hash] of Object.entries(asset.contents)) {
    if (SKIP.has(rel)) continue
    const res = await fetch(`${BASE}/contents/${hash}`)
    if (!res.ok) throw new Error(`${rel}: HTTP ${res.status}`)
    const out = `${dir}/${rel}`
    await mkdir(dirname(out), { recursive: true })
    await writeFile(out, Buffer.from(await res.arrayBuffer()))
    console.log(out)
  }
}
```

```bash
node dl-asset.mjs 35cbea0a-1b00-5c58-899d-34299b8da185   # Photo Building → assets/asset-packs/photo_building/photo_building/photo_building.glb
```

Then, from the catalog row:

- `glb:` is the `src`; `col:yes` → `visibleMeshesCollisionMask: 0, invisibleMeshesCollisionMask: 3`, `col:no` → `3 / 0`; `[anim: …]` → add an `Animator`.
- The origin sits at the centre of the footprint at ground level unless the row carries a `bbox:` field.
- Delete `dl-asset.mjs` before deploying, or keep it out of the scene folder.

**Smart Items** from this catalog (`SMART ITEM` rows) are scripted (`asset-packs::Script`): with the Creator Hub MCP, `place_smart_item` the id — it downloads the files and wires the Script/Config components. Without it, the helper fetches the files (including `composite.json` and the `.ts` script) and you copy the item's `composite` from the live catalog JSON into `main.composite` as described in **composites** → "Editing an existing composite". The two water items have no real model: their GLB is an editor-only placeholder and `Water.ts` builds the surface at runtime.

## Checking Model Load State

```typescript
import { engine, GltfContainerLoadingState, LoadingState } from '@dcl/sdk/ecs'

// modelEntity: the entity that carries the GltfContainer
engine.addSystem(() => {
  const state = GltfContainerLoadingState.getOrNull(modelEntity)
  if (state && state.currentState === LoadingState.FINISHED) {
    console.log('Model loaded successfully')
  } else if (state && state.currentState === LoadingState.FINISHED_WITH_ERROR) {
    console.log('Model failed to load')
  }
})
```

`LoadingState` values: `UNKNOWN`, `LOADING`, `FINISHED`, `FINISHED_WITH_ERROR`, `NOT_FOUND` (missing file; `FINISHED_WITH_ERROR` is a corrupt or failed asset).

**A gate on this state needs a timeout.** When something waits for it (a loading screen, a delayed start), treat `FINISHED`, `FINISHED_WITH_ERROR` and `NOT_FOUND` as terminal and also proceed after a fixed time. On the mobile app the state can stay short of `FINISHED` although the model renders (an open report), and a gate without a timeout then never opens.

**Waiting for every model** (an intro that starts once the world is in, a start gate):

- Each tick, count the entities with `GltfContainer` and how many have a terminal state. Treat the scene as loaded only after every one has been terminal for about 1 s with no new model created meanwhile, so models the code adds a little later are waited for too.
- Keep any cover up for a minimum time (about 1.5 s) so it does not flash.
- Let other subsystems hold the gate by name (`hold('playerData')` / `release('playerData')`) for waits that are not models.
- Give up after a hard cap (about 30 s), logging the paths and holds still pending.
- Remove the system once the gate opens.

## Preloading

To start loading a GLB, audio or video file before it is used, use `AssetLoad` (**optimize-scene** → `references/asset-preloading.md`): keep **≤40 paths per `AssetLoad` entity**, or the state callback silently stops firing.
