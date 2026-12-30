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

`expressionTriggerId` on an AvatarShape plays either a built-in emote (`'robot'`) or a custom scene emote by `.glb` path (same `_emote.glb` files as `triggerSceneEmote`). The path is relative to the **project root, exactly as the file sits on disk** (`'assets/animations/sit_emote.glb'`); a wrong path is ignored silently. See **npcs** → "Playing expressions on an AvatarShape NPC".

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
	emotes: [], // required by the type
	showOnlyWearables: true,
})
```

## All Anchor Points

`AvatarAnchorPointType` from `@dcl/sdk/ecs`:

- Head and torso: `AAPT_NAME_TAG` (above the head), `AAPT_HEAD`, `AAPT_NECK`, `AAPT_SPINE`, `AAPT_SPINE1`, `AAPT_SPINE2`, `AAPT_HIP`
- Left arm: `AAPT_LEFT_SHOULDER`, `AAPT_LEFT_ARM`, `AAPT_LEFT_FOREARM`, `AAPT_LEFT_HAND`, `AAPT_LEFT_HAND_INDEX`
- Right arm: `AAPT_RIGHT_SHOULDER`, `AAPT_RIGHT_ARM`, `AAPT_RIGHT_FOREARM`, `AAPT_RIGHT_HAND`, `AAPT_RIGHT_HAND_INDEX`
- Left leg: `AAPT_LEFT_UP_LEG`, `AAPT_LEFT_LEG`, `AAPT_LEFT_FOOT`, `AAPT_LEFT_TOE_BASE`
- Right leg: `AAPT_RIGHT_UP_LEG`, `AAPT_RIGHT_LEG`, `AAPT_RIGHT_FOOT`, `AAPT_RIGHT_TOE_BASE`
- `AAPT_POSITION` [DEPRECATED]: root position with an arbitrary offset; parent to `engine.PlayerEntity` (body-fixed) or `engine.CameraEntity` (aim) instead

## Built-in Emote Names

For `triggerEmote({ predefinedEmote })` and `AvatarShape.expressionTriggerId`: ids, loop flags and previews are in `{baseDir}/../avatar-animations/references/animation-catalog.md`.

## Player Event Callbacks

### Scene Entry/Exit

```typescript
import { onEnterScene, onLeaveScene } from '@dcl/sdk/src/players'

onEnterScene((player) => console.log('Player entered:', player.userId))
onLeaveScene((userId) => console.log('Player left:', userId))
```

- **Local player: tracked by position** (SDK 7.34.0+). Each tick the helper tests `Transform.get(engine.PlayerEntity)` against the parcels in `scene.json` (read once through `getSceneInformation().metadataJson`): `onEnterScene` fires each time the player steps onto those parcels, `onLeaveScene` each time they step off, so both fire repeatedly in one session. Nothing fires for the local player until the parcels are read; if the metadata has no parcels or gives no answer within 10 s (logs `[players] getSceneInformation did not answer…`), the helper falls back to the component path below.
- **`@dcl/sdk@auth-server` builds older than 7.34 keep the old behaviour**: the local player gets `onEnterScene` once at scene start and never `onLeaveScene` (its `AvatarBase` is never removed). The tag carries the position tracking only once it is rebuilt on 7.34.0+, and a `--save-exact` install stays on the build it got: check the installed `node_modules/@dcl/sdk/package.json` version and reinstall from the tag (**authoritative-server** → Setup).
- **Remote players: tracked by components.** `onEnterScene` fires when an entity gains `PlayerIdentityData` + `AvatarBase`, `onLeaveScene` when its `AvatarBase` is removed.
- **A teleport out of a nearby scene can leave the local player "inside".** The Explorer writes the player's transform to a scene other than the current one only on frames where it changed and only within about 64 m, so a teleport away may never reach the scene and `onLeaveScene` does not fire. Gate anything that must end on exit (timers, a round) on `getPlayer()` position checks too, not on `onLeaveScene` alone.
- The `[DEPRECATED]` observables `onEnterSceneObservable`, `onLeaveSceneObservable`, `onPlayerConnectedObservable` and `onPlayerDisconnectedObservable` (`@dcl/sdk/observables`) are fed by this helper, so they also fire for the local player on every walk in and out.

### Avatar Change Listeners

```typescript
import { engine, AvatarBase, AvatarEquippedData } from '@dcl/sdk/ecs'

// Appearance changed
AvatarBase.onChange(engine.PlayerEntity, (base) => {
	if (base) console.log('Name:', base.name, 'Body:', base.bodyShapeUrn)
})

// Equipment changed
AvatarEquippedData.onChange(engine.PlayerEntity, (equipped) => {
	if (equipped) console.log('Wearables:', equipped.wearableUrns)
})
```

Pass a remote player's entity to watch someone else. Emote playback: `emotes.md` → *Detecting when an emote finishes*.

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

- **`onProfileChanged` does not fire for it.** The SDK compares the `AvatarBase` value with `talking` masked out; watch `AvatarBase` directly (`onChange`, or the per-frame scan above) for voice activity.
- **Not the same as `AvatarShape.talking`**, which is a scene-to-engine flag that draws the green voice bars on a scene-spawned NPC avatar (**npcs**).

### Marking a talking player above their head

Two gotchas make the obvious approach fail (example: `4,26-avatarbase-talking`):

- **Parenting to a remote player's entity does not work.** The engine writes that entity's `Transform` for the scene to *read*; a child of it falls back to the scene root and sits at the origin. Attach by address instead:

  ```typescript
  const address = PlayerIdentityData.getOrNull(player)?.address
  if (!address) return // no id yet — an AvatarAttach without avatarId attaches to the LOCAL player
  const anchor = engine.addEntity()
  AvatarAttach.create(anchor, { avatarId: address, anchorPointId: AvatarAnchorPointType.AAPT_NAME_TAG })
  // then parent the Billboard label to `anchor`, not to `player`
  ```

- **Player entity ids are reused.** When a player leaves and another joins, the same entity can come back with a different address. Re-check `PlayerIdentityData.address` each frame and rebuild the marker when it no longer matches the one the marker was built for.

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

All fields are `float`; each is optional (omit to keep the client default).
