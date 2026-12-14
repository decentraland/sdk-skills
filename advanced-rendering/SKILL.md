---
name: advanced-rendering
description: "Materials, textures and 3D text in Decentraland scenes - PBR, emissive (glow) and transparent materials, texture modes and UVs, GltfNodeModifiers (recolor or retexture GLB nodes), TextShape, Billboard, VisibilityComponent (hiding vs disabling), faked mirrors. For screen UI see build-ui; for light sources see lighting-environment; for loading models and collision masks see add-3d-models."
---

# Advanced Rendering in Decentraland

## When to Use Which Rendering Feature

| Need | Component | When |
|------|-----------|------|
| Entity faces the camera | `Billboard` | Name tags, signs, sprite-like objects |
| Text in the 3D world | `TextShape` | Labels, signs, floating text above entities |
| Custom material appearance | `Material.setPbrMaterial` | Metallic, rough, transparent, emissive surfaces |
| Show/hide without removing | `VisibilityComponent` | LOD systems, toggling objects, conditional display |
| Modify GLTF model nodes | `GltfNodeModifiers` | Override materials or shadow casting on specific mesh nodes |
| Collision layers on a GLB | — | **add-3d-models** → *RULE: Always check for built-in colliders* |

**Decision flow:**
1. Need text on screen? → Use **build-ui** (React-ECS Label) instead
2. Need text in 3D space? → `TextShape` (+ `Billboard` to face camera)
3. Need glowing/transparent materials? → `Material.setPbrMaterial` with emissive/transparency
4. Need to override material on a model node? → `GltfNodeModifiers` with `modifiers` array

**Not available in SDK7: reflections, mirrors, render-to-texture.** There is no reflection probe, mirror or camera-to-texture component (`Material.reflectivityColor` is a specular tint, not a reflection). To fake a mirror: `{baseDir}/references/rendering-patterns.md#fake-mirror`.

## Billboard (Face the Camera)

Make entities always rotate to face the player's camera:

```typescript
import { engine, Transform, Billboard, BillboardMode, MeshRenderer } from '@dcl/sdk/ecs'
import { Vector3 } from '@dcl/sdk/math'

const sign = engine.addEntity()
Transform.create(sign, { position: Vector3.create(8, 2, 8) })
MeshRenderer.setPlane(sign)

// Rotate only on Y axis (most common — stays upright)
Billboard.create(sign, {
  billboardMode: BillboardMode.BM_Y
})
```

### Billboard Modes

```typescript
BillboardMode.BM_Y      // Rotate on Y axis only (stays upright) — most common
BillboardMode.BM_ALL    // Rotate on all axes (fully faces camera)
BillboardMode.BM_X      // Rotate on X axis only
BillboardMode.BM_Z      // Rotate on Z axis only
BillboardMode.BM_NONE   // No billboard rotation
```

- Prefer `BM_Y` over `BM_ALL` for most use cases — it looks more natural and is cheaper to render.
- `BM_ALL` is useful for particles or effects that should always directly face the camera.
- **The entity's local `−Z` faces the camera.** The Explorer aims local **+Z away** from the viewer — `Quaternion.LookRotation(billboardPos − cameraPosition)` — so on a billboarded parent a child at local `+Z` sits **behind** it and a child at local `−Z` renders **in front**, from every viewpoint. Verified against unity-explorer `BillboardSystem.cs`; a scene comment claiming `+Z` faces the camera is wrong.
- **By default a billboard faces the CAMERA, not the avatar** — the active virtual camera's world position, same file. In third person the camera and the player stand in different places and see different facings, so verify a hide-behind/peek-out trick from the player's own camera, never from a free-cam sweep. To face something else — the player's avatar (`targetEntity: engine.PlayerEntity`) or any other entity — set `targetEntity` (see **Face another entity — `targetEntity`** below).
- **No `oppositeDirection` flag.** The SDK7 `Billboard` component exposes only `billboardMode` and `targetEntity` — there is no way to invert which model face points at the camera. If a model shows its back instead of its front, rotate the model 180° on Y (`Quaternion.fromEulerDegrees(0, 180, 0)`). On a parent-Billboard + child-model setup, apply the rotation to the **child** — the Billboard owns the parent's rotation.

### Face another entity — `targetEntity`

`Billboard` has an optional `targetEntity?: Entity` field. When set, the entity reorients to face **that target entity** instead of the camera.

```typescript
// Face a specific entity instead of the camera
Billboard.create(card, { targetEntity: sphere })

// Yaw-only tracking of a target (BM_Y respected while targeting)
Billboard.create(card, { targetEntity: target, billboardMode: BillboardMode.BM_Y })

// Retarget at runtime
Billboard.getMutable(card).targetEntity = otherEntity
```

- **Unset (default)** → faces the main camera.
- Setting `targetEntity` to the **camera reserved entity** (`engine.CameraEntity`, id `2`) is equivalent to leaving it unset.
- `billboardMode` still applies: `BM_Y` with a `targetEntity` yaws to face the target on the Y axis only.
- **Gotcha:** if the referenced target entity does not exist or is deleted, billboard reorientation is **disabled** (the entity freezes at its last orientation) until the target exists again.
- **Local `−Z` points at the target**, as it points at the camera without one (unity-explorer `BillboardSystem.cs` builds `LookRotation(billboardPos − targetPos)` for both), so model an arrow pointing along `−Z`. The mobile client supports `targetEntity` too (godot-explorer `billboard.rs`).
- **Waypoint arrow over the player's head:** an empty root with `AvatarAttach` (`AAPT_NAME_TAG`) and a `Transform`, a child holding the arrow model with `Billboard` `{ billboardMode: BM_Y, targetEntity: goal }`. The billboard goes on the child because `AvatarAttach` sets the root's own pose every frame. The renderer turns it, so no system runs; hide it when the player is within a few metres of the goal.
- **Multiplayer:** a camera-facing billboard is computed locally per player (each player sees it facing themselves, nothing is synced). A `targetEntity` billboard instead faces the same way for **all** players, because the target's position is scene state. Use `targetEntity` when every player must see the same orientation.

## TextShape (3D Text)

Render text directly in 3D space:

```typescript
import { engine, Transform, TextShape, TextAlignMode } from '@dcl/sdk/ecs'
import { Vector3, Color4 } from '@dcl/sdk/math'

const label = engine.addEntity()
Transform.create(label, { position: Vector3.create(8, 3, 8) })

TextShape.create(label, {
  text: 'Hello World!',
  fontSize: 5,  // world units: 10 ≈ 1 m tall, so this is about 0.5 m
  textColor: Color4.White(),
  outlineColor: Color4.Black(),
  outlineWidth: 0.1,
  textAlign: TextAlignMode.TAM_MIDDLE_CENTER
})
```

- **`fontSize` is in world units, not pixels: `10` makes the text about 1 m tall** (SDK docs; the Explorer passes it straight to a world-space TextMeshPro, `TMPProSdkExtensions.cs`), and the parent `Transform.scale` multiplies it. `16–32` is big signage read from across a parcel; a monitor, plaque or label needs about `1–4`, or a small size under a scaled parent. Text spilling out of a monitor model (2026-10-08) was this unit mismatch, not a layout bug.
- One idea per sign, ≤ 10 words, large type: **build-ui** → *Rules: show, don't tell*.
- Always add `outlineColor` and `outlineWidth` for legibility against any background.
- **Free-standing labels go in open air:** solid geometry occludes world-space text, so keep no solid model within 2 m horizontally, leave height clearance, and add `Billboard` with `billboardMode: BillboardMode.BM_Y`. A sign mounted flat on a wall needs no Billboard.
- For a custom typeface, set `fontSrc` to a `.ttf` in the scene (or a Google Fonts family name, which the desktop client draws as the fallback), with `font` as the fallback. See **fonts** for the SDK version, client support, mobile limits, and previewing it.
- **A TextShape faces its local -Z.** It reads correctly for a viewer standing on the entity's **-Z side**, so to label the **+Z face** of a model, parent the label to it at a small `+Z` offset and rotate it **180° about Y**. Observed in-world twice (SDK 7.30.1, 2026-10-12); get it wrong and the sign is mirrored or invisible from the side players approach.
- **Text lying on a floor:** `rotation: Quaternion.fromEulerDegrees(90, 0, 0)` turns the readable −Z face up (`-90` points it into the floor); `fromEulerDegrees(90, 180, 0)` flips which side reads it upright. Lift it at least 3 cm above the floor mesh: at 1.5 cm it z-fought and vanished (in-world, Unity Explorer, 2026-10; the angles also follow from the −Z rule above and Unity's Euler convention).
- **TextShape is unlit.** The Explorer renders it with TextMeshPro's Distance Field SSD shader (`Lighting Off`, transparent queue, no shadow-caster pass), and a custom `fontSrc` font copies that material, so `LightSource`s and the skybox ambient never touch it: white text stays full white in a dark scene, reads as glowing, and casts no shadow (source: unity-explorer font assets in `Font List.asset`, which set the shader, and `SceneFontAssetsFactory.cs`, which copies it for custom fonts; in-world, 2026-11-05). For text that darkens with the scene, put a dark `textColor` on a lit `MeshRenderer.setPlane` board, or bake the text into a PBR texture.
- **Spaces do not align columns — not even with `Font.F_MONOSPACE`.** Padding a row with spaces to build a table renders with collapsed gaps (observed in-world on a 3-column board, SDK 7.30.1, 2026-10-12). Use **one TextShape per column**, each positioned at its own x and aligned with `TAM_MIDDLE_LEFT` / `TAM_MIDDLE_RIGHT`, and keep the rows as `\n`-separated lines inside each column.

### Text Alignment Options

```typescript
TextAlignMode.TAM_TOP_LEFT
TextAlignMode.TAM_TOP_CENTER
TextAlignMode.TAM_TOP_RIGHT
TextAlignMode.TAM_MIDDLE_LEFT
TextAlignMode.TAM_MIDDLE_CENTER
TextAlignMode.TAM_MIDDLE_RIGHT
TextAlignMode.TAM_BOTTOM_LEFT
TextAlignMode.TAM_BOTTOM_CENTER
TextAlignMode.TAM_BOTTOM_RIGHT
```

For the floating-label pattern (Billboard + TextShape combined into a camera-facing label), see the **Floating Label (Billboard + TextShape)** section in `{baseDir}/references/rendering-patterns.md`.

### Fitting a screen or text onto a model's display

A plane or `TextShape` dropped at a monitor model's origin sits in front of, behind or across the bezel. Read the geometry first: dump the GLB's vertices with the bounding-box script in **add-3d-models** (filter to the faces whose normal points at the viewer) and take the rectangle of the recessed display and its depth. Size the plane to that rectangle, put it 2–5 mm in front of the display surface (still behind the bezel face), and for text set `fontSize`, `width`/`height` and `textWrapping` to the same rectangle instead of guessing and asking the owner to look.

## Advanced PBR Materials

### Metallic and Roughness

```typescript
import { engine, Transform, MeshRenderer, Material, MaterialTransparencyMode } from '@dcl/sdk/ecs'
import { Color4, Color3 } from '@dcl/sdk/math'

// Shiny metal
Material.setPbrMaterial(entity, {
  albedoColor: Color4.create(0.8, 0.8, 0.9, 1),
  metallic: 1.0,
  roughness: 0.1
})

// Rough stone
Material.setPbrMaterial(entity, {
  albedoColor: Color4.create(0.5, 0.5, 0.5, 1),
  metallic: 0.0,
  roughness: 0.9
})
```

### Transparency

```typescript
// Alpha blend — smooth transparency
Material.setPbrMaterial(entity, {
  albedoColor: Color4.create(1, 0, 0, 0.5), // 50% transparent red
  transparencyMode: MaterialTransparencyMode.MTM_ALPHA_BLEND
})

// Alpha test — cutout (binary visible/invisible based on threshold)
Material.setPbrMaterial(entity, {
  texture: Material.Texture.Common({ src: 'assets/Images/cutout.png' }),
  transparencyMode: MaterialTransparencyMode.MTM_ALPHA_TEST,
  alphaTest: 0.5
})
```

- `MTM_ALPHA_TEST` is cheaper than `MTM_ALPHA_BLEND` — use cutout when smooth transparency isn't needed.
- **Dissolve with `alphaTest`:** give a PBR material `transparencyMode: MaterialTransparencyMode.MTM_ALPHA_TEST` and a `texture` whose alpha is a gradient (noise, or dark-to-light along the shape), then raise `alphaTest` from 0 to 1. The mode must be set: in the default auto mode the texture's alpha is ignored and nothing dissolves. The shape erodes along the gradient instead of fading evenly, and it stays on the opaque path, so it never sorts wrongly against alpha-blended surfaces such as water. Step the value a few times per second (*Emissive* → GOTCHA below).
- An explicit `MTM_ALPHA_BLEND` stays blended (transparent queue, no depth write) even at albedo alpha 1; only auto mode turns opaque at alpha 1. Set `MTM_OPAQUE` to make it opaque.

**How the desktop Explorer resolves texture transparency** — verified in its material systems and scene shaders (unity-explorer `dev`, 2026-11-04). Whether each behaviour is intended or a defect is unconfirmed, and other renderers may differ:

- **PBR (`setPbrMaterial`) — the reliable recipe.** Transparency comes from `texture`'s own alpha channel × `albedoColor` alpha, given an explicit `transparencyMode` (`MTM_ALPHA_TEST` + `alphaTest`, or `MTM_ALPHA_BLEND`). With the default auto mode the texture's alpha is ignored and the material blends only when `albedoColor` alpha < 1. `alphaTexture` is loaded but never bound to the PBR shader, so it has no effect here. Observed: PBR + `alphaTexture` + `MTM_ALPHA_BLEND` worked where the basic material below failed; per the source, the texture's own alpha did the work.
- **Basic (`setBasicMaterial`) — `alphaTexture` decides everything.** With an `alphaTexture` the material alpha-blends; without one it is opaque, and `alphaTest` is never applied. So `texture` + `alphaTest` alone renders the transparent pixels' RGB, usually black (observed under local asset bundles; the cause is the material code, not the bundles).
- **`alphaTexture` is read from RGB brightness, not its alpha channel:** `texture` alpha × `albedoColor` alpha × `saturate(length(alphaTexture.rgb))`, so in blend mode the colour texture's own alpha still multiplies in. Black is transparent, white opaque, and any single channel at full value counts as opaque. Pass a white-on-black mask; the colour texture used as its own mask cuts out every dark pixel (observed: black outlines vanished).

### Emissive (Glow Effects)

```typescript
// Glowing material (emissiveColor uses Color3, not Color4)
Material.setPbrMaterial(entity, {
  albedoColor: Color4.create(0, 0, 0, 1),
  emissiveColor: Color3.create(0, 1, 0),  // Green glow
  emissiveIntensity: 2.0
})

// Emissive with texture
Material.setPbrMaterial(entity, {
  texture: Material.Texture.Common({ src: 'assets/Images/diffuse.png' }),
  emissiveTexture: Material.Texture.Common({ src: 'assets/Images/emissive.png' }),
  emissiveIntensity: 1.0,
  emissiveColor: Color3.White()
})
```

- Use `emissiveColor` with a dark `albedoColor` for maximum glow visibility.
- Pulsing or flashing emissive: at most 3 flashes per second, and a way to turn intense effects down — **lighting-environment** → *RULE: Photosensitivity*.

**GOTCHA — animating a glow, colour or alpha: never call `setPbrMaterial` per frame.** `setPbrMaterial` / `setBasicMaterial` are `createOrReplace`: the SDK sends the whole material on every call, identical values included (`@dcl/ecs` `lww-element-set-component-definition.ts`), and on the desktop client a changed value restarts that entity's material load (unity-explorer `StartMaterialsLoadingSystem`). A pulse on dozens of entities at frame rate, or even 20 Hz, is a steady stream of material rebuilds. Instead:

- Quantise the pulse to a few steps per second and write only when the stepped value changes, through `Material.getFlatMutable(entity).emissiveIntensity = v` (a mutable write, which the SDK skips when the bytes did not change).
- Or move something the renderer animates on its own, at no per-frame cost to the scene: a scrolling or tiling texture tween (*Texture Tweens* below), or a glow mesh scaled or moved by a `Tween` or a clip baked into the GLB.
- Compare-then-write applies to every component: **optimize-scene** → *Write Components Only When the Value Changes*.

### Texture Maps

```typescript
Material.setPbrMaterial(entity, {
  texture: Material.Texture.Common({ src: 'assets/Images/diffuse.png' }),
  bumpTexture: Material.Texture.Common({ src: 'assets/Images/normal.png' }),
  emissiveTexture: Material.Texture.Common({ src: 'assets/Images/emissive.png' })
})
```

These three are the PBR material's texture slots (plus the deprecated `alphaTexture`): there is **no metallic-roughness or occlusion (ORM) slot** (`material.proto`, `PbrMaterial`). Metallic and roughness are scalars, so a GLB material replaced from code (`Material` or a `GltfNodeModifiers` override) loses its ORM map: pick flat `metallic` / `roughness` values for it, or keep the GLB's own material.

**Normal maps (`bumpTexture`) set from code:**

- **Write the file name as a string literal inside the `bumpTexture` expression**, or name the file `*_normalMap.png`. After publishing, the asset-bundle converter ships every image as an sRGB colour texture unless something marks it as a normal map: a glTF in the scene using it as `normalTexture`, an image-path literal it finds in the scene code's `bumpTexture` value (`'assets/Images/water_normal.png'`, or `folder + 'water_normal.png'`), or a `_normalMap` name on an image whose pixels look like a normal map (abgen `scriptrefs.rs`). A path held in a constant declared elsewhere, or a name assembled from pieces, is not found, and the bundled normal map then lights wrong; check normal-mapped surfaces in the published scene.
- **The mobile client does not render normal maps on code materials.** It assigns the texture but never enables normal mapping (godot-explorer `material.rs`, also for `GltfNodeModifiers` overrides). Make the surface read without bumps there: a painted base-colour `texture` that matches the normal map's tiling, swapped in once platform detection settles (**advanced-input** → *Platform detection*).
- **Desktop primitives have no tangents.** `MeshRenderer` plane and box meshes are built with positions, normals and UVs only (unity-explorer `PlaneFactory.cs`, `BoxFactory.cs`), and normal mapping needs tangents [UNVERIFIED in-world: how a `bumpTexture` on a primitive looks]. For a normal-mapped surface that must read (water, a wall), use a GLB mesh exported with tangents and apply the material with a whole-model `GltfNodeModifiers` override.

### castShadows

Both `setPbrMaterial` and `setBasicMaterial` accept `castShadows: boolean` (default `true`). Set `false` to stop a surface from casting shadows without changing its appearance:

```typescript
Material.setPbrMaterial(entity, { albedoColor: Color4.Green(), castShadows: false })
```

For disabling shadows on a specific node inside a GLTF model, use `GltfNodeModifiers` with `castShadows: false` instead (next section).

## GltfNodeModifiers (Per-Node Overrides)

Override material or shadow casting on specific nodes within a GLTF model:

```typescript
import { GltfNodeModifiers } from '@dcl/sdk/ecs'

GltfNodeModifiers.create(entity, {
  modifiers: [
    {
      path: 'RootNode/Armor',     // GLTF hierarchy path
      castShadows: false           // Disable shadow casting for this node
    }
  ]
})
```

To override the material or shadow casting of the **entire** model (`path: ''`) — including the nested `material: { material: { $case: 'pbr' | 'unlit', ... } }` shape — see the **GltfNodeModifiers — Whole-Model Material Override** section in `{baseDir}/references/rendering-patterns.md`.

**Modifier details** (from the `74,-8-gltfnodemodifier` test scene):

- `path` is the GLTF node hierarchy path, `/`-separated (e.g. `Scene_root/shark_skeleton/Sphere/Sphere.001`). `path: ''` targets the whole model; a nested path targets one node and its descendants.
- `material` accepts either `$case: 'pbr'` (full PBR: `albedoColor`, `emissiveColor`, `emissiveIntensity`, textures, …) or `$case: 'unlit'` (`diffuseColor`, …). Different nodes in the same `modifiers` array can use different cases.
- Textures work here too, including video: `pbr: { texture: Material.Texture.Video({ videoPlayerEntity: someEntityWithVideoPlayer }) }`. A node override goes through the same material loader as `Material` on a primitive — avatar (`Material.Texture.Avatar`) and video textures included — and the node keeps its GLB material until the override's textures finish loading. A node that keeps its original look therefore has an unresolved `path` (check the Explorer log for `GLTF Node path '…' not found`) or a texture that never loaded: prove the texture on a `MeshRenderer.setPlane` + `Material.setPbrMaterial` first, then move the same texture into the modifier.
- `castShadows: false` per node (no `material` needed) disables shadow casting for that node only.
- One `modifiers` array can contain many entries, each targeting a different `path` in a single call.
- **Finding node names**: read them from the GLB's `nodes` (the scripts in **add-3d-models** → `references/model-patterns.md` parse its JSON chunk). In-world, a `path` that does not exist logs `GLTF Node path '…' not found` (client category `GLTF_CONTAINER`, in `Player.log`) and leaves the model untouched; only when the model loaded as a raw GLTF in a local preview is the list of valid paths logged after it (unity-explorer `GltfNodeModifierSystemBase.FindRendererByPath`, `LoadGLTFSystem`). The desktop preview loads local asset bundles by default, so to get the list launch with raw GLTFs (Explorer flag `--lsd-raw-gltf`, the Creator Hub's **Load Raw GLTFs**: **create-scene** → `references/preview-options.md`), and remove the probe once read.
- Update with `GltfNodeModifiers.createOrReplace(entity, { modifiers: [...] })`; remove all overrides with `GltfNodeModifiers.deleteFrom(entity)`. Each `createOrReplace` resends the whole array, even with identical values, and the renderer applies it again, so animate a fade or tint in a few steps per second, never every frame (**optimize-scene** → *Write Components Only When the Value Changes*). For a day/night or on/off look, add the override when the state changes and `deleteFrom` it to return to the GLB's material, and apply the current state when a new entity registers rather than only at the next transition. **For a blink or flash, keep the override on and change its values** (`emissiveIntensity`, `albedoColor`) per blink, then `deleteFrom` once at the end. Removal restores the GLB material at once, while a re-added override shows only after its textures load (unity-explorer `CreatePBRMaterialSystem.cs`; the local preview reloads them every time), so an override removed and re-added every 0.1 s can fail to show at all.
- **An entity that never appears after repeated `[SomeSystem]` exceptions in the Explorer log is a suspended scene, not a material problem.** The Explorer suspends a scene's systems on the next engine-side exception once three have landed within a minute (`SceneExceptionsHandler`, state `EcsError`, a `SceneExecutionException` naming the system in the log); from then on nothing the scene creates renders. Read and fix (or report) the named exception before touching materials (observed 2026-08: a per-entity material override made the model 'invisible').

Node paths are engine-visible names baked into the GLB, not arbitrary — if a target node has no material of the requested kind, the override may be ignored.

## VisibilityComponent

Show or hide entities without removing them:

```typescript
import { engine, VisibilityComponent } from '@dcl/sdk/ecs'

// Hide an entity
VisibilityComponent.create(entity, { visible: false })

// Toggle visibility
const visibility = VisibilityComponent.getMutable(entity)
visibility.visible = !visibility.visible
```

**Hidden is not disabled: colliders stay.** `visible: false` turns off the entity's renderers only (the Explorer's visibility systems set `Renderer.enabled`); its `MeshCollider`, a GLB's `_collider` meshes and visible-mesh colliders keep blocking clicks and the player. To take a hidden object out of play, save its masks and set them to `ColliderLayer.CL_NONE` (`MeshCollider` `collisionMask`, `GltfContainer` `visibleMeshesCollisionMask` and `invisibleMeshesCollisionMask`, through `getMutable`), restoring them on show; store the saved masks in a custom component on the entity so they go when it does.

`visible: false` hides only this entity's own mesh. Its children stay visible unless you also set `propagateToChildren: true` (default `false`). To hide a rig (a pivot with mesh children), write `{ visible: false, propagateToChildren: true }`. Hide it this way rather than scaling one axis of its parent to near zero: a squashed rig still shows a sliver.

- **The mobile client ignores `propagateToChildren`**: its `VisibilityComponent` hides only the entity's own visuals (godot-explorer `visibility.rs`), so the children of a hidden parent stay on screen there. For a rig that must hide on every client, give each mesh child its own `VisibilityComponent`, or set the root's `scale` to `Vector3.Zero()` on all three axes, which every client passes down to children.
- **The desktop client does not hide a `ParticleSystem`** with `VisibilityComponent`: no visibility system handles particles (unity-explorer `Visibility/Systems`), while the mobile client does hide them. Stop an emitter with `active` / `playbackState` (**particle-system** → *Playback control*).

For a distance-based LOD (Level of Detail) system that toggles `VisibilityComponent` per frame, see the **LOD via VisibilityComponent** section in `{baseDir}/references/rendering-patterns.md`.

### propagateToChildren

Set `propagateToChildren: true` on a `VisibilityComponent` to apply visibility to all children in the hierarchy at once. Without it (the default), children of a hidden entity keep rendering:

```typescript
VisibilityComponent.create(parentEntity, { visible: false, propagateToChildren: true })
```

Rules (verified against the `1,0-visibility-comp-propagation` test scene):
- If a child has its **own** `VisibilityComponent`, that value wins regardless of what an ancestor propagates — even if the child's own `propagateToChildren` is `false`, the child stays at its own `visible` value and does not re-inherit the parent's.
- If a child has **no** `VisibilityComponent`, it inherits from the nearest ancestor with `propagateToChildren: true`.
- A child that overrides an invisible parent to `visible: true` can itself set `propagateToChildren: true` to force its own subtree visible again — propagation re-evaluates at each node that carries a `VisibilityComponent`.
- Propagation follows the live `Transform.parent` hierarchy: re-parenting an entity at runtime changes which ancestor's propagated visibility applies to it.
- **A `TextShape` does not inherit a propagated hide on the desktop Explorer.** Its visibility system re-enables the text every frame from the entity's **own** `VisibilityComponent`, or from nothing when it has none (unity-explorer `VisibilityTextShapeSystem.cs`, `origin/main` 2026-12-03), so a label under a hidden parent stays lit (observed 2026-11 on a timed popup). Give each `TextShape` entity its own `VisibilityComponent` and set it with the parent's. Mobile not checked.

## Textures

### Avatar Texture

Generate a texture from a player's avatar portrait:

```typescript
Material.setPbrMaterial(portraitFrame, {
  texture: Material.Texture.Avatar({ userId: '0x...' })
})
```

This will fetch a thumbnail image with a closeup of the player's face, wearing the wearables that this player currently has on.


### Texture Modes

Control how textures are filtered and wrapped:

```typescript
import { TextureFilterMode, TextureWrapMode } from '@dcl/sdk/ecs'

Material.setPbrMaterial(entity, {
  texture: Material.Texture.Common({
    src: 'assets/Images/pixel-art.png',
    filterMode: TextureFilterMode.TFM_POINT,    // crisp pixels (no smoothing)
    wrapMode: TextureWrapMode.TWM_REPEAT        // tile the texture
  })
})
```

Filter modes: `TFM_POINT` (pixelated), `TFM_BILINEAR` (smooth), `TFM_TRILINEAR` (smoothest).
Wrap modes: `TWM_REPEAT` (tile), `TWM_CLAMP` (stretch edges), `TWM_MIRROR` (mirror tile).

### Default UVs on box and plane primitives

`MeshRenderer.setBox` / `setPlane` without `uvs` use the desktop Explorer's built-in layout (unity-explorer `BoxFactory.cs` / `PlaneFactory.cs`), and on a **box it differs per face**. With the box unrotated, and "upright" meaning the texture's top row is at the top as a viewer facing that face sees it:

| Face | How the texture reads |
| --- | --- |
| −z | upright |
| +z | rotated 180° |
| −x and +x | rotated 90° (the texture's u axis runs vertically) |
| top (+y) and bottom (−y) | rotated 90° (u runs along z, v along x; for a viewer facing +z) |

So any texture with an orientation — lettering, brick courses, wood grain, a floor pattern — comes out turned on two of the four walls and on floors and ceilings. Yawing the box 90° only moves the problem to the other pair of walls. Fixes, best first: pass explicit `uvs` — 48 floats, 6 faces × 4 corners × (u, v), checked in preview since the docs helper's corner order is wrong for planes (below); or build the surface from `setPlane` entities, one per face; or ship a GLB.

Custom plane `uvs` are 16 floats, two faces of 4 corners × (u, v), each face in the order **bottom-left, top-left, top-right, bottom-right** as seen from that face's own side; the default is `[0,0, 0,1, 1,1, 1,0,  1,0, 1,1, 0,1, 0,0]` (unity-explorer `PlaneFactory.cs`); the second face's default is what mirrors the texture from +z (below). The docs' Materials page lists the corners as lower-left, lower-right, upper-right, upper-left, which rotates and squashes the texture (Creator Fund review 2026-12: two teams found the same order).

A **plane** is two-sided: u runs along local +x and v along local +y, so the texture reads upright and unmirrored from the −z side and mirrored left-to-right from the +z side (in-world, 2026-11-05, on a wall-mounted plane). Laid flat with `Quaternion.fromEulerDegrees(90, 0, 0)`, the unmirrored side faces up and the texture's top points to world +z [DERIVED, not checked in-world].

### Texture Tweens

For animated texture patterns (`Tween.setTextureMoveContinuous` scrolling, `Tween.setTextureMove` slide-once, `TMT_OFFSET` vs `TMT_TILING` movement types, and looping via `TweenSequence`) — all requiring a texture with `wrapMode: TWM_REPEAT` — see the **Texture Tweens** section in `{baseDir}/references/rendering-patterns.md`.


### FlatMaterial Accessors

The `Material` component provides shortcut methods that skip the nested union structure, making material access more ergonomic:

| Method | Returns | Throws if no material? |
|---|---|---|
| `Material.getFlat(entity)` | Read-only `FlatMaterial` | Yes |
| `Material.getFlatOrNull(entity)` | Read-only `FlatMaterial \| null` | No |
| `Material.getFlatMutable(entity)` | Read/write `FlatMaterial` | Yes |
| `Material.getFlatMutableOrNull(entity)` | Read/write `FlatMaterial \| null` | No |

```typescript
// Read a property safely
const src = Material.getFlatOrNull(entity)?.texture?.src

// Mutate a texture in-place without knowing PBR vs Basic
Material.getFlatMutableOrNull(entity)!.texture = Material.Texture.Common({ src: 'assets/Images/new.png' })
```

## Example scenes

Engine-team test scenes exercising these APIs against the real runtime:

- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/74,-8-gltfnodemodifier — `GltfNodeModifiers` overriding PBR/unlit materials, video textures, per-node colors and `castShadows` on specific GLTF nodes; `createOrReplace`/`deleteFrom`; wrong-path console-dump debug trick.
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/1,0-visibility-comp-propagation — `VisibilityComponent` `propagateToChildren` across a parent/child/grandchild hierarchy with runtime re-parenting, covering every override combination.
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/1,1-billboard-target-entity — `Billboard.targetEntity`: unset (faces the camera), tracking a moving entity, a target deleted and re-created (orientation freezes while the target is absent, resumes when it returns), `BM_Y` vs `BM_ALL` against the same target, and `targetEntity: engine.CameraEntity` behaving identically to unset.
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/0,3-texture-movement — texture tweens via `Tween.setTextureMove` with `TextureMovementType.TMT_OFFSET` and `TMT_TILING`, paired with `TweenSequence` loops; also `Billboard` + `TextShape`.
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/52,-52-testing-gallery — PBR material sweeps (metallic/roughness/emissive/normal-map) and `GltfContainer` collision-mask combinations shown side by side.
