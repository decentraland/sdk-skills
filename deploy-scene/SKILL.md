---
name: deploy-scene
description: "Deploy a Decentraland scene to Genesis City (LAND-based). Use when the user wants to deploy or publish to parcels they own, reduce the deployed scene size, upload a large scene, deploy from CI, script or cancel a deploy, or hits a DEPLOY_* or file-name casing error. Do NOT use for Worlds deployment (see deploy-worlds)."
---

# Deploying to Genesis City

Deploy to specific parcels you own or have permission to deploy to.

Deploy with `npx @dcl/sdk-commands deploy` (or the Creator Hub's **Publish** button). It builds the scene, uploads it to IPFS and asks a wallet that owns the parcels (or has deploy permission) to sign.

## Pre-Deployment Checklist

Before deploying, verify:

1. **scene.json is valid**:

   - `ecs7: true` and `runtimeVersion: "7"`
   - Correct `parcels` matching your LAND (for Genesis City)
   - Valid `base` parcel
   - `main: "bin/index.js"`
   - In a repo with several scene folders, no two list the same parcel. A deploy overwrites the content on its parcels, and a scene it only partly overlaps loses all of its parcels, overwritten or erased (docs: *Publishing* → overwriting), so the folder deployed last silently wins.

2. **Discovery metadata is complete** — these four fields decide whether anyone finds and enters the scene, and they are frequently left at template defaults. Check each one and fill in what you can infer from the scene itself; ask the user only for what you can't:

   - `display.title` — the scene name, shown under the minimap in-world and in the map modal
   - `display.description` — one or two sentences on what the scene is. Aim for ~140 characters that say what the player *does* there (verb first, who with, why come back). It is the line on the Places card that earns the tap ([Foundation marketing requirements](https://app.notion.com/p/decentraland/New-Experience-Marketing-Requirements-38b5f41146a580f1bd93c86f8f1ca96d))
   - `tags` — root-level array, 1-3 Places-dApp categories inferred from the scene's theme. Valid values: `{baseDir}/../create-scene/references/scene-json.md` → Tags (scene categories)
   - `display.navmapThumbnail` — set, the file exists at that path (`ls` it; the CLI template points at `images/scene-thumbnail.png`), and the image passes every check in **Thumbnail image** below

   Then clear what the templates leave behind: a title or description still reading *SDK7 Scene Template*, *template scene with SDK7* or *Empty Scene Template*, an empty description, `contact.name: "SDK"` (put the creator's name, or empty it), and the Creator Hub template's `requiredPermissions` entries `ALLOW_TO_TRIGGER_AVATAR_EMOTE` / `ALLOW_TO_MOVE_PLAYER_INSIDE_SCENE`, which a scene ignores (`{baseDir}/../create-scene/references/scene-json.md` → Required Permissions).

3. **Code compiles**:

   ```bash
   npx tsc --noEmit
   ```

4. **Scene previews correctly**:
   Run `npx @dcl/sdk-commands start` to verify the scene works in the Desktop Explorer, the client to judge it by (drive it with **unity-explorer-mcp**). `--web` opens the Bevy web client instead: use it only as a second-client compatibility check. Two clients for multiplayer: **multiplayer-sync** → *Multiplayer Testing*.

5. **Dependencies pinned and installed**:

   ```bash
   npm install
   ```

   `@dcl/sdk` and `@dcl/js-runtime` name an exact version in `package.json`, not `latest` or a caret range (a Multiplayer Server scene: the `auth-server` tag, **authoritative-server** → Setup), and `package-lock.json` is committed, so the deploy builds what you tested: **create-scene** → step 2 (*Then pin the SDK*).

6. **Assets are within limits** — see the **optimize-scene** skill for full limit formulas per parcel count (triangles, entities, materials, textures) and the flat 330 m height limit. Keep scene load time under 15 seconds by optimizing assets.

   Then do a **size pass on what will actually upload**, before the deploy rather than after a rejection:

   ```bash
   find assets -type f -size +1M -exec ls -lh {} +        # the heavy files
   npx @gltf-transform/cli inspect assets/Models/big.glb   # Textures table: each embedded map's resolution and bytes
   ```

   Embedded 2048 px texture maps are the usual surprise — two generated GLBs carried 17 MB of them in a 34 MB scene. Resize them to 1024 or less (`npx @gltf-transform/cli resize in.glb out.glb --width 1024 --height 1024`, or in Blender — see **optimize-scene**): the converter downscales to 1024 anyway, and the raw file still counts in full. Estimate code size from a production build, not from the project's `bin/index.js`: the preview's dev build carries an inline source map and no minification, while the CLI `deploy` rebuilds with `--production` (minified, no map), typically a fraction of the size. The Creator Hub's **Publish** does not rebuild: see *Using Creator Hub* below.

7. **`.dclignore` covers all working files** — Blender/FBX sources, concept art, spreadsheets, markdown docs, etc. must not be uploaded. See the `.dclignore` section below.

8. **Asset references and file names hold up outside your machine** — after moving, renaming or re-exporting assets, run the reference check in **add-3d-models** (*After any move, rename or re-export*), and check letter case (*Letter case* below).

9. **Cleanup pass: ship only the experience.** Players get everything that deploys, and everything in the bundle is public. Before publishing:

   - Test and debug switches are off or gone: `TEST_*` / `DEBUG` flags, autoplay or bot modes, cheat keys, objects hung on `globalThis`, capability-test harnesses imported from `main()`. Keep a dev tool only behind `isPreview` (*Scene & Realm Information* in **scene-runtime**).
   - Admin commands and hard-coded admin wallet lists exist only where the experience needs moderation, and their checks run on a server (**authoritative-server**), not in the client.
   - No dead code paths: alternate `main` files, never-imported modules, template stubs (`src/ui.tsx` beside `src/ui/`: **build-ui** → *Setup (editable)*), and file names that say test (`test-2.ts`) for modules the game runs.
   - Static scenery is in the composite: entities created in `main()` or a setup helper with a literal `Transform` and a `GltfContainer` or `MeshRenderer`, and no runtime reason to exist in code (spawned on demand, count set by game state), are candidates to move there by **sdk-scenes** → *How static content gets into the composite*. Offer the move; it changes the scene the creator edits.
   - No placeholder content presented as real: a mock leaderboard seeded with invented names, lorem text, "coming soon" buttons that do nothing.
   - Every file under `assets/` is loaded by the scene or matched by `.dclignore`: superseded versions (`_v13`, `_v14`), duplicate folders, `*_EVAL_ONLY` or draft exports. Grep the code and `main.composite` for each file name as a first pass; paths built at runtime need the literal-table check in **add-3d-models** (*After any move, rename or re-export*).
   - Working folders are in `.dclignore`: `screenshots/`, `scripts/`, `tools/`, `server/` sources, `*.py`, design notes (*.dclignore* below).
   - The size pass of item 6 is done on what remains.

## Deployment Process

### Using CLI

```bash
# Build first
npx @dcl/sdk-commands build

# Deploy (will open browser for wallet connection)
npx @dcl/sdk-commands deploy
```

Scenes of **50 MiB or more** upload in 32 MiB batches (`@dcl/sdk-commands` 7.31.0+), printing `Uploaded X MB of Y MB (batch n/N)`; smaller ones go in one request. The linker page shows the upload progress and can cancel it. Batch rules, every flag, deploying from CI without a browser (`DCL_PRIVATE_KEY`), the `/api/deploy` API for scripting, following or cancelling a deploy, and the `DEPLOY_*` error codes: `{baseDir}/references/deploy-cli.md`.

### Using Creator Hub

1. Open the scene in the Creator Hub and click **Publish** (it saves pending edits first).
2. Pick **Publish to LAND**, then the parcel: only LAND the wallet can deploy to is listed, and the scene deploys there, not to the parcels still in `scene.json`.
3. Check the Deploy step's `Total Size {size} / {limit}` (15 MiB per parcel; over it, Publish is disabled) and any **"Your scene will lose its Places listing"** warning, then **Publish** and sign with the wallet. Progress and **Cancel** need `@dcl/sdk` 7.31.0+.

**Publish builds for production itself.** Like the CLI `deploy`, the Hub's **Publish** rebuilds `bin/index.js` with `--production` (minified, no inline source map) before collecting the files, so the Deploy step's `Total Size` counts the production bundle and no manual build is needed. The preview keeps running meanwhile: write no code or `main.composite` until that size shows, or its watcher can swap the dev bundle back in before the files are read (`references/creator-hub-publish.md`).

Every screen, message, the Places-continuity rule and the **Manage → LANDs** pages: `{baseDir}/references/creator-hub-publish.md`.

**The Hub records each accepted publish in `.editor/project.json`** under `info.deployments`, a map keyed `land:<x,y>` or `world:<name>:<x,y>` whose entries hold `publishedAt`, `deploymentHash`, `parcel` and an optional `worldName` (Creator Hub 0.53.0+). One entry per target — the latest publish to it. Read it to tell a published scene from an unpublished one, or to recover where a scene went; it is editor state, so never hand-write it.

**A redeploy that keeps neither the base parcel nor the parcel set creates a new Places listing**: the old one keeps the likes, favorites, ranking and analytics, and its Multiplayer Server storage may be erased. Keep one of the two when moving or growing a published scene, or tell the creator before changing both.

### The link to share after publishing

The success panel shows and copies a **web `/jump` link**, which works for players without the desktop client; its **Jump In** button opens the desktop client (`decentraland://`), or that same web link when no app on the machine handles `decentraland://`. After a World publish the link, **Jump In** and the next **Republish to <world>** all target the World. Use the same forms in anything you write for players:

| Target | Share link |
| --- | --- |
| Genesis City scene | `https://decentraland.org/jump?position=x,y` |
| World | `https://decentraland.org/jump?realm=NAME.dcl.eth` |
| Desktop client directly | `decentraland://?position=x,y&dclenv=<env>` (or `?realm=…`) |

`/jump` is canonical — the legacy `/play/...` paths only 301-redirect to it, so do not generate them.

## scene.json for Deployment

```json
{
  "ecs7": true,
  "runtimeVersion": "7",
  "display": {
    "title": "My Awesome Scene",
    "description": "A description for the marketplace",
    "navmapThumbnail": "assets/Images/thumbnail.png"
  },
  "tags": ["art", "social"],
  "scene": {
    "parcels": ["0,0", "0,1"],
    "base": "0,0"
  },
  "main": "bin/index.js"
}
```

`tags` is root-level, not under `display`. Every field: `{baseDir}/../create-scene/references/scene-json.md`.

### Thumbnail image

`display.navmapThumbnail` is the image players see in the map modal when they select the scene's parcels, and in the confirmation screen when another scene teleports them there. Always provide one.

Spec:

- `.png` or `.jpg`, **16:9** within 1 % (the Creator Hub validates this), recommended **1920x1080 px** (1344x756 for a lighter file). Other sizes work as long as they keep 16:9 — anything else is stretched
- **Central square safe area:** parts of the platform show a square crop of the central **1080x1080 px**, cutting ≈ 0.219 of the width off each side (x 420–1500 at 1920 wide, x 280–1000 at 1280 wide). Keep text, logos and the main subject inside it
- **Under 1 MB (1,048,576 bytes)** — the Worlds content server rejects anything larger at deploy time (`Invalid thumbnail: size … exceeds maximum of 1048576 bytes (1MB)`), and a plain 1920x1080 PNG can exceed it. Nothing local warns you. For a generated cover (Blender render, image tool), export JPEG at high quality: `ffmpeg -i cover.png -q:v 2 cover.jpg` came out around 100 KB at 1344x756. Keep a PNG only if it stays under the cap
- Best practice: a gameplay screenshot with a clear, distinctive logo overlaid and minimal text, still readable at phone-card size
- Value is a path inside the project (e.g. `assets/Images/thumbnail.png`) or a URL to an externally hosted image — an external host must serve permissive CORS headers
- Save a custom cover under its own name (e.g. `assets/Images/cover.png`). The Creator Hub overwrites `assets/Images/autogenerated-thumbnail.png` with a viewport capture whenever it auto-generates a thumbnail, including right before a publish

**Check before pointing `navmapThumbnail` at an image**, whether you captured, rendered or composed it:

1. Byte size and dimensions: `ls -l <path>`, then `sips -g pixelWidth -g pixelHeight <path>` (macOS) or `magick identify -format "%wx%h\n" <path>`.
2. Crop the central square and look at that, not at the full frame (a title running edge to edge looks fine in the full frame):

   ```bash
   OUT="${TMPDIR:-/tmp}/thumb-square.png"
   # macOS
   H=$(sips -g pixelHeight <path> | awk '/pixelHeight/{print $2}'); sips -c $H $H <path> --out "$OUT"
   # ImageMagick (any OS)
   H=$(magick identify -format %h <path>); magick <path> -gravity center -crop ${H}x${H}+0+0 +repage "$OUT"
   ```

3. Read the square image. **Done when** every word of the text and the main subject are inside it, the ratio is 16:9 and the file is under 1 MB. Otherwise recapture or re-render.

**Capture it yourself — ask the user if instead of providing an image they prefer you to capture it** With the **unity-explorer MCP** (see the **unity-explorer-mcp** skill), run the scene in preview, move the camera to frame a shot that shows what the scene is about — composing so the essential content sits in the middle third, inside the central square — and capture a UI-less PNG with the bundled script:

```bash
# <skill-dir> is the unity-explorer-mcp skill's base directory
<skill-dir>/scripts/screenshot.sh --world-only --png -w 1920 -o assets/Images/thumbnail.png
```

Launching the client windowed at 16:9 (`npm run start -- --mcp -- --windowed-mode --resolution 1920x1080`) makes the frame 16:9 natively, so no crop is needed. Otherwise normalize it:

```bash
# ImageMagick: center-crop to 16:9 and resize, in one step
magick assets/Images/thumbnail.png -resize 1920x1080^ -gravity center -extent 1920x1080 assets/Images/thumbnail.png

# macOS, no extra tooling: -c takes HEIGHT then WIDTH, both centered
sips -g pixelWidth -g pixelHeight assets/Images/thumbnail.png   # read the source size first
sips -c 1080 1920 assets/Images/thumbnail.png --out assets/Images/thumbnail.png   # center-crop a larger frame
sips -z 1080 1920 assets/Images/thumbnail.png                              # then resample to exactly 1920x1080
```

Point `display.navmapThumbnail` at the resulting path. Only if the MCP is unavailable, ask the user for an image rather than shipping the scene without one. Make sure `.dclignore` doesn't exclude the thumbnail — it must be uploaded with the scene.

**Letter case matters** for this path: it must match the folder on disk exactly (*Letter case* below).

### Spawn Points

Spawn points: `{baseDir}/../create-scene/references/scene-json.md` → Spawn Points.

### Letter case

Deployed content keeps each file's on-disk casing, treats names that differ only in case as the same file, and checks one path case-sensitively. macOS and Windows resolve any casing locally, so none of this shows up in testing:

- **Two files whose paths differ only in case fail the deploy before upload** (`Decentraland's file system is case insensitive, the file "…" is repeated`, from catalyst-client `DeploymentBuilder`, which `sdk-commands deploy` uses), whatever folders they sit in: `assets/Images/a.png` beside `assets/images/a.png` is enough. The preview fails on the same pair with `PROJECT_FILES_DUPLICATE_FILE` ("exists with a different casing"). Keep one folder per case-insensitive name.
- **`display.navmapThumbnail` must match the casing on disk exactly**: the Catalyst checks it case-sensitively against the deployed file list, so a mismatch publishes as `Scene thumbnail '…' must be a file included in the deployment`. In a Creator Hub project the standard folder is **`assets/Images/`** (capital I), where the Hub also writes its autogenerated capture.
- **Paths in code and in GLBs** resolve case-insensitively in the preview (content paths are lowercased) and in the desktop Explorer (`SceneHashedContent`, `OrdinalIgnoreCase`). Other clients were not checked, so write them with the on-disk casing anyway.
- **Check casing from a listing** (`ls`, `git ls-files`), never from a file-exists test, which succeeds for any casing on macOS.
- **On macOS, git does not record a case-only rename made with `mv` or Finder** (`core.ignorecase=true`), so a CI checkout keeps the old casing. Rename through git: `git mv Old.png old.png` (on old git versions, via a temporary name).

## .dclignore — Exclude Files from Upload

The `.dclignore` file, always at the **project root**, lists files and patterns that are **NOT uploaded** to the content server when deploying, and **not served by the local preview** either (see *`.dclignore` also filters the preview* below). Everything in the project folder that isn't matched by `.dclignore` gets uploaded, and the uploaded total counts against the per-parcel MB limits — so only files the running scene actually needs should be deployed.

Format: one pattern per line, gitignore rules, **case-insensitive** (sdk-commands uses the `ignore` package). A pattern with no slash, or only a trailing one, matches at any depth: `wearables` and `wearables/` both also exclude `assets/Wearables/…`. Anchor a root-only folder with a leading slash (`/wearables`, or `/wearables/` for folders only). The default from scene templates:

```
.*
package-lock.json
yarn-lock.json
build.json
export
tsconfig.json
tslint.json
node_modules
*.ts
*.tsx
.vscode
Dockerfile
dist
README.md
*.blend
*.fbx
*.zip
*.rar
*.md
src
```

The Creator Hub also adds `cursor.config` and `cursorignore` (editor files the scene templates ship) to the scene's `.dclignore` when it creates a scene and before each publish, and clears a leftover *Empty Scene Template* description before publishing.

**Some patterns apply whatever `.dclignore` says.** `sdk-commands` appends its defaults after the file's own lines (`logic/dcl-ignore.ts`), so a `!` line cannot re-include them, and patterns without a slash match at any depth: `.*`, `node_modules`, `node_modules/**`, `package.json`, `package-lock.json`, `yarn-lock.json`, `build.json`, `tsconfig.json`, `tslint.json`, `export`, `dist`, `thumbnails`, `dclcontext`, `**/*.ts`, `**/*.tsx`, `*.md`, `*.map`, `*.blend`, `*.fbx`, `*.zip`, `*.rar`, `README.md`, `Dockerfile`. A file or folder whose name starts with a dot is never uploaded or served, and neither is an asset folder named `export`, `dist` or `thumbnails` anywhere in the tree (`assets/Thumbnails/…` included). Name generated asset folders accordingly.

**Ignore folders and globs, not long file lists.** The preview re-walks the project and tests every file against every pattern on each content request. One team's `.dclignore` listing about 1,330 single files took that from about 0.5 s to 6 s, and with asset bundles on, every wearable and emote lookup then timed out with a 502 (observed 2026-09).

A JSON file that code `import`s is bundled into `bin/index.js`, so the file itself can be ignored.

**Keep it up to date as the project grows.** Whenever working files exist in the project — Blender or other 3D source files, draft models, concept art, PSDs, spreadsheets, markdown notes, reference photos — add them (or their extensions) to `.dclignore` so the deployed scene stays as light as possible. When creating or editing a scene, add these patterns proactively; don't wait for the deploy to fail. Common additions:

```
*.blend
*.blend1
*.fbx
*.psd
*.kra
*.xcf
*.md
*.csv
*.xlsx
/drafts
/concept-art
/reference
```

Folder names are anchored to the root, so an asset folder deeper in the tree with the same name (`assets/reference/`) still uploads.

If a deploy fails with **"Scene is too large"**, checking `.dclignore` is the first step: working files are often the bulk of the excess, and excluding them reduces upload size with zero impact on the scene.

### `.dclignore` also filters the preview

`npm run start` builds the preview's scene content list from the same publishable-file set as deploy (`getProjectPublishableFilesWithHashes` in `@dcl/sdk-commands`, verified in source), so an excluded asset does not exist for the running scene. The client never requests it: no 404, no log line. An excluded `_emote.glb` makes `triggerSceneEmote` resolve `false` and the emote simply does not play (observed twice, 2026-11, with a whitelist-style `.dclignore` that re-included only some files under `assets/animations/`).

- Exclude by pattern — working-file extensions and folders, as above — and let every asset folder upload by default. A whitelist (`*` plus `!` re-includes) drops each new asset until someone edits the list.
- When an asset silently fails to load or play in preview and `.dclignore` has `!` lines, grep it for the asset's path before debugging anything else.
- To confirm a file is served, with the preview running: `curl -s -X POST http://127.0.0.1:8000/content/entities/active -H 'Content-Type: application/json' -d '{"pointers":["0,0"]}' | grep -i <file name>` (put the scene's base parcel in `pointers`). `sdk-commands start` takes the first free port from 8000 up, so a second preview, or the Creator Hub's while one is already running, sits on 8001 or higher: use the port from the preview URL it printed.

**Keep these uploaded:** `bin/index.js`, `scene.json`, `assets/` (composites, .glb models, textures, sounds, video), the thumbnail referenced in `scene.json`, and any file path referenced in code. The default ignores `*.ts`/`src` because only the compiled `bin/index.js` runs.

## Post-Publish: Asset Bundle Conversion

After every publish, the content servers compress all `.gltf`/`.glb` models to asset bundles — a significantly lighter format. The conversion starts immediately but is queued per platform (Windows, Mac). While it runs, players are deliberately served the **last fully-working version** of the scene.

- **Typical time:** **seconds.** Longer for very large scenes or when the conversion servers are busy.
- **A conversion running more than a couple of minutes is a failure signal**, not normal queuing — check the status endpoint rather than continuing to wait.
- **The Jump In button appears as soon as the scene is playable**, once upload and conversion are done.
- **Before a live event:** publish your final version **at least one hour** in advance, to leave room for anything unexpected. Avoid republishing while waiting — each publish restarts the queue.
- **Check conversion status** in a browser, on the **abgen** registry. Conversion moved from the Unity converters to the abgen generator, and each one publishes to its own registry.
  - `https://asset-bundle-registry-abgen.decentraland.org/entities/status/<pointer>`: replace `<pointer>` with a scene coordinate (e.g. `20,-34`) or the deployment entity ID. It shows per-platform status under `assetBundles` and LOD status under `lods`. For a World, append `?world_name=myname.dcl.eth`. Conversion is done when `complete` is `true` and `entityId` is the deployment you just made.
  - `https://asset-bundle-registry-abgen.decentraland.org/queues/status`: lists every scene currently queued for conversion, per platform.
  - **Not** `asset-bundle-registry.decentraland.org` (without `-abgen`). That is the older Unity converters' registry, and its status and queue no longer match what players get. Observed 2026-11 on a World deploy: the old registry showed both platforms `pending`, about 1,100th in a 1,600-job queue, while the abgen registry already showed both `complete` with an empty queue.
  - The two registries number bundle versions in separate series (abgen in the `v1000`s, Unity in the `v40`s), so don't compare versions across them.
- **`/detectabs` chat command:** in-world, tints models green (converted) or red (not yet converted).
- **Reloading the scene is not enough** to pick up a new version — reload restarts the scene's code but doesn't fetch newly published content. **Any player who already loaded the scene this session keeps seeing the cached version until they fully close and re-enter Decentraland.** That includes you: after conversion completes, quit and relaunch, then re-enter via jump link or `/goto`.

The desktop preview already runs the same conversion locally, so catch conversion issues **before** publishing in its AB panel — see the **optimize-scene** skill ("Local Asset Bundle Preview").

## Troubleshooting

| Error                                                | Cause                                                                | Solution                                                                                                                                                                                                                                                                                           |
| ---------------------------------------------------- | -------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| "You don't have permission to deploy"                | Wallet doesn't own the target LAND/parcels                           | Verify LAND ownership on the marketplace, or get deployment permissions from the LAND owner                                                                                                                                                                                                        |
| "Scene is too large"                                 | Assets exceed parcel size limits                                     | First add all working files (Blender/FBX sources, concept art, docs) to `.dclignore` — see the `.dclignore` section above. Then check triangle count, file sizes, and texture counts against the limits. See **optimize-scene** skill                                                              |
| Wallet connection fails                              | Browser popup blocked or MetaMask locked                             | Allow popups, unlock MetaMask, refresh and try again                                                                                                                                                                                                                                               |
| "Invalid scene.json"                                 | Missing required fields or malformed JSON                            | Verify `ecs7: true`, `runtimeVersion: "7"`, valid `parcels` array, and `main: "bin/index.js"`                                                                                                                                                                                                      |
| Deploy succeeds but scene is empty                   | `main` field doesn't point to compiled output                        | Ensure `main` is `"bin/index.js"` and run `npx @dcl/sdk-commands build` first                                                                                                                                                                                                                      |
| Catalyst rejection                                   | Content violates Decentraland content policies                       | Review content guidelines at docs.decentraland.org                                                                                                                                                                                                                                                 |
| Scene looks broken right after deploy                | Asset bundle conversion not done yet                                 | Type `/detectabs` in chat — red-tinted models are not yet converted. Check conversion status (see above) and wait                                                                                                                                                                                  |
| Some players see old version, others see new         | Per-platform conversion finishes at different times + client caching | Check both `windows` and `mac` under `assetBundles` in the conversion status endpoint. Once both are `complete`, affected players must fully restart Decentraland                                                                                                                                  |
| Publication stuck on Converting stage                | Conversion failed, or the scene is queued behind others              | Conversion normally takes seconds, so more than a couple of minutes points at a failure rather than a queue. Check the queue status URL for your entity ID. If not queued, check conversion status — if a platform shows `failed`, republish. If it fails again, report the bug with the entity ID |
| 3D models missing, black, or untextured after deploy | Conversion still in progress, or textures exceed the conversion cap  | `/detectabs` to check; textures in 3D models are capped to **1024x1024** during conversion                                                                                                                                                              |
| Scene looks fine up close but broken from a distance | LOD generation (final publish stage) not done yet                    | Check the `lods` values in the conversion status endpoint; LODs don't block close-range testing                                                                                                                                                                                                    |
| "Scene thumbnail '…' must be a file included in the deployment" (the file plainly exists) | Letter-case mismatch between `display.navmapThumbnail` and the folder on disk (e.g. `assets/images/` vs `assets/Images/`) | `ls assets` and make the path match the folder exactly — see *Letter case* |
| "Decentraland's file system is case insensitive, the file … is repeated" | Two files whose paths differ only in letter case | Keep one of them, under one folder name — see *Letter case* |
| "Invalid thumbnail: size … exceeds maximum of 1048576 bytes" | Thumbnail over 1 MB (a plain 1920x1080 PNG can be) | Export JPEG or shrink to 1344x756 — see **Thumbnail image** |
| `DEPLOY_PARTIAL_NOT_SUPPORTED` | The server can't take batched uploads and the content it is missing is over 200 MB | Shrink the scene (`.dclignore`, texture sizes) or deploy to a server that supports batches — `{baseDir}/references/deploy-cli.md` |
| `DEPLOY_CANCEL_OUTCOME_UNCERTAIN` | A cancel landed mid-upload and the CLI couldn't tell whether the server published it | Check the scene (conversion status URL above) before deploying again |
| "Couldn't fetch content file with hash …" | The entity lists a file the server neither received in this deploy nor already stores (`@dcl/content-validator` deployment-size check; the Worlds server has the same message). Not a corrupt file: re-saving it only moves the error to the new hash. Observed 2026-11 on a batched upload with 110+ new files; why a file went missing is not established | Check the hash: `https://peer.decentraland.org/content/available-content?cid=<hash>` (Worlds: `https://worlds-content-server.decentraland.org/available-content?cid=<hash>`). Retry the deploy; if it repeats, report it with the hash and the `sdk-commands` version (**report-sdk-issue**) rather than editing assets |
| `tsc`/deploy build fails on `node_modules/@dcl/js-runtime/sdk.d.ts` importing a script file that no longer exists | The bundler rewrites that file's `~sdk/script-utils` declaration only while the composite still has at least one script; removing the last Creator Hub script asset leaves the old declaration pointing at the deleted `.tsx` | Delete the `declare module '~sdk/script-utils'` block at the end of `sdk.d.ts` (or `rm -rf node_modules/@dcl/js-runtime && npm install`), then build again. Keeping one script in the scene avoids it |

### Genesis City vs Worlds

|                   | Genesis City                                  | Worlds                                                            |
| ----------------- | --------------------------------------------- | ----------------------------------------------------------------- |
| **Requirement**   | Own LAND parcels                              | Own DCL NAME or ENS domain                                        |
| **Parcel limits** | Enforced (entity/triangle budgets per parcel) | Not constrained by LAND                                           |
| **Max size**      | 100×100 parcels (**sdk-scenes** → *Size cap*) | 100×100 parcels (**sdk-scenes** → *Size cap*)                     |
| **Visibility**    | Shown on the Genesis City map                 | Listed on Places page (opt-out available)                         |
| **Deploy target** | Default Catalyst network                      | `--target-content https://worlds-content-server.decentraland.org` |
| **Best for**      | Permanent installations, high-traffic scenes  | Testing, personal spaces, events                                  |

To deploy to a World, use **deploy-worlds**.

## Earning from the published scene

**Tipping:** to let visitors tip the scene creator in MANA, set the root-level `creator` wallet address in `scene.json`: `{baseDir}/../create-scene/references/scene-json.md` → Fields.

**Creator Fund:** a published scene can be enrolled for USDC rewards based on the new players, playtime and return visits it generates. Publishing is the prerequisite; the creator opts in from the **Earn** tab in Creator Hub, signing with the wallet that owns the LAND, NAME or World. Program facts, eligibility and the current Season: `{baseDir}/../dcl-gdd/references/funding-and-scope.md` → Creator Fund.
