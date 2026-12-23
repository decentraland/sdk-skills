# Entity Validation Rules

Which components an entity must or must not combine, whether it is defined in `main.composite` or created at runtime in TypeScript.

## Tier 1 — Critical (prevent runtime breakage)

| Rule | If an entity has | It must have |
| --- | --- | --- |
| 1 `pointer-events-requires-collider` | `PointerEvents`, **or** a trigger of type `on_input_action` / `on_click` | A `MeshCollider` whose `collisionMask` includes `CL_POINTER`, **or** a `GltfContainer` whose `visibleMeshesCollisionMask` or `invisibleMeshesCollisionMask` includes it. Otherwise clicks are silently ignored |
| 2 `invisible-collider-requires-gltf-or-mesh` | `VisibilityComponent` with `visible: false`, meant as a collider | A `GltfContainer` with `visibleMeshesCollisionMask > 0` or `invisibleMeshesCollisionMask > 0`, **or** a `MeshCollider` with `collisionMask > 0`. Otherwise the wall, dome or ramp looks correct in the editor and blocks nothing in-world |
| 2b `audio-source-requires-transform` | `AudioSource`, spatial **or** `global: true` | A `Transform`. Without one the desktop Explorer never plays it, while the SDK and the headless engine accept it and it builds cleanly. Usually missed on runtime-created "global music" entities |
| 3 `trigger-action-references-must-resolve` | A trigger that references an action by name (e.g. `name: "Sit Here"`) | An `Actions` component containing an action with that name. For `{self}`, validate within the same entity; for a cross-entity reference, validate only the format (the target may not be in scope) |

- **Test the pointer bit with `mask & 1`**, not `≥ 1`: `CL_PHYSICS` (2) alone has no pointer bit. An **unset** `MeshCollider` mask defaults to `CL_POINTER | CL_PHYSICS` (3), so a bare `MeshCollider` passes rule 1.
- Rule 2 covers hand-built blockers and older placed items. The Creator Hub's invisible Wall / Sphere / Dome / Cylinder / Ramp items placed now carry no `VisibilityComponent`: they are a collider-only `GltfContainer` (`visibleMeshesCollisionMask: 0`, `invisibleMeshesCollisionMask: 2`) plus an editor-only `asset-packs::Placeholder` (**script-components** → `references/smart-items.md` → *Invisible blockers*).

## Tier 2 — High value (prevent subtle errors)

| Rule | If an entity has | It must have |
| --- | --- | --- |
| 4 `animator-requires-gltf` | `Animator` | `GltfContainer`: the clips live in the model |
| 5 `video-player-requires-display` | `VideoPlayer` | `GltfNodeModifiers` or `Material` (to bind the VideoTexture), **and** `GltfContainer` or `MeshRenderer` (the surface). Without them it plays audio only |
| 6 `states-referenced-in-triggers` | `States` | At least one trigger or action that references them (`set_state`, `when_state_is`, etc.); unreferenced states point to a misconfigured interaction |
| 7 `tween-requires-transform` | `Tween` or `TweenSequence` | `Transform` |
| 8 `light-source-requires-transform` | `LightSource` | `Transform` |
| 9 `avatar-attach-requires-transform` | `AvatarAttach` | `Transform`. The Explorer overwrites its position and rotation with the anchor's every frame (only `scale` is kept), so it is **not** an offset: put offsets on children of the attached entity (**player-avatar** → "Avatar Attachments") |
| 10 `virtual-camera-requires-transform` | `VirtualCamera` | `Transform`: the camera's position and facing direction |

## Tier 3 — Nice to have (quality and consistency)

- **11 `asset-files-exist`:** every path in a component (`src` of `GltfContainer`, `audioClipUrl` of `AudioSource`, etc.) is a file in the project. `{assetPath}` resolves relative to the asset's directory.
- **12 `actions-component-has-unique-names`:** `name` values within an `Actions` component are unique. With duplicates only the first matching action runs; the rest are silently skipped.
- **13 `placeholder-no-runtime-collision-needed`:** an entity with `Placeholder` (editor-only, no collider at runtime) must not have `PointerEvents` without a `MeshCollider`.
- **14 `trigger-conditions-reference-valid-components`:** a condition of type `when_state_is` or `when_counter_equals` needs `States` or `Counter` on the referenced entity, or it never evaluates.
- **15 `text-shape-mutually-exclusive`:** an entity with `TextShape` should not have `MeshRenderer` or `GltfContainer`: both render overlapping on the same Transform. The SDK does not enforce this; put the text on a child entity.
