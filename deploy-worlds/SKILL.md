---
name: deploy-worlds
description: Deploy a scene to a Decentraland World (DCL NAME or ENS domain). Use for World publishing, the World storage budget or "scene too large", multi-scene Worlds and collaborators, or a World name or description not updating on Places. For Genesis City LAND see deploy-scene.
---

# Deploying to Decentraland Worlds

Worlds are personal 3D spaces not tied to LAND, so a scene's parcels don't depend on LAND ownership. Each scene is still capped at 100×100 parcels (**sdk-scenes** → *Size cap*).

## Requirements

The wallet signing the deployment must own a **Decentraland NAME** (`my-name.dcl.eth`) or an **ENS domain** (`my-name.eth`), or have been granted permission on it via Access Control Lists (ACL).

## Storage Budget

Scenes deployed to Worlds share one storage budget across all Worlds owned by the same wallet, calculated from its holdings:

- Each **Decentraland NAME** owned grants **100 MB** (as well as a World).
- Each **LAND parcel** owned grants an additional **100 MB**.
- Every **2,000 MANA** held in the wallet grants another **100 MB**.
- **ENS-domain Worlds** have a fixed limit of **36 MB** that cannot be expanded. Whitelisted Worlds have a fixed cap too.

Separately, a scene in a World may hold at most 10,000 files, whatever its parcels.

Check usage in the Creator Hub (**Manage** → **Worlds** tab, **View Details →** for a breakdown; a World's **Scenes** tab has **Manage Storage**), or in the **Worlds** tab of the [Builder](https://decentraland.org/builder/worlds).

If the budget is exceeded (e.g. after selling or transferring assets), there is a **48-hour grace period** to free space before Worlds become inaccessible. Regain access by acquiring more MANA/NAMEs/LAND or undeploying scenes.

**An over-budget wallet cannot upload anything.** For a DCL NAME World the server allows each upload the wallet's budget minus everything it has deployed, crediting back only the scenes on the parcels this deploy covers (other scenes in the same World still count), clamped at 0 and capped per scene. An allowance of **0 bytes** refuses every upload, however small, so shrinking the scene cannot help.

**Size the upload before publishing**: run the size pass and the cleanup pass (items 6 and 9) of the **deploy-scene** pre-deployment checklist.

## 1. Configure scene.json

Add a `worldConfiguration` section. `name` must match a NAME or ENS domain the deploying wallet owns or has access to:

```json
{
  "worldConfiguration": {
    "name": "my-name.dcl.eth"
  }
}
```

All Worlds are automatically listed on the [Places page](https://places.decentraland.org). To opt out, add `"placesConfig": { "optOut": true }` inside `worldConfiguration`. Other options (`skyboxConfig`, `miniMapConfig`), `fixedTime` values and precedence: `{baseDir}/../create-scene/references/scene-json.md` → *worldConfiguration* and *Skybox fixed time*. Runtime control (`SkyboxTime`) and the `Skybox`, `Sun` and `EnvironmentFog` components: **lighting-environment**.

**Discovery metadata:** before publishing a listed World, run **deploy-scene**'s metadata checks (title, description, `tags`, thumbnail; pre-deployment checklist and *Thumbnail image*).

## 2. Deploy

`--target-content` is required: with `worldConfiguration` set and no target, `deploy` stops with `DEPLOY_MISSING_TARGET_CONTENT`.

```bash
npx @dcl/sdk-commands deploy --target-content https://worlds-content-server.decentraland.org
```

**Without `--multi-scene` this deletes the World's scenes on other parcels**: see *Multi-Scene Worlds* before deploying to a World that already holds scenes.

The user signs the deployment with their wallet. Large scenes upload in batches, with progress and a cancel option on the linker page (`{baseDir}/../deploy-scene/references/deploy-cli.md`).

**Done when** the output prints `Content uploaded successfully` and `https://decentraland.org/jump?realm=NAME.dcl.eth` shows the new version (fully restart the client first if you loaded the World this session: a scene reload keeps the cached version). Exit 0 alone is not proof: a run whose World-delete prompt gets no input exits 0 with nothing uploaded (`{baseDir}/../deploy-scene/references/deploy-cli.md` → *Worlds: undeploy first*).

Working files listed in `.dclignore` are not uploaded: **deploy-scene** → *.dclignore — Exclude Files from Upload*. The World then goes through asset bundle conversion like any scene: **deploy-scene** → *Post-Publish: Asset Bundle Conversion*.

### Via Creator Hub

1. Open the scene project in Creator Hub and click **Publish** (top-right corner).
2. Select **PUBLISH TO WORLD**, then the NAME or ENS domain. The Deploy step shows `Total Size {size} / {limit}` against that World's limit and disables Publish over it.

No manual production build is needed: **Publish** rebuilds `bin/index.js` with `--production`, as long as no code or `main.composite` is saved while it builds (**deploy-scene** → Using Creator Hub).

**A placement that overlaps two or more of the World's scenes, or a single-scene publish that removes scenes the new one does not cover, starts a new Places listing**; the Hub warns before confirming. Screens, messages and the World detail page: **deploy-scene** → `references/creator-hub-publish.md`.

## 3. Access the World

- **Share with players:** `https://decentraland.org/jump?realm=NAME.dcl.eth`, which works with or without the desktop client. Never generate `/play/...` links (the CLI itself prints a `play.decentraland.org` URL). Desktop deeplinks: **deploy-scene** → *The link to share after publishing*.
- **Browser (Bevy) client:** `https://decentraland.org/bevy-web/?realm=NAME.dcl.eth`
- **From inside Decentraland**, in the chatbox: `/goto NAME.dcl.eth`

## Multi-Scene Worlds

A World can host several independent scenes at different coordinates. It grows and shrinks as scenes are added or removed, and gaps between scenes are filled with environment.

- **Creator Hub:** toggle **Multi-Scene World (advanced)** on the first publish.
- **CLI:** pass `--multi-scene` on **every** deploy to the World:

```bash
npm run deploy -- --multi-scene --target-content https://worlds-content-server.decentraland.org
```

**Without `--multi-scene` the CLI deletes the World's other scenes first.** It lists them and asks `Continue? (y/N)`; `--yes` answers yes, so a scripted `deploy --yes` wipes them. Never answer `y` or pass `--yes` until the user has seen that list and approved deleting those scenes. A deploy cancelled or failed after that removal leaves the World without them (`DEPLOY_CANCELLED_AFTER_UNDEPLOY` when cancelled): deploy again.

After enabling, the World Owner can:

- Publish additional scenes to different parcels of the same World
- Add **Collaborators** with deploy rights (all parcels or specific coordinates). **Collaborators with "All Parcels" access can overwrite any scene in the World**, the owner's included. A collaborator deploys with the normal process and can select only the parcels they have access to
- Manage layout on the World detail page's **Scenes** tab (Manage → Worlds → the World; unpublish scenes, World Map toggle)
- Set a **World Spawn Position** (which parcel players enter on)

## World metadata vs scene metadata

A World and each scene published to it carry **two separate sets** of name, description, and thumbnail. This is the usual cause of "I changed the description and Places still shows the old one".

| | Scene metadata | World metadata |
|---|---|---|
| Stored in | the scene project's `scene.json` | the World itself |
| Edited via | scene settings in the Scene Editor | the World detail page's **Details** tab (Creator Hub → **Manage** → **Worlds**) |
| Uploaded | with the scene, on every publish | only when you edit it there (or as described below) |
| Shown in | the scene | Decentraland Places and the in-world World information |

- **Empty World**: publishing the first scene **fills the World's metadata from the scene's**.
- **Single-scene World**: **every publish overwrites the World's metadata with the scene's**, silently reverting edits made in the Manage tab. Edit the scene's settings instead.
- **Multi-scene World**: the two are **fully independent**. Publishing a scene never changes World metadata, and the Manage tab is the only place to edit it.

## Troubleshooting

| Error | Cause | Solution |
|-------|-------|----------|
| "NAME not found" or "NAME not owned" | The signing wallet doesn't own the NAME/ENS in `worldConfiguration.name` | Verify ownership of the exact NAME at `https://decentraland.org/builder/names` |
| ENS resolution fails | ENS domain not registered or expired | Check ENS registration at `https://app.ens.domains` |
| "Scene too large" / "The deployment is too big. The maximum total size allowed is N bytes" with a non-zero N | Scene exceeds the World storage budget | First add working files to `.dclignore`, then reduce asset sizes. Check the remaining budget (*Storage Budget*) |
| "The deployment is too big. The maximum total size allowed is **0 bytes** for scenes" | The wallet's other deployed scenes already use its whole budget (*Storage Budget*); this scene's size is irrelevant. DCL NAME Worlds only | Free space by undeploying another World or another scene of this one, with the user's approval, or add NAMEs, LAND or MANA. The 48-hour grace period for the wallet's other Worlds has also started |
| Deploy succeeds but world is empty | `main` field misconfigured | Ensure `main` is `"bin/index.js"` and code compiles |
| HTTP 524 during the upload | Cloudflare's origin timeout: the content server did not answer in time. Not a rejection; root cause not established | Check whether the deploy landed (jump URL), then retry |
| The upload returns an HTML page reading "Sorry, you have been blocked" instead of an error message | Cloudflare's managed rules reject an upload that carries script source, such as Python helper scripts shipped with the scene (creator-reported, not confirmed by the platform team) | Add `*.py` and the folder holding the scripts (`/tools/`) to `.dclignore`, then deploy again |
| World not showing on Places | Propagation delay, or opted out via `placesConfig.optOut` | Wait a few minutes after deployment |

## Example scenes

- https://github.com/decentraland/sdk7-test-scenes/tree/main/scenes/3,0-skybox-world-json — a World with a fixed skybox time via `worldConfiguration.skyboxConfig.fixedTime`, read back with `getSceneInformation`.
