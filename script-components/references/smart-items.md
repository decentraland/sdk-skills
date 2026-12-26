# Script-based Smart Items

Most catalog Smart Items are **`asset-packs::Script` code with `@action`-tagged methods**, not an Actions/Triggers no-code graph.

| Task | Section |
| --- | --- |
| Will this item sync between players? | *Which items sync* |
| Update a placed item, or edit its script safely | *Versions and updating placed items* |
| Configure or script one item | *Health and combat items*, *Admin Tools*, *Invisible blockers*, *Particle System*, *Skybox*, *NPC*, *Item behaviors worth knowing* |
| Write an item of your own | *Reference items to read before writing your own* |

## Anatomy of a Script-based item

- **No `asset-packs::Triggers`.** The behavior is in the `.ts` file the `Script` component points at (`Door.ts`, `Seat.ts`, `Button.ts`, …).
- **The remaining `Actions` are `call_script_method` pointers** that keep the public action names ("Open", "Close", "Sit Here"), so scenes that reference them keep working. Their `jsonPayload` is `{"scriptPath": "{assetPath}/Door.ts", "methodName": "open", "params": {}}`.
- **The Script's params are the configuration UI**; these items have no `inspector::Config` panel.
- **"When X happens" hooks are optional `ActionCallback` params**: `onClick`, `onActivate` / `onDeactivate`, `onReachStart` / `onReachEnd` (the moving-platform family), `onRing` (bell), `onOpen` / `onClose` (the open/closed sign, not the doors). Wire them as in SKILL.md → *ActionCallback parameters*.
- **State lives in `asset-packs::States`**, replicated only when `core-schema::Sync-Components` lists it (`{"componentIds": ["asset-packs::States"]}`). A door creates `States` with `value: ['Open','Closed'], defaultValue: 'Closed'` in `start()`; a chair carries `['Free','Taken']` per sit spot. **Read and write state through `States`, not script instance fields**, or it will not replicate.

## Which items sync

| Syncs between players as placed | Changes only for the player who triggered it |
| --- | --- |
| Doors, trapdoors, chests, levers, Toggle Button, Floor Pressure Button, Button Chest | Colour buttons, Button Pedestal, Ship's Wheel, Click Area |
| Seats and Sit Spot, moving platforms and pads | Signs and signposts, Open/Closed Sign, Text, NFT, Photo Mural |
| Video screens, sirens, Clap Meter, Parrot, Turtle Shell | Bell, Balloons, Bubble, Confetti, Explosion, Fireworks, Game Over, You Win, Square Spiral, Sunny Spinner |
| Health Bar, Zombie, Admin Tools (from their script) | Invisible Wall / Sphere / Dome / Cylinder / Ramp, Wearable Scanner |

For any other item, look for `core-schema::Sync-Components` on the entity or `syncEntity` in its script.

- **A local button on a synced item is still shared**: a Red Button that opens a door runs for the presser only, and the door's `States` carry the result to everyone. On an unsynced target, built-in actions (Set Visibility, Change Collisions, Change Text…) stay with the presser.
- **To share an unsynced item**, the creator adds the **Multiplayer** component to it (**+** menu) and ticks what changes: `States` for the Open/Closed Sign, `VisibilityComponent` for Set Visibility. That writes `Sync-Components` and `Network-Entity`. From code: `syncEntity(entity, [Component.componentId], <enum id>)` (**multiplayer-sync**).

## Items that are not Script-based

**Read the entity before assuming its form.** Placing an item copies its composite and files into the scene, so an outdated copy can still run on `asset-packs::` components (`Counter`, `Triggers`, `asset-packs::AdminTools`, …) or lack what this page describes.

- **No Script at all:** plain props (primitives, invisible blockers, signposts), the ambient music/sound items, the modifier areas, `particle_system`, the screen/media family, `image`, `nft`, `text`, and `camera` (Actions + Config).
- **Still have an `inspector::Config` panel:** the lights (with their Script), the screen/media family, `camera`, `image`, `nft`, `text`, `photo_mural`, `wearable_scanner`.

## Versions and updating placed items

When a scene holds outdated copies, opening it in the Creator Hub shows *"{n} smart items in this scene are outdated."* with **Update**, which lists the items, the copies and what each update would lose. **The creator runs it; no MCP tool does.**

- **Kept:** position, rotation, size, and every setting that differs from the old default and still exists in the new version. Other settings take the new defaults.
- **Lost:** edits to files inside `assets/asset-packs/<item>/` (scripts, models, sounds), and any changed setting or action that the new version dropped. Admin Tools may need configuring again.
- **To edit an item's script, edit a copy, in four steps.** Skipping one breaks the item:
  1. Copy the script to a folder outside `assets/asset-packs/` **under a new file name**. The update matches scripts by file name, so a copy with the old name can be repointed at the item's own.
  2. Copy along the files it loads through `this.src` (sounds, images, models, including the ones named in its params) and the files it imports by relative path, keeping their relative places. `this.src` is the folder of the script's own path.
  3. Point the Script's `path` at the copy.
  4. Set `scriptPath` to the same new path in each of the item's `call_script_method` actions (Open, Close…). The lookup is by exact path: an action left on the old one does nothing in play, and a later update removes it.
- **Sync the new version dropped is removed**, unless the creator added components or actions to the copy: re-check shared behaviour after an update (*Which items sync*).
- One undo restores the scene and the files. Copies inside custom items are skipped. Items whose catalog version is 1 are never offered, however old the copy (Health Bar, Particle System, doors, chests, levers, seats, platforms, video screens and more): place a new one instead.
- Leave `composite.json` and `composite.v<N>.json` in the item's folder: the update compares against them.

## Health and combat items

Placing one copies its folder to `assets/asset-packs/<item_slug>/`. Respawn Pad is a Script too.

- **Composite shape:** `core::GltfContainer` + `asset-packs::Script` (`path: "{assetPath}/Spikes.ts"`, `layout` with params, actions and events) + `asset-packs::Actions` entries of `type: "call_script_method"`. No `inspector::Config`, no `Counter`. **Health Bar** additionally keeps `core::VisibilityComponent` and an `asset-packs::Triggers` that routes `on_damage` → its *Damage* action and `on_heal_player` → *Heal*, so built-in damage/heal actions reach it.
- **Params, actions, events**:

| Item | Params | Actions | `@event` |
| --- | --- | --- | --- |
| Health Bar (`health_bar/HealthBar.ts`) | `maxHealth=100`, `startHealth=100`, `primaryColor='#00FF00'`, `secondaryColor='#FF0000'`, `showBar=true` | `heal`, `damage`, `reset`, `remove` | `damaged`, `healed`, `death` |
| First Aid (`first_aid/FirstAid.ts`) | `healingPoints=100`, `hoverText='Heal'`, `removeOnUse=true` | `heal` | `healed` |
| Spikes (`spikes/Spikes.ts`) | `damagePoints=15`, `radius=5`, `interval=2`, `damageTarget: 'all'\|'player'\|'non_player'='player'`, `sound='spikes.mp3'` | `damage` | none |
| Healing Pad (`healing_pad/HealingPad.ts`) | `healPoints=5`, `interval=0.5`, `sound='heal.mp3'` | `heal` | none |
| Exploding Barrel (`barrel/Barrel.ts`) | `health=30`, `explosionRadius=10`, `explosionDamage=30`, `explosionTarget='all'`, `animation='Animation'`, `removeAfter=1` | `explode` | `exploded` |
| Wooden Fence (`wooden_wall/WoodenWall.ts`) | `health=30`, `hitAnimation='Hit'`, `fallAnimation='Fall'`, `fallSound='fall.mp3'` | `destroy` | `destroyed` |
| Robot Enemy (`robot/Robot.ts`) | `health=30`, `speed=1`, `followDistance=2`, `attackRadius=3`, `attackDamage=10`, `attackInterval=1`, `attackAnimation='Attack'`, `deathAnimation='explode'`, `removeAfter=0.5` | `die` | `death` |
| Sword (`sword/Sword.ts`) | `hoverText='Pick up'`, `radius=3`, `damagePoints=10`, `damageTarget='non_player'`, `cooldown=0.5`, `attackEmote='sword_attack_emote.glb'` | `pickUp`, `attack` | none |

- **Health Bar attaches itself to the player** (`Transform.parent = engine.PlayerEntity` in `start()`): place it, do not parent it by hand. Its value is a synced `Counter`, drawn by the shared `CounterBar` renderer.
- **Script and component items interoperate.** Scripts damage through the shared `damageTargets` registry and `ON_DAMAGE` trigger events from `@dcl/asset-packs`; the built-in `DAMAGE` / `HEAL_PLAYER` actions, `Counter` and `CounterBar` still exist, so a scripted Spikes damages a component-based Health Bar and the reverse.
- Files the scripts play (`sound`, `fallSound`, `attackEmote`) are paths relative to the item's folder ([`script-params.md`](script-params.md) → File params).

## Admin Tools

`admin_toolkit/AdminTools.ts` + `admin_toolkit/AdminPanel.tsx` (+ `assets/` icons). Composite: `asset-packs::Placeholder` (`admin_toolkit.glb`, editor-only cube) + `asset-packs::Script`; no `asset-packs::AdminTools` component and no Config panel.

**Needs `@dcl/sdk` 7.35.1+**: a newly placed Admin Tools fails to build on an older pin (on 7.34.x with `Could not resolve "@dcl/asset-packs/dist/admin-toolkit-ui/panel-api"`). Upgrade per **sdk-scenes** → item 8, from the `auth-server` tag for a Multiplayer Server scene. From `@dcl/sdk` 7.36.0 its video panel reads the stream key, the DCL Cast links and the presentation through `@dcl/sdk/cast` (**audio-video** → DCL Cast).

- **Configuration is the Script params** (nested objects and lists, [`script-params.md`](script-params.md)):
  - `adminPermissions: 'PUBLIC'|'PRIVATE'='PUBLIC'`
  - `authorizedAdminUsers {me, sceneOwners, allowList, adminAllowList: string[] (@format wallet)}`
  - `moderationControl {isEnabled, kickCoordinates {x,y,z}, allowNonOwnersManageAdminAllowList}`
  - `textAnnouncementControl {isEnabled, playSoundOnEachAnnouncement, showAuthorOnEachAnnouncement}`
  - `videoControl {isEnabled, disableVideoPlayersSound, showAuthorOnVideoPlayers, linkAllVideoPlayers, videoPlayers: Array<{entity (@components asset-packs::VideoScreen), customName}>}`
  - `smartItemsControl {isEnabled, linkAllSmartItems, smartItems: Array<{entity (@components asset-packs::Actions), customName, defaultAction (@actionsOf entity)}>}`
  - There is no rewards section.
- **`AdminPanel.tsx` is the editable in-world panel** (plain `@dcl/react-ecs`): add links, tabs or branding there. Tab contents and the backend (moderation, video, smart items, announcements) still come from `@dcl/asset-packs/dist/admin-toolkit-ui/panel-api`.
- The panel mounts on clients only (`isServer` guard), as an extra UI renderer at `zIndex` 1000 (**build-ui** → `references/ui-components.md` → Renderer zIndex). Removing the item unmounts the panel and clears its config.

## Invisible blockers (Wall, Sphere, Dome, Cylinder, Ramp)

Placed today, each is a collider-only model plus an editor placeholder, with no `VisibilityComponent`:

- `core::GltfContainer` → `{assetPath}/<model>_collider.glb` (one `<node>_collider` mesh, positions and indices only) with `visibleMeshesCollisionMask: 0`, `invisibleMeshesCollisionMask: 2` (`CL_PHYSICS`: blocks the player, not clickable).
- `asset-packs::Placeholder` → the visible `{assetPath}/<model>.glb`, drawn only by the editor while the scene is stopped.
- `<model>` per item: Invisible Wall `invisible_box`, Invisible Dome `invisible_semisphere`, Invisible Sphere `invisible_sphere`, Invisible Cylinder `invisible_cylinder`, Invisible Ramp `invisible_ramp`.
- In-world and while the editor scene runs or is paused (viewport **Run** / **Pause**) nothing renders and the shape still blocks the player.

An outdated copy uses a visible model with `VisibilityComponent { visible: false }` instead; it works in game, and the update above replaces it. To make one clickable, add `CL_POINTER` to `invisibleMeshesCollisionMask` (`3`), not to the visible mask.

## Particle System

`core::ParticleSystem` (rate 40, lifetime 2, maxParticles 200, orange fire colours) + `asset-packs::Placeholder` → `{assetPath}/particle_system.glb`, a marker the editor draws while the scene is stopped so the emitter can be selected. A copy without the placeholder still emits; place the item again to get the marker. Component fields: **particle-system**.

## Skybox

`skybox/skybox-controller.ts` (`SkyboxController`, Smart Items → `utils`). Writes `Skybox`, `Sun` and `EnvironmentFog` on `engine.RootEntity` (**lighting-environment** → *Skybox, Sun and EnvironmentFog*). It shows a cloud sphere in the editor only.

- **Needs `@dcl/sdk` 7.32.0+**: on an older scene, a drop opens an **Update SDK** modal, the Creator Hub MCP `place_smart_item` refuses it, and the script builds but only logs the version it needs.
- **Params** (defaults reproduce the regular midday sky):
  - `startEnabled=true`
  - `skyboxTexture` (`@format image`): an equirectangular PNG/JPG twice as wide as tall, centre facing north +Z; cube maps and six-image skyboxes unsupported. Published size and the `_skybox` file name: **lighting-environment** → `references/sky-sun-fog.md` → *Skybox: sky texture*. While set, Star Brightness, Cloud Opacity and Cloud Speed lock
  - `sunIntensity` (0–5, 1); `ambientBrightness` (0–1, 1: darkens sky, clouds and fog together); `starBrightness` (0–20, 4.62); `showSun`
  - `customFog=true` → `fogDensity` (0–1 step 0.0001, 0.0005), `fogColor`
  - `fixSunPosition=false` → `sunHeight` (0–90°, 45), `sunDirection` (0–360°, 135, 0 = north)
  - `customSunColor=false` → `sunColor`; `cloudOpacity` (0–1, 1); `cloudSpeed` (0–0.1, 0.01)
  - `customSkyColors=true` → `cloudColor`, `zenithColor`, `horizonColor`, `horizonGlowColor`, `groundColor`
- **No actions for buttons or triggers.** `enable`, `disable`, `toggle`, `hideClouds`, `showClouds`, `clearFog` and `restoreFog` are public methods: call them from your own script with `callScriptMethod` or `getScriptInstance` (SKILL.md → *Calling other scripts from code*).
- **Several Skybox items**: the one enabled last is in place; disabling it restores the previous enabled one, disabling any other changes nothing. So a script can toggle a day and a night item together, in either order.
- Pitch black: `sunIntensity`, `ambientBrightness` and `starBrightness` at 0. A sky texture also replaces the sky seen over neighbouring parcels from inside the scene.
- It is the worked example for `Color3` params, `@format image`, `@enabledIf` and fine-step sliders ([`script-params.md`](script-params.md)).

## NPC

`npc/Npc.tsx` (`Npc`, Smart Items → `social`, id `0b6f3c61-7a7e-4f4e-9d1e-2f3a8c5e9b14`). A click-to-talk character, the recommended way to give an NPC dialogue; driving it from game code and running code on a line: **npcs** → *Approach 1*. Composite: `core::AvatarShape` (name tag `NPC`, `BaseFemale` body in base wearables; restyle it in the **Avatar Shape (NPC)** panel, **npcs**), the Script, and `Actions` **Talk** (`talk`) / **End conversation** (`endConversation`).

- **Params:** `dialogsFile` (`'dialogs.json'`; a bare name is read from the item's folder through `this.src`, a path starting `assets/` from the scene root), `firstLine` (`'start'`), `speakerName` (`''` = the AvatarShape name tag), `hoverText` (`'Talk'`), `talkDistance` (slider 1–20 step 0.5, `6` m; also the click `maxDistance`), `turnToPlayer` (`true`).
- **`dialogs.json`:** an object of named lines. An unreadable file logs `[Npc] Could not read …` and shows that error in the dialog; an unknown line name logs `[Npc] No line named …` and closes it. Each line has:
  - `text`, then `next` (line shown on **Next**), `options: [{ label, goTo? }]` (an option without `goTo` ends the talk), or `end: true`. With neither `next` nor `options` it ends too (**Close**).
  - optional `animation`: a built-in emote id such as `wave`, or an `_emote.glb` (bare name = item folder), played through `expressionTriggerId` / `expressionTriggerTimestamp`
- **Events (Reactions):** `click`, and `approach` (once each time the player comes within `talkDistance`). Walking more than `talkDistance + 2` m away closes the conversation.
- Avatars have no collider, so `start()` adds a child hit box (0.8 × 1.9 × 0.8 m, `CL_POINTER`). The dialog is a ReactEcs panel (`addUiRenderer(this.entity, …)`, virtual 1920×1080). It works inside a group (world position and rotation).

## Item behaviors worth knowing

- **`teleport`**: a non-empty `world` param does a realm change; otherwise it teleports to `x`/`y` coordinates.
- **`trigger_area_prompt`** (shown as **"Trigger Area"**, id `e9fa0eab-44de-4efe-af77-a71171a1a73f`) is the catalog's only trigger-area item, and Script-based. Read its `TriggerArea.tsx` before writing a detector of your own (SKILL.md → *`@event`*). The `TriggerArea` component itself: **add-interactivity**.
- **Padlock**: `combination` (`1234`), `unlockedEntity`, `unlockedAction` (`'Open'`), `scrambleAgain` (`true`), `scrambleDelay` (`3` s). It can be solved repeatedly by default; turn `scrambleAgain` off for a one-time lock.
- **Social links and buttons** open their link on click, and **Wearable Dispenser** plays its animation and sound on press. None of them offers an action to other items.
- **Seat** (`Seat.ts`): a seat frees itself when the sitter walks more than **1.5 m** away; `sit()` picks the **nearest free** spot; with no spot free the item shows its `takenMessage` (default **"Seat is taken"**). The avatar is moved *before* the sitting emote plays; reversing that order cancels the emote.

## Reference items to read before writing your own

All under `packs/smart_items/assets/` in the creator-hub asset packs.

- **`locomotion_settings`** ("Locomotion Settings", `utils`): nine `Slider<Min,Max,Step>` params with `@param` tooltips; a `start()` that writes a component onto `engine.PlayerEntity` (a **global** effect); two `@action` methods (`apply` re-writes the values, `restoreDefaults` calls `deleteFrom`); and an editor-only `asset-packs::Placeholder` cube so an invisible item can be selected. What it configures: **player-avatar**.

The next three are not verified in-world:

- **`floor_pressure_button/FloorButton.ts`**, a shared multiplayer button: a trigger area the size of its disc. In the default `all players` mode it stays down while *anyone* stands on it, and its On Press / On Release actions run **once**, on the client of the player who caused the change (first on / last off), with a `press()`/`release()` *hold* synced through `asset-packs::States`. `my player` makes it a private per-player button.
- **`water_plane/Water.ts`**: five translucent `MeshRenderer` layers (`MTM_ALPHA_BLEND`; the GLB is an editor-only `Placeholder`). At runtime the script re-fits each layer's ripple `bumpTexture.tiling` from its world scale, so waves keep one size (about 13.5 m per repeat) however large the water is, refits the trigger area and spawns splashes in scene coordinates. In the stopped editor a scaled item looks stretched: judge the water in the preview, and leave the tiling to the script.
- **`lab_stair_platform/PistonPlatform.ts`**: `startState` as a string-literal union (an enum dropdown) and only `States` in Sync-Components, since `update()` replays `Animator`/`AudioSource` from the synced state on every client.

## Preview error after adding the first item

`Component asset-packs::Actions not found` in a running preview, right after adding the scene's first smart item or `asset-packs::Script`, is a bundling defect on `@dcl/sdk` older than 7.30.1, not a component missing from the composite: restart the preview. On 7.30.1+ the next watch rebuild recovers on its own.
