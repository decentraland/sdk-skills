---
name: wearables
description: "Create Decentraland wearable files in Blender: skinned clothing, hats and accessories (.glb) or facial features (.png), from the official base meshes through export, thumbnail and Builder upload. Also for a wearable the Builder rejects or that deforms wrong. Code that runs while worn → smart-wearables; scene code that dresses players → player-avatar."
---

# Wearables

A wearable is a GLB skinned to the official Decentraland avatar armature (or a PNG for eyes, eyebrows and mouth), uploaded to a collection in the Builder. This skill covers making that file. Before driving Blender, read `{baseDir}/../add-3d-models/references/blender-authoring.md` (headless CLI vs Blender MCP, binary paths, the never-fall-back-silently rule, PBR-only, no lights/cameras).

| Need | Skill |
| --- | --- |
| Wearable that also runs code (abilities, UI, emotes) | **smart-wearables** (uses this skill for the GLB) |
| Avatar animation / emote file | **avatar-animations** |
| Model placed in a scene | **add-3d-models** |
| Show a wearable on an NPC or read what a player wears | **npcs** / **player-avatar** |
| Wear a GLB shipped in the scene's own files, with no Builder upload (costume, uniform) | **player-avatar** → *Dress the Player* (file naming, categories); model the GLB here |

## RULE: Start from the official base meshes

Never build an avatar mesh or armature by hand. The [Decentraland Tools add-on](https://github.com/decentraland/dcl-blender-toolkit) ships them in `assets/`:

| File | Contents |
| --- | --- |
| `AvatarShape_A.blend` | **Female** body: `Armature` + the 8 base meshes (head, eyebrows, eyes, mouth, upper body, lower body, hands, feet), skinned |
| `AvatarShape_B.blend` | **Male** body |
| `Avatar_File.blend` | Animation rig, for emotes (see **avatar-animations**). Not for wearables. |

The names do not say which is which, and mixing them up swaps the representations. If in doubt, render both from the front: `ShapeA_*` has narrower shoulders (0.66 vs 0.80 m), a pinched waist and wider hips (0.41 vs 0.37 m).

The base meshes are already weighted to the 62 avatar bones. The fastest route to a body-hugging wearable is to **start from the base mesh of its category** (the upper-body mesh has `uBody` in its object name). Reshape it or inflate it slightly along its normals, delete every other mesh, and add rigid parts.

## RULE: One representation per body shape

Body-hugging wearables need a GLB per body shape: `AvatarShape_B.blend` → `BaseMale`, `AvatarShape_A.blend` → `BaseFemale`. Script the build and run it once per file (`-- male` / `-- female`). A rigid accessory that fits both (glasses, a hat) can be one GLB listed for both body shapes. In the Builder, upload one representation, then add the other from the item editor (**… → Add male/female representation**). For a smart wearable, both go in `wearable.json` (see **smart-wearables**).

## Categories and limits

| Category | Triangles |
| --- | --- |
| `hat`, `helmet`, `upper_body`, `lower_body`, `feet`, `hair` | 1,500 |
| `mask`, `eyewear`, `earring`, `tiara`, `top_head`, `facial_hair` | 500 |
| `hands_wear`: accessory (watch, ring) / replacing the base hand | 1,000 / 1,500 |
| `skin` | 5,000 (5 textures) |
| `eyes`, `eyebrows`, `mouth` | PNG only, square with alpha, up to 1024 × 1024 (no mesh) |

- Up to 10% over a triangle budget is a warning, more is an error.
- **Hiding another slot adds its budget.** An `upper_body` that hides `lower_body` (a jumpsuit) may use 3,000. A helmet that hides every head category may use 4,000.
- ≤ **2 materials** (not counting `AvatarSkin_MAT`), or 3 when one uses emission or alpha, and ≤ **2 textures**, square, ≤ **1024 px**, power-of-two (other sizes warn), PNG or JPEG at 8 bits per channel. A `skin` may use 5 of each.
- **Size:** at most 2.42 m wide, 2.42 m tall and 1.4 m deep. More than 12 spring bones is a warning.
- **Hide the base head or hands only when the GLB models them**, both hands included: otherwise the avatar ends at the neck or wrist, and the item gets an error. An `upper_body` that reaches the lower legs should hide `lower_body`.
- A `skin` must hide `mask`, `eyewear`, `earring`, `tiara`, `top_head`, `hat` and `helmet`.
- No normal or roughness maps; the avatar uses a toon shader. Bake detail and AO into the base color. Emission goes in its own material; prefer alpha clip over alpha blend.
- `hands_wear` is for hand accessories and items that replace the hands, skinned to the avatar armature. A held prop (a sword, a tool) draws a validator warning and may be rejected in curation.
- No QR code in any texture or thumbnail: any readable one is an error.
- These are the limits of the validator that runs on every upload. An **error** blocks publishing, a **warning** does not. Full list of checks: [Automatic review](https://docs.decentraland.org/creator/wearables-and-emotes/publishing-collections/automatic-review).

## Special materials and categories

- **Hair / facial hair** tinted by the player's hair color: paint in grayscale and include `Hair` in the material name (e.g. `M_Hair_Short`). Leave `Hair` out of materials that shouldn't tint.
- **Skin** is tinted when the material name contains `skin`; use the base meshes' `AvatarSkin_MAT` (grayscale texture), and keep `skin` out of the names of materials that shouldn't tint. A wearable that shows skin (bare arms) keeps that material on those faces.
- **Eyes / eyebrows / mouth:** transparent PNG, 1024 px at most. A grayscale mask PNG with the `_mask` suffix limits where the tint applies. Upload both files in one zip.
- **Hats:** add a short hair to the hat mesh and hide the `hair` category so long hair doesn't clip through.
- **Dangling parts** (ponytails, earrings, capes) can sway with extra bones named `*springbone*`: see [Spring bones](https://docs.decentraland.org/creator/wearables-and-emotes/wearables/spring-bones/). A scene wearable (a `.glb` the scene dresses players in) gets no spring-bone parameters: its extra bones sway with fixed defaults (**player-avatar** → `references/scene-wearables.md`).

## Armature and skinning rules

- Export `Armature` exactly as shipped: same names, hierarchy and transforms. No `_end` / `_neutral` leaf bones (toggle **Ignore Leaf Bones** when importing FBX). Spring bones are the only extra bones allowed.
- A valid single-mesh wearable GLB has **64 nodes**: `Armature` + 62 bones + 1 skinned mesh.
- Seams with other body parts: weight the neck-line vertices 100% to the neck bone and the waist-line vertices 100% to the hips, so separate wearables meet without gaps. Use the leg bones for the lower body / feet seam.
- **Rigid parts** (a backpack, tanks, armor plates): weight every vertex **100% to one bone** (e.g. `Avatar_Spine2` for anything on the back). Give the object the same armature parent and an `Armature` modifier, then join it into the body mesh so the wearable stays one skinned mesh.
- **The base meshes live in the armature's local space**: vertices in cm and Y-up, because the `Armature` object carries rotation X 90° and scale 0.01, and each mesh has an identity parent inverse. A part modelled in world metres and parented by script (`obj.parent = arm`) lands 100× too big and tipped. `bpy.ops.object.join()` into a base mesh converts it for you; otherwise:
  1. `obj.data.transform(arm.matrix_world.inverted() @ obj.matrix_world)` (carries the object's own unapplied transform into the vertices too).
  2. `obj.matrix_parent_inverse.identity()`, then `obj.matrix_world = arm.matrix_world`.
- **A rigid part on the back floats unless you measure the gap.** The back curves away from a flat-fronted part, so a constant offset leaves it 2–10 cm off. Two fixes, verified in Blender renders but not in-world:
  - Ray-cast the body (or the inflated suit) along the back-to-front axis over the part's **own footprint**. Set the part's front face from the furthest-back hit, leaving ~4 mm.
  - Add a small **mount block** between part and back (9 × 16 cm for a jetpack; a full-width plate looks too heavy). Ray-cast its front vertices onto the surface and give each the skin weights of the nearest body vertex (`mathutils.kdtree.KDTree`). Weight its back vertices, which sit inside the part, 100% to the part's bone. The mount bends with the spine where the rigid part cannot.
- ≤ 4 bone influences per vertex; keep left/right weighting symmetric.

## Blender gotchas

- **`bpy.ops.object.join()` drops material indices** of an object that had no material slots: the joined faces all end up on material 0. Store a per-face int attribute (`bm.faces.layers.int.new('part')`) before joining. After assigning materials, restore `material_index` from it, then **remove the attribute** before export.
- After joining, wipe the old UV maps and create one new `UVMap`. Unwrap each material's faces separately (select by `material_index`, then `uv.smart_project(scale_to_bounds=True)`) so each fills its own texture.
- Blender resolves a **relative render output path against the `.blend` file's folder**, not the working directory. Pass absolute paths for thumbnails and renders.

## Textures that read well on the avatar

Procedural textures painted per texel with hard edges look like pixel art (stair-stepped stripes). For a "real object" look:

- Paint at 1024 px with **supersampling** (render at 2× and average), or draw stripes and panels with a soft 1–2 texel edge.
- Add seams and stitching along panel borders, light wear, and a **baked AO** pass (Cycles bake) multiplied in.
- **Fill UV gutters** (dilate island colors outward ~40 px) so mip-mapping doesn't bleed dark edges into the islands.

## Export

Select only `Armature` and the wearable mesh, then:

```python
bpy.ops.export_scene.gltf(
    filepath=path, export_format='GLB', use_selection=True,
    export_skins=True, export_animations=False, export_morph=False,
    export_materials='EXPORT',
    export_image_format='JPEG', export_jpeg_quality=88,   # PNG at 1024 px is several times larger
    export_cameras=False, export_lights=False, export_yup=True, export_apply=False,
)
```

A 1,230-tri suit with two 1024 px JPEG textures is about 270–280 KB. Use PNG only for a texture that needs alpha. The limit is **3 MB** per item, thumbnail included (9 MB for a `skin`).

**Verify each GLB** before uploading: parse the JSON chunk and check the node count (64 for a single-mesh wearable) and every limit in *Categories and limits*. The Builder shows the same triangle, material and texture counts under **Properties** after upload.

## Thumbnail

Square PNG with a **transparent background**, 256 × 256 or larger (at most 1024 px and 1 MB), showing the wearable only: no avatar body and no extra graphics (the Curation Committee rejects those). Render with `film_transparent = True` at a 3/4 view and hide the body meshes. Keep the editable `.blend` and build script in a `blender/` folder.

## Upload (regular wearables)

1. Builder → **Collections** → create or open a collection → **New item** → drop the GLB (or a zip with GLB + textures). The Builder detects wearable vs emote.
2. Choose the body shape, name (32 characters at most, no `:`), rarity (`unique` 1 · `mythic` 10 · `exotic` 50 · `legendary` 100 · `epic` 1,000 · `rare` 5,000 · `uncommon` 10,000 · `common` 100,000) and category; add the thumbnail.
3. In the item editor: add the other body-shape representation, set **overrides** (categories and base body parts it hides), description (64 characters) and tags (20 at most). Overrides are defaults; players can change them in the backpack.
4. Preview it on avatars of both body shapes and play a few emotes to catch skinning problems. Then use **See in Decentraland** on the collection to try it in-world on Sepolia.
5. **Publish.** The button stays disabled while an item has an error. After the fee is paid, an automated review runs more checks: it renders each item on both bodies and looks for clipping, broken skinning and missing textures. A collection with no errors is normally approved automatically; some go to a curator (up to 48 h), always when it holds a smart wearable or a linked wearable. On an error, fix the item and click **Request review again** (at most 5 automated reviews per day across all your collections), or **Request curator review** if the finding is wrong. The fee is not refunded, and a paid item cannot be removed from the collection, so preview thoroughly first. Steps and exceptions: [Publishing collections](https://docs.decentraland.org/creator/wearables-and-emotes/publishing-collections).

Docs: [Uploading wearables](https://docs.decentraland.org/creator/wearables-and-emotes/manage-collections/uploading-wearables/).
