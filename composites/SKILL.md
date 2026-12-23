---
name: composites
description: "Reference for the Decentraland `.composite` JSON format that declares the initial entities of a scene in `assets/scene/main.composite`. Use when authoring a main.composite from scratch, or when editing one by hand or merging a generated layout into it because the Creator Hub MCP is not available (see creator-hub-mcp — the MCP is always preferred for an existing scene). For scaffolding a whole scene project see create-scene."
---

# Composites

Work in this order for EVERY composite you author or edit: the Gate, Step 0 (bounds), write, the checklist for your mode, the build.

| Read | When |
| --- | --- |
| `{baseDir}/composite-reference.md` | Writing any entity: `jsonSchema` rules, entity IDs, component JSON shapes, asset-pack components, fetching composite entities from TypeScript |
| `{baseDir}/composite-reference.md` → *Editing an existing composite (edit mode)* | Before hand-editing a file that contains `inspector::*` |
| `{baseDir}/references/runtime-spawning.md` | Instancing a `.composite` from code while the scene runs |

## Gate — use the Creator Hub MCP instead of editing the file (check FIRST)

**Hand-editing `main.composite`, `main.crdt` or `scene.json` is the fallback, not the default.** If a Creator Hub is involved, first pick your row of the decision ladder in **creator-hub-mcp** → *RULE — the MCP is the way to change the scene graph*. The file workflow applies in full only on its "No Creator Hub in play" row (CLI-only project, CI, the app closed by choice), or after the user declines the MCP and closes the scene.

Through the MCP, use two parts of this skill: Step 0, and the component shapes in the reference (`set_component` takes the same JSON the composite stores).

## Step 0 — Read scene.json and Compute Bounds (MANDATORY)

**Before writing a single entity position, compute the bounds** from every `"x,y"` string in `scene.parcels`:

```
parcelsWide = max(parcel_x) - min(parcel_x) + 1
parcelsDeep = max(parcel_y) - min(parcel_y) + 1

maxX = parcelsWide * 16
maxZ = parcelsDeep * 16
```

Valid positions: **X in [0, maxX], Z in [0, maxZ]**. Negative or larger values do not render.

### Step 0b — Account for 3D Model Bounding Boxes (MANDATORY for GLB models)

**A model's `Transform.position` is its local origin, NOT its visual extent.** Trees commonly extend 6–12 m _beyond_ their origin in one or more directions: one placed at x=2 can render at x=–10, outside the scene. A column may reach under 1 m.

- **Measure per model** with the bounding-box script in `{baseDir}/../add-3d-models/references/model-patterns.md` → *Bounding Box Calculation Script*. It applies node-level transforms (raw accessor `min`/`max` alone are not reliable: a model whose accessors say 0.6 m can carry a 24× node scale and render at 14 m), and **add-3d-models** → *RULE: Check bounding boxes before placing models* converts the printed glTF extents to DCL axes (the engine mirrors glTF X).
- Place a model only where its whole box, plus a margin of at least 1 m, fits inside `[0, maxX]` × `[0, maxZ]`.
- **Size architecture for the third-person camera, not realistic scale**, at bounds time, since oversized rooms change how much area a floorplan needs: **add-3d-models** → "RULE: Scale interiors up for the third-person camera".

### Never change scene.json parcel count without explicit user instruction

**If the design needs more space than the parcels allow, ask the user whether to add parcels.** Don't add them silently, and don't compress the design (stacking rooms vertically, shrinking them below third-person scale) to avoid asking. In Genesis City the deploying wallet must **own or rent** the added parcels; in a World it might be an option. If the user declines, make the scene as rich as possible within the existing bounds.

## Generating a layout (fallback)

For many static entities from a table, a loop or a generator, when the Gate leaves you on the file route (order: **sdk-scenes** → *How static content gets into the composite*). `{baseDir}/scripts/write-composite.mjs` (Node ≥ 18, no dependencies) merges a layout list into `assets/scene/main.composite`: it keeps every existing entity and component, allocates ids above the file's highest, writes the Transform, Name, model or primitive, collider and material, and in edit mode does the `inspector::*` registration. Run it; its header documents every option.

1. Do Step 0 and the per-model checks of the authoring checklist (animations, `_collider` meshes) first.
2. Write the layout under `tools/` (listed in `.dclignore`): a JSON array, or an `.mjs` whose default export returns it. One entry per entity, parents before children:
   - `name` (required, unique); `model: 'assets/Models/x.glb'` or `shape: 'box' | 'plane' | 'cylinder' | 'sphere'`; neither = an empty parent.
   - `position: [x, y, z]`, `rotation: [x, y, z]` in Euler degrees (as `Quaternion.fromEulerDegrees`) or `{x, y, z, w}`, `scale: [x, y, z]` or one number.
   - `parent`: the name of an earlier entry or of an entity already in the composite.
   - `collider`: a model's `{ visible, invisible }` masks (default `0` / `3`; `false` sets both to `0`); a shape's `MeshCollider` mask (default `3`) or `false` for none. Anything else is refused. `color: '#rrggbb'` for a shape.
   - `group: true` on the empty parent of a family: it opens collapsed in the entity tree (authoring checklist → *Mass-placed entities are grouped*).
3. With the scene closed in the Creator Hub, from the scene root: `node {baseDir}/scripts/write-composite.mjs tools/layout.mjs`. It refuses while an `sdk-commands start --data-layer` process runs (the scene is open), and while the Hub app runs at all until you pass `--scene-closed`, because under the Babylon renderer the data layer lives inside the app. **Pass `--scene-closed` only after the user confirms this scene is closed.** `--dry-run` reports without writing.
4. Re-runs leave an entry whose name already exists untouched, so moves the creator made in the Hub survive. `--update` rewrites those entities' transform, model or shape, collider and colour from the layout; **ask before using it on a scene the creator has edited**.
5. **Done when** `sdk-commands build` passes (*Post-Write Validation*) and the user has reopened the scene: the Hub regenerates `entity-names.ts` then, so new `EntityNames` members compile only after that.

## Validation Checklist

**Detect the mode first.** If the composite contains any `inspector::*`, `composite::root` or `asset-packs::ActionTypes` component, you are in **edit mode**: use both checklists, except the first item below. Otherwise you are authoring from scratch.

### Authoring-from-scratch checklist

- [ ] **None of the components the Creator Hub or the engine generates**: no `inspector::*` (`inspector::Nodes`, `inspector::SceneMetadata` in any version, `inspector::Selection`, `inspector::UIState`, `inspector::TransformConfig`), `composite::root` or `asset-packs::ActionTypes`. In a fresh file they break the entity tree (an incomplete `inspector::Nodes` overrides the auto-generated tree) or fail the build.
- [ ] `version` is `1`
- [ ] Every user entity (512+) has `core::Transform` and `core-schema::Name`
- [ ] No duplicate entity IDs across the composite, nor with entities created in code with an explicit ID
- [ ] `core::` components do NOT have `jsonSchema` (with it the Creator Hub fails to parse entities correctly); non-core components (`asset-packs::*`, `core-schema::*`) MUST have it, copied from the catalog
- [ ] Component names are base names (`asset-packs::Actions`), never versioned (`-v1`, `-v3`)
- [ ] No `{self}`, `{assetPath}` or placeholder strings: all resolved to concrete values
- [ ] Asset-pack items use the slugified path `assets/asset-packs/<slug>/<filename>`; other models live in `assets/Models/`. Every referenced file (GLB, audio, images) is on disk
- [ ] All positions are within the Step 0 bounds
- [ ] **Mass-placed entities are grouped.** A generator placing more than a few dozen entities of one kind creates one empty parent per family (identity `core::Transform` at the origin, so member positions are unchanged) and sets each member's `Transform.parent` to it; in edit mode the group's `inspector::Nodes` entry gets `"open": false`. Hundreds of flat rows bury the hand-placed entities in the entity tree, the owner's main way to navigate the scene.
- [ ] Every `GltfContainer`: checked for animations. If the GLB has any, either a `core::Animator` names the clip to play, or looping the file's first clip from load is what you want: with no Animator the renderer autoplays and loops clip 0 and code cannot control it (**animations-tweens**).
- [ ] Every `GltfContainer`: checked for collision meshes (mesh name includes `_collider`) and masks set per **add-3d-models** → *Always check for built-in colliders*. With them: `visibleMeshesCollisionMask: 0`, `invisibleMeshesCollisionMask: 3`. Without them, where the model must be walkable, block walking or be clickable: `visibleMeshesCollisionMask: 3`, or a `core::MeshCollider` box/sphere of its rough shape.
- [ ] Every `core::MeshRenderer` primitive players must not walk through (walls, pillars, steps, raised floors) has a `core::MeshCollider` of the same shape with `collisionMask` omitted, `2` or `3`. A `MeshRenderer` alone draws but does not collide.
- [ ] If `asset-packs::Actions`, `asset-packs::Triggers` or `asset-packs::States` exist anywhere, `asset-packs::Counter` exists on entity 0 with `value` = the highest `id` used inside their data. It is the id allocator (the Creator Hub assigns `++counter.value`), so a lower value causes duplicate ids.
- [ ] No extra library is needed for `asset-packs::*` components: on `@dcl/sdk` 7.15.1+ the build falls back to the `@dcl/asset-packs` bundled inside `@dcl/inspector` when no `node_modules/@dcl/asset-packs` sits at the scene root (a copy hoisted there by another dependency wins). On an older pin add `@dcl/asset-packs` as a project dependency.

### Edit-mode checklist (composite already contains `inspector::*`)

- [ ] **The Creator Hub MCP is NOT available.** If its tools are in the session, stop here and use them: `create_entities` / `create_entity` / `set_component` do all the registration for you.
- [ ] **The scene is NOT open in the Creator Hub, checked again before *every* write to `main.composite` or `scene.json`, not once per session**: its autosave silently overwrites external edits, and the owner can reopen it at any time. Ask the user to close the scene before you write and to reopen it afterwards. Open, with no MCP: stop and ask (**sdk-scenes** → Agent Behavioral Guidelines, item 5, which also lists the signs that the scene is open).
- [ ] Right before a script writes `main.composite`: `pgrep -f 'sdk-commands start.*--data-laye[r]'` prints nothing (Windows PowerShell: `Get-CimInstance Win32_Process | Where-Object CommandLine -match 'data-laye[r]'`; the bracket keeps the check from matching its own shell).
- [ ] Pre-existing `inspector::*`, `composite::root` and `asset-packs::ActionTypes` components are still there: never delete or strip them.
- [ ] `inspector::SceneMetadata-*` is unchanged. Settings it mirrors (parcels, spawn points, skybox, `landscapeTerrain`) were changed in `scene.json` (`composite-reference.md` → *SceneMetadata mirrors scene.json*).
- [ ] Every NEW entity is registered: `{baseDir}/composite-reference.md` → *Required updates when adding a new entity*.
- [ ] **Verified:** every entity ID in `core::Transform.data` also appears in `inspector::Nodes.data["0"].json.value` as a top-level `{ "entity": <id>, ... }` entry AND in exactly one `children` array (its parent's). Entities `0`, `1` and `2` are tree roots: each has its own entry and appears in no `children` array. A missing entry is why an entity renders but is invisible in the Creator Hub entity tree.

## Post-Write Validation

Run the build:

```bash
npx sdk-commands build
```

**Read the output; the exit status can say success over a broken composite.** The composite is valid only when the output has neither of these:

- a `Composite '<file>' can't be read. …` or `Composite '<file>' can't be instanced.` line, with the cause beneath it
- the bundler warning `Some composites are not included because of errors while compiling them. …`

On `@dcl/sdk` 7.36.0+ a failed main composite (`main.composite` or `assets/scene/main.composite`) stops the build with `Could not build the scene's main composite (…), so main.crdt was not written.`, and the previous `main.crdt` stays on disk. Any other composite, and the main one on an older SDK, only draws the warning: the build still writes `main.crdt` and can exit 0 while the scene silently lacks that composite's entities, or holds only the ones created before the error.

Common errors:

- `Composite references undefined component "X". Ensure provider.schemas was registered pre-seal via setCompositeProvider().` (older SDKs: `X is not defined and there is no schema to define it`) → missing `jsonSchema` on a non-core component, or an `inspector::*` component the file did not already have. Add entries only to inspector components already present, copying their exact shape.
- `The core component core::X was not found.` → a component written with the `core::` prefix that is not a core component. Most often `core::Name`: it is `core-schema::Name`, with a `jsonSchema`.
- An error naming a file you never meant to ship (`Composite 'art/.../before.composite' can't be read`, or a schema error from a backup) → the build globs **every** `*.composite` under the project, and a deploy ignore rule does not hide a file from it. Store backups with another extension (`before-composite.json`) or outside the project, and check the `.composite:` list in the build's debug output.
