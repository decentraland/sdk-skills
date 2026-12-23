# Composite Format Reference

`assets/scene/main.composite` is JSON that declares every entity in the scene's initial state. Put heavy assets here: they load faster than from code, and the user can adjust them visually in the Creator Hub.

## main.composite vs main.crdt

- **`assets/scene/main.composite`** is the source you author (or change through **creator-hub-mcp** when the scene is open in the Creator Hub).
- **`main.crdt`** (scene root) is the **binary** snapshot the build produces from it, loaded on the first frame (entities exist at `tickNumber === 1`, before `main()` runs). **Never hand-edit it**: `sdk-commands build` regenerates it on every build, and the `start` watcher on any `.composite` change. On `@dcl/sdk` 7.36.0+ a main composite that fails to read, parse or instance never overwrites it, so the preview shows the last good composite until the file is fixed (**SKILL.md** → *Post-Write Validation*).
- If a scene ships only a `main.crdt`, regenerate the composite via the Creator Hub / build rather than editing the binary. Its entities are queryable by component (e.g. `engine.getEntitiesWith(GltfContainer)`) from `main()` or a system.

## Structure

Each component lists its data per entity ID. All components of entity 512 have their data under key `"512"`:

```json
{
	"version": 1,
	"components": [
		{
			"name": "core::Transform",
			"data": {
				"512": {
					"json": {
						"position": { "x": 8, "y": 0, "z": 8 },
						"scale": { "x": 1, "y": 1, "z": 1 },
						"rotation": { "x": 0, "y": 0, "z": 0, "w": 1 },
						"parent": 0
					}
				},
				"513": {
					"json": {
						"position": { "x": 4, "y": 0, "z": 4 },
						"scale": { "x": 1, "y": 1, "z": 1 },
						"rotation": { "x": 0, "y": 0, "z": 0, "w": 1 },
						"parent": 0
					}
				}
			}
		},
		{
			"name": "core::GltfContainer",
			"data": {
				"512": {
					"json": {
						"src": "assets/asset-packs/pack1/asset1/Model.glb",
						"visibleMeshesCollisionMask": 0,
						"invisibleMeshesCollisionMask": 3
					}
				},
				"513": {
					"json": {
						"src": "assets/asset-packs/pack2/asset2/Model.glb",
						"visibleMeshesCollisionMask": 0,
						"invisibleMeshesCollisionMask": 3
					}
				}
			}
		},
		{
			"name": "core-schema::Name",
			"jsonSchema": { "type": "object", "properties": { "value": { "type": "string", "serializationType": "utf8-string" } }, "serializationType": "map" },
			"data": {
				"512": { "json": { "value": "Table" } },
				"513": { "json": { "value": "Chair" } }
			}
		}
	]
}
```

- **Transform:** `rotation` is a quaternion; `parent: 0` means top-level (child of RootEntity). Positions must fit the bounds of **SKILL.md** → *Step 0*.
- **Name every entity descriptively** ("Oak Tree", "Street Lamp"), not just those referenced in code: names are how users find entities in the Creator Hub.

### jsonSchema Rules

- **`core::` components:** no `jsonSchema`; the SDK knows them natively.
- **Non-core components** (`asset-packs::*`, `core-schema::*`): `jsonSchema` is required, or the build fails. Copy it as-is from the asset's composite in `node_modules/@dcl/asset-packs/catalog.json`. The two `core-schema::` ones are in this file.

### Entity ID Allocation

| ID | Purpose |
| --- | --- |
| 0 | RootEntity |
| 1 | PlayerEntity (reserved) |
| 2 | CameraEntity (reserved) |
| 512+ | User entities (first = 512, then 513, 514, ...). In an existing scene, start from the highest ID + 1 |

## Authoring from scratch vs edit mode

| Mode | Trigger | Inspector/auto components |
| --- | --- | --- |
| **Authoring from scratch** | The composite does not exist yet, or contains NO `inspector::*` / `composite::root` / `asset-packs::ActionTypes` | Must be **absent**: the Creator Hub generates them on first save (list: **SKILL.md** → *Authoring-from-scratch checklist*) |
| **Edit mode** | The composite contains any of them (the user has opened and saved the scene in the Creator Hub at least once) | **Keep them all**, and register every new entity in `inspector::Nodes` (next section) |

## Editing an existing composite (edit mode)

### STOP — prefer the Creator Hub MCP; never edit the file while the scene is open

**For a scene open in the Creator Hub, use its MCP server** (rule: **sdk-scenes** → *CRITICAL RULE — Editing an existing composite*; tools: **creator-hub-mcp**). It does all the bookkeeping of this section for you.

**If the Creator Hub has the scene open, your edits to `main.composite` are silently discarded.** Ask the user to close the scene (returning to the Creator Hub scene list is enough) before you write, and to reopen it afterwards. Why:

- On save the inspector **regenerates the whole file from its in-memory engine**, never reading or merging the file on disk. It also regenerates `assets/scene/entity-names.ts`.
- **Autosave is always on under the Bevy renderer** (the default) **and on by default under Babylon** (`autosaveEnabled` in the scene's `inspector-preferences.json`; opening the scene under Bevy sets a saved `false` back to `true`). It runs after *any* editor transaction: nudging the camera or selecting an entity is enough.
- The inspector never re-reads the file after the initial load, so it cannot pick your changes up either.

Symptom: the write succeeds, and moments later the entity is absent from the file, with no error. Recovery: re-apply the change through the MCP with the scene open (preferred), or close the scene, re-apply the file edit, then reopen.

### Required updates when adding a new entity (entity ID `<id>`) in edit mode

An entity that is not registered in `inspector::Nodes` renders correctly in the running scene but **does not appear in the Creator Hub entity tree**, so the user cannot select, rename, move or delete it there. Besides its `core::Transform` and feature components:

1. **`inspector::Nodes`**, in `data["0"].json.value`:
   - Append `<id>` to the END of its parent's `children` array: entity `0`'s entry, or the entry of the entity in `Transform.parent`.
   - Append `{ "entity": <id>, "children": [] }` to the END of `value` (list its own children if it has any).
2. **`core-schema::Name`**: `data["<id>"]` = `{ "json": { "value": "..." } }`. Without it the entity is anonymous in the tree and `engine.getEntityOrNullByName()` cannot find it.
3. **`inspector::TransformConfig`** (optional but expected): `data["<id>"]` = `{ "json": {} }`. It tracks per-entity proportional scaling.
4. **`assets/scene/entity-names.ts`**: add a matching `EntityNames` member so TypeScript references compile, or leave the file for the Creator Hub to regenerate. Never edit the generated header.
5. **Do NOT touch** `inspector::SceneMetadata-*`, `inspector::Selection`, `composite::root` or `asset-packs::ActionTypes`.

### Concrete shape of `inspector::Nodes`

```json
{
  "name": "inspector::Nodes",
  "jsonSchema": { /* keep as-is from the existing file */ },
  "data": {
    "0": {
      "json": {
        "value": [
          { "entity": 0, "open": true, "children": [512, 513, 531, 532] },
          { "entity": 1, "children": [] },
          { "entity": 2, "children": [] },
          { "entity": 512, "children": [] },
          { "entity": 513, "children": [] },
          { "entity": 531, "children": [] },
          { "entity": 532, "children": [] }
        ]
      }
    }
  }
}
```

- **Three independent tree roots:** `0` (RootEntity), `1` (PlayerEntity), `2` (CameraEntity). Never add `1` or `2` to any `children` array; their own `children` is always `[]`.
- `"open"` is an optional editor flag (tree row expanded). Omit it for new entities, except the empty parent that groups a generated family, which gets `"open": false` (**SKILL.md** → authoring checklist).
- `children` order is what the entity panel displays; `value` order is insertion history. They drift apart in a real file: do not align them, only append.

To find an entity in a complex scene, point the user at the entity tree's **search bar** (filters by name, case-insensitive, expands parents).

## Common Components

Each block below is the `json` value for one entity: wrap it as in *Structure* (`"data": { "512": { "json": … } }`).

### core::GltfContainer (3D models from catalog)

```json
{
	"src": "assets/asset-packs/arcade_machine_-_black/Arcade_Machine_Black.glb",
	"visibleMeshesCollisionMask": 0,
	"invisibleMeshesCollisionMask": 3
}
```

**Asset-pack path:** `assets/asset-packs/<slugified-asset-name>/<filename>`

- Slug rule: `asset.name.trim().replaceAll(' ', '_').toLowerCase()`. "Tree Forest Pink 01" → `assets/asset-packs/tree_forest_pink_01/Tree_Forest_Pink_01.glb`
- `<filename>` is the key exactly as the asset's `contents` lists it in `catalog.json`, which for the newer items includes a subfolder: "Photo Building" → `assets/asset-packs/photo_building/photo_building/photo_building.glb`. The `glb:` field of each row in **add-3d-models** → `references/asset-pack-catalog.md` is that final path.

**Default collision masks:** set `visibleMeshesCollisionMask: 0` and `invisibleMeshesCollisionMask: 3` (CL_POINTER + CL_PHYSICS) unless the model has no `_collider` mesh (**SKILL.md** → authoring checklist).

**Swapping `src` on an existing entity:** the old scale, position and rotation were tuned for the previous model and are almost never correct for a new GLB: **add-3d-models** → *Swapping a model `src`*.

### core::MeshRenderer (primitive shapes)

```json
{ "mesh": { "$case": "box", "box": { "uvs": [] } } }
```

Mesh types: `box`, `sphere`, `cylinder` (`{ "$case": "cylinder", "cylinder": { "radiusTop": 0.5, "radiusBottom": 0.5 } }`), `plane`.

**Always write `"uvs": []` for a `MeshRenderer` `box` or `plane`.** Raw JSON gets none of the TypeScript helpers' defaults, and a bare `"box": {}` fails the build with `TypeError: message.uvs is not iterable`. `sphere`, `cylinder` and all `MeshCollider` meshes have no `uvs`.

### core::MeshCollider

```json
{ "collisionMask": 1, "mesh": { "$case": "box", "box": {} } }
```

`collisionMask`: `0` = CL_NONE, `1` = CL_POINTER (pointer raycasting), `2` = CL_PHYSICS (player physics, walls, floors), `3` = both. **Omitted, it defaults to `3`**, so a bare `MeshCollider` is already clickable and solid. Set it only to narrow the behavior (e.g. `2` for a wall that shouldn't intercept clicks).

### core::Material

PBR:

```json
{
	"material": {
		"$case": "pbr",
		"pbr": {
			"albedoColor": { "r": 1, "g": 0, "b": 0, "a": 1 },
			"metallic": 0.5,
			"roughness": 0.5,
			"texture": {
				"tex": {
					"$case": "texture",
					"texture": { "src": "assets/Images/image.png", "wrapMode": 0, "filterMode": 0 }
				}
			}
		}
	}
}
```

Unlit (for video screens):

```json
{
	"material": {
		"$case": "unlit",
		"unlit": {
			"texture": {
				"tex": { "$case": "videoTexture", "videoTexture": { "videoPlayerEntity": 512 } }
			}
		}
	}
}
```

### core-schema::Tags

Groups entities for batch operations in code. **Entity `0` holds the registry**: its `tags` array must be the union of all tags used on any entity.

```json
{
	"name": "core-schema::Tags",
	"jsonSchema": {
		"type": "object",
		"properties": {
			"tags": {
				"type": "array",
				"items": { "type": "string", "serializationType": "utf8-string" },
				"serializationType": "array"
			}
		},
		"serializationType": "map"
	},
	"data": {
		"0": { "json": { "tags": ["Crystal", "Tree", "Alien"] } },
		"523": { "json": { "tags": ["Crystal"] } },
		"539": { "json": { "tags": ["Tree", "Alien"] } }
	}
}
```

### Other core components

| Component | `json` value | Notes |
| --- | --- | --- |
| `core::TextShape` | `{ "text": "Hello World", "fontSize": 3, "textColor": { "r": 1, "g": 1, "b": 1, "a": 1 } }` | |
| `core::AudioSource` | `{ "audioClipUrl": "assets/Audio/music.mp3", "playing": true, "volume": 1, "loop": true, "global": false }` | |
| `core::AudioStream` | `{ "url": "https://example.com/stream.mp3", "playing": true, "volume": 1 }` | Internet radio / icecast; no permission or hostname whitelist needed. Non-spatial by default: `"spatial": true` (optionally `spatialMinDistance` / `spatialMaxDistance`) places it at the entity |
| `core::VideoPlayer` | `{ "src": "https://example.com/video.mp4", "playing": true, "volume": 1, "loop": true }` | |
| `core::PointerEvents` | `{ "pointerEvents": [{ "eventType": 1, "eventInfo": { "button": 0, "hoverText": "Click me", "maxDistance": 10, "showFeedback": true } }] }` | |
| `core::Animator` | `{ "states": [{ "clip": "idle", "playing": true, "loop": true }, { "clip": "walk", "playing": false, "loop": true }] }` | |
| `core::Billboard` | `{ "billboardMode": 7 }` | 0=NONE, 1=X, 2=Y, 4=Z, 7=ALL |
| `core::VisibilityComponent` | `{ "visible": false }` | |
| `core::LightSource` | `{ "active": true, "color": { "r": 1, "g": 1, "b": 1 }, "intensity": 16000, "range": -1, "shadow": true, "type": { "$case": "point", "point": {} } }` | Types: `point`, `spot` |
| `core::Tween` | `{ "duration": 5000, "easingFunction": 0, "mode": { "$case": "move", "move": { "start": { "x": 0, "y": 0, "z": 0 }, "end": { "x": 5, "y": 0, "z": 0 } } }, "playing": true }` | Modes: `move`, `rotate`, `scale`, `textureMove`, `moveRotateScale`, and the endless `rotateContinuous`, `moveContinuous`, `textureMoveContinuous` |
| `core::AvatarModifierArea` | `{ "area": { "x": 4, "y": 3, "z": 4 }, "modifiers": [0], "excludeIds": [] }` | `modifiers`: `0` = `AMT_HIDE_AVATARS`, `1` = `AMT_DISABLE_PASSPORTS`, `2` = `AMT_HIDE_NAMETAGS`. `excludeIds`: wallet addresses not affected |
| `core::CameraModeArea` | `{ "area": { "x": 6, "y": 4, "z": 6 }, "mode": 0 }` | `mode`: `0` = `CT_FIRST_PERSON`, `1` = `CT_THIRD_PERSON`. For cinematic use VirtualCamera |
| `core::NftShape` | `{ "urn": "urn:decentraland:ethereum:erc721:0x06012c8cf97bead5deae237070f9587f8e7a266d:558536", "style": 0, "color": { "r": 0.6, "g": 0.25, "b": 1 } }` | |

`area` in the two area components is the region size in meters (default 1 on each axis). The runtime reads `area`, not `Transform.scale`; the Creator Hub keeps the two in sync.

## Non-core components

Do not add `asset-packs::*` components unless the user wants to use the Creator Hub. No install is needed on `@dcl/sdk` 7.15.1+ (**SKILL.md** → authoring checklist, which also has the `asset-packs::Counter` rule).

**Migrated Smart Items carry no `asset-packs::Triggers`.** Most catalog Smart Items implement their behavior as `asset-packs::Script` code; a composite containing them shows `Script` + `Actions` (whose entries are `call_script_method` pointers) + often an `asset-packs::States`, and no `Triggers` (the Health Bar keeps one `Triggers` entry so built-in damage/heal reach its script). Do not "repair" such an item by adding a trigger graph, and do not convert by hand an item placed in its older component form (it keeps working as is; the creator can take the Hub's **Update** when it is offered). See **script-components** → `references/smart-items.md`.

**SceneMetadata mirrors scene.json.** Besides name, description and layout it holds the spawn points, tags, feature toggles, skybox settings, `multiplayerServer` (`authoritativeMultiplayer`), `logsPermissions` and `hideLandscapeTerrain`, which is stored inverted: `hideLandscapeTerrain: true` ⇔ scene.json `landscapeTerrain: false`. Each time the Creator Hub opens the scene it overwrites the component from `scene.json`, and while the scene is open it writes back only the fields edited in the Hub. So change these settings in `scene.json`, with the scene closed in the Hub; a value written only into the composite is replaced on the next open.

## Referencing Composite Entities from Code

Look entities up inside `main()`, in functions called after it, or in systems: composite entities are not instantiated before that point.

### By Name

The Creator Hub auto-generates `assets/scene/entity-names.ts` with an `EntityNames` enum of every named entity:

```ts
import { engine, pointerEventsSystem, InputAction } from '@dcl/sdk/ecs'
import { EntityNames } from '../assets/scene/entity-names'

export function main() {
	setupDoor()
	// ...one setup function per feature, so a missing entity disables only its own feature
}

function setupDoor() {
	// Returns the entity or null — log the null, never skip silently
	const door = engine.getEntityOrNullByName(EntityNames.Door_1)
	if (!door) {
		console.error('[scene] entity Door_1 missing from main.composite')
		return // only this feature is off; main() keeps wiring the rest
	}
	pointerEventsSystem.onPointerDown(
		{
			entity: door,
			opts: { button: InputAction.IA_PRIMARY, hoverText: 'Open' },
		},
		function () {
			/* open door */
		}
	)
}
```

- **Pass the `EntityNames` member, never a string literal.** Renaming or deleting an entity in the Creator Hub regenerates the file, so `tsc` fails at the exact line, whereas a string silently returns `null`.
- **Never swallow the `null`**: log it and return from that feature's own setup function. An empty `if (door)` hides the loss, and a `return` from `main()` takes every later feature down. A scene the Creator Hub can edit can lose any entity your code expects.
- `engine.getEntityByName<EntityNames>(EntityNames.MyBox)` is typed non-null but never throws: called before composite entities are instantiated it silently returns a null-ish Entity. Use it only inside `main()` or later, when the entity is guaranteed to exist.

### By Tag

```ts
import { engine } from '@dcl/sdk/ecs'

export function main() {
	for (const entity of engine.getEntitiesByTag('Tree')) {
		// apply logic to every entity tagged "Tree"
	}
}
```

Tags can also change at runtime: `Tags.add(entity, 'Crystal')`, `Tags.remove(entity, 'Crystal')` (`Tags` from `@dcl/sdk/ecs`).

### Change Hub entities at the source

Code that looks up a composite entity adds behaviour to it. What the entity *is* (present or not, its collider masks, pointer events, position, a smart item's Actions) stays in the composite, where the creator sees it: change it there (through the MCP, or the edit-mode procedure above). Signs a scene has drifted, each with its fix:

| In the code | At the source |
|---|---|
| Hiding a placed entity by scaling it to `0.01`, or setting `VisibilityComponent` once at startup and never again | Delete the entity, or uncheck its visibility in the composite |
| Deleting a leftover entity from a system that runs every frame | Delete it from the composite |
| Overwriting `GltfContainer` collision masks or stripping `PointerEvents` / colliders "so clicks work" | Set the masks and pointer events on the entity in the composite |
| Finding an entity by its `GltfContainer.src` substring, or by "any entity within 2 m of this point" | Name it or tag it, then use `EntityNames` / `getEntitiesByTag` |
| A wait (`waitTimer < 3`) or a system retrying the lookup every frame "until the composite loads" | Look it up once in `main()`: composite entities exist before it runs |
| Code calling `Animator` / `AudioSource.createOrReplace` on a smart item whose Actions also drive it | Let one side own it: run the smart item's Action from code (an `ActionCallback` parameter, **script-components** → *ActionCallback parameters*), or remove its Actions and drive it all from code |

## Example scenes

- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/80,-2-main-crdt — a scene that ships only a binary `main.crdt`: static entities present at `tickNumber === 1`, queried by component in code, with a `@dcl/sdk/testing` test of the initial state.
