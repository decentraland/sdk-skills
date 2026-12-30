# Scene capabilities: choices for play

Choose a player action and its useful conditions here, then open the named SDK skill to implement it.
These are documentation findings, not playtest results or a complete inventory. Keep each client and
version condition with the finding; reuse and diagnosis follow
[platform-fit](../platform-fit.md#reuse-the-platform-answer-before-researching-it-again). Voice, shared state
and HTN: [capability findings](dcl-capability-links.md). Publishing, identity and services:
[platform facts](dcl-platform-facts.md). Example scenes: [catalogue](sdk-scene-examples.md).

Choose a game task: [view and controls](#choose-a-view-and-control-the-action) ·
[movement and contact](#move-players-move-objects-detect-contact) ·
[readable outcomes](#make-actions-and-outcomes-readable) ·
[carrying and characters](#carry-things-and-create-characters) ·
[sound and video](#use-sound-and-video) · [UI journeys](#ui-journeys-typography-and-reusable-scene-routes) ·
[client differences](#client-differences-and-open-coverage).

## Choose a view and control the action

**Camera** (`camera-control`: `CameraModeArea`, `VirtualCamera`, `MainCamera`;
[docs](https://docs.decentraland.org/creator/create-a-scene/players-and-npcs/camera)). First-person
inspection, an angled kitchen, an isometric-style board, a side-view 2.5D stage or an observer: the scene
can hold first or third person in an area, or author position, rotation, following and field of view.
These are applications of the controls, not genre modes; a side view also needs movement bounds and input
design.

- **Nearly orthographic:** a narrow FOV with a more distant camera over a shallow play area. It is still
  perspective; check framing and depth within the scene's camera bounds. Older mobile apps ignore the FOV
  ([mobile parity](../../../sdk-scenes/references/mobile-parity.md)).
- Only one virtual camera is active. Tilt a vertical view slightly, or movement direction is ambiguous.
  GLTF cameras do not become SDK cameras. Check occlusion, control and touch.

**Touch actions** (`advanced-input`: `TouchScreenControls`;
[docs](https://docs.decentraland.org/creator/create-a-scene/interactivity/click-events/touch-screen-controls)). One nearby
workstation action can change icon between pick up, use and put down. Choose actions that work without
hover, keyboard shortcuts or right-click. The scene can change icons, select a main action or hide native
controls; positions follow the client's layout, and nothing changes on desktop/VR. A custom HUD
(`build-ui`) is another route with its own work.

**Clicks, holds and aiming** (`add-interactivity` for clicks, `advanced-input` for polling and
restrictions). A click can select a station; a hold can drive a repair or charge. Decide how the action
starts, cancels and gives feedback. Mouse aiming needs a touch alternative, and the player can override
pointer capture, so plan recovery.

## Move players, move objects, detect contact

- **Slow areas, guided moments, launch pads** (`player-avatar`, `advanced-input`, `player-physics`;
  [player physics](https://docs.decentraland.org/creator/create-a-scene/players-and-npcs/player-physics)): the scene
  can restrict input, adjust locomotion, move the local player or apply forces. Each has its own control
  and recovery needs; arbitrary character-controller behaviour is not established.
  Tune launch pads, wind and knockback on the default push rules, which every client applies.
- **Player physics is not item physics.** Impulses and forces act on the local player.
  [Colliders](https://docs.decentraland.org/creator/create-a-scene/build-the-space/colliders) block the
  player and give pointer hit shapes; they do not make items bounce. For thrown plates use an authored
  trajectory or a scene-managed simulation ([inspected example](sdk-scene-examples.md#item-simulation-evidence)),
  and design ownership, collision rules, [sharing](dcl-capability-links.md#shared-scene-state) and a
  performance check.
- **Generous targets and zones** (`add-interactivity`; `add-3d-models` for model colliders): a detailed
  model can have a simpler interaction shape. Blocking, selection and zone detection are separate choices;
  animated shapes do not deform their colliders. `TriggerArea` gives enter/stay/exit for players or chosen
  objects: give a thin floor enough detection height, and base persistent effects on current occupancy,
  because overlaps and teleports can leave stale exits. At the scene boundary, `onEnterScene` /
  `onLeaveScene` fire each time a player steps onto or off the parcels (SDK 7.34.0+; a teleport away can
  miss the exit).
- **Nearby actions and sight:** a generous proximity action makes a door or workstation easier to use;
  choose how neighbours compete. A raycast supports aiming, line of sight or an obstacle probe; the game
  defines vision and damage ([routes](sdk-scene-examples.md#nearby-actions-and-sight-queries)).
- **Moving challenges:** authored movement makes a sliding counter, machine cycle, timed crossing or
  follower ([object sequences](sdk-scene-examples.md#move-objects-and-sequence-their-actions)). Contact,
  cancellation and shared ownership are game rules. For riding a deck or lift, read
  [moving platforms](sdk-scene-examples.md#riding-moving-platforms) before researching again.

## Make actions and outcomes readable

- **Scene HUDs** (`build-ui`; [onscreen UI](https://docs.decentraland.org/creator/create-a-scene/ui/onscreen-ui)):
  orders, responses, counters and feedback, adapting to screen size and safe areas. It is not browser DOM or
  exclusive full screen: Explorer UI can appear above it, the player can hide scene UI, and a full-screen
  pointer handler can take input meant for the world. Validate touch targets and overlap with client
  controls on the device.
- **Labels above players:** `AvatarNametag` (SDK **7.28.0+**) shows roles, teams or public status above the
  normal name, without changing the account or team state. The mobile app never draws it on other players: plan a UI
  roster or attached world label. If hiding names matters, check the target renderer
  ([nametag evidence](sdk-scene-examples.md#nametag-evidence)).
- **World labels and groups:** labels keep stations readable; hiding a group can reveal a clue set or a
  finished stage. Hiding does not disable collisions or actions, and on mobile it does not reach a hidden
  parent's children ([route](sdk-scene-examples.md#world-labels-and-visible-groups)).
- **Night, candles and local light** (`lighting-environment`;
  [skybox](https://docs.decentraland.org/creator/create-a-scene/build-the-space/skybox-control),
  [lights](https://docs.decentraland.org/creator/create-a-scene/build-the-space/lights)): relightable safe
  spots, a route cue, a searchlight. Scene time and `SkyboxTime` change global lighting; complete darkness or
  candle-only visibility is not established. Point/spot `LightSource` components illuminate; a lamp inside a
  GLTF or an emissive surface does not. Detection is scene logic, separate from the light.
- **Graphics profiles** can disable lights or shadows: give another readable cue, or record the
  dependency. An emissive cue can remain useful even when dynamic lighting is reduced. Author at most 8
  lights, 2 of them shadow-casting ([lighting evidence](sdk-scene-examples.md#lighting-evidence)).
- **Sky, sun and fog:** `Skybox`, `Sun` and `EnvironmentFog` (SDK 7.32.0+; desktop, and mobile app 1.16.3+)
  set sky colours or an image, sunlight and fog; the Creator Hub's **Skybox** smart item does it without
  code. A sky image shows fine horizon detail only in a World
  ([publishing](dcl-platform-facts.md#publishing-access-and-population)).
- **Materials** (`advanced-rendering`: PBR/unlit, `GltfNodeModifiers`): mark a selected tool or damaged
  machine by changing the whole model or named parts, when the model supports it. Custom shaders and
  post-processing are not established.
- **Particles** (`particle-system`: `ParticleSystem`, presets): a pot boiling over, a machine starting. They
  are visual only, visible only inside the scene's parcels, and supported on mobile. Budget ≤ 8 emitters
  and `maxParticles` summing to ≤ 1,000 ([evidence](sdk-scene-examples.md#particle-evidence)).

## Carry things and create characters

- **Held items and gestures** (`player-avatar`, `avatar-animations`): `AvatarAttach` and upper-body emotes let
  a player carry a visible package while moving, so teammates recognize the task. Full-body interruption
  rules do not apply to every masked animation. The attachment is not an inventory, ownership transfer or
  shared state; design grip, pickup/drop states and cross-client presentation.
- **Talking NPCs** (**npcs**): a greeter or guide that only talks needs no code; the Creator Hub's NPC Smart
  Item gives click-to-talk with branching answers in a `dialogs.json`. The game still defines customer or
  enemy logic.
- **Bodies:** an `AvatarShape` or a GLB. Player emotes, AvatarShape expressions and GLB Animator clips are
  different playback paths; check the limits on custom looping and upper-body masks for AvatarShape before
  an animation-dependent design.
- **Planned behaviour** (patrol, notice, chase, search, give up): [HTN finding](dcl-capability-links.md#htn-bots-and-reusable-logic),
  implemented with **htn-npcs**. Its sample NPCs run per client, so a shared enemy needs a synced owner.
- **Movement:** authored waypoints or direct following suit an open space. For obstacles, floors or a
  changing layout use **npc-navigation** and its
  [Ground Navigation Lab recipes](https://docs.decentraland.org/creator/tutorials-and-examples/gameplay-interaction/ground-navigation-lab);
  check layout, body clearance and client. For a shared NPC choose who owns movement
  ([server-owned recipe](https://github.com/decentraland/sdk7-test-scenes/blob/main/scenes/95,-11-ground-navigation/docs/authoritative-navigation.md)).
  Some older patterns use legacy networking: use the maintained shared-state route for new work.

## Use sound and video

- **Audio cues and media surfaces** (`audio-video`: `AudioSource`, `AudioStream`, `VideoPlayer`): an
  off-screen warning, a machine rhythm, an instruction screen. Spatial sound does not stay inside a room, so
  volume or activation by distance may be needed. Formats, host access and loading matter, and a sequence
  waiting on a finish event needs recovery when media fails.
- **Audio-reactive play** (`audio-analysis`): `AudioAnalysis` gives amplitude and frequency bands of a scene
  track; exact beats or rhythm scoring need game logic. It never reads the microphone or words. Desktop
  analyses `AudioSource` and `VideoPlayer` soundtracks (progressive files and HLS); mobile only
  `AudioSource`, and a stream or video visualizer stays at zero (`{baseDir}/../sdk-scenes/references/mobile-parity.md`).
  Silence and an unread source both give zeros. Provide a readable alternative when play must work without
  audio. Speaking indicators are a [separate finding](dcl-capability-links.md#voice-and-communication).

## UI journeys, typography and reusable scene routes

- **Themed typography** (**fonts**): `fontSrc` needs SDK **7.31.0+** and a usable fallback font. A `.ttf`
  shipped with the scene shows on Desktop, mobile app 1.16.2+ and Bevy web; a Google Fonts family name shows
  on mobile and Bevy web only, Desktop draws the fallback. Plan glyph coverage, readable dimensions and
  redistribution rights. Supplied icon art helps a symbol read consistently across clients.
- **Continue after a client panel closes:** invite the player to open the backpack or map, then restore the
  next instruction with `openExplorerUiAndWait()` (SDK **7.30.0+**). Plan for refusal and timeout; closing a
  panel proves no purchase or equipment change ([route](sdk-scene-examples.md#loading-and-returning-from-client-ui)).
- **Portals and take-away links:** `teleportTo` can target a parcel in a named realm or World (SDK
  **7.28.0+**); clipboard (SDK **7.12.0+**) can carry a link or session code. Request, refusal and arrival are
  different states, and a portal transfers no inventory or progress
  ([route](sdk-scene-examples.md#interfaces-media-and-client-journeys),
  [permissions](sdk-scene-examples.md#portal-permission-evidence)).
- **Ready cues and feedback:** a loading state explains why a room is not ready; match readiness to the asset
  the action needs ([loading](sdk-scene-examples.md#loading-and-returning-from-client-ui)). A voluntary
  question after a round can locate confusion; let it serve the study, not gate play
  ([feedback](sdk-scene-examples.md#shared-play-progress-and-observation)).

## Client differences and open coverage

**Mobile:** a tap on the world does not click what it touches under the player's camera, proximity enter
and leave never fire, and YouTube/Google Drive video URLs do not play. Check the interaction in
[mobile parity](../../../sdk-scenes/references/mobile-parity.md) and the
[official gap list](https://docs.decentraland.org/creator/create-a-scene/plan/missing-features).
These limit an interaction, not a genre, and a feature missing from the list is not proof of support.

Needs a focused lookup when relevant: custom shaders/post-processing beyond the documented overrides;
budgets for the chosen particle or physics effect on the target client; Bevy/VR animation parity
(`avatar-animations`); scene access to native location markers, chat or translation, which client features
alone do not establish ([further leads](sdk-scene-examples.md#further-implementation-leads)).
