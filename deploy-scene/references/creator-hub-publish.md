# Publishing from the Creator Hub

Quoted strings are the app's English UI. The CLI equivalents are in [`deploy-cli.md`](deploy-cli.md).

## Before the upload

- **Publish saves first.** If saving fails, publishing stops: *"Couldn't save your scene before publishing, so publishing was stopped to avoid deploying older content. {reason}"*.
- **Production build on publish.** Publish runs the scene's own `sdk-commands deploy`, which rebuilds `bin/index.js` with `--production` (minified, no source map, `DEBUG` false) before it collects and sizes the files.
- **Save nothing until the Deploy step shows the size.** The preview keeps running during Publish, and its watcher rewrites `bin/index.js` with a dev bundle when a `.ts`, `.tsx`, `.js`, `.jsx` or `.composite` file is saved anywhere in the project (outside `node_modules`, `dist` and `bin/index.js` itself; `main.composite` counts). If that lands during the production build (type check included), the dev bundle is what ships and `Total Size` counts it. So don't edit code, save in the editor, or let an assistant write files; if the size looks larger than expected, cancel and publish again. After Publish, the next such save brings the preview's dev bundle back.
- **Left-out files show in the editor.** Local Assets greys the models, images and sounds that `.dclignore` leaves out (never code, documents or web pages), and placing one opens *This asset won't be published*, with a button to move or include it. For a model that shows in the editor but not in the preview or the published scene, check for a grey file first.
- **Fresh process per publish.** After `npm install` or an SDK update, publish right away, with no Hub restart.
- **Target picker.** *Publish to LAND* lists only parcels the signed-in wallet can deploy to: owner, approved, update operator, approved-for-all or update manager on the LAND registry, and the estate equivalents. LAND rented out (for the lessor), revoked operators or managers, and approvals on the wrong registry are hidden. The **Owner** / **Collaborator** chip appears only on deployable LAND. The scene deploys to the parcel or World picked there, not to the parcels still in `scene.json`.
- **World details must load.** Otherwise: *"We couldn't load this world's details. Check your connection and try again."* with **Retry**; the flow does not continue as if the World were empty.
- **Size limit.** The Deploy step header reads `Total Size {size} / {limit}`: Genesis City allows **15 MiB per parcel** for the whole scene; a World's limit comes from the worlds server (`/world/:name/limits`) and shows *"Checking limit…"* while it loads (if that request fails, only the total is shown and nothing is blocked). Over the limit the total turns red and **Publish** is disabled. Per-file limits are marked separately. Shrinking a scene: **optimize-scene**, and `.dclignore` in SKILL.md.

## Places-continuity warning

A Places listing (likes, favorites, ranking, scene analytics, Multiplayer Server storage) follows the scene only when a redeploy keeps its identity. Before publishing, the Hub checks and shows **"Your scene will lose its Places listing"** with *What stays with the old listing*: *"Its likes, favorites and position in the Places rankings."*, *"Its scene analytics. The new listing starts from zero."*, *"The data in its Multiplayer Server storage, which may be erased."*

- **Genesis City:** shown when the publish keeps **neither** the base parcel **nor** the set of parcels of the scene already there. Buttons **Go back** / **Publish anyway**. Keep one of the two to keep the listing.
- **Worlds:** shown in the confirmation step (Cancel / Confirm) when the placement overlaps two or more existing scenes, or when a single-scene publish would first remove a World's scenes that the new one does not cover. A listing is kept only when the publish replaces exactly one existing scene; the fix for the second case is to turn on multiple scenes for the World and place the scene over the one it replaces.

**Before proposing a parcel change for a published scene (moving it, growing it), tell the creator which of these it triggers.**

## During the upload

The Deploy step shows a progress bar (*"Preparing the upload..."*, *"Uploading {sent} of {total}"*, *"Batch {completed} of {total} uploaded"*, *"Publishing..."*) and a **Cancel** button (*"Cancelling..."*). A cancelled deploy is not an error and is left out of the deployment history. Cancel and batch progress need `@dcl/sdk` 7.31.0+; on an older SDK: *"Update the SDK of this scene to cancel deployments from here."*

| Message | Meaning |
| --- | --- |
| *"Can't cancel while the previous scenes are being removed. Try again in a moment."* | A single-scene World publish is removing the World's other scenes; cancel is possible once that finishes. |
| *"Couldn't cancel the deployment from here. Quit Creator Hub to stop it."* | The Hub cannot reach the deploy it started. |
| *"Lost track of the deployment, which may still finish. Check the scene in the Manage section before publishing again."* | Progress stopped arriving; check before retrying. |
| *"The deployment did not finish within 60 minutes and may still be running. …"* | The 60-minute deploy timeout; check Manage before publishing again. |

## After the upload

- The dialog waits for asset-bundle conversion (SKILL.md → *Post-Publish: Asset Bundle Conversion*) and offers **Jump In** when it completes. After about 10 minutes with no answer it stops with *"Your scene was uploaded, but the asset bundle service is not responding, so its processing can't be confirmed."* The upload itself succeeded: check the registry or **Manage** rather than republishing.
- The scene's card in the explorer (title, description, thumbnail) is indexed separately and can take a few minutes to catch up. A stale card right after publishing is not a failed deploy.
- The share link and **Jump In** point at the target actually deployed, and after a World publish the Publish menu offers **Republish to <world>** (link forms: SKILL.md → *The link to share after publishing*). The World success step links to the World's Settings.

## Manage: Worlds | LANDs

**Manage** has **Worlds** and **LANDs** tabs, each with All / Published / Not Published filters, Last Updated / Name sort and search.

**World card** ⋮ menu: Jump In, Copy URL, Create Event, View Storage, Unpublish (stream-only Worlds are listed too). The card opens the **World detail page**. Tabs by role: owner **Details / Scenes / Settings / Collaborators**; a World-wide collaborator **Details / Scenes / Settings**; a parcel-only collaborator **Scenes** (their parcels only).

- *Details*: World Name (≤ 50 chars), Description (≤ 140), Categories, Thumbnail (*"PNG or JPG | 1920x1080 (16:9)"*). This is the World metadata of **deploy-worlds** → *World metadata vs scene metadata*.
- *Scenes*: storage used with **Manage Storage**, a read-only Multi-Scene World indicator, a World Map toggle, per-scene Unpublish and Download. **Unpublishing the last scene takes the World offline and deletes its title, description, thumbnail and settings** (the Hub warns).
- *Settings*: Spawn Coordinate, Night/Day Time (skybox; *Auto (Decentraland Time)*), Discoverable in Places, Single Player (*"Live streaming is not supported in single player mode."*), Access (Public / Invitation Only with wallets, communities or CSV import / Password Protected, min 8 chars with 2 numbers).
- *Collaborators*: up to 100, deploy permissions per parcel set, and a **Stream** column.

**LAND card** ("Parcel {x,y}" / "Estate {id}", role tag Owner / Collaborator / Tenant) ⋮ menu: Jump In, Copy URL, Create Event, Transfer. **Transfer is irreversible**; it takes a wallet address or NAME. The **LAND detail page** has **Details / Scenes / Collaborators / Managers**:

- *Details*: Land Name and Description, saved on-chain (a wallet transaction). *Domain Name* links a Decentraland NAME to the LAND: it writes the NAME's contenthash as a redirect to `…/jump?position=x,y`, so `name.dcl.eth.limo` lands on the parcel; a NAME with no resolver takes two transactions (*Set up NAME*, then *Link to LAND*). NAMEs linked the older IPFS way read as not linked.
- *Scenes*: Name / Parcels / Location / Last Updated / Published by, per-row and bulk **Unpublish selected**, and **Download {scene}**, which builds an importable project zip with a `RECOVERY.md` (*"Custom code can't always be recovered from a published scene"*).
- *Collaborators* can publish on this LAND (all parcels, N parcels or custom parcels); *Managers* can publish and manage collaborators on **all** the owner's LAND.
