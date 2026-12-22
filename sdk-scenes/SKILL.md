---
name: sdk-scenes
description: "Build, extend or deploy a Decentraland SDK7 scene. Load it first for any scene task: when to confirm with the user (parcel changes, asset downloads, the Multiplayer Server, a scene open in the Creator Hub, Blender MCP fallback, SDK bug reports), the composite-first rule, and the index of which topic skill to load."
---

# Decentraland SDK7 Scene Development

> **Runtime constraint:** Decentraland runs in a QuickJS sandbox. No Node.js APIs (`fs`, `http`, `path`, `process`). Use `executeTask()` + `fetch()` for async work.

## Agent Behavioral Guidelines

Before taking any significant action, check whether it falls into one of the categories below and **confirm with the user first**.

**How to ask:** Phrase the question in plain, non-technical language that describes _what will happen to the scene_, not the underlying command.

> Good: _"Should I download this tree model into your scene assets?"_
> Bad: _"Run `curl https://… -o assets/Models/tree.glb`?"_

### 1. Changing parcel count or layout

Any modification to `scene.parcels` in scene.json changes the scene's coordinate space. Entities near the current boundary may end up outside (invisible) or inside the wrong parcel. The user may also have a deployment slot in mind and parcel count needs to match it. Describe the change and its effect before acting:

> "To fit the scene you described, I'd need to expand from 1 parcel (16×16 m) to a 2×1 layout (32×16 m). This changes the coordinate bounds for every entity. Should I go ahead?"

The rule is to **ask**, not to avoid the change. When the design needs more space than the parcels give, put the question to the user. Don't add parcels silently, and don't shrink the design to fit so you can skip the question: owners expect to be asked.

**Size cap: 100×100 parcels.** Every scene's parcels fit inside a 100×100 box: `max x − min x + 1 ≤ 100`, and the same for y. Larger scenes degrade performance beyond the scene itself, so the cap holds for a local preview as well as a deploy. It applies to Genesis City and Worlds alike, and to every path that writes the layout (`scene.json`, `set_scene_settings`). Unlike the question above, the cap is not up to the user.

**Clamp each axis on its own**: 120×10 → 100×10, 300×300 → 100×100. Keep `scene.base` and the parcels that extend from it toward the northeast (x and y from base to base + 99); in Genesis City, keep only parcels on LAND the creator can deploy to.

- **A request over the cap:** write the clamped layout and warn the creator in the same reply, naming the size you wrote:
  > "Decentraland scenes can be at most 100×100 parcels (1.6 × 1.6 km), so I've made yours 100×10 instead of 120×10. If you need more space, split it into several scenes."
- **An existing `scene.json` over the cap:** tell the creator and propose the clamped layout (it moves the bounds, so confirm as above). Start a preview or deploy only once the layout fits.

### 2. Fetching assets from external sources

Downloading any file not already in the project — 3D models (.glb), images, audio, video. The user may have their own assets in mind, may not want new files added, or may be targeting a specific visual style. Confirm before downloading:

> "I'd like to download a [description] model from [source] and add it to your scene. Should I go ahead?"

Before proposing a download, check the free catalogs and suggest specific assets from them: models and asset packs (**add-3d-models**), sounds (**audio-video**), emotes (**avatar-animations**, read its catalog header for the `triggerEmote` vs `triggerSceneEmote` split). Grep the model and asset-pack catalogs by keyword; never read them whole (the model catalog is ~5,800 lines). Writing a model yourself (a script that emits a `.glb`) does not skip this step: grep the catalogs first and offer what you find.

For a font, also check that its licence allows redistributing it with the scene (**fonts**).

For streaming references (`AudioStream`, `VideoPlayer`): these don't download files but do add an external URL dependency. Confirm if the URL wasn't provided by the user:

> "I'd set up a video stream from [source]. Is that the one you want to use?"

### 3. Adding a Multiplayer Server

Introduces `isServer()`, `registerMessages()`, `Storage`, `EnvVar`, or switches to `@dcl/sdk@auth-server`. This feature requires switching to an alternative SDK branch (`@dcl/sdk@auth-server`). Many users who want "multiplayer" only need the simpler `multiplayer-sync` skill (no server). Confirm before implementing:

> "To handle multiplayer this way I'd need to add the Multiplayer Server — that requires switching to the `@dcl/sdk@auth-server` SDK branch instead of the standard one. Is that what you're after, or would simpler peer-to-peer sync work for your use case?"

### 4. Falling back from the Blender MCP to headless Blender

If `mcp__blender__*` tools exist in the session but aren't connected (Blender isn't running, add-on disabled), **never silently switch to headless Blender CLI** — ask first:

> "The Blender MCP is set up but Blender isn't running. Want to open Blender so I can work in it live — you'd see the model as it's built and could edit alongside me — or should I do this headless instead?"

The MCP is what makes model work collaborative; a silent fallback removes that choice. If the MCP isn't installed at all, don't ask the user to install it — go headless and just mention the MCP as an option in your report. Full rule in **add-3d-models**.

### 5. Building static geometry in code because the scene is open in the Creator Hub

When walls, floors, furniture or props need to go into the scene, the Creator Hub MCP is not in the session (no `mcp__creator-hub__*` tools), and the scene **is or may be open in the Creator Hub**, **stop and let the user choose** — never fall back to `engine.addEntity()` in `src/` on your own. Signs the scene is open or Hub-managed:

- `ps -ef | grep '[-]-data-layer'` (the bracket keeps grep from matching itself; Windows PowerShell: `Get-CimInstance Win32_Process | Where-Object CommandLine -match 'data-laye[r]'`) lists `sdk-commands start … --data-layer` with the scene folder in its path — the strong signal. Not `pgrep -fl`: on Linux `-l` prints only the process name, so a grep on the arguments never matches. A `tsc … --watch` on the scene folder is a hint only (a plain preview runs one too).
- A `.mcp.json` holding only a `creator-hub` entry on `http://127.0.0.1:…` — the Hub wrote it for this scene with outside access on. A crashed Hub leaves it behind, so it means *open right now* only when its URL and token match a `<userData>/mcp-server.json` whose `pid` is alive (**creator-hub-mcp** → `reference/connect.md`).
- `.editor/project.json` exists, or `assets/scene/main.composite` contains `inspector::*` components — the Hub has opened the scene at least once.

**Before asking, try to connect yourself:** **creator-hub-mcp** → `reference/connect.md` → Connect. A live `<userData>/mcp-server.json` (its `pid` alive) means the server is up and only your session lacks it: register from it, or from the scene's `.mcp.json` when that file's URL and token match (never print the token) and ask the user only for what your client cannot do itself, usually one `/mcp` reconnect or a new session. Neither file: create `<userData>/mcp-server.request` and ask the creator to click **Allow** in the Creator Hub. Do the editor work through the tools once they bind; until they do, the rule below still holds. Ask the three-option question when the creator declines access or the connection still fails.

Ask:

> "Your scene is open in the Creator Hub, so I can't safely add the room to the scene file — the editor would overwrite my changes. Three ways forward: (1) close the scene in the Creator Hub and I'll add everything to the scene file; (2) let me connect to the Creator Hub (click **Allow** when it asks, or turn on Settings > AI > *Allow other AI apps to edit your scenes*), so I place everything live in the editor; or (3) I build the room in code — it shows in the preview but not in the editor, so you can't select or move any of it there. Which do you prefer?"

Option 3 is legitimate only as the user's explicit choice. Building static entities in `src/` without that decision is never acceptable — not as a greybox, a prototype or a "temporary" stand-in, and not because the session is non-interactive or autonomous (put the question in your final message). Do all the work that does not depend on the answer first (scripts, behaviour, asset files), then stop with the question. Reporting code-built geometry in a summary after the fact is not asking. This is the canonical statement; **composites** and **creator-hub-mcp** point here.

### 6. Reporting an SDK bug before working around it

Before working around an SDK, Explorer or Creator Hub defect, or a capability the scene needs that seems missing, run **report-sdk-issue**: its step 1 holds the platform-vs-scene diagnosis order, and it handles consent and deduplication. Failing to recall an API is not evidence it is missing (`GltfNodeModifiers` in **advanced-rendering** changes GLB materials at runtime; number-key actions are `IA_ACTION_3`–`IA_ACTION_6` in **advanced-input** — read the enum, never infer members).

### 7. Working without a runtime view

"Test it", "run it" or "let me see it" on a scene means the Desktop Explorer, driven through **unity-explorer-mcp**. A harness browser pane, `preview_start` or `.claude/launch.json` cannot drive it, and `sdk-commands start --web` (Bevy Web) is only a second-client compatibility check.

If the `explorer` MCP server is not connected (ConnectionRefused, or no `explorer_*` / `mcp__explorer__*` tools), say so once and offer to set it up per **unity-explorer-mcp** — a refused connection only means the Explorer is not running. Until then, label every visual claim as unverified ("should now fit the bezel — not seen") and never report a visual fix as done on the strength of the code alone.

When the Explorer MCP is **connected**, verify every change in-world before you report it done. Don't wait for the user to ask. "Unverified in-world" is not a finished state when you could have verified it. If the MCP was set up before but the Explorer isn't running, offer to launch it, going through **unity-explorer-mcp**'s gates. Don't launch it unasked.

### 8. A feature that needs a newer SDK

Version floors in these skills (`fontSrc` 7.31.0+, `screenInset` 7.26.0+, …) name the stable `@dcl/sdk` release. A Multiplayer Server scene runs a prerelease from the `@dcl/sdk@auth-server` tag whose version string trails `latest` (a `7.32.1-<build>` today), so a numeric compare says "too old" for a build that already has the field. Before writing a floored feature, read the installed version from `node_modules/@dcl/sdk/package.json`; on an `auth-server` build decide from the installed typings instead (`grep -rl <field> node_modules/@dcl/react-ecs/dist node_modules/@dcl/ecs/dist`: no file listed means it does not exist). If the scene is too old, upgrade: a stable scene to `latest`, pinned exactly (`npm install --save-exact @dcl/sdk@latest @dcl/js-runtime@latest`, then commit `package-lock.json`: *Pin the SDK* below), a Multiplayer Server scene to the newest `auth-server` build and never to `latest`, which has no server APIs (**authoritative-server** → Setup). The upgrade is the step to confirm with the user (it changes every dependency, and on a server scene the tag); the version check itself needs no confirmation. If the user does not want to upgrade, use the fallback the topic skill names. Never patch the SDK's generated types or serializers in `node_modules`; it breaks on the next install.

**Pin the SDK.** In a new scene do this right after scaffolding; in an existing one whose `package.json` still says `latest`, propose it. Both templates (the CLI's and the Creator Hub's) declare `"@dcl/sdk": "latest"` and `"@dcl/js-runtime": "latest"`, and their `.gitignore` lists `package-lock.json`. Replace each `latest` with the exact installed version (`node_modules/@dcl/sdk/package.json`, `node_modules/@dcl/js-runtime/package.json`), rewrite the template's `upgrade-sdk` script to move both packages together (`npm install --save-dev --save-exact @dcl/sdk@latest @dcl/js-runtime@latest`; the template's version upgrades `@dcl/sdk` alone, which with exact pins leaves `@dcl/js-runtime` behind, and the two are released with the same version), delete the `package-lock.json` line from `.gitignore` and commit the lockfile, so every later install and every deploy builds what you tested. The Creator Hub's own SDK update installs with `--save-exact`, so it rewrites the pin to the new exact version rather than fighting it; accept an update as a deliberate step and re-test. A CI build installs with `npm ci` (it fails without a committed lockfile, which is the point) and runs the scene's Node tests (**scene-runtime** → `references/testing.md`) before `npm run build`; a CI that runs `npm install` on an ignored lockfile builds whatever was published that day. Prerelease and Multiplayer Server builds: *Prerelease pins* below and **authoritative-server** → Setup.

**Package manager.** The Creator Hub installs and runs scenes with its own bundled npm and expects a flat `node_modules` with `@dcl/sdk-commands` at the top level; otherwise it cannot open the scene (`Could not find package.json for module "@dcl/sdk-commands"`). npm is the default for scenes. If the user wants pnpm, set `nodeLinker: hoisted` as a top-level key in `pnpm-workspace.yaml` before installing. Switching between npm and pnpm starts from a deleted `node_modules`: a mixed tree shows up as `TS2345` from two `@dcl/ecs` copies and `TS2307 Cannot find module '../ecs'`. Signs that pnpm ran in an npm scene: `pnpm-lock.yaml` or `pnpm-workspace.yaml` (with `allowBuilds: … set this to true or false` placeholders) next to `package-lock.json`, or `.ignored_*` folders under `node_modules/@dcl`. Delete `node_modules`, reinstall with the Creator Hub's npm, and ask before deleting or committing the pnpm files. Keep `@dcl/js-runtime` at exactly the `@dcl/sdk` version (`@dcl/sdk` pins it exactly; a pin to a version not on the registry makes every `pnpm add` fail with `ERR_PNPM_NO_MATCHING_VERSION`).

**Prerelease pins.** On a prerelease (`@next`, `auth-server` or a `…commit-xxxx` build), pin `@dcl/sdk` and `@dcl/js-runtime` to the same exact version, or for `auth-server` to the tag (**authoritative-server** → Setup), never to a caret range: a caret range keeps whatever newer build is already installed. If the scene uses `@dcl/asset-packs` (Admin Tools or any Smart Item script), add `"overrides": { "@dcl/asset-packs": { "@dcl/ecs": "<exact sdk version>" } }` with the literal version (a `$@dcl/sdk` reference failed): otherwise its `^7.x` peer range skips the prerelease, npm nests a second `@dcl/ecs`, and the build fails with `TS2322 … IEngine is not assignable`. The literal doesn't follow the `auth-server` tag: when you move the scene to a newer build, update it to the new version. Admin Tools on an `auth-server` build may also need the `"."` pin in the same key (**script-components** → `references/smart-items.md` → Admin Tools): `{ "@dcl/asset-packs": { ".": "<version>", "@dcl/ecs": "<exact sdk version>" } }`. Check with `npm ls @dcl/ecs`: every entry should be `deduped`.

### General principle

These aren't things the agent should refuse to do — they're things it should communicate about before doing them. If the user confirms, proceed confidently. The goal is transparency, not gatekeeping.

---

## CRITICAL RULE — Composite-first scene authoring

All static entities (models, primitive walls and floors, lights, spawn points) MUST be defined in `assets/scene/main.composite`, NOT created in TypeScript via `engine.addEntity()`. In a scene open in the Creator Hub the way to put them there is the MCP (**creator-hub-mcp**); a room built in `src/` renders in the preview but is invisible and unselectable in the editor's viewport and entity tree. Scene open and no MCP: Agent Behavioral Guidelines, item 5.

| `main.composite` | TypeScript (`src/`) |
|---|---|
| Every entity present at scene load: models, lights, primitives, text, audio | Dynamic behavior: systems, event handlers, state changes, UI |
| Static and decorative objects, and anything the creator should see and edit in the Creator Hub | Entities spawned or despawned at runtime (projectiles, clones, NPCs that appear on demand), whose count depends on runtime state, or whose identity/structure cannot be known at author time |
| Entities that get behavior later | Fetching those entities by name or tag (`getEntityOrNullByName`, `getEntitiesByTag`) inside `main()` or later, never re-creating them; patterns: **composites** → `composite-reference.md` → Referencing Composite Entities from Code |

Composite entities load faster, are editable in the Creator Hub, and keep the code focused on logic.

**A `MeshRenderer` only draws.** A primitive players must not walk through (a wall, pillar, step or raised floor) also needs a `core::MeshCollider` of the same shape (in code `MeshCollider.setBox(entity)`, the same rule). With no `collisionMask` it is solid and clickable; `2` is solid only, and `1` is clickable but walked through: **composites** → `composite-reference.md` → core::MeshCollider.

Cases the table leaves open, all composite:

- **A whole level baked into one GLB, or a few large pieces:** a composite entity like any model. It costs nothing, the creator can move it in the Hub, and its collider masks show there.
- **A layout from a table, a loop or a generator script:** written into the composite once; a fixed layout is never rebuilt by a loop at runtime. Keep the generator in `tools/` (listed in `.dclignore`).
- **A static prop that code changes later** (hides, shows, animates, toggles): in the composite. The function that changes it gets the entity from a lookup by name in `main()`, through the `EntityNames` enum the Hub regenerates in `assets/scene/entity-names.ts` (**composites** → `composite-reference.md` → Referencing Composite Entities from Code), not by creating it.
- **Hills, a valley, an island, a pond:** the Creator Hub's terrain tool sculpts them and saves them in the composite as entities; no code recreates them (**add-3d-models** → `references/terrain-tool.md`).
- **A greybox sketched in code:** fine while iterating on a mechanic; move it into the composite by a route below before the scene grows around it.

### How static content gets into the composite

1. **The Creator Hub MCP, even for hundreds of entities**: `create_entities` (up to 200 per call, components included), `place_smart_item` for catalog items. The creator sees each batch land in the editor (**creator-hub-mcp** → Workflow).
2. **Only when the MCP is out** (no Creator Hub in play, or connecting failed or was declined: **creator-hub-mcp** → decision ladder): a layout list merged into `main.composite` by **composites** → *Generating a layout*, with the scene closed in the Creator Hub.

## CRITICAL RULE — Editing an existing composite

**If the Creator Hub MCP is available, use it — never hand-edit the file**, and that includes `scene.json` (`set_scene_settings`, except `thumbnail`: write it with `set_component` on entity `0`, see **creator-hub-mcp**). Tools, connection and the decision ladder: **creator-hub-mcp**. A file edit made while the scene is open in the Creator Hub is lost silently: the inspector rewrites `main.composite` wholesale from memory on its next autosave and never re-reads the file (mechanism: **composites** → `composite-reference.md` → Editing an existing composite (edit mode)).

Only when the MCP is not available (no Creator Hub in play, or the user declines to connect it) fall back to editing `assets/scene/main.composite` directly, and then:

- **The scene must NOT be open in the Creator Hub while you edit the file.** Ask the user to close the scene first, then reopen it when you are done; until then, item 5 applies.
- Scan the file for `inspector::Nodes`. If present, the user has opened the scene in the Creator Hub at least once and the file is in **edit mode**: every new entity you add MUST be registered in `inspector::Nodes`, or it will render in-world but be **invisible and un-selectable in the Creator Hub entity tree**. Procedure: **composites** → `composite-reference.md` → Editing an existing composite (edit mode).

## Code layout

Keep `index.ts` to `main()` wiring and split the rest by feature or system, one system per file as a default (`src/systems/round.ts`, `src/systems/hazards.ts`, `src/net/shared.ts`), with a soft cap of about 500–800 lines per file. Write formatted code (the template's `prettier` settings), never minified one-liners: a file of thousands of lines is as hard for the next AI edit as for a person, and edits in it collide. UI files follow **build-ui** → *Setup (editable)*: the template's `src/ui.tsx` stub goes once `src/ui/` exists. The UI is where the cap breaks first: in seven of 25 Creator Fund scenes (review, 2026-12) one `ui.tsx` grew to 2,000–6,900 lines, mixing rendering, input, music and fetches. Give each screen or HUD layer its own file under `src/ui/` from the first panel, and keep input handling and network calls in the feature modules the layer reads from.

---

## Individual Skills

Load the topic skill that matches the request; for requests spanning several topics, load each.

Every skill named below ships in the same `decentraland/sdk-skills` package. If one you need is not in your skills list, check the scene's `.claude/skills` / `.agents/skills` and the user-level `~/.claude/skills` / `~/.agents/skills` (symlinks — use `grep -R`) before installing; install with `npx skills add decentraland/sdk-skills --skill <name>` (or `--all`; `npx skills update` never adds new skills), then tell the user a new session is needed to load it: the skill list and the MCP tool list are fixed at session start.

- `npx skills add … --all` and the Creator Hub's skills update overwrite every released skill's folder, locally patched copies included, so install an unreleased skill from a PR under its own folder name and leave the released folders (`sdk-scenes`, `npcs`, …) unpatched.
- A skill named `decentraland-sdk-skills` in your list is the obsolete single bundle this repository shipped from April to July 2026. Updates never touch it and its facts are stale (a 2026-12 session took `Schemas.Bool` and an old height limit from it): use the topic skills instead, and suggest the user remove it with `npx skills remove decentraland-sdk-skills` (`-g` if it was installed globally).
- The installer skips a skill whose frontmatter it cannot parse and still exits 0, and the Hub reports success on exit 0 (creator-hub `skills.ts`), so when a skill seems missing, compare `skills-lock.json` with the upstream skill list.

### Scene Setup & Configuration

**Skill: `create-scene`** — Scaffolding a new project, and editing `scene.json` (parcels, spawn points, permissions, tags, feature toggles). Field reference: `{baseDir}/../create-scene/references/scene-json.md`.

### Composite File Format

**Skill: `composites`** — The `.composite` JSON format for static scene entities; hand-editing `main.composite` when the Creator Hub MCP is not available (check item 5 and the CRITICAL RULES above first).

### 3D Models

**Skill: `add-3d-models`** — Loading `.glb`/`.gltf` with `GltfContainer`, positioning, colliders, and browsing the free asset catalogs (8,800+ OpenDCL models plus the Creator Hub asset packs). Also authoring and editing custom models by driving Blender (headless CLI or Blender MCP), and the Creator Hub's terrain tool.

### Animations & Tweens

**Skill: `animations-tweens`** — GLTF animation clips with `Animator`, programmatic `Tween` and `TweenSequence`, easing functions.

### Materials & Rendering

**Skill: `advanced-rendering`** — PBR and emissive materials, `GltfNodeModifiers`, `TextShape`, `Billboard`, `VisibilityComponent`, texture modes and UVs.

### Lighting & Environment

**Skill: `lighting-environment`** — `LightSource` point/spot lights, shadows, `SkyboxTime` (day/night cycle), `Skybox`, `Sun` and `EnvironmentFog` (custom sky image, sky/sun/fog colors, a dimmed, fixed or hidden sun, complete darkness); glow that also lights its surroundings.

### Particle Systems

**Skill: `particle-system`** — `ParticleSystem` effects: fire, smoke, sparks, snow, rain, magic, fireworks; emitter shapes, bursts, sprite sheets.

### Click & Proximity Interactivity

**Skill: `add-interactivity`** — `pointerEventsSystem`, trigger areas, raycasting. For polling-based input see `advanced-input`.

### Advanced Input & Movement Control

**Skill: `advanced-input`** — `inputSystem` polling, WASD-controlled entities, `InputModifier`, `PointerLock`, `PrimaryPointerInfo`, `TouchScreenControls` (mobile on-screen joystick/crosshair/buttons), platform detection, player language / localization.

### Player & Avatar

**Skill: `player-avatar`** — Player position/profile, emotes, wearables, dressing the player in scene wearables or changing their skin, hair or eye color or body shape while in the scene (`AvatarShape` on a player entity), `AvatarAttach`, `AvatarNametag`, `AvatarModifierArea`.

### Avatar Animations (Custom Emotes)

**Skill: `avatar-animations`** — Authoring custom avatar animations in Blender on the official Decentraland rig: rig controls, posing rules, export to `*_emote.glb`, GLB verification, and upper-body (masked) clips.

### NPCs

**Skill: `npcs`** — NPC representation and dialogue: `AvatarShape`, GLB/primitive bodies and NPC Toolkit; choose simple behavior or HTN planning.

**Skill: `htn-npcs`** — HTN task decomposition and `.domain` behaviour design, host integration, debugging and tests for the Decentraland HTN module.

**Skill: `npc-navigation`** — Ground NPC pathfinding, navmesh baking and updates, traversal, movement recovery, and navigation testing in the target Explorer or server.

### Player Physics

**Skill: `player-physics`** — Impulse forces, knockback, repulsion fields.

### Camera

**Skill: `camera-control`** — Camera state, `CameraModeArea`, `VirtualCamera` for cinematic shots.

### Fonts

**Skill: `fonts`** — Built-in faces (`font`) and custom fonts (`fontSrc`: a `.ttf` or a Google Fonts family name) for 3D and UI text, including why a custom font isn't showing.

### Screen-Space UI

**Skill: `build-ui`** — 2D screen-space UI (HUDs, menus, dialogs, inputs, sliders) with React-ECS, editable in the Creator Hub UI Designer by default; adapting coded UI for the editor.

### Player Feedback & Playtesting

**Skill: `scene-feedback`** — Scene Feedback playtest surveys: plan questions and timing, organize test rounds and find testers, integrate or debug the module, analyze exported CSV responses.

### Audio & Video

**Skill: `audio-video`** — `AudioSource`, `AudioStream`, `VideoPlayer`, live streams and DCL Cast (`@dcl/sdk/cast`), media permissions.

### Audio Analysis (Reactive Visualizers)

**Skill: `audio-analysis`** — `AudioAnalysis` amplitude and 8-band frequency data to drive scale, color, lights and particles from music. Desktop: all three media sources; mobile: `AudioSource` only.

### Blockchain & NFTs

**Skill: `nft-blockchain`** — `NftShape`, wallet checks, token gating, signed requests, smart contracts.

### Multiplayer (CRDT, no server)

**Skill: `multiplayer-sync`** — `syncEntity` for peer-to-peer sync, `MessageBus`, parent-child sync, testing with two local players.

### Multiplayer Server

**Skill: `authoritative-server`** — Headless server, `isServer()`, `registerMessages()`, `Storage`, `EnvVar`. Also investigate deployed multiplayer scenes automatically using persisted log search, bounded live tail, executions and CPU/memory metrics (`scene-insights`). Read-only diagnostics reuse an existing session; they do not require adding a server. First check the installed `node_modules/.bin/sdk-commands scene-insights --help`, including stderr; if unavailable, explain the required SDK update. Do not upgrade automatically. Older installations may need updating, and granting log access requires redeploying. Authoring requires `@dcl/sdk@auth-server`.

### Script Components (Creator Hub)

**Skill: `script-components`** — Writing `.ts` script files for the Creator Hub Script component, constructor parameters, `@action` JSDoc tags (never decorator syntax).

### Creator Hub MCP (live scene editing)

**Skill: `creator-hub-mcp`** — Editing the scene open in the Creator Hub through its MCP server (preferred over editing `main.composite`), placing catalog items and custom models, and connecting an external agent to it.

### Testing in the Explorer (MCP)

**Skill: `unity-explorer-mcp`** — Launch and drive an Explorer over MCP to see, walk, click, screenshot and debug the scene in-world. Also when the `explorer` MCP server reports ConnectionRefused or was never set up: the Explorer just isn't running yet. Load it (and **creator-hub-mcp** when the Hub runs the preview) before `launch_preview`/`stop_preview` and before an edit that touches several `src/` files while a preview runs: saves seconds apart can load a torn bundle (*one write per change*).

### Async, HTTP, WebSocket, Timers

**Skill: `scene-runtime`** — `executeTask`, `fetch`, `signedFetch`, WebSocket, timers, realm/scene info, restricted actions.

### Scene Optimization

**Skill: `optimize-scene`** — Scene limits (including mobile), draw calls, reusing vs merging, object pooling, LOD, texture optimization, asset preloading, system throttling.

### Game Design

- **Skill: `dcl-gdd`** — Design a game or experience with the creator: brainstorm, core loop, audience, readability, social play, retention, mobile, scope; audit an idea; write or revise a GDD.
- **When a build request describes a game** (a goal, an opponent, a win or lose condition), start a short `design/gdd.md` with **dcl-gdd** alongside the first build, unasked: the owner's own words, your own choices marked `[agent-decided]`. Update it on every change of direction. It is a brief record and does not delay the build. Exception: a standalone **dcl-prototype** test needs no GDD, and that rule wins.
- **Skill: `dcl-prototype`** — Small playable prototypes and greyboxes that answer a design question; owner self-tests, registered experiments and their verdicts.
- What a scene in a shared world can and cannot do, and what the Explorer already provides (login, chat, name tags, emotes, loading screen): `{baseDir}/../create-scene/references/platform-provided.md`. Rules and instruction text: **build-ui** → *Rules: show, don't tell*. Organizing playtest rounds: **scene-feedback**.

### Deployment

- **Skill: `deploy-scene`** — Genesis City (LAND) deployment with `npx @dcl/sdk-commands deploy`: pre-deploy checklist, thumbnail spec, `.dclignore`, post-publish conversion, troubleshooting.
- **Skill: `deploy-worlds`** — Personal Worlds, `worldConfiguration`, ENS/DCL NAME requirements.
- **Before any publish (CLI or Creator Hub), or when asked to get a scene ready:** the cleanup pass, `{baseDir}/../deploy-scene/references/cleanup-pass.md`.

### Promotion & Marketing Kit

**Skill: `promote-scene`** — Audience-first marketing kit for a finished or upcoming scene: names who the game is for and which communities they are in (sources and assumptions shown on the page), then post copy for X, Instagram, named subreddits and YouTube Shorts, each venue in its own language; logo/wordmark/icon, in-game stills taken in the Explorer, key art, quote cards, a footage shot list, a first-20-players plan with a stop rule, and an offline HTML kit page to copy/download everything. Brings an existing kit up to date after a deploy, rename or redesign. On request: an event's listing and its four posts, or a Remotion-cut video for one footage post or Short (from the creator's recordings, gameplay it records in the Explorer, Blender clips or stills). Not for deploying or for the scene thumbnail alone.

### Wearables & Smart Wearables

**Skill: `smart-wearables`** — Wearables that run SDK7 code while equipped: `wearable.json` schema, 3 MB limit, what other players see, multiplayer limits, Builder upload errors.

**Skill: `wearables`** — Making wearable 3D files: base meshes, category limits, skinning, texturing, glTF export, thumbnail, Builder upload.

### Reporting SDK Issues

**Skill: `report-sdk-issue`** — Report SDK, Explorer or Creator Hub bugs and limitations to the Decentraland team before working around them.

### Scene Retrospectives

**Skill: `scene-retro`** — Retro or post-mortem of a scene's build sessions: turns mistakes and owner corrections into evidence-backed skill fixes, saved as a report.

### SDK6 → SDK7 Migration

**Skill: `migrate-sdk6-to-sdk7`** — Port legacy SDK6 (`decentraland-ecs`) scenes to SDK7.

---

## Terminology — deprecated tool names

Older names still circulate in tutorials, forum posts, and model-generated answers. Do not offer these to users, and translate them when a user says one:

| Deprecated name | What it was | Say / use instead |
|---|---|---|
| **Web Editor** | browser-based scene editor | the **Creator Hub** |
| **Decentraland Editor** | a Visual Studio Code extension | the **Creator Hub** |
| **SDK6** | the previous SDK; its code does not run on current Decentraland | **SDK7** (to port an old scene, see the `migrate-sdk6-to-sdk7` skill) |
| **`dclcontext` folder** | downloaded AI context files inside scene projects | **SDK Skills** (these skills) |

Current names: Creator Hub, Scene Editor, SDK7, SDK Skills.

## Shared References

- **Components:** `{baseDir}/references/components-reference.md` — key fields, types and defaults of common SDK7 components. A component's complete field list lives in its topic skill or the SDK typings.
- **Mobile parity:** `{baseDir}/references/mobile-parity.md` — what the mobile app does not support or does differently (Animator blending, Draco, AvatarNametag, custom fonts, UI tint and safe area, VirtualCamera FOV, colliders, movement). Read it before designing anything a mobile player depends on.
- **Example scenes:** `{baseDir}/references/example-scenes.md` — the docs' machine-readable catalog of 45 worked examples (20 published community games plus Decentraland references), with commit-pinned code highlights and licence status. Read it before designing a mechanic from scratch or when the user asks for an example or template.
- **Entity validation** (component combinations that require or exclude each other, for composite and TypeScript entities): **create-scene**.
- **Asset catalogs:** see Agent Behavioral Guidelines, item 2.
