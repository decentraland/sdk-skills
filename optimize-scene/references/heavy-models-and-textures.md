# Fixing heavy models and textures

Companion to **optimize-scene** → *Fix Heavy Models in Blender* and *Texture Optimization*. Driving Blender (headless or MCP, setup, export rules): `{baseDir}/../add-3d-models/references/blender-authoring.md`; ready-made `bpy` scripts, audits included: `{baseDir}/../add-3d-models/references/blender-patterns.md`.

Audit triangles and materials before and after with those scripts, export back to the same path, confirm the preview shows the new version (in-place overwrites can stay stale: `blender-authoring.md` → *Workflow*), and re-check the stats panel. **Rewriting GLBs with your own scripts** (resizing, merging, stripping) is where models break silently: read **add-3d-models** → *Model Best Practices* → post-export rewrites first.

## Model edits

- **Decimate** imported or over-detailed models; Limited Dissolve cleans flat surfaces. New models should be modeled low-poly from the start.
- **Delete never-visible faces** (undersides, occluded backs).
- **Merge per-color materials** into one palette-texture material, per-part textures into one atlas, and duplicate materials (same settings, different names) into one.
- **Strip lights, cameras, and materials on `_collider` meshes**: dead weight.
- **Join each static model's objects by material, and its `_collider` meshes into one.** Blender exports every object as its own node: one primitive is one draw call and one collider node is one physics body, so 48 bottles sharing a material are 48 draws. This is a join *within one model*, which duplicates no geometry. Leave apart:
  - animated or skinned objects, and shape keys;
  - `BLEND` materials (sorted per object);
  - nodes that code targets by name (`GltfNodeModifiers` paths);
  - linked duplicates of one mesh.
- **Drop normal and metallic-roughness maps that hold one value.** A constant metallic-roughness map folds exactly into `metallicFactor` / `roughnessFactor` (metal in the blue channel, roughness in green), and a flat normal map (128, 128, 255 everywhere) changes nothing.
  - Test "constant" by per-channel peak-to-peak (max − min), **never by standard deviation**: a map whose detail sits in one small area (a raised logo) has a low deviation.
  - Never fold base colour or emissive this way (sRGB texture, linear factor).
  - Grep the code for the file before deleting it: materials built in code read files no GLB references.
- **Set materials to opaque when they declare transparency they do not use.** Exports leave `BLEND` or `MASK` on materials whose alpha is 1 everywhere; those are still drawn on the transparent path (depth-sorted, extra overdraw). Check the texture's alpha channel and the factor, then unlink the Principled BSDF's **Alpha** input and set it to 1 (the glTF exporter reads the nodes and ignores `blend_method`).

## Textures

- **Resize** to power-of-two, 1024×1024 or less, and repack into the GLB. A 1024 atlas page reaches WebGL players at 512, halving every material on it.
- **Size by texel density, not by object type.** Per primitive, density = `texture px × sqrt(UV area / world surface area)` in texels per metre. Resize each map to the power of two nearest a target, and size a shared texture for its least dense user. Skip skinned meshes (bind-pose space distorts the area). Targets that worked for one stylised scene: about 150 texels/m for colour and 75 for normal/ORM, floor 256, ceiling 1024.
- **Atlas within one GLB** to cut material slots and texture count. **Check before atlasing across GLBs for mobile:** the phone counted textures and materials per GLB, so a sheet shared by two GLBs counted twice, and a cross-GLB atlas raised the mobile count while lowering the desktop one. [UNVERIFIED in the mobile client's source.]
- **Prefer lossless recompression** (`oxipng`). Palette quantisation (`pngquant`) can show dithering on large flat stylised surfaces, which an RMS check does not catch.
- **Image tools:** Squoosh (squoosh.app) converts images to WebP and resizes them to power-of-two; TexturePacker builds a texture atlas from separate images.
