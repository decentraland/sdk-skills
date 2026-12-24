---
name: sdk-scenes
description: "Build, extend or deploy a Decentraland SDK7 scene. Load it first for any scene task: when to confirm with the user (parcel changes, asset downloads, the Multiplayer Server, a scene open in the Creator Hub, Blender MCP fallback, SDK bug reports), the composite-first rule, and the index of which topic skill to load."
---

# Decentraland SDK7 Scene Development

> **Runtime constraint:** scenes run in a sandboxed JS runtime. No Node.js APIs (`fs`, `http`, `path`, `process`). Use `executeTask()` + `fetch()` for async work.

## Agent Behavioral Guidelines

Before taking any significant action, check whether it falls into one of the categories below and **confirm with the user first**. Once they confirm, proceed confidently.

**How to ask:** Phrase the question in plain, non-technical language that describes _what will happen to the scene_, not the underlying command.

> Good: _"Should I download this tree model into your scene assets?"_
> Bad: _"Run `curl https://… -o assets/Models/tree.glb`?"_

### 1. Changing parcel count or layout

Any modification to `scene.parcels` in scene.json changes the scene's coordinate space. Entities near the current boundary may end up outside (invisible) or inside the wrong parcel. The user may also have a deployment slot in mind and parcel count needs to match it. Describe the change and its effect before acting:

> "To fit the scene you described, I'd need to expand from 1 parcel (16×16 m) to a 2×1 layout (32×16 m). This changes the coordinate bounds for every entity. Should I go ahead?"

When the design needs more space than the parcels give, ask: don't add parcels silently, and don't shrink the design to skip the question.

**Size cap: 100×100 parcels.** Every scene's parcels fit inside a 100×100 box: `max x − min x + 1 ≤ 100`, and the same for y. It holds in Genesis City and Worlds, in a local preview as well as a deploy, for every path that writes the layout (`scene.json`, `set_scene_settings`), and the user cannot waive it: larger scenes degrade performance beyond the scene itself.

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

Anything that uses `isServer()`, `registerMessages()`, `Storage` or `EnvVar` needs the `@dcl/sdk@auth-server` branch. Many users who want "multiplayer" only need **multiplayer-sync** (no server). Confirm before implementing:

> "To handle multiplayer this way I'd need to add the Multiplayer Server — that requires switching to the `@dcl/sdk@auth-server` SDK branch instead of the standard one. Is that what you're after, or would simpler peer-to-peer sync work for your use case?"

### 4. Falling back from the Blender MCP to headless Blender

If `mcp__blender__*` tools exist in the session but aren't connected (Blender isn't running, add-on disabled), **never silently switch to headless Blender CLI** — ask first:

> "The Blender MCP is set up but Blender isn't running. Want to open Blender so I can work in it live — you'd see the model as it's built and could edit alongside me — or should I do this headless instead?"

If the MCP isn't installed at all, don't ask the user to install it — go headless and just mention the MCP as an option in your report. Full rule in **add-3d-models**.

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

Version floors in these skills (`fontSrc` 7.31.0+, …) name the stable `@dcl/sdk` release. Before writing a floored feature, read the installed version from `node_modules/@dcl/sdk/package.json`. If it is too old, confirm the upgrade with the user (it changes every dependency), or use the fallback the topic skill names. Never patch the SDK in `node_modules`: the next install undoes it.

- **Multiplayer Server scene:** its `auth-server` build's version string trails `latest`, so decide from the installed typings instead (`grep -rl <field> node_modules/@dcl/react-ecs/dist node_modules/@dcl/ecs/dist`: no file listed means the field does not exist). Upgrade it to the newest `auth-server` build, never to `latest`, which has no server APIs (**authoritative-server** → Setup).
- **Pin the SDK** to an exact version right after scaffolding, and propose it in a scene whose `package.json` says `latest`. Read `{baseDir}/references/sdk-versions.md` before pinning, upgrading, setting up CI, using a prerelease, or when an install or the Creator Hub fails on mixed packages. npm is the default package manager for scenes.

---

## CRITICAL RULE — Composite-first scene authoring

All static entities (models, primitive walls and floors, lights, spawn points) MUST be defined in `assets/scene/main.composite`, NOT created in TypeScript via `engine.addEntity()`. In a scene open in the Creator Hub the way to put them there is the MCP (**creator-hub-mcp**); a room built in `src/` renders in the preview but is invisible and unselectable in the editor's viewport and entity tree. Scene open and no MCP: Agent Behavioral Guidelines, item 5.

| `main.composite` | TypeScript (`src/`) |
|---|---|
| Every entity present at scene load: models, lights, primitives, text, audio | Dynamic behavior: systems, event handlers, state changes, UI |
| Static and decorative objects, and anything the creator should see and edit in the Creator Hub | Entities spawned or despawned at runtime (projectiles, clones, NPCs that appear on demand), whose count depends on runtime state, or whose identity/structure cannot be known at author time |
| Entities that get behavior later | Fetching those entities by name or tag (`getEntityOrNullByName`, `getEntitiesByTag`) inside `main()` or later, never re-creating them; patterns: **composites** → `composite-reference.md` → Referencing Composite Entities from Code |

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

Keep `index.ts` to `main()` wiring and split the rest by feature or system, one system per file as a default (`src/systems/round.ts`, `src/systems/hazards.ts`, `src/net/shared.ts`), with a soft cap of about 500–800 lines per file. Write formatted code (the template's `prettier` settings). The UI is where the cap breaks first: give each screen or HUD layer its own file under `src/ui/` from the first panel, and keep input handling and network calls in the feature modules the layer reads from. UI files follow **build-ui** → *Setup (editable)*: the template's `src/ui.tsx` stub goes once `src/ui/` exists.

---

## Individual Skills

Load the topic skill whose description matches the request; for requests spanning several topics, load each. The whole package:

- **Scene and assets:** `create-scene`, `composites`, `creator-hub-mcp`, `script-components`, `add-3d-models`, `advanced-rendering`, `lighting-environment`, `particle-system`, `animations-tweens`, `fonts`, `audio-video`, `audio-analysis`
- **Players and interaction:** `add-interactivity`, `advanced-input`, `build-ui`, `camera-control`, `player-avatar`, `player-physics`, `avatar-animations`, `npcs`, `npc-navigation`, `htn-npcs`
- **Runtime and network:** `scene-runtime`, `multiplayer-sync`, `authoritative-server`, `nft-blockchain`, `optimize-scene`
- **Design, test and ship:** `dcl-gdd`, `dcl-prototype`, `unity-explorer-mcp`, `scene-feedback`, `scene-testing`, `deploy-scene`, `deploy-worlds`, `promote-scene`, `report-sdk-issue`, `scene-retro`, `migrate-sdk6-to-sdk7`
- **Wearables:** `wearables`, `smart-wearables`

What the descriptions don't say:

- **A build request that describes a game** (a goal, an opponent, a win or lose condition): start a short `design/gdd.md` with **dcl-gdd** alongside the first build, unasked: the owner's own words, your own choices marked `[agent-decided]`. Update it on every change of direction; it never delays the build. A standalone **dcl-prototype** test needs no GDD.
- **Before planning a login, chat, emote menu, loading screen or other platform feature:** what the Explorer already provides and what a scene cannot do is in `{baseDir}/../create-scene/references/platform-provided.md`. Rules and instruction text: **build-ui** → *Rules: show, don't tell*.
- **Before `launch_preview`/`stop_preview`, and before an edit that touches several `src/` files while a preview runs:** load **unity-explorer-mcp** (and **creator-hub-mcp** when the Hub runs the preview). Saves seconds apart can load a torn bundle (*one write per change*).
- **Testing beyond a single change:** at the stages **scene-testing** lists (first flows done, after a publish, phones as a target, before launch), suggest its methods unasked. Rounds with human players are **scene-feedback**.
- **Diagnosing a deployed Multiplayer Server** (logs, restarts, CPU, memory) is read-only and needs no server added to the scene: **authoritative-server** → `references/scene-insights.md`.
- **Before any publish (CLI or Creator Hub), or when asked to get a scene ready:** the cleanup pass, `{baseDir}/../deploy-scene/references/cleanup-pass.md`.

**A skill you need is missing in your session?** (The Creator Hub leaves out `create-scene`, `deploy-scene`, `deploy-worlds` and `migrate-sdk6-to-sdk7` on purpose; install one only when the task needs it.) Look in the scene's `.claude/skills` / `.agents/skills` and the user-level `~/.claude/skills` / `~/.agents/skills` (symlinks: use `grep -R`), then install it with `npx skills add decentraland/sdk-skills --skill <name>` (or `--all`; `npx skills update` never adds new skills) and tell the user a new session is needed to load it.

- The installer skips a skill whose frontmatter it cannot parse and still reports success: compare `skills-lock.json` with the list above.
- `--all` and the Creator Hub's skills update overwrite every released skill's folder, local patches included. Install an unreleased skill from a PR under its own folder name and leave the released folders unpatched.
- `decentraland-sdk-skills` is an obsolete single bundle with stale facts that updates never touch: use the topic skills, and suggest `npx skills remove decentraland-sdk-skills` (`-g` if installed globally).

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
- **Example scenes:** `{baseDir}/references/example-scenes.md` — the docs' machine-readable catalog of worked examples (published community games plus Decentraland references), with commit-pinned code highlights and licence status. Read it before designing a mechanic from scratch or when the user asks for an example or template.
- **Entity validation** (component combinations that require or exclude each other, for composite and TypeScript entities): **create-scene**.
