---
name: player-avatar
description: "The live player in a Decentraland scene. Use when the user wants to read player position or profile, fetch avatar appearance for off-scene addresses (parcel owners, NFT holders), dress the player in scene wearables (a costume, uniform or outfit from .glb files in the scene, or catalog items) or change their skin, hair or eye color or body shape while in the scene, read equipped wearables and which ones are visible, trigger emotes, seat the player on a chair or bench, attach items to players/avatar (cosmetic vs held gameplay items), show a custom label plate above a player's or NPC's nametag (AvatarNametag), hide avatars or disable passports in zones (AvatarModifierArea), adjust locomotion speed, teleport the player (movePlayerTo), or listen for scene entry/exit. Do NOT use for NPC characters (see npcs), modeling a wearable GLB (see wearables), wallet/blockchain checks (see nft-blockchain), freezing player movement (see advanced-input for InputModifier), or camera mode (see camera-control)."
---

# Player and Avatar System in Decentraland

| Task | Read |
|------|------|
| Emote that fails silently, emote events, rapid triggers, upper-body masks, crouch or sneak | `{baseDir}/references/emotes.md` |
| Turn the avatar in place, swap geometry where the player stands | `{baseDir}/references/teleporting.md` |
| Seat the player on a chair, bench or stool | `{baseDir}/references/seating.md` |
| Dress or recolor the player, read visible wearables | `{baseDir}/references/scene-wearables.md` |
| Nametag plate fields, label edge cases, multiplayer roster | `{baseDir}/references/avatar-nametag.md` |
| Hide avatars, nametags or passports in a zone | `{baseDir}/references/modifier-areas.md` |
| Appearance of an address that is not in the scene | `{baseDir}/references/catalyst-profile-fetch.md` |
| `AvatarShape` fields, base wearable names, anchor enum, enter/leave events, change listeners, voice activity, locomotion defaults | `{baseDir}/references/avatar-apis.md` |
| Working example scenes | `{baseDir}/references/test-scenes.md` |

Component field details: `{baseDir}/../sdk-scenes/references/components-reference.md`.

## CRITICAL: The player Transform is READ-ONLY from scene code

`Transform` on `engine.PlayerEntity` is engine-controlled. **Mutations from scene code are silently ignored**: the code compiles and runs, no error is thrown, and the avatar never moves.

```typescript
// WRONG: compiles, runs, does NOTHING in-world
Transform.getMutable(engine.PlayerEntity).position = Vector3.create(8, 0, 8)
Transform.createOrReplace(engine.PlayerEntity, { ... })
```

**Correct API by intent:**

| Goal | Use | Skill |
|------|-----|-------|
| Instant teleport / smooth slide to a point | `movePlayerTo` from `~system/RestrictedActions` | this skill, *Teleporting the Player* |
| Lift / float / launch / jump pad / knockback / push / wind / repulsion | `Physics.*` from `@dcl/sdk/ecs` | `player-physics` |
| Restrict / freeze movement | `InputModifier` on `engine.PlayerEntity` | `advanced-input` |
| Change run speed / jump height | `AvatarLocomotionSettings` on `engine.PlayerEntity` | this skill, *Avatar Locomotion Settings* |

## Player Position and Movement (Reading)

`Transform.get(engine.PlayerEntity)` gives the player's position (the avatar root, at the feet) and rotation. Check `Transform.has(engine.PlayerEntity)` first: it may not be ready on the first frame.

### Player speed — average over a window, never per frame

**The player `Transform` does not advance every scene tick.** A per-frame speed (`Vector3.distance(pos, lastPos) / dt`) alternates between `0` and roughly `2x` the real speed, so any "speed above X held for N seconds" test never passes. Accumulate over a window instead:

```typescript
let winDist = 0, winTime = 0
let last = Vector3.Zero()

function speedSystem(dt: number) {
	if (!Transform.has(engine.PlayerEntity)) return
	const pos = Transform.get(engine.PlayerEntity).position
	const step = Vector3.distance(pos, last)
	last = pos
	if (step > 3) return          // teleport / respawn, not movement: discard, it spikes the average
	winDist += step
	winTime += dt
	if (winTime < 0.5) return     // window must be >= ~0.5 s to be stable
	const speed = winDist / winTime
	winDist = 0; winTime = 0
	// ... compare `speed` against your threshold here
}
```

### Remote players' positions are scene-relative

Another player's `Transform` (entities from `engine.getEntitiesWith(PlayerIdentityData)`), `getPlayer({ userId }).position`, `onEnterScene` and items attached to other players are **scene-relative**: the same frame as `Transform.get(engine.PlayerEntity)`, on desktop and on mobile.

Derive anything safety-critical from the local player's own position on each client, not from a remote one.

## Player Profile Data

```typescript
import { getPlayer } from '@dcl/sdk/src/players'

const player = getPlayer() // synchronous; may be null
if (player) console.log(player.name, player.userId, player.isGuest)
```

- `userId`: the player's Ethereum wallet address (or guest ID).
- `isGuest`: `true` if the player hasn't connected a wallet. Check it before any wallet-dependent feature (**nft-blockchain**).
- `player.wearables` and `player.emotes` are copies of the profile: mutating them changes nothing on the avatar (see *Dress the Player*).
- **Claimed NAME** is not on `getPlayer()`. `getUserData({})` (`~system/UserIdentity`) and `getPlayerData({ userId })` (`~system/Players`) return it as `data.hasClaimedName` (`@dcl/sdk` 7.36.0+), but only the Bevy web client fills it. The desktop and mobile clients never set it, so `undefined` means unknown, not "no NAME".

## Profile Data for Off-Scene Users (Catalyst)

`getPlayer({ userId })` only returns data for users **currently in this scene**. For any other address (parcel owner, NFT holder, leaderboard entry), fetch `https://peer.decentraland.org/lambdas/profile/<wallet-address>`, always from that host and never from `realmInfo.baseUrl` (Worlds servers do not expose `/lambdas`).

`AvatarShape.create({ id: address })` with only an `id` does **not** fetch the look: the avatar renders undressed until you supply `bodyShape`, `wearables` and the colors. The `fetchAvatarFromCatalyst` helper, the response shape and the color format: `{baseDir}/references/catalyst-profile-fetch.md`.

## Avatar Attachments

```typescript
import { engine, Transform, GltfContainer, AvatarAttach, AvatarAnchorPointType } from '@dcl/sdk/ecs'
import { Vector3 } from '@dcl/sdk/math'

const anchor = engine.addEntity()
Transform.create(anchor, {})
AvatarAttach.create(anchor, { anchorPointId: AvatarAnchorPointType.AAPT_HIP }) // local player

const padlock = engine.addEntity()
GltfContainer.create(padlock, { src: 'assets/Models/padlock.glb' })
Transform.create(padlock, { parent: anchor, position: Vector3.create(0.15, -0.1, 0.12) }) // offset from the hip
```

- **The attached entity's own position and rotation are ignored**; only its `scale` survives. To offset an attachment, put `AvatarAttach` on an empty root and parent the visible parts to it, as above. An item that needs no offset can carry `AvatarAttach` itself.
- The target player must be in the same scene: attachments disappear when the player leaves.
- **Compute gameplay points (where a swing lands, where to spawn an effect) from the player's own `Transform` and facing, never from the attached entity.** The desktop client writes the pose back into the entity's `Transform` relative to the **local** player: `position` is the anchor's world position minus the player's (world axes, not rotated into the player's facing), `rotation` is relative to the player's. That holds even when `avatarId` names another player, so for an item held by someone else the value is meaningless: use that player's own position. The mobile app does not write the pose back.
- **To drop a held item where it is**, remove `AvatarAttach` in one tick and write the entity's `Transform` in a later one. Removing it moves the entity far out of the scene (8000, 0, 0) until the scene writes its `Transform` again, and a write in the same tick is overwritten.
- **Measure a seat offset; don't tune it by eye:** `{baseDir}/references/seating.md`.

### Held items vs cosmetic items — `AvatarAttach` vs parenting to `engine.CameraEntity` / `engine.PlayerEntity`

Bone anchors carry the avatar's animation (idle bob, walk cycle, gestures), which suits cosmetics and makes anything aimed jitter. Pick by intent:

| Goal | Use | Tracks | Notes |
|------|-----|--------|-------|
| **Aim item** (the prop itself must point where the player looks): gun, aiming reticle, flashlight | `Transform.parent = engine.CameraEntity` plus a local offset, e.g. `Vector3.create(0.25, -0.2, 0.5)` (right, down, forward) | Camera yaw **+ pitch** | No animation jitter. When equipping, force first person with `CameraModeArea` or a camera mode (**camera-control**). SDK6 `Attachable.FIRST_PERSON_CAMERA` maps here. |
| **Body-fixed item**: a non-aimed shield, a carried lantern, anything that should stay level | `Transform.parent = engine.PlayerEntity` plus a local offset | Root position + body **yaw only** | Wrong for guns: the muzzle stays flat when the player aims up. |
| **Hand prop**: a visible item in the hand that is thrown, handed over or shown to others (dart, ball, drink, a tool at rest) | `AvatarAttach` with `AAPT_RIGHT_HAND` / `AAPT_LEFT_HAND`; offset and rotation on a **child** entity | The animated hand bone | Sits in the hand in every pose. Compute the aim or release point from the camera or the player root. `engine.PlayerEntity` has no hand bone: a prop parented there floats beside the arm. |
| **Cosmetic**: hat, halo, backpack, name plate, glow, a torch other players see riding the avatar | `AvatarAttach` with an `anchorPointId` (`AAPT_HEAD`, `AAPT_SPINE`, `AAPT_LEFT_HAND`…) | The animated bone | Never for aim (a gun on `AAPT_RIGHT_HAND` is unaimable). |

### Anchor Points

Common anchors: `AAPT_NAME_TAG` (above the head), `AAPT_HEAD`, `AAPT_NECK`, `AAPT_SPINE`, `AAPT_HIP`, `AAPT_LEFT_HAND` / `AAPT_RIGHT_HAND`. Full enum, including the deprecated `AAPT_POSITION`: `{baseDir}/references/avatar-apis.md` → All Anchor Points.

### Attach to a Specific Player

Pass the player's wallet address as `avatarId`; omit it for the local player.

- **NPCs:** on desktop `avatarId` can also be the `id` of an `AvatarShape` (used when no player has that address). The mobile app looks up only players' addresses, so there the attachment does not follow the NPC.
- **Every player, remote ones included:** iterate `engine.getEntitiesWith(PlayerIdentityData)`, pass each `player.address`, and guard with a marker component so you attach only once per player.
- **Clicking another player:** attach an invisible `CL_POINTER` box to each remote avatar this way and put the pointer event on the box. The client's own profile (passport) hitbox overlaps it and often takes the click, nearly always on touch, so arm an `AMT_DISABLE_PASSPORTS` area over the play space while the mechanic is active (`{baseDir}/references/modifier-areas.md` → *Recipes*).
- **Multiplayer visibility of a held item:** set `avatarId` from `getPlayer()` (`.userId`) and sync the anchor entity's `AvatarAttach` component (**multiplayer-sync**).

## Triggering Emotes

```typescript
import { triggerEmote, triggerSceneEmote, stopEmote } from '~system/RestrictedActions'

triggerEmote({ predefinedEmote: 'wave' }) // built-in, by id
triggerSceneEmote({ src: 'assets/animations/Snowball_Throw_emote.glb', loop: false }) // file in the scene
stopEmote({}) // ends the local player's current emote, built-in or scene; takes no arguments
```

**Finding a clip:** every built-in id with its loop flag and an animated preview, plus 45 ready-made `_emote.glb` files, are in `{baseDir}/../avatar-animations/references/animation-catalog.md`. To make one in Blender: **avatar-animations**.

- **Scene emote files must be named `<name>_emote.glb`** (case-insensitive). Any other name does not play, and the preview logs `scene emote cannot be played. It must follow the naming convention`. `wave_emote_v2.glb` and `emote_wave.glb` are invalid.
- **`src` is the path from the project root, exactly as on disk** (usually under `assets/`). A wrong path resolves `false`, logs nothing and plays nothing. Same rule for `AvatarShape.expressionTriggerId` (**npcs**). Right path and still nothing: `{baseDir}/references/emotes.md` → *A scene emote plays nothing*.
- **Pass only built-in ids from the catalog**; the Explorer does not validate `predefinedEmote`. On desktop an unknown id (e.g. `'idle'`) blocks the emote wheel and `stopEmote` until the player moves or jumps, 60 s pass, or a valid trigger replaces it, and an emote already looping keeps playing until the player moves or jumps. Mobile logs and ignores it.
- **Looping:** `triggerEmote` has no `loop` field; a built-in loops or plays once by its own definition. A looping emote holds until `stopEmote({})`, the player's own movement input, or another emote.
- **A looping emote outlives its feature.** It is avatar state, not scene state: call `stopEmote({})` in the feature's teardown as well as at its normal end, and reset the scene's own state (held item, pose flag, UI) separately.
- **Full-body emotes play only while the player stands still**: the player's own walking or jumping interrupts them, and on desktop so does a scene-driven `movePlayerTo` (mobile keeps playing: `{baseDir}/../sdk-scenes/references/mobile-parity.md`). To prevent interruption, freeze the player through the scene's lock owner (**advanced-input** → *One owner for the player lock*).
- **To animate while the player walks, runs or jumps**, pass `mask: AvatarMask.AM_UPPER_BODY` (from `@dcl/sdk/ecs`) to either call. Read `{baseDir}/references/emotes.md` → *Emote masks* first: masked emotes don't stack with other emotes and report no events.
- **One trigger in flight at a time** (desktop): a new `triggerSceneEmote` cancels one still loading, whose promise resolves `false`. For an attack per click, queue them (`{baseDir}/references/emotes.md`).
- **To swap emotes, trigger the next one directly**, with no `stopEmote` in between.
- **To act when an emote ends**, listen to `AvatarEmoteCommand` and keep a timeout fallback sized from the clip length: `{baseDir}/references/emotes.md` → *Detecting when an emote finishes*.
- No `scene.json` permission is needed; `ALLOW_TO_TRIGGER_AVATAR_EMOTE` is ignored (**create-scene** → `references/scene-json.md` → Required Permissions).

## Dress the Player (Scene Wearables)

`AvatarShape` written on a player entity (`engine.PlayerEntity`, or a remote player's entity from `PlayerIdentityData`) restyles that player's real avatar: no second avatar, and locomotion and emotes keep working. A `wearables` entry is a catalog URN or the path of a wearable `.glb` shipped in the scene (`<name>_<category>.glb`; model it with **wearables**). Default to **full replacement**: the scene sets the whole look while the player is in the scene, and backpack changes don't override it.

```typescript
import { AvatarShape, engine } from '@dcl/sdk/ecs'

const BASE = 'urn:decentraland:off-chain:base-avatars:'

AvatarShape.createOrReplace(engine.PlayerEntity, {
	id: '', // id and emotes are required by the type, ignored on players
	emotes: [],
	wearables: [
		BASE + 'short_hair', // a category left out stays empty, so list hair and shoes too
		BASE + 'brown_pants',
		BASE + 'classic_shoes',
		'assets/wearables/jersey/jersey_upper_body.glb', // scene file: <name>_<category>.glb
	],
})
```

On a player entity:

1. **A non-empty `wearables` replaces the whole profile set.** A category it leaves out stays empty (no hair, bare feet), and the face shows the default eyes, eyebrows and mouth, not the profile's (list catalog `eyes_00`, `eyebrows_00`, `mouth_00`… to choose them). `wearables: []` keeps the profile items, and an unset field keeps the profile value, so colors or `bodyShape` can change alone. To add on top: `[...AvatarEquippedData.wearableUrns, item]`, scene item last.
2. **Write on change, from a system.** Any real change (even one color) reloads every item. Read `AvatarBase` / `AvatarEquippedData` with `getOrNull` in a system and write only when a key built from them differs from the last one written. Never rely on `AvatarEquippedData.onChange` alone: registered in `main()`, it misses the starting outfit.
3. **Local and current-scene only.** Only the writing client shows it, and only while its scene is the current one. For everyone to see it, the scene syncs each player's choice and every client dresses every player from it.

`id`, `name`, `emotes`, `expressionTriggerId`, `expressionTriggerTimestamp` and `talking` are ignored on players: label roles with `AvatarNametag`, play emotes with `triggerEmote`. `AvatarBase`, `AvatarEquippedData` and `getPlayer()` keep reporting the profile; `AvatarEquippedData.wearables` (`{ urn, visible? }`) says which profile items are visible.

**Creator Hub, no code:** select the **Player** entity in the tree, **+** → **Avatar Shape**. Unset fields keep each visitor's own look (Body shape **Profile**, colour *Use each visitor's own colour*), and only the slots listed get rows. It writes the same component on `engine.PlayerEntity`, so the rules above apply.

Recipes (`dressPlayer` helper, uniform with male/female variants, add on top, colors or body shape only, team uniforms everyone sees with serverless or authoritative sync), the field table, lifecycle, scene `.glb` rules, which items show, reading `visible`, troubleshooting: `{baseDir}/references/scene-wearables.md`.

## NPC Avatars

For creating NPCs (characters, shopkeepers, guards, etc.), see the **npcs** skill. It covers the NPC Smart Item (dialogue), `AvatarShape` NPCs and GLB bodies.

**A lookalike of the player** (a queue of "you", a posed clone, a mirror double): **npcs** → "Copies of the player". To change the live player's own look, dress the player (above) instead of hiding them behind a copy. When feeding an `AvatarShape` from `getPlayer().avatar`, the field names differ: `eyesColor` → `eyeColor`, `bodyShapeUrn` → `bodyShape`. `VisibilityComponent` on an `AvatarShape` is untested; hide one by scaling it to near zero.

## Custom Nametag Plates (`AvatarNametag`)

Draws a plate with scene-provided text **above** an avatar's native nametag, for a rank, role, team or title the scene assigns. It does not replace the native nametag. Requires `@dcl/sdk` **7.28.0+**.

```typescript
import { AvatarNametag, engine } from '@dcl/sdk/ecs'

AvatarNametag.createOrReplace(engine.PlayerEntity, { label: 'Club Owner' })
```

**Valid targets:** `engine.PlayerEntity`, any remote player entity (the ones carrying `PlayerIdentityData`), and any entity with an `AvatarShape` (**npcs**). Writes to **any other entity are silently ignored**.

Color fields, `label` edge cases, tagging other players and the multiplayer roster: `{baseDir}/references/avatar-nametag.md`.

### Gotchas

- **Write at once, even to an avatar that is still loading**: the renderer applies the plate when the avatar is ready. No polling or delay.
- **The plate is client-local and is never relayed**, and player entity ids are recycled across disconnects, so resolve the entity from the user id on *every* write. For everyone to see the same tags, derive them from shared data (the roster pattern in the reference) or sync the assignment: **multiplayer-sync** → "Per-player visuals are NOT automatically shared".
- **Never call `createOrReplace` while iterating `engine.getEntitiesWith(...)`**: it can move the entity to another archetype and invalidate the live iterator. Collect entities into an array first, then write.
- **Write only on change**: compare against `AvatarNametag.getOrNull(entity)`, or the scene emits a CRDT message per player per frame.
- **Mobile draws it only on the local player and on `AvatarShape` NPCs** (app 1.16.5+; older apps draw none), never on other players, so never make it the only carrier of information: mirror rank/role in a `TextShape`, a HUD list, or a color the avatar already wears.
- `AMT_HIDE_NAMETAGS` and `AMT_HIDE_AVATARS` areas hide the plate along with the native nametag; there is no way to keep only the plate.

## Avatar Modifier Areas

`AvatarModifierArea` changes avatars inside a box region: `AMT_HIDE_AVATARS` (avatars and nametags), `AMT_HIDE_NAMETAGS` (nametags only), `AMT_DISABLE_PASSPORTS` (no profile on click), with `excludeIds` wallets left unaffected.

- **Size it with `area: Vector3`**, which wins over `Transform.scale` for the life of the component; mirror the same numbers into `scale` so the Creator Hub agrees. `TriggerArea` is the opposite: its volume is the `Transform`.
- **Give each avatar one area at a time**, or overlapping areas that agree: the last write wins.
- **To switch modes, delete the area and create a new one**: removing a modifier in place leaves its effect on.

Code, sizing, runtime changes, recipes (clicking players, scripted carry, dialog shots) and Creator Hub support: `{baseDir}/references/modifier-areas.md`.

## Avatar Locomotion Settings

```typescript
import { engine, AvatarLocomotionSettings } from '@dcl/sdk/ecs'

// Set only the fields you want to change
AvatarLocomotionSettings.createOrReplace(engine.PlayerEntity, {
	runSpeed: 14, // default is 10
	jumpHeight: 3, // default is 1
})
```

Fields: `walkSpeed`, `jogSpeed` (the default movement speed), `runSpeed`, `jumpHeight`, `runJumpHeight`, `doubleJumpHeight`, `glidingSpeed`, `glidingFallingSpeed`, `hardLandingCooldown`. Client defaults: `{baseDir}/references/avatar-apis.md` → AvatarLocomotionSettings.

- **No negative values:** a negative value becomes `0`. `0` has the same effect as blocking the matching key with `InputModifier` (e.g. `runSpeed: 0` ≈ `disableRun: true`).
- **`glidingFallingSpeed` caps descent only**, not upward motion. While gliding, continuous scene forces are 1.5× stronger and can lift the player: **player-physics** ("Forces while gliding").
- **Scene beats smart wearable:** if both set a field, the scene's value wins. A parkour or racing scene can write the default values explicitly so a smart wearable can't give its owner an advantage.
- **Local player, inside the scene's bounds only.** To change another avatar's locomotion, the code must run on *their* client.
- **To restore the client's defaults**, call `AvatarLocomotionSettings.deleteFrom(engine.PlayerEntity)`.

**Creator Hub:** the **Player** entity's **+** menu adds **Locomotion Settings** (empty fields keep the default) and **Input Modifier** (*Freeze the player* plus one checkbox per movement), written on `engine.PlayerEntity` with no script: the simplest choice for fixed values. Use the **"Locomotion Settings"** smart item (id `f0fdd9ac-5451-4d84-9964-ea437b11b211`; **creator-hub-mcp** `place_smart_item`) when other items must trigger a change at runtime: its actions are **Apply** and **Restore Defaults**. A **Locomotion Settings** or **Restrict Actions** smart item rewrites the component at scene start, so its values win over the panel's: keep one source per component.

## Restrict Locomotion (InputModifier)

To freeze or restrict movement (cutscenes, locked interactions), put an `InputModifier` on `engine.PlayerEntity`: **advanced-input** → *InputModifier (Movement Restriction)*. Paired with `movePlayerTo`: *Prevent the player from interrupting a transition* below.

## Teleporting the Player

**`movePlayerTo` from `~system/RestrictedActions` is the only way to relocate the player to a position.** For sustained forces (lift, knockback, push, wind) use **player-physics**.

- `newRelativePosition`: where to move the player (scene-relative `Vector3`). Y may be elevated to land on a raised platform.
- `cameraTarget`, `avatarTarget` _(optional, independent)_: points in space for the camera / the avatar to face after moving.
- `duration` _(optional)_: transition time in seconds, which makes the move awaitable. Without it the promise resolves before the player has moved (*Instant teleport*).

**Constraints:**

- The player must already be inside the scene's bounds, and the target must be too.
- No player gesture needed: it can run from a timer (e.g. a respawn). Per-action gesture and confirmation rules: **scene-runtime** → *Restricted Actions*. No `scene.json` permission either; `ALLOW_TO_MOVE_PLAYER_INSIDE_SCENE` is ignored.
- During the transition the avatar passes through colliders.
- **One call per move, never one per frame.** Repeated calls to carry the player (a conveyor, a ride, a follow, knockback) are separate teleports that override the player's own movement every time. Carry them on a moving collider they stand on (**animations-tweens** → *Moving or removing a floor the player stands on*), push them with forces (**player-physics**), or make one move with `duration`.
- **A `y < 0` fall check never fires.** The desktop Explorer keeps a flat ground collider at y = 0 under every parcel of the scene (mobile not checked). For a raised island, test a height above the ground and below the island's underside (e.g. `y < islandY - 1`).
- **To turn the avatar in place**, pass the current position lifted about 0.1 m plus an `avatarTarget`, only while the player stands still. Never pass a position lower than the feet: the player can drop through the floor. On mobile it turns the camera too. Read `{baseDir}/references/teleporting.md` first.
- **When swapping geometry where the player stands** (levels, rooms, rounds), move the player before building the new colliders, or they can be pushed out of the scene and stuck there: `{baseDir}/references/teleporting.md`.

### Instant teleport

**The instant form resolves before the move happens.** On desktop the promise resolves `true` as soon as the teleport is queued, so chained code still reads the old position, and the teleport that lands a moment later interrupts an emote started there (mobile keeps the emote playing). On mobile the call resolves `{}` at once, with no `success` field.

**So judge arrival by the position, not the answer:** poll until the player is within ~0.2 m of the target, capped at ~1.5 s. Compare X/Z only, so a height difference cannot stall the wait:

```typescript
import { engine, timers, Transform } from '@dcl/sdk/ecs'
import { Vector3 } from '@dcl/sdk/math'
import { movePlayerTo } from '~system/RestrictedActions'

function teleportThen(target: Vector3, onArrive: () => void) {
	void movePlayerTo({ newRelativePosition: target })
	let waited = 0
	let done = false
	const waitForArrival = (dt: number) => {
		waited += dt
		const pos = Transform.getOrNull(engine.PlayerEntity)?.position
		const arrived = pos !== undefined && Math.hypot(pos.x - target.x, pos.z - target.z) < 0.2
		if (done || !(arrived || waited > 1.5)) return
		done = true
		timers.setTimeout(() => engine.removeSystem(waitForArrival), 0) // deferred: scene-runtime → Adding and removing systems mid-tick
		onArrive() // e.g. triggerSceneEmote, reveal the killcam
	}
	engine.addSystem(waitForArrival)
}
```

Logic that re-arms on the position (a teleporter, a zone) can fire again before the player arrives and send them back: keep a `teleporting` flag from the call until arrival or timeout.

### Smooth transition with duration

The avatar plays walk, jog or run from the move's speed, which makes this the tool for a dash or lunge that should look like running (clamp the destination; impulses play no leg animation): **player-physics** → *Moving the player*.

`success` is `false` if the player interrupted the movement with input. **Mobile ignores `duration`**: the player arrives at once and the call resolves `{}`, so test `success === false`, never `!success`.

```typescript
import { movePlayerTo } from '~system/RestrictedActions'

async function slide() {
	const result = await movePlayerTo({
		newRelativePosition: Vector3.create(1, 0, 1),
		cameraTarget: Vector3.create(8, 1, 8),
		duration: 2,
	})
	if (result.success === false) console.log('Movement was interrupted by the player')
}
```

### Prevent the player from interrupting a transition

Lock movement for the duration through the scene's lock owner (**advanced-input** → *One owner for the player lock*): a bare `InputModifier.deleteFrom` at the end would also free a player another feature locked.

```typescript
import { movePlayerTo } from '~system/RestrictedActions'
import { lockPlayer, unlockPlayer } from './playerLock' // the scene's single InputModifier owner (advanced-input)

async function lockedTeleport() {
	lockPlayer('teleport', { disableAll: true })
	try {
		await movePlayerTo({ newRelativePosition: Vector3.create(1, 0, 1), duration: 2 })
	} finally {
		unlockPlayer('teleport') // releases this lock only; other features' locks stay
	}
}
```

## Events and voice activity

All in `{baseDir}/references/avatar-apis.md`:

- **Scene entry and exit** (`onEnterScene` / `onLeaveScene`), including when they fire for the local player, who is tracked by position against the scene's parcels.
- **Profile changes:** `AvatarBase.onChange` (appearance, name) and `AvatarEquippedData.onChange` (wearables).
- **Who is talking:** `AvatarBase.talking?: boolean`, for any player in the scene. `undefined` means no data, not silent, and `onProfileChanged` ignores it. Distinct from `AvatarShape.talking`, which fakes voice bars on an NPC (**npcs**).
