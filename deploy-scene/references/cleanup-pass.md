# Cleanup pass: ship only the experience

Everything in the bundle reaches players and is public. Work through this list before every publish, from the CLI or the Creator Hub's **Publish**, and when the creator asks to get a scene ready to publish. **Report what you found and what you changed; ask before deleting files or moving entities.**

- **Test and debug switches are off or gone:** `TEST_*` / `DEBUG` flags, autoplay or bot modes, cheat keys, objects hung on `globalThis`, capability-test harnesses imported from `main()`, debug HUDs and stress modes left on by a constant. Keep a dev tool only behind `isPreview` (**scene-runtime** → *Scene & Realm Information*). On a Multiplayer Server the server's dev message handlers count too, since any client can send them with the button gone: **authoritative-server** → *Every `room.onMessage` handler is public*.
- **Logging is sized for players:** `console.log` runs in a system or a per-message handler only behind a debug flag; the rest logs state changes, not frames. Grep the count: published scenes have shipped hundreds of calls. On a server, the excess is dropped by the log rate limit, taking the lines you need with it (**authoritative-server** → `references/scene-insights.md`).
- **Data files hold nothing private.** A JSON file in the project ships as a public file unless `.dclignore` matches it, and one that code imports is compiled into `bin/index.js`, which every client downloads, server code included. Save snapshots or migration data keyed by wallet address, allowlists and API keys belong in Storage or `EnvVar` (**authoritative-server**): grep `src/` and the root for `.json` files holding addresses and keys.
- **Admin commands and hard-coded admin wallet lists** exist only where the experience needs moderation, and their checks run on a server (**authoritative-server**), not in the client.
- **No dead code paths:** alternate `main` files, never-imported modules, template stubs (`src/ui.tsx` beside `src/ui/`: **build-ui** → *Setup (editable)*), and test-like file names (`test-2.ts`) for modules the game runs.
- **Static scenery is in the composite.** Entities created in `main()` or a setup helper with a literal `Transform` and a `GltfContainer` or `MeshRenderer`, and no runtime reason to exist in code (spawned on demand, count set by game state), are candidates to move there by **sdk-scenes** → *How static content gets into the composite*. Offer the move; it changes the scene the creator edits.
- **No placeholder content presented as real:** a mock leaderboard seeded with invented names, lorem text, "coming soon" buttons that do nothing.
- **Every file under `assets/` is loaded by the scene or matched by `.dclignore`:** look for superseded versions (`_v13`, `_v14`), duplicate folders, `*_EVAL_ONLY` or draft exports. Grep the code and `main.composite` for each file name as a first pass; paths built at runtime need the literal-table check in **add-3d-models** (*After any move, rename or re-export*). Three exceptions look unused and stay:
  - `assets/terrain/` (the terrain tool needs `terrain.json` and `src/` to edit the ground again)
  - the models listed under `scatter` in `terrain.json`
  - `composite.json` / `composite.v<N>.json` in `assets/asset-packs/<item>/` (the Hub updates the item from them)
- **Working folders are in `.dclignore`.** The file sits at the scene root, one gitignore-style pattern per line, case-insensitive. A pattern with no leading slash matches at any depth, so anchor root folders with `/`: a bare `scripts/` also drops the Creator Hub's `assets/Scripts/`. A matched file reaches neither players nor the preview, so ignore nothing the scene loads. The SDK's defaults (**deploy-scene** → `references/dclignore.md`) need no line. Look for:
  - `/assets/terrain/src` when the scene has terrain, `/screenshots/`, `/scripts/`, `/tools/`, `server/` sources, and `*.py` (a World deploy carrying scripts can be refused: **deploy-worlds** → Troubleshooting)
  - design notes and exports (`/design/`, including `.html` GDDs), Blender and FBX sources, concept art. `*.md` matches only names ending in `.md`: notes saved as `.mdc`, `.markdown` or `.txt` outside a dot-folder upload unless listed
  - leftovers of AI work: `/agent/` and `skills-lock.json` from the skills installer (its dot-folders are already ignored), `/backups/`, `*.bak`, `_tmp*` folders, `sound-backups/`, root `*.cjs` / `*.mjs` helper scripts
  - offline tooling: headless simulations, asset pipelines, bot or QA harnesses (`/simulations/`, `/asset_pipeline/`, `/qa/`)
- **The size pass is done on what remains:** list files over 1 MB (`find assets -type f -size +1M`) and shrink heavy models and textures by **optimize-scene**. Two checks the byte list misses:
  - audio left as `.wav` (`find . -iname '*.wav' -not -path './node_modules/*'`): convert music and loops by **audio-video**
  - image dimensions rather than names (`sips -g pixelWidth -g pixelHeight <file>`, or `identify`): a texture called `_512x512` can measure 2048 px, and a `_mobile` model variant can point at the same 2048 px textures as the desktop one

## Template leftovers

Clear what the templates leave in `scene.json`:

- a title or description still reading *SDK7 Scene Template*, *template scene with SDK7* or *Empty Scene Template*, or an empty description
- `contact.name: "SDK"` (put the creator's name, or empty it)
- a `display.navmapThumbnail` still pointing at `autogenerated-thumbnail.png`, which the Creator Hub overwrites: give the scene a real cover by **deploy-scene** → *Thumbnail image*
- the Creator Hub template's `requiredPermissions` entries `ALLOW_TO_TRIGGER_AVATAR_EMOTE` / `ALLOW_TO_MOVE_PLAYER_INSIDE_SCENE`, which a scene ignores (`../../create-scene/references/scene-json.md` → Required Permissions)

**In a scene open in the Creator Hub, change these through the editor**, since its autosave overwrites a hand edit of `scene.json`:

- Title, description and tags: **creator-hub-mcp** → `set_scene_settings`.
- `contact.name` is the **Creator name** field of the Scene settings panel: ask the creator to fill it in, or call `set_component(0, "inspector::SceneMetadata-v6", {author: "<name>"})`, which merges only the keys passed. A scene with an older `sdk-commands` carries an earlier version than `-v6`: use the root's `inspector::SceneMetadata-vN` that holds data, listed by `entity_detail(0)`; `author` exists in every version (**creator-hub-mcp** → Gotchas).
- The ignored permissions do no harm: remove them in a `scene.json` edit made while the scene is closed.
