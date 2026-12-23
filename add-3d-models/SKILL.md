---
name: add-3d-models
description: "Add 3D models (.glb/.gltf) to a Decentraland scene with GltfContainer: find free models in the OpenDCL and Creator Hub catalogs, set colliders and placement, or create/edit/optimize a model in Blender (CLI or Blender MCP). Use when adding, importing or finding models, fixing model colliders or placement, shaping hills or other natural ground (the Creator Hub's terrain tool), or when Blender MCP tools are present for model work. Materials → advanced-rendering; clips → animations-tweens; emotes → avatar-animations."
---

# Adding 3D Models to Decentraland Scenes

## Adding a model

1. **Choose the source** with the user: a free catalog model or a custom Blender model (RULE: New models — offer the catalog AND custom authoring in Blender). Natural ground in a scene open in the Creator Hub: suggest the editor's terrain tool first (`{baseDir}/references/terrain-tool.md`).
2. **Get the file** into the project: grep the catalogs and download (Free 3D Models — two catalogs), or export from Blender into `assets/Models/`.
3. **Weigh it**: file size (`ls -lh`) and its largest embedded texture (`npx @gltf-transform/cli inspect <file>.glb`, Textures table). A Genesis City scene gets 15 MB per parcel; a World draws on its owner's wallet budget, shared by all their Worlds (**deploy-worlds** → *Storage Budget*). Either way, a single model of several MB, or any embedded map over 1024 px (the converter downscales it anyway, and the raw file still counts), is fixed before it is placed: **optimize-scene** → *Texture Optimization* and *Scene Limits (Per Parcel Count)*.
4. **Audit its bounding box** in DCL axes and compute the safe placement zone (RULE: Check bounding boxes before placing models).
5. **Set the collider masks** from whether the GLB has `_collider` meshes (RULE: Always check for built-in colliders).
6. **Decide what its clips do**: add an `Animator` if the GLB has clips you want to control (RULE: Always check for animations).
7. **Place it**: through the Creator Hub MCP when the scene is open there, otherwise in `main.composite` for scene-load models or in code for runtime spawns (RULE: Use composite for initial models).

**Done when** you have reported the model's native dimensions, the chosen scale and position, and its resulting world-space bounding box against the scene bounds (RULE: Swapping a model `src`, step 5).

The RULE sections below are the reference for each step.

## RULE: Check bounding boxes before placing models

**A model's `Transform.position` is its local origin, not its visual extent.** Vegetation and large structural models often extend 6-12 m beyond their origin. A tree placed at x=2 can render at x=-10 — outside scene bounds and invisible.

**Before placing any GLB model, determine its actual world-space bounding box.** Raw accessor `min`/`max` values are NOT sufficient — many models have large node-level scales baked in. You **must** account for node transforms. Use the bounding box script in `{baseDir}/references/model-patterns.md`.

**The script prints glTF axes, and Decentraland negates X:** `dclMinX = -gltfMaxX`, `dclMaxX = -gltfMinX`; Y and Z carry over. A room laid out from unconverted glTF X extents gets wall gaps and shifted doorways.

Then compute the safe placement zone **in DCL axes**: `safeMinX = -dclMinX + edgeMargin (>=1m)`, `safeMaxX = sceneMaxX - dclMaxX - edgeMargin`, and the same for Z with the script's Z values. Place the origin only within the safe zone. **When bounding box is unknown**, use a conservative **12 m buffer from all edges** for trees/large foliage, or **3 m** for small props.

## RULE: Geometry baked in world coordinates — check the bounds in DCL axes, and probe the axes first

When placement is **baked into the mesh** (merged floor/wall chunks, a kitbashed layout exported as one GLB, anything positioned in Blender rather than by a `Transform`), a wrong axis guess puts the geometry outside the scene, where it is clipped silently while the entity's `Transform.position` still looks legal. Before baking the real thing, export an asymmetric probe and check it in-world. Symptom, probe workflow and the Blender → DCL mapping: `{baseDir}/references/blender-authoring.md` → Blender ↔ Decentraland axes.

The same mirror applies when **code places parts at offsets read from a Blender-authored kit** (a lever, a battery slot, a socket on a GLB): convert with `DCL = (-bx, bz, -by)` before writing the `Transform`, or the parts land mirrored in X (observed 2026-11, when the reference file was grepped rather than read). Read the axes section in full before placing.

**Building beside a placed model or on terrain.** When you author geometry in scene coordinates that must fit an existing entity (trim on a building, a roof over it), derive the mapping from that entity's `Transform` — rotation and **non-uniform** scale included (a building placed at scale `4 × 2 × 4` and rotated −90° about Y maps a point `(bx, by, bz)` of its imported Blender mesh to scene `(px + sz·by, py + sy·bz, pz − sx·bx)`) — and check it on one known point before building. For anything placed on uneven ground, raycast the terrain under several points of the footprint rather than assuming a height, and check what else is there: water (ground below the water surface is pond, even where it looks like bank from far away), paths, rocks (observed 2026-11: shrubs placed from a lawn plan stood in a pond for days).

## RULE: Account for model depth before neighboring entities

Two models don't overlap just because their origins are different. Always verify that `origin +/- extent` doesn't intersect any neighbor's bounding box. Pay special attention to deep arch/gateway models (can extend 14 m in +/-Z) and rotated models (rotating 90deg around Y swaps X and Z extents).

## RULE: Scale interiors up for the third-person camera

**This is the canonical copy of this guidance; other skills link here instead of repeating the numbers.** It is design guidance from practice (Decentraland staff feedback after walking a scene in the Explorer, 2026-10-08), not an engine constant.

Decentraland is mostly played in the default third-person camera, which sits **behind and above** the avatar. Interiors therefore feel much smaller on screen than their real-world dimensions suggest: the camera crowds the ceiling, the avatar fills the frame, and ordinary rooms read as corridors. **Do not build rooms at realistic scale.** Give the envelope roughly **1.5× to 2× real headroom**. The headroom is for the camera: where a `CameraModeArea` forces first person (**camera-control**), it does not apply inside that area, but the avatar, collider, step and slope limits below still do. Everywhere else players start in third person and switch freely, so size for third person:

| Element | Real-world | Build it at |
| --- | --- | --- |
| Ceiling height | 2.5–3 m | **5–6 m** |
| Doorway / opening on a main route | ~2.1 m × 0.9 m | **~4 m tall, ≥3 m wide** |
| Corridor width | 1.2–1.8 m | **4 m+** |
| Any gap the avatar must walk through | — | **≥1.2 m clear** |
| Stairs | ~0.18 m rise × 0.28 m tread | **rise ≤ 0.25 m** (hard limit ~0.4 m), tread ≥ 0.3 m, width as a corridor |
| Ramps | — | **≤ 30°** for easy walking (hard limit 46°) |

**What these numbers are sized against** (desktop Unity Explorer: source values from `unity-explorer` `origin/dev`, limits measured by walking the avatar in a test scene, 2026-10-27; the mobile client approximates them, see **player-physics**):

- **Avatar:** the base body is **~1.90 m** to the top of the head and ~0.61 m across the shoulders (measured in `Avatar_File.blend`, both body shapes; hair and hats add height).
- **Collider:** a `CharacterController` capsule, 0.3 m radius (0.6 m wide), skin width 0.08 m (`Character/CharacterObject/CharacterObject.prefab`). Measured: a beam whose underside is **1.80 m** above the floor stops the avatar; at **1.85 m** it passes and the beam grazes the hair. So the collider reaches roughly head height; don't count on a gap between them. Anything walked under needs **≥ 2.0 m** clear (more with the oversized style above), and a low beam also pulls the camera in (below).
- **Steps:** `StepOffset` is 0.35 m (`CharacterMotion/Settings/CharacterControllerSettings.asset`, applied every frame by `ApplySlopeModifier`), but with the skin width the avatar measurably walks up a **0.40 m** ledge and is stopped by **0.45 m**. Anything higher needs a jump, so a rise above ~0.4 m becomes a jump puzzle.
- **Slopes:** `slopeLimit` is **46°**. Measured: 30°, 40° and 44° ramps are walkable, and a 48° ramp stops the avatar at its foot. Steeper surfaces count as steep slopes and the avatar slides off them (`ApplyEdgeSlip`).
- **Camera:** the third-person camera orbits **~4.5 m** from a point about **2 m above the player's feet** (middle rig of `CharacterCamera/Character Camera.prefab`, 60° FOV). Measured in open ground it sits ~4.4 m behind the player horizontally and 2.2–3.2 m above the feet, depending on pitch. Its obstacle avoidance **pulls the camera forward** whenever a wall or ceiling comes between it and the avatar. That is the cramped feeling. Measured: a wall 2.35 m behind the player pulled the camera in to 2.15 m, and under a 1.85 m beam the camera dropped to ~1.9 m height, 0.4 m behind the player. With less than ~4.5 m of room behind the player, the camera jumps in close. Rooms where players turn around therefore read best at **~9 m across or more** (twice the orbit radius). This figure is derived from the camera rig, not from a playtest.

The ceiling, doorway and corridor rows are staff design guidance, not engine limits. The stair and ramp targets are comfort margins chosen under the engine limits; only the "hard limit" values come from the engine.

- **Keep hand-scale props near human scale.** Chairs, desks, counters, railings, screens and signage stay roughly life-size, so the avatar still reads as a person in the room. Scaling the furniture with the envelope just rebuilds the cramped feeling one size larger: grow the *room*, not its contents.
- **This applies when scaling a catalog model too.** The model-swap audit below picks `scale` from native size; for architecture the target is the oversized figure, not the realistic one.
- **Plan floor area with these numbers.** Oversized rooms change how much parcel area a floorplan needs, so apply them when computing bounds (see **composites** Step 0), not after placing.
- **Judge it from the retail camera, never from a free camera or the editor viewport.** Those views flatter interiors because they can sit outside the geometry. Walk the route in `third_person` and screenshot from there (**unity-explorer-mcp**). If the camera clips the ceiling or the avatar's head crowds the top of the frame, the room is too short.
- **Walk every opening before detail work.** Export the greybox and walk the avatar through each doorway with production collider settings: opening width and height, no collider on thresholds or crosspieces, and faces readable from both sides. The transformed-bounds audit only proves the model sits inside the parcels, not that the player can get in — a 0.58 m chapel door with a colliding crosspiece passed every headless check and blocked the owner in-world (2026-10).

*Observed, same session:* a first interior shell built at near-realistic heights (4 m ceilings, 2.8 m doorways, a 2.2 m aircraft cabin, a 2.6 m jet bridge) read cramped in third person, and the creator asked for more headroom. A 0.75 m clear metal-detector arch needed near-exact alignment before the avatar would pass through it at all.

## RULE: Single-sided models — orient the rendered face toward players

Scene GLBs render single-sided: the Explorer culls back faces on all of them, whatever the material says (next paragraph). On a flat model such as a sign or poster, the rendered face is typically toward local **-Z**. Y rotation transforms facing: 0deg -> south, 90deg -> east, 180deg -> north, 270deg -> west. When players approach from both sides, add a second copy rotated 180deg. Prefer double-sided geometry for elements visible from all angles.

**"Double-sided" means geometry, not the material flag.** The Explorer currently forces back-face culling on scene GLB materials, so `doubleSided: true` has no effect: its material loader honours the flag, then overrides it to cull back faces while the remote feature flag `alfa-force-backface-culling` is on, which it is in production (observed 2026-11 on several models: bird wings vanished by view angle, roof trim and lantern legs disappeared from behind, open tube ends showed their hollow insides). If that flag is ever turned off, the material flag would work again; duplicated geometry works either way. Anything seen from both sides — cards, leaves, wings, paper, trim, open ends — needs each face duplicated with reversed winding. In Blender, give the copy its **own vertices**: a face built on the exact vertex set of an existing face is merged away by mesh validation, so the copy silently vanishes (seen as a triangle count that did not double). Check thin geometry in the Explorer from several angles; Blender's viewport hides the problem.

Decentraland uses a **Y-up** coordinate system — test model orientation after import: a model exported Z-up (common from Blender) loads tipped over and must be re-exported with "Y Up".

## RULE: Text labels must be in open air — no occlusion by geometry

Keep labels near models clear of solid geometry: **advanced-rendering** → *TextShape (3D Text)*.

## RULE: Use composite for initial models

Put the **final** model in the composite. If code replaces or deletes a composite model at start, the client has already requested the original: the composite loads before scene code runs, so a placeholder swapped on the first tick still costs its download.

Models present at scene load go in `assets/scene/main.composite`, a whole level baked into one or a few GLBs included, through the Creator Hub MCP when the scene is open there; only models spawned at runtime go in TypeScript (**sdk-scenes** → *CRITICAL RULE — Composite-first scene authoring*). To add behavior to a composite model, fetch it by name or tag (`{baseDir}/../composites/composite-reference.md` → Referencing Composite Entities from Code).

Through the MCP (**creator-hub-mcp**): `search_catalog` + `place_smart_item` for a catalog item (the catalog covers static items as well as Smart Items and downloads the files for you), or `create_entity` + `set_component` `Transform` + `set_component` `core::GltfContainer` for a GLB you placed under `assets/Models/` (`create_entities` for several). The bounding-box, collider-mask, and Animator rules in this skill apply either way.

## RULE: Swapping a model `src` requires fresh Transform — never inherit scale/position

When you change the `src` of an existing `GltfContainer` (in a composite, in code, or via builder asset replacement), the entity's existing `Transform.scale`, `Transform.position`, and often `rotation` were tuned for the **previous model's native dimensions and pivot**. They are almost never correct for the new model — applying them blindly can produce buildings that overshoot scene bounds, props at wrong heights, or models visibly shifted from where the user expected them.

Treat every model swap as fresh placement:

1. **Look up the new GLB's native bounding box** — use the bounding box script in `{baseDir}/references/model-patterns.md` (raw accessor `min`/`max` is not sufficient; node-level scale/translation must be applied).
2. **Recompute `scale`** so the world-space size (native size × scale) is sensible for the role. Do not carry over the previous entity's scale — it was calibrated against a different native size.
3. **Verify pivot location.** Many architecture/building GLBs have pivots at a corner (e.g. `(0,0,0)` at one base corner), not the center. Two models with the same `position` but different pivots will visually shift after the swap.
4. **Verify the resulting world-space bounding box stays inside scene bounds.** Each parcel is 16 × 16 m horizontally; max height is **330 m** for every scene regardless of parcel count (anything above ~200 m may suffer multiplayer sync issues — see `{baseDir}/../optimize-scene/SKILL.md`). Compute `position +/- bbox` against scene `[0, maxX] × [0, maxZ]` and `y <= 330`.
5. **State the audit explicitly.** After a swap, the agent must report: native dimensions of the new GLB, chosen scale, chosen position, and the resulting world-space bounding box vs. scene bounds. Do not silently keep the prior Transform.

This applies equally to code (`GltfContainer.createOrReplace(entity, { src: '...' })` while leaving Transform untouched) and to composite edits where only the `core::GltfContainer.data["<id>"].json.src` was modified.

**Runtime swap mechanics**: to change a model in place, mutate the field directly — `GltfContainer.getMutable(entity).src = newSrc` — the engine reloads the GLB on the same entity, and nothing shows there until the new model has loaded. For a look that must change instantly and often (a creature that transforms, an on/off prop), keep both models as child entities and toggle `VisibilityComponent` instead (a hidden model keeps its colliders: **advanced-rendering** → *VisibilityComponent*). A pool whose entities take turns showing different models swaps entities, not `src`: one entity per model file (**optimize-scene** → *Reuse Entities*). Other `GltfContainer` fields (e.g. `visibleMeshesCollisionMask`) can also be mutated live the same way. Reusing the Transform is only safe when the two models share the same native size and pivot; otherwise re-audit per the steps above.

**After a `src` swap, write the collision masks only once the new model has loaded.** When `src` changes, the Explorer starts loading the new model without copying `visibleMeshesCollisionMask` / `invisibleMeshesCollisionMask` from the component, then builds the new model's colliders with the old model's masks. A mask written in the same tick as the swap (`getMutable(e).src = …` followed by a mask write, or one `createOrReplace` with both) is dropped. Example: an old door with `_collider` meshes kept `visibleMeshesCollisionMask = 0`; the new model needs `CL_POINTER` on its visible meshes, so after the swap it has no pointer collider and stops responding to clicks (observed once, 2026-11, on a sliding door; this mechanism is read from the Explorer source and matches the symptom, but was not reproduced in isolation). Writing the mask a tick or two later is not a reliable fix: the Explorer's loading systems can skip frames, so a `src` change and a mask change made in separate ticks can still arrive together, and the mask is lost (read from the Explorer source, not reproduced). Two safe patterns:

- Swap `src`, wait until `GltfContainerLoadingState` reaches `LoadingState.FINISHED`, then write the masks. Writing the same mask values again also works, because the Explorer compares against the stale value.
- Fallback where clicks matter: keep the original model (and its colliders) on the entity and add the new look as a child entity instead of swapping `src`.

## RULE: When editing an existing composite, register new entities in `inspector::Nodes`

Hand-editing a composite that already contains `inspector::Nodes` (only without the MCP, with the scene closed): every new model needs an `inspector::Nodes` entry, a `core-schema::Name` and an `inspector::TransformConfig`, or it renders in-world but is invisible in the Creator Hub entity tree. Procedure: `{baseDir}/../composites/composite-reference.md` → Editing an existing composite (edit mode).

## RULE: Parenting a model to the player

To make a model follow the player (held gun, torch, backpack), see **player-avatar** → Held items vs cosmetic items.

## RULE: Always check for animations

Before finalizing any entity with `GltfContainer`, check if the GLB contains animations. **If it has clips**, add an `Animator` naming the clip to play; without one the renderer autoplays a clip of its own choosing (**animations-tweens** → Which clip plays). **If no animations**, omit `Animator`.

**After every Blender export of an animated model, parse the GLB's `animations`** (read the JSON chunk as in the scripts in `{baseDir}/references/model-patterns.md`):

- **Count the clips.** Motion on several objects exports as one clip per object by default, and without an `Animator` only one of them autoplays: one part spins, the rest stand still, though all move in Blender (observed 2026-11). Merge them into one clip (`{baseDir}/references/blender-patterns.md` → *One clip from a model animated as many objects*) or play every clip from an `Animator`.
- **Check every channel's `target.path`.** Node `translation` / `rotation` / `scale` and morph `weights` play. A material animation (a Mapping node's UV offset, a colour) exports as a `pointer` channel (`KHR_animation_pointer`), which the desktop Explorer's glTF importer skips with a warning (decentraland/unity-gltf `GltfImport.cs`, `AnimationChannel.Path.Pointer`): the clip exists, nothing moves, no scene error (observed 2026-11 on a portal swirl). Re-key the motion on an object's transform, or scroll the texture from code (**animations-tweens** → `Tween.setTextureMove`).

## RULE: Following a bone or node of an animated model

A scene cannot read where a bone or child node of a `GltfContainer` model is: the renderer animates it and reports nothing back. To make a hitbox, muzzle flash, weak spot or held prop follow a hand or a head through an animation, **bake a socket table offline**: sample the bones' world positions at every frame of every clip in Blender, write them to a generated TypeScript module, and interpolate it at the scene's own clip clock. Script and runtime code: `{baseDir}/references/bone-socket-table.md`.

**`GltfNode` (protocol component 1200) and `GltfNodeState` (1201) do nothing: never use them or rely on them.** The feature was designed and abandoned. `@dcl/sdk/ecs` does not export them (`NON_EXPOSED_LIST` in js-sdk-toolchain `scripts/protocol-buffer-generation/index.ts`), the desktop client has no handler for them, and only the Bevy preview reacts, so a scene that defines them by hand can look right in that preview and do nothing for players. `GltfNodeModifiers` is a different, supported component (materials and shadows per node: **advanced-rendering**).

## RULE: Always check for built-in colliders

Check whether the GLB contains `_collider` meshes (mesh or node name includes `_collider`). Use the collider detection script in `{baseDir}/references/model-patterns.md`.

### Two standard patterns

**Model HAS `_collider` meshes**: `visibleMeshesCollisionMask: 0, invisibleMeshesCollisionMask: 3` (the protocol defaults)

**Model has NO `_collider` meshes**: `visibleMeshesCollisionMask: 3, invisibleMeshesCollisionMask: 0`

**Visible-mesh colliders cost the model's whole visible geometry.** Any visible layer other than none duplicates every visible triangle into the collider. Keep a non-zero `visibleMeshesCollisionMask` to models under **10,000 visible triangles**; above that the Creator Hub's GLTF panel warns (`VISIBLE_COLLIDER_TRIANGLE_LIMIT`, counting only nodes and meshes whose name does not contain `collider`). For a heavier model set the visible mask to `0` and collide on a simple `_collider` mesh (`{baseDir}/references/blender-authoring.md` → *RULE: No materials on collider meshes*) or an invisible primitive entity.

Choose the mask based on role:

| Role                    | visibleMeshesCollisionMask | Why                    |
| ----------------------- | -------------------------- | ---------------------- |
| Interactive (clicks)    | `3`                        | Physics + pointer      |
| Structural / decorative | `3`                        | Block walking + clicks |
| Clickable-only, no bulk | `1`                        | Detect clicks only     |
| Purely decorative       | `0`                        | No interaction         |

**Mixing masks works when you mean it.** The two collider sets are independent and coexist on one entity, each answering only the layers in its own mask. Pointer events land on whichever set carries `CL_POINTER` (`1`); a `CL_PHYSICS`-only (`2`) collider neither receives nor blocks clicks. `visible: 3, invisible: 2` gives clicks on the exact visible mesh while the `_collider` hull also blocks walking. `visible: 2, invisible: 3` makes clicks register only on the `_collider` shapes, so a click on visible geometry the hull does not cover does nothing — the usual cause of "some clicks miss" on a mixed setup.

## RULE: Always validate entity positions against parcel bounds

**Entities entirely outside scene parcels are not rendered** — no error shown; a model that straddles the boundary still renders the part that is inside. Each parcel is **16x16 m**. Valid range: `0 <= x <= 16 * parcelsWide`, `0 <= z <= 16 * parcelsDeep`, `y >= 0`.

**The clipping applies to the geometry, not to the entity's position.** A `Transform` sitting at a legal position does not save geometry that reaches outside the parcels — the portions outside are clipped silently, and the rest of the model stays visible. A mesh baked wholly outside therefore disappears completely. The Creator Hub's `entitiesOutOfBoundaries` misses it under the Bevy renderer (always empty there). See the world-coordinate rule above.

## Loading a 3D Model in TypeScript (dynamic entities only)

Use `GltfContainer.create(entity, { src: 'assets/Models/myModel.glb' })` for runtime-spawned entities. Place files in `assets/Models/`.

**Omit `Transform` fields you do not set** (`...(rot ? { rotation: rot } : {})`): an explicit `undefined` replaces the default and crashes the next serialization, far from the `create` call. Mechanism: `{baseDir}/../migrate-sdk6-to-sdk7/references/api-mapping.md` → Transforms & math.

### Asset folder conventions

- **Default** for models you download yourself: `assets/Models/`.
- **Legacy scenes** may already have models under `assets/scene/Models/` — that path still works; reuse it for any new models in those scenes instead of creating a parallel `assets/Models/` folder.
- **Creator Hub assets**: models imported directly through the Creator Hub UI land in `assets/Models/` (same as the standard path). Items from free DCL asset packs land in `assets/asset-packs/` and custom items in `assets/custom/`. Older scenes may also have user imports directly under `assets/scene/`. Reference these paths as-is, where they are.

Always check the scene's existing folders before deciding where to put a new model.

In a scene open in the Creator Hub, the user can also drag a `.glb` from the Local Assets tab onto the viewport to place it as a plain model (media files: **creator-hub-mcp**).

**The Hub's import dialog checks what a direct write into `assets/` does not.** It resizes a model's PNG/JPEG textures to the nearest power of two, 1024 at most, refuses a model that requires meshopt compression (*"Meshopt compression is not supported. Export the model without it."*), and asks before replacing a file. When you copy a model in yourself, do those three checks: step 3 above, `extensionsRequired` in `npx @gltf-transform/cli inspect`, and `ls` of the target path.

**Rename or move a model the scene already uses from Local Assets, not from the shell.** A Local Assets rename, move or drag onto a folder rewrites the component fields that reference it (`src`, `audioClipUrl`, Script `path`, the paths inside Actions payloads, script file params), carries a `.gltf`'s sidecar files and a `.glb`'s external textures along, and undoes in one Ctrl+Z; `mv` on disk rewrites nothing and leaves broken `src` paths. `assets/scene` and *Built-in animations* are read-only there, and a name that differs from another file's in the same folder only by letter case is refused (Decentraland treats such names as one file: **deploy-scene** → *Letter case*). Its preview pane shows a selected model's triangle, mesh, material and texture counts and animation clips, a quick check before placing it.

**After any move, rename or re-export, check every reference mechanically.** A wrong asset path is an invisible model or a black texture, not a build error, so check each place a path lives:

1. Literal paths in code and in `main.composite`.
2. Paths built at runtime (`folder + name + '_' + variant + '.glb'`) — no search can see them. Keep one literal table per variant with an explicit fallback (`MODELS[variant] ?? MODELS.base`), so a checker can read every path and a variant that ships fewer files falls back instead of pointing at a file nobody exported. The same blind spot hits Creator Hub's **Remove Unused Assets** (brush icon in Local Assets): it keeps a file only when the scene's components or GLBs reference it, or its whole file name appears in the code (`src/` and scripts under `assets/`). A name assembled at runtime or fetched from a server shows as unused, and **Remove Selected** deletes it from the project. Terrain files listed there are leftovers while the scene shows its terrain, and the whole terrain when no entity does (`references/terrain-tool.md`). Write every file name the code loads literally, as in the table above.
3. Image URIs inside each GLB (bare names beside it, *Model Best Practices*).
4. Names in data files (JSON placement lists) that code turns into paths or `switch` cases; strip variant suffixes before matching.
5. `Animator` clip names used in code against the clips each GLB actually contains.
6. When a CI job deploys from a checkout: every referenced file is committed. Tools that write files leave them untracked, and the deploy ships only what git holds.

Before deleting a file as unused, search code as well as GLBs: a material built in code reads files no GLB references. Models under `scatter` in `assets/terrain/terrain.json` count as used.

## RULE: New models — offer the catalog AND custom authoring in Blender

When the user asks to add a model, there are two sources, and the choice is theirs — ask before picking:

> "I can download the best match from the free catalogs (8,800+ OpenDCL models plus the Creator Hub asset packs), or create a custom model for you in Blender. Which do you prefer?"

- **Catalog** → the workflow in the next section (search → review → download).
- **Blender** → author the model by driving Blender; full guide (both ways to drive it, setup, modeling rules, export) in `{baseDir}/references/blender-authoring.md`, ready-made `bpy` scripts in `{baseDir}/references/blender-patterns.md`. Blender is also the path for **editing** an existing scene model — retexturing, reshaping, optimizing — not just creating new ones.

Running as a subagent, you cannot ask — report the choice to your caller with your recommendation instead of picking on your own authority.

**Animating the _avatar_ (custom emotes) uses these same two Blender paths, but the official Decentraland avatar rig and a different export recipe** — see the **avatar-animations** skill. This skill covers models and props only.

### Two ways to drive Blender

|  | Headless CLI (`blender --background --python`) | Blender MCP |
| --- | --- | --- |
| Extra installs | None — just Blender itself | Blender 5.1+, MCP add-on, `uv` + server package, client registration, session restart |
| Availability | Any session where Blender is installed | Only when `mcp__blender__*` tools are bound at session start |
| Interaction model | Batch: one script per run, state resets between runs | Live: incremental edits in a running Blender, state persists |
| Visual verification | Rendered stills written to disk (temp camera) | Screenshots of the real viewport |
| User involvement | Sees results only | Watches — and can co-edit — in the open Blender GUI |
| Best for | Conversions, decimation, batch optimization, scripted model building | Iterative modeling sessions, working on the user's open file |

### RULE: never fall back to headless silently

Whenever a task creates or edits a model in Blender and the MCP could possibly be used, pick by which of these three states the session is in:

1. **MCP connected and working** — a read-only probe (`get_objects_summary` or equivalent) answers → **use it.** No need to ask.
2. **MCP configured but not connected** — `mcp__blender__*` tools exist in the session, but the probe errors (Blender isn't running, the add-on is disabled, or its bridge server is down) → **ASK before going headless:**
   > "The Blender MCP is set up but Blender isn't running. Want to open Blender so I can work in it live — you'd see the model as it's built and could edit alongside me — or should I do this headless instead?"

   The user does not mind opening Blender, and may want to work on the model together. Only fall back to headless if the user says so, or if you genuinely cannot ask (fully non-interactive context — as a subagent, report the pending choice to your caller instead of deciding).
3. **MCP not installed at all** — no `mcp__blender__*` tools in the session → **don't ask the user to install it** (that's a big setup effort). Proceed headless, but **mention in your report** that the Blender MCP exists as an option for live, interactive model editing, and that setup steps are in `{baseDir}/references/blender-authoring.md`.

**Why:** the MCP is what makes model work collaborative — the user watching and iterating on the model in their own Blender session. A silent headless fallback takes that away without giving them the choice.

Always say which path you're on; never let the user believe the MCP did work the CLI did, or vice versa. The modeling rules (low-poly, PBR, palette textures, bare colliders, scene limits) are identical on both paths.

**A Blender render proves the mesh, not what the Explorer does with it**: clip autoplay, transparency sorting, back-face culling and cached assets are decided in-world. When editing a GLB the scene uses, check each export in-world (**unity-explorer-mcp**) before calling it done, or report it as verified in Blender only (2026-11: about eight exports reported as confirmed from Blender renders were contradicted in-world by the owner).

## Free 3D Models — two catalogs

Always check the scene's local asset folder first. Before fetching any model, confirm with the user. Search **both** catalogs with one grep — `grep -i "keyword" {baseDir}/references/asset-pack-catalog.md {baseDir}/references/model-catalog.md` — and try synonyms if nothing matches. Browse categories with `grep "^##"` on either file. Every row has a `preview:` image URL; fetch it to check the look before importing. The Creator Hub packs' names, tags and captions are generated and can be wrong — the `decorations` item **Human** (tags `man, person, figure…`, caption "Human figure in mid-action") is the word *HUMAN* in 3D letters — so for a pack item not in `asset-pack-catalog.md`, open its `thumbnail.png` in the pack before placing it (**creator-hub-mcp** → `search_catalog`).

**OpenDCL catalog (8,800+ models)** — `{baseDir}/references/model-catalog.md` (5.8k lines: grep it, never read it whole). Single-file GLBs. Workflow: search → review dimensions/triangles/animations → download with curl into `assets/Models/` → reference in code → add `Animator` if the model has animations.

**Creator Hub asset packs** — `{baseDir}/references/asset-pack-catalog.md` (grep it): the 420 models + 7 Smart Items most recently added (Genesis Plaza and template-scene imports: buildings, street furniture, office/café furniture, nature, Halloween, a sci-fi lab kit, a chess set, and scripted buttons, doors, a piston platform and water). Each item is a GLB **plus external textures**, so download with the `dl-asset.mjs` helper in `{baseDir}/references/model-patterns.md` (not a bare curl) into `assets/asset-packs/<folder>/`; rows give the final `glb:` path, the `col:` flag for the collider mask, and the `id:` that `place_smart_item` takes when the scene is open in the Creator Hub (then prefer the MCP route). The packs' older items are not catalogued offline: search them live with `search_catalog` (**creator-hub-mcp**).

> **Important**: `GltfContainer` only works with **local files**. Always download first (`assets/Models/` for OpenDCL, `assets/asset-packs/<folder>/` for pack items). Never `cd` into the models directory — run curl / the helper from the project root.

## Troubleshooting

| Problem                     | Cause                          | Solution                                                     |
| --------------------------- | ------------------------------ | ------------------------------------------------------------ |
| Model not visible           | Wrong file path                | Verify path relative to project root                         |
| Model not visible           | Outside scene boundaries       | Check position is within 0-16 per parcel                     |
| Part of a model is cut off  | Those portions are outside the parcels (clipped at the boundary) | Move/scale the model so its bounds fit inside the scene |
| Model not visible           | Scale is 0 or very small       | Check `Transform.scale`                                      |
| Model loads but looks wrong | Y-up vs Z-up mismatch          | Re-export from Blender with "Y Up"                           |
| Coloured in Blender or a browser viewer, white in-world | Colour is in vertex colours, which the Unity Explorer and the mobile app do not render | Bake it into a texture or material colours (*Model Best Practices*) |
| Triangles counted, 0 visible renderers from every viewpoint | Mesh baked wholly outside the parcels (entity position can still be inside) | Check the GLB's bounds in **DCL** axes; see the world-coordinate rule above |
| "FINISHED_WITH_ERROR"       | Corrupted .glb                 | Re-export as `.glb` (binary GLTF)                            |
| Clicking does nothing       | CL_POINTER not set             | Set the masks per RULE: Always check for built-in colliders  |
| Click through walls         | CL_POINTER not on visible mesh | Same rule: put `CL_POINTER` on the mesh players click         |
| Click through walls         | Wall/floor/door collider is `CL_PHYSICS` only; the pointer ray ignores that layer | Give enclosing geometry mask `3` (`CL_PHYSICS \| CL_POINTER`) so it blocks the ray (see **add-interactivity** → *Colliders*) |
| Light fixtures don't illuminate | GLB light geometry is visual only | Add a `LightSource` component to the entity (see **lighting-environment**) |
| GLB has a clip but nothing moves, or only one part moves | A `pointer` (material) channel, or one clip per object | RULE: Always check for animations |
| Players get stuck on or inside a roof or wall | A `_collider` piece is inside-out (it blocks only from its front, `{baseDir}/references/blender-authoring.md` → *Collision sheets are one-sided*), often from a negative node scale | Compute each closed piece's signed volume in world space, with the node's full transform (a negative scale already flips the winding: count it once), flip the negative pieces or apply the scale and recalculate normals, re-export, and walk it in-world |

## RULE: 3D model light fixtures do not emit real light

Lamp meshes, bulb shapes, chandelier arms, and other light-fixture geometry in a GLB are **purely decorative** -- they do not cast dynamic light on surrounding objects. The Decentraland renderer treats them as normal geometry (with optional emissive material for a self-glow effect). To get actual illumination from a fixture model, add a `LightSource` component to the same entity or a child entity positioned at the light source. When the Creator Hub MCP is available, prefer `search_catalog` for a Smart Item light (e.g. Spotlight or Point Light from category `lights`) which bundles the model, `LightSource`, and toggle actions together -- see **lighting-environment** for details.

## Model Best Practices

- 50 MB per file is the hard deploy limit, not a target: weigh each model against the scene's size budget (*Adding a model*, step 3)
- Use `.glb` format (binary GLTF) — smaller than `.gltf`
- Optimize triangle count: aim for under 1,500 triangles per model for small props
- Use texture atlases when possible to reduce draw calls
- Materials in models should use PBR for best results
- **Colour must live in the material or a texture: the Unity Explorer and the mobile app ignore vertex colours.** The Unity Explorer's scene shader takes no vertex-colour input (`COLOR_0`) and the mobile app turns vertex colour off on every scene model material, so a mesh coloured only by vertex paint, or by per-vertex colours carried over from a browser/three.js port, draws in its material's base colour: white when none is set. Blender, the glTF Validator, browser viewers and the Bevy Explorer all show the colours (Bevy keeps `COLOR_0` on scene models), so the file can look right everywhere except where most players see it (in-world, 2026-12-17: large areas of scenery rendered white after a port). Bake the colours into a texture or into material base-colour factors before export; for flat per-face colours the palette recipe is the conversion (`{baseDir}/references/blender-authoring.md` → *Unify plain colors into one palette texture*). Looks made by a custom shader in the source engine (animated water, for instance) do not survive glTF export either: rebuild them in the scene with a video or animated texture (**advanced-rendering** → *GltfNodeModifiers*, **audio-video**).
- For repeated content (lamp posts, chairs, trees), point many entities at **one shared `.glb`** rather than exporting a near-identical file per copy — the engine downloads, converts, and stores a shared source's meshes and textures once, session-wide. This does not reduce draw calls or material count — both track rendered objects; see **optimize-scene** → Repeated Models for when merging meshes is the right call instead.
- **Share textures across GLBs as external files.** A texture embedded in a GLB is loaded once per GLB, even when other GLBs embed the same image. Export shared maps as external image files, one file with one name and identical bytes beside the GLBs (the asset-pack layout, *Free 3D Models*), so the client loads each once. Observed 2026-11: 123 embedded copies of 79 distinct images; externalising cut the texture count from 133 to 80 and scene size from ~281 MB to ~226 MB, geometry unchanged.
  - **Exception: a scene-emote GLB (`*_emote.glb`) keeps its textures embedded.** `triggerSceneEmote` hands the file to the client, which loads it outside the scene's content mapping, so external textures are never found: the emote does not play, with no error, while the prompt still shows (observed 2026-09, six emotes, fixed by re-embedding). Any tool that externalises textures must skip these files (**avatar-animations**).
  - **Write each texture URI as a bare file name in the GLB's own folder.** A URI that leaves the folder (`../environment/wall.png`) was rejected (`/images/0/uri: '../environment/…' is invalid`) and the **whole model** failed to load, although the path is valid on disk (observed 2026-09). Moving a GLB means moving or copying its textures with it; identical copies cost nothing at deploy, since content is stored by hash. [UNVERIFIED: whether a sub-folder URI such as `textures/wall.png` loads.]
- **A GLB's normal map is block-compressed** in the published scene, like its other textures, which can leave square steps on a shallow map over a mirror-like surface (calm water, a polished floor). Only a normal map set from code as a material's `bumpTexture` arrives uncompressed (on desktop; the mobile app does not render it): **advanced-rendering** → `references/rendering-patterns.md` → *Normal maps set from code*.
- **Post-export rewrites.** Prefer Blender or `gltf-transform` to your own scripts for editing an exported GLB. A script that rewrites one must follow every reference into the binary buffer, including the two bufferViews of each sparse accessor (`sparse.indices`, `sparse.values`, which Blender writes for shape keys). One compaction pass renumbered bufferViews from `accessor.bufferView` alone: the files still parsed, opened in Blender and passed vertex-count and position checks, and the desktop client crashed about eleven seconds into the scene (2026-09). After any rewrite, run the glTF Validator (`npx @gltf-transform/cli validate model.glb`) and check that every accessor still resolves to the same bytes as before. A script that writes GLB bytes pads the JSON chunk with spaces (`0x20`) and the BIN chunk with zeros (glTF 2.0 spec, *GLB File Format*): the Explorer rendered a model whose JSON chunk was NUL-padded, but `JSON.parse` on that chunk, as the scripts in `{baseDir}/references/model-patterns.md` do, throws (2026-11).
- ⚠️ **No Draco compression if the scene targets mobile.** The mobile app has **no runtime Draco decoder**. A Draco-compressed GLTF/GLB loads on a phone only from the scene's **optimized assets** (decompressed server-side); with no optimized assets — **any local, Creator Hub or QR mobile preview** — it **fails to load silently**: the model is simply absent, with no console error and no placeholder. So the model can be fine in a published scene and invisible in every mobile preview of it, which makes this near-undebuggable from the preview alone. Export uncompressed (`npx @gltf-transform/cli optimize in.glb out.glb --compress false`) and reduce triangles/texture size instead; quantization, texture compression and mesh decimation are unaffected. Skip `meshopt` compression too: the mobile app has no meshopt decoder (its optimized-asset step decompresses only Draco), and desktop decodes it only through asset-bundle conversion (published scenes and the desktop preview's local converter, **optimize-scene** → *Local Asset Bundle Preview*); whenever the preview falls back to the raw GLTF the model does not load. The `54,-55-Testing-3d-models` engine scene below includes a Draco variant: it is a desktop capability test, not a cross-platform recommendation.

For full code examples (loading, colliders, operations, catalog workflow), see `{baseDir}/references/model-patterns.md`.

## Example scenes

Engine-team test scenes exercising these APIs against the real runtime:

- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/54,-55-Testing-3d-models — many GLB variants loaded via `GltfContainer` (draco, morph targets, rigged animation, external-dep models); note it uses the `models/` folder, not `assets/Models/`.
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/3,33-gltf-container-update — swapping a live model's `src` and mutating `visibleMeshesCollisionMask` via `GltfContainer.getMutable()` (Book↔Monster on click; ray-cast against `CL_CUSTOM1`).
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/88,-12-asset-load — preloading GLB/audio/texture/video with the `AssetLoad` component and per-asset load-state callbacks; also lazy-spawns a model with `GltfContainer.getOrCreateMutable()` on click.
