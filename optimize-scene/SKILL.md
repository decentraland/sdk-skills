---
name: optimize-scene
description: "Optimize Decentraland scene performance and fit scene limits — per-parcel and mobile limit tables, draw calls and materials, reuse vs merge of models, object pooling, LOD, textures, per-tick component writes and system throttling, asset preloading, a low-FPS prompt that opens the player's settings. Use when the user wants to fix lag or load time, check or reduce triangle/entity/material counts, fit a scene to mobile, or help players on slow machines."
---

# Optimizing Decentraland Scenes

This skill covers client FPS, rendering, load time and scene limits. For a deployed authoritative multiplayer scene's **server** CPU or memory, use the **authoritative-server** skill, which must also be installed, and read its `references/scene-insights.md` before changing code: the rendering budgets here do not diagnose it.

| Task | Read |
| --- | --- |
| Shrink a GLB, join meshes, resize or atlas textures | `{baseDir}/references/heavy-models-and-textures.md` |
| More lights or emitters than a phone allows | `{baseDir}/references/mobile-effects-budget.md` |
| Preload assets, or a preload that did not help or never finished | `{baseDir}/references/asset-preloading.md` |
| Models load unoptimized in preview, a `fontSrc` font shows its fallback, the converter is stuck | `{baseDir}/references/local-asset-bundles.md` |
| Find which system slows the tick | `{baseDir}/references/system-profiler.md` |
| Help players on slow machines | `{baseDir}/references/low-fps-settings-prompt.md` |

## Scene Limits (Per Parcel Count)

`n` = parcel count.

| Resource | Formula | 1 parcel | 2 parcels | 3 parcels | 4 parcels | 6 parcels | 9 parcels | 16 parcels | 20 parcels |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **Triangles** | n x 10,000 | 10,000 | 20,000 | 30,000 | 40,000 | 60,000 | 90,000 | 160,000 | 200,000 |
| **Entities** | n x 200 | 200 | 400 | 600 | 800 | 1,200 | 1,800 | 3,200 | 4,000 |
| **Physics bodies** | n x 300 | 300 | 600 | 900 | 1,200 | 1,800 | 2,700 | 4,800 | 6,000 |
| **Materials** | log2(n+1) x 20 | 20 | 31 | 40 | 46 | 56 | 66 | 81 | 87 |
| **Textures** | log2(n+1) x 10 | 10 | 15 | 20 | 23 | 28 | 33 | 40 | 43 |
| **Height, Genesis City** | log2(n+1) x 20 m | 20 m | 31 m | 40 m | 46 m | 56 m | 66 m | 81 m | 87 m |

- **Size limit: 100×100 parcels per scene**, so `n` never exceeds 10,000 (**sdk-scenes** → *Size cap*).
- **Height limit: by parcel count in Genesis City (table row above), a flat 330 m in Worlds.** The desktop Explorer cuts whatever rises above it: materials, colliders and text. **The local preview always uses 330 m**, so a tower that looks right there is cut once published to LAND: compute the limit before building tall. In a World, anything above ~200 m may suffer multiplayer sync issues, so keep gameplay-relevant and networked content below that.
- **Read the Materials row as a memory signal**, not a count of authored materials (see *Repeated Models*).
- **File limits (Genesis City):** 15 MB per parcel, 300 MB max total, 200 files per parcel, 50 MB max per individual file. A World's size limit comes from its server (**deploy-worlds**). They count only what is uploaded, so exclude working files (Blender/FBX sources, drafts, concept art, docs) in `.dclignore` (**deploy-scene**): they are often the bulk of a project's size.
- **The file limits block the deploy and the height limit cuts geometry; the other limits can be exceeded.** Going over costs performance, but if the user tests the scene and finds it good enough, it is ok to publish.

## Mobile Scene Limits

A **separate**, flat set of limits applies on the mobile client: it does **not** scale with parcel count. Above a **soft** value the mobile performance panel warns; above a **hard** value it turns red, but the scene still loaded in every case observed. Treat the hard values as the target, not as a predictable load failure, never predict a mobile result from desktop counts, and confirm on a phone.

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

- **Lights and particles count what is *authored*, not what the engine runs.** The runtime budgets (at most 8 nearest lights on High, none on Very Low; particles clamped at 5,000 per emitter and 50,000 per scene) do not make an over-authored scene cheap. See **lighting-environment** and **particle-system**.
- **A scene with more effects than the phone budget** (a light per torch, an emitter per hazard) keeps them as data and gives the real components only to the nearest few: `{baseDir}/references/mobile-effects-budget.md`.
- **The panel counts everything loaded.** Hiding with `VisibilityComponent` lowers draw calls for what is in view, not materials or triangles.

**Measure on a real phone:** Creator Hub **Play Options** > **Show QR Code for Mobile**, then open the **Scene Limits Preview** (monitor-with-red-stats icon, top right) on the phone. Target **Performance > 90% on the High profile** on a mid-spec device.

- The panel exists **only in the preview**, not in a published scene.
- Readings move with the device's frame target and the moment: take each reading twice before acting on it.
- The preview serves files from your PC, so it can't show download time: time cold loads (cache cleared) on the published scene.

## Entity Count Optimization

### Reuse Entities

When the scene spawns and removes instances dynamically, pool them instead of calling `engine.addEntity()` each time.

```typescript
const ActiveBullet = engine.defineComponent('ActiveBullet', {}) // on the entity while the bullet is in use
const bulletPool: Entity[] = []

function getBullet(): Entity {
	let bullet = bulletPool.find((e) => !ActiveBullet.has(e))
	if (bullet === undefined) {
		bullet = engine.addEntity()
		bulletPool.push(bullet)
	}
	ActiveBullet.create(bullet) // to release it: ActiveBullet.deleteFrom(bullet)
	return bullet
}
```

**Pools of items that show different models are keyed by model** (`Map<string, Entity[]>` by `src`). Each entity keeps its `GltfContainer` for life; hide it (`VisibilityComponent`) and reparent it on reuse.

- Changing `src` on a pooled entity shows nothing until the new model loads: the hitch you pooled to avoid.
- Grow each model's list lazily, and cap transient visuals per model (about 3). Past the cap, skip the visual rather than swapping a model on a busy entity.
- Reset per-use state on release (**animations-tweens** → *Return a pooled model with every state `playing: false`*).

### Remove Unused Entities

- `engine.removeEntity(entity)` returns `false`, and leaves the components untouched, for a renderer-reserved entity (avatar range).
- `engine.removeEntityWithChildren(root)` walks `Transform.parent` links from the root's own `Transform`. **A root with no `Transform` (an `AvatarAttach` holder, a pure grouping entity) is a no-op**: neither it nor its children are removed. Give every grouping root a `Transform`, even an empty one.
- Remove an emitter or rig with `removeEntityWithChildren`, not `removeEntity`, or its child entities leak.
- An entity count that keeps climbing is a leak: usually a system that creates entities or components without a guard.

## Repeated Models (Reuse vs Merge)

For repeated content (lamp posts, chairs, trees, fences), **default to one entity per copy, all pointing at the same `.glb`.** The engine dedups by source, session-wide: one download, one asset-bundle conversion, one copy of the meshes and textures in memory. Near-identical files (`lampPost_01.glb`, `lampPost_02.glb`, …) are each downloaded and stored.

**Reuse does NOT save draw calls.** Scene content gets no static batching, dynamic batching or GPU instancing, so draw count is fixed at author time: rendered objects × their material slots.

| Approach | Downloads | Meshes + textures | Renderers | Materials | Culling | Movable/clickable |
| --- | --- | --- | --- | --- | --- | --- |
| N entities, 1 shared `.glb` | 1 | 1 copy | N | N × slots | Per object | Yes |
| 1 `.glb`, N separate objects inside | 1 | 1 copy | N | N × slots | Per object | No |
| 1 `.glb`, meshes joined in Blender | 1 | Geometry duplicated | 1 | 1 × slots | All-or-nothing | No |

- **Recommend joining copies only when** they are many small props, always co-visible in one spot, never interactive, AND a measurement showed renderer count is the bottleneck. It costs file size, memory and per-object culling.
- **Middle ground for scattered props: one `.glb` per cluster** (a street block, a room's furniture), small enough for culling to help.
- **Reuse does not reduce the desktop material count either**: the client makes a material per renderer, sharing textures and shader variants, so it is a small memory cost, not a frame-time one. **Never recommend material dedup as a frame-time fix without checking `shaderVariants` first.**
- **On mobile, create one `Material` per look and reuse it.** The mobile panel counted copies of one model file as sharing materials, but counted each `Material` created in code, identical ones included [UNVERIFIED beyond one device].
- **Spawning many copies at once?** Preload first (*Asset Preloading*). Building the copies is still ~90% of a burst's cost, so a large burst can cost a frame.
- **One huge model is worse than many small ones for load smoothness.** Asset creation is spread across frames, but a single enormous model lands in one frame and is far more likely to cause a visible hiccup.

## Triangle Count Optimization

### Use Lower-Poly Models

- Small props: 100-500 triangles
- Medium objects: 500-1,500 triangles
- Large buildings: 1,500-5,000 triangles
- Hero pieces: up to 10,000 triangles

For simple shapes, `MeshRenderer` primitives are lighter than a `.glb`. Ground sculpted with the Creator Hub's terrain tool: lower its mesh detail, grass budget and scatter density in the tool, not the generated GLBs (**add-3d-models** → `references/terrain-tool.md` → Cost).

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
- **A hidden model is still loaded**: `VisibilityComponent` cuts draw calls, not memory. Load an expensive variant only when content needs it. **Its colliders stay active too** (**advanced-rendering** → *VisibilityComponent*).
- To unload a zone's models but keep its entities, transforms and handlers, `GltfContainer.deleteFrom(entity)` and later `GltfContainer.createOrReplace(entity, saved)`. Parking a model below ground unloads nothing.

## Fix Heavy Models in Blender

When the stats point at specific models (tens of thousands of triangles, 2048+ textures, many draw calls), fix the asset by driving Blender rather than compensating in SDK code. **Read `{baseDir}/references/heavy-models-and-textures.md` first**: it lists the edits worth making and the ones that silently break a model.

Quick non-Blender pass: compress and strip a GLB, for every client. Draco stays off because the mobile app cannot decode it: such a model is silently missing in every mobile preview (**add-3d-models** → *Model Best Practices*):

```bash
npx @gltf-transform/cli optimize input.glb output.glb --compress false --instance false --palette false --flatten false --join false --simplify false
```

The other flags stop `optimize` from flattening, joining and simplifying the model, which can break `GltfNodeModifiers` paths and merge `_collider` meshes. It still merges duplicate meshes and materials, and removes empty leaf nodes and unused vertex attributes. Add `--prune false` for a model with empty socket nodes, or one whose texture or normal map is set from code (it needs its UVs and tangents).

## Texture Optimization

- **Power-of-two dimensions, 1024x1024 at most**, not necessarily square (512x1024 is fine). Use 512x512 for most objects and props, 1024x1024 for walls, floors and hero pieces, 256x256 for UI icons (512 at most).
- The asset-bundle converter caps the longest side at **1024 for Windows and Mac and 512 for WebGL**, so anything larger only adds file size. Exception: a World sky image, up to 4096x2048 (**lighting-environment** → `references/sky-sun-fog.md` → *Skybox: sky texture*).
- **The Creator Hub's import dialog resizes** only a model's PNG and JPEG textures. Resize yourself: files copied into `assets/` by hand or by an agent, WebP textures, and images imported on their own.
- `.png` for transparency, `.jpg` for photos and opaque textures, WebP where possible. This cuts download and deploy size only: the desktop converter re-encodes every texture.
- **Same texture URL = one texture in memory.** Point every material at one shared file instead of duplicating it. It saves memory, not draw calls or the material count (*Repeated Models*).
- Atlases, sizing by texel density and recompression: `{baseDir}/references/heavy-models-and-textures.md` → *Textures*.
- **Minimize transparency**: it adds draw calls and sorting issues. Prefer alpha cutout to blend.

**Back-face culling is always on.** The Explorer forces it on every scene GLB material, whatever the model was exported with (glTF `doubleSided` has no effect), and nothing in SDK code changes it. Keep it enabled in your 3D tool so the viewport shows what the Explorer will draw. For a surface that must be visible from both sides (a leaf plane, a thin wall), duplicate its faces with reversed winding (**add-3d-models** → *Single-sided models*).

**Colliders:** remove them from decorations nobody touches; each counts as a physics body.

## System Optimization

### Write Components Only When the Value Changes

| Call | Cost on the next tick |
| --- | --- |
| `get`, `getOrNull`, `has` | Nothing |
| `getMutable`, `getMutableOrNull`, `getOrCreateMutable` | The component is serialized and compared with the last bytes sent; a message goes out only if they differ (older SDKs sent one on every call) |
| `createOrReplace`, and helpers built on it: `MeshRenderer.setBox/setPlane/…`, `Material.setPbrMaterial/setBasicMaterial`, `GltfNodeModifiers.createOrReplace` | Always sent, even with identical values, and the renderer applies it again |

So in per-frame code:

- **Read with `get` / `getOrNull`**, never with a mutable getter. That includes engine-written components such as `PrimaryPointerInfo` on `engine.RootEntity`.
- **Compare, then write.** Keep the last value you wrote (frame index, colour, text) and skip the call when it has not changed: a sprite-sheet animation calls `setPlane` only when the frame changes; a fade steps a few times per second instead of rebuilding a material every frame.
- **Quantise continuous values** to what a player can perceive (a volume in 0.02 steps), and let idle things write nothing.
- **Delete one-shot tweens** on `tweenSystem.tweenCompleted(entity)` and write the end value yourself: a finished `Tween` still costs a serialization every tick while it stays on the entity (**animations-tweens**).

### Read a shared list once per tick

When many call sites ask for the same derived view of synced state ("my player", "all combatants"), each `engine.getEntitiesWith(...)` walk and copy adds up. Build the view once per tick and serve every caller from it:

- A system at a priority above all others (`Number.MAX_SAFE_INTEGER - 1`) bumps a tick counter; the lookup rebuilds its cached list and `Map` only when the counter has moved.
- Safe only for components the client never writes during the tick (server-written synced state).
- Hand callers read-only views, or copies when they sort or mutate.

### Throttle Expensive Operations

Accumulate `dt` and return early until the interval has passed, as in the LOD sample. Reuse constant vectors instead of creating them in per-frame code, and query with the most specific components.

### Remove Systems When Not Needed

A system gated by `if (!enabled) return` still runs every frame: remove it in the feature's teardown, as you remove its entities. For delays use `timers.setTimeout`, never a system per timeout (**scene-runtime**).

- `engine.removeSystem` takes the function or a name. The name defaults to `fn.name`, which is empty for an inline arrow, so keep the reference or pass a name (`engine.addSystem(fn, undefined, 'fx-rain')`). Adding the same function twice throws.
- **From inside a system or an SDK callback** (pointer event, trigger, raycast, tween end), defer the removal: `timers.setTimeout(() => engine.removeSystem(systemFn), 0)`. Removing a system while systems run makes the next one skip that tick (**scene-runtime** → *Adding and removing systems mid-tick*).

**One shared system per effect family, added on first use and removed when idle**, instead of one system per instance:

```typescript
import { engine, timers } from '@dcl/sdk/ecs'

const active: Puff[] = []
let registered = false // the real registration: a puff spawned before the deferred removal keeps the system

export function spawnPuff(puff: Puff) {
	active.push(puff)
	if (!registered) { engine.addSystem(puffSystem, undefined, 'puffs'); registered = true }
}

function puffSystem(dt: number) {
	for (const p of active) updatePuff(p, dt)
	for (let i = active.length - 1; i >= 0; i--) if (active[i].done) active.splice(i, 1)
	if (active.length === 0) timers.setTimeout(() => {
		if (active.length === 0 && registered) { engine.removeSystem('puffs'); registered = false }
	}, 0)
}
```

### Activity gates

Run an area's systems, tweens, particles and sounds only while the player is near it.

- One throttled check per area (every 0.5 s, horizontal distance) switches it on inside an `activeRadius` and off only beyond a larger `inactiveRadius`, so standing on the edge does not flicker it. Two `TriggerArea`s do the same without polling: enter on the inner one, exit on the outer one.
- An optional `isBusy()` holds it on while the player is mid-action there (carrying an item, playing a round).
- On switch-off, put half-done state away (return a carried item, reset the round) so nothing follows the player around the scene.

## Asset Preloading (AssetLoad Component)

Preload assets that appear later (on interaction, in a spawn burst) with `AssetLoad`, so they display immediately. It does not load anything faster, it only starts earlier: begin a few seconds or more before the asset is needed. Assets used at startup need no preload.

- **At most 40 paths per `AssetLoad` entity**: past about 50 the loading-state callback silently stops firing.
- **Never gate gameplay on every asset reaching `FINISHED`**: start anyway on a timeout.
- On desktop, preloading an image does not help `Material`, `ParticleSystem` or UI textures.

Read `{baseDir}/references/asset-preloading.md` before writing one: API, batching recipe, `LoadingState` values and caveats.

## Local Asset Bundle Preview

The Desktop Explorer converts every local scene's `.gltf`/`.glb` models and `.ttf` fonts to asset bundles on your machine, on every `npm run start` or Creator Hub Play, with no flag (not in Bevy Web). It reproduces the server-side conversion that runs after every publish (**deploy-scene**), so it catches missing textures and broken models before publishing.

- **Read the AB panel of the Explorer's debug menu before publishing**, especially before live events: it shows progress and a verdict per file.
- The first run on a heavy scene takes minutes and holds scene loading; later runs reconvert only new or changed files.
- A failure falls back to raw GLTFs and the built-in font. When models load unoptimized or a `fontSrc` font shows its fallback, check the AB panel, then read `{baseDir}/references/local-asset-bundles.md`.
- To preview raw GLTFs on purpose: `npm run start -- -- --lsd-raw-gltf`, or the Creator Hub's **Load Raw GLTFs** (**create-scene** → `references/preview-options.md`).

## Loading Time Optimization

- **Models in the composite are fetched before your code runs.** If code swaps or deletes a composite model at start, the original is still requested first. Put the final model in the composite instead (**add-3d-models**).
- **Measure before restructuring the load.** Time a cold load of the published scene before and after each change. On one phone cold load tracked the *number* of models rather than their bytes, and loading distant groups later gave no gain there while causing visible pop-in on desktop.

### Loading Areas for Large Scenes

**Rooms with walls** (a furnished multi-room building): spawn each interior from a `TriggerArea` on `ColliderLayer.CL_PLAYER`, on enter, and unload it on exit (`triggerAreaEventsSystem.onTriggerEnter` / `onTriggerExit`).

- Make `loadInterior()` return one disposer that undoes everything it created (entities via `removeEntityWithChildren`, pointer and trigger callbacks, systems, timer ids from `timers.setTimeout`), and call it from the exit handler.
- `removeEntity` cancels nothing: a timer started during the load still fires after the unload unless the disposer clears it or the callback checks that its entity still exists.

**Thousands of placed items across a big World** (an open track, forest or city): stream by distance. Creating thousands of GLBs in `main()` stalls the scene for many seconds. Keep the placements as data, bucketed on a grid, and run a system a few times a second that:

- creates the items within an inner radius of the player and removes those past a larger outer radius (the gap stops items flickering at the edge);
- changes at most a fixed number per run, nearest first, so a teleport spreads its work over several frames.

## Scene Statistics Monitoring

In the preview, the stats icon (top right) opens the scene's counts against its limits; a value close to its limit turns orange. The bug icon opens the debug panel with FPS and memory.

- **FPS below 30**: check draw calls and system execution time.
- **Draw calls above 300 (1 parcel)**: atlas and reduce transparency to cut material slots per object, and render fewer objects (*Repeated Models*).
- **Find what limits the frame before promising FPS.** Draw calls, textures and colliders cost CPU, memory and download; cutting them does not move FPS on a frame limited elsewhere.
- **Scene JavaScript limits the tick:** time each system with the wrapper in `{baseDir}/references/system-profiler.md`.

### Comparing two builds

A single FPS reading proves nothing: identical runs at one position can differ by more than 10 FPS. To compare build A with build B:

- Run A, B, A, B, restarting the client before each run; repeating one build only shows its own spread, and alternating cancels drift (warm caches, other apps).
- Fix the camera poses, window size and quality settings; sample each pose for about 10 s.
- Discard a sample that contains a frame over ~500 ms or a scene tick rate far below normal: it measured a stall, not the build.
- Measure with asset bundles, the desktop preview's default: raw GLTFs load textures at full size and give collider-only pieces renderers.

## Low-FPS settings prompt

A well-optimized scene can still run slowly on low-end hardware or with graphics settings set too high. Detect it from code and offer the player a button that opens the Explorer's settings panel. Rules and code: `{baseDir}/references/low-fps-settings-prompt.md`. **Measure the Explorer's frames (`EngineInfo.frameNumber` over `totalRuntime`), never your own system ticks**: a scene the player is not standing in ticks more slowly.

## Example scenes

- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/0,2-cube-wave-32x32: ~961 cubes on one parcel, all moved every frame from one query. Shows that a per-frame query over hundreds of entities is fine and that the entity limit can be exceeded.
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/73,-2-dbmonster: UI stress test. The UI render function re-runs every frame, so heavy allocation in `.tsx` is a real cost.
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/88,-12-asset-load: `AssetLoad` with the per-asset state callback.
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/94,-10-gltf-reuse-vs-merge: benchmark of reuse, duplicate files and a merged `.glb`, with preloading and collision-mask tuning for burst spawning.

## Cross-References

- **deploy-scene** — post-publish asset bundle conversion timing, troubleshooting, `/detectabs` command
- **add-3d-models** — model loading, colliders, file organization, and driving Blender to fix or author models (`references/blender-authoring.md`)
- **advanced-rendering** — texture modes, material reuse and `VisibilityComponent`
- **scene-runtime** — `EngineInfo.sceneHidden` to pause expensive systems while the loading screen covers the scene
