---
name: optimize-scene
description: "Optimize Decentraland scene performance and fit scene limits — per-parcel and mobile limit tables, draw calls and materials, reuse vs merge of models, object pooling, LOD, textures, per-tick component writes and system throttling, asset preloading, a low-FPS prompt that opens the player's settings. Use when the user wants to fix lag or load time, check or reduce triangle/entity/material counts, fit a scene to mobile, or help players on slow machines."
---

# Optimizing Decentraland Scenes

For a deployed authoritative multiplayer scene's server performance, use the **authoritative-server** skill, which must also be installed, and read its `references/scene-insights.md`: inspect execution-scoped CPU, heap and workload metrics before changing code. This skill's rendering budgets do not diagnose server CPU or memory. For client FPS/rendering, continue below and use Explorer performance diagnostics.

## Scene Limits (Per Parcel Count)

All limits below scale with parcel count `n`. Triangles, entities, and bodies scale linearly. Materials, textures and the Genesis City height scale logarithmically.

| Resource           | Formula         | 1 parcel | 2 parcels | 3 parcels | 4 parcels | 6 parcels | 9 parcels | 16 parcels | 20 parcels |
| ------------------ | --------------- | -------- | --------- | --------- | --------- | --------- | --------- | ---------- | ---------- |
| **Triangles**      | n x 10,000      | 10,000   | 20,000    | 30,000    | 40,000    | 60,000    | 90,000    | 160,000    | 200,000    |
| **Entities**       | n x 200         | 200      | 400       | 600       | 800       | 1,200     | 1,800     | 3,200      | 4,000      |
| **Physics bodies** | n x 300         | 300      | 600       | 900       | 1,200     | 1,800     | 2,700     | 4,800      | 6,000      |
| **Materials**      | log2(n+1) x 20  | 20       | 31        | 40        | 46        | 56        | 66        | 81         | 87         |
| **Textures**       | log2(n+1) x 10  | 10       | 15        | 20        | 23        | 28        | 33        | 40         | 43         |
| **Height, Genesis City** | log2(n+1) x 20 m | 20 m | 31 m | 40 m | 46 m | 56 m | 66 m | 81 m | 87 m |

**Size limit: 100×100 parcels per scene**, so `n` never exceeds 10,000 (**sdk-scenes** → *Size cap*).

**Height limit: by parcel count in Genesis City (table row above), a flat 330 m in Worlds.** The desktop Explorer cuts whatever rises above it: materials, colliders and text (unity-explorer `ParcelMathHelper`, applied when the realm is Genesis City). **The local preview always uses 330 m**, so a tower that looks right there is cut once published to LAND: compute the limit before building tall. In a World, anything above ~200 m may suffer multiplayer sync issues, so keep gameplay-relevant and networked content below that.

**Read the Materials row as a memory signal**, not a count of authored materials (see *Repeated Models*).

**File limits (Genesis City):** 15 MB per parcel, 300 MB max total, 200 files per parcel, 50 MB max per individual file. A World's size limit comes from its server (**deploy-worlds**).

File limits count only what is actually uploaded on deploy. Make sure `.dclignore` (at the project root) excludes all working files — Blender/FBX sources, draft models, concept art, spreadsheets, markdown docs — since these are often the bulk of a project's size and are never needed at runtime. See the `.dclignore` section in the **deploy-scene** skill.

Important: the file limits block the deploy and the height limit cuts geometry; the other limits can be exceeded. It's generally not recommended to go over them because of performance impact, but if a user tests their scene and determines that it's good enough, it should be ok to publish.

## Mobile Scene Limits

A **separate**, flat set of limits applies when the scene runs on the mobile client — they do **not** scale with parcel count. A **soft** limit warns in the mobile performance panel. Above a **hard** value the panel turns red, but the scene still loaded in every case observed (2026-11): materials at 547/500 and VFX emitters at 12/10 (mobile preview, one iPhone), and 59/16 lights with 38/4 shadow lights (mobile 1.16.3). Treat the hard values as the target, not as a predictable load failure, never predict a mobile result from desktop counts, and confirm on a phone.

| Metric | Soft | Hard |
| --- | --- | --- |
| Triangles | 1,000,000 | 1,200,000 |
| Entities | 4,800 | 6,000 |
| Meshes (bodies) | 2,400 | 3,000 |
| Geometries | 1,000 | 2,000 |
| Materials | 400 | 500 |
| Textures | 400 | 500 |
| Colliders | 1,200 | 1,500 |
| **VFX emitters** | **8** | **10** |
| **Live particles** | **25,000** | **50,000** |
| **Light sources** | **8** | **16** |
| **Shadow lights** | **2** | **4** |
| Content size | 120 MB | 150 MB |
| External content | 40 MB | 50 MB |
| Memory (process RSS) | 1,638 MB | 2,048 MB |
| Draw calls | 1,000 | 2,000 |
| Performance (higher is better) | 90% | 85% |

**Lights and particles count what is *authored*, not what the engine runs.**

- Each mobile **graphics profile** activates only a budget of the **nearest** light sources — **0 on Very Low up to 8 on High** — and may disable shadows entirely. A scene that authors 20 lights still pays the full scene cost even though at most 8 ever emit. Author to the 8/16 limit; do not rely on the runtime budget to make an over-lit scene cheap. See **lighting-environment**.
- Particles are additionally **clamped at runtime**: **5,000 per emitter, 50,000 per scene**. Anything authored above those caps is silently reduced, so exceeding them only wastes scene budget with no visual gain. See **particle-system**.
- **A scene with more effects than the phone budget** (a light per torch, an emitter per hazard) keeps them as data and gives the real `LightSource` / `ParticleSystem` components only to the nearest few: an effects budget manager. Lean until the platform is known, with a timeout: `{baseDir}/references/mobile-effects-budget.md`.

Measure on a real phone: Creator Hub **Play Options** > **Show QR Code for Mobile**, then open the **Scene Limits Preview** (monitor-with-red-stats icon, top right) on the phone. Target **Performance > 90% on the High profile** on a mid-spec device. That panel exists **only in the preview**; a published scene has no Scene Limits panel. The preview also serves files from your PC, so it can't show download time: time cold loads (cache cleared) on the published scene. Readings move with the device's frame target and the moment (one 7% performance score read 100% when retaken), so take each reading twice before acting on it.

## Entity Count Optimization

### Reuse Entities

Use this pattern only for cases where the scene should be spawning and removing instances dynamically.

```typescript
// BAD: Creating new entity each time
function spawnBullet() {
	const bullet = engine.addEntity() // Creates entity every call
	// ...
}

// GOOD: Object pooling
const bulletPool: Entity[] = []
function getBullet(): Entity {
	const existing = bulletPool.find((e) => !ActiveBullet.has(e))
	if (existing) return existing
	const newBullet = engine.addEntity()
	bulletPool.push(newBullet)
	return newBullet
}
```

**Pools of items that show different models are keyed by model.** Give each model file its own entities (`Map<string, Entity[]>` keyed by `src`), each keeping its `GltfContainer` for life, and hide (`VisibilityComponent`) and reparent them on reuse. Changing `src` on a pooled entity makes both clients drop the old model and load the new one on the same entity (unity-explorer `ResetGltfContainerSystem.cs`, godot-explorer `gltf_container_load.rs`), so nothing shows there until it loads: the hitch you pooled to avoid. Grow each model's list lazily, and cap transient visuals per model (about 3): past the cap, skip the visual rather than swapping a model on a busy entity. Reset per-use state on release (**animations-tweens** → *Return a pooled model with every state `playing: false`*).

### Remove Unused Entities

```typescript
const removed = engine.removeEntity(entity) // returns boolean
// true: components purged, id released for reuse
// false: entity is renderer-reserved (avatar range) — components untouched
```

`engine.removeEntityWithChildren(root)` walks `Transform.parent` links, starting from the root's own `Transform`. A root with no `Transform` (an `AvatarAttach` holder, a pure grouping entity) is a no-op: neither the root nor its children are removed (`runtime/helpers/tree.ts`). Give every grouping root a `Transform`, even an empty one, and remove an emitter or rig with `removeEntityWithChildren`, not `removeEntity`, or its child entities leak.

### Use Parenting

Instead of independent transform values for each child, use entity hierarchy:

```typescript
const parent = engine.addEntity()
Transform.create(parent, { position: Vector3.create(8, 0, 8) })

// Children inherit parent transform
const child1 = engine.addEntity()
Transform.create(child1, { position: Vector3.create(0, 1, 0), parent })

const child2 = engine.addEntity()
Transform.create(child2, { position: Vector3.create(1, 1, 0), parent })
```

## Repeated Models (Reuse vs Merge)

For repeated content — lamp posts, chairs, trees, fences — **default to one entity per copy, all pointing at the same `.glb`.** The engine dedups by source: one download, one asset-bundle conversion, one copy of the meshes and textures in memory, no matter how many entities use it. The dedup is global for the session, so a neighboring scene using the same file gets it for free.

```typescript
// GOOD: one file, many entities — engine shares the loaded asset
for (const position of lampPostPositions) {
	const lampPost = engine.addEntity()
	Transform.create(lampPost, { position })
	GltfContainer.create(lampPost, { src: 'assets/Models/lampPost.glb' })
}

// BAD: near-identical files — 20 downloads, 20 copies in memory
// lampPost_01.glb, lampPost_02.glb, ... lampPost_20.glb
```

**What reuse does NOT save: draw calls.** 20 lamp posts are 20 renderers either way — whether from 20 entities or from one `.glb` with 20 lamp posts modeled into it. Scene content gets no static batching, dynamic batching or GPU instancing: the client streams and builds scenes at runtime, so it cannot group repeated objects the way an engine can with pre-baked content. (The SRP Batcher is on; it makes each draw's setup cheaper and groups draws by shader variant, but does not merge them.) Draw count is fixed at author time.

| Approach | Downloads | Meshes + textures | Renderers | Materials | Culling | Movable/clickable |
| --- | --- | --- | --- | --- | --- | --- |
| N entities, 1 shared `.glb` | 1 | 1 copy | N | N × slots | Per object | Yes |
| 1 `.glb`, N separate objects inside | 1 | 1 copy | N | N × slots | Per object | No |
| 1 `.glb`, meshes joined in Blender | 1 | Geometry duplicated | 1 | 1 × slots | All-or-nothing | No |

Only the third row reduces draw calls, and it costs file size, memory, and per-object culling. **Recommend it only when: many small props, always co-visible in one spot, never interactive, AND a measurement showed renderer count is the bottleneck.** Otherwise recommend reuse.

Middle ground for scattered props: **one `.glb` per cluster** (a street block, a room's furniture) rather than one-per-prop or one-for-the-whole-scene. Cuts renderer count while keeping clusters small enough for culling to help.

Three more consequences worth knowing:

- **Reuse does NOT reduce material count either.** The client instantiates a material per renderer to write the scene's boundary clipping, so `materials` in the stats tracks rendered objects, not distinct models — measured: 14 entities on one shared `.glb` report 28 renderers and 28 materials, while `geometries` and `textures` stay at one copy. Those instances share the same textures and shader variants, so this is a small memory cost, not a frame-time one. **Never recommend material dedup as a frame-time fix without checking `shaderVariants` first.** The mobile panel counts differently [UNVERIFIED beyond one device, observed 2026-11]: the same view read about 1,420 materials on desktop and 547 on a phone, which shared materials between copies of one model file, while 385 `Material`s created in code (only 58 distinct) were each counted. On mobile, create one `Material` per look and reuse it. Hiding entities with `VisibilityComponent` lowered phone draw calls for what was in view, but not materials or triangles: the panel counts everything loaded.
- **Spawning many copies at once?** Preload with `AssetLoad` first (see below) so copies come from a resident asset instead of each awaiting the same download. It does not make the copies free: building them is ~90% of a burst's cost even when the asset is already resident, so a large burst can still cost a frame.
- **One huge model is worse than many small ones for load smoothness.** Asset creation is spread across frames under a frame-time budget, but a single enormous model cannot be split — it lands in one frame and is far more likely to cause a visible hiccup.

See the [gltf-reuse-vs-merge benchmark scene](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/94,-10-gltf-reuse-vs-merge) for a concrete measurement: it spawns the same lamp post model via reuse (one `.glb`, many entities), via duplicate files, and via a merged `.glb`, comparing renderer/material counts, memory, and load behavior. It also demonstrates `AssetLoad` preloading and collision-mask tuning for burst spawning.

## Triangle Count Optimization

### Use Lower-Poly Models

- Small props: 100-500 triangles
- Medium objects: 500-1,500 triangles
- Large buildings: 1,500-5,000 triangles
- Hero pieces: Up to 10,000 triangles

Ground sculpted with the Creator Hub's terrain tool: lower its mesh detail, grass budget and scatter density in the tool, not the generated GLBs (**add-3d-models** → `references/terrain-tool.md` → Cost).

### Use LOD (Level of Detail)

Show simpler models at distance, from a throttled system that writes only when the choice changes:

```typescript
const LOD = ['assets/Models/building_lod0.glb', 'assets/Models/building_lod1.glb', 'assets/Models/building_lod2.glb']
let elapsed = 0
engine.addSystem((dt) => {
	elapsed += dt
	if (elapsed < 0.3) return // distance changes slowly: a few checks per second is enough
	elapsed = 0
	const cameraPos = Transform.get(engine.CameraEntity).position // what the player sees from
	const distance = Vector3.distance(cameraPos, Transform.get(myEntity).position)
	const src = distance > 30 ? LOD[2] : distance > 15 ? LOD[1] : LOD[0]
	if (GltfContainer.get(myEntity).src !== src) GltfContainer.getMutable(myEntity).src = src
})
```

- The same system can cull by camera height: hide rooftop props while the camera is at street level and street clutter while it is on the roofs, writing `VisibilityComponent` only on change.
- A `src` swap shows nothing until the new model loads and drops the collider masks written with it (**add-3d-models** → *Swapping a model `src`*).
- A hidden model is still loaded: `VisibilityComponent` cuts draw calls, not memory, and the mobile panel still counts it. Load the expensive variant only when content needs it. One team measured three rotating three-sided banners at 69 draw calls and the flat variant they switch to when only one side has content at 6 (2026-11).
- To unload a zone's models but keep its entities, transforms and handlers, `GltfContainer.deleteFrom(entity)` and later `GltfContainer.createOrReplace(entity, saved)`. Parking a model below ground unloads nothing.

### Use Primitives Instead of Models

For simple shapes, `MeshRenderer` is lighter than loading a .glb:

```typescript
MeshRenderer.setBox(entity) // Very cheap
MeshRenderer.setSphere(entity) // Cheap
MeshRenderer.setPlane(entity) // Very cheap
```

## Fix Heavy Models in Blender

When the stats point at specific models — a prop with tens of thousands of triangles, a GLB carrying 2048+ textures, meshes full of faces the player never sees — fix the asset itself by driving Blender rather than compensating in SDK code. The full guide (headless CLI vs Blender MCP, setup, export rules) is in `{baseDir}/../add-3d-models/references/blender-authoring.md`, with ready-made `bpy` scripts in `{baseDir}/../add-3d-models/references/blender-patterns.md`. Typical rescue edits:

- **Decimate modifier** to cut triangle count on imported or over-detailed models (a rescue tool for existing assets — new models should be modeled low-poly from the start).
- **Resize textures** to power-of-two, 1024×1024 or less, and repack them into the GLB.
- **Delete never-visible faces** (undersides, occluded backs).
- **Merge per-color materials** into a single palette-texture material, and per-part textures into one atlas.
- **Strip lights, cameras, and materials on `_collider` meshes** — dead weight the engine ignores or pays for twice. Also merge duplicate materials (same settings under different names).
- **Join each static model's objects by material, and its `_collider` meshes into one.** Blender exports every object as its own node: one primitive is one draw call and one collider node is one physics body, so 48 bottles sharing a material are 48 draws. This is a join *within one model*, which duplicates no geometry (unlike merging many copies, *Repeated Models*). Leave apart: animated or skinned objects, `BLEND` materials (sorted per object), nodes that code targets by name (`GltfNodeModifiers` paths), linked duplicates of one mesh, and shape keys. One team measured −370 draw calls and −227 collider bodies on a large plaza, with phone draw calls in view dropping 554 → 453 (2026-09).
- **Drop normal and metallic-roughness maps that hold one value.** glTF multiplies a map by its factor, so a constant metallic-roughness map folds exactly into `metallicFactor` / `roughnessFactor` (metal in the blue channel, roughness in green), and a flat normal map (128, 128, 255 everywhere) changes nothing. Test "constant" by per-channel peak-to-peak (max − min), never by standard deviation: a map whose detail sits in one small area (a raised logo) has a low deviation. A deviation-based pass that deleted 35 real maps was reverted (2026-09). Never fold base colour or emissive this way (sRGB texture, linear factor), and grep the code for the file before deleting it: materials built in code read files no GLB references.
- **Set materials to opaque when they declare transparency they do not use.** Exports leave `BLEND` or `MASK` on materials whose alpha is 1 everywhere; those are still drawn on the transparent path (depth-sorted, extra overdraw). Check the texture's alpha channel and the factor, then unlink the Principled BSDF's **Alpha** input and set it to 1 (the glTF exporter reads the nodes and ignores `blend_method`).

Audit before and after with the triangle-count and material-audit scripts in the patterns file, export back to the same path, confirm the preview shows the new version (in-place overwrites have been seen to stay stale: `{baseDir}/../add-3d-models/references/blender-authoring.md` → *Workflow*, step 4), and re-check the stats panel. For a quick non-Blender pass, `gltf-transform` (below) can compress and strip a GLB without touching its geometry choices.

## Texture Optimization

- **Dimensions must be power-of-two**: 256, 512, 1024
- **Maximum is 1024x1024.** The asset-bundle converter caps the longest side at **1024 for Windows and Mac bundles and 512 for WebGL** (abgen `crate/src/texprofile.rs`, `max_texture_size_for`; exception: a World sky image, up to 4096x2048, see **lighting-environment** → `references/sky-sun-fog.md` → *Skybox: sky texture*), so authoring above 1024 wastes source size without visual benefit. A 1024 atlas page reaches WebGL players at 512, halving every material on it.
- **The Creator Hub's import dialog resizes** the PNG and JPEG textures of a model to the nearest power of two, 1024 at most. Files copied into `assets/` by hand or by an agent, WebP textures and images imported on their own keep their size: resize those yourself.
- **Recommended sizes**: 512x512 for most objects, 1024x1024 for hero pieces
- **Size by texel density, not by object type.** Per primitive, density = `texture px × sqrt(UV area / world surface area)` in texels per metre; resize each map to the power of two nearest a target, and size a shared texture for its least dense user. Skip skinned meshes (bind-pose space distorts the area). One team found their 1024 and 512 maps at the same median density (107 vs 108 texels/m), then resized to about 150 texels/m for colour and 75 for normal/ORM, floor 256, ceiling 1024 (stylised art, 2026-09).
- Use `.png` for UI/sprites with transparency
- Use `.jpg` for photos and textures without transparency
- Prefer compressed formats (WebP) over raw PNG where possible. Recompressing image files cuts download and deploy size only: the desktop converter re-encodes every texture (BC7). Prefer lossless recompression (`oxipng`); one team reverted a palette-quantisation (`pngquant`) pass over 421 textures because the dithering showed on large flat stylised surfaces, which an RMS check did not catch (2026-09).
- Use texture atlases (combine multiple textures into one image) to cut material slots per object and texture count. **Atlas within one GLB; check before atlasing across GLBs for mobile.** One team's measurements (2026-09-30): the phone counted textures and materials per GLB, so a sheet shared by two GLBs counted twice. Their cross-GLB atlas cut desktop textures 708 → 665 but raised the mobile texture count 2171 → 2335 and lost resolution there, and was dropped. [UNVERIFIED in the mobile client's source.]
- **Same texture URL = one texture in memory.** Point every material at one shared file (`Material.Texture.Common({ src: 'assets/Images/wall.jpg' })`) instead of duplicating texture files. It saves memory, not draw calls or the material count (see *Repeated Models*).

### Texture Size Guide by Use Case

| Use Case                      | Recommended | Maximum   |
| ----------------------------- | ----------- | --------- |
| Scene objects (walls, floors) | 1024x1024   | 1024x1024 |
| Props and furniture           | 512x512     | 1024x1024 |
| UI elements / icons           | 256x256     | 512x512   |

Textures do not need to be square — 512x1024 is valid as long as both dimensions are powers of two.

## Back-Face Culling

Back-face culling skips rendering the inside face of any polygon the player will never see from behind. The Explorer currently forces it on every scene GLB material, whatever culling setting the model was exported with, and nothing in SDK code changes it.

**Rule of thumb:** Keep back-face culling enabled on all materials in your 3D tool (Blender, Maya, etc.), so its viewport shows what the Explorer will draw. For a surface that must be visible from both sides (e.g., a leaf plane on a tree, a thin wall), duplicate its faces with reversed winding: disabling culling in your 3D tool (glTF `doubleSided`) has no effect today, because the Explorer forces back-face culling on scene GLB materials (**add-3d-models** → *Single-sided models*).

## System Optimization

### Avoid Per-Frame Allocations

```typescript
// BAD: Creates new Vector3 every frame
engine.addSystem(() => {
	const target = Vector3.create(8, 1, 8) // Allocation!
})

// GOOD: Reuse constants
const TARGET = Vector3.create(8, 1, 8)
engine.addSystem(() => {
	// Use TARGET
})
```

### Write Components Only When the Value Changes

What each call costs the scene's tick (`@dcl/ecs`, `engine/lww-element-set-component-definition.ts`):

| Call | Cost on the next tick |
| --- | --- |
| `get`, `getOrNull`, `has` | Nothing |
| `getMutable`, `getMutableOrNull`, `getOrCreateMutable` | The entity is marked dirty: the component is serialized and compared with the last bytes sent, and a CRDT message goes out only if they differ (current SDKs, design note `docs/crdt-unchanged-mutable-suppression.md` in js-sdk-toolchain; before that change every call sent one) |
| `createOrReplace`, and helpers built on it: `MeshRenderer.setBox/setPlane/…`, `Material.setPbrMaterial/setBasicMaterial`, `GltfNodeModifiers.createOrReplace` | Always sent, even with identical values, and the renderer applies it again |

So in per-frame code:

- **Read with `get` / `getOrNull`**, never with a mutable getter. That includes engine-written components such as `PrimaryPointerInfo` on `engine.RootEntity`.
- **Compare, then write.** Keep the last value you wrote (frame index, colour, text) and skip the call when it has not changed: a sprite-sheet animation calls `setPlane` only when the frame changes; a fade steps a few times per second instead of rebuilding a material every frame.
- **Quantise continuous values** to what a player can perceive (a volume in 0.02 steps), and let idle things write nothing.
- **A finished `Tween` still costs a serialization every tick** while it stays on the entity: the SDK's tween bookkeeping serializes every entity holding one (`systems/tween.ts`). Delete one-shot tweens on `tweenSystem.tweenCompleted(entity)` and write the end value yourself (**animations-tweens**).

One team's scene tick sat at about 37 of its 40 target, limited by scene JS, before they removed unchanged per-frame writes (2026-10).

### Read a shared list once per tick

When many call sites ask for the same derived view of synced state ("my player", "all combatants", "is X on my team"), each `engine.getEntitiesWith(...)` walk and copy adds up: one shooter called its combatant lookups from about 30 places per tick (2026-12). Build the view once per tick and serve every caller from it: a system at a priority above all others (`Number.MAX_SAFE_INTEGER - 1`) bumps a tick counter, and the lookup rebuilds its cached list and `Map` only when the counter has moved. This is safe only for components the client never writes during the tick (server-written synced state); hand callers read-only views, or copies when they sort or mutate.

### Throttle Expensive Operations

```typescript
let lastCheck = 0
engine.addSystem((dt) => {
	lastCheck += dt
	if (lastCheck < 0.5) return // Only run every 0.5 seconds
	lastCheck = 0
	// Expensive operation here
})
```

### Remove Systems When Not Needed

```typescript
const systemFn = (dt: number) => {
	/* ... */
}
engine.addSystem(systemFn)

// When no longer needed, from main(), a timers callback or anywhere outside a running system:
engine.removeSystem(systemFn)
// From inside a system or an SDK callback (pointer event, trigger, raycast, tween end), defer it:
// timers.setTimeout(() => engine.removeSystem(systemFn), 0)
```

Removing a system while systems are running makes the next one skip that tick (**scene-runtime** → *Adding and removing systems mid-tick*), so defer the removal, or keep the system and return early on a flag. `removeSystem` takes the function or a name; the name defaults to `fn.name`, which is empty for an inline arrow. Keep the reference or pass a name (`engine.addSystem(fn, undefined, 'fx-rain')`) whenever the system must end. Adding the same function twice throws (`engine/systems.ts`).

**One shared system per effect family, added on first use and removed when idle**, instead of one system per instance or per timeout:

```typescript
import { engine, timers } from '@dcl/sdk/ecs'

const active: Puff[] = []
let registered = false

export function spawnPuff(puff: Puff) {
	active.push(puff)
	if (!registered) { engine.addSystem(puffSystem, undefined, 'puffs'); registered = true }
}

function puffSystem(dt: number) {
	for (const p of active) updatePuff(p, dt)
	for (let i = active.length - 1; i >= 0; i--) if (active[i].done) active.splice(i, 1)
	// Removal is deferred to the next tick's start: removing a system while systems run makes the next one skip this tick.
	if (active.length === 0) timers.setTimeout(() => {
		if (active.length === 0 && registered) { engine.removeSystem('puffs'); registered = false }
	}, 0)
}
```

`registered` tracks the real registration, so a puff spawned between the idle frame and the deferred removal keeps the system (adding it twice would throw). Why removals are deferred, and the matching rule for adding a system from a lower-priority caller: **scene-runtime** → *Adding and removing systems mid-tick*.

For delays use `timers.setTimeout`, never a system per timeout (**scene-runtime**). A system registered per feature and gated by `if (!enabled) return` still runs every frame: remove it in the feature's teardown, as you remove its entities.

### Activity gates

Run an area's systems, tweens, particles and sounds only while the player is near it. One throttled check per area (every 0.5 s, horizontal distance) switches it on inside an `activeRadius` and off only beyond a larger `inactiveRadius`, so standing on the edge does not flicker it. An optional `isBusy()` holds it on while the player is mid-action there (carrying an item, playing a round). On switch-off, put half-done state away (return a carried item, reset the round) so nothing follows the player around the scene. The gate's own check is then the only thing the area runs while empty. Two `TriggerArea`s give the same hysteresis without polling: enter on the inner one, exit on the outer one (*Loading Areas for Large Scenes*).

## Asset Preloading (AssetLoad Component)

Preload assets needed later, not at startup (things that appear on interaction or in a spawn burst) with `AssetLoad`, so they are already loaded when needed and display immediately. Preloading does not load anything faster, it only starts earlier, so start it a few seconds or more before the asset is needed. Assets used at startup need no preload. Keep **≤40 paths per `AssetLoad` entity**: past about 50 assets on one entity the loading-state callback silently stops firing. API, the per-asset loading-state callback, batching recipe, `LoadingState` values and caveats (no unload, preload renders nothing): `{baseDir}/references/asset-preloading.md`.

## Local Asset Bundle Preview

The Desktop Explorer converts every local scene's `.gltf`/`.glb` models and `.ttf` fonts to asset bundles on your machine, on every `npm run start` or Creator Hub Play, with no flag. This is gated by a remote feature flag (`alfa-lsd-forced-ab`, on at the time of writing); with the flag off or unreachable the session loads raw GLTFs and the built-in font, silently. That reproduces the server-side conversion before publishing: it catches conversion issues (missing textures, broken models after compression) and makes the preview render with production-quality optimized models. Desktop Client only (not Bevy Web).

- The Explorer starts an embedded converter and holds scene loading until the whole scene is converted. The first run on a heavy scene takes minutes; results are cached, so later previews reconvert only new or changed files. Progress and per-file verdicts are in the **AB** panel of the Explorer's debug menu. [UNVERIFIED: a texture edited in place next to an unchanged GLB can keep showing the cached conversion while the same change under a new GLB file name shows at once (observed 2026-11-07, mechanism not confirmed).] When an in-place texture edit does not appear, rename the GLB (or embed the texture) before suspecting the file.
- A bundle that fails to convert or load falls back to that model's raw GLTF, with a warning in the Explorer log (`asset bundle unavailable (…), loading the raw GLTF instead`). If the converter cannot start or its manifest cannot be fetched, the whole session degrades to raw GLTFs and the built-in font.
- Two Explorers on the same scene share one converter. A converter left on the port by another Explorer build or another scene is not touched: the session degrades to raw GLTFs and the **AB** panel names what holds the port and what to do (quit that client, or stop the pid it names, then relaunch). The converter is the `abgen` sidecar on `127.0.0.1:5147`, a child process the Explorer stops on a normal quit; after a force-kill or crash it can survive. The next launch adopts a survivor that is the same Explorer build, serves the same scene and reports ready (`AbgenSidecar.ReconcileResidentServerAsync`); any other resident blocks the port until it is stopped (`pgrep -fl abgen`, stop the pid the panel names, relaunch once; observed 2026-11). A surviving `abgen` also blocked a Decentraland launcher update because its files were in use — stop it before updating. Check that panel first when models load unoptimized or a `fontSrc` font shows its fallback.
- `npm run start -- --asset-bundles` and the `local-ab` deep-link param are still accepted but change nothing: conversion is always on. To preview raw GLTFs instead, pass `lsd-raw-gltf` through to the Explorer (`npm run start -- -- --lsd-raw-gltf`; a manual launch takes `--lsd-raw-gltf`; Creator Hub: App Preferences → EDITOR → Play Options → **Load Raw GLTFs**, off by default, see **create-scene** → `references/preview-options.md`).

This is the local equivalent of the server-side conversion that runs after every publish (see the **deploy-scene** skill). Read the AB panel before publishing, especially before live events.

## Loading Time Optimization

- **Models in the composite are fetched before your code runs.** If code swaps or deletes a composite model at start, the original is still requested first (on mobile it arrives with the scene's first static bundle). Put the final model in the composite instead (**add-3d-models**).
- **Measure before restructuring the load.** On one phone (observed 2026-11) cold load tracked the *number* of models rather than their bytes: dropping about 30 MB of replaced models left time-to-move unchanged, and loading distant groups later gave no phone gain while causing visible pop-in on desktop. Time a cold load of the published scene before and after each change.

### Loading Areas for Large Scenes

For scenes with many 3D models (e.g. a furnished multi-room building), avoid rendering everything at once. Use trigger areas to load and unload content as the player moves through the scene:

```typescript
import { engine, Transform, GltfContainer, TriggerArea, triggerAreaEventsSystem, ColliderLayer } from '@dcl/sdk/ecs'
import { Vector3 } from '@dcl/sdk/math'

// Keep furniture hidden initially
let furnitureLoaded = false

// When player enters the building, spawn interior furniture
const trigger = engine.addEntity()
Transform.create(trigger, {
  position: Vector3.create(8, 1, 8),
  scale: Vector3.create(3, 3, 3)
})
TriggerArea.setBox(trigger, ColliderLayer.CL_PLAYER)

triggerAreaEventsSystem.onTriggerEnter(trigger, () => {
  if (!furnitureLoaded) loadInterior()
  furnitureLoaded = true
})
triggerAreaEventsSystem.onTriggerExit(trigger, () => {
  if (furnitureLoaded) unloadInterior()
  furnitureLoaded = false
})
```

This pattern keeps the initial triangle and entity counts low and loads detail only when needed.

Make `loadInterior()` return one disposer that undoes everything it created (entities via `removeEntityWithChildren`, pointer and trigger callbacks, systems, timer ids from `timers.setTimeout`), and call it from the exit handler. `removeEntity` cancels nothing: a timer started during the load still fires after the unload unless the disposer clears it or the callback checks that its entity still exists.

**Thousands of placed items across a big World: stream by distance.** Rooms with walls suit trigger areas; an open track, forest or city with thousands of GLBs does not. Creating them all in `main()` stalls the scene: in one Creator Fund World, 7,424 GLBs created at boot held the Explorer busy for 14 s (2026-12). Keep the placements as data, bucketed on a grid, and run a system a few times a second that:
- creates the items within an inner radius of the player and removes those past a larger outer radius (the gap stops items flickering at the edge);
- changes at most a fixed number per run, nearest first, so a teleport spreads its work over several frames.

## Common Performance Pitfalls

Pitfalls with no section of their own above (pooling, LOD, textures, throttling, repeated models and preloading each have one):

| Pitfall                              | Symptom                          | Fix                                                      |
| ------------------------------------ | -------------------------------- | -------------------------------------------------------- |
| Unused colliders on decorations      | Physics body limit exceeded      | Remove MeshCollider from non-interactive objects         |
| Working files uploaded on deploy     | "Scene too large" deploy error   | Add Blender/FBX sources, concept art, docs to `.dclignore` (see **deploy-scene**) |
| Too many transparent materials       | Extra draw calls, sorting issues | Minimize transparency, use alpha cutoff instead of blend |
| Adding entities/components in a system without guards | Entity count explodes | Systems run every frame — always check before creating  |
| Unbounded entity queries             | CPU spike                        | Filter with specific components, cache results           |

## Scene Statistics Monitoring

### In Preview Mode

When running the scene locally with `npm run start`:

- The stats icon (top right) opens the scene's counts against its limits; a value close to its limit turns orange.
- The bug icon opens the debug panel with FPS and memory. In a published scene, type `/showfps` in the chat.

### What to Watch

- **FPS below 30**: Something is too expensive. Check draw calls and system execution time.
- **Triangle count approaching limit**: Enable LOD, reduce model detail, remove hidden faces.
- **Entity count climbing**: Likely a leak — entities being created but never destroyed. Implement pooling.
- **Draw calls above 300 (1 parcel)**: draw count is *rendered objects × their material slots*. Atlas and reduce transparency to cut slots per object, and reduce the number of rendered objects (see *Repeated Models*).
- **Find what limits the frame before promising FPS.** Draw calls, textures and colliders cost CPU, memory and download; they do not move FPS on a frame limited elsewhere. One team cut textures 16 %, renderers 8 % and visible draw calls 6–25 % on a large scene, and FPS on a development Mac stayed within run-to-run noise at two quality settings; views with 359 and 513 draw calls ran at the same FPS (2026-10, one desktop, no phone measured).

### Which system is slow (scene JS)

When scene JavaScript limits the tick, time each system: wrap `engine.addSystem` / `engine.removeSystem` from `main()` so every system added later is timed, bracket the tick with two systems at `Number.MAX_SAFE_INTEGER` and `Number.MIN_SAFE_INTEGER` priority (systems run in descending priority), and every few seconds log ticks/s, average and maximum tick time, the slowest systems and the UI build time. Gate it behind a flag; on a phone read it in the mobile preview's console. Code and caveats: `{baseDir}/references/system-profiler.md`.

### Comparing two builds

A single FPS reading proves nothing. To compare build A with build B:

- Run A, B, A, B, restarting the client before each run; repeating one build only shows its own spread, and alternating cancels drift (warm caches, other apps).
- Fix the camera poses and window size; sample each pose for about 10 s.
- Discard a sample that contains a frame over ~500 ms or a scene tick rate far below normal: it measured a stall, not the build.
- Measure with asset bundles (the desktop preview's default, *Local Asset Bundle Preview*): raw GLTFs load textures at full size and give collider-only pieces renderers.

One team saw up to 13 FPS of spread at one position between identical runs at default settings, and 1–3 % at fixed stricter settings (2026-10).

## Low-FPS settings prompt

A well-optimized scene can still run slowly on low-end hardware or with graphics settings set too high. Detect it from code and offer the player a button that opens the Explorer's settings panel: average `EngineInfo.frameNumber` over `totalRuntime` in 5 s windows, prompt once when it stays under 20 FPS, start over while `sceneHidden`, skip the first window after each loading screen, and call `openExplorerUi({ ui: ExplorerUi.EU_SETTINGS })` first in the button handler. Measure frames, never your own system ticks: only the scene the player stands in ticks once per rendered frame; other loaded scenes and portable experiences tick at a slower partition rate (**scene-runtime** → *System Execution Order & Priority*). Rules and code: `{baseDir}/references/low-fps-settings-prompt.md`.

## Recommended Optimization Tools

| Tool                        | Purpose                                                   |
| --------------------------- | --------------------------------------------------------- |
| Blender Decimate modifier   | Reduce triangle count on imported models (drive it headless or via MCP — see *Fix Heavy Models in Blender*) |
| Blender Limited Dissolve    | Remove unnecessary vertices from flat surfaces            |
| Squoosh (squoosh.app)       | Convert images to WebP, resize to power-of-two            |
| TexturePacker               | Create texture atlases from multiple images               |
| gltf-transform CLI          | Optimize GLB files (resize textures, strip unused data)   |
| glTF Validator              | Check for export errors before importing into DCL         |
| Creator Hub Scene Inspector | Visual tool for entity counts, triangle counts, placement |
| Preview debug panel (bug icon) | Live performance metrics during `npm run start`           |

```bash
# Optimize a GLB for every client (Draco off: the mobile app cannot decode it)
npx @gltf-transform/cli optimize input.glb output.glb --compress false
```

On mobile a Draco model fails silently whenever the scene has no optimized assets, which includes every preview. Full rule: **add-3d-models** → *Model Best Practices*.

**Rewriting GLBs with your own scripts** (texture resizing, merging, stripping) is where models break silently: **add-3d-models** → *Model Best Practices* → post-export rewrites.

## Example scenes

Engine-team stress-test scenes (treat as ground truth for API shape):

- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/0,2-cube-wave-32x32 — ~961 primitive cubes in ONE parcel (far over the 200-entity soft limit), all `Transform.position.y` mutated every frame via a single `engine.getEntitiesWith(MeshRenderer)` query. Demonstrates that soft limits can be exceeded and that a per-frame query over hundreds of entities is the intended pattern (no pooling needed for a fixed static set — cubes are created once in `main()`, not per frame).
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/73,-2-dbmonster — UI stress test: dozens of nested `<Label>` in a ReactEcs tree rebuilt every frame with `Math.random()` values. Demonstrates the UI render function re-runs each frame, so heavy per-frame allocation in `.tsx` is a real cost.
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/88,-12-asset-load — `AssetLoad` preloading with the per-asset `assetLoadLoadingStateSystem` state callback (mp3 / texture / video / glb, plus a deliberately missing path that resolves to `NOT_FOUND`).
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/94,-10-gltf-reuse-vs-merge — benchmark: GltfContainer reuse (one `.glb`, N entities) vs duplicate files vs merged mesh, measuring renderer/material counts, memory, and load smoothness. Uses `AssetLoad` preloading and collision-mask tuning for burst spawning.

## Cross-References

- **deploy-scene** — post-publish asset bundle conversion timing, troubleshooting, `/detectabs` command
- **add-3d-models** — model loading, colliders, file organization, and driving Blender to fix or author models (`references/blender-authoring.md`)
- **advanced-rendering** — texture modes, material reuse, and LOD with VisibilityComponent
- **scene-runtime** — `EngineInfo.sceneHidden` to pause expensive systems while the loading screen covers the scene
