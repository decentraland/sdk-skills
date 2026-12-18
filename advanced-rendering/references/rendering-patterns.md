# Advanced Rendering — Patterns

Branch-specific and long code examples split out of `advanced-rendering/SKILL.md` for progressive disclosure. Each block below is relocated verbatim and referenced by a pointer in that file.

## Floating Label (Billboard + TextShape)

Combine Billboard and TextShape to create labels that always face the player:

```typescript
const floatingLabel = engine.addEntity()
Transform.create(floatingLabel, { position: Vector3.create(8, 4, 8) })

TextShape.create(floatingLabel, {
  text: 'NPC Name',
  fontSize: 3,  // world units: 10 ≈ 1 m tall, so about 0.3 m — 16 would be a 1.6 m banner
  textColor: Color4.White(),
  outlineColor: Color4.Black(),
  outlineWidth: 0.08,
  textAlign: TextAlignMode.TAM_BOTTOM_CENTER
})

Billboard.create(floatingLabel, {
  billboardMode: BillboardMode.BM_Y
})
```

## Waypoint arrow over the player's head

An empty root with `AvatarAttach` (`AAPT_NAME_TAG`) and a `Transform`, a child holding the arrow model with `Billboard` `{ billboardMode: BM_Y, targetEntity: goal }`. Model the arrow pointing along local `−Z` (SKILL.md → *Billboard*). The billboard goes on the child because `AvatarAttach` sets the root's own pose every frame. The renderer turns it, so no system runs; hide it when the player is within a few metres of the goal.

## LOD via VisibilityComponent

```typescript
// Useful for LOD (Level of Detail)
function lodSystem() {
  const playerPos = Transform.get(engine.PlayerEntity).position

  for (const [entity, transform] of engine.getEntitiesWith(Transform, MeshRenderer)) {
    const distance = Vector3.distance(playerPos, transform.position)

    if (distance > 30) {
      VisibilityComponent.createOrReplace(entity, { visible: false })
    } else {
      VisibilityComponent.createOrReplace(entity, { visible: true })
    }
  }
}

engine.addSystem(lodSystem)
```

## GltfNodeModifiers — Whole-Model Material Override

To override the materials or shadow casting of the entire model, set the path to ''.

```typescript
import { GltfNodeModifiers } from '@dcl/sdk/ecs'

GltfNodeModifiers.create(entity, {
  modifiers: [
    {
      path: '', 
      material: {
				material: {
					$case: 'pbr',
					pbr: {
						albedoColor: Color4.Red(),
					},
				},
			},
    }
  ]
})
```

**Mesh carriers.** For shapes primitives cannot give (a ring, a dome, a beam) that the scene tints in code, export the mesh with no material at all and give it its look only through this override: one GLB file serves every colour, with no texture per tint. Set both `GltfContainer` collision masks to `ColliderLayer.CL_NONE` for a purely visual shape, and `castShadows: false` in the override for a glow.

**Texture tweens on an override:** a `TextureMove` tween on the GLB's entity reaches a whole-model override (`path: ''`), whose material sits on that entity; it cannot reach per-path overrides, which the desktop client keeps on internal entities (unity-explorer `SetupGltfNodeModifierSystem.cs`, `GltfNodeModifierSystemBase.cs`). Tiling baked into a mesh's UVs cannot be tweened at all: scale the entity slightly up and back instead to make the pattern drift.

## Dissolve with alphaTest

Give a PBR material `transparencyMode: MaterialTransparencyMode.MTM_ALPHA_TEST` and a `texture` whose alpha is a gradient (noise, or dark-to-light along the shape), then raise `alphaTest` from 0 to 1. The mode must be set: in the default auto mode the texture's alpha is ignored and nothing dissolves. The shape erodes along the gradient instead of fading evenly, and it stays on the opaque path, so it never sorts wrongly against alpha-blended surfaces such as water. Step the value a few times per second (SKILL.md → *Emissive*, the GOTCHA on animating a material).

## Normal maps set from code

- **Write the file name as a string literal inside the `bumpTexture` expression**, or name the file `*_normalMap.png`. After publishing, the asset-bundle converter ships every image as an sRGB colour texture unless something marks it as a normal map: a glTF in the scene using it as `normalTexture`, an image-path literal it finds in the scene code's `bumpTexture` value (`'assets/Images/water_normal.png'`, or `folder + 'water_normal.png'`), or a `_normalMap` name on an image whose pixels look like a normal map (abgen `scriptrefs.rs`). A path held in a constant declared elsewhere, or a name assembled from pieces, is not found, and the bundled normal map then lights wrong; check normal-mapped surfaces in the published scene.
- **On desktop a published `bumpTexture` image arrives uncompressed**: resized to fit 1024x1024, with no block compression and no mip chain, in Genesis City and in Worlds alike (unity-explorer `GetTextureWebRequest.cs`). Shallow, low-contrast maps on mirror-like surfaces (calm water, polished floors) therefore stay smooth. The cost is three to four times the GPU memory of a compressed texture of the same size (four times per pixel, less the mip chain it lacks), so size normal maps at 512 or less unless the detail shows. Give the normal map its own image file, separate from the `texture` one even when the pixels are identical: the client's texture cache does not tell the two uses apart. Only a code material's `bumpTexture` takes this path: a normal map inside a GLB (`normalTexture`) ships block-compressed in the model's asset bundle like its other textures, so a shallow GLB normal map on a mirror-like surface can still show square steps. For such a surface, set the normal map from code (last bullet: a whole-model `GltfNodeModifiers` override on a GLB mesh).
- **The mobile client does not render normal maps on code materials.** It assigns the texture but never enables normal mapping (godot-explorer `material.rs`, also for `GltfNodeModifiers` overrides). Make the surface read without bumps there: a painted base-colour `texture` that matches the normal map's tiling, swapped in once platform detection settles (**advanced-input** → *Platform detection*).
- **Desktop primitives have no tangents.** `MeshRenderer` plane and box meshes are built with positions, normals and UVs only (unity-explorer `PlaneFactory.cs`, `BoxFactory.cs`), and normal mapping needs tangents [UNVERIFIED in-world: how a `bumpTexture` on a primitive looks]. For a normal-mapped surface that must read (water, a wall), use a GLB mesh exported with tangents and apply the material with a whole-model `GltfNodeModifiers` override.

## Texture Tweens

You can use tweens to make a texture slide sideways or shrink or zoom in, this can be used to achieve very cool effects. Requires a `Material` with a texture whose `wrapMode` is `TWM_REPEAT`, and a `TweenSequence` component (even with an empty `sequence`) for the tween to loop.

```typescript
Material.setPbrMaterial(myEntity, {
	texture: Material.Texture.Common({
		src: 'assets/Images/water.png',
		wrapMode: TextureWrapMode.TWM_REPEAT,
	}),
})

// move continuously — (entity, direction, speed)
Tween.setTextureMoveContinuous(myEntity, Vector2.create(0, 1), 1)
```

You can also make a texture move once, lasting a specific duration:

```typescript
// slide once, for 1 second — (entity, start, end, durationMs, movementType?, easing?)
Tween.setTextureMove(myEntity, Vector2.create(0, 0), Vector2.create(0, 1), 1000)
```

**Movement type**: both helpers take an optional `movementType: TextureMovementType` (defaults to `TMT_OFFSET`):
- `TextureMovementType.TMT_OFFSET` — pans the texture across the surface (scrolling water, conveyor belts).
- `TextureMovementType.TMT_TILING` — animates the tiling factor (zoom / density changes).

```typescript
import { TextureMovementType, TweenLoop, TweenSequence } from '@dcl/sdk/ecs'

// animate tiling from 1x to 2x over 4s, then yoyo back
Tween.setTextureMove(plane, Vector2.create(1, 1), Vector2.create(2, 2), 4000, TextureMovementType.TMT_TILING)
TweenSequence.create(plane, { sequence: [], loop: TweenLoop.TL_YOYO })
```

To loop, pair the tween with `TweenSequence.create(entity, { sequence: [], loop: TweenLoop.TL_RESTART | TL_YOYO })`.

## Fake Mirror

SDK7 has no reflection probe, mirror or camera-to-texture component, so a mirror is faked:

- **Duplicate the reflected geometry behind a tinted, slightly transparent glass plane** (mirror-image copy of the room in front of it).
- Drive a double of anything that moves; the player double is in **npcs** → "Copies of the player".
- **Budget the space:** the reflection needs as much depth behind the glass as the room in front of it, and content outside the parcels is clipped (**add-3d-models**), so a mirror on a parcel edge means adding a parcel.
- Trim the reflected side walls, floor and ceiling where they meet the real ones; overlapping copies z-fight at the seam (observed 2026-10-12).
