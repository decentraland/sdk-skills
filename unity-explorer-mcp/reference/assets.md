# 3D asset reference

## Files under `assets/` and hot reload

- **Asset files churn harder than `src/`:** every file added, removed or renamed under `assets/` triggers its own hot reload — the watcher counts files, not commands, so a single `rm` of seven GLBs still produced seven reloads in 30 s and, once, an Explorer restart (observed 2026-10-10). Do asset-file work **before** launching the preview where possible, keep it to one command so the burst is short, and keep it clear of anyone mid-playtest (SKILL.md → *playtest window*).
- Downloaded GLBs into the scene folder hot-load without restarting the dev server — the server re-walks the project per request and serves current bytes. **The Explorer's own asset cache is the weak link**: observed 2026-10-08 (under the Creator Hub's `launch_preview`), GLBs added or renamed after launch were missing in-world until `reload_scene` or a preview restart, and a GLB **overwritten in place under the same name** kept rendering its old contents. Symptom: the mesh you just exported is absent or visibly stale while `get_scene_logs` shows no load error. Re-bake to a **new file name** and repoint `src` rather than debugging the cache. One `reload_scene` was not always enough (observed 2026-11, twice: a new roof GLB stayed missing after a reload and a teleport, and appeared after a second reload). Before debugging a model that is missing, reload again and confirm the preview server lists the file (`POST /content/entities/active` with the scene's pointer: the file appears under `content`).
- A model that loads but looks unoptimized, or a font on its fallback, is the local asset-bundle converter not serving the scene: [`recovery.md`](recovery.md) → *Models unoptimized or fonts on their fallback*.

## Picking from the sdk-skills catalog

- Fetch the `preview:` thumbnail BEFORE downloading — some models render near-black or broken even in their own previews (e.g. arcade-cabinet-atari). Use the exact `[anim: ...]` clip names; a wrong clip name fails silently (no error, no motion) — cross-examine: burst-capture (`-n 3 -i 1`) and diff frames to prove an animation is actually running.
- Catalog dims/pivots lie: bounding boxes can include baked animation paths or outline meshes, pivots can sit mid-crown (palms) or nowhere near the mesh (a baked drive path can carry the mesh entirely off-parcel — swap such models rather than debug them). Place → screenshot → adjust is faster than trusting listed sizes.

## Downloading models

- Free CC0 model sources that download cleanly via curl: kenney.nl (zip URL is on the asset page, FBX+OBJ+GLTF inside), and itch.io free packs via the scripted flow: POST `<game>/download_url` with the page's csrf_token → GET the returned key URL → grab `data-upload_id` → POST `<game>/file/<id>?source=game_download` → signed CDN URL (expires ~60s, download immediately).
- Many props ship with no colliders — cross-examine solidity: walk onto them and check the player's `y` via `get_player_state`; add `visibleMeshesCollisionMask: 3` for anything that should be solid.

## Blender authoring & conversion

- Blender-authored GLBs work end-to-end: export with `bpy.ops.export_scene.gltf(use_selection=True)` straight into the scene's Models folder (hot-loads like any file change). Set the object origin to bottom-center before export (`cursor to (0,0,0)` + `origin_set(type='ORIGIN_CURSOR')` with geometry built up from z=0) so `position.y = 0` grounds the model, and `transform_apply` rotation/scale for clean transforms. Principled BSDF emissive (Emission Color + Strength) renders as expected in Explorer, including the zero-channel neon saturation rule (see `visuals.md`).
- Converting downloaded FBX/OBJ to GLB in Blender works, with three traps: (1) FBX materials can import with Principled Alpha = 0 (FBX transparency-factor quirk, e.g. Quaternius packs) — the GLB then has `alphaMode: MASK` with baseColor alpha 0 and the model is INVISIBLE in Explorer while its entity, tween and logs all look healthy; unlink the Alpha input and set it to 1 before export (the exporter ignores `blend_method`), and when a GLB renders nothing, parse its JSON chunk (nodes/materials) instead of guessing. (2) The glTF exporter's default animation mode exports EVERY action in the .blend that fits the armature, so clips from other imported models leak into each GLB; use `export_animation_mode='ACTIVE_ACTIONS'` with the right action active (exports one clip named `Animation`). (3) Some kits (e.g. Kenney furniture) ship ASCII FBX which Blender refuses — run `file *.fbx` first and fall back to the kit's OBJ folder. Skinned meshes respect entity Transform scale, so oversize rigs can be scaled at the entity.

## Composite gotchas

- Composite-authored box primitives need `"box": {"uvs": []}` in `core::MeshRenderer` — a bare `"box": {}` crashes `sdk-commands build` with `TypeError: message.uvs is not iterable`.
