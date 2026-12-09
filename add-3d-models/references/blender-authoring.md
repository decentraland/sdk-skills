# Authoring and editing scene models with Blender

Drive Blender to create and edit the GLB models of a Decentraland scene: import a model from the scene's asset folders (or start from nothing), edit it, export it back, and check the result in the running preview.

There are two ways to drive Blender — **headless CLI** and the **Blender MCP** (comparison table in the parent SKILL.md). Whichever path you take, say explicitly which one you're on — never let the user believe the MCP did work the CLI did, or vice versa — and **never simulate Blender edits by hand-writing GLB binary data**. Every rule in this file (low-poly, PBR, palette textures, colliders, limits, export flags) applies identically on both paths. Ready-to-run `bpy` snippets for all the patterns below live in [`blender-patterns.md`](blender-patterns.md).

Running as a subagent, don't set up the MCP or make the path choice on the user's behalf — work headless if the path was already chosen for you, otherwise report the pending decision to your caller with your recommendation.

## Path A: Headless Blender (CLI) — no installation beyond Blender

Any session where Blender is installed can do this; there is nothing to configure or register.

1. **Find the binary.** Try `blender --version`. If not on PATH: macOS keeps it at `/Applications/Blender.app/Contents/MacOS/Blender`; otherwise ask the user where Blender is installed (or to install it from [blender.org/download](https://www.blender.org/download/)).
2. **Write the script** to the scratchpad (not the scene folder), then run:

   ```bash
   blender --background --factory-startup --python edit_model.py
   ```

   `--factory-startup` skips the user's startup file and add-ons, so every run begins from the same predictable default scene (a cube, a light, a camera — delete them first, script in the patterns file). Script `print()` output and tracebacks come back on stdout/stderr — read them; a traceback means the run did nothing after that point.

3. **Each run is a fresh Blender — state does not persist between runs.** A single script must do the whole job: import → edit → audits → export. To split work across runs, save a `.blend` in the scratchpad (`bpy.ops.wm.save_as_mainfile(filepath=...)`) and reopen it with `blender --background scratch.blend --python next_step.py`. Keep working `.blend` files out of the scene folder, or add them to `.dclignore` (see **deploy-scene**).

4. **Verification without a viewport.** No screenshots here — verify with:
   - **Numeric audits first**: the triangle-count, material-audit, and bounding-box scripts in the patterns file print everything the rules below need.
   - **Rendered stills** when you need eyes on it: add a temporary camera + light, `bpy.ops.render.render(write_still=True)` to a scratchpad PNG, and Read the image. Do this **after** the export (or delete the camera/light before exporting) — lights and cameras must never end up in the GLB.
   - **The scene preview**: verifying in-world (e.g. via **unity-explorer-mcp** screenshots) is the most honest check, once you have confirmed the preview shows the new export (Workflow step 4).

> If the official Blender MCP happens to be connected, it also exposes `*_for_cli` tools (`execute_blender_code_for_cli`, `get_blendfile_summary_*_for_cli`) that run code in a background Blender against a `.blend` file — a middle ground that doesn't need the GUI side running.

## Path B: Blender MCP — live editing in a running Blender

The connected `mcp__blender__*` tools are self-describing — each carries its name, arguments, and output shape; treat that as the authoritative tool catalog. Two distinct Blender MCPs are in circulation, and `execute_blender_code` exists on both — read the session's tool names to tell which is connected:

- `get_objects_summary` / `get_object_detail_summary` / `search_api_docs` → the **official Blender Lab** server ([projects.blender.org/lab/blender_mcp](https://projects.blender.org/lab/blender_mcp), Blender 5.1+, add-on id `mcp` — the one Setup below installs). It exposes inspection tools (`get_objects_summary`, `get_screenshot_of_window_as_image`, `render_viewport_to_path`), bundled documentation search (`search_api_docs`, `search_manual_docs`, `get_python_api_docs`), and the `bpy` executor `execute_blender_code` — the bulk of real work happens through `bpy`.
- `get_scene_info` / `get_viewport_screenshot` plus Polyhaven/Sketchfab/Hyper3D asset tools → the **community** server ([ahujasid/blender-mcp](https://github.com/ahujasid/blender-mcp), Blender 3.0+, add-on "Blender MCP").

Everything in this file applies to both.

### Setup (once per session)

The Blender MCP has three parts, and all three must be alive for tools to work ([source + docs](https://projects.blender.org/lab/blender_mcp)):

```
MCP client (this agent) ⇐ MCP/stdio ⇒ blender-mcp (Python process) ⇐ TCP localhost:9876 ⇒ MCP add-on inside Blender
```

> **Security note (from the official docs):** the MCP server executes generated Python in Blender with no guards. Keep edits scoped to the scene's model files, and don't touch unrelated .blend data.

1. **Probe.** If `mcp__blender__*` tools are available in the session, call a cheap read-only one (`get_objects_summary` or equivalent):
   - **Answers** → everything is running; skip to the workflow.
   - **Connection error** → the client side is configured but Blender's side is down: Blender isn't running, the add-on is missing/disabled, or its bridge server isn't started. **Ask the user whether to open Blender so the MCP can connect — do not silently fall back to headless** (see the RULE in the parent SKILL.md). If they say yes, go to step 3.

   If no `mcp__blender__*` tools exist in the session, the MCP was never configured (or was registered after session start — registration only binds on a new session). Don't ask the user to install it — proceed headless (Path A — no installs) and mention in your report that the MCP exists as an option for live, interactive editing; continue with step 2 only if they ask for it.

2. **Install and register (first time only).** Confirm each requirement with the user rather than assuming:
   - **Blender 5.1 or newer.** The MCP add-on's manifest requires `blender_version_min = 5.1.0` — it will not install on older Blender. Check with `blender --version` or ask; if too old, the user must update via [blender.org/download](https://www.blender.org/download/).
   - **The MCP add-on** (id `mcp`, by Blender Lab). From [blender.org/lab/mcp-server](https://www.blender.org/lab/mcp-server/), drag the **"Drag and Drop into Blender"** button into a Blender window — **twice**: the first drop adds the Blender Lab extension repository (`lab.blender.org`), the second installs the add-on. Alternatively download the zip and use Preferences → Get Extensions → **Install from Disk** ([manual](https://docs.blender.org/manual/en/latest/editors/preferences/extensions.html#install)).
   - **Allow Online Access** must be enabled (Preferences → System → Network) — the add-on refuses to start its bridge without it and reports *"Online access must be enabled in the system preferences"*.
   - **The MCP server package**, cloned locally (needs `git` and [`uv`](https://docs.astral.sh/uv/), Python ≥ 3.10):

     ```bash
     cd $HOME && git clone https://projects.blender.org/lab/blender_mcp.git
     ```

   - **Register with the MCP client.** For Claude Code:

     ```bash
     claude mcp add --scope user blender -- uv --directory $HOME/blender_mcp/mcp run blender-mcp
     ```

     For other clients, the equivalent config-file entry ([setup wiki](https://projects.blender.org/lab/blender_mcp/wiki/Setup); replace `$HOME` with an absolute path if the client doesn't expand variables):

     ```json
     { "mcpServers": { "blender": { "command": "uv", "args": ["--directory", "$HOME/blender_mcp/mcp", "run", "blender-mcp"] } } }
     ```

     Clients that support MCP bundles (e.g. Claude Desktop) can instead install the `.mcpb` package from the [releases page](https://projects.blender.org/lab/blender_mcp/releases).

   - **Registration is not binding.** MCP tools load at session start, so after registering, the user must restart the session/agent for `mcp__blender__*` tools to appear. Say so explicitly — and offer to proceed headless in the meantime rather than blocking on the restart.

3. **Start Blender's side.** Have the user launch Blender (5.1+). The add-on's bridge server **auto-starts by default** a few seconds after launch; if tools still can't connect, check Preferences → Add-ons → **MCP**: any startup error is shown there, and a **Start/Stop** button plus Host/Port settings (default `localhost:9876`) let them start it manually. Then re-probe (step 1).

### Troubleshooting

| Symptom | Cause | Fix |
| --- | --- | --- |
| Add-on won't install / not listed in Get Extensions | Blender older than 5.1 | Update Blender ([blender.org/download](https://www.blender.org/download/)) |
| Add-on error: "Online access must be enabled…" | Blender's online access is off | Preferences → System → Network → **Allow Online Access** |
| `mcp__blender__*` tools absent from session | MCP never registered, or registered mid-session | Recommend headless (Path A), or setup step 2 + session restart |
| Tools exist but every call fails to connect | Blender closed, add-on disabled, or bridge not started | Setup step 3 — check the add-on's preferences panel for the startup error |
| `uv: command not found` when the client launches the server | `uv` not installed | Install per [docs.astral.sh/uv](https://docs.astral.sh/uv/) |
| Server can't reach Blender on a custom port | Add-on port changed but server still on 9876 | Match them: add-on prefs Host/Port vs `BLENDER_MCP_HOST`/`BLENDER_MCP_PORT` env vars on the server |
| Client config with `$HOME` fails | Client doesn't expand variables | Use the absolute path |

For anything deeper, point the user to the official docs: [blender.org/lab/mcp-server](https://www.blender.org/lab/mcp-server/) and the [project wiki](https://projects.blender.org/lab/blender_mcp/wiki/Setup).

## Workflow: round-trip through the scene folder

1. **Start clean — but never wipe the user's work.** Headless with `--factory-startup` starts from the default scene; just delete the default cube/light/camera. On the MCP, first inspect what's open (`get_objects_summary`): if it's Blender's default startup scene, delete those objects and proceed; if the user has their own file open with unsaved content, ask before touching it — work in a new empty scene/file instead of deleting their objects.
2. **Import the model from the scene's asset folder** (`assets/Models/`, or wherever the scene keeps it — check first, see the asset folder conventions in the parent SKILL.md): `bpy.ops.import_scene.gltf(filepath=...)`. Skip when authoring from scratch.
3. **Edit**, verifying as you go — viewport screenshots on the MCP (`get_screenshot_of_window_as_image` or the server's equivalent), numeric audits and rendered stills headless (Path A step 4).
4. **Run the pre-export checklist** (below), then **export back to the same path** as binary `.glb`, and confirm in the running preview that something you changed is visible before judging the edit.
5. **Re-audit placement if the bounding box or pivot changed.** The entity's `Transform` was tuned for the old geometry; follow the model-swap audit in the parent SKILL.md (native bounding box → scale → pivot → world-space bounds vs. scene limits).
6. **Keep working files out of the deploy.** If you save a `.blend` alongside the scene, add it to `.dclignore` (see **deploy-scene**) — source files are often the bulk of a project's size and are never needed at runtime.

## Blender ↔ Decentraland axes

For a model built around its own origin this does not matter — the exporter's `+Y up` default lands it upright and the entity `Transform` places it. It matters the moment **placement is baked into the mesh** (world-space kit chunks, a scripted layout exported as one GLB, anything positioned in Blender rather than by a `Transform`). Get it wrong and the geometry lands outside the scene. Everything outside the parcels is clipped with no error, so a whole chunk that lands outside vanishes completely — see *Symptom* below.

**Mapping** — observed in-world 2026-10-08 (two independent asymmetric checks in the Explorer: an aircraft cabin with one open end, and a desk with an off-centre monitor viewed with a 180° Y rotation), then confirmed in both renderers' source (see *Why* below). Blender Z-up, exported with the default glTF `+Y up`:

```
DCL (x, y, z)  =  (-blender_x,  blender_z,  -blender_y)
Blender (x, y, z) = (-dcl_x,  -dcl_z,  dcl_y)        # inverse — use this to place
```

Equivalently, in glTF terms: **glTF (x, y, z) → DCL (-x, y, z)** — Decentraland **mirrors the glTF X axis**; glTF `+Z` stays DCL `+Z`. Consequences worth remembering:

- A piece's Blender **-Y** face points to **DCL +Z** at rotation 0.
- A piece's Blender **+X** side ends up at **DCL -X**.
- **Tipping a part:** a rotation of **+θ about Blender X** tips a slab standing along Blender +Z toward Blender **-Y** — that is, toward **DCL +Z**, the entity's forward. Useful when angling a screen, lid or ramp in Blender and predicting which way it leans in-world.
- Because of the mirror, **a DCL yaw of +θ is a Blender rotation of −θ about Z** (e.g. DCL `+90°` = Blender `-90°`). The helper below applies that.
- The bounding-box script in [`model-patterns.md`](model-patterns.md) prints **glTF** axes. Negate its X before comparing against scene bounds: `dclMinX = -gltfMaxX`, `dclMaxX = -gltfMinX`. (Y and Z carry over.)

*Why, for anyone tempted to re-derive it:* both renderers apply the standard right-handed→left-handed conversion as an **X negation**, and nothing downstream re-flips it. The Unity client uses Decentraland's glTFast fork (`decentraland/unity-gltf`), which negates X on node translations and on every position/normal/tangent; the GLB root is reparented with an identity local TRS and the scene root is a pure parcel translation. The Creator Hub inspector uses Babylon 8.7 with `useRightHandedSystem` left at `false` and the glTF loader in `AUTO`, which puts `rotation = 180° about Y` + `scaling = (1, 1, -1)` on the `__root__` node — composed, also glTF (x, y, z) → (-x, y, z). So editor and client agree; a model that looks right in one looks right in the other.

> **Caveat, flagged not resolved:** the *exporter* half of the chain (Blender `+Y up` → glTF `(bx, bz, -by)`) is the standard `io_scene_gltf2` swizzle but was not read from source here. And Decentraland's own **Decentraland Tools** Blender add-on (`dcl-blender-toolkit`) converts positions for its composite exporter as `{x: bx, y: bz, z: -by}` — that is Blender→**glTF**, with **no X negation**, so layouts exported that way should land mirrored in X relative to the mapping above. Verify empirically before relying on either path, and report a real mismatch via **report-sdk-issue**.

Placement helper (headless `bpy`, objects built at the Blender origin):

```python
import bpy, math, mathutils

def place(objs, dcl_x, dcl_z, rot_deg=0.0, dcl_y=0.0):
    """Move objects built at the origin to DCL (dcl_x, dcl_y, dcl_z), yawed rot_deg in DCL's sense.

    Because DCL mirrors X, a DCL yaw of +θ is a Blender rotation of −θ about Z.
    """
    bpy.context.view_layer.update()  # matrix_world is stale after setting location/rotation/scale
    rot = mathutils.Matrix.Rotation(math.radians(-rot_deg), 4, 'Z')
    tr  = mathutils.Matrix.Translation((-dcl_x, -dcl_z, dcl_y))
    for o in objs:
        o.matrix_world = tr @ rot @ o.matrix_world
    return objs
```

`matrix_world` is stale until the depsgraph updates: on an object whose `location`, `rotation_euler` or `scale` you just set, it still holds the old matrix (the identity on a new object). Call `bpy.context.view_layer.update()` before reading or composing it (tested in Blender 5.1).

**Put the object origin at the world origin before exporting a world-baked chunk** (`scene.cursor.location = (0,0,0)` then `bpy.ops.object.origin_set(type='ORIGIN_CURSOR')`), so the exported node carries no translation and the mesh's local bounds equal its world bounds. Keeping local and world bounds identical means the bounding-box script's numbers are the numbers the scene boundary is checked against.

### Symptom: a world-baked mesh that vanishes

The parent SKILL.md's bounding-box rule assumes a model built around its own origin and positioned by `Transform`. The moment you **bake world-space placement into the mesh** — merged floor/wall chunks for a whole zone, a kitbashed layout exported as one GLB, anything placed by a script in Blender rather than by an entity `Transform` — the model's placement depends on the **axis convention of the exporter**, and a wrong guess puts the geometry outside the scene while every number you can read still looks right.

**Failure mode (observed 2026-10-08):** rendering is clipped at the scene boundary, so **only the portions of a mesh that fall outside the parcels disappear — the rest of the model stays visible**. That is what makes a bad axis guess so confusing: when the whole baked mesh lands outside (e.g. mirrored in X), **all** of it is clipped, with no error, even though the entity's own `Transform.position` is inside the scene. Both the Explorer and the Creator Hub editor clip it the same way, and the Creator Hub's `get_scene_metrics.entitiesOutOfBoundaries` did **not** list it — under the Bevy renderer that list is always empty; under Babylon it is bounds-based and would. The tell is a contradiction between two reads:

- `explorer_get_scene_content_stats` counts the model's triangles — so the GLB loaded fine;
- `explorer_get_scene_content_breakdown` shows the source with N `renderers` and **`visibleRenderers: 0` from every viewpoint**;
- scene logs are clean.

Size is not the cause: a single 36 × 30 m mesh wholly inside the bounds rendered normally in the same scene.

### RULE: probe the axes before baking the real thing

Never infer the convention from a symmetric test object — mirror and rotation errors are invisible on a box. Export a cheap **asymmetric probe** (a short bar along +X plus a different-length bar along +Z; or any model with one open side), place it at a known position, and look at it in the Explorer (**unity-explorer-mcp**): screenshot from a known camera pose, and/or walk into it and read the blocked position from `get_player_state`. Confirm the mapping, then bake the kit.

## RULE: No two faces in one plane; close T-junctions

The Explorer shows coplanar or near-coplanar faces as flicker (z-fighting), worse at a distance. Observed 2026-11: paper panels 5 mm in front of window frames and board backings 5 mm in front of a wall flickered; 1 cm held on desktop.

- Keep stacked layers (panels on walls, trim on frames, decals) **at least 1 cm** apart.
- Let pieces **meet instead of overlapping** with faces in one plane: a post stops at the underside of its lintel rather than running up into it with the same front face.
- After a boolean or knife cut, **split each edge at any vertex that lies on it, then weld** (edit-mode `bpy.ops.mesh.remove_doubles`, see below). A vertex sitting on another face's edge (a T-junction) leaves sub-pixel hairlines along the join. A copy of the outer face a few millimetres behind it hides what remains: a crack then shows the same surface instead of light.
- **Welding an imported GLB with `bmesh.ops.remove_doubles` rewrites its stored normals.** glTF splits vertices at UV seams and hard edges; merging them in a `bm.from_mesh` → `to_mesh` round trip changed about half the corner normals of a smooth model and the export looked faceted (tested in Blender 5.1, 2026-11). Deleting faces, `holes_fill`, `triangulate` and `Mesh.validate()` keep them. Weld with the edit-mode operator `bpy.ops.mesh.remove_doubles`, which keeps custom normals. If normals are already lost, transfer them from an untouched copy (Data Transfer modifier, `data_types_loops={'CUSTOM_NORMAL'}`, `loop_mapping='POLYINTERP_NEAREST'`), then compare a front render with the original.

## RULE: Collision sheets are one-sided

A collision mesh blocks only from its front side, for players and for the third-person camera. A smooth invisible sheet over a tiled roof (so players who jump onto it walk over it instead of falling between tiles into the building) also has to stop a camera that meets it from below, under the eaves: build such sheets with both windings, the reversed copy on its own vertices. Players jump onto roofs, rocks and walls in Decentraland — check that no gap between solids lets an avatar drop into a space it cannot leave (the only way out is restarting the client).

## RULE: Keep models low-poly

Decentraland's triangle budget is **10,000 triangles per parcel** for the whole scene (see **optimize-scene** for all limits). Budget per model:

| Model role       | Triangles     |
| ---------------- | ------------- |
| Small props      | 100–500       |
| Medium objects   | 500–1,500     |
| Large buildings  | 1,500–5,000   |
| Hero pieces      | up to 10,000  |

- Model low-poly from the start; don't sculpt high and decimate as a routine (decimation is a rescue tool for imported models, not a workflow).
- Never leave Subdivision Surface, Multires, or dense Bevel modifiers on at export — if a modifier is doing visual work, keep its level low and remember `export_apply=True` bakes it into the exported mesh.
- Delete faces the player can never see (undersides, occluded backs of wall-mounted props); enable back-face culling instead of doubling geometry.
- **Count triangles before every export** (evaluated mesh, modifiers included — script in the patterns file) and report the number. Compare against the scene's remaining budget, not just the per-model guideline.

## RULE: Build interiors oversized — Decentraland is played in third person

Rooms, corridors and doorways modelled at real-world size read cramped in Decentraland's third-person camera. Size the envelope from the table in "RULE: Scale interiors up for the third-person camera" in the parent SKILL.md (the canonical copy), and keep hand-scale props near life-size.

## RULE: All materials must be PBR (Principled BSDF)

The engine renders glTF **metallic-roughness PBR** materials only, and Blender's glTF exporter can only translate node setups built around a single **Principled BSDF** into that format. Anything else — Diffuse/Glossy/Mix shader graphs, procedural textures (Noise, Voronoi, gradients), texture nodes routed through color ramps — exports wrong or gets silently dropped.

- Every material: one Principled BSDF into the Material Output. Base Color, Metallic, Roughness, Normal, Emission, and Alpha translate cleanly.
- Procedural shading must be **baked to image textures** before export.
- Textures must be power-of-two and **at most 1024×1024** — the asset-bundle converter downscales anything larger, so authoring above 1024 wastes file size (see **optimize-scene**).
- Emissive surfaces: set Emission Color + Emission Strength on the Principled BSDF — this renders as expected in the engine.

## RULE: No lights or cameras in the export

The engine does not read lights or cameras from GLB files — they add file size and clutter for zero effect. Scene lighting is done through the SDK instead (see **lighting-environment**).

- Delete all light and camera objects before export (the default startup scene has one of each; a temp camera/light added for a headless verification render counts too).
- Belt-and-braces: export with `export_cameras=False` and `export_lights=False`.
- If the user asks to "light the model" in Blender, explain that lighting must be done in the SDK and point them to **lighting-environment**; Blender lights only affect Blender's own renders.

## RULE: Unify plain colors into one palette texture

Materials are one of the scarcest scene resources (**20 materials for a 1-parcel scene**, growing only logarithmically — see **optimize-scene**), and every extra material is an extra draw call. When a model (or a set of models) uses flat colors, do NOT create one material per color:

- Build a **single small palette texture** (e.g. 64×64 with a grid of color swatches), one material with that texture as Base Color, and UV-map each face to the center of its swatch. Use `Closest` interpolation so swatch edges don't bleed.
- **Share the same palette across all the scene's plain-colored models** — same texture file = one material and one texture engine-side.
- Adding a color later means filling an unused swatch, not adding a material.
- Full `bpy` scripts (build the palette image, assign faces to swatches) are in [`blender-patterns.md`](blender-patterns.md).

The same logic applies beyond plain colors: prefer one texture atlas over many small per-part textures.

## RULE: No materials on collider meshes

Collider meshes (name ending in `_collider`) are never rendered — the engine strips them to physics geometry (unless skinned: last bullet below). **Blender is not the engine:** an imported GLB brings its `_collider` meshes in as ordinary visible geometry, so hide or delete them before any preview render, or they show up as white boxes. A material on a collider mesh still counts against the scene's material limit and bloats the file for zero visual effect.

- Clear all material slots on every `_collider` mesh before export (`obj.data.materials.clear()`).
- Keep colliders ultra-low-poly: boxes, planes, or convex hulls approximating the visible shape — never a copy of the detailed mesh.
- Name them `<meshName>_collider` and keep them in the export; the entity then needs `visibleMeshesCollisionMask: 0, invisibleMeshesCollisionMask: 3` on its `GltfContainer` (see the parent SKILL.md for the mask patterns).
- Simple props often don't need a collider mesh at all — colliding on the visible mesh (`visibleMeshesCollisionMask: 3`) is fine when the visible mesh is already low-poly: under 10,000 visible triangles, the threshold above which the Creator Hub warns. Above it, add a `_collider` mesh.
- **Never skin a `_collider` mesh to an armature.** The Explorer treats every skinned mesh as a *visible* mesh, whatever its name (unity-explorer `GLTFContainer/Utils.cs`: skinned renderers go to the visible-collider list, never the `_collider` list). So a skinned `_collider` is **drawn** (grey, in its default material) and blocks nothing under the default masks; with a visible mask it collides in its bind pose, not where the animation puts it. Animated doors and stairs built this way showed grey slabs in their doorways (2026-10). The glTF exporter skins a mesh when it has an Armature modifier and vertices weighted to its vertex groups (`io_scene_gltf2` `blender/exp/nodes.py` `gather_skin`), which **Ctrl+P → With Automatic Weights / Armature Deform** sets up. For a collider that follows a bone, parent it to the bone instead (**Ctrl+P → Bone**, no Armature modifier): it exports as a plain node under the bone, which the clip moves. Or animate the `_collider` *object* itself, or leave it out and drive an invisible `MeshCollider` box from code alongside the clip.

## RULE: Stay within scene limits

Before exporting, check what the model adds against the scene's budget (formulas and full table in **optimize-scene**; `n` = parcel count):

- **Triangles**: `n × 10,000` scene-wide — count the evaluated mesh before export.
- **Materials**: `log2(n+1) × 20` scene-wide — merge, use the palette pattern, reuse textures across models.
- **Textures**: `log2(n+1) × 10` scene-wide — power-of-two, ≤1024×1024.
- **File size**: 15 MB per parcel, 50 MB max per file — keep GLBs well under this; textures are usually the culprit.
- **Height**: 330 m for every scene, regardless of parcel count — a tall model can break the height limit even when its origin sits at y=0. Geometry above ~200 m may suffer multiplayer sync issues.

These are soft limits (except file size) — exceeding them hurts performance but does not block publishing. When a model pushes the scene over, say so and propose reductions rather than silently exporting.

## Pre-export checklist

Run through this before every export (scripts for each check in [`blender-patterns.md`](blender-patterns.md)):

1. Triangle count verified against budget.
2. All materials are Principled BSDF; procedural shading baked; textures ≤1024 power-of-two.
3. Plain colors unified into a palette texture, not per-color materials.
4. No lights, no cameras.
5. Collider meshes named `*_collider`, no material slots, low-poly; sheets that must block from both sides built with both windings. After export, check each `_collider` node's bounds against its visible mesh: print each `_collider` node's POSITION accessor min/max (the bounding-box script in [`model-patterns.md`](model-patterns.md) filtered to that node, converted to DCL axes). A count of collider nodes proves nothing.
6. Faces seen from both sides duplicated with reversed winding on their own vertices; no two faces in one plane (1 cm gaps); T-junctions from cuts split and welded.
7. Origin at **bottom-center** of the model so `Transform.position.y = 0` grounds it; rotation/scale applied (`transform_apply`).
8. For architecture: envelope sized from the third-person table in the parent SKILL.md, props near human scale.
9. Timeline at rest: `scene.frame_set(scene.frame_start)` so animated objects export in their rest pose. The exporter writes each node's transform as it is at the current frame (observed 2026-11: doors exported up to 1.5 m off because the timeline sat mid-animation).
10. Unused colour attributes and UV maps deleted (Object Data → Color Attributes / UV Maps). Blender exports every one; a preview logged the extra ones as `Unknown vertex attribute COLOR_1` and ignored them while still downloading their bytes (observed 2026-09, 204 attributes in 39 GLBs, 1.25 MB). Keep a second UV map only if a material samples it.
11. Export as binary `.glb`, **+Y up** (exporter default — Decentraland is Y-up; a Z-up export loads tipped over), `export_apply=True`, `export_cameras=False`, `export_lights=False`, and `export_animation_mode='ACTIVE_ACTIONS'` if the file contains animations (the default mode leaks every action in the .blend into the GLB).

## Cross-References

- Parent **add-3d-models** SKILL.md — placing the exported GLB, collider masks, bounding-box audit after a model changes, asset folder conventions
- **optimize-scene** — full scene-limit table, texture sizing, back-face culling, `.dclignore`
- **advanced-rendering** — how the exported PBR materials surface in the SDK (`Material.setPbrMaterial`, texture modes)
- **animations-tweens** — playing the GLB's animation clips with `Animator`
- **lighting-environment** — lighting the scene through the SDK (since GLB lights are ignored)
- **unity-explorer-mcp** — verifying the edited model in-world with screenshots
