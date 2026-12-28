# Performance & content-budget debugging reference

Three read-only tools close a measurement loop: **what the scene contains** (`get_scene_content_stats`), **which assets that content comes from** (`get_scene_content_breakdown`), and **the frame rate a viewpoint actually produces** (`get_performance_stats`). None touches shared profiler state.

Collection is **on demand**, so the first call after a while takes up to a second, or several at low FPS (10 s timeout). Walking into a new scene resets the numbers.

## `get_scene_content_stats` — is the scene within budget?

Returns the whole-scene counts, with the documented per-parcel soft-limit cap beside `entities`, `triangles`, `bodies` (renderers) and `textures`. Start here: it tells you *which* budget is tight, then the breakdown tells you *who's* responsible.

- `materials` has no cap on purpose (*Interpreting the counts*).
- `textures` includes the scene UI's backgrounds, and `uiTextures` names that share; the deploy-time limit counts UI texture files too, so budget them together.
- `fresh: false` means the pass timed out and the values are stale: re-call.

## `get_scene_content_breakdown` — which assets to optimize

Groups rendered content by **source model**, one entry per GLTF `src` plus one aggregate row for primitive meshes. `sortBy` takes only `triangles` (default), `materials`, `shaderVariants`, `drawCalls` or `visibleTriangles`; the other caps have no breakdown.

- **The `visible*` columns are what THIS viewpoint pays for** (frustum + occlusion, shadow casters included), so **position the camera first** (`move_to` / `set_camera_pose` / `look_at`).
- **`renderers > 0` with `visibleRenderers: 0` from *every* viewpoint: check whether the mesh sits wholly outside the scene before blaming culling, materials or lighting.** The scene boundary clips geometry, so a mesh baked in world coordinates can vanish entirely with its triangles counted, no error in `get_scene_logs`, and nothing in the Creator Hub's `get_scene_metrics.entitiesOutOfBoundaries` (the entity's `Transform` is inside; only the *mesh* is outside). Check the GLB's bounds in DCL axes: **add-3d-models** → "RULE: Geometry baked in world coordinates".
- Read `instances` vs `renderers`: many instances of one source is an instancing story, one heavy source is a mesh-decimation story.

## `get_performance_stats` — the frame rate a viewpoint produces

**The call blocks for the whole `sampleSeconds` window**, so keep it short unless chasing intermittent hiccups. `hiccupFrames` counts frames over `hiccupThresholdMs` (50 ms, or twice the target frame time if that is longer); `minFps` is the worst single frame, what a user feels as a stutter. `sceneTick` is the scene's JS update rate, at most the render FPS (`null` when no scene is loaded or it hasn't ticked): a healthy render FPS with a `sceneTick` far under it points at scene script cost, not rendering.

## Interpreting the counts (say this to the user, don't just dump numbers)

- **`materials` counts live instances, not authored materials: never reconcile it against the model files.** The client instantiates every GLTF renderer's materials (11 authored can report 71), so only fewer renderers lower it.
- **Materials ≠ draw-call cost.** URP's SRP Batcher bins draws by **shader variant**, not by material, so judge per-frame draw-call risk by `shaderVariants`. A high material count with few variants is a **memory / texture** concern and a lost GPU-instancing opportunity (instancing needs identical materials), *not* a frame-time concern. Check `shaderVariants` before ever recommending material dedup as a performance fix.
- **`drawCallsEstimate` is pre-batching**: use it to rank sources against each other, never as an absolute GPU cost.
- **`shaderVariants` is a lower-bound proxy** for shader switches, since interleaved draws switch more often. A low count reliably proves material dedup won't buy frame time; a high one flags shader churn worth consolidating.
- **Caps are soft.** The documented per-parcel limits are warnings ("strong recommendations"), not enforced budgets — over a cap degrades performance but nothing is blocked.

## Scene Stats panel (human-visible, no MCP needed)

In a preview on the desktop client, a stats icon in the top-right corner opens a live panel with the same data `get_scene_content_stats` reads: triangles, entities, bodies and textures against their per-parcel limits (orange at 80%), plus plain counts. Point the user at it for a quick visual check.

## The measurement loop

**Correlate** content with measured frame rate before prescribing an optimization:

1. `get_scene_content_stats` → find the tight budget (a capped metric near or over 100%, or a high `shaderVariants`).
2. Position the camera at the viewpoint in question, then `get_performance_stats` → confirm the frame rate is actually a problem *there*. A metric over its soft cap on a scene that holds 60 fps at every real vantage is not worth churning.
3. `get_scene_content_breakdown` `sortBy=visibleTriangles` (or the tight metric, if `sortBy` takes it) from that same viewpoint → name the sources that dominate what the camera pays for.
4. Recommend against the right lever: `visibleTriangles`-heavy → decimate/LOD or cull; high `materials` + low `shaderVariants` → texture-atlas / instance, not frame-time; high `shaderVariants` → consolidate shaders; heavy `instances` of one source → GPU instancing.

Sample from **retail camera modes** (`first_person` / `third_person`), not the free camera — that's the frame rate a player feels.
