---
name: creator-hub-mcp
description: "Edit the scene open in the Creator Hub live through its MCP server: entities, components, Smart Items, scene settings, preview. Use when `creator-hub` MCP tools are in the session, when a scene is or may be open in the Creator Hub (including before editing its main.composite, main.crdt or scene.json), when connecting an external agent to the Hub, or when the user mentions the Creator Hub AI assistant or its MCP server."
---

# Creator Hub MCP — live scene editing

The Creator Hub runs an MCP server inside the app (localhost, streamable HTTP, bearer token). Its tools read and change the scene **open in the editor**: changes apply to the live engine, show in the viewport at once, autosave to `assets/scene/main.composite`, and are undo steps for the user.

| You are… | How the tools reach you |
| --- | --- |
| **Inside the Creator Hub's AI assistant** (Settings > AI > *Enable AI Assistant*; on by default) | Pre-wired as `creator-hub`, with these skills linked into the scene. Each turn is one process: background waits never return. Attachments, `[Editor context]` chips, document links: [`reference/embedded-assistant.md`](reference/embedded-assistant.md). |
| **In another tool** (Claude Code, Cursor, Codex, Claude Desktop, …) | Connect yourself first, from the files the Hub writes while Settings > AI > *Allow other AI apps to edit your scenes* is on: [`reference/connect.md`](reference/connect.md). |

Some clients prefix the tool names (`mcp__creator-hub__<tool>` in Claude Code), others show them bare. The live catalog is authoritative over the table below.

| Before you… | Read |
| --- | --- |
| connect, reconnect, or diagnose `401` / connection refused; explain Settings > AI | [`reference/connect.md`](reference/connect.md) |
| retry after the composite did not advance on disk, a *data layer stopped* message, or `"position": {}` in a spawn point; read the Hub log | [`reference/recovery.md`](reference/recovery.md) |
| call `launch_preview`, close an Explorer, or pass positions to `explorer_*` tools | [`reference/preview.md`](reference/preview.md) |
| set the thumbnail, `creator`, `logsPermissions` or `authoritativeMultiplayer` | [`reference/scene-metadata.md`](reference/scene-metadata.md) |
| install or update these skills, or find `create-scene`, `deploy-scene`, `deploy-worlds` or `migrate-sdk6-to-sdk7` missing | [`reference/skills-install.md`](reference/skills-install.md) |
| report a Hub bug, or check a rule here against the Hub source | [`reference/internals.md`](reference/internals.md) |

## RULE — the MCP is the way to change the scene graph; the file is the fallback

**Change `assets/scene/main.composite`, `main.crdt` and `scene.json` through the tools whenever the Creator Hub MCP is available.** The rule, and why a hand edit to an open scene is silently lost, is **sdk-scenes** → *CRITICAL RULE — Editing an existing composite*. Load **sdk-scenes** as well: the rules this skill cites live there. The tools also do the bookkeeping you would do by hand (`inspector::Nodes`, `core-schema::Name`, `inspector::TransformConfig`, `entity-names.ts`, entity ids, `jsonSchema` on non-core components), and the user can undo them (Ctrl+Z, or the assistant's *Undo AI changes*), unlike a file edit.

Decision ladder, first row that matches:

1. **Tools present and answering** (`scene_state` or `get_selection` returns) → use them for every entity, component and settings change. Read the composite on disk only as a cross-check.
2. **Tools present but failing** → read the failure. Editing the file instead is the user's call, not yours.
   - `No scene is open.`: ask the creator to open it; no reconnect needed.
   - `401` or connection refused: the Hub restarted or outside access was turned off. Re-read the files ([`reference/connect.md`](reference/connect.md) → Connect) and re-register or reconnect before asking the user anything.
   - *Data layer stopped*: wait for the editor to reload the scene, then follow *RULE — confirm a batch landed on disk*.
3. **Tools absent, but the user has the Creator Hub** → connect yourself first ([`reference/connect.md`](reference/connect.md) → Connect), then ask the user only for what your client cannot do (one `/mcp` reconnect, a new session, clicking **Allow**). If that fails or they decline:
   - Hand-edit the file only with the scene closed in the Creator Hub (the **composites** skill's edit-mode rules then apply in full).
   - If the scene is (or may be) open, stop and ask the user to choose: **sdk-scenes** → Agent Behavioral Guidelines, item 5 (the three options and the wording). The code fallback is always the user's pick, never yours, not even in a non-interactive session.
4. **No Creator Hub in play** (CLI-only project, CI) → the **composites** skill's file workflow applies.

Yours to edit as files: `src/**` (saving triggers a rebuild), `assets/Scripts/*.tsx` (write the file, then `attach_script`), and asset files you add under `assets/Models/`, `assets/Images/`, etc.

**Static geometry goes in through these tools**: walls, floors, furniture and props, primitives or GLBs, a layout computed from a table or a loop included, via `create_entities`, `create_entity` + `set_component` for a single one, or `place_smart_item`. This is **sdk-scenes** → *CRITICAL RULE — Composite-first scene authoring* applied through the MCP; the file-side fallback for a generated layout is in that rule's *How static content gets into the composite*.

**On-screen UI is editor content too.** Write it in the UI Designer's editable format under `src/ui/` (**build-ui**), a small toast and UI ported from another scene included: a ported UI's mode does not carry over. Coded UI is the exception, only when the UI hits one of **build-ui**'s coded-only triggers, and say which.

**A save is not proof the running bundle has your change.**

- The preview's dev server rewrites `bin/index.js` on every save of a `.ts`, `.tsx`, `.js`, `.jsx` or `.composite` file anywhere in the project, outside `node_modules` and `dist` (on `@dcl/sdk` 7.36.0+ also outside any `.git`, `.claude`, `.agents` or `.editor` folder, so skill syncs there trigger no rebuild).
- Run no `sdk-commands build` while it runs: both write the same file and race. A save that lands mid-edit bundles half-written code (`SyntaxError`, scene unloads): the one-write-per-change rule in **unity-explorer-mcp** applies.
- When a change does not show in-world, `grep` `bin/index.js` for a string literal from the edit before debugging the scene (`ls -l` gives its time). If it is absent, touch the file and wait for the next `Bundle saved`. After a multi-step edit, reload once more before judging: the watcher can bundle an intermediate save.
- **The scene logs only `Scene ready`:** opening or reloading the scene in the Hub editor overwrote `bin/index.js` with the inspector's placeholder bundle, which runs none of your code, and a running preview serves it until the next code or `.composite` save. `touch src/index.ts` and wait for a `Bundle saved` whose bundle contains a string from your code.

**Publish replaces that dev bundle.** It rebuilds `bin/index.js` with `--production` (no inline source map) before uploading, so no manual build is needed. The preview keeps running, so write no files while Publish builds: a save of code or `main.composite` in that window puts the dev bundle back, and that is what ships (**deploy-scene** → `references/creator-hub-publish.md`).

## RULE — search the catalog before manually building any standard object

**`search_catalog` first**; build by hand only when no catalog item fits. This applies especially to:

- **Lights**: the Spotlight and Point Light Smart Items (category `lights`) bundle a GLB model, a configured `LightSource`, and Turn On / Turn Off / Toggle actions. Create a bare `LightSource` entity only for an invisible light or non-standard parameters (**lighting-environment**).
- **Interactive furniture**: doors, chairs, platforms, chests, buttons, levers. Script-based items include **Floor Pressure Button** (`buttons`, pressed while anyone stands on it, shared across players by default), **Button Pedestal** (`buttons`), **Lab Vault Door** / **Lab Capsule Door** (`doors`), **Lab Stair Platform** (`platforms`, piston), **Water Plane** / **Water Cylinder** (`materials`, splash where a player enters).
- **Media**: screens, image displays, NFT frames.
- **Triggers**: click triggers, and the one `utils` entry named **"Trigger Area"** (`e9fa0eab-44de-4efe-af77-a71171a1a73f`), a script-based invisible box or sphere the user places and resizes, with a control that seeds the AI-assistant composer with a prompt describing what should happen on enter/leave.

`place_smart_item` does what manual `set_component` calls miss: it downloads the GLB files, resolves `asset-packs::Placeholder` to the on-disk path, registers the entity in `inspector::Nodes`, and sets up `asset-packs::Script`, `asset-packs::Actions` and `inspector::Config` so the item is configurable in the Hub UI.

**Media the user already has: tell them to drag it from the Local Assets tab onto the viewport.** It spawns a catalog item pointed at their file, named after the file, with the same components and `inspector::Config` as a hand-placed item. (`.glb` / `.gltf` drop as plain models.) To do it through the tools, `place_smart_item` the same id, then `set_component` the field:

| Dropped file | Item spawned | What gets repointed |
| --- | --- | --- |
| `.png` / `.jpg` / `.jpeg` | **Image** (`37460a1e-affc-4f87-b725-118cc11d86fc`) | the `Material` PBR texture `src`; the plane is also lifted `+0.5 m` so it is not half-buried |
| `.mp3` / `.ogg` / `.wav` | **Ambient Sound - Forest Birds** (`5c8b4646-6ec0-41a0-8e9b-415a58728a9e`) | `AudioSource.audioClipUrl` |
| `.mp4` | **Video Screen** (`0201653b-bd38-48af-b9ef-a902a7e8bc9c`) | `VideoPlayer.src` **and** `asset-packs::VideoScreen.defaultURL`: the admin message bus re-seeds `src` from `defaultURL` at runtime, so setting only `src` is silently reverted. A screen placed without repointing both plays an audible demo stream (**audio-video**) |

## Tool catalog

| Group | Tool | What it does |
| --- | --- | --- |
| Read | `get_project_info` | scene.json metadata (name, parcels, base, spawn points), SDK version, dependencies. |
| Read | `scene_state` | Roster of authored entities: id, name, kind, world transform, component list, GLTF src, Smart-Item flag. Stops at the first 200 entities: beyond that, `entity_detail` by name or read the composite from disk. |
| Read | `entity_detail` | Every component value on one entity, by numeric id or Name (case-insensitive). |
| Read | `get_selection` | Entities selected in the editor (Player and Camera included). Resolve "this" / "the selected one" with it. **The Scene root is never reported**: with only the root selected the result is empty, as with nothing selected, so "this" may still mean the whole scene. |
| Read | `get_scene_metrics` | Live budget (triangles, entities, bodies, materials, textures) vs per-scene limits, plus entities out of bounds. Zeros under Bevy: see Gotchas. |
| Read | `editor_screenshot` | Image of the editor viewport (no preview needed). |
| Mutate | `create_entity` | New entity, optional `name` and `parent` id. Returns the id. |
| Mutate | `create_entities` | Up to **200** new entities in one call, each with optional `name`, `parent` and `components`. All or nothing. Returns `{entities: [{entity, name}]}` in input order, names as stored. Shape: Workflow → *Many entities at once*. |
| Mutate | `remove_entity` | Deletes an entity and its children. |
| Mutate | `set_parent` | Reparents (world position preserved). `parent: 0` = scene root. |
| Mutate | `set_component` | Create or update a component. `component` accepts short (`Transform`) or full (`core::GltfContainer`) names; `value` is the same JSON the composite stores. On update the top-level keys you pass are **merged**. |
| Mutate | `remove_component` | Removes a component by name. |
| Assets | `search_catalog` | Search the asset-packs catalog by name/category/tag, **static items as well as Smart Items**; omit `query` to list. Returns 30 items unless you pass `limit`; compare with the reply's `total`. Categories include `buildings`, `lights`, `materials`, `utils`. Notes below. |
| Assets | `place_smart_item` | Place a catalog item by `assetId` at a world `position` (default 8,0,8); files go to `assets/asset-packs/<pkg>/`. Notes below. |
| Scripts | `attach_script` | Adds an `asset-packs::Script` component pointing at a file. **Write the file first** (under `assets/Scripts/`). Optional `priority`. |
| Settings | `get_scene_settings` / `set_scene_settings` | Read / change scene.json fields (name, description, categories, tags, age rating, spawn points, skybox, terrain, `layout.parcels`, voice-chat / portable-experience flags). `layout.parcels` stays within 100×100 parcels (**sdk-scenes** → *Size cap*). Each passed field replaces the current one wholesale: read first. **Every other key is dropped silently**, `thumbnail`, `creator`, `logsPermissions` and `authoritativeMultiplayer` included (Gotchas). |
| Preview | `launch_preview`, `preview_status`, `stop_preview` | Start / poll / stop the scene in the Decentraland Explorer with its MCP server on. Read **Preview lifecycle** first. |
| Preview | `explorer_<name>` (dynamic), `explorer_call` | While a preview runs, the Explorer's runtime tools (`explorer_screenshot`, `explorer_walk`, `explorer_click_entity`, `explorer_get_scene_logs`, …) are registered live; `explorer_call(tool, arguments)` is the fallback if they don't appear. |
| Chat | `ask_user` | Blocks on a question in the Creator Hub chat; embedded assistant only. **Times out after 10 minutes** as a dismissal and discards any later answer. If the creator may have stepped away, put the question in your final message instead. |

**`search_catalog` notes.** Name, tags and caption are generated metadata, not a preview ("man" returns **Human**, a GLB of the word *HUMAN* in 3D letters). Before placing an item you have not seen, look at its `thumbnail.png` (next to its `data.json` under `assets/asset-packs/<pkg>/` once downloaded, or in the creator-hub repo under `packages/asset-packs/packs/<pack>/assets/<item>/`) or run the bounding-box audit from **add-3d-models**. The **Avatar Animations** pack (45 `_emote.glb` clips + the 32 built-in emote names) is file-only. Offline copies: **add-3d-models** → `references/asset-pack-catalog.md`, **avatar-animations** → `references/animation-catalog.md`.

**`place_smart_item` notes.**

- Most items arrive as `asset-packs::Script` code (no `Triggers`): configure them through the Script's params, and wire "When X" hooks via their optional `ActionCallback` params (**script-components**).
- Buttons, signs, effects and the invisible blockers do not sync between players by default: check **script-components** → `references/smart-items.md` → *Which items sync* before promising shared behaviour.
- **Rejects file-only assets** (Avatar Animations). A built-in emote: the error names the `triggerEmote({ predefinedEmote })` call to use. A clip: ask the user to drag the card onto the viewport (adds the file, no entity) or download it per **avatar-animations** → `references/animation-catalog.md`, then play it with `triggerSceneEmote` from code.
- **Refuses an item whose `minSdkVersion` is above the scene's `@dcl/sdk`** (the Skybox needs 7.32.0): *"\"<name>\" needs @dcl/sdk <x> or newer, and this scene has <y>…"* Ask the user to update the scene's SDK (dropping the item in the editor offers an **Update SDK** button, which updates every outdated dependency of the scene), then place it again.

## Workflow

**Read before you write.** `get_project_info` for parcels: compute bounds as in the **composites** skill Step 0, since the tools let you place entities outside the scene and `get_scene_metrics` is a weak safety net. `scene_state` to see what exists and avoid duplicate names. `get_selection` whenever the request refers to what the user has selected.

**Adding a model.**

- *Catalog item* → `search_catalog` then `place_smart_item`.
- *Architecture* (rooms, corridors, doorways, anything the avatar walks through or into) → size the envelope for the **third-person camera** before placing; realistic dimensions read cramped in-world: **add-3d-models** → "RULE: Scale interiors up for the third-person camera".
- *Model the user already has, or one you authored* → put the GLB under `assets/Models/`, then `create_entity` with a `name`, `set_component` `Transform` (`{position:{x,y,z}, rotation:{x,y,z,w}, scale:{x,y,z}}`), and `set_component` `core::GltfContainer` (`{src, visibleMeshesCollisionMask, invisibleMeshesCollisionMask}`); several models: `create_entities`. Mask rules, bounding-box audit and animation/collider checks: **add-3d-models**. Add `core::Animator` when the GLB has clips.
- *Natural ground* (hills, valley, island, pond) → the editor's terrain tool, which only the creator can drive: **add-3d-models** → `references/terrain-tool.md`. Raycast for the ground height before placing on it; `y: 0` can be buried.
- *Behaviour on it* → a Smart Item if one fits, otherwise a script under `assets/Scripts/` and `attach_script` (**script-components**), or reference the entity by name from `src/` code (`engine.getEntityOrNullByName`).

**Many entities at once.** One `create_entities` call per batch of up to 200, split when there are more:

```json
{"entities": [
  {"name": "Grove"},
  {"name": "Tree_s1", "parent": {"entry": 0}, "components": {
    "Transform": {"position": {"x": 8, "y": 0, "z": 8}},
    "GltfContainer": {"src": "assets/Models/tree.glb"}}}
]}
```

- `parent` is an existing entity id, or `{"entry": i}` for an **earlier** entry of the same call; left out = scene root. Put it there, not inside `Transform`.
- `components` maps component names to the same names and values `set_component` takes.
- Refused: a `Name` component (use `name`), any `inspector::*` component, the same component twice, unknown keys, a value that does not fit the schema. One bad entry stops the whole call (`Entry N ("name"): … Nothing was created.`): fix it and resend everything.
- Smart Items and scripts stay one per call (`place_smart_item`, `attach_script`).

**Component shapes.** Writes are validated against the real schema. Before your first write of a component type, `entity_detail` an entity that already has it, or read its entry in the **composites** format catalog. For `asset-packs::Script`, params are positional inside `layout` (**script-components**); prefer `attach_script` and let the editor build the layout.

**Drive the scene through the bound tools, a large build included**, one call at a time (the Hub serialises them anyway). **Never script a client from `.mcp.json`'s URL and token**: it bypasses the tool permission flow and puts the token in a script. Call `preview_status` before a batch (Gotchas → *Every mutation reloads a running preview*), and confirm it on disk after.

**After writing.** Check `get_scene_metrics` when you added geometry. `editor_screenshot` shows the result without a preview; `launch_preview` + `explorer_*` when you need the running scene (walk, click, logs, FPS). **unity-explorer-mcp**'s iteration loop, camera framing and performance references apply to the `explorer_*` tools unchanged; skip its Setup section, because the tools arrive through the `creator-hub` server. When done, leave the camera in the scene's intended retail mode (third person unless the scene forces first person) and `stop_preview` if you launched it only to check.

**If you have no runtime view, say so once and label what you cannot see.** No preview running means no `explorer_*` tools, and a refused **unity-explorer-mcp** connection just means the Explorer is not running (that skill's Setup launches it). Offer to set it up; until a screenshot or the creator confirms a visual result, report it as unverified ("the screen plane should now sit inside the bezel, I have not seen it"), not as done.

**Leave editor-placed entities where the creator puts them.** Scene code that writes the `Transform` of an entity the editor owns, on every load, silently overrides every move the creator then makes in the Hub. Code may **read** an editor entity's `Transform`; if it needs placement of its own, give it its own entity.

**Transforms on nested entities are parent-local.** An entity nested under a group reports `Transform.position` relative to that group: resolve the parent chain before a distance check or placing something beside it.

**Mistakes.** Undo is the user's: tell them what to undo, or `remove_entity` / `set_component` back to the previous value. Repair through the tools, never by editing `main.composite`.

## RULE — confirm a batch landed on disk

**A mutation's success means *dispatched*, not *saved*.** Each one returns after a fixed 300 ms settle, and the separate data layer that writes the file may have stopped. So after every batch of mutations, check the file, not the tool: `assets/scene/main.composite`'s modification time must have advanced.

```bash
stat -f '%m %N' "assets/scene/main.composite"   # macOS; coreutils: stat -c '%Y %n'
```

```powershell
(Get-Item "assets\scene\main.composite").LastWriteTime   # Windows (PowerShell)
```

**When a tool answers *"The scene's data layer stopped…"*** (nothing was read or changed, or the change in flight was not saved): stop writing, wait for the editor to reload the scene, compare the composite on disk with what you sent, and re-apply only what is missing. If it gives up (*"The scene keeps stopping unexpectedly. …"*), or the mtime did not advance and there is no such message: [`reference/recovery.md`](reference/recovery.md).

**Spawn points go through `set_scene_settings` in `scene.json` shape.** Each axis is a number or a `[min, max]` pair, never the component's `$case` shape; `get_scene_settings` returns the same shape. A malformed axis is rejected with an error naming the field (`spawnPoints[0].position.x must be a number or a [min, max] pair of numbers`). `spawnPoints` replaces the whole list, so read first:

```json
{"spawnPoints": [{"name": "spawn", "default": true,
  "position": {"x": 8, "y": 0, "z": [6, 10]},
  "cameraTarget": {"x": 8, "y": 1, "z": 12}}]}
```

Then read `scene.json` back after the next autosave: **done when** every `spawnPoints[].position` holds numbers. A `"position": {}` there: [`reference/recovery.md`](reference/recovery.md) → Spawn points.

## Preview lifecycle

- **`stop_preview` never closes the Explorer**, and no tool does. It kills only the `sdk-commands start` dev server; the Explorer window stays open.
- **`preview_status` reports the dev-server handle, not the Explorer.** It can say "not running" with the Explorer open, and `running: true` after the creator closed it (every `explorer_*` call then fails with `fetch failed`). **Only the OS answers "is the Explorer running":** `pgrep -fl '[M]acOS/Explorer'` (macOS; keep the brackets so the pattern never matches your own shell) or `Get-Process Decentraland` (Windows).
- **Before `launch_preview`, check the OS.** A second launch while an Explorer is open fails after ~45 s ("MCP server never answered") and kills the dev server it started.
  - Prefer reusing a healthy running preview (hot reload + `explorer_reload_scene`).
  - Close the Explorer only when it is stale or its MCP never answered, **ask first when the user owns that window**, **confirm it exited**, then `launch_preview` **once**. Recipe: [`reference/preview.md`](reference/preview.md) → Checking and closing the Explorer.
  - Run the process check as its own call and read its answer before sending `launch_preview`, never in the same parallel batch, and never send `stop_preview` and `launch_preview` together.
- **Windows: the same "never answered" on a first launch, with no other Explorer open:** [`reference/preview.md`](reference/preview.md) → *Windows: the first `launch_preview` never connects*.
- **A `layout` (parcels or base) or `landscapeTerrain` change reaches the Explorer only after `stop_preview` then `launch_preview`:** the realm's parcels, and the landscape kept out of them, are built once at launch. Until then landscape grass and trees grow through floors in added parcels; `explorer_reload_scene` does not fix it.
- **`Tool call interrupted: the session ended…` on `launch_preview` / `preview_status` is the creator stopping the turn**, not a preview failure. Check the OS for the Explorer before concluding anything.
- **That Explorer window is the creator's, not a test rig.** `explorer_move_to`, `explorer_reload_scene`, camera-mode changes and file saves all land in the session they are playing. Check `explorer_get_player_state` and recent `explorer_get_scene_logs` before taking the controls, prefer `explorer_set_camera_pose` over `explorer_move_to` for a look-check, and restore the camera mode you found (full rule: **unity-explorer-mcp** → The iteration loop).

## Where the skills come from

The Hub manages two copies of these skills, `.claude/skills` and `.agents/skills` symlinks for its own assistant and a scene-local install; leave both to it. A hand-placed copy outside these two shadows them and goes stale. Both leave out `create-scene`, `deploy-scene`, `deploy-worlds` and `migrate-sdk6-to-sdk7`: inside the Hub's assistant, point a user who asks to scaffold or publish at the app's own flow. Installing, updating, and getting the four: [`reference/skills-install.md`](reference/skills-install.md).

## Gotchas

- **URL and token rotate on every Creator Hub launch, and turning outside access off revokes the token.** A config that worked yesterday gives `ECONNREFUSED` or `401` today; retrying does not help. Re-read the Hub's files and re-register or reconnect (`/mcp`) instead of asking the creator to copy anything ([`reference/connect.md`](reference/connect.md)).
- **One open project at a time, and the tools follow it.** `No scene is open.` means the creator is on the scene list or closed the scene (closing also removes its `.mcp.json`).
- **The embedded assistant's *Undo AI changes* is refused once an outside agent edited the scene during that turn** (*"Couldn't undo: another AI app changed the scene after this…"*). Running beside the embedded assistant, tell the creator their undo for your changes is the editor's Ctrl+Z.
- **Read tools trail the engine by one autosave** (about 100 ms). The 300 ms settle after each mutation covers it, so it only matters while the user is dragging things as you read.
- **One Ctrl+Z = one of your operations, not one component write.** A whole `create_entities` call is one entry; placing a Smart Item can take two (its files, then the spawn). Describe your changes to the user in the units they will undo them in.
- **`Scene RPC "<tool>" timed out (no renderer response)` (5 s) and `Scene op "<op>" timed out (no editor response)` (15 s) are timeouts, not failures.** The op can still land afterwards, so read back (`entity_detail` or the composite on disk) before retrying. Seen while the scene was running in the Bevy editor: before a batch of mutations, ask the creator to press **Stop** on the viewport toolbar (not the header's **Play**, which is the Explorer preview).
- **Every mutation reloads a running preview**, so a sequence of hundreds of writes holds the Explorer on the loading screen until it ends. A `create_entities` call counts as one reload, whatever its size. Call `preview_status` before any batch longer than a few ops, then `stop_preview` first or tell the owner not to Play until the batch reports done. An Explorer stuck loading with healthy assets: look for an external write stream in the Hub log.
- **Installing packages or updating the SDK reloads the editor by itself (Bevy renderer)**, 2 s after the last change to the content of `package.json` or `package-lock.json`. Let the reload finish before the next mutation. **Publish** also bundles against `node_modules` as it is after an install. The creator never needs to restart the Hub or reopen the scene for a dependency change.
- **`create_entity` and `create_entities` renumber a trailing `_<digits>` in the name.** The editor drops that suffix and assigns its own: none when no entity has the base name yet (case-insensitive, suffixed or not), otherwise `_<highest existing n + 1>` (an unsuffixed name counts as 1).
  - In an empty scene `Crate_1` is stored as `Crate` and a following `Crate_2` as `Crate_2`; `Crate_7` or `Crate_01` requested first is stored as `Crate`. Code that looks up the requested name (`engine.getEntityOrNullByName('Crate_1')`, `EntityNames.Crate_1`) then gets `null` or a missing key.
  - When code finds entities by name, number the series with a suffix the editor keeps (`Crate_s1`, `Crate1`, `Tile_3x4`; a duplicate still gets `_2`), or read the stored name back (the `create_entities` result, `scene_state`, `entity_detail`, or `assets/scene/entity-names.ts`).
  - A name is at most 100 characters, with no `"`, `\` or control characters.
- **`entity_detail(0)` on a large scene is enormous** (79 KB on a 106-parcel scene), big enough to overflow a tool result. Redirect it to a file and `grep` out only the component you need, then write back only the key you changed.
- **The Explorer `--mcp` preview checkbox is a different server.** *Enable MCP Server* (**Play Options**, the dropdown arrow on the editor header's **Play** button, in the flyout of the **Desktop Client** row) launches the Explorer with its own MCP on port 8123 (**unity-explorer-mcp**). It is **only shown when the project is on `@dcl/sdk` 7.25.0 or later**: if the user cannot find it, check the scene's SDK version. Through the Creator Hub MCP use `launch_preview` instead.
- **Scene audio starts muted in the Bevy editor, on every open** (viewport toolbar's speaker toggle, tooltip *Turn scene sound on*): audio, video and footsteps are silent whatever the components say. Unmuting holds while the scene stays open. Babylon plays no scene audio at all. "I can't hear the sound you added" is not evidence the component is wrong: check the renderer and the toggle first.
- **`get_scene_metrics` reports nothing useful under the Bevy renderer**: hardcoded zeros for triangles, bodies, materials and textures and an empty out-of-bounds list (`entities` is real). All-zero content metrics mean "Bevy", not "empty scene". For a trustworthy budget under either renderer, `launch_preview` and use `explorer_get_scene_content_stats`.
- **Thumbnails: save a custom cover under its own name**, never as `assets/Images/autogenerated-thumbnail.png`, which the Hub overwrites with a viewport capture right before a publish. Point the scene at it with `set_component(0, "inspector::SceneMetadata-vN", {thumbnail: "assets/Images/cover.png"})`, with the exact versioned name `entity_detail(0)` shows: the wrong version adds a component nobody reads. More, and the image spec: [`reference/scene-metadata.md`](reference/scene-metadata.md).
- **`creator`, `logsPermissions` and `authoritativeMultiplayer` live only on the same root component.** Write them the same way as the thumbnail; `logsPermissions` replaces the whole list, and the multiplayer flag installs no SDK: [`reference/scene-metadata.md`](reference/scene-metadata.md).
- **The image path's casing must match the folder on disk** (`ls assets` first). The Catalyst matches `display.navmapThumbnail` case-sensitively while macOS and Windows resolve either casing, so `assets/images/…` against an `assets/Images/` folder only fails at deploy. The Hub writes to `assets/Images/` but keeps an existing folder that differs only in case; keep a single folder per case-insensitive name.
- **No `node` / `npx` on PATH is not a dead end.** The Creator Hub (macOS 13+, Windows, Linux x64) ships a complete Node (v22, with `npm` and `npx`). Call it by absolute path for `npx tsc --noEmit`, `gltf-transform` and the like:
  - macOS: `/Applications/Decentraland Creator Hub.app/Contents/Resources/node-bin/bin/{node,npm,npx}`
  - Windows: `resources\node-bin\node.exe` (plus `npm.cmd` / `npx.cmd`), in the `resources` folder next to the Creator Hub executable
  - Linux (AppImage or `.deb`): `resources/node-bin/bin/` next to the executable
  - Not `<userData>/bin/node`, which is a link to the Hub's Electron executable. Development builds of the Hub carry no bundle.
- **`asset-packs::Placeholder` `src` needs a resolved file path, not the catalog's `{assetPath}/model.glb`**, which gives an invisible or broken gizmo. `place_smart_item` resolves it; by hand, use the on-disk path (`assets/asset-packs/spotlight/spotlight.glb`).
- **Removing the last script asset leaves a stale `~sdk/script-utils` declaration** in `node_modules/@dcl/js-runtime/sdk.d.ts`, and `tsc` then fails on the deleted file: fix per **deploy-scene** → Troubleshooting.
