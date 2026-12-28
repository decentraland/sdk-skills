# Advanced Rendering: Patterns

Companion to **advanced-rendering**: patterns only some tasks need.

## Floating Label (Billboard + TextShape)

```typescript
const floatingLabel = engine.addEntity()
Transform.create(floatingLabel, { position: Vector3.create(8, 4, 8) })

TextShape.create(floatingLabel, {
  text: 'NPC Name',
  fontSize: 3,  // about 0.3 m tall; 16 would be a 1.6 m banner
  textColor: Color4.White(),
  outlineColor: Color3.Black(),
  outlineWidth: 0.08,
  textAlign: TextAlignMode.TAM_BOTTOM_CENTER
})

Billboard.create(floatingLabel, { billboardMode: BillboardMode.BM_Y })
```

## Waypoint arrow over the player's head

An empty root with `AvatarAttach` (`AAPT_NAME_TAG`) and a `Transform`, and a child holding the arrow model with `Billboard` `{ billboardMode: BM_Y, targetEntity: goal }`. Model the arrow pointing along local `−Z`. The billboard goes on the child because `AvatarAttach` sets the root's own pose every frame. The renderer turns it, so no system runs; hide it when the player is within a few metres of the goal.

## GltfNodeModifiers: Whole-Model Material Override

```typescript
import { GltfNodeModifiers } from '@dcl/sdk/ecs'
import { Color4 } from '@dcl/sdk/math'

GltfNodeModifiers.create(entity, {
  modifiers: [
    {
      path: '', // the entire model
      material: { material: { $case: 'pbr', pbr: { albedoColor: Color4.Red() } } }
    }
  ]
})
```

**Mesh carriers.** For shapes primitives cannot give (a ring, a dome, a beam) that the scene tints in code, export the mesh with no material at all and give it its look only through this override: one GLB file serves every colour, with no texture per tint. Set both `GltfContainer` collision masks to `ColliderLayer.CL_NONE` for a purely visual shape, and `castShadows: false` in the override for a glow.

**Texture tweens on an override:** a `TextureMove` tween on the GLB's entity reaches a whole-model override (`path: ''`); on the desktop client it cannot reach per-path overrides. Tiling baked into a mesh's UVs cannot be tweened at all: scale the entity slightly up and back instead to make the pattern drift.

## Finding node names

- Read them from the GLB's `nodes`: the scripts in **add-3d-models** → `references/model-patterns.md` parse its JSON chunk.
- In-world, a `path` that does not exist logs `GLTF Node path '…' not found` (client category `GLTF_CONTAINER`, in `Player.log`) and leaves the model untouched. The list of valid paths is logged after it only when the model loaded as a raw GLTF in a local preview.
- The desktop preview loads asset bundles by default, so to get that list launch with raw GLTFs (Explorer flag `--lsd-raw-gltf`, the Creator Hub's **Load Raw GLTFs**: **create-scene** → `references/preview-options.md`), and remove the probe once read.

## Dissolve with alphaTest

Give a PBR material `transparencyMode: MaterialTransparencyMode.MTM_ALPHA_TEST` and a `texture` whose alpha is a gradient (noise, or dark-to-light along the shape), then raise `alphaTest` from 0 to 1. The mode must be set: in the default auto mode the texture's alpha is ignored and nothing dissolves. The shape erodes along the gradient instead of fading evenly, and it stays on the opaque path, so it never sorts wrongly against alpha-blended surfaces such as water. Step the value a few times per second (SKILL.md → *Emissive*, the GOTCHA on animating a material).

## Normal maps set from code

- **Write the file name as a string literal inside the `bumpTexture` expression** (`'assets/Images/water_normal.png'`, or `folder + 'water_normal.png'`), or name the file `*_normalMap.png`.
  - After publishing, the asset-bundle converter ships every image as an sRGB colour texture unless something marks it as a normal map: a glTF in the scene using it as `normalTexture`, that literal, or a `_normalMap` name on an image whose pixels look like a normal map.
  - A path held in a constant declared elsewhere, or a name assembled from pieces, is not found, and the published normal map lights wrong. Check normal-mapped surfaces in the published scene.
- **On desktop a published `bumpTexture` image arrives uncompressed**: resized to fit 1024x1024, no block compression, no mip chain, in Genesis City and in Worlds alike. Shallow, low-contrast maps on mirror-like surfaces (calm water, polished floors) therefore stay smooth.
  - It costs three to four times the GPU memory of a compressed texture of the same size: use 512 or less unless the detail shows.
  - Give the normal map its own image file, separate from the `texture` one even when the pixels are identical: the client's texture cache does not tell the two uses apart.
  - A normal map inside a GLB (`normalTexture`) ships block-compressed, so a shallow one on a mirror-like surface can show square steps. For such a surface, set the normal map from code (last bullet).
- **The mobile client does not render normal maps on code materials**, `GltfNodeModifiers` overrides included. Make the surface read without bumps there: a painted base-colour `texture` that matches the normal map's tiling, swapped in once platform detection settles (**advanced-input** → *Platform detection*).
- **Desktop primitives have no tangents**, which normal mapping needs [UNVERIFIED in-world: how a `bumpTexture` on a primitive looks]. For a normal-mapped surface that must read (water, a wall), use a GLB mesh exported with tangents and apply the material with a whole-model `GltfNodeModifiers` override.

## Default UVs on box and plane primitives

`MeshRenderer.setBox` without `uvs` uses the desktop Explorer's built-in layout, which **differs per face**. With the box unrotated, and "upright" meaning the texture's top row is at the top for a viewer facing that face:

| Face | How the texture reads |
| --- | --- |
| −z | upright |
| +z | rotated 180° |
| −x and +x | rotated 90° (the texture's u axis runs vertically) |
| top (+y) and bottom (−y) | rotated 90° (u runs along z, v along x; for a viewer facing +z) |

Yawing the box 90° only moves the problem to the other pair of walls. Fixes, best first:

1. Pass explicit `uvs`: 48 floats, 6 faces × 4 corners × (u, v), checked in preview.
2. Build the surface from `setPlane` entities, one per face.
3. Ship a GLB.

**Plane `uvs`** are 16 floats, two faces of 4 corners × (u, v), each face in the order **bottom-left, top-left, top-right, bottom-right** as seen from that face's own side. The default is `[0,0, 0,1, 1,1, 1,0,  1,0, 1,1, 0,1, 0,0]`. The docs' Materials page and its helper list the corners as lower-left, lower-right, upper-right, upper-left, which rotates and squashes the texture.

A **plane** is two-sided: u runs along local +x and v along local +y, so by default the texture reads upright from the −z side and mirrored left-to-right from the +z side. Laid flat with `Quaternion.fromEulerDegrees(90, 0, 0)`, the unmirrored side faces up and the texture's top points to world +z [DERIVED, not checked in-world].

## Texture Tweens

The texture's `wrapMode` must be `TWM_REPEAT`.

```typescript
import { Material, TextureMovementType, TextureWrapMode, Tween, TweenLoop, TweenSequence } from '@dcl/sdk/ecs'
import { Vector2 } from '@dcl/sdk/math'

Material.setPbrMaterial(myEntity, {
	texture: Material.Texture.Common({ src: 'assets/Images/water.png', wrapMode: TextureWrapMode.TWM_REPEAT }),
})

// Scroll forever: (entity, direction, speed)
Tween.setTextureMoveContinuous(myEntity, Vector2.create(0, 1), 1)

// Or slide once, for 1 second: (entity, start, end, durationMs, movementType?, easing?)
Tween.setTextureMove(myEntity, Vector2.create(0, 0), Vector2.create(0, 1), 1000)

// Or animate tiling from 1x to 2x over 4 s, then yoyo back
Tween.setTextureMove(myEntity, Vector2.create(1, 1), Vector2.create(2, 2), 4000, TextureMovementType.TMT_TILING)
TweenSequence.create(myEntity, { sequence: [], loop: TweenLoop.TL_YOYO }) // or TL_RESTART
```

Both helpers take an optional `movementType`: `TMT_OFFSET` (default) pans the texture, `TMT_TILING` animates the tiling factor. `setTextureMove` loops only with a `TweenSequence`; `setTextureMoveContinuous` needs none.

## Fake Mirror

- **Duplicate the reflected geometry behind a tinted, slightly transparent glass plane** (mirror-image copy of the room in front of it).
- Drive a double of anything that moves; the player double is in **npcs** → "Copies of the player".
- **Budget the space:** the reflection needs as much depth behind the glass as the room in front of it, and content outside the parcels is clipped (**add-3d-models**), so a mirror on a parcel edge means adding a parcel.
- Trim the reflected side walls, floor and ceiling where they meet the real ones; overlapping copies z-fight at the seam.
