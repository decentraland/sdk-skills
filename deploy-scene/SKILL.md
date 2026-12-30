---
name: deploy-scene
description: "Deploy a Decentraland scene to Genesis City (LAND-based). Use when the user wants to deploy or publish to parcels they own, reduce the deployed scene size, upload a large scene, deploy from CI, script or cancel a deploy, or hits a DEPLOY_* or file-name casing error. Do NOT use for Worlds deployment (see deploy-worlds)."
---

# Deploying to Genesis City

Deploy to parcels you own or have permission to deploy to, with `npx @dcl/sdk-commands deploy` or the Creator Hub's **Publish** button. Either builds the scene, uploads it to IPFS and asks a wallet with deploy rights on the parcels to sign.

| Read | When |
| --- | --- |
| `{baseDir}/references/cleanup-pass.md` | Before every publish |
| `{baseDir}/references/thumbnail.md` | Making, capturing or checking the scene's cover image |
| `{baseDir}/references/dclignore.md` | Editing `.dclignore`, or a file is missing from the preview or the published scene |
| `{baseDir}/references/deploy-cli.md` | Deploy flags, uploads of 50 MiB or more, CI, scripting, following or cancelling a deploy, `DEPLOY_*` error codes |
| `{baseDir}/references/creator-hub-publish.md` | Walking a creator through **Publish** or **Manage**, or decoding a message they read to you |

## Pre-Deployment Checklist

1. **scene.json is valid**:

   - `ecs7: true`, `runtimeVersion: "7"`, `main: "bin/index.js"`
   - `parcels` matches your LAND, and `base` is one of them
   - In a repo with several scene folders, no two list the same parcel. **A deploy overwrites the content on its parcels, and a scene it only partly overlaps loses all of its parcels**, so the folder deployed last silently wins.

2. **Discovery metadata is complete.** These four fields decide whether anyone finds and enters the scene, and are often left at template defaults. Fill in what you can infer from the scene; ask the user only for the rest:

   - `display.title`: shown under the minimap in-world and in the map modal
   - `display.description`: one or two sentences, ~140 characters, that say what the player *does* there (verb first, who with, why come back). It is the line on the Places card that earns the tap ([Foundation marketing requirements](https://app.notion.com/p/decentraland/New-Experience-Marketing-Requirements-38b5f41146a580f1bd93c86f8f1ca96d))
   - `tags`: root-level array (not under `display`), 1-3 Places-dApp categories inferred from the scene's theme. Valid values: `{baseDir}/../create-scene/references/scene-json.md` → Tags (scene categories)
   - `display.navmapThumbnail`: set, the file exists at that path (`ls` it; the CLI template points at `images/scene-thumbnail.png`), and the image passes *Thumbnail image* below

   Then clear what the templates leave behind: `{baseDir}/references/cleanup-pass.md` → *Template leftovers*.

3. **Code compiles**: `npx tsc --noEmit`.

4. **Scene previews correctly**: run `npx @dcl/sdk-commands start` and judge it in the Desktop Explorer (drive it with **unity-explorer-mcp**). `--web` opens the Bevy web client: only a second-client compatibility check. Two clients for multiplayer: **multiplayer-sync** → *Multiplayer Testing*.

5. **Dependencies pinned and installed**:

   ```bash
   npm install
   ```

   `@dcl/sdk` and `@dcl/js-runtime` name an exact version in `package.json`, not `latest` or a caret range (a Multiplayer Server scene: the `auth-server` tag, **authoritative-server** → Setup), and `package-lock.json` is committed, so the deploy builds what you tested: `{baseDir}/../sdk-scenes/references/sdk-versions.md` → *Pin the SDK*.

6. **Assets are within limits**: **optimize-scene** has the formulas per parcel count (triangles, entities, materials, textures) and the height limit, which on LAND is far lower than in the preview. Keep scene load time under 15 seconds.

   Then do a **size pass on what will actually upload**, before the deploy rather than after a rejection:

   ```bash
   find assets -type f -size +1M -exec ls -lh {} +        # the heavy files
   npx @gltf-transform/cli inspect assets/Models/big.glb   # Textures table: each embedded map's resolution and bytes
   ```

   - Embedded 2048 px texture maps are the usual surprise. Resize them to 1024 or less (`npx @gltf-transform/cli resize in.glb out.glb --width 1024 --height 1024`, or in Blender, see **optimize-scene**): the converter downscales to 1024 anyway, and the raw file still counts in full.
   - Estimate code size from a production build, not from the project's `bin/index.js`: the preview's dev build is unminified with an inline source map, while CLI `deploy` and the Hub's **Publish** both rebuild with `--production`, typically a fraction of the size.

7. **`.dclignore` covers all working files** (*.dclignore* below).

8. **Asset references and file names hold up outside your machine**: after moving, renaming or re-exporting assets, run the reference check in **add-3d-models** (*After any move, rename or re-export*), and check *Letter case* below.

9. **Cleanup pass: ship only the experience.** Everything that deploys reaches players and is public: work through `{baseDir}/references/cleanup-pass.md` before every publish, CLI or Creator Hub.

## Deployment Process

**A redeploy that keeps neither the base parcel nor the parcel set creates a new Places listing**: the old one keeps the likes, favorites, ranking and analytics, and its Multiplayer Server storage may be erased. Keep one of the two when moving or growing a published scene, or tell the creator before changing both.

### Using CLI

```bash
# Build first
npx @dcl/sdk-commands build

# Deploy (will open browser for wallet connection)
npx @dcl/sdk-commands deploy
```

Scenes of **50 MiB or more** upload in batches (`@dcl/sdk-commands` 7.31.0+), printing `Uploaded X MB of Y MB (batch n/N)`. The linker page shows the upload progress and can cancel it. Deploying from CI without a browser uses `DCL_PRIVATE_KEY` from the CI secret store (`{baseDir}/references/deploy-cli.md`): never ask the user for a private key.

### Using Creator Hub

1. Open the scene in the Creator Hub and click **Publish** (it saves pending edits first).
2. Pick **Publish to LAND**, then the parcel: only LAND the wallet can deploy to is listed, and the scene deploys there, not to the parcels still in `scene.json`.
3. Check the Deploy step's `Total Size {size} / {limit}` (15 MiB per parcel; over it, Publish is disabled) and any **"Your scene will lose its Places listing"** warning, then **Publish** and sign with the wallet. Progress and **Cancel** need `@dcl/sdk` 7.31.0+.

**Publish builds for production itself**, so no manual build is needed. The preview keeps running meanwhile: write no code or `main.composite` until `Total Size` shows, or its watcher can swap the dev bundle back in before the files are read.

**The Hub records each accepted publish in `.editor/project.json`** under `info.deployments`, a map keyed `land:<x,y>` or `world:<name>:<x,y>` whose entries hold `publishedAt`, `deploymentHash`, `parcel` and an optional `worldName`: the latest publish to each target. Read it to tell a published scene from an unpublished one, or to recover where a scene went. It is editor state: never hand-write it.

### The link to share after publishing

Give players the **web `/jump` link** (the one the success panel copies): it works without the desktop client. The Hub's **Jump In** button opens the desktop client, or that web link when no app on the machine handles `decentraland://`.

| Target | Share link |
| --- | --- |
| Genesis City scene | `https://decentraland.org/jump?position=x,y` |
| World | `https://decentraland.org/jump?realm=NAME.dcl.eth` |
| Desktop client directly | `decentraland://?position=x,y&dclenv=<env>` (or `?realm=…`) |

Do not generate the legacy `/play/...` paths, which only 301-redirect to `/jump`.

## Thumbnail image

`display.navmapThumbnail` is the image in the map modal and in the confirmation screen when another scene teleports players there. Always provide one: ask the user whether they have an image or prefer that you capture it with the **unity-explorer MCP**. Without the MCP, ask them for an image rather than shipping without one.

- `.png` or `.jpg`, **16:9** within 1 % (the Creator Hub validates this), recommended **1920x1080 px** (1344x756 for a lighter file). Anything not 16:9 is stretched.
- **Central square safe area:** parts of the platform crop to the central **1080x1080 px**. Keep text, logos and the main subject inside it.
- **Under 1 MB (1,048,576 bytes)**: the Worlds content server rejects anything larger at deploy time and nothing local warns you. A plain 1920x1080 PNG can exceed it; export JPEG.
- The value is a path inside the project, matching the casing on disk exactly (*Letter case*) and not excluded by `.dclignore`, or a URL on a host that serves permissive CORS headers.
- **Save a custom cover under its own name** (e.g. `assets/Images/cover.png`). The Creator Hub overwrites `assets/Images/autogenerated-thumbnail.png` with a viewport capture, including right before a publish.

Checks to run on any image before using it, capture commands and crops: `{baseDir}/references/thumbnail.md`.

## Letter case

Deployed content keeps each file's on-disk casing and treats names that differ only in case as the same file. macOS and Windows resolve any casing locally, so none of this shows up in testing:

- **Two files whose paths differ only in case fail the deploy before upload** (`Decentraland's file system is case insensitive, the file "…" is repeated`): `assets/Images/a.png` beside `assets/images/a.png` is enough. The preview fails on the same pair with `PROJECT_FILES_DUPLICATE_FILE` ("exists with a different casing"). Keep one folder per case-insensitive name.
- **`display.navmapThumbnail` must match the casing on disk exactly**, or the publish fails with `Scene thumbnail '…' must be a file included in the deployment`. In a Creator Hub project the standard folder is **`assets/Images/`** (capital I).
- **Paths in code and in GLBs** resolve case-insensitively in the preview and the desktop Explorer. Other clients were not checked, so write them with the on-disk casing anyway.
- **Check casing from a listing** (`ls`, `git ls-files`), never from a file-exists test, which succeeds for any casing on macOS.
- **On macOS, git does not record a case-only rename made with `mv` or Finder** (`core.ignorecase=true`), so a CI checkout keeps the old casing. Use `git mv Old.png old.png` (on old git versions, via a temporary name).

## .dclignore — Exclude Files from Upload

`.dclignore`, always at the **project root**, lists what is **NOT uploaded**. Everything else in the project folder uploads and counts against the per-parcel MB limits.

- **Format:** one pattern per line, gitignore rules, **case-insensitive**. A pattern with no slash, or only a trailing one, matches at any depth: `wearables` and `wearables/` both also exclude `assets/Wearables/…`. Anchor a root-only folder with a leading slash (`/wearables`, or `/wearables/` to match folders only).
- **Keep it up to date as the project grows**: add working files (Blender and other 3D sources, draft models, concept art, PSDs, spreadsheets, notes, reference photos) proactively, by extension or folder. A deploy that fails with "Scene is too large" is first a `.dclignore` check.
- **An excluded file is missing from the preview too, with no 404 and no log line.** When an asset silently fails to load or play, check for a pattern that matches it before debugging anything else.
- **Exclude by pattern; never whitelist** (`*` plus `!` re-includes): a whitelist drops each new asset until someone edits the list.
- **Some defaults always apply and `!` cannot re-include them**: anything starting with a dot, and any folder named `export`, `dist` or `thumbnails` at any depth (`assets/Thumbnails/…` included). Name asset folders accordingly.
- **Keep these uploaded:** `bin/index.js`, `scene.json`, `assets/` (composites, .glb models, textures, sounds, video), the thumbnail referenced in `scene.json`, and any file path referenced in code.

Full default list, common additions, the terrain tool's `assets/terrain/src`, imported JSON files, and how to confirm a file is served: `{baseDir}/references/dclignore.md`.

## Post-Publish: Asset Bundle Conversion

After every publish, the content servers convert all `.gltf`/`.glb` models to asset bundles, queued per platform (Windows, Mac). Meanwhile players are deliberately served the **last fully-working version** of the scene.

- **Typical time: seconds**, longer for very large scenes or busy servers. More than a couple of minutes is a failure signal, not normal queuing: check the status instead of waiting.
- **Before a live event:** publish the final version **at least one hour** in advance. Avoid republishing while waiting: each publish restarts the queue.
- **Status:** `https://asset-bundle-registry-abgen.decentraland.org/entities/status/<pointer>`, where `<pointer>` is a scene coordinate (e.g. `20,-34`) or the deployment entity ID; for a World, append `?world_name=myname.dcl.eth`. Per-platform status is under `assetBundles`, LOD status under `lods`. Conversion is done when `complete` is `true` and `entityId` is the deployment you just made.
- **Queue:** `https://asset-bundle-registry-abgen.decentraland.org/queues/status` lists every queued scene, per platform.
- **Not** `asset-bundle-registry.decentraland.org` (without `-abgen`): that older registry no longer matches what players get, and can show `pending` for a scene that is ready. Its bundle versions (`v40`s) are a separate series from abgen's (`v1000`s).
- **`/detectabs`** in the in-world chat tints models green (converted) or red (not yet).
- **Reloading the scene does not fetch a new version.** Any player who already loaded it this session, you included, sees the cached one until they fully close Decentraland and re-enter via jump link or `/goto`.
- **Show which build is running.** Before each build, have a script write the commit hash, build time and a dirty-tree flag into a generated module (for example `src/build-stamp.ts`), log it at startup and show it small in a corner of the UI. It tells "my fix didn't work" apart from a cached version or a deploy that never landed. At runtime, `getSceneInformation()`'s `urn` also names the deployed entity.

The desktop preview runs the same conversion locally, so catch conversion issues **before** publishing in its AB panel: **optimize-scene** ("Local Asset Bundle Preview").

## Troubleshooting

`DEPLOY_*` codes: `{baseDir}/references/deploy-cli.md` → *Error codes*.

| Error | Cause | Solution |
| --- | --- | --- |
| "You don't have permission to deploy" | Wallet doesn't own the target LAND/parcels | Verify LAND ownership on the marketplace, or get deployment permissions from the LAND owner |
| "Scene is too large" | Assets exceed parcel size limits | First add all working files to `.dclignore`. Then check triangle count, file sizes and texture counts (**optimize-scene**) |
| Wallet connection fails | Browser popup blocked or MetaMask locked | Allow popups, unlock MetaMask, refresh and try again |
| "Invalid scene.json", or the deploy succeeds but the scene is empty | Missing or malformed fields; `main` doesn't point to compiled output | Checklist item 1; run `npx @dcl/sdk-commands build` first |
| Catalyst rejection | Content violates Decentraland content policies | Review content guidelines at docs.decentraland.org |
| Models broken, missing, black or untextured right after deploy | Conversion not done yet, or textures exceed the conversion cap | `/detectabs`, then the status URL. Textures in 3D models are capped to **1024x1024** during conversion |
| Some players see the old version, others the new | Platforms finish at different times, plus client caching | Once both `windows` and `mac` under `assetBundles` are `complete`, affected players must fully restart Decentraland |
| Publication stuck on Converting | Conversion failed, or the scene is queued behind others | Look for your entity ID in the queue. If not queued and a platform shows `failed`, republish. If it fails again, report the bug with the entity ID |
| Scene looks fine up close but broken from a distance | LOD generation (final publish stage) not done yet | Check the `lods` values in the status endpoint; LODs don't block close-range testing |
| "Scene thumbnail '…' must be a file included in the deployment" (the file plainly exists), "… the file … is repeated" | Letter-case mismatch | *Letter case* |
| "Invalid thumbnail: size … exceeds maximum of 1048576 bytes (1MB)" | Thumbnail over 1 MB | Export JPEG or shrink to 1344x756 |
| "Couldn't fetch content file with hash …" | The entity lists a file the server neither received in this deploy nor already stores. Not a corrupt file: re-saving it only moves the error to the new hash. Seen on a batched upload with 110+ new files; why a file goes missing is not established | Check the hash: `https://peer.decentraland.org/content/available-content?cid=<hash>` (Worlds: `https://worlds-content-server.decentraland.org/available-content?cid=<hash>`). Retry the deploy; if it repeats, report it with the hash and the `sdk-commands` version (**report-sdk-issue**) rather than editing assets |
| `tsc`/deploy build fails on `node_modules/@dcl/js-runtime/sdk.d.ts` importing a script file that no longer exists | The bundler rewrites that file's `~sdk/script-utils` declaration only while the composite has at least one script; removing the last Creator Hub script leaves the old declaration behind | Delete the `declare module '~sdk/script-utils'` block at the end of `sdk.d.ts` (or `rm -rf node_modules/@dcl/js-runtime && npm install`), then build again. Keeping one script in the scene avoids it |

### Genesis City vs Worlds

To deploy to a World, use **deploy-worlds**.

| | Genesis City | Worlds |
| --- | --- | --- |
| **Requirement** | Own LAND parcels | Own DCL NAME or ENS domain |
| **Size limits** | File size and count per parcel block the publish; triangle, entity and other budgets are recommendations (**optimize-scene** → *Scene Limits*) | Storage budget of the World's owner (**deploy-worlds**); same recommendations |
| **Max size** | 100×100 parcels (**sdk-scenes** → *Size cap*) | 100×100 parcels |
| **Visibility** | Shown on the Genesis City map | Listed on Places page (opt-out available) |
| **Sky image** | Up to 1024x512 | Up to 4096x2048 with a `*_skybox` file name (**lighting-environment** → `references/sky-sun-fog.md`) |
| **Deploy target** | Default Catalyst network | `--target-content https://worlds-content-server.decentraland.org` |
| **Best for** | Permanent installations, high-traffic scenes | Testing, personal spaces, events |

## Earning from the published scene

- **Tipping:** set the root-level `creator` wallet address in `scene.json` so visitors can tip the creator in MANA: `{baseDir}/../create-scene/references/scene-json.md` → Fields.
- **Creator Fund:** a published scene can be enrolled for USDC rewards based on the new players, playtime and return visits it generates. The creator opts in from the **Earn** tab in Creator Hub, signing with the wallet that owns the LAND, NAME or World. Program facts, eligibility and the current Season: `{baseDir}/../dcl-gdd/references/funding-and-scope.md` → Creator Fund.
