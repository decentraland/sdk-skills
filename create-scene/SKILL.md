---
name: create-scene
description: Scaffold a new Decentraland SDK7 scene project, edit an existing scene's scene.json (parcels, spawn points, permissions, tags, feature toggles, skybox time), or pick preview options (start flags, Creator Hub Play Options). For publishing see deploy-scene or deploy-worlds.
---

# Create a New Decentraland SDK7 Scene

| Read | When |
| --- | --- |
| `{baseDir}/references/scene-json.md` | Writing or editing any `scene.json` field |
| `{baseDir}/references/preview-options.md` | Choosing preview flags or Creator Hub Play Options, or something looks different in the Bevy editor viewport |
| `{baseDir}/references/platform-provided.md` | Planning features: what the Explorer already provides, what a scene in a shared world can and cannot do |
| `{baseDir}/references/entity-validation-rules.md` | Checking which components require or exclude each other |

## 1. Ask What They Want to Build

If the user hasn't described their scene, ask:

- What kind of scene? (gallery, game, social space, interactive art, etc.)
- How many parcels? (default: 1 parcel = 16x16m; maximum 100×100 parcels, larger requests are clamped with a warning: **sdk-scenes** → *Size cap*)
- Any specific features? (3D models, interactivity, UI, multiplayer)
- For a game or activity: does everyone present share one run, or does each visitor get their own? Settle it before writing game state: **multiplayer-sync** → *Shared or per-visitor? Decide first*.

Plan where each piece of a level lives before writing code: everything present at load goes in the composite, including a baked level GLB, a looped or tabled layout and props that code hides or animates later (**sdk-scenes** → *CRITICAL RULE — Composite-first scene authoring*). It gets there through the Creator Hub MCP first, otherwise the **composites** layout generator with the scene closed in the Hub.

Do not plan a login, nickname prompt, chat, friends list, emote menu, avatar editor or loading screen by default: the Explorer provides all of them (`{baseDir}/references/platform-provided.md`).

## 2. Scaffold the Project

Run `npx @dcl/sdk-commands init` in the empty project folder. It writes scene.json, package.json, tsconfig.json and src/index.ts from the current official template and installs dependencies (`--skip-install` skips that; `--yes` overrides the empty-folder check).

Generate scene.json, package.json and tsconfig.json with `init`, not by hand: the SDK templates change between versions and hand-written copies diverge. Keep the template tsconfig's `jsx` / `jsxImportSource` settings.

**Then pin the SDK** right after scaffolding: `{baseDir}/../sdk-scenes/references/sdk-versions.md` → *Pin the SDK*.

## 3. Find Matching 3D Assets

If the user wants new models or sounds, search the free catalogs and suggest matches; download only after they confirm:

1. Grep `{baseDir}/../add-3d-models/references/model-catalog.md` (never read it whole: 5,700+ models with descriptions, dimensions, animations and download URLs).
2. Read `{baseDir}/../audio-video/references/audio-catalog.md` (50 free sounds).
3. Suggest matches. Once confirmed, download the models into `assets/Models/`:
   ```bash
   mkdir -p assets/Models
   curl -o assets/Models/arcade_machine.glb "https://models.dclregenesislabs.xyz/blobs/bafybei..."
   ```

For natural ground (hills, valley, island, pond) in a scene the user edits in the Creator Hub, suggest its terrain tool before a model or generated ground: `{baseDir}/../add-3d-models/references/terrain-tool.md`.

- **`GltfContainer.src` takes only local files**, never an external URL.
- **Download into `assets/Models/`**, never the scene root.
- **Existing folders take precedence.** If the scene already has `assets/scene/Models/` (legacy layout), `assets/asset-packs/` (Creator Hub asset packs) or `assets/custom/` (Creator Hub custom items), reuse those paths instead of creating a parallel `assets/Models/`. The same goes for `assets/Audio/`, `assets/Images/` and `assets/Videos/`.

**Done when:** every model the user approved is in that folder, each file is non-empty and begins with the `glTF` magic bytes (`head -c 4 file.glb`; a curl that saved an HTML error page fails this), and no downloaded file sits at the project root. If the user declined new models, nothing is downloaded.

## 4. Customize the Generated Files

### scene.json

- `display.title` and `display.description`: the scene name and a short description.
- `tags`: root-level array, 1-3 categories from the predefined list (`{baseDir}/references/scene-json.md` → Tags (scene categories)). **Always set this**, even if the user never mentions categories: infer them from the theme (shooting gallery → `["game"]`, dance club → `["music", "social"]`). A scene with no tags is uncategorized in the Places dApp.
- `scene.parcels`: list every parcel (`["0,0", "0,1", "1,0", "1,1"]` for 2x2). `scene.base`: the southwest corner parcel.
- Template leftovers: replace `contact.name: "SDK"` with the creator's name (or empty it), point `display.navmapThumbnail` at a file that exists or drop it until one does, and delete `requiredPermissions` (the Creator Hub template's two entries do nothing in a scene).

Every other field (spawn points, feature toggles, `landscapeTerrain`, `worldConfiguration`), parcel layouts and bounds: `{baseDir}/references/scene-json.md`.

### Composite vs TypeScript — where entities go

Every entity present at scene load goes in `assets/scene/main.composite`; `src/index.ts` holds only behavior, runtime-spawned entities, systems and UI. Decision table and rationale: **sdk-scenes** → *CRITICAL RULE — Composite-first scene authoring*.

### assets/scene/main.composite

> **Editing an existing scene?** Follow **sdk-scenes** → *CRITICAL RULE — Editing an existing composite* before touching the file (Creator Hub MCP first; edit-mode `inspector::Nodes` registration otherwise).

Minimal example, a single named box. Components share entity IDs across their `data` maps, so all of entity `512`'s data lives under the `"512"` key:

```json
{
	"version": 1,
	"components": [
		{
			"name": "core::Transform",
			"data": {
				"512": {
					"json": {
						"position": { "x": 8, "y": 1, "z": 8 },
						"scale": { "x": 1, "y": 1, "z": 1 },
						"rotation": { "x": 0, "y": 0, "z": 0, "w": 1 },
						"parent": 0
					}
				}
			}
		},
		{
			"name": "core::MeshRenderer",
			"data": { "512": { "json": { "mesh": { "$case": "box", "box": { "uvs": [] } } } } }
		},
		{
			"name": "core-schema::Name",
			"jsonSchema": { "type": "object", "properties": { "value": { "type": "string", "serializationType": "utf8-string" } }, "serializationType": "map" },
			"data": { "512": { "json": { "value": "BlueCube" } } }
		}
	]
}
```

Full format (GLB models with collision masks, tags, several entities): `{baseDir}/../composites/composite-reference.md`. A primitive players must not walk through also needs a `MeshCollider`: **sdk-scenes** → *A `MeshRenderer` only draws*.

- **Floor entities sit at y 0.01 or higher**, or they z-fight with the default ground.
- The center of a single-parcel scene is (8, 0, 8) at ground level, Y up.
- Floors and walkable surfaces belong at Y ≥ 0, because players cannot descend below ground. Entities _can_ be placed at negative Y, a legitimate way to hide them.

### src/index.ts

Fetch composite entities by name (`engine.getEntityOrNullByName(EntityNames.BlueCube)`) or tag inside `main()`, never re-create them: `{baseDir}/../composites/composite-reference.md` → Referencing Composite Entities from Code. File split: **sdk-scenes** → *Code layout*.

**Done when:**

1. `main.composite` parses as JSON and every entity ID in any component's `data` map has a `core::Transform` and a `core-schema::Name` entry.
2. Every composite position lies within parcel bounds (`0 ≤ x ≤ 16·width`, `0 ≤ z ≤ 16·depth`). An entity entirely outside is silently hidden; a model straddling the boundary renders only the part inside.
3. `src/index.ts` creates no load-time scenery: grep for `engine.addEntity` and confirm every hit is a runtime spawn.
4. `scene.json` has `"runtimeVersion": "7"` and `scene.base` is a member of `scene.parcels`.
5. `npm run build` exits 0. On `@dcl/sdk` 7.36.0+ that also proves the main composite built (a failed one stops the build with `Could not build the scene's main composite`); an older SDK exits 0 with an error line and a `main.crdt` missing that composite's entities.

## 5. Post-Creation Steps

Run `npx @dcl/sdk-commands start`. It serves the scene at http://localhost:8000 and opens it in the Desktop Explorer; `--web` opens the Bevy Web browser client instead. Other flags and the Creator Hub equivalents: `{baseDir}/references/preview-options.md`. Two clients for multiplayer testing: **multiplayer-sync** → *Multiplayer Testing*.

**Keep `.dclignore` (project root) up to date.** It lists what is NOT uploaded on deploy: add working files (Blender/FBX sources, draft models, concept art, spreadsheets, notes) as they appear, without waiting to be asked (**deploy-scene** → *.dclignore — Exclude Files from Upload*).

**Done when:** the preview server responds at `http://localhost:8000` and the scene renders with no errors in the console.

## Cross-References

- Publishing: **deploy-scene** (Genesis City; also publish timing before live events) or **deploy-worlds** (a World has its own metadata separate from `scene.json`).
- Parcel limits and the local asset-bundle conversion every desktop preview runs: **optimize-scene**.
- Targeting mobile, check before writing code: flat limits in **optimize-scene** → *Mobile Scene Limits*, and feature gaps that rule out common mechanics in `{baseDir}/../sdk-scenes/references/mobile-parity.md`.
- NPCs or enemies that walk to a goal around obstacles (baked navmesh, route repair): **npc-navigation**, with the [Ground Navigation Lab](https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/95,-11-ground-navigation) as the worked example.
- Designing a game or writing a GDD: **dcl-gdd**. A playable prototype: **dcl-prototype**. Playtest surveys and test rounds: **scene-feedback**.
- Scenes edited in the Creator Hub: prefer a Script component on the entity (`start()` / `update(dt)`) over free-standing systems: **script-components**.

## Example scenes

- [sdk7-scene-template](https://github.com/decentraland/sdk7-scene-template): the clean project `init` scaffolds from.
- By mechanic, including 20 published games: `{baseDir}/../sdk-scenes/references/example-scenes.md`.
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/5,90-scene-bounds-check — non-rectangular parcel layout; shows what the engine hides past the parcel and height bounds.
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/80,-4-restricted-actions — every restricted action (`movePlayerTo`, emotes, `openExternalUrl`, `teleportTo`…). Its `requiredPermissions` entries are ignored.
- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/8,8-portable-experience — `featureToggles.portableExperiences: "enabled"` (see also the `disabled` and `hideUi` sibling scenes).
