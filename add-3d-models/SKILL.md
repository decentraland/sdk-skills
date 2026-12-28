---
name: add-3d-models
description: "Add 3D models (.glb/.gltf) to a Decentraland scene with GltfContainer: find free models in the OpenDCL and Creator Hub catalogs, set colliders and placement, or create/edit/optimize a model in Blender (CLI or Blender MCP). Use when adding, importing or finding models, fixing model colliders or placement, shaping hills or other natural ground (the Creator Hub's terrain tool), or when Blender MCP tools are present for model work. Materials → advanced-rendering; clips → animations-tweens; emotes → avatar-animations."
---

# Adding 3D Models to Decentraland Scenes

## Adding a model

1. **Choose the source** with the user: a free catalog model or a custom Blender model (*RULE: New models*). Natural ground in a scene open in the Creator Hub: suggest the editor's terrain tool first (`{baseDir}/references/terrain-tool.md`).
2. **Get the file** into the project: grep the catalogs and download (*Free 3D Models*), or export from Blender into `assets/Models/`.
3. **Weigh it**: file size (`ls -lh`) and its largest embedded texture (`npx @gltf-transform/cli inspect <file>.glb`, Textures table).
   - A Genesis City scene gets 15 MB per parcel; a World draws on its owner's wallet budget, shared by all their Worlds (**deploy-worlds** → *Storage Budget*).
   - Fix before placing: a single model of several MB, or any embedded map over 1024 px (the converter downscales it anyway, and the raw file still counts). See **optimize-scene** → *Texture Optimization* and *Scene Limits (Per Parcel Count)*.
4. **Audit its bounding box** in DCL axes and compute the safe placement zone (*RULE: Check bounding boxes*).
5. **Set the collider masks** from whether the GLB has `_collider` meshes (*RULE: Always check for built-in colliders*).
6. **Decide what its clips do**: add an `Animator` if the GLB has clips (*RULE: Always check for animations*).
7. **Place it**: through the Creator Hub MCP when the scene is open there, otherwise in `main.composite` for scene-load models or in code for runtime spawns (*RULE: Use composite for initial models*).

**Done when** you have reported the model's native dimensions, the chosen scale and position, and its resulting world-space bounding box against the scene bounds.

## References

| Read when | File in `{baseDir}/references/` |
| --- | --- |
| Measuring a GLB, detecting colliders, downloading an asset-pack item, waiting for models to load | `model-patterns.md` |
| Creating or editing a model in Blender, baking placement into a mesh, rewriting a GLB with a script | `blender-authoring.md`, with `bpy` scripts in `blender-patterns.md` |
| The user asks to set up the Blender MCP, or its connection fails | `blender-mcp-setup.md` |
| Building or scaling a room, corridor, doorway, stairs or ramp | `third-person-scale.md` |
| Making something follow a hand, head or other bone | `bone-socket-table.md` |
| Natural ground, an `assets/terrain/` folder or a `Terrain` entity | `terrain-tool.md` |
| Finding a free model (grep only, never read whole) | `asset-pack-catalog.md`, `model-catalog.md` |

## RULE: Check bounding boxes before placing models

**A model's `Transform.position` is its local origin, not its visual extent.** Vegetation and large structural models often extend 6-12 m beyond their origin: a tree placed at x=2 can render at x=-10, outside the scene and invisible.

- **Measure every GLB before placing it** with the bounding box script in `{baseDir}/references/model-patterns.md`. Raw accessor `min`/`max` values are not sufficient: many models have large node-level scales baked in.
- **The script prints glTF axes, and Decentraland negates X:** `dclMinX = -gltfMaxX`, `dclMaxX = -gltfMinX`; Y and Z carry over. A room laid out from unconverted X extents gets wall gaps and shifted doorways.
- **Place the origin only within the safe zone, in DCL axes:** `safeMinX = -dclMinX + edgeMargin`, `safeMaxX = sceneMaxX - dclMaxX - edgeMargin` (`edgeMargin` >= 1 m), and the same for Z with the script's Z values.
- **When the bounding box is unknown**, keep **12 m from all edges** for trees and large foliage, **3 m** for small props.
- **Check neighbours by extent, not by origin**: `origin +/- extent` must not intersect another model's box. Deep arch and gateway models can extend 14 m in +/-Z, and a 90° turn about Y swaps X and Z extents.

## RULE: Geometry baked in world coordinates — check the bounds in DCL axes, and probe the axes first

When placement is **baked into the mesh** (merged floor or wall chunks, a kitbashed layout exported as one GLB, anything positioned in Blender rather than by a `Transform`), a wrong axis guess puts the geometry outside the scene, where it is clipped silently while the entity's `Transform.position` still looks legal. Before baking the real thing, export an asymmetric probe and check it in-world: `{baseDir}/references/blender-authoring.md` → *Blender ↔ Decentraland axes*. Read that section in full before placing.

- **Code that places parts at offsets read from a Blender-authored kit** (a lever, a battery slot, a socket on a GLB) needs the same mirror: `DCL = (-bx, bz, -by)`.
- **Geometry that must fit an already placed entity** (trim on a building, a roof over it): derive the mapping from that entity's `Transform`, rotation and **non-uniform** scale included, and check it on one known point before building. Example: a building at scale `4 × 2 × 4`, rotated −90° about Y, maps a point `(bx, by, bz)` of its imported Blender mesh to scene `(px + sz·by, py + sy·bz, pz − sx·bx)`.
- **On uneven ground**, raycast the terrain under several points of the footprint instead of assuming a height, and check what else is there: paths, rocks, water (ground below the water surface is pond, even where it looks like bank from far away).

## RULE: Scale interiors up for the third-person camera

Decentraland is mostly played in a third-person camera **behind and above** the avatar, so rooms at real-world scale feel cramped. **Do not build rooms at realistic scale**: give the envelope roughly **1.5× to 2× real headroom**. This applies to catalog architecture too.

- Ceilings **5–6 m**; doorways on a main route **~4 m tall, ≥3 m wide**; corridors **4 m+** wide; rooms where players turn around **~9 m** across or more.
- Any gap the avatar walks through **≥1.2 m** wide; anything walked under **≥2.0 m** clear.
- Stair rise **≤0.25 m** (hard limit ~0.4 m), tread ≥0.3 m; ramps **≤30°** (hard limit 46°).
- Keep chairs, desks, counters, railings and signage near human scale: grow the room, not its contents.
- Apply these when computing floor area and bounds (**composites** Step 0), not after placing.

Before building or scaling architecture, read `{baseDir}/references/third-person-scale.md`: what the numbers rest on, camera and collider measurements, the first-person exception and how to check a greybox. Other skills link here for these numbers.

## RULE: Single-sided models — orient the rendered face toward players

The Explorer forces back-face culling on every scene GLB material, so **`doubleSided: true` has no effect** (it is a remote setting that could change; duplicated geometry works either way).

- **Facing:** on a flat model such as a sign or poster, the rendered face is typically toward local **-Z**. Y rotation turns it: 0° south, 90° west, 180° north, 270° east.
- **Seen from both sides** (cards, leaves, wings, paper, trim, open tube ends): duplicate each face with reversed winding. For a flat sign or poster, add a second copy of the model rotated 180° instead: a reversed face shows its text mirrored.
- **In Blender, give the reversed copy its own vertices.** A face built on the exact vertex set of an existing face is merged away by mesh validation, so the copy silently vanishes (the triangle count does not double).
- Check thin geometry in the Explorer from several angles: Blender's viewport hides the problem.

Decentraland is **Y-up**: a model exported Z-up loads tipped over and must be re-exported with "Y Up".

## RULE: Use composite for initial models

- **Models present at scene load go in `assets/scene/main.composite`**, a whole level baked into one or a few GLBs included. Only models spawned at runtime go in TypeScript (**sdk-scenes** → *CRITICAL RULE — Composite-first scene authoring*).
- **Put the final model there.** The composite loads before scene code runs, so a placeholder that code swaps or deletes on the first tick still costs its download.
- **Behavior on a composite model**: fetch it by name or tag (`{baseDir}/../composites/composite-reference.md` → Referencing Composite Entities from Code).
- **Through the MCP when the scene is open in the Creator Hub** (**creator-hub-mcp**): `search_catalog` + `place_smart_item` for a catalog item (static items as well as Smart Items; it downloads the files), or `create_entity` + `set_component` `Transform` + `set_component` `core::GltfContainer` for a GLB you placed under `assets/Models/` (`create_entities` for several). The bounding-box, collider and animation rules here still apply.
- **Hand-editing a composite that already contains `inspector::Nodes`** (only without the MCP, with the scene closed): every new model needs an `inspector::Nodes` entry, a `core-schema::Name` and an `inspector::TransformConfig`, or it renders in-world but is invisible in the Creator Hub entity tree. Procedure: `{baseDir}/../composites/composite-reference.md` → Editing an existing composite (edit mode).

## RULE: Swapping a model `src` requires fresh Transform — never inherit scale/position

The entity's `Transform` was tuned for the previous model's native size and pivot; reusing it is only safe when both models share them. Treat every swap (composite edit, code, or Creator Hub asset replacement) as fresh placement:

1. **Measure the new GLB** with the bounding box script.
2. **Recompute `scale`** so native size × scale is sensible for the role.
3. **Verify the pivot.** Many architecture GLBs have it at a base corner, not the center, so the same `position` shifts the model.
4. **Verify the world-space box stays inside the scene**: `position +/- bbox` against `[0, maxX] × [0, maxZ]` (16 m per parcel) and `y <= maxHeight`. Max height depends on the parcel count in Genesis City (20 m on 1 parcel, 46 m on 4) and is 330 m in Worlds (`{baseDir}/../optimize-scene/SKILL.md` → *Scene Limits*).
5. **Report the audit**: native dimensions, chosen scale and position, and the resulting box against the scene bounds.

**Swapping at runtime:** `GltfContainer.getMutable(entity).src = newSrc` reloads the GLB on the same entity; nothing shows there until the new model has loaded. The other fields can be mutated live too.

- For a look that must change instantly and often, keep both models as child entities and toggle `VisibilityComponent` (a hidden model keeps its colliders: **advanced-rendering** → *VisibilityComponent*).
- A pool whose entities take turns showing different models swaps entities, not `src`: one entity per model file (**optimize-scene** → *Reuse Entities*).

**After a `src` swap, write the collision masks only once the new model has loaded.** The Explorer builds the new model's colliders with the old model's masks and drops a mask written in the same tick as the swap (`getMutable` or `createOrReplace`), so a swapped door can stop responding to clicks. Waiting a tick or two is not reliable either, because the two changes can still arrive together. (Read from the Explorer source and matching one observed case; not reproduced in isolation.) Two safe patterns:

- Swap `src`, wait until `GltfContainerLoadingState` reaches `LoadingState.FINISHED`, then write the masks. Writing the same mask values again also works.
- Where clicks matter: keep the original model and its colliders on the entity and add the new look as a child entity.

## RULE: Always check for animations

Check whether the GLB contains animations. **If it has clips**, add an `Animator` naming the clip to play; without one the renderer autoplays a clip of its own choosing (**animations-tweens** → Which clip plays). **If not**, omit `Animator`.

**After every Blender export of an animated model, parse the GLB's `animations`** (read the JSON chunk as the scripts in `{baseDir}/references/model-patterns.md` do):

- **Count the clips.** Motion on several objects exports as one clip per object by default, and without an `Animator` only one autoplays: one part moves, the rest stand still, though all move in Blender. Merge them into one clip (`{baseDir}/references/blender-patterns.md` → *One clip from a model animated as many objects*) or play every clip from an `Animator`.
- **Check every channel's `target.path`.** Node `translation` / `rotation` / `scale` and morph `weights` play. A material animation (a Mapping node's UV offset, a colour) exports as a `pointer` channel (`KHR_animation_pointer`), which the desktop Explorer skips: the clip exists, nothing moves, no scene error. Re-key the motion on an object's transform, or scroll the texture from code (**animations-tweens** → `Tween.setTextureMove`).

## RULE: Following a bone or node of an animated model

A scene cannot read where a bone or child node of a `GltfContainer` model is: the renderer animates it and reports nothing back. To make a hitbox, muzzle flash, weak spot or held prop follow a hand or a head, **bake a socket table offline**: sample the bones at every frame of every clip in Blender and interpolate the table at the scene's own clip clock. Script and runtime code: `{baseDir}/references/bone-socket-table.md`.

**`GltfNode` (protocol component 1200) and `GltfNodeState` (1201) do nothing: never use them or rely on them.** The feature was abandoned: `@dcl/sdk/ecs` does not export them and the desktop client has no handler. Only the Bevy preview reacts, so a scene that defines them by hand can look right there and do nothing for players. `GltfNodeModifiers` is a different, supported component (materials and shadows per node: **advanced-rendering**).

## RULE: Always check for built-in colliders

Check whether a mesh or node name in the GLB includes `_collider` (collider detection script in `{baseDir}/references/model-patterns.md`), then set the masks:

| GLB | `visibleMeshesCollisionMask` | `invisibleMeshesCollisionMask` |
| --- | --- | --- |
| **Has `_collider` meshes** (the protocol defaults) | `0` | `3` |
| **No `_collider` meshes**: interactive, structural or decorative that blocks walking and clicks | `3` (`CL_PHYSICS \| CL_POINTER`) | `0` |
| No `_collider` meshes, clickable only, no bulk | `1` (`CL_POINTER`) | `0` |
| No `_collider` meshes, purely decorative | `0` | `0` |

- **Visible-mesh colliders cost the model's whole visible geometry**: any visible layer duplicates every visible triangle into the collider. Keep a non-zero `visibleMeshesCollisionMask` to models under **10,000 visible triangles** (above that the Creator Hub's GLTF panel warns, counting only nodes and meshes whose name does not contain `collider`). For a heavier model set it to `0` and collide on a simple `_collider` mesh (`{baseDir}/references/blender-authoring.md` → *RULE: No materials on collider meshes*) or an invisible primitive entity.
- **Mixing masks works when you mean it.** The two sets coexist, each answering only its own layers. Pointer events land on whichever set carries `CL_POINTER` (`1`); a `CL_PHYSICS`-only (`2`) collider neither receives nor blocks clicks.
  - `visible: 3, invisible: 2` gives clicks on the exact visible mesh while the `_collider` hull also blocks walking.
  - `visible: 2, invisible: 3` registers clicks only on the `_collider` shapes, so a click on visible geometry the hull does not cover does nothing: the usual cause of "some clicks miss".

## RULE: Always validate entity positions against parcel bounds

Each parcel is **16x16 m**. Valid range: `0 <= x <= 16 * parcelsWide`, `0 <= z <= 16 * parcelsDeep`, `y >= 0`.

**Clipping applies to the geometry, not to the entity's position, and shows no error.** Whatever reaches outside the parcels is cut off and the rest stays visible; a mesh wholly outside disappears, even when its `Transform` sits at a legal position. The Creator Hub's `entitiesOutOfBoundaries` misses it under the Bevy renderer (always empty there).

## Loading a 3D Model in TypeScript (dynamic entities only)

Use `GltfContainer.create(entity, { src: 'assets/Models/myModel.glb' })` for runtime-spawned entities.

**Omit `Transform` fields you do not set** (`...(rot ? { rotation: rot } : {})`): an explicit `undefined` replaces the default and crashes the next serialization, far from the `create` call. Mechanism: `{baseDir}/../migrate-sdk6-to-sdk7/references/api-mapping.md` → Transforms & math.

### Asset folder conventions

Check the scene's existing folders before deciding where to put a new model.

- **`assets/Models/`**: the default for models you download or export, and where the Creator Hub UI imports to.
- **`assets/asset-packs/`**: items from the free DCL asset packs. **`assets/custom/`**: custom items only.
- **`assets/scene/Models/`** (or directly under `assets/scene/`): legacy scenes only. It still works, so add new models there in those scenes instead of creating a parallel `assets/Models/`.

Reference existing paths as-is, where they are.

**In a scene open in the Creator Hub** (media files: **creator-hub-mcp**):

- The user can drag a `.glb` from the Local Assets tab onto the viewport to place it as a plain model. The tab's preview pane shows its triangle, mesh, material and texture counts and animation clips.
- **The import dialog checks what a direct write into `assets/` does not.** It resizes PNG/JPEG textures to the nearest power of two, 1024 at most, refuses a model that requires meshopt compression (*"Meshopt compression is not supported. Export the model without it."*), and asks before replacing a file. When you copy a model in yourself, do those three checks: *Adding a model* step 3, `extensionsRequired` in `npx @gltf-transform/cli inspect`, and `ls` of the target path.
- **Rename or move a model the scene already uses from Local Assets, not from the shell.** That rewrites every component field that references it (`src`, `audioClipUrl`, Script `path`, paths inside Actions payloads, script file params), carries a `.gltf`'s sidecar files and a `.glb`'s external textures along, and undoes in one Ctrl+Z; `mv` leaves broken `src` paths. `assets/scene` and *Built-in animations* are read-only there, and a name that differs from another in the folder only by letter case is refused (**deploy-scene** → *Letter case*).

**After any move, rename or re-export, check every reference mechanically.** A wrong asset path is an invisible model or a black texture, not a build error. Check each place a path lives:

1. Literal paths in code and in `main.composite`.
2. Paths built at runtime (`folder + name + '_' + variant + '.glb'`), which no search can see. Write every file name the code loads literally, in one table per variant with a fallback (`MODELS[variant] ?? MODELS.base`).
3. Image URIs inside each GLB (bare names beside it, *Model Best Practices*).
4. Names in data files (JSON placement lists) that code turns into paths or `switch` cases; strip variant suffixes before matching.
5. `Animator` clip names used in code against the clips each GLB contains.
6. When a CI job deploys from a checkout: every referenced file is committed. The deploy ships only what git holds.

**Before deleting a file as unused**, search code as well as GLBs: a material built in code reads files no GLB references, and models under `scatter` in `assets/terrain/terrain.json` count as used. The Creator Hub's **Remove Unused Assets** (brush icon in Local Assets) keeps a file only when the scene's components or GLBs reference it, or its whole file name appears in the code (`src/` and scripts under `assets/`). A name assembled at runtime or fetched from a server shows as unused, and **Remove Selected** deletes it from the project. Terrain files listed there: `{baseDir}/references/terrain-tool.md`.

## RULE: New models — offer the catalog AND custom authoring in Blender

When the user asks to add a model, the choice of source is theirs. Ask before picking:

> "I can download the best match from the free catalogs (5,700+ OpenDCL models plus the Creator Hub asset packs), or create a custom model for you in Blender. Which do you prefer?"

- **Catalog** → *Free 3D Models* below.
- **Blender** → `{baseDir}/references/blender-authoring.md`. It is also the path for **editing** an existing scene model: retexturing, reshaping, optimizing.

Running as a subagent, you cannot ask: report the choice to your caller with your recommendation.

Custom emotes for the _avatar_ use the same two ways to drive Blender but the official avatar rig and a different export recipe: **avatar-animations**.

### Two ways to drive Blender

- **Headless CLI** (`blender --background --python`): needs only Blender. One script per run, state resets between runs, checked with rendered stills. Best for conversions, decimation, batch optimization and scripted model building.
- **Blender MCP**: live edits in the user's running Blender, with viewport screenshots; the user watches and can co-edit. Best for iterative modeling and for the user's open file.

### RULE: never fall back to headless silently

The MCP lets the user watch and work on the model with you, so losing it is their choice. Pick by the session's state:

1. **MCP connected and working**: a read-only probe (`get_objects_summary` or equivalent) answers → **use it**, no need to ask.
2. **MCP configured but not connected**: `mcp__blender__*` tools exist, but the probe errors → **ASK before going headless:**
   > "The Blender MCP is set up but Blender isn't running. Want to open Blender so I can work in it live — you'd see the model as it's built and could edit alongside me — or should I do this headless instead?"

   Go headless only if the user says so, or if you cannot ask (a subagent reports the pending choice to its caller instead of deciding).
3. **MCP not installed**: no `mcp__blender__*` tools → **don't ask the user to install it** (a big setup effort). Proceed headless and **mention in your report** that the Blender MCP exists for live, interactive editing, with setup steps in `{baseDir}/references/blender-mcp-setup.md`.

Whichever path you take:

- Say which one you're on; never let the user believe the MCP did work the CLI did, or vice versa.
- **Never wipe the user's work.** If their open Blender file has unsaved content, ask before touching it, and work in a new empty file instead of deleting their objects.
- **A Blender render proves the mesh, not what the Explorer does with it**: clip autoplay, transparency sorting, back-face culling and cached assets are decided in-world. Check each export of a GLB the scene uses in-world (**unity-explorer-mcp**) before calling it done, or report it as verified in Blender only.

## Free 3D Models — two catalogs

`GltfContainer` only works with **local files**: always download first. Check the scene's local asset folder before the catalogs, and **confirm with the user before fetching any model**.

Search **both** catalogs with one grep, and try synonyms if nothing matches. `grep "^##"` on either file lists its categories. Every row has a `preview:` image URL; fetch it to check the look before importing.

```bash
grep -i "keyword" {baseDir}/references/asset-pack-catalog.md {baseDir}/references/model-catalog.md
```

- **OpenDCL catalog (5,700+ models)**, `model-catalog.md`: single-file GLBs. Review the row's dimensions, triangles and animations, then `curl` it into `assets/Models/`.
- **Creator Hub asset packs**, `asset-pack-catalog.md`: the 413 models + 7 Smart Items most recently added (buildings, street furniture, office/café furniture, nature, Halloween, a sci-fi lab kit, a chess set, and scripted buttons, doors, a piston platform and water).
  - Each item is a GLB **plus external textures**: download with the `dl-asset.mjs` helper in `{baseDir}/references/model-patterns.md`, not a bare curl, into `assets/asset-packs/<folder>/`.
  - Rows give the final `glb:` path, the `col:` flag for the collider mask, and the `id:` that `place_smart_item` takes when the scene is open in the Creator Hub (then prefer the MCP route).
  - **Older pack items are not catalogued offline**: search them live with `search_catalog` (**creator-hub-mcp**). Their names, tags and captions are generated and can be wrong (the `decorations` item **Human**, "Human figure in mid-action", is the word *HUMAN* in 3D letters), so open an item's `thumbnail.png` before placing it.

Run curl and the helper from the project root; never `cd` into the models directory.

## Troubleshooting

| Problem | Cause | Solution |
| --- | --- | --- |
| Model not visible | Wrong file path, scale near 0, or outside the parcels | Check `src` relative to the project root, `Transform.scale`, and the bounds |
| Part of a model is cut off | Those portions are outside the parcels | Move or scale the model so its bounds fit inside the scene |
| Part of a model disappears from some angles, or an open end shows its hollow inside | Back faces are culled and `doubleSided` is ignored | *RULE: Single-sided models* |
| Triangles counted, 0 visible renderers from every viewpoint | Mesh baked wholly outside the parcels (the entity position can still be inside) | Check the GLB's bounds in **DCL** axes (*RULE: Geometry baked in world coordinates*) |
| Coloured in Blender or a browser viewer, white in-world | Colour is in vertex colours | *Model Best Practices* |
| "FINISHED_WITH_ERROR" | Corrupted .glb | Re-export as `.glb` (binary GLTF) |
| Clicking does nothing | No collider set carries `CL_POINTER` | *RULE: Always check for built-in colliders* |
| Click through walls | Wall/floor/door collider is `CL_PHYSICS` only; the pointer ray ignores that layer | Give enclosing geometry mask `3` so it blocks the ray (**add-interactivity** → *Colliders*) |
| GLB has a clip but nothing moves, or only one part moves | A `pointer` (material) channel, or one clip per object | *RULE: Always check for animations* |
| Players get stuck on or inside a roof or wall | A `_collider` piece is inside-out (it blocks only from its front, `{baseDir}/references/blender-authoring.md` → *Collision sheets are one-sided*), often from a negative node scale | Compute each closed piece's signed volume in world space, with the node's full transform (a negative scale already flips the winding: count it once), flip the negative pieces or apply the scale and recalculate normals, re-export, and walk it in-world |

## Model Best Practices

- **50 MB per file is the hard deploy limit**, not a target: weigh each model against the scene's size budget (*Adding a model*, step 3). Triangle budgets per kind of model: **optimize-scene**.
- Prefer `.glb` over `.gltf`, PBR materials, and texture atlases to reduce draw calls.
- **Colour must live in the material or a texture: the Unity Explorer and the mobile app ignore vertex colours** (`COLOR_0`). A mesh coloured only by vertex paint, or by per-vertex colours from a browser/three.js port, draws in its material's base colour, white when none is set. Blender, the glTF Validator, browser viewers and the Bevy Explorer all show the colours, so the file can look right everywhere except where most players see it. Bake them into a texture or material base-colour factors before export (flat per-face colours: `{baseDir}/references/blender-authoring.md` → *Unify plain colors into one palette texture*).
- **Custom shaders do not survive glTF export** (animated water, for instance): rebuild the look with a video or animated texture (**advanced-rendering** → *GltfNodeModifiers*, **audio-video**).
- **For repeated content, point many entities at one shared `.glb`** rather than a near-identical file per copy: its meshes and textures are downloaded, converted and stored once. Draw calls and material count do not drop, since both track rendered objects; when merging is better: **optimize-scene** → Repeated Models.
- **Share textures across GLBs as external files** beside them, each URI a bare file name; a URI that leaves the folder makes the **whole model** fail to load. **Exception: a scene-emote GLB (`*_emote.glb`) keeps its textures embedded**, or the emote silently does not play. Details: `{baseDir}/references/blender-authoring.md` → *Exporting and rewriting GLBs*.
- **Post-export rewrites:** prefer Blender or `gltf-transform` to your own scripts. A script that misses a reference into the binary buffer can produce a file that parses and opens in Blender yet crashes the desktop client. Before writing one, read the same section.
- **A GLB's normal map is block-compressed** in the published scene, which can leave square steps on a shallow map over a mirror-like surface (calm water, a polished floor). Only a normal map set from code as a material's `bumpTexture` arrives uncompressed (on desktop; the mobile app does not render it): **advanced-rendering** → `references/rendering-patterns.md` → *Normal maps set from code*.
- ⚠️ **No Draco compression if the scene targets mobile.** The mobile app has no runtime Draco decoder: a Draco GLB loads there only from the published scene's **optimized assets** (decompressed server-side). In **any local, Creator Hub or QR mobile preview** it **fails to load silently**: no model, no console error, no placeholder. Export uncompressed (`npx @gltf-transform/cli optimize in.glb out.glb --compress false --instance false --palette false --flatten false --join false --simplify false`; when to add `--prune false`: **optimize-scene** → *Fix Heavy Models in Blender*) and reduce triangles or texture size instead; quantization, texture compression and mesh decimation are unaffected.
- **Skip `meshopt` compression too.** The mobile app has no meshopt decoder (its optimized-asset step decompresses only Draco), and desktop decodes it only through asset-bundle conversion (**optimize-scene** → *Local Asset Bundle Preview*); whenever the preview falls back to the raw GLTF the model does not load.

## Covered in other skills

- **Light fixtures in a GLB do not emit light**: add a `LightSource` to the entity or a child, or place a Smart Item light through the MCP (**lighting-environment**).
- **Text labels near models** must be clear of solid geometry: **advanced-rendering** → *TextShape (3D Text)*.
- **A model that follows the player** (held gun, torch, backpack): **player-avatar** → Held items vs cosmetic items.

## Example scenes

- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/54,-55-Testing-3d-models: many GLB variants (morph targets, rigged animation, external dependencies). Its Draco variant is a desktop capability test, not a recommendation, and it uses `models/`, not `assets/Models/`.
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/3,33-gltf-container-update: swapping a live model's `src` and mutating `visibleMeshesCollisionMask`.
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/88,-12-asset-load: preloading GLB, audio, texture and video with `AssetLoad`, and lazy-spawning a model on click.
