# scene.json reference

**In a scene open in the Creator Hub, change these settings through the Creator Hub MCP** (`set_scene_settings`, **creator-hub-mcp**), not by editing the file (spawn points: **creator-hub-mcp** → *RULE — confirm a batch landed on disk*). The tool takes only the fields in its schema and drops the rest silently: `thumbnail`, `creator`, `logsPermissions` and `authoritativeMultiplayer` go through `set_component` on entity `0` or the Hub UI (**creator-hub-mcp** → *Gotchas*).

## Fields

A minimal complete file (`worldConfiguration` only when the scene deploys to a World):

```json
{
  "ecs7": true,
  "runtimeVersion": "7",
  "main": "bin/index.js",
  "display": {
    "title": "Example Scene",
    "description": "A placeholder description",
    "navmapThumbnail": "assets/Images/thumbnail.png"
  },
  "tags": ["art", "social"],
  "scene": { "parcels": ["0,0", "0,1"], "base": "0,0" },
  "worldConfiguration": { "name": "my-name.dcl.eth" }
}
```

| Field | Required | Description |
| --- | --- | --- |
| `ecs7` | Conventional | `true` in SDK7 scenes. The build only validates `runtimeVersion`, but keep it for tooling compatibility |
| `runtimeVersion` | Yes | Must be `"7"` |
| `main` | Yes | Must be `"bin/index.js"`, the compiled output path |
| `display.title` | Recommended | Scene name shown in the map and Places |
| `display.description` | Recommended | Short description for discovery |
| `display.navmapThumbnail` | Recommended | Thumbnail shown in the map modal and teleport confirmation (`.png`/`.jpg`, 16:9). Spec, checks and capture procedure: **deploy-scene** → *Thumbnail image* |
| `tags` | Recommended | Root-level `string[]`: the scene's Places categories (see Tags) |
| `scene.parcels` | Yes | Array of `"x,y"` coordinate strings |
| `scene.base` | Yes | The origin parcel (southwest corner) |
| `spawnPoints` | Optional | Where players appear when entering (see Spawn Points) |
| `requiredPermissions` | Optional | Smart wearables only (see Required Permissions) |
| `allowedMediaHostnames` | Optional | `[LEGACY]`, ignored (see Required Permissions) |
| `skyboxConfig` | Optional | Root-level `{ "fixedTime": number }` (see Skybox fixed time) |
| `featureToggles` | Optional | Enable/disable SDK features (see Feature Toggles) |
| `worldConfiguration` | Optional | World settings (see worldConfiguration) |
| `landscapeTerrain` | Optional | Root-level boolean, default `true`. **Worlds only** (single-scene Worlds; ignored in Genesis City). `false` disables the auto-generated grassland/trees/sea around the scene, for open-water/space settings and to free rendering budget. Also applies in local preview. Creator Hub: a toggle in the Scene Inspector settings and a preview menu option; a scene-level `false` overrides the preview preference |
| `creator` | Optional | Root-level wallet address (`"0x…"`) that receives MANA tips. When set, visitors get a **piggy bank icon** at the top left that opens a tip modal (showing the address's Decentraland NAME if it has one), and the creator gets an in-app notification per tip. Creator Hub: scene Settings → Details → **Creator wallet address** |
| `authoritativeMultiplayer` | Optional | Root-level boolean. `true` enables the scene's headless Multiplayer Server; needs the `@dcl/sdk@auth-server` build, whose sdk-commands adds it when absent. No Creator Hub setting: the Hub keeps the value on open and save, and its preview starts the server when it is `true`. See **authoritative-server** → Setup |
| `logsPermissions` | Optional | Root-level `string[]` of wallet addresses allowed to read the Multiplayer Server's production logs and manage its storage. No Creator Hub setting: write it by hand or with the Creator Hub MCP's `set_component` on entity `0`, which validates, 0x-prefixes and de-duplicates the addresses and omits the key when the list is empty. See **authoritative-server** |

## Tags (scene categories)

The [Places dApp](https://places.decentraland.org) groups places by the root-level `tags`. Max **3** per scene, only from this list:

`"art"`, `"game"`, `"casino"`, `"social"`, `"music"`, `"fashion"`, `"crypto"`, `"education"`, `"shop"`, `"business"`, `"sports"`, `"parkour"`

```json
"tags": ["game", "casino"]
```

## Required Permissions

`requiredPermissions` applies **only to smart wearables**. Scenes (Genesis City and Worlds) and portable experiences run with every permission granted: leave the field out of a scene's `scene.json`; adding it changes nothing.

For a smart wearable, four permissions gate an API. An undeclared one makes the call fail and logs `Fetch API: permission denied` (or `Web Sockets API`, `Web3 API`, `Open External URL`):

| Permission | Gates |
| --- | --- |
| `USE_FETCH` | `fetch` only; `signedFetch` is not gated |
| `USE_WEBSOCKET` | WebSocket connections |
| `USE_WEB3_API` | Every Ethereum RPC sent through `sendAsync`, read-only calls such as `eth_call` included, and `signMessage`. `getUserAccount` is not gated |
| `OPEN_EXTERNAL_LINK` | `openExternalUrl` |

Equip-time prompt, preview behaviour and the rest: **smart-wearables** → Permissions.

**Remove these when you meet them in an existing `scene.json`:** the protocol's `ALLOW_TO_MOVE_PLAYER_INSIDE_SCENE`, `ALLOW_TO_TRIGGER_AVATAR_EMOTE` and `ALLOW_MEDIA_HOSTNAMES`, and `[LEGACY]` `allowedMediaHostnames`. The clients ignore them all: moving the player (`movePlayerTo`), playing emotes (`triggerEmote`, `triggerSceneEmote`), physics forces and external media need no permission anywhere.

## Feature Toggles

```json
"featureToggles": {
  "voiceChat": "enabled",
  "portableExperiences": "enabled"
}
```

Values: `"enabled"`, `"disabled"`; for `portableExperiences` also `"hideUi"`.

`"portableExperiences": "disabled"` also stops visitors' smart wearables while they are in the scene (**smart-wearables** → *Host scenes win*), which suits parkour and race scenes. The client enforces it, so a server that hands out rewards still checks positions.

## Spawn Points

```json
{
	"spawnPoints": [
		{
			"name": "spawn1",
			"default": true,
			"position": { "x": [1, 5], "y": [0, 0], "z": [2, 4] },
			"cameraTarget": { "x": 8, "y": 1, "z": 8 }
		}
	]
}
```

- **All three `position` axes take the same form**: all `[min, max]` ranges (a random point within them) or all single numbers (a fixed spawn, `{ "x": 8, "y": 0, "z": 8 }`). A mix such as `"x": [1, 5], "y": 0` fails validation at build time, and the error does not say why.
- `cameraTarget` orients the player's camera on spawn: point it at the scene's focal area.

## Skybox fixed time

A permanent time of day, no code needed. Two valid locations:

```json
// Genesis City scene — top-level
{ "skyboxConfig": { "fixedTime": 43200 } }

// World — inside worldConfiguration
{ "worldConfiguration": { "name": "my-name.dcl.eth", "skyboxConfig": { "fixedTime": 36000 } } }
```

- Seconds since midnight: `0` midnight, `21600` 6 AM (sunrise), `43200` noon, `64800` 6 PM (sunset), `86400` the maximum. Any value above `86400` is interpreted as midnight.
- Omit `fixedTime` for the dynamic day/night cycle.
- **Precedence:** a `SkyboxTime` component on `engine.RootEntity` at runtime (**lighting-environment**) wins over `worldConfiguration.skyboxConfig.fixedTime`, which wins over top-level `skyboxConfig.fixedTime`.

## worldConfiguration

- `name`: the DCL NAME or ENS domain the World deploys to; the deploying wallet must own it (or have it ACL-granted).
- `placesConfig.optOut`: `true` keeps the World off the Places listing.
- `skyboxConfig.fixedTime` (see Skybox fixed time) and `skyboxConfig.textures` (`string[]`).
- `miniMapConfig`: `visible` / `dataImage` / `estateImage`.
- `[DEPRECATED]` `skybox` and `minimapVisible`; use `skyboxConfig.fixedTime` and `miniMapConfig.visible`.

Deploy steps, multi-scene Worlds and the storage budget: **deploy-worlds**.

## Multi-Parcel Layouts

| Layout | Parcels Array | Use Case |
| --- | --- | --- |
| **Single** | `["0,0"]` | Small games, galleries, single-room experiences |
| **Strip** | `["0,0", "1,0", "2,0"]` | Hallways, racing tracks, linear journeys |
| **L-Shape** | `["0,0", "1,0", "0,1"]` | Corner buildings, split experiences |
| **2x2 Square** | `["0,0", "1,0", "0,1", "1,1"]` | Open plazas, arenas, medium games |
| **3x3 Square** | 9 parcels from `"0,0"` to `"2,2"` | Large games, multi-room buildings |

**Maximum size: 100×100 parcels**, in preview and deploy alike. How to clamp a larger request or an existing oversized scene: **sdk-scenes** → *Size cap*.

**Base parcel:** always set `scene.base` to the southwest (lowest x,y) corner parcel. Mobile apps built before November 2026 drop every parcel more than 50 parcels from the base, so a scene wider than 51 parcels loses its far side on those (**sdk-scenes** → `references/mobile-parity.md`).

**Boundaries:**

- Each parcel is 16m x 16m; a 2x2 scene spans 32m x 32m. The height limit depends on the parcel count in Genesis City (20 m on 1 parcel, 46 m on 4) and is 330 m in Worlds: **optimize-scene** → *Scene Limits*.
- **Always validate entity positions against parcel bounds**: `0 ≤ x ≤ 16*parcelsWide` and `0 ≤ z ≤ 16*parcelsDeep` with the base at the lower-left corner. Any negative X or Z is outside the scene.
- An entity entirely outside the bounds, or above the height limit, is not rendered and no error is shown. A model that straddles the boundary renders the part inside.
- The check uses **world** positions, so a child whose parent is moved out of bounds disappears with it.
- Only listed parcels count: an L-shaped set has "holes" that are out of bounds (example scene: `5,90-scene-bounds-check`).

**Changing parcels in an existing scene:** modifying `scene.parcels` shifts the coordinate bounds for the whole scene, so entities near the current boundary may end up outside (invisible). **Describe the proposed change and confirm with the user before editing this field** (**sdk-scenes** → *Agent Behavioral Guidelines*).
