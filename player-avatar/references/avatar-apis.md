# Avatar APIs Reference

## AvatarShape — Full Fields

Create NPC avatars in your scene. On a player entity the same component restyles that player, and fields apply differently: `{baseDir}/references/scene-wearables.md`.

```typescript
import { AvatarShape } from '@dcl/sdk/ecs'

AvatarShape.create(entity, {
	id: 'npc-0001', // Unique; its last 4 characters show beside the name
	name: 'NPC Name', // Display name
	bodyShape: 'urn:decentraland:off-chain:base-avatars:BaseMale', // or BaseFemale
	wearables: [
		// Catalog URNs, or paths of wearable .glb files shipped in the scene
		'urn:decentraland:off-chain:base-avatars:eyebrows_00',
		'urn:decentraland:off-chain:base-avatars:mouth_00',
		'urn:decentraland:off-chain:base-avatars:eyes_00',
		'urn:decentraland:off-chain:base-avatars:blue_tshirt',
		'urn:decentraland:off-chain:base-avatars:brown_pants',
		'urn:decentraland:off-chain:base-avatars:classic_shoes',
		'urn:decentraland:off-chain:base-avatars:short_hair',
	],
	hairColor: { r: 0.92, g: 0.76, b: 0.62 }, // RGB 0-1
	skinColor: { r: 0.94, g: 0.85, b: 0.6 }, // RGB 0-1
	eyeColor: { r: 0.2, g: 0.4, b: 0.7 }, // RGB 0-1
	expressionTriggerId: '', // built-in emote name OR a scene-emote _emote.glb path
	expressionTriggerTimestamp: 0, // Lamport timestamp; bump to replay the SAME id
	talking: false, // Mouth animation
	emotes: [], // Custom emote URNs
	showOnlyWearables: false, // Mannequin mode (show wearables without body)
})
```

`expressionTriggerId` on an AvatarShape plays either a built-in emote (`'robot'`) or a custom scene emote by `.glb` path (same `_emote.glb` files as `triggerSceneEmote`). Confirmed in test scenes 4,21 and 4,22.

The path is relative to the **project root, exactly as the file sits on disk** — `'assets/animations/sit_emote.glb'`, not `'animations/sit_emote.glb'`. A wrong path is ignored silently (no log, no error). Test scene 4,22 uses `'animations/Snowball_Throw_emote.glb'` only because that folder is at its project root. See **npcs** → "Playing expressions on an AvatarShape NPC".

### Body Shape URNs

- `urn:decentraland:off-chain:base-avatars:BaseMale`
- `urn:decentraland:off-chain:base-avatars:BaseFemale`

### Common Base Wearable URNs

**Face features** (without them the avatar shows the default eyes, eyebrows and mouth; list one of each to choose the face):

- `urn:decentraland:off-chain:base-avatars:eyebrows_00` through `eyebrows_07`
- `urn:decentraland:off-chain:base-avatars:mouth_00` through `mouth_04`
- `urn:decentraland:off-chain:base-avatars:eyes_00` through `eyes_11`

**Hair:**

- `short_hair`, `curly_hair`, `cornrows`, `cool_hair`, `pony_tail`, `standard_hair`, `semi_afro`, `punk`

**Upper body:**

- `blue_tshirt`, `red_tshirt`, `green_tshirt`, `yellow_tshirt`, `f_white_shirt`, `elegant_sweater`, `black_jacket`, `green_hoodie`

**Lower body:**

- `brown_pants`, `f_jeans`, `cargo_shorts`, `jean_shorts`, `grey_joggers`, `oxford_pants`

**Shoes:**

- `classic_shoes`, `sneakers`, `sport_black_shoes`, `bun_shoes`

All base wearable URNs follow the pattern: `urn:decentraland:off-chain:base-avatars:<name>`. An unknown name is skipped, leaving the avatar without that item. Full list: `https://peer.decentraland.org/lambdas/collections/wearables?collectionId=urn:decentraland:off-chain:base-avatars`

### Mannequin Mode

Display wearables without a full avatar body — useful for storefronts:

```typescript
AvatarShape.create(entity, {
	id: 'mannequin-0001',
	name: 'Display',
	wearables: ['urn:decentraland:matic:collections-v2:0x...:0'],
	showOnlyWearables: true,
})
```

## All Anchor Points

```typescript
import { AvatarAnchorPointType } from '@dcl/sdk/ecs'

AvatarAnchorPointType.AAPT_NAME_TAG // Above the head
AvatarAnchorPointType.AAPT_RIGHT_HAND // Right hand
AvatarAnchorPointType.AAPT_LEFT_HAND // Left hand
AvatarAnchorPointType.AAPT_POSITION // [DEPRECATED] root position with an arbitrary offset; parent to engine.PlayerEntity (body-fixed) or engine.CameraEntity (aim) instead
AvatarAnchorPointType.AAPT_HEAD
AvatarAnchorPointType.AAPT_NECK
AvatarAnchorPointType.AAPT_SPINE
AvatarAnchorPointType.AAPT_SPINE1
AvatarAnchorPointType.AAPT_SPINE2
AvatarAnchorPointType.AAPT_HIP
AvatarAnchorPointType.AAPT_LEFT_SHOULDER
AvatarAnchorPointType.AAPT_LEFT_ARM
AvatarAnchorPointType.AAPT_LEFT_FOREARM
AvatarAnchorPointType.AAPT_LEFT_HAND_INDEX
AvatarAnchorPointType.AAPT_RIGHT_SHOULDER
AvatarAnchorPointType.AAPT_RIGHT_ARM
AvatarAnchorPointType.AAPT_RIGHT_FOREARM
AvatarAnchorPointType.AAPT_RIGHT_HAND_INDEX
AvatarAnchorPointType.AAPT_LEFT_UP_LEG
AvatarAnchorPointType.AAPT_LEFT_LEG
AvatarAnchorPointType.AAPT_LEFT_FOOT
AvatarAnchorPointType.AAPT_LEFT_TOE_BASE
AvatarAnchorPointType.AAPT_RIGHT_UP_LEG
AvatarAnchorPointType.AAPT_RIGHT_LEG
AvatarAnchorPointType.AAPT_RIGHT_FOOT
AvatarAnchorPointType.AAPT_RIGHT_TOE_BASE
```

## Built-in Emote Names

For `triggerEmote({ predefinedEmote: '...' })` and for `AvatarShape.expressionTriggerId` (NPCs and copies of the player — see **npcs**). Animated previews of all 32 names, and 45 downloadable `_emote.glb` clips beyond them: `{baseDir}/../avatar-animations/references/animation-catalog.md`.

### Embedded emotes — shipped inside the Explorer

The Explorer ships 21 embedded emotes (sitting, interactions and more; the sitting ones loop). The full list — exact ids and loop flags — lives in one place: **`{baseDir}/../avatar-animations/references/embedded-emotes.md`**. Check it before authoring a custom emote for a pose.

**Social** — not in the embedded asset; resolved as emote urns like any other:
- `wave` — wave hello
- `fistpump` — fist pump
- `robot` — robot dance
- `raiseHand` — raise hand
- `clap` — clap hands
- `money` — money gesture
- `kiss` — blow a kiss
- `tik` — tik dance
- `hammer` — hammer dance
- `tektonik` — tektonik dance
- `dontsee` — cover eyes
- `handsair` — hands in the air
- `shrug` — shrug shoulders
- `disco` — disco dance
- `dab` — dab
- `headexplode` — head explode
- `dance` — dance
- `cry` — cry

## Player Event Callbacks

### Scene Entry/Exit

```typescript
import { onEnterScene, onLeaveScene } from '@dcl/sdk/src/players'

onEnterScene((player) => {
	console.log('Player entered:', player.userId)
})

onLeaveScene((userId) => {
	console.log('Player left:', userId)
})
```

- **Local player: tracked by position** (SDK 7.34.0+). Each tick the helper tests `Transform.get(engine.PlayerEntity)` against the parcels in `scene.json` (read once through `getSceneInformation().metadataJson`): `onEnterScene` fires each time the player steps onto those parcels, `onLeaveScene` each time they step off, so both fire repeatedly in one session. Nothing fires for the local player until the parcels are read; if the metadata has no parcels or gives no answer within 10 s (logs `[players] getSceneInformation did not answer…`), the helper falls back to the component path below.
- **`@dcl/sdk@auth-server` builds older than 7.34 keep the old behaviour**: the local player gets `onEnterScene` once at scene start and never `onLeaveScene` (its `AvatarBase` is never removed). The tag carries the position tracking only once it is rebuilt on 7.34.0+, and a `--save-exact` install stays on the build it got: check the installed `node_modules/@dcl/sdk/package.json` version and reinstall from the tag (**authoritative-server** → Setup).
- **Remote players: tracked by components.** `onEnterScene` fires when an entity gains `PlayerIdentityData` + `AvatarBase`, `onLeaveScene` when its `AvatarBase` is removed.
- **A teleport out of a nearby scene can leave the local player "inside".** The Explorer writes the player's transform to a scene other than the current one only on frames where it changed and only within about 64 m, so a teleport away may never reach the scene and `onLeaveScene` does not fire. Gate anything that must end on exit (timers, a round) on `getPlayer()` position checks too, not on `onLeaveScene` alone.
- The `[DEPRECATED]` observables `onEnterSceneObservable`, `onLeaveSceneObservable`, `onPlayerConnectedObservable` and `onPlayerDisconnectedObservable` (`@dcl/sdk/observables`) are fed by this helper, so they also fire for the local player on every walk in and out.

### Avatar Change Listeners

```typescript
import {
	AvatarEmoteCommand,
	AvatarBase,
	AvatarEquippedData,
	EmoteState,
} from '@dcl/sdk/ecs'

// Written by the Explorer on every player entity (local and remote); read-only for the scene.
// Each entry carries state ES_STARTED / ES_FINISHED / ES_INTERRUPTED.
// `state` is optional in the protocol; absent means STARTED — always apply the ?? default.
// See SKILL.md "Detecting when an emote finishes".
AvatarEmoteCommand.onChange(engine.PlayerEntity, (cmd) => {
	if (cmd) console.log('Emote:', cmd.emoteUrn, 'state:', cmd.state ?? EmoteState.ES_STARTED)
})

// Appearance changed
AvatarBase.onChange(engine.PlayerEntity, (base) => {
	if (base) console.log('Name:', base.name, 'Body:', base.bodyShapeUrn)
})

// Equipment changed
AvatarEquippedData.onChange(engine.PlayerEntity, (equipped) => {
	if (equipped) console.log('Wearables:', equipped.wearableUrns)
})
```

## Voice activity — `AvatarBase.talking`

`PBAvatarBase.talking?: boolean`, written by the engine on every player entity, local and remote. Read-only for the scene.

| Value       | Meaning                                                              |
| ----------- | -------------------------------------------------------------------- |
| `true`      | the player is speaking in voice chat right now                       |
| `false`     | the player is silent                                                 |
| `undefined` | the engine does not report voice activity (e.g. Nearby voice chat off) |

Treat `undefined` as a distinct third state, not as "silent" — a scene that renders a speaking indicator should show nothing rather than a "muted" badge when there is no data.

Poll it per frame across everyone in the scene:

```typescript
import { AvatarBase, engine } from '@dcl/sdk/ecs'

for (const [player] of engine.getEntitiesWith(AvatarBase)) {
	const talking = AvatarBase.getOrNull(player)?.talking // true | false | undefined
}
```

- **`onProfileChanged` does not fire for it.** The SDK compares the `AvatarBase` value with `talking` masked out, so a change to `talking` alone is not a profile change. Watch `AvatarBase` directly (`onChange`, or the per-frame scan above) for voice activity.
- **Not the same as `AvatarShape.talking`**, which is a scene-to-engine flag that draws the green voice bars on a scene-spawned NPC avatar (see **npcs**). `AvatarBase.talking` reports a real player's microphone; `AvatarShape.talking` fakes the indicator on a puppet. They never interact.

### Marking a talking player above their head

Two gotchas make the obvious approach fail, both from the `4,26-avatarbase-talking` QA scene:

- **Parenting to a remote player's entity does not work.** The engine writes that entity's `Transform` for the scene to *read*; a child of it falls back to the scene root and sits at the origin. Attach by address instead:

  ```typescript
  const address = PlayerIdentityData.getOrNull(player)?.address
  if (!address) return // no id yet — an AvatarAttach without avatarId attaches to the LOCAL player
  const anchor = engine.addEntity()
  AvatarAttach.create(anchor, { avatarId: address, anchorPointId: AvatarAnchorPointType.AAPT_NAME_TAG })
  // then parent the Billboard label to `anchor`, not to `player`
  ```

- **Player entity ids are reused.** When a player leaves and another joins, the same entity can come back with a different address. Re-check `PlayerIdentityData.address` each frame and rebuild the marker when it no longer matches the one the marker was built for.

## AvatarModifierType

All values, combinations and the sizing rule: `modifier-areas.md`.

## AvatarLocomotionSettings

```typescript
// Values shown are the CLIENT DEFAULTS — set only the fields you want to change.
AvatarLocomotionSettings.createOrReplace(engine.PlayerEntity, {
	walkSpeed: 1.5, // Control key on desktop
	jogSpeed: 8, // the default movement speed
	runSpeed: 10, // Shift key on desktop
	jumpHeight: 1,
	runJumpHeight: 1.5,
	doubleJumpHeight: 2,
	glidingSpeed: 6, // horizontal speed while gliding
	glidingFallingSpeed: 1, // MAX descent speed while gliding — caps falling only, does not limit upward motion (e.g. lift from a continuous force)
	hardLandingCooldown: 0.75, // seconds before moving again after a high fall
})
```

All fields are `float`; each is optional (omit to keep the client default). Default values (verified against unity-explorer `origin/main` `Explorer/Assets/DCL/Character/CharacterMotion/Settings/CharacterControllerSettings.asset`):

| Field                 | Default | Source field in .asset |
| --------------------- | ------- | ---------------------- |
| `walkSpeed`           | `1.5`   | `WalkSpeed`            |
| `jogSpeed`            | `8`     | `JogSpeed`             |
| `runSpeed`            | `10`    | `RunSpeed`             |
| `jumpHeight`          | `1`     | `JogJumpHeight`        |
| `runJumpHeight`       | `1.5`   | `RunJumpHeight`        |
| `doubleJumpHeight`    | `2`     | `AirJumpHeight`        |
| `glidingSpeed`        | `6`     | `GlideSpeed`           |
| `glidingFallingSpeed` | `1`     | `GlideMaxGravity`      |
| `hardLandingCooldown` | `0.75`  | `LongFallStunTime`     |
