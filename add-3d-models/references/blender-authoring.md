# Authoring and editing scene models with Blender

Import a model from the scene's asset folders (or start from nothing), edit it, export it back, and check the result in the running preview.

Choose between headless Blender and the Blender MCP first: parent SKILL.md → *RULE: never fall back to headless silently*. Say which one you're on, and **never simulate Blender edits by hand-writing GLB binary data**. Every rule here applies to both. Ready-to-run `bpy` snippets: [`blender-patterns.md`](blender-patterns.md).

Running as a subagent, don't set up the MCP or choose the path on the user's behalf: work headless if the path was already chosen for you, otherwise report the pending decision to your caller with your recommendation.

## Path A: Headless Blender (CLI)

1. **Find the binary.** Try `blender --version`. If not on PATH: macOS keeps it at `/Applications/Blender.app/Contents/MacOS/Blender`; otherwise ask the user where Blender is installed (or to install it from [blender.org/download](https://www.blender.org/download/)).
2. **Write the script** to the scratchpad (not the scene folder), then run:

   ```bash
   blender --background --factory-startup --python edit_model.py
   ```

   `--factory-startup` skips the user's startup file and add-ons, so every run begins from the default scene (a cube, a light, a camera: delete them first). Read stdout/stderr: a traceback means the run did nothing after that point.

3. **State does not persist between runs.** A single script must do the whole job: import → edit → audits → export. To split work, save a `.blend` in the scratchpad (`bpy.ops.wm.save_as_mainfile(filepath=...)`) and reopen it with `blender --background scratch.blend --python next_step.py`.

4. **Verify without a viewport:**
   - **Numeric audits first**: the triangle-count and material-audit scripts in the patterns file, and the bounding-box script in [`model-patterns.md`](model-patterns.md).
   - **Rendered stills** when you need eyes on it: add a temporary camera + light, `bpy.ops.render.render(write_still=True)` to a scratchpad PNG, and Read the image. Do this **after** the export, or delete the camera and light before exporting.
   - **The scene preview** (e.g. **unity-explorer-mcp** screenshots) is the most honest check, once it shows the new export (Workflow step 4).

> If the official Blender MCP is connected, its `*_for_cli` tools (`execute_blender_code_for_cli`, `get_blendfile_summary_*_for_cli`) run code in a background Blender against a `.blend` file, without the GUI side running.

## Path B: Blender MCP (live editing in a running Blender)

Two Blender MCPs are in circulation, and `execute_blender_code` (the `bpy` executor that does most of the work) exists on both. Everything in this file applies to both. Read the session's tool names to tell which is connected:

- `get_objects_summary` / `get_object_detail_summary` / `search_api_docs` → the **official Blender Lab** server ([projects.blender.org/lab/blender_mcp](https://projects.blender.org/lab/blender_mcp), Blender 5.1+). It also has `get_screenshot_of_window_as_image`, `render_viewport_to_path`, and bundled docs search (`search_manual_docs`, `get_python_api_docs`).
- `get_scene_info` / `get_viewport_screenshot` plus Polyhaven/Sketchfab/Hyper3D asset tools → the **community** server ([ahujasid/blender-mcp](https://github.com/ahujasid/blender-mcp), Blender 3.0+, add-on "Blender MCP").

**The MCP executes generated Python in Blender with no guards.** Keep edits scoped to the scene's model files, and don't touch unrelated .blend data.

**Probe first** with a cheap read-only call (`get_objects_summary` or equivalent). If it errors, ask the user whether to open Blender; don't go headless silently. With no `mcp__blender__*` tools at all, don't ask the user to install it: work headless and mention the MCP in your report. If the user asks to install the MCP, or it still does not connect with Blender open: [`blender-mcp-setup.md`](blender-mcp-setup.md).

## Workflow: round-trip through the scene folder

1. **Start clean, but never wipe the user's work.** Headless with `--factory-startup`: delete the default cube, light and camera. On the MCP, inspect what's open first (`get_objects_summary`): delete the objects only if it's Blender's default startup scene. If the user has their own file open with unsaved content, ask before touching it, and work in a new empty scene/file instead of deleting their objects.
2. **Import the model from the scene's asset folder** (parent SKILL.md → *Asset folder conventions*): `bpy.ops.import_scene.gltf(filepath=...)`. Skip when authoring from scratch.
3. **Edit**, verifying as you go — viewport screenshots on the MCP (`get_screenshot_of_window_as_image` or the server's equivalent), numeric audits and rendered stills headless (Path A step 4).
4. **Run the pre-export checklist** (below), then **export back to the same path** as binary `.glb`, and confirm in the running preview that something you changed is visible before judging the edit.
5. **Re-audit placement if the bounding box or pivot changed**: the entity's `Transform` was tuned for the old geometry (parent SKILL.md → *RULE: Swapping a model `src`*).
6. **Keep working files out of the deploy.** Add any `.blend` saved in the scene folder to `.dclignore` (**deploy-scene**): source files are often the bulk of a project's size.

## Blender ↔ Decentraland axes

This matters when **placement is baked into the mesh** (world-space kit chunks, a scripted layout exported as one GLB, anything positioned in Blender rather than by a `Transform`): a wrong axis guess puts the geometry outside the parcels, where it is clipped with no error. A model built around its own origin needs none of it: the exporter's `+Y up` default lands it upright and the entity `Transform` places it.

**Mapping** for Blender Z-up, exported with the default glTF `+Y up` (the Explorer and the Creator Hub editor agree on it):

```
DCL (x, y, z)  =  (-blender_x,  blender_z,  -blender_y)
Blender (x, y, z) = (-dcl_x,  -dcl_z,  dcl_y)        # inverse — use this to place
```

In glTF terms: **glTF (x, y, z) → DCL (-x, y, z)**. Decentraland **mirrors the glTF X axis**; glTF `+Z` stays DCL `+Z`. Consequences:

- A piece's Blender **-Y** face points to **DCL +Z** at rotation 0, and its Blender **+X** side ends up at **DCL -X**.
- **Tipping a part:** a rotation of **+θ about Blender X** tips a slab standing along Blender +Z toward Blender **-Y**, that is, toward **DCL +Z**, the entity's forward (for angling a screen, lid or ramp).
- **A DCL yaw of +θ is a Blender rotation of −θ about Z** (DCL `+90°` = Blender `-90°`). The helper below applies that.
- The bounding-box script in [`model-patterns.md`](model-patterns.md) prints **glTF** axes: negate its X before comparing against scene bounds.

> **[UNVERIFIED]** The **Decentraland Tools** Blender add-on (`dcl-blender-toolkit`) converts positions for its composite exporter as `{x: bx, y: bz, z: -by}`, with **no X negation**, so layouts exported that way should land mirrored in X relative to this mapping. Check in-world before relying on it, and report a real mismatch via **report-sdk-issue**.

Placement helper (headless `bpy`, objects built at the Blender origin):

```python
import bpy, math, mathutils

def place(objs, dcl_x, dcl_z, rot_deg=0.0, dcl_y=0.0):
    """Move objects built at the origin to DCL (dcl_x, dcl_y, dcl_z), yawed rot_deg in DCL's sense."""
    bpy.context.view_layer.update()  # matrix_world is stale after setting location/rotation/scale
    rot = mathutils.Matrix.Rotation(math.radians(-rot_deg), 4, 'Z')
    tr  = mathutils.Matrix.Translation((-dcl_x, -dcl_z, dcl_y))
    for o in objs:
        o.matrix_world = tr @ rot @ o.matrix_world
    return objs
```

`matrix_world` is stale until the depsgraph updates: on an object whose `location`, `rotation_euler` or `scale` you just set, it still holds the old matrix (the identity on a new object). Call `bpy.context.view_layer.update()` before reading or composing it.

**Put the object origin at the world origin before exporting a world-baked chunk** (`scene.cursor.location = (0,0,0)` then `bpy.ops.object.origin_set(type='ORIGIN_CURSOR')`), so the mesh's local bounds equal its world bounds and the bounding-box script's numbers are the ones the scene boundary is checked against.

### RULE: probe the axes before baking the real thing

Never infer the convention from a symmetric test object: mirror and rotation errors are invisible on a box. Export a cheap **asymmetric probe** (a short bar along +X plus a different-length bar along +Z, or any model with one open side), place it at a known position, and look at it in the Explorer (**unity-explorer-mcp**): screenshot from a known camera pose, or walk into it and read the blocked position from `get_player_state`. Confirm the mapping, then bake the kit.

### Symptom: a world-baked mesh that vanishes

Only the portions outside the parcels are clipped, so a mesh that lands wholly outside (e.g. mirrored in X) disappears completely, with no error, even though the entity's `Transform.position` is inside the scene. The Explorer and the Creator Hub editor clip it the same way. The Creator Hub's `get_scene_metrics.entitiesOutOfBoundaries` is always empty under the Bevy renderer; under Babylon it is bounds-based and lists it. The tell is a contradiction:

- `explorer_get_scene_content_stats` counts the model's triangles, so the GLB loaded fine;
- `explorer_get_scene_content_breakdown` shows the source with N `renderers` and **`visibleRenderers: 0` from every viewpoint**;
- scene logs are clean.

Mesh size is not the cause: a single 36 × 30 m mesh wholly inside the bounds renders normally.

## RULE: No two faces in one plane; close T-junctions

The Explorer shows coplanar or near-coplanar faces as flicker (z-fighting), worse at a distance.

- Keep stacked layers (panels on walls, trim on frames, decals) **at least 1 cm** apart: 5 mm flickers, 1 cm held on desktop.
- Let pieces **meet instead of overlapping** with faces in one plane: a post stops at the underside of its lintel rather than running up into it with the same front face.
- After a boolean or knife cut, **split each edge at any vertex that lies on it, then weld** (edit-mode `bpy.ops.mesh.remove_doubles`, see below). A vertex sitting on another face's edge (a T-junction) leaves sub-pixel hairlines along the join. A copy of the outer face a few millimetres behind it hides what remains.
- **Weld an imported GLB with the edit-mode operator `bpy.ops.mesh.remove_doubles`**, which keeps custom normals. `bmesh.ops.remove_doubles` in a `bm.from_mesh` → `to_mesh` round trip rewrites them (glTF splits vertices at UV seams and hard edges), and a smooth model exports looking faceted. Deleting faces, `holes_fill`, `triangulate` and `Mesh.validate()` keep them. If normals are already lost, transfer them from an untouched copy (Data Transfer modifier, `data_types_loops={'CUSTOM_NORMAL'}`, `loop_mapping='POLYINTERP_NEAREST'`), then compare a front render with the original.

## RULE: Collision sheets are one-sided

A collision mesh blocks only from its front side, for players and for the third-person camera. A smooth invisible sheet over a tiled roof (so players walk over it instead of falling between tiles) also has to stop a camera that meets it from below, under the eaves: build such sheets with both windings, the reversed copy on its own vertices.

Players jump onto roofs, rocks and walls: check that no gap between solids lets an avatar drop into a space it cannot leave (the only way out is restarting the client).

## RULE: Keep models low-poly

The whole scene gets **10,000 triangles per parcel**. Per model: small props 100–500, medium objects 500–1,500, large buildings 1,500–5,000, hero pieces up to 10,000.

- Model low-poly from the start; decimation is a rescue tool for imported models, not a workflow.
- Never leave Subdivision Surface, Multires, or dense Bevel modifiers on at export: `export_apply=True` bakes them into the mesh.
- Delete faces the player can never see (undersides, occluded backs of wall-mounted props).
- **Count triangles before every export** (evaluated mesh, modifiers included — script in the patterns file) and report the number. Compare it with the scene's remaining budget too.

## RULE: Build interiors oversized

Rooms, corridors and doorways at real-world size read cramped in the third-person camera. Size the envelope from [`third-person-scale.md`](third-person-scale.md) and keep hand-scale props near life-size.

## RULE: All materials must be PBR (Principled BSDF)

The engine renders glTF **metallic-roughness PBR** only, and Blender's exporter translates only node setups built around a single **Principled BSDF**. Diffuse/Glossy/Mix graphs, procedural textures (Noise, Voronoi, gradients) and texture nodes routed through color ramps export wrong or are silently dropped.

- Every material: one Principled BSDF into the Material Output. Base Color, Metallic, Roughness, Normal, Emission, and Alpha translate cleanly.
- Procedural shading must be **baked to image textures** before export.
- Textures must be power-of-two and **at most 1024×1024**: the asset-bundle converter downscales anything larger (**optimize-scene**).
- Emissive surfaces: set Emission Color + Emission Strength on the Principled BSDF.

## RULE: No lights or cameras in the export

The engine does not read lights or cameras from GLB files; they only add file size. Delete them all before export, temporary ones for verification renders included, and export with `export_cameras=False` and `export_lights=False`. If the user asks to "light the model" in Blender, explain that scene lighting is done in the SDK (**lighting-environment**).

## RULE: Unify plain colors into one palette texture

Materials are one of the scarcest scene resources (**20 for a 1-parcel scene**, growing only logarithmically), and every extra one is an extra draw call. When models use flat colors, do NOT create one material per color:

- Build a **single small palette texture** (e.g. 64×64 with a grid of color swatches), one material with it as Base Color, and UV-map each face to the center of its swatch. Use `Closest` interpolation so swatch edges don't bleed. Scripts: [`blender-patterns.md`](blender-patterns.md).
- **Share the same palette across all the scene's plain-colored models**: same texture file = one material and one texture engine-side.
- Adding a color later means filling an unused swatch, not adding a material.

Likewise prefer one texture atlas over many small per-part textures.

## RULE: No materials on collider meshes

Collider meshes (name ending in `_collider`) are never rendered: the engine strips them to physics geometry (unless skinned, below). A material on one still counts against the scene's material limit and bloats the file. **Blender is not the engine:** an imported GLB brings its `_collider` meshes in as visible geometry, so hide or delete them before any preview render, or they show up as white boxes.

- Clear all material slots on every `_collider` mesh before export (`obj.data.materials.clear()`).
- Keep colliders ultra-low-poly: boxes, planes, or convex hulls approximating the visible shape, never a copy of the detailed mesh.
- Name them `<meshName>_collider`, keep them in the export, and set the entity's masks (parent SKILL.md → *RULE: Always check for built-in colliders*).
- A simple prop often needs no collider mesh: colliding on the visible mesh (`visibleMeshesCollisionMask: 3`) is fine under 10,000 visible triangles.
- **Never skin a `_collider` mesh to an armature.** The Explorer treats every skinned mesh as a *visible* mesh, whatever its name. A skinned `_collider` is **drawn** (grey, in its default material) and blocks nothing under the default masks; with a visible mask it collides in its bind pose, not where the animation puts it. The exporter skins a mesh that has an Armature modifier and vertices weighted to its vertex groups, which **Ctrl+P → With Automatic Weights / Armature Deform** sets up.
- **For a collider that follows a bone** (animated doors, stairs), parent it to the bone (**Ctrl+P → Bone**, no Armature modifier): it exports as a plain node under the bone, which the clip moves. Or animate the `_collider` *object* itself, or leave it out and drive an invisible `MeshCollider` box from code alongside the clip.

## RULE: Stay within scene limits

Check what the model adds against the scene's budget (full table in **optimize-scene**; `n` = parcel count):

- **Triangles**: `n × 10,000`. **Materials**: `log2(n+1) × 20`. **Textures**: `log2(n+1) × 10`.
- **File size**: 15 MB per parcel, 50 MB max per file; textures are usually the culprit.
- **Height**: limited by parcel count in Genesis City (20 m on 1 parcel, 46 m on 4), 330 m in Worlds and in the local preview (**optimize-scene** → *Scene Limits*). A tall model can break it even when its origin sits at y=0.

These are soft limits (except file size): exceeding them hurts performance but does not block publishing. When a model pushes the scene over, say so and propose reductions rather than silently exporting.

## Exporting and rewriting GLBs

**Share textures across GLBs as external files.** A texture embedded in a GLB is loaded once per GLB, even when other GLBs embed the same image. Export shared maps as external image files beside the GLBs (the asset-pack layout), one file with one name and identical bytes, so the client loads each once.

- **Exception: a scene-emote GLB (`*_emote.glb`) keeps its textures embedded.** `triggerSceneEmote` loads the file outside the scene's content mapping, so external textures are never found: the emote does not play, with no error, while the prompt still shows. Any tool that externalises textures must skip these files (**avatar-animations**).
- **Write each texture URI as a bare file name in the GLB's own folder.** A URI that leaves the folder (`../environment/wall.png`) is rejected (`/images/0/uri: '../environment/…' is invalid`) and the **whole model** fails to load, although the path is valid on disk. Moving a GLB means moving or copying its textures with it; identical copies cost nothing at deploy, since content is stored by hash. [UNVERIFIED: whether a sub-folder URI such as `textures/wall.png` loads.]

**Post-export rewrites.** Prefer Blender or `gltf-transform` to your own scripts. If you write one:

- **Follow every reference into the binary buffer**, including the two bufferViews of each sparse accessor (`sparse.indices`, `sparse.values`, which Blender writes for shape keys). A pass that renumbers bufferViews from `accessor.bufferView` alone leaves a file that parses, opens in Blender and passes vertex-count checks, and crashes the desktop client seconds into the scene.
- **Validate after any rewrite**: run the glTF Validator (`npx @gltf-transform/cli validate model.glb`) and check that every accessor still resolves to the same bytes as before.
- **Pad the JSON chunk with spaces (`0x20`) and the BIN chunk with zeros.** The Explorer renders a model with a NUL-padded JSON chunk, but `JSON.parse` on that chunk, as the scripts in [`model-patterns.md`](model-patterns.md) do, throws.

## Pre-export checklist

Scripts are in [`blender-patterns.md`](blender-patterns.md).

1. Triangle count verified against budget.
2. All materials are Principled BSDF; procedural shading baked; textures ≤1024 power-of-two; plain colors in one palette texture.
3. No lights, no cameras.
4. Collider meshes named `*_collider`, no material slots, low-poly, not skinned; sheets that must block from both sides built with both windings. After export, print each `_collider` node's POSITION accessor min/max (the bounding-box script in [`model-patterns.md`](model-patterns.md) filtered to that node, converted to DCL axes) and compare with its visible mesh: a count of collider nodes proves nothing.
5. Faces seen from both sides duplicated with reversed winding on their own vertices; no two faces in one plane (1 cm gaps); T-junctions from cuts split and welded.
6. Origin at **bottom-center** of the model so `Transform.position.y = 0` grounds it; rotation/scale applied (`transform_apply`).
7. Architecture sized from [`third-person-scale.md`](third-person-scale.md), props near human scale.
8. Timeline at rest: `scene.frame_set(scene.frame_start)`. The exporter writes each node's transform as it is at the current frame, so a timeline left mid-animation exports doors out of place.
9. Unused colour attributes and UV maps deleted (Object Data → Color Attributes / UV Maps). Blender exports every one; the client ignores the extra ones (`Unknown vertex attribute COLOR_1`) but still downloads their bytes. Keep a second UV map only if a material samples it.
10. Export as binary `.glb`, **+Y up** (the exporter default), `export_apply=True`, `export_cameras=False`, `export_lights=False`, and `export_animation_mode='ACTIVE_ACTIONS'` if the file contains animations (the default mode leaks every action in the .blend into the GLB).
