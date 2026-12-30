# SDK scene examples: useful building blocks

Read one entry when implementing a chosen mechanic or resolving a feasibility gap. For ordinary
design discussion use [scene capabilities](scene-capabilities.md); for reusing known answers use
[platform-fit](../platform-fit.md).

**Finding an example.** Each folder named below, such as `3,2-proximity-interactions`, is a scene at
`https://github.com/decentraland/sdk7-test-scenes/blob/5606ac68816094771e5e3e393d75b433213700f1/scenes/<folder>/`.
The file to read is `src/index.ts` unless another is named.

**What an example proves.** The code was read, not built or played. An entry points to an API and a
pattern, not a finished mechanic; a test's expected result or label is not an observed result.
Ownership, shared state, cancellation, cleanup and target-client checks stay your work. Most packages
declare `^7.24.5`, which proves neither the version that ran nor mobile support; some use
`latest`, `auth-server` or a feature-branch build. Copy the pattern, not the `package.json`. Check code and asset
licenses before copying: no license was found in the repository root.

Choose a game task: [nearby actions and sight](#nearby-actions-and-sight-queries) ·
[object sequences](#move-objects-and-sequence-their-actions) ·
[riding platforms](#riding-moving-platforms) ·
[world labels](#world-labels-and-visible-groups) ·
[loading and client panels](#loading-and-returning-from-client-ui) ·
[view, input and space](#view-input-and-spatial-rules) ·
[objects and characters](#objects-characters-and-expressive-feedback) ·
[UI, media and journeys](#interfaces-media-and-client-journeys) ·
[shared play and progress](#shared-play-progress-and-observation) ·
[assets and performance](#assets-startup-and-focused-performance-work) ·
[further leads](#further-implementation-leads).

## Nearby actions and sight queries

- **Proximity interactions** (a workstation, door or pickup without a precise cursor hit):
  `3,2-proximity-interactions` registers `onProximityDown`, `onProximityEnter` and `onProximityLeave`
  through `pointerEventsSystem`, with distance, priority and feedback options. Implement with
  **add-interactivity**. Decide how overlapping stations choose an action. It uses both `maxDistance`
  and `maxPlayerDistance`; its values and keyboard labels may not suit touch. Proximity is not a shared
  occupancy lock, and an obstacle can still intervene.
- **Raycasts** (a sight check, aimed tool or obstacle probe):
  [raycasting docs](https://docs.decentraland.org/creator/create-a-scene/interactivity/raycasting) describe
  `raycastSystem`; `77,-1-raycast-unit-tests` (`src/raycast.test.ts`) exercises four direction modes with
  empty hit lists. Art without a collider does not block a ray. Choose layers, distance and query
  frequency; continuous queries have a cost. Occlusion, field of view and damage rules are scene logic.

## Move objects and sequence their actions

- **Tweens** (a sliding counter, machine cycle, pickup response): `78,-4-tweens` uses `Tween`,
  `TweenSequence` and continuous modes, including combined move/rotate/scale. A tween changes
  presentation; item collision, ownership and gameplay state need their own rules. For players standing
  on one, see [platforms](#riding-moving-platforms).
- **On mobile** a `TweenSequence` plays with a short pause between legs and at the loop point, so
  never time follow-up logic on summed durations. `tweenSystem.tweenCompleted` fires after each leg there
  but only at the end of the whole sequence on desktop: when logic must follow a leg, start each `Tween`
  yourself instead (**animations-tweens**). Test loops on a phone.
- **GLB animation completion** (a machine back to idle, a one-shot chained into a loop):
  `73,-9-animation-finish` polls `Animator.get()` for a non-looping clip's `playing` going from true to
  false, tracking a stop requested by the scene separately. The
  [animation docs](https://github.com/decentraland/docs/blob/5a25e287f0440486196afa2bb3067608249547a8/creator/sdk7/3d-essentials/3d-model-animations.md)
  scope that automatic feedback to **Desktop**: do not use it as finish detection on every client. The
  flag change can also mean interruption, so define cancellation and missing-asset recovery before
  it awards an outcome. It does not cover player emotes. Its package says `latest`.
- **Pursuit and moving challenges:** `77,-5-tweens-moving-platforms` combines tweens,
  trigger-started journeys, pickups and a separate audio entity that survives pickup removal.
  `79,-4-tween-following-cube` retargets movement and stops near the player. For an NPC routing around
  obstacles use **npc-navigation**.

## Riding moving platforms

A moving deck, lift or rotating floor is a supported design candidate. Keep three questions separate:
carrying the local player, giving everyone the same platform motion, and showing other players
correctly on it.

- **Local riding, desktop:** the Unity client's
  [movement code](https://github.com/decentraland/unity-explorer/blob/acef03b2bdc4a309c4ad7896c9fdb0f1f280cafc/Explorer/Assets/DCL/Character/CharacterMotion/Systems/InterpolateCharacterSystem.cs#L69-L98)
  keeps the avatar in place relative to a platform that moves and rotates (source reading, not a
  tested release).
- **Local riding, mobile:** a follow fix for translation and rotation is
  [merged](https://github.com/decentraland/godot-explorer/pull/3056); which app release ships it was
  not established. Check that when mobile riding matters; it is neither impossible nor confirmed.
- **SDK7 starting point:** `77,-5-tweens-moving-platforms` uses Tween, TweenSequence and TriggerArea
  for horizontal, vertical and waypoint movement. It does not establish shared timing, authority or
  remote-avatar behaviour. The older `decentraland-scenes/moving-platforms` repository is SDK6, not a
  drop-in.
- **Teammates on deck:** smooth remote avatars on a moving or rotating deck are unverified, which does
  not make multiplayer decks impossible. Check with two clients: stand, walk, turn and jump while it
  moves, then join after it has started; watch both views and record client versions.

## World labels and visible groups

- **Billboards and TextShape** (a station label or in-world status): `1,1-billboard-target-entity`
  compares camera-facing cards, axis limits and an explicit target entity; label helpers are in
  `src/labels.ts`. Distance, overlap and line of sight remain design work; plan a fallback for a deleted
  target. This is neither screen-space UI nor a player nametag.
- **Visibility groups** (a completed machine, a clue set, an inactive stage):
  `1,0-visibility-comp-propagation` changes `VisibilityComponent.visible` with `propagateToChildren`.
  Hiding is not deletion, unloading or privacy, and does not stop collisions, actions or logic: keep
  them consistent. The mobile app ignores `propagateToChildren`, so set visibility on each child
  ([mobile parity](../../../sdk-scenes/references/mobile-parity.md)).

## Loading and returning from client UI

- **Asset loading states** (a loading cue, preparing the next room): `88,-12-asset-load` adds audio,
  video, texture and GLB paths to `AssetLoad` and reads `assetLoadLoadingStateSystem`, including an
  invalid path. Handle failure as well as readiness. A loaded asset does not prove that dependent
  entities are ready, playback has started or players are synchronized.
- **Client panels** (open the wardrobe or map, then resume the scene's instructions): use
  `openExplorerUiAndWait()` from `@dcl/sdk/explorer-ui`, **SDK 7.30.0+**
  ([docs](https://github.com/decentraland/docs/blob/5a25e287f0440486196afa2bb3067608249547a8/creator/sdk7/interactivity/event-listeners.md)),
  and handle `closed`, `notOpened` and `timedOut`. `80,-6-explorer-ui-events` shows the lower-level
  route on a prerelease SDK: `openExplorerUi` verdicts (`src/modules/openExplorerUiButtons.ts`) and
  `ExplorerUiEventsResult` (`src/modules/explorerUiEvents.ts`); it expects refusals without a recent user
  gesture and for repeated requests. Check the actual equipment or purchase separately, and keep a
  shared round's clock independent of one player's panel.

## Routes from the complete 75-scene pass

The sections below group the remaining scenes by a game's need.

### View, input and spatial rules

- **Authored and spectator views** (board play, side-view stage, observer): `2,22-virtual-cameras`
  covers static, moving, look-at and timed transitions; `33,20-spectate-mode` adds a yaw/pitch rig,
  player roster, following, zoom and touch controls, with hardcoded coordinates and frame-dependent
  smoothing to adapt. `VirtualCamera`, `MainCamera` and `InputModifier` supply the controls; rigs,
  bounds and cleanup are custom. Neither moves the live avatar or supplies camera collision. A low FOV
  only approximates orthographic framing, and older mobile apps ignore `fov`
  ([mobile parity](../../../sdk-scenes/references/mobile-parity.md)).
- **Aim and controlled input** (repair tool, painting, charging, inspection): `0,5-primary-cursor-info`
  combines pointer screen data, world ray and periodic raycasts; `32,20-virtual-camera-mouse-look`
  clamps yaw/pitch from pointer delta; `31,20-pointer-lock-control` requests lock and observes it.
  Raw locked delta needs the relevant renderer fix and a touch alternative.
  `149,149-synthetic-input-showcase` (`README.md`) has occupancy-derived locks, dwell, charge/release,
  view-angle hysteresis and a bounded paint-dot pool; its Unity MCP input commands are a test
  controller, not a game API, and paint state is local.
- **Prompts and selection distance:** `30,20-pointer-events-feedback` configures highlight, hint text
  and feedback independently; `34,20-pointer-events-distances` separates player, camera and proximity
  distance (prerelease SDK; its LIVE labels are predictions). Check overlapping targets and
  camera/player separation.
- **Directed moves and restrictions** (checkpoint reset, guided entry, cutscene, slow role):
  `10,0-move-to-test`, `11,0-move-player-to-duration` (timed request, result and input lock) and
  `0,1-input-modifier` (walk/run/jump/emote). Release a temporary lock on refusal as well as success;
  the duration scene lacks that. Input locks do not cancel external forces, and a move gives no
  pathfinding or safe landing.
- **Collision layers and bounds** (player-only checkout, delivery sensor): `5,5-collider-layers`
  combines player/main-player/custom masks with triggers and rays. `5,90-scene-bounds-check` moves
  models, labels, avatars and media across an irregular scene edge: reuse its comparison method.
  Both are local tests, not proof of remote-player behaviour.

### Objects, characters and expressive feedback

- **Procedural toys:** `0,0-cube-spawner` uses custom ECS markers, primitives and click colours;
  `0,2-cube-wave-32x32` animates 961 transforms without floor colliders. Add limits and cleanup to
  spawning; neither synchronizes its randomness.
- **Avatar-style NPCs** (greeter, customer, patrol): `4,20-avatar-shape` sets identity, body, colours
  and wearable URNs; `4,19-avatar-shape-movement` uses transforms/tweens and a hand attachment;
  `4,21-avatar-shape-emotes` and `4,22-avatar-shape-scene-emotes` are separate playback routes. The
  player-copy example hardcodes body and colours, needs nonempty emotes and does not copy the whole
  live avatar.
- **Gestures and carrying:** `80,-1-scene-emotes` covers one-shot, looping, masked and stopped
  playback; `88,-13-avatar-masks` combines upper-body animation, hand-parented props and P2P
  `syncEntity`. `100,102-avatar-attach-test` explores anchors but has remote transform and cleanup
  problems: use it to locate an API only. A shared prop needs ownership rules beyond local state.
- **Emote lifecycle:** `4,23-emote-finish` reads `AvatarEmoteCommand` STARTED/FINISHED/INTERRUPTED;
  older clients without state report only a start.
- **Roles and social signals:** `4,24-avatar-nametag` configures plates ([evidence](#nametag-evidence));
  `10,99-avatar-modifier-hide-nametags` and `9,99-modifier-areas` explore exclusion lists, overlapping
  camera areas and pooled volumes. Hiding is local presentation, not identity privacy.
  `4,26-avatarbase-talking` attaches a speaking indicator ([evidence](#voice-activity-evidence)).
- **Materials and light** (selected tool, damaged machine, searchlight): `0,3-texture-movement`
  animates UV offset/tiling (not a conveyor force); `74,-8-gltfnodemodifier` overrides material, video
  texture and shadow casting by node path (names are asset-specific); `0,4-dynamic-lights` varies
  point/spot properties and masks, and does not establish point shadows.
- **Particles:** `0,7-particle-system` offers editable presets ([evidence](#particle-evidence)).
- **Time of day:** `2,0-skybox-scene-json` and `3,0-skybox-world-json` set metadata (`scene.json`);
  `2,1-skybox-sdk-scene-a` and `3,1-skybox-sdk-scene-b` set it at runtime. Their readouts parse
  configuration, not renderer time; local choices do not synchronize a World clock or prove which
  metadata wins.
- **Animator:** `73,-8-animator-tests-shark` shows named clips, weights and simultaneous playback.

### Interfaces, media and client journeys

- **Adaptive HUDs and forms** (orders, dialogue, roster, feedback): `80,-3-ui` and `81,-3-ui-2` show
  input/change/submit, focus removal, dropdowns, scrolling and borders. `76,-10-UiCanvasInformation`
  and `81,-2-ui-screen-inset-area` give dimensions and device/interactable regions per renderer: wait
  for canvas data, and check keyboard, orientation and touch scrolling. A 1920×1080 virtual screen is
  a coordinate choice, not mobile validation. `70,-9-sdk7-ui-backgrounds` covers tint, slicing and
  nine-slice (its avatar portrait uses an unset ID, so it proves nothing). `0,6-ui-zindex-and-opacity`
  compares sibling/renderer z-order and opacity on a fix build; the first release with that fix is not
  established.
- **Custom typography:** formats, version floors and per-client fallback are in
  [fonts](../../../fonts/SKILL.md), with the
  [UI text docs](https://github.com/decentraland/docs/blob/5a25e287f0440486196afa2bb3067608249547a8/creator/sdk7/2d-ui/ui_text.md).
  Check glyph coverage, explicit label dimensions and the redistribution license. `84,-6-font-src`
  (`README.md`) is a historical test harness with a custom serializer.
- **Reactive media:** the
  [audio visualization scene](https://github.com/decentraland/sdk7-test-scenes/blob/22268cdeed4f9b068db58b2c5285ca6930fe267e/scenes/88,-10-audio-visualization/src/index.ts)
  (a later commit than the rest) maps amplitude and eight bands onto objects for an `AudioSource`, a
  progressive MP4 and an HLS stream. Exact beat scoring and shared timing are custom; zeros can mean
  silence or a source that was never read.
- **Sound lifecycle:** `89,-10-audio-source-retrigger-test` (`README.md`) shows that replaying the same
  URL needs both the SDK write and the renderer cursor to work. `89,-11-audio-finish` polls a
  true-to-false edge and records media events; very short, missing, stopped and interrupted clips each
  need recovery.
- **Client actions and portals** (quest hub, optional wearable step): `80,-4-restricted-actions`
  requests native actions, external links and realm changes; `1,2-teleport-hub` adds realm/parcel
  combinations. Realm-targeted teleport needs SDK 7.28, clipboard 7.12
  ([release notes](https://github.com/decentraland/docs/blob/5a25e287f0440486196afa2bb3067608249547a8/creator/sdk7/releases/releases.md));
  local type extensions in old scenes do not define availability. Check refusal and arrival.
- **Portable experiences** (see [their status](dcl-platform-facts.md#portable-experiences-and-smart-wearables)
  first): `8,8-portable-experience` spawns and kills by returned process ID;
  `8,7-portable-experience-hide-ui` and `8,9-portable-experience-disabled` set policy in `scene.json`,
  which is not general Explorer HUD control.

### Shared play, progress and observation

- **Signed requests and player lifecycle:** `66,6-signed-fetch` sends a signed request; the backend
  still validates signature and auth and limits rates, and its green UI does not check HTTP success.
  `6,66-sdk-observables` uses deprecated events: choose the current event APIs and clean up
  subscriptions. `100,100-mannakia-test-scene` has switchable probes for player data, UI, animation and
  message buses, with stale helpers and cleanup gaps: read one probe, do not import the scene. A local
  custom component is not replicated automatically.
- **Authoritative rounds and progress:** clients send intent, never scores (**authoritative-server**). `90,-9-authoritative-server-leaderboard` (`src/server/server.ts`) validates sender and
  proximity, publishes state and writes Storage, but claims lack replay/rate protection and its writes
  are not serialized. `92,-9-authoritative-server-gem-rush` (`src/server/server.ts`) adds
  lobby/active/podium phases, first-valid-claim pickups and round checkpoints, but can lose the current
  round on failure, and cache misses may read Storage during play. Both need the **auth-server branch
  and hosting conditions**. Neither is complete anti-cheat or transactional. Design cold-start and
  reconnect feedback and idempotent saves; a fresh heartbeat shows liveness, not availability.
- **Voluntary playtest feedback:** plan with [player feedback](../player-feedback.md), build with
  **scene-feedback**. The module `0,-1-scene-feedback` (`README.md`) combines consent, question
  groups, client outbox, server messages and CSV Storage, and needs the auth-server branch like the two
  scenes above. A saved acknowledgement confirms server memory before a periodic flush, not durable
  storage; its score/title bonus is local. Response count does not measure enjoyment, and the form need
  not gate the game.

### Assets, startup and focused performance work

- **Asset variants:** `3,33-gltf-container-update` swaps source and visible-mesh collision masks;
  `52,-52-testing-gallery` cycles models, materials and media; `54,-55-Testing-3d-models` references
  morph, rigged and Draco assets (a listed name does not prove format support).
- **Startup and granularity:** `80,-2-main-crdt` (`src/validations.test.ts`) asserts first-tick contents.
  `94,-10-gltf-reuse-vs-merge` (`README.md`) compares repeated files, packed objects, merged geometry
  and burst creation. Reuse, download size, materials, draw calls, instantiate cost and culling are
  separate trade-offs: preloading does not remove instantiation, and merging can lose culling. Its Unity
  Editor measurements are not mobile budgets; compare on the target client.
- **Workload probes:** `73,-2-dbmonster` (`src/ui.tsx`) stresses UI layout.
  `93,-9-authoritative-server-limits-lab` (`README.md`) separates fetch, WebSocket, comms and entity
  workloads in local preview; its defaults are not LAND, mobile or rendering quotas. Keep destructive
  stress workloads out of a normal playtest.

## Focused implementation evidence

### Item simulation evidence

`75,-9-trigger-areas` creates a Cannon world, advances it with a fixed step and copies body positions
into SDK entities (unpinned `cannon` dependencies). It is scene-managed simulation, not a shared
rigid-body service: multiplayer ownership, target-client performance and reuse permission need
checking. Use an authored throw when simpler rules serve the game.

### Nametag evidence

`AvatarNametag` (**SDK 7.28.0+**,
[docs](https://github.com/decentraland/docs/blob/5a25e287f0440486196afa2bb3067608249547a8/creator/sdk7/interactivity/avatars/avatar-nametags.md))
adds a scene-authored label above the player's normal nametag. It does not rename the account or
supply teams.

- **Mobile:** missing on older apps and partial on newer ones
  ([mobile parity](../../../sdk-scenes/references/mobile-parity.md)); consider a scene UI roster or an
  attached text label, and check legibility.
- `4,24-avatar-nametag` labels the player and AvatarShape NPCs; `src/modules/multiplayerRoster.ts`
  assigns labels locally to detected players, not authoritatively.
- The docs say `AMT_HIDE_NAMETAGS` also hides custom plates; the older example expects otherwise. Check
  on the chosen renderer. Per-recipient visibility is not established.

### Lighting evidence

Follow **lighting-environment** (`{baseDir}/../lighting-environment/SKILL.md`), *Light Limits* and
*Mobile light budget*. Author at most 8 lights and 2 shadow-casting lights (the mobile soft limits); the
renderer then shows only the nearest few (desktop: one per parcel, at most 4 per scene, shadows from the
3 nearest spot lights only), and desktop *Low* and mobile *Very Low* show none. Keep every essential cue
readable without scene lights or shadows.

### Particle evidence

Start from the presets (`{baseDir}/../particle-system/references/particle-presets.md`) and
**particle-system** (`{baseDir}/../particle-system/SKILL.md`). Mobile is supported. Particles are visible
only from inside the scene's parcels and are absent from its LOD silhouette. Set size in the emitter, not
`Transform.scale`. Budget per *RULE: Budget particles*: ≤ 8 emitters and `maxParticles` summing to
≤ 1,000 is the cross-platform target; the looser mobile limits are not a design target. A visible effect
communicates state without implementing it.

### Portal permission evidence

The client enforces `requiredPermissions`
([scene metadata](https://github.com/decentraland/docs/blob/5a25e287f0440486196afa2bb3067608249547a8/creator/sdk7/projects/scene-metadata.md))
only for smart wearables, so missing flags in a normal LAND/World example are not a blocker.

### Movement and interaction implementation

- `TouchScreenControls` configures the native joystick, crosshair and action buttons while the player is
  in the scene (visibility, icons, main action). Placement follows the client's layout; no effect on
  desktop/VR ([touch controls](https://docs.decentraland.org/creator/create-a-scene/interactivity/click-events/touch-screen-controls)).
- `InputModifier` restricts movement; `AvatarLocomotionSettings` changes movement parameters;
  `movePlayerTo` requests a local destination; `Physics` applies forces. Writing the live player's
  `Transform` does not move the avatar.
- `TriggerArea` size comes from the entity transform; collision masks choose players or custom-layer
  objects. Select the local player for effects that apply only to them, and derive persistent effects
  from current occupancy, because overlapping zones and teleports can deliver stale exit events
  (**add-interactivity**).

### Voice activity evidence

`AvatarBase.talking` (SDK 7.32.0+; usage in [player-avatar](../../../player-avatar/SKILL.md), example
`4,26-avatarbase-talking`): `undefined` means no reported data, `false` silent, `true` talking. The
[Unity implementation](https://github.com/decentraland/unity-explorer/pull/10462) reports Nearby activity
even when the listener mutes or blocks that speaker, and a disabled feature flag can leave it unset. It
proves neither audibility nor what was said; show the no-data state as such.

## Further implementation leads

These describe client features; none establishes a scene API for native markers or chat messages.

- **Pointing markers:** Unity's
  [`PointAtMarkerSystem`](https://github.com/decentraland/unity-explorer/blob/dev/Explorer/Assets/DCL/Character/CharacterMotion/Systems/PointAtMarkerSystem.cs)
  and [`RemoteHandPointAtSystem`](https://github.com/decentraland/unity-explorer/blob/dev/Explorer/Assets/DCL/Character/CharacterMotion/Systems/RemoteHandPointAtSystem.cs).
  A scene-authored ping is a different implementation.
- **Text chat and translation:** [Friends and chatting](https://docs.decentraland.org/in-world/friends-and-chatting),
  [Unity chat documentation](https://github.com/decentraland/unity-explorer/blob/dev/docs/chat.md).
- **Emote wheel and shortcuts:** [shortcuts and chat commands](https://docs.decentraland.org/in-world/shortcuts-and-chat-commands),
  [mobile controls](https://docs.decentraland.org/mobile-app/controls): player-operated, distinct from
  SDK-triggered actions.
- **Reusable assets:** `add-3d-models/references/model-catalog.md`, the `avatar-animations` catalogs and
  `audio-video` references in [SDK skills](https://github.com/decentraland/sdk-skills). Inspect the entry,
  assets and license before reuse.
