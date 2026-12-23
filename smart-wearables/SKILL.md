---
name: smart-wearables
description: Build a Decentraland smart wearable, a wearable that runs SDK7 code (a portable experience) while equipped. Covers the project layout, the strict `wearable.json` schema behind the Builder's "wearable config file is invalid" error, the 3 MB uncompressed limit, how the preview differs from the published wearable, what other players see (emote props and bone particles yes; scene entities, ParticleSystem and sound no), multiplayer (no MessageBus or Multiplayer Server; third-party server only), the four `requiredPermissions` gates (USE_FETCH, USE_WEBSOCKET, USE_WEB3_API, OPEN_EXTERNAL_LINK) and the equip-time prompt, wearer-only sound, preloading, and pack/upload. Use when the user wants a smart wearable or a wearable with abilities (jetpack, double jump, pet, glide), or hits Builder errors uploading `smart-wearable.zip`. Do NOT use for plain wearables, scene wearables (see player-avatar), ordinary scenes (see create-scene), or spawning portable experiences from a scene (see scene-runtime).
---

# Smart Wearables

A smart wearable is a wearable item plus an SDK7 scene that runs as a **portable experience** for the player who has it equipped, wherever they go. The project is a normal SDK7 project with a `wearable.json`; the code, the wearable GLB(s), a thumbnail and any assets are packed into one zip and uploaded to the Builder.

Related skills:

| Need | Skill |
| --- | --- |
| Drive Blender | **add-3d-models** → `{baseDir}/../add-3d-models/references/blender-authoring.md` |
| Model the wearable GLB itself (base meshes, limits, skinning, export, thumbnail) | **wearables** |
| Author the avatar part of an emote (rig, posing, export, masks) | **avatar-animations** |
| Add props / bone particles to that emote | **avatar-animations** → `{baseDir}/../avatar-animations/references/emote-props.md` |
| `triggerSceneEmote`, `stopEmote`, `AvatarAttach`, `AvatarLocomotionSettings` API | **player-avatar** |
| `Physics.applyImpulseToPlayer` and forces | **player-physics** |
| Held-key polling (`inputSystem.isPressed`) | **advanced-input** |
| HUD (fuel bars, cooldowns) | **build-ui** |
| `AudioSource` | **audio-video** |
| `AssetLoad` preloading | **optimize-scene** → "Asset Preloading" |
| WebSocket / `fetch` to a third-party server (see *Multiplayer* and *Permissions*) | **scene-runtime** |

For any held-key ability, fuel or cooldown, masked emote with props, or wearer-only sound, start from the complete jetpack code: `{baseDir}/references/jetpack-example.md`.

## Project layout

Scaffold with `npx @dcl/sdk-commands init --project smart-wearable` (the Creator Hub cannot create one, but can open and preview an existing one). The toolchain treats a project as a smart wearable because `wearable.json` exists.

| File | Notes |
| --- | --- |
| `wearable.json` | Builder metadata, strict schema (below). |
| `scene.json` | `"isPortableExperience": true`, `"main": "bin/index.js"`. `scene.parcels` is used **only** by the local preview. |
| `thumbnail.png` | 256 × 256 PNG, transparent background (Curation Committee rejects opaque backgrounds). |
| `models/male/*.glb`, `models/female/*.glb` | One GLB per body shape when the shapes differ (they do for any body-hugging wearable). One GLB for both is fine for rigid accessories. |
| `src/index.ts` | `main()` runs when the player equips the wearable. |
| `package.json` | Add `"pack": "sdk-commands pack-smart-wearable"` to `scripts` if missing. |
| `.dclignore` | Same as a scene's. Everything not ignored goes into the zip, and every wearer downloads it: if the wearable's server lives in the same repository, ignore its folders (source, tests, service files) and list the zip (`unzip -l`) before each upload. |

## RULE: `wearable.json` must match the Builder schema exactly

The schema rejects unknown top-level keys (nested objects such as `data` are not strict). Any violation gives the generic **"the wearable config file is invalid"** with no detail.

- Top-level keys allowed: `id`, `name`, `description`, `rarity`, `data`, `mapping`. **Nothing else.** Remove legacy `menuBarIcon`, `model`, `bodyShape`, `collectionAddress`.
- Required: `name`, `data`.
- `description`: **max 64 characters**. The commonest cause of the error; a longer one can be written in the Builder's item editor after upload.
- `rarity`: `unique`, `mythic`, `exotic`, `legendary`, `epic`, `rare`, `uncommon` or `common` (supply of each: **wearables** → *Upload*).
- `id`: a UUID. Generate a fresh one when forking a project (`crypto.randomUUID()` / `uuidgen`).
- `data` requires **all five**: `replaces`, `hides`, `tags`, `representations`, `category`. `replaces`, `hides` and `tags` may be `[]`; `representations` needs at least one entry. Optional: `removesDefaultHiding`, `blockVrmExport`.
- `representations[]`: `bodyShapes` (`urn:decentraland:off-chain:base-avatars:BaseMale` / `…:BaseFemale`), `mainFile`, `contents` (must include `mainFile`; paths relative to the project root), `overrideHides`, `overrideReplaces`. Both body shapes must be covered.
- `category`: `eyebrows`, `eyes`, `facial_hair`, `hair`, `mouth`, `upper_body`, `lower_body`, `feet`, `earring`, `eyewear`, `hat`, `helmet`, `mask`, `tiara`, `top_head`, `skin`, `hands_wear`.

Validating locally with Ajv: the schema uses `$data` references in `representations`, so construct Ajv with `{ $data: true }` or it reports false negatives.

```json
{
  "id": "00000000-0000-4000-8000-000000000000",
  "name": "Example Jetpack",
  "description": "Press F to fly. Hold to climb until the fuel runs dry.",
  "rarity": "mythic",
  "data": {
    "replaces": [], "hides": [], "tags": ["jetpack", "smart"],
    "category": "upper_body",
    "representations": [
      { "bodyShapes": ["urn:decentraland:off-chain:base-avatars:BaseMale"],
        "mainFile": "models/male/suit.glb", "contents": ["models/male/suit.glb"],
        "overrideHides": [], "overrideReplaces": [] },
      { "bodyShapes": ["urn:decentraland:off-chain:base-avatars:BaseFemale"],
        "mainFile": "models/female/suit.glb", "contents": ["models/female/suit.glb"],
        "overrideHides": [], "overrideReplaces": [] }
    ]
  }
}
```

## RULE: Stay under 3 MB uncompressed — measure the files, not the zip

- The Builder rejects a smart wearable whose **unzipped** contents exceed **3 MB** with a "file too big" error.
- After every pack, run `unzip -l smart-wearable.zip` and read the total line. A successful `npm run pack` proves nothing: it only prints a message above **2 MB** and still writes the zip.
- **Creator Hub trap:** the Creator Hub writes `assets/Images/autogenerated-thumbnail.png` (a 1920×1080 screenshot, ~4 MB) and points `scene.json` → `display.navmapThumbnail` at it, when you go **Back** from the editor and before **Publish / Deploy**, re-adding it whenever the field is empty or the file is missing. Add `assets/Images` (or the file) to `.dclignore` and set `navmapThumbnail` to `""`. The `featureToggles`, `spawnPoints`, `skyboxConfig` and `landscapeTerrain` it adds to `scene.json` are harmless.
- Also ignore source folders: `blender/`, `*.blend`, renders, the zip itself.
- Budget killers: PNG textures in GLBs (export JPEG instead, see **wearables**), uncompressed audio (use short `.mp3` loops), unused npm libraries.

## RULE: The preview is not the published wearable

`npm run start` / Creator Hub **Play** runs the code as a **regular scene on the parcels in `scene.json`**, not as a portable experience:

- Everything that requires "the scene the player is in" — physics impulses, input — **stops working when the player walks off those parcels**. Published, it works everywhere. Add a few parcels to `scene.json` if you need room to test.
- The wearable model is **not** equipped on your avatar in preview.
- **The preview grants every permission**, so an undeclared call fails only once published (*Permissions*).
- Use the preview to tune gameplay (impulse feel, emote pose, UI), then **test it equipped before publishing**: upload to the Builder, add to a collection, click **See in Decentraland** (opens on Sepolia; equip it from the backpack). No minting or publishing needed.

## What runs where — who sees what

The code runs **only on the wearer's client**. Design every visible effect around that:

| Effect | Wearer | Other players |
| --- | --- | --- |
| Entities, models, UI, `ParticleSystem`, `AudioSource` created by the code | ✅ | ❌ |
| The wearable model itself | ✅ | ✅ |
| Avatar emote played with `triggerSceneEmote()` / `triggerEmote()` | ✅ | ✅ |
| Props and bone-driven particles inside that emote file | ✅ | ✅ |
| Sound with a `triggerSceneEmote()` clip | ❌ | ❌ |
| Player motion from `Physics` impulses / `AvatarLocomotionSettings` | ✅ | ✅ (it's the avatar's movement) |

- **To show an effect to everyone, put it in an emote as a prop.** Particles must be meshes skinned to animated prop bones: `{baseDir}/../avatar-animations/references/emote-props.md`.
- **One emote serves both body shapes.** If its props must line up with the wearable (flames at the nozzles), give the rigid part the **same offset in both representations**. `Avatar_Spine2` rests at the same place in `AvatarShape_A`, `AvatarShape_B` and `Avatar_File.blend` (head z 1.3516 m), so one set of prop positions then fits both bodies. Pick that offset from the clearance of whichever body sits further back (see **wearables** → rigid parts).
- **Scene emotes play no audio; only Builder-uploaded emotes do.** So no smart-wearable sound can reach others; report it via **report-sdk-issue** if the user needs it.
- **Wearer-only sound:** an entity with `AvatarAttach { anchorPointId: AvatarAnchorPointType.AAPT_POSITION }` (the field is required) plus a looping `AudioSource` with `playing: false`; toggle `playing`.
- **Abilities used while moving → mask the emote.** `triggerSceneEmote({ src, loop: true, mask: AvatarMask.AM_UPPER_BODY })` keeps playing through jumps and falls (a full-body emote is cut by locomotion), props still play, and the mask is replicated to remote players. Stop with `stopEmote({})`. Masked emotes emit no `AvatarEmoteCommand` events on the local player — track state yourself.

## Multiplayer

- **`MessageBus`, `syncEntity` / CRDT sync and the Multiplayer Server (authoritative-server) don't work** in a smart wearable. Each wearer runs an isolated copy of the code, even side by side.
- **Other players see** only the wearer's avatar: its movement (including what `Physics` impulses do to it) and its emotes with their props. **They don't see** entities, sounds, UI or game data (scores, health, fuel, cooldowns, inventory).
- **The only way to share state is a third-party server** over WebSocket or `fetch` (**scene-runtime**): a leaderboard, a game between wearers, other wearers' state. Each client renders it locally, so it stays invisible to players who aren't wearing the wearable.

If the user asks for a multiplayer feature, explain the limitation and offer the third-party server or an emote-based design. Report the gap via **report-sdk-issue** if it blocks them.

## Runtime behaviour of a published smart wearable

- A portable experience is always treated as the **current scene**, so `Physics.applyImpulseToPlayer`, continuous forces and `inputSystem` work anywhere the wearer goes.
- `AvatarAttach` normally requires the player to be inside the scene; for a portable experience that condition always holds [inferred from the above, not tested on a published wearable].
- **Host scenes win.** A scene can set `featureToggles.portableExperiences` to `"disabled"` (wearable code stops while the player is there) or `"hideUi"`. For `AvatarLocomotionSettings`, a scene's value beats the wearable's. Mention this to the user when designing movement abilities — parkour scenes are expected to block them.
- Load order varies: if the player logs in already wearing it, the wearable's code may start before other players/scenes load. Don't assume nearby players exist at `main()`.

## Permissions

A published smart wearable gets only the permissions in `scene.json` → `requiredPermissions` (scenes and other portable experiences get them all). An undeclared call fails and logs `<API>: permission denied` (`Fetch API`, `Web Sockets API`, `Web3 API`, `Open External URL`).

| `requiredPermissions` entry | Gates |
| --- | --- |
| `USE_FETCH` | `fetch` only. `signedFetch` is **not** gated |
| `USE_WEBSOCKET` | WebSocket connections |
| `USE_WEB3_API` | every Ethereum RPC through `sendAsync`, read-only calls such as `eth_call` included, and `signMessage`. `getUserAccount` is not gated |
| `OPEN_EXTERNAL_LINK` | `openExternalUrl` |

```json
"requiredPermissions": ["USE_FETCH", "USE_WEBSOCKET"]
```

- **Authorization prompt.** Equipping from the backpack a wearable that declares any of the four opens an authorization popup. A player who logs in already wearing it is prompted only when it declares `USE_WEB3_API`; a scene change never prompts. Declining keeps the wearable equipped but its code does not run. Declare only what the code uses.
- **Test gated calls through See in Decentraland**: the preview grants everything.
- `ALLOW_TO_MOVE_PLAYER_INSIDE_SCENE`, `ALLOW_TO_TRIGGER_AVATAR_EMOTE` and `ALLOW_MEDIA_HOSTNAMES` are ignored: moving the player, emotes, physics forces and external media need no permission. Remove them from older projects.
- Enforcement above is the desktop Explorer's; the mobile client appears to enforce nothing. Declare what the code uses regardless.

Scene side of the same field: **create-scene** → `references/scene-json.md` → Required Permissions.

## Physics tuning numbers (for movement abilities)

An impulse magnitude **is** the velocity change in m/s, and an upward impulse zeroes a fall first, so a mid-fall thrust doesn't have to fight it. A launch kick of ~6 plus ~0.8 every 0.1 s while held gives a steady ~4–5 m/s climb. Decay, caps and API: **player-physics** → *How far an impulse throws the player*.

## Preloading

Create one `AssetLoad` entity in `main()` listing the emote `.glb` and the sound files (API: **optimize-scene**). Audio goes into the same cache `AudioSource` uses, so the first play is instant. An emote `.glb` is downloaded by the model loader, not the emote loader: preloading removes the download wait, but the emote is still set up on first `triggerSceneEmote`. Register `assetLoadLoadingStateSystem` to log `FINISHED_WITH_ERROR` / `NOT_FOUND`, which catches a wrong path.

## Pack and upload

1. Check before packing: `wearable.json` against its rule above, with a fresh UUID; each GLB within its category limits (**wearables**); `.dclignore` covers `blender/`, `assets/Images` and `*.zip`; `navmapThumbnail` empty; `requiredPermissions` lists exactly what the code uses.
2. `npm run pack` → `smart-wearable.zip`.
3. `unzip -l smart-wearable.zip`: total under 3 MB, no source/Blender files, no autogenerated thumbnail. Make sure the user uploads **this** zip (check its path and size with them if the Builder disagrees).
4. Builder → **Collections** → a collection → **New item** → drop the zip. It's detected as a smart wearable from `wearable.json`.
5. The Builder asks for a **video showcase** (`.mp4`, up to 250 MB; keep it to about 15 s) shown in the marketplace. Tell the user to record one before uploading.
6. In the item editor: check hides/replaces overrides, description, tags.
7. **See in Decentraland** on the collection to test on Sepolia: abilities away from the preview parcels, and every gated call. Then publish the collection (Curation Committee review).

Tell the user which effects only the wearer sees or hears, and that host scenes can disable the wearable.

Docs: [Smart wearables](https://docs.decentraland.org/creator/sdk7/projects/smart-wearables/) · [Uploading smart wearables](https://docs.decentraland.org/creator/wearables-and-emotes/manage-collections/uploading-smart-wearables/) · [Creating wearables](https://docs.decentraland.org/creator/wearables-and-emotes/wearables/creating-wearables/).
