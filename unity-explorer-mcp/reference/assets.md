# 3D asset reference

## Files under `assets/` and hot reload

- **Every file added, removed or renamed under `assets/` triggers its own hot reload**: the watcher counts files, not commands, so one `rm` of seven GLBs is seven reloads. Do asset-file work **before** launching the preview where possible, in one command, and keep it clear of anyone mid-playtest (SKILL.md → *playtest window*).
- **The dev server serves current bytes without a restart; the Explorer's own asset cache is the weak link.** A GLB added or renamed after launch can be missing in-world, and one **overwritten in place under the same name** can keep rendering its old contents, with no load error in `get_scene_logs`. Re-bake to a **new file name** and repoint `src` rather than debugging the cache.
- Before debugging a missing model, `reload_scene` again (one is not always enough; a preview restart also works) and confirm the preview server lists the file (`POST /content/entities/active` with the scene's pointer: the file appears under `content`).
- A model that loads but looks unoptimized, or a font on its fallback, is the local asset-bundle converter not serving the scene: [`recovery.md`](recovery.md) → *Models unoptimized or fonts on their fallback*.

## Picking from the sdk-skills catalog

- Fetch the `preview:` thumbnail BEFORE downloading: some models render near-black or broken even in their own previews (e.g. arcade-cabinet-atari). Use the exact `[anim: ...]` clip names; a wrong clip name fails silently. Burst-capture (`-n 3 -i 1`) and diff frames to prove an animation is running.
- Catalog dims/pivots lie: bounding boxes can include baked animation paths or outline meshes, and pivots can sit mid-crown (palms) or nowhere near the mesh. Place → screenshot → adjust. Swap a model whose baked drive path carries the mesh off-parcel rather than debug it.

## Downloading models

- Free CC0 model sources that download cleanly via curl: kenney.nl (zip URL is on the asset page, FBX+OBJ+GLTF inside), and itch.io free packs via the scripted flow: POST `<game>/download_url` with the page's csrf_token → GET the returned key URL → grab `data-upload_id` → POST `<game>/file/<id>?source=game_download` → signed CDN URL (expires ~60s, download immediately).
- Many props ship with no colliders — walk onto them and check the player's `y` via `get_player_state`; add `visibleMeshesCollisionMask: 3` for anything that should be solid.

## Blender authoring & conversion

- Authoring and export rules: **add-3d-models** → `references/blender-authoring.md`. Set the object origin to bottom-center (`cursor to (0,0,0)` + `origin_set(type='ORIGIN_CURSOR')`, geometry built up from z=0) so `position.y = 0` grounds the model, `transform_apply` rotation/scale, and export with `use_selection=True`. Principled BSDF emissive (Emission Color + Strength) renders as expected in the Explorer, including the zero-channel neon saturation rule ([`visuals.md`](visuals.md)).
- Converting downloaded FBX/OBJ to GLB in Blender has three traps:
  1. **Invisible model while its entity, tween and logs look healthy:** FBX materials can import with Principled Alpha = 0 (e.g. Quaternius packs), giving `alphaMode: MASK` with baseColor alpha 0. Unlink the Alpha input and set it to 1 before export (the exporter ignores `blend_method`). When a GLB renders nothing, parse its JSON chunk (nodes/materials) instead of guessing.
  2. **Clips from other imported models leak into each GLB:** the default animation mode exports EVERY action that fits the armature. Use `export_animation_mode='ACTIVE_ACTIONS'` with the right action active (exports one clip named `Animation`).
  3. **Blender refuses ASCII FBX** (e.g. Kenney furniture): run `file *.fbx` first and fall back to the kit's OBJ folder.
- Skinned meshes respect entity Transform scale, so oversize rigs can be scaled at the entity.

## Composite gotchas

- Composite-authored box primitives need `"box": {"uvs": []}` in `core::MeshRenderer` — a bare `"box": {}` crashes `sdk-commands build` with `TypeError: message.uvs is not iterable`.
