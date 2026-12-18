---
name: deploy-worlds
description: Deploy a scene to a Decentraland World (DCL NAME or ENS domain). Use for World publishing, the World storage budget or "scene too large", multi-scene Worlds and collaborators, or a World name or description not updating on Places. For Genesis City LAND see deploy-scene.
---

# Deploying to Decentraland Worlds

Worlds are personal 3D spaces not tied to LAND, so a scene's parcels don't depend on LAND ownership. Each scene is still capped at 100×100 parcels (**sdk-scenes** → *Size cap*). Worlds are automatically listed on the Places page.

## Requirements

To publish to a World, the user must own either:
- A **Decentraland NAME** (e.g., `my-name.dcl.eth`)
- An **ENS domain** (e.g., `my-name.eth`)

The wallet signing the deployment must own the NAME, or have been granted permission via Access Control Lists (ACL).

## Storage Budget

Scenes deployed to Worlds count against a storage budget shared across all Worlds owned by the same wallet. The budget is calculated dynamically from the wallet's holdings:

- Each **Decentraland NAME** owned grants **100 MB** (as well as a World).
- Each **LAND parcel** owned grants an additional **100 MB**.
- Every **2,000 MANA** held in the wallet grants another **100 MB**.
- **ENS-domain Worlds** have a fixed limit of **36 MB** that cannot be expanded.

The budget can be distributed across multiple Worlds however the user likes. Check usage in the **Manage** section of the Creator Hub (**Worlds** tab, **View Details →** for a breakdown; a World's **Scenes** tab has **Manage Storage**), or in the **Worlds** tab of the [Builder](https://decentraland.org/builder/worlds).

If the budget is exceeded (e.g. after selling/transferring assets), there is a **48-hour grace period** to free space before Worlds become inaccessible. Regain access by acquiring more MANA/NAMEs/LAND or undeploying scenes.

For a DCL NAME World the server sizes each upload as the wallet's budget minus everything it has deployed, crediting back only the scenes on the parcels this deploy covers — other scenes in the same World still count — clamped at 0 and capped per scene (worlds-content-server `limits-manager`). An over-budget wallet therefore gets an allowance of **0 bytes** and refuses every upload, however small — see Troubleshooting. Other ENS names (36 MB) and whitelisted Worlds have a fixed cap instead, independent of the wallet.

**Size the upload before publishing**, not after: run the size pass and the cleanup pass (items 6 and 9) in the **deploy-scene** pre-deployment checklist (heavy GLBs with embedded 2048 px texture maps are the usual surprise, and the project's `bin/index.js` is a dev build several MB larger than the minified bundle the CLI `deploy` uploads; the Creator Hub uploads it as it is, so build for production first, see *Via Creator Hub*).

## 1. Configure scene.json

Add a `worldConfiguration` section to `scene.json`:

```json
{
  "worldConfiguration": {
    "name": "my-name.dcl.eth"
  }
}
```

The `name` field must match a Decentraland NAME or ENS domain owned by the deploying wallet.

### Opt out of Places listing

All Worlds are automatically listed on the [Places page](https://places.decentraland.org). To opt out:

```json
{
  "worldConfiguration": {
    "name": "my-name.dcl.eth",
    "placesConfig": {
      "optOut": true
    }
  }
}
```

### Discovery metadata

A World is listed on Places unless opted out, so before publishing run **deploy-scene**'s metadata checks (title, description, `tags`, thumbnail; pre-deployment checklist and *Thumbnail image*). Fill in what you can infer from the scene and ask the user only for the rest. Category list: `{baseDir}/../create-scene/references/scene-json.md` → Tags.

## 2. Deploy

Deploy with the CLI. `--target-content` is required: with `worldConfiguration` set and no target, `deploy` stops with `DEPLOY_MISSING_TARGET_CONTENT`.

```bash
npx @dcl/sdk-commands deploy --target-content https://worlds-content-server.decentraland.org
```

This prompts the user to sign the deployment with their wallet; validations then accept or reject the scene. Large scenes upload in batches, with progress and a cancel option on the linker page (`{baseDir}/../deploy-scene/references/deploy-cli.md`). Done when the output prints `Content uploaded successfully` and `https://decentraland.org/jump?realm=NAME.dcl.eth` shows the new version; exit 0 alone is not proof, since a run whose World-delete prompt gets no input exits 0 with nothing uploaded (`{baseDir}/../deploy-scene/references/deploy-cli.md` → *Worlds: undeploy first*) (fully restart the client first if you loaded the World this session: a scene reload keeps the cached version).

Files matched by `.dclignore` (at the project root) are excluded from the upload — keep working files like Blender sources, concept art, and markdown docs listed there so the World stays light. See the `.dclignore` section in the **deploy-scene** skill.

### Via Creator Hub

1. Open the scene project in Creator Hub
2. Click the **Publish** button (top-right corner)
3. Select **PUBLISH TO WORLD**
4. Choose which NAME or ENS domain to publish to; the Deploy step shows `Total Size {size} / {limit}` against that World's limit and disables Publish over it.

No manual production build is needed: **Publish** rebuilds `bin/index.js` with `--production` before uploading, so the size shown is the production bundle's, as long as no code or `main.composite` is saved while it builds (**deploy-scene** → Using Creator Hub).

A placement that overlaps two or more of the World's scenes, or a single-scene publish that removes scenes the new one does not cover, starts a new Places listing; the Hub warns before confirming. Screens, messages and the World detail page: **deploy-scene** → `references/creator-hub-publish.md`.

## 3. Access the World

A successful deploy prints `Content uploaded successfully` with a `play.decentraland.org` URL for the World.

**The link to share with players is the web `/jump` link**, which works whether or not they have the desktop client installed:

```
https://decentraland.org/jump?realm=NAME.dcl.eth
```

Generate `/jump` links, never `/play/...`. Desktop deeplinks and the Genesis City form: **deploy-scene** → *The link to share after publishing*. Browser (Bevy) client: `https://decentraland.zone/bevy-web?realm=NAME.dcl.eth`.

From inside Decentraland, use the chatbox command:
```
/goto NAME.dcl.eth
```

## Full scene.json Example

```json
{
  "ecs7": true,
  "runtimeVersion": "7",
  "display": {
    "title": "My World",
    "description": "A personal 3D space",
    "navmapThumbnail": "assets/Images/thumbnail.png"
  },
  "tags": ["social"],
  "scene": {
    "parcels": ["0,0"],
    "base": "0,0"
  },
  "main": "bin/index.js",
  "worldConfiguration": {
    "name": "my-name.dcl.eth"
  }
}
```

## World Configuration Options

Beyond `name` and `placesConfig`, `worldConfiguration` takes `skyboxConfig` (fixed time of day, skybox textures) and `miniMapConfig`. Fields, `fixedTime` values and precedence: `{baseDir}/../create-scene/references/scene-json.md` → *worldConfiguration* and *Skybox fixed time*. Runtime control (`SkyboxTime`) and the `Skybox`, `Sun` and `EnvironmentFog` components (custom sky texture, sky colors, sun, fog): **lighting-environment**. A World keeps a `Skybox` sky image at up to 4096x2048 when its file name ends in `_skybox` (Genesis City: 1024x512): **lighting-environment** → `references/sky-sun-fog.md` → *Skybox: sky texture*.

## Multi-Scene Worlds

A World can host multiple independent scenes, each at different coordinates. The World grows and shrinks dynamically as scenes are added or removed, and gaps between scenes are filled with environment.

**Enable via Creator Hub:** When publishing, toggle **Multi-Scene World (advanced)** on the first publish.

**Deploy via CLI:**
```bash
npm run deploy -- --multi-scene --target-content https://worlds-content-server.decentraland.org
```

**Without `--multi-scene` the CLI deletes the World's other scenes first.** When the World has scenes on parcels this deploy doesn't cover, it lists them and asks `Continue? (y/N)`; `--yes` answers yes, so a scripted `deploy --yes` wipes them. Pass `--multi-scene` for every deploy to a multi-scene World. A deploy cancelled or failed after that removal leaves the World without them (`DEPLOY_CANCELLED_AFTER_UNDEPLOY` when cancelled): deploy again.

After enabling, the World Owner can:
- Publish additional scenes to different parcels of the same World
- Add **Collaborators** with deploy rights (all parcels or specific coordinates)
- Manage layout on the World detail page's **Scenes** tab (Manage → Worlds → the World; unpublish scenes, World Map toggle)
- Set a **World Spawn Position** (which parcel players enter on)

**Collaborator note:** Collaborators with "All Parcels" access can overwrite any scene in the World, including those published by the owner.

To deploy as a collaborator, use the normal `deploy` process — the publishing flow will let you select only the parcels you have access to.

## Post-Publish Conversion

Worlds go through the same asset bundle conversion as Genesis City scenes: **deploy-scene** → *Post-Publish: Asset Bundle Conversion*.

## World metadata vs scene metadata

A World and each scene published to it carry **two separate sets** of name, description, and thumbnail. Getting this wrong is the usual cause of "I changed the description and Places still shows the old one".

| | Scene metadata | World metadata |
|---|---|---|
| Stored in | the scene project's `scene.json` | the World itself |
| Edited via | scene settings in the Scene Editor | the World detail page's **Details** tab (Creator Hub → **Manage** → **Worlds**) |
| Uploaded | with the scene, on every publish | only when you edit it there (or as described below) |
| Shown in | the scene | Decentraland Places and the in-world World information |

How they interact depends on how many scenes the World holds:

- **Empty World** — publishing the first scene **fills the World's metadata from the scene's**.
- **Single-scene World** — **every publish overwrites the World's metadata with the scene's.** So edits made in the Manage tab are silently reverted on the next publish; edit the scene's settings instead. In practice you can ignore World metadata entirely here.
- **Multi-scene World** — the two are **fully independent**. Publishing a scene never changes World metadata, and the Manage tab is the only place to edit it.

## Troubleshooting

| Error | Cause | Solution |
|-------|-------|----------|
| "NAME not found" or "NAME not owned" | The wallet signing the deployment doesn't own the NAME/ENS in `worldConfiguration.name` | Verify NAME ownership at `https://builder.decentraland.org/names`. The wallet used for signing must own the exact NAME |
| ENS resolution fails | ENS domain not registered or expired | Check ENS registration at `https://app.ens.domains` |
| "Scene too large" / "The deployment is too big. The maximum total size allowed is N bytes" with a non-zero N | Scene exceeds the World storage budget (see **Storage Budget** above) | First add all working files (Blender/FBX sources, concept art, docs) to `.dclignore` at the project root so they aren't uploaded — see the `.dclignore` section in **deploy-scene**. Then reduce asset sizes. Check remaining budget in the Creator Hub **Manage** tab or the Builder **Worlds** tab |
| "The deployment is too big. The maximum total size allowed is **0 bytes** for scenes" | The wallet's deployed Worlds — everything except the scenes this deploy replaces — already use its whole budget, so the remaining allowance is 0: this scene's size is irrelevant and shrinking it cannot help (observed 2026-11: budget ~944 MB, Worlds using ~1,035 MB, every upload refused). DCL NAME Worlds only; other ENS and whitelisted Worlds have a fixed cap | Check usage in the Creator Hub **Manage** tab or the Builder **Worlds** tab, then free space by undeploying another World or another scene of this one (the owner undeployed a 266 MB World and the next deploy went through), or add NAMEs, LAND or MANA. Being over budget also starts the 48-hour grace period for the wallet's other Worlds |
| Deploy succeeds but world is empty | `main` field misconfigured | Ensure `main` is `"bin/index.js"` and code compiles |
| HTTP 524 during the upload | Cloudflare's origin timeout: the content server did not answer in time. Not a rejection (observed 2026-11 on a large World deploy; root cause not established) | Check whether the deploy landed (jump URL), then retry; a later retry succeeded |
| The upload returns an HTML page reading "Sorry, you have been blocked" instead of an error message | Cloudflare's managed rules in front of the content server reject an upload that carries script source: here, Python helper scripts shipped with the scene (creator-reported on a World deploy, 2026-09; not confirmed by the platform team) | Add `*.py` and the folder holding the scripts (`/tools/`) to `.dclignore`, then deploy again |
| World not showing on Places | Propagation delay | Wait a few minutes after deployment. If opted out via `placesConfig.optOut`, it won't appear |

## Example scenes

- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/3,0-skybox-world-json — a World scene setting a fixed skybox time via `worldConfiguration.skyboxConfig.fixedTime`, and reading it back with `getSceneInformation`.
