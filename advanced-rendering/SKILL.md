---
name: advanced-rendering
description: "Materials, textures and 3D text in Decentraland scenes - PBR, emissive (glow) and transparent materials, texture modes and UVs, GltfNodeModifiers (recolor or retexture GLB nodes), TextShape, Billboard, VisibilityComponent (hiding vs disabling), faked mirrors. For screen UI see build-ui; for light sources see lighting-environment; for loading models and collision masks see add-3d-models."
---

# Advanced Rendering in Decentraland

**Not available in SDK7: reflections, mirrors, render-to-texture.** There is no reflection probe, mirror or camera-to-texture component (`Material.reflectivityColor` is a specular tint, not a reflection).

Read `{baseDir}/references/rendering-patterns.md` when the task needs one of these:

| Task | Section |
|------|---------|
| Floating name or label over something | *Floating Label (Billboard + TextShape)* |
| Arrow over the player's head that points at a goal | *Waypoint arrow over the player's head* |
| Override the material of a whole GLB, tint one mesh many ways, tween an override's texture | *GltfNodeModifiers: Whole-Model Material Override* |
| A node override has no effect, or you need the node names | *Finding node names* |
| Oriented texture (lettering, bricks, wood grain) on a box or plane, or custom `uvs` | *Default UVs on box and plane primitives* |
| Normal map from code | *Normal maps set from code* |
| Scrolling or zooming texture | *Texture Tweens* |
| Shape that erodes away | *Dissolve with alphaTest* |
| Mirror | *Fake Mirror* |

On-screen text and UI: **build-ui**. Collision layers on a GLB: **add-3d-models** → *RULE: Always check for built-in colliders*.

## Billboard (Face the Camera)

```typescript
import { engine, Transform, Billboard, BillboardMode, MeshRenderer } from '@dcl/sdk/ecs'
import { Vector3 } from '@dcl/sdk/math'

const sign = engine.addEntity()
Transform.create(sign, { position: Vector3.create(8, 2, 8) })
MeshRenderer.setPlane(sign)
Billboard.create(sign, { billboardMode: BillboardMode.BM_Y })
```

- Modes: `BM_Y` (turns on Y only and stays upright: use it for most things), `BM_ALL` (fully faces the camera, for effects), `BM_X`, `BM_Z`, `BM_NONE`.
- **The entity's local `−Z` faces the camera.** On a billboarded parent, a child at local `+Z` sits **behind** it and a child at local `−Z` renders **in front**, from every viewpoint.
- **By default a billboard faces the CAMERA, not the avatar.** In third person the two stand in different places, so verify a hide-behind or peek-out trick from the player's own camera, never from a free-cam sweep.
- **No `oppositeDirection` flag.** If a model shows its back, rotate it 180° on Y (`Quaternion.fromEulerDegrees(0, 180, 0)`). The Billboard owns its entity's rotation, so put the Billboard on a parent and the rotation on the **child** model.

### Face another entity: `targetEntity`

When `targetEntity` is set, the entity faces **that entity** instead of the camera (desktop and mobile):

```typescript
// Yaw-only tracking of a target
Billboard.create(card, { targetEntity: target, billboardMode: BillboardMode.BM_Y })

// Retarget at runtime
Billboard.getMutable(card).targetEntity = otherEntity
```

- To face the player's avatar: `targetEntity: engine.PlayerEntity`. `engine.CameraEntity` is the same as leaving it unset.
- Local `−Z` points at the target too, so model an arrow pointing along `−Z`.
- **If the target entity does not exist or is deleted, the billboard freezes** at its last orientation until the target exists again.
- **Multiplayer:** a camera-facing billboard is computed per player, so each player sees it facing them. A `targetEntity` billboard faces the same way for **all** players. Use it when everyone must see the same orientation.

## TextShape (3D Text)

```typescript
import { engine, Transform, TextShape, TextAlignMode } from '@dcl/sdk/ecs'
import { Vector3, Color3, Color4 } from '@dcl/sdk/math'

const label = engine.addEntity()
Transform.create(label, { position: Vector3.create(8, 3, 8) })

TextShape.create(label, {
  text: 'Hello World!',
  fontSize: 5,  // world units: 10 ≈ 1 m tall, so this is about 0.5 m
  textColor: Color4.White(),
  outlineColor: Color3.Black(),
  outlineWidth: 0.1,
  textAlign: TextAlignMode.TAM_MIDDLE_CENTER  // TAM_{TOP,MIDDLE,BOTTOM}_{LEFT,CENTER,RIGHT}
})
```

- **`fontSize` is in world units, not pixels: `10` makes the text about 1 m tall**, and the parent `Transform.scale` multiplies it. `16–32` is big signage read from across a parcel; a monitor, plaque or label needs about `1–4`, or a small size under a scaled parent. Text that spills out of its model is usually this unit mismatch.
- **Always add `outlineColor` and `outlineWidth`** for legibility against any background.
- One idea per sign, ≤ 10 words, large type: **build-ui** → *Rules: show, don't tell*.
- **Free-standing labels go in open air:** solid geometry occludes world-space text, so keep no solid model within 2 m horizontally, leave height clearance, and add a `BM_Y` `Billboard`. A sign mounted flat on a wall needs no Billboard.
- **A TextShape faces its local -Z**: it reads correctly for a viewer on the entity's **-Z side**. To label the **+Z face** of a model, parent the label to it at a small `+Z` offset and rotate it **180° about Y**; otherwise the sign is mirrored or invisible from the side players approach.
- **Text lying on a floor:** `rotation: Quaternion.fromEulerDegrees(90, 0, 0)` turns the readable side up (`-90` points it into the floor); `fromEulerDegrees(90, 180, 0)` flips which side reads it upright. Lift it at least 3 cm above the floor mesh: at 1.5 cm it z-fights and vanishes.
- **TextShape is unlit**, custom fonts included: `LightSource`s and the skybox ambient never touch it, so white text stays full white in a dark scene, reads as glowing, and casts no shadow. For text that darkens with the scene, put a dark `textColor` on a lit `MeshRenderer.setPlane` board, or bake the text into a PBR texture.
- **Spaces do not align columns, not even with `Font.F_MONOSPACE`**: the gaps collapse. Use **one TextShape per column**, each at its own x and aligned with `TAM_MIDDLE_LEFT` / `TAM_MIDDLE_RIGHT`, with the rows as `\n`-separated lines.
- **Custom typeface:** set `fontSrc` to a `.ttf` in the scene (or a Google Fonts family name, which the desktop client draws as the fallback), with `font` as the fallback. SDK version, client support, mobile limits and previewing: **fonts**.

### Fitting a screen or text onto a model's display

A plane or `TextShape` dropped at a monitor model's origin sits in front of, behind or across the bezel. Read the geometry first:

1. Dump the GLB's vertices with the bounding-box script in **add-3d-models**, filtered to the faces whose normal points at the viewer, and take the rectangle of the recessed display and its depth.
2. Size the plane to that rectangle and put it 2–5 mm in front of the display surface, still behind the bezel face.
3. For text, set `fontSize`, `width`/`height` and `textWrapping` to the same rectangle instead of guessing and asking the owner to look.

## Advanced PBR Materials

`Material.setPbrMaterial(entity, { albedoColor, metallic, roughness, ... })`: `metallic` and `roughness` are 0–1 scalars.

### Transparency

```typescript
import { Material, MaterialTransparencyMode } from '@dcl/sdk/ecs'
import { Color4 } from '@dcl/sdk/math'

// Alpha blend: smooth transparency
Material.setPbrMaterial(entity, {
  albedoColor: Color4.create(1, 0, 0, 0.5), // 50% transparent red
  transparencyMode: MaterialTransparencyMode.MTM_ALPHA_BLEND
})

// Alpha test: cutout (binary visible/invisible based on threshold)
Material.setPbrMaterial(entity, {
  texture: Material.Texture.Common({ src: 'assets/Images/cutout.png' }),
  transparencyMode: MaterialTransparencyMode.MTM_ALPHA_TEST,
  alphaTest: 0.5
})
```

- `MTM_ALPHA_TEST` is cheaper than `MTM_ALPHA_BLEND`: use cutout when smooth transparency isn't needed.
- An explicit `MTM_ALPHA_BLEND` stays blended (transparent queue, no depth write) even at albedo alpha 1; only auto mode turns opaque at alpha 1. Set `MTM_OPAQUE` to make it opaque.

**How the desktop Explorer resolves texture transparency** (other renderers may differ, and whether each behaviour is intended is unconfirmed):

- **PBR is the reliable recipe.** Transparency comes from `texture`'s own alpha channel × `albedoColor` alpha, given an explicit `transparencyMode` (`MTM_ALPHA_TEST` + `alphaTest`, or `MTM_ALPHA_BLEND`). In the default auto mode the texture's alpha is ignored and the material blends only when `albedoColor` alpha < 1. `alphaTexture` has no effect on PBR.
- **Basic (`setBasicMaterial`): `alphaTexture` decides everything.** With one the material alpha-blends; without one it is opaque, and `alphaTest` is never applied. So `texture` + `alphaTest` alone renders the transparent pixels' RGB, usually black.
- **`alphaTexture` is read from RGB brightness, not its alpha channel:** `texture` alpha × `albedoColor` alpha × `saturate(length(alphaTexture.rgb))`. Black is transparent, white opaque, and any single channel at full value counts as opaque. Pass a white-on-black mask; a colour texture used as its own mask cuts out every dark pixel, such as black outlines.

### Emissive (Glow Effects)

```typescript
import { Material } from '@dcl/sdk/ecs'
import { Color3, Color4 } from '@dcl/sdk/math'

Material.setPbrMaterial(entity, {
  albedoColor: Color4.create(0, 0, 0, 1),  // dark albedo: the glow reads strongest
  emissiveColor: Color3.create(0, 1, 0),   // Color3, not Color4
  emissiveIntensity: 2.0
})
```

- With an `emissiveTexture`, set `emissiveColor: Color3.White()` to show the texture's own colours.
- Pulsing or flashing emissive: at most 3 flashes per second, and a way to turn intense effects down (**lighting-environment** → *RULE: Photosensitivity*).

**GOTCHA: to animate a glow, colour or alpha, never call `setPbrMaterial` per frame.** `setPbrMaterial` / `setBasicMaterial` send the whole material on every call, identical values included, and on the desktop client a changed value restarts that entity's material load. A pulse on dozens of entities, even at 20 Hz, is a steady stream of material rebuilds. Instead:

- Quantise the pulse to a few steps per second and write only when the stepped value changes, through `Material.getFlatMutable(entity).emissiveIntensity = v` (**optimize-scene** → *Write Components Only When the Value Changes*).
- Or move something the renderer animates on its own, at no per-frame cost to the scene: a texture tween, or a glow mesh scaled or moved by a `Tween` or a clip baked into the GLB.

### Texture Maps

The PBR material's texture slots are `texture`, `bumpTexture` (normal map) and `emissiveTexture`, plus the deprecated `alphaTexture`. There is **no metallic-roughness or occlusion (ORM) slot**, so a GLB material replaced from code (`Material` or a `GltfNodeModifiers` override) loses its ORM map: pick flat `metallic` / `roughness` values for it, or keep the GLB's own material.

**Normal maps (`bumpTexture`) set from code** arrive uncompressed on desktop, so subtle ones stay smooth. They need three checks, detailed in `{baseDir}/references/rendering-patterns.md` → *Normal maps set from code*:

- the image path written as a literal in the `bumpTexture` expression, or the published scene ships it as a colour texture;
- a fallback for the mobile client, which does not render them;
- a GLB mesh with tangents instead of a primitive.

### castShadows

`setPbrMaterial` and `setBasicMaterial` accept `castShadows: boolean` (default `true`). For one node inside a GLB, use `GltfNodeModifiers` (next section).

## GltfNodeModifiers (Per-Node Overrides)

Override material or shadow casting on specific nodes within a GLTF model:

```typescript
import { GltfNodeModifiers } from '@dcl/sdk/ecs'
import { Color4 } from '@dcl/sdk/math'

GltfNodeModifiers.create(entity, {
  modifiers: [
    { path: 'RootNode/Armor', castShadows: false },  // no material needed
    { path: 'RootNode/Cape', material: { material: { $case: 'pbr', pbr: { albedoColor: Color4.Red() } } } }
  ]
})
```

- **`path`** is the GLTF node hierarchy path baked into the GLB, `/`-separated (e.g. `Scene_root/shark_skeleton/Sphere/Sphere.001`). It targets that node and its descendants; `path: ''` targets the whole model.
- **`material`** takes `$case: 'pbr'` (full PBR) or `$case: 'unlit'` (`diffuseColor`, …). Entries in one `modifiers` array can mix cases. If a target node has no material of the requested kind, the override may be ignored.
- **Textures** work here too, video and avatar included: `pbr: { texture: Material.Texture.Video({ videoPlayerEntity: someEntityWithVideoPlayer }) }`. The node keeps its GLB material until the override's textures finish loading.
- **A node that keeps its original look** has an unresolved `path` (check the Explorer log for `GLTF Node path '…' not found`) or a texture that never loaded. Prove the texture on a `MeshRenderer.setPlane` + `Material.setPbrMaterial` first, then move it into the modifier.
- **Update** with `GltfNodeModifiers.createOrReplace(entity, { modifiers: [...] })`; `GltfNodeModifiers.deleteFrom(entity)` removes all overrides. Each `createOrReplace` resends the whole array, so animate a fade or tint in a few steps per second, never every frame.
- **Day/night or on/off look:** add the override when the state changes and `deleteFrom` it to return to the GLB's material. Apply the current state when a new entity registers, not only at the next transition.
- **Blink or flash:** keep the override on and change its values (`emissiveIntensity`, `albedoColor`) per blink, then `deleteFrom` once at the end. Removal restores the GLB material at once, while a re-added override shows only after its textures load, so one removed and re-added every 0.1 s can fail to show at all.
- **An entity that never appears after repeated `[SomeSystem]` exceptions in the Explorer log is a suspended scene, not a material problem.** After three engine-side exceptions within a minute, the next one suspends the scene's systems (state `EcsError`, a `SceneExecutionException` naming the system in the log), and nothing the scene creates from then on renders. Fix or report the named exception before touching materials.

## VisibilityComponent

```typescript
import { VisibilityComponent } from '@dcl/sdk/ecs'

VisibilityComponent.create(entity, { visible: false })
VisibilityComponent.getMutable(entity).visible = true // later changes: a second create() throws
```

**Hidden is not disabled: colliders stay.** `visible: false` turns off the entity's renderers only; its `MeshCollider`, a GLB's `_collider` meshes and visible-mesh colliders keep blocking clicks and the player. To take a hidden object out of play:

- Set its masks to `ColliderLayer.CL_NONE` through `getMutable`: `MeshCollider` `collisionMask`, `GltfContainer` `visibleMeshesCollisionMask` and `invisibleMeshesCollisionMask`.
- Restore them on show. Save the old masks in a custom component on the entity, so they go when it does.

**The desktop client does not hide a `ParticleSystem`** with `VisibilityComponent`; the mobile client does. Stop an emitter with `active` / `playbackState` (**particle-system** → *Playback control*).

For distance-based LOD: **optimize-scene** → *Use LOD (Level of Detail)*.

### propagateToChildren

`visible: false` hides only this entity's own mesh. To hide a rig (a pivot with mesh children), set `propagateToChildren: true` (default `false`):

```typescript
VisibilityComponent.create(parentEntity, { visible: false, propagateToChildren: true })
```

- **The mobile client ignores `propagateToChildren`**, so the children of a hidden parent stay on screen there. For a rig that must hide on every client, give each mesh child its own `VisibilityComponent`, or set the root's `scale` to `Vector3.Zero()`. Zero all three axes: a rig squashed on one axis still shows a sliver.
- **A `TextShape` does not inherit a propagated hide on the desktop Explorer**: a label under a hidden parent stays lit. Give each `TextShape` entity its own `VisibilityComponent` and set it with the parent's. Mobile not checked.
- A child with its **own** `VisibilityComponent` keeps its own `visible` value whatever an ancestor propagates. A child without one inherits from the nearest ancestor with `propagateToChildren: true`.
- A child set to `visible: true` under a hidden parent can itself set `propagateToChildren: true` to show its own subtree again.
- Propagation follows the live `Transform.parent` hierarchy, so re-parenting changes which ancestor applies.

## Textures

- **Avatar portrait:** `Material.Texture.Avatar({ userId: '0x...' })` is a closeup of the player's face with the wearables they currently have on.
- **Filter and wrap** are options of `Material.Texture.Common({ src, filterMode, wrapMode })`, enums from `@dcl/sdk/ecs`: `TextureFilterMode.TFM_POINT` (crisp pixels), `TFM_BILINEAR`, `TFM_TRILINEAR`; `TextureWrapMode.TWM_REPEAT` (tile), `TWM_CLAMP`, `TWM_MIRROR`.
- **Box and plane primitives do not show every texture upright.** On a box, two of the four walls plus the floor and ceiling faces turn it 90° and the +z face 180°; a plane mirrors it when seen from +z. The docs list the plane `uvs` corners in the wrong order. Layout, corner order and fixes: `{baseDir}/references/rendering-patterns.md` → *Default UVs on box and plane primitives*.
- **Texture tweens** (scroll, slide, zoom) need `wrapMode: TWM_REPEAT`: same file → *Texture Tweens*.

### Flat material accessors

`Material.getFlat(entity)` and `Material.getFlatMutable(entity)` read and write material fields without the nested union, PBR or basic alike. Both throw if there is no material; `getFlatOrNull` and `getFlatMutableOrNull` return `null` instead.

```typescript
const src = Material.getFlatOrNull(entity)?.texture?.src
Material.getFlatMutable(entity).texture = Material.Texture.Common({ src: 'assets/Images/new.png' })
```

## Example scenes

- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/74,-8-gltfnodemodifier: node material, video texture and shadow overrides.
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/1,0-visibility-comp-propagation: every `propagateToChildren` override combination, with re-parenting.
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/1,1-billboard-target-entity: `targetEntity`, including a target deleted and re-created.
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/0,3-texture-movement: texture tweens with `TMT_OFFSET`, `TMT_TILING` and loops.
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/52,-52-testing-gallery: PBR material sweeps and `GltfContainer` collision masks side by side.
