# Decentraland SDK7 Components Quick Reference

All components are imported from `@dcl/sdk/ecs`.

## Transform & Positioning

| Component | Key Fields | Description |
|-----------|-----------|-------------|
| **Transform** | `position: Vector3`, `rotation: Quaternion`, `scale: Vector3`, `parent?: Entity` | Position, rotation, and scale of an entity. Parent for hierarchy. |

## 3D Rendering

| Component | Key Fields | Description |
|-----------|-----------|-------------|
| **MeshRenderer** | Static methods: `setBox()`, `setSphere()`, `setCylinder(e, radiusBottom?, radiusTop?)`, `setPlane()` | Renders primitive 3D shapes. |
| **MeshCollider** | Static methods: `setBox(e, layers?)`, `setSphere(e, layers?)`, `setPlane(e, layers?)`, `setCylinder(e, radiusBottom?, radiusTop?, layers?)` | Adds collision geometry for physics/pointer events. Default layers `CL_POINTER \| CL_PHYSICS`. The cylinder's layer is the **4th** argument: `ColliderLayer` is a number, so `setCylinder(e, ColliderLayer.CL_CUSTOM1)` compiles and makes a radius-256 cylinder on the default layers. |
| **Material** | Static methods: `setPbrMaterial({ albedoColor, metallic, roughness, texture })`, `setBasicMaterial()` | PBR or unlit material for meshes. |
| **GltfContainer** | `src: string`, `visibleMeshesCollisionMask?`, `invisibleMeshesCollisionMask?` | Loads a .glb/.gltf 3D model file. |
| **GltfContainerLoadingState** | `currentState` | Read-only loading state for GLTF models. |
| **GltfNodeModifiers** | `modifiers: Array<{ path: string, castShadows?: boolean, material?: PBMaterial }>` | Override the material and/or shadow-casting of specific nodes inside a loaded GLTF, addressed by hierarchy `path`. |
| **Billboard** | `billboardMode: BillboardMode`, `targetEntity?: Entity` | Makes entity face the camera (default) or, when `targetEntity` is set, that entity instead. Unset or `engine.CameraEntity` = faces camera. If the target is missing/deleted, reorientation freezes until it exists again. Multiplayer: camera-facing billboards are computed locally per player (each sees it facing them); a `targetEntity` billboard faces the same way for ALL players, since the target position is scene state. |
| **VisibilityComponent** | `visible: boolean` | Show/hide entity without removing it. |
| **NftShape** | `urn: string`, `style?: NftFrameType`, `color?: Color3` | Display an NFT artwork frame. The NFT is identified by `urn`. |
| **TextShape** | `text: string`, `fontSize?: number`, `textColor?: Color4`, `font?: Font`, `fontSrc?: string`, `outlineWidth?: number`, `outlineColor?: Color3`, `shadowColor?: Color3`, `shadowBlur?: number`, `shadowOffsetX?: number`, `shadowOffsetY?: number` | Render 3D text in the scene. Give text a thin contrasting outline (`outlineWidth` ~0.1–0.2 + an `outlineColor` that contrasts the text) so it stays legible against any background. |
| **LightSource** | `type` (`{ $case: 'point' \| 'spot' }`; `innerAngle`/`outerAngle` live inside the `spot` variant), `color?`, `intensity?` (16000), `range?` (-1 = auto), `shadow?: boolean` (false) | Add point or spot lights (no directional type). Set via `LightSource.create(e, { type: LightSource.Type.Spot({ innerAngle, outerAngle }), shadow: true })`. |
| **ParticleSystem** | `rate`, `maxParticles`, `lifetime`, `gravity`, `shape`, `initialColor`, `colorOverTime`, `initialSize`, `texture`, `blendMode`, `loop`, `spriteSheet` | Emit particles (fire, smoke, sparks, snow). Many fields — see the `particle-system` skill for the full list, enums, and presets. Desktop and mobile. |

## Interaction & Input

| Component | Key Fields | Description |
|-----------|-----------|-------------|
| **PointerEvents** | `pointerEvents: Array<{ eventType, interactionType?, eventInfo: { button, hoverText, maxDistance, maxCameraDistance?, showFeedback?, showHighlight?, priority? } }>` | Define clickable/hoverable areas. Use `pointerEventsSystem.onPointerDown()` helper. `maxDistance` (default `10`) is **avatar** distance, not camera distance; `maxCameraDistance` (7.28.0+, unset by default) is the camera-origin check and ORs with it. See `add-interactivity`. |
| **PointerEventsResult** | Read-only | Results of pointer events (which button, hit point). |
| **PointerLock** | `isPointerLocked: boolean` | Whether pointer is locked (first-person mode). |
| **PrimaryPointerInfo** | Read-only: `pointerType`, `screenCoordinates`, `screenDelta`, `worldRayDirection` | Screen coordinates and world ray of the primary pointer. It has no entity field — get the hovered/hit entity from `PointerEventsResult` or a raycast. |
| **InputModifier** | `mode` | Modify input behavior for the entity. |
| **Raycast** | `direction`, `maxDistance`, `queryType`, `continuous`, `collisionMask`, `shape`, `includeWorld` | Cast rays for collision detection. `shape` and `includeWorld` act only on the Bevy web client (**add-interactivity** → `references/input-reference.md` → Raycast Options). |
| **RaycastResult** | Read-only | Results of a raycast (hits, distances). |
| **TriggerArea** | `mesh?: TriggerAreaMeshType` (TAMT_BOX/TAMT_SPHERE), `collisionMask?: number` (default `CL_PLAYER`) | Volume that detects entities matching the mask. Size/pose come from the entity's `Transform`. Use `TriggerArea.setBox(entity)` / `TriggerArea.setSphere(entity)` and subscribe via `triggerAreaEventsSystem.onTriggerEnter/onTriggerExit/onTriggerStay`. |
| **TriggerAreaResult** | Read-only — CRDT result component | Underlying result component for `TriggerArea`. Don't read directly — use `triggerAreaEventsSystem` callbacks (`PBTriggerAreaResult`: `triggeredEntity`, `triggeredEntityPosition`, `triggeredEntityRotation`, `eventType`, `timestamp`, nested `trigger: { entity, layers, position, rotation, scale }`). |

## Animation & Movement

| Component | Key Fields | Description |
|-----------|-----------|-------------|
| **Animator** | `states: Array<{ clip, playing, loop, speed, weight }>` | Play animations embedded in GLTF models. |
| **Tween** | `mode`, `duration`, `easingFunction`, `currentTime`, `playing?` | Animate entity properties over time. `mode` is a discriminated union: `move`, `rotate`, `scale`, `textureMove`, `moveRotateScale`, plus the endless variants `moveContinuous`, `rotateContinuous`, `textureMoveContinuous` (these loop forever — take a speed rather than a `duration`). While a tween plays, the engine updates the entity's `Transform` in real time — `Transform.get(entity)` returns the live mid-tween value. |
| **TweenSequence** | `sequence: Array<{ ... }>`, `loop` | Chain multiple tweens together. On mobile the SDK runs the legs from inside the scene (**animations-tweens** → *Who runs the sequence*). |
| **TweenState** | Read-only | Current state of a tween. |

## Audio & Video

| Component | Key Fields | Description |
|-----------|-----------|-------------|
| **AudioSource** | `audioClipUrl: string`, `playing: boolean`, `loop: boolean`, `volume: number`, `pitch: number` | Play audio clips (.mp3, .ogg, .wav). |
| **AudioStream** | `url: string`, `playing: boolean`, `volume: number`, `spatial?: boolean`, `spatialMinDistance?: number`, `spatialMaxDistance?: number` | Stream audio from a URL. Non-spatial by default; set `spatial: true` to position it in 3D space at the entity. |
| **AudioEvent** | Read-only | Audio playback events. |
| **AudioAnalysis** | `mode: PBAudioAnalysisMode`, `amplitudeGain?`, `bandsGain?`; output: `amplitude`, `band0..band7` | Real-time amplitude + 8-band frequency data from `AudioSource`/`AudioStream`/`VideoPlayer`. Use `AudioAnalysis.createAudioAnalysis(entity)` then `readIntoView`. Desktop: all three sources. Mobile: `AudioSource` only (`AudioStream`/`VideoPlayer` read 0; band values differ by a constant factor). |
| **VideoPlayer** | `src: string`, `playing: boolean`, `loop: boolean`, `volume: number`, `playbackRate: number`, `position?: number`, `spatial?: boolean`, `spatialMinDistance?: number`, `spatialMaxDistance?: number` | Play video on a surface. Requires `Material` with video texture. `position` seeks (seconds); audio is non-spatial unless `spatial: true`. |
| **VideoEvent** | Read-only | Video playback events. |

## Player & Avatar

| Component | Key Fields | Description |
|-----------|-----------|-------------|
| **PlayerIdentityData** | `address: string`, `isGuest: boolean` | Player's wallet address and guest status. |
| **AvatarShape** | `id: string`, `name: string`, `bodyShape`, `wearables` (catalog URNs or scene `.glb` paths), `emotes` | Render an NPC avatar (**npcs**). On a player entity it restyles that player's real avatar, on the writing client only: see `player-avatar` (scene wearables). |
| **AvatarBase** | `skinColor`, `eyesColor`, `hairColor`, `bodyShapeUrn`, `name`, `talking?: boolean` | Base avatar appearance, written by the engine on every player entity. `talking`: `true` speaking in voice chat, `false` silent, `undefined` no voice data. `onProfileChanged` ignores `talking` changes — watch the component. Not `AvatarShape.talking` (**npcs**). See `player-avatar`. |
| **AvatarAttach** | `avatarId: string`, `anchorPointId` | Attach an entity to a player's avatar. |
| **AvatarModifierArea** | `area: Vector3`, `modifiers: Array<AvatarModifierType>` | Modify avatars in an area. Modifiers: `AMT_HIDE_AVATARS` (0), `AMT_DISABLE_PASSPORTS` (1), `AMT_HIDE_NAMETAGS` (2). |
| **AvatarNametag** | `label: string`, `labelColor?`, `backgroundColor?`, `borderColor?` (all `Color3`) | Plate with scene-provided text above an avatar's native nametag (rank/role). Valid only on `engine.PlayerEntity`, a remote player entity, or an entity with `AvatarShape` — other writes are ignored. Client-local, never relayed. Mobile (app 1.16.5+) draws it on the local player and `AvatarShape` NPCs, never on other players. `@dcl/sdk` 7.28.0+. See `player-avatar`. |
| **AvatarEmoteCommand** | `emoteUrn`, `loop` | Read-only. Written by the Explorer to report avatar emote playback to the scene. Appended to every player entity (local and remote). Do NOT use to trigger emotes -- use `triggerEmote`/`triggerSceneEmote` from `~system/RestrictedActions` instead. |
| **AvatarEquippedData** | Read-only: `wearableUrns`, `emoteUrns`, `wearables: { urn, visible? }[]` | The player's profile outfit, never a scene's `AvatarShape` override; `visible` tells which profile items show. See `player-avatar`. |
| **AvatarLocomotionSettings** | `walkSpeed?`, `jogSpeed?`, `runSpeed?`, `jumpHeight?`, `runJumpHeight?`, `hardLandingCooldown?`, `doubleJumpHeight?`, `glidingSpeed?`, `glidingFallingSpeed?` | Override the player's movement speeds and jump/glide behavior (m/s and m). Apply to `engine.PlayerEntity`. All fields optional; engine defaults apply when omitted. Defaults: `walkSpeed` 1.5, `jogSpeed` 8, `runSpeed` 10, `jumpHeight` 1, `runJumpHeight` 1.5, `doubleJumpHeight` 2, `glidingSpeed` 6, `glidingFallingSpeed` 1, `hardLandingCooldown` 0.75 — the `.proto` carries none, but the docs page `creator/sdk7/interactivity/avatars/locomotion.md`, the Creator Hub "Locomotion Settings" smart item, and unity-explorer's `CharacterControllerSettings.asset` all agree on these. Negative values clamp to 0. See `player-avatar/references/avatar-apis.md`. |

## Camera

| Component | Key Fields | Description |
|-----------|-----------|-------------|
| **CameraMode** | `mode: CameraType` | Read-only current camera mode. `CameraType`: `CT_FIRST_PERSON` (0), `CT_THIRD_PERSON` (1), `CT_CINEMATIC` (2 — reported while a `VirtualCamera` drives the view). |
| **CameraModeArea** | `area`, `mode` | Force camera mode in an area. |
| **MainCamera** | `virtualCameraEntity?: Entity` | Activate a `VirtualCamera` by setting this to its entity (use `MainCamera.createOrReplace(engine.CameraEntity, { virtualCameraEntity })`); clear it to return control. Read the live camera pose from `Transform.get(engine.CameraEntity)`. |
| **VirtualCamera** | `lookAtEntity?`, `defaultTransition`, `fov?: number` | Create cinematic camera angles. `fov` (degrees) applies while this camera is active; there is no default, so set it on every camera (**camera-control**). |

## UI Components (React-ECS)

These are the underlying ECS UI components (from `@dcl/sdk/ecs`). You normally don't set them directly — build screen-space UI with the React-ECS **JSX widgets** `UiEntity`, `Label`, `Button`, `Input`, `Dropdown` (imported from `@dcl/sdk/react-ecs`), whose props map onto these components. See the `build-ui` skill. The `onSubmit` / `onChange` below are JSX handler props on those widgets, not data fields of the underlying component.

| Component | Key Fields | Description |
|-----------|-----------|-------------|
| **UiTransform** | `width`, `height`, `positionType`, `flexDirection`, `alignItems`, `justifyContent`, `margin`, `padding`, `position` | Layout and positioning (CSS flexbox-like). |
| **UiText** | `value: string`, `fontSize`, `color`, `textAlign`, `font`, `fontSrc` | Render text in UI. `fontSrc` (a `.ttf` shipped with the scene, or a Google Fonts family name) is covered by the **fonts** skill. |
| **UiBackground** | `color?`, `textureMode?`, `texture?` | Background color or image for UI elements. |
| **UiInput** | `placeholder`, `fontSize`, `color`, `onSubmit` | Text input field. |
| **UiInputResult** | Read-only | Input field value. |
| **UiDropdown** | `options: string[]`, `selectedIndex`, `onChange` | Dropdown selector. |
| **UiDropdownResult** | Read-only | Selected dropdown value. |
| **UiCanvasInformation** | Read-only | Screen dimensions and device pixel ratio. |
| **UiInputBinding** | `actions: InputAction[]` | Bind `InputAction`s to a UI element so they fire while it is touched. Mobile app only; desktop ignores it (**build-ui** → *uiInputBinding*). Used as a React-ECS prop `uiInputBinding={{ actions: [InputAction.IA_JUMP] }}` on `UiEntity`. |

## Touch / Mobile Controls

| Component | Key Fields | Description |
|-----------|-----------|-------------|
| **TouchScreenControls** | `touchInputs: TouchInput[]`, `mainAction?: InputAction`, `hideJoystick: boolean`, `hideCrosshair: boolean` | Customize on-screen touch controls. Written to `engine.RootEntity`. `TouchInput`: `{ inputAction: InputAction, hide: boolean, icon?: TextureUnion }`. Convenience helpers on the extended component: `hideAll()`, `showAll()`, `showDefault()`, `hide(actions)`, `setMainAction(action)`, `hideJoystick()`, `showJoystick()`, `hideCrosshair()`, `showCrosshair()`. On SDK **7.32.0+** scenes start from a **default set** — jump, pointer and primary visible, secondary and actions 3-6 hidden — so `showAll()` (all eight) is not the same as restoring it; `showDefault()` (7.32.0+) is. On 7.26.0–7.31.x all eight show by default and `showDefault()` does not exist (**advanced-input**). |

## System & Runtime

| Component | Key Fields | Description |
|-----------|-----------|-------------|
| **EngineInfo** | Read-only: `tickNumber`, `totalRuntime`, `frameNumber`, `sceneHidden` | Engine timing information. `sceneHidden` is `true` while the Explorer's fullscreen UI (the loading screen) covers the scene — watch for it flipping to `false` to time intros to the loading screen fade-out. See `scene-runtime`. |
| **RealmInfo** | Read-only: `realmName`, `networkId`, `baseUrl` | Current realm/server info. |
| **SkyboxTime** | `fixedTime: number`, `transitionMode?: TransitionMode` | Fix the time of day (seconds since 00:00; 43200 = noon, 86400 = full day). |
| **Skybox** | `skyboxTexture?: string` (image path, equirect 2:1), `skyColors?: { zenith?, horizon?, nadir?, rim? }`, `clouds?: { opacity?, speed?, color? }`, `stars?: { brightness? }` | Mobile: app 1.16.5+. `engine.RootEntity` only, active while the player is in the scene. Sky image, or procedural sky colors, clouds and stars; `skyColors` also set the ambient light, even under a sky image. Colors are `ColorGradient = { keys: { time: 0..1 (time of day), color: Color4 }[] }`. See `lighting-environment`. |
| **Sun** | `color?: ColorGradient`, `visible?: boolean`, `intensity?: number`, `direction?: Vector3` | Mobile: app 1.16.5+. `engine.RootEntity` only, active while the player is in the scene. Tints, scales, fixes the direction of, or hides (discs and lens flare; the light stays) the sun/moon light. See `lighting-environment`. |
| **EnvironmentFog** | `color?: ColorGradient`, `density?: number` | Mobile: app 1.16.5+. `engine.RootEntity` only, active while the player is in the scene. Fog color and exponential `density` (default 0.0005); fog on/off is a player setting. See `lighting-environment`. |
| **AssetLoad** | `assets: string[]` | Pre-request loading of asset files (paths). Loading state is reported separately via `AssetLoadLoadingState`. |
| **AssetLoadLoadingState** | Read-only | Loading state of external assets. |
| **MapPin** | `position: Vector2`, `iconSize: number`, `title: string`, `description: string`, `texture?: TextureUnion` | Place a marker on the world/mini-map at parcel coordinates. |
| **ExplorerUiEventsResult** | Read-only grow-only value set on `engine.RootEntity`: `ui: ExplorerUi`, `timestamp` (scene tick), `requestId`, `event` (oneof `{ $case: 'opened' }` / `{ $case: 'closed' }`) | Lifecycle events of the explorer panels **this scene** opened via `openExplorerUi`; a panel the player opens by hand emits nothing. `get()` returns the 100 most recent entries, not a per-frame delta — drain it with a `timestamp` watermark or `onChange`. See `scene-runtime`. |

## Physics (player forces)

Raw force components — most scenes should use the `Physics.*` helper functions (see the `player-physics` skill) rather than writing these directly.

| Component | Key Fields | Description |
|-----------|-----------|-------------|
| **PhysicsCombinedForce** | `vector?: Vector3`, `vector2?: Vector3` | Continuous force applied to the player each frame. `vector` is a Physics 1 push, `vector2` a Physics 2 push (Bevy web client only): **player-physics** → *Physics 1 and Physics 2 pushes*. |
| **PhysicsCombinedImpulse** | `vector?: Vector3`, `eventId: number`, `vector2?: Vector3` | One-shot impulse applied to the player (`vector2`: Physics 2, as above). Write it through `Physics.applyImpulseToPlayer` (**player-physics**), which increments `eventId` (a monotonic counter that tells impulses apart) and merges same-frame calls. |

## Multiplayer / Networking (from `@dcl/sdk/network`)

Usually managed via the `syncEntity()` / `parentEntity()` helpers — see the `multiplayer-sync` skill. Rarely read directly.

| Component | Key Fields | Description |
|-----------|-----------|-------------|
| **SyncComponents** | `componentIds: number[]` | Marks which components on an entity are synced across peers. Set by `syncEntity()`. |
| **NetworkEntity** | `networkId: number`, `entityId: Entity` | Stable network identity of a synced entity. |
| **NetworkParent** | `networkId: number`, `entityId: Entity` | Network-stable parent link for synced hierarchies. Set by `parentEntity()`. |

## Core-schema (composite / editor)

Imported from `@dcl/sdk/ecs`; in a `.composite` they appear as `core-schema::Name` / `core-schema::Tags`.

| Component | Key Fields | Description |
|-----------|-----------|-------------|
| **Name** | `value: string` | Human-readable entity name. Required for `engine.getEntityOrNullByName()` lookups and for the Creator Hub entity tree. |
| **Tags** | `tags: string[]` | Group entities under shared tags; fetch with `engine.getEntitiesByTag()`. `Tags.add()` / `Tags.remove()` at runtime. |

## Math Types (from `@dcl/sdk/math`)

| Type | Factory | Description |
|------|---------|-------------|
| **Vector3** | `Vector3.create(x, y, z)`, `.Zero()`, `.One()`, `.Up()`, `.Forward()` | 3D position/direction. |
| **Quaternion** | `Quaternion.fromEulerDegrees(x, y, z)`, `.Identity()` | Rotation. |
| **Color4** | `Color4.create(r, g, b, a)`, `.Red()`, `.Blue()`, `.Green()`, `.White()`, `.Black()` | RGBA color (0-1 range). |
| **Color3** | `Color3.create(r, g, b)` | RGB color. |
